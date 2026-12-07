"""Playwright + ffmpeg WebGL media capture pipeline for PHEROMONE.

Captures real browser WebGL poster PNGs and optional deterministic H.264 MP4 /
VP9 WebM clips directly from the live Vite production build (`/present`, `/`,
`/lab`, `/research`). All outputs are explicitly tagged `webgl_playwright_capture`
with `blender_rendered: false` per ADR-003.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST = REPO_ROOT / "studio/manifest.json"
DEFAULT_OUT_DIR = REPO_ROOT / "studio/renders/webgl"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def check_server_reachable(base_url: str, timeout_sec: float = 3.0) -> bool:
    try:
        with urllib.request.urlopen(base_url, timeout=timeout_sec) as resp:
            return 200 <= resp.status < 500
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def find_ffmpeg() -> Path | None:
    path = shutil.which("ffmpeg")
    return Path(path) if path else None


def probe_webgl_info(page: Any) -> dict[str, Any]:
    """Query actual WebGL2 context and renderer string inside Chromium."""
    return page.evaluate(
        """() => {
            const canvas = document.createElement('canvas');
            const gl = canvas.getContext('webgl2') || canvas.getContext('webgl');
            if (!gl) {
                return { supported: false, vendor: null, renderer: null };
            }
            const ext = gl.getExtension('WEBGL_debug_renderer_info');
            return {
                supported: true,
                vendor: ext ? gl.getParameter(ext.UNMASKED_VENDOR_WEBGL) : gl.getParameter(gl.VENDOR),
                renderer: ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER),
            };
        }"""
    )


def wait_for_scene_settled(page: Any, settle_ms: int) -> None:
    """Wait for fonts, network idle, optional app readiness hook, and RAF frames."""
    page.wait_for_load_state("networkidle")
    page.evaluate(
        """async () => {
            if (document.fonts && document.fonts.ready) {
                await document.fonts.ready;
            }
            await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
        }"""
    )
    if settle_ms > 0:
        page.wait_for_timeout(settle_ms)


def transcode_clip(
    ffmpeg_bin: Path,
    raw_video: Path,
    out_mp4: Path,
    out_webm: Path,
    fps: int = 24,
    duration_sec: float | None = None,
) -> None:
    """Transcode captured Playwright WebM into seek-friendly H.264 MP4 and VP9 WebM."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    out_webm.parent.mkdir(parents=True, exist_ok=True)

    trim_args = ["-t", f"{duration_sec:.2f}"] if duration_sec else []
    gop = max(1, int(fps))

    subprocess.run(
        [
            str(ffmpeg_bin), "-y",
            "-i", str(raw_video),
            *trim_args,
            "-r", str(fps),
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-crf", "19",
            "-g", str(gop),
            "-keyint_min", str(gop),
            "-sc_threshold", "0",
            "-movflags", "+faststart",
            str(out_mp4),
        ],
        check=True,
    )
    subprocess.run(
        [
            str(ffmpeg_bin), "-y",
            "-i", str(raw_video),
            *trim_args,
            "-r", str(fps),
            "-c:v", "libvpx-vp9",
            "-crf", "30",
            "-b:v", "0",
            "-g", str(gop),
            str(out_webm),
        ],
        check=True,
    )


def build_teaser_from_clips(
    ffmpeg_bin: Path,
    manifest: dict[str, Any],
    clips_dir: Path,
    teaser_dir: Path,
) -> dict[str, str]:
    """Assemble optional 16:9 and 9:16 teaser cuts from captured WebGL clips."""
    teaser_spec = manifest["teaser_cut"]
    fps = int(teaser_spec.get("fps", 24))
    teaser_dir.mkdir(parents=True, exist_ok=True)
    outputs: dict[str, str] = {}

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        concat_list = tmp_dir / "concat.txt"
        lines: list[str] = []
        for idx, seg in enumerate(teaser_spec["segments"]):
            src_mp4 = clips_dir / f"{seg['shot_id']}.mp4"
            if not src_mp4.exists():
                continue
            t0, t1 = seg["trim_sec"]
            seg_mp4 = tmp_dir / f"seg_{idx:02d}.mp4"
            subprocess.run(
                [
                    str(ffmpeg_bin), "-y",
                    "-ss", str(t0),
                    "-to", str(t1),
                    "-i", str(src_mp4),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                    "-r", str(fps),
                    str(seg_mp4),
                ],
                check=True,
            )
            lines.append(f"file '{seg_mp4.as_posix()}'")

        if not lines:
            return outputs

        concat_list.write_text("\n".join(lines), encoding="utf-8")
        out_16_9 = teaser_dir / "pheromone_teaser_16x9.mp4"
        subprocess.run(
            [
                str(ffmpeg_bin), "-y",
                "-f", "concat", "-safe", "0", "-i", str(concat_list),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                "-g", str(fps), "-movflags", "+faststart",
                str(out_16_9),
            ],
            check=True,
        )
        outputs["teaser_16_9_mp4"] = str(out_16_9.relative_to(REPO_ROOT))

        out_9_16 = teaser_dir / "pheromone_teaser_9x16.mp4"
        subprocess.run(
            [
                str(ffmpeg_bin), "-y",
                "-i", str(out_16_9),
                "-vf", "crop=ih*9/16:ih:(iw-ih*9/16)/2:0,scale=1080:1920",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
                "-g", str(fps), "-movflags", "+faststart",
                str(out_9_16),
            ],
            check=True,
        )
        outputs["teaser_9_16_mp4"] = str(out_9_16.relative_to(REPO_ROOT))

    return outputs


def run_capture(args: argparse.Namespace) -> int:
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except ImportError as exc:
        print(f"[studio.capture_webgl_media] Playwright unavailable: {exc}", file=sys.stderr)
        return 1

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    if not check_server_reachable(args.base_url):
        print(
            f"[studio.capture_webgl_media] Server not reachable at {args.base_url}. "
            "Start Vite preview/dev server before running capture.",
            file=sys.stderr,
        )
        return 2

    ffmpeg_bin = find_ffmpeg()
    if args.mode == "full" and ffmpeg_bin is None:
        print("[studio.capture_webgl_media] ffmpeg is required for --mode full.", file=sys.stderr)
        return 3

    posters_dir = args.out_dir / "posters"
    clips_dir = args.out_dir / "clips"
    posters_dir.mkdir(parents=True, exist_ok=True)
    if args.mode == "full":
        clips_dir.mkdir(parents=True, exist_ok=True)

    launch_args = ["--enable-webgl", "--ignore-gpu-blocklist"]
    if args.software_gl:
        launch_args.extend(["--use-gl=angle", "--use-angle=swiftshader"])

    records: list[dict[str, Any]] = []
    res_w, res_h = manifest.get("master_resolution", [1920, 1080])

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=launch_args)
        probe_ctx = browser.new_context(viewport={"width": res_w, "height": res_h})
        probe_page = probe_ctx.new_page()
        probe_page.goto(args.base_url, wait_until="domcontentloaded")
        webgl_info = probe_webgl_info(probe_page)
        chromium_version = browser.version
        probe_ctx.close()

        # 1. Capture the 8 storyboarded shots via /present?chapter=N
        for shot_spec in manifest["shots"]:
            shot_id = shot_spec["shot_id"]
            chapter = int(shot_spec["chapter"])
            target_url = f"{args.base_url.rstrip('/')}/present?chapter={chapter}&mode=capture"
            poster_path = posters_dir / f"{shot_id}.png"

            if args.mode == "full":
                with tempfile.TemporaryDirectory() as tmp_vid_dir:
                    ctx = browser.new_context(
                        viewport={"width": res_w, "height": res_h},
                        record_video_dir=tmp_vid_dir,
                        record_video_size={"width": res_w, "height": res_h},
                    )
                    page = ctx.new_page()
                    page.goto(target_url, wait_until="domcontentloaded")
                    wait_for_scene_settled(page, args.settle_ms)
                    page.screenshot(path=str(poster_path))
                    clip_ms = int(min(float(shot_spec["duration_sec"]), args.max_clip_sec) * 1000)
                    page.wait_for_timeout(clip_ms)
                    video_obj = page.video
                    ctx.close()
                    if video_obj is not None and ffmpeg_bin is not None:
                        raw_webm = Path(video_obj.path())
                        out_mp4 = clips_dir / f"{shot_id}.mp4"
                        out_webm = clips_dir / f"{shot_id}.webm"
                        transcode_clip(
                            ffmpeg_bin,
                            raw_webm,
                            out_mp4,
                            out_webm,
                            fps=int(manifest.get("fps", 24)),
                            duration_sec=min(float(shot_spec["duration_sec"]), args.max_clip_sec),
                        )
            else:
                ctx = browser.new_context(viewport={"width": res_w, "height": res_h})
                page = ctx.new_page()
                page.goto(target_url, wait_until="domcontentloaded")
                wait_for_scene_settled(page, args.settle_ms)
                page.screenshot(path=str(poster_path))
                ctx.close()

            records.append(
                {
                    "shot_id": shot_id,
                    "chapter": chapter,
                    "url": target_url,
                    "poster": str(poster_path.relative_to(REPO_ROOT)),
                    "poster_sha256": sha256_file(poster_path),
                    "provenance": "webgl_playwright_capture",
                    "blender_rendered": False,
                }
            )
            print(f"[studio.capture_webgl_media] Captured poster for {shot_id} -> {poster_path}")

        # 2. Capture primary route verification stills (/, /lab, /research, mobile)
        extra_views = [
            ("route_home_desktop", "/", 1440, 900),
            ("route_lab_desktop", "/lab", 1440, 900),
            ("route_research_desktop", "/research", 1440, 900),
            ("route_home_mobile", "/", 390, 844),
        ]
        for label, route, vw, vh in extra_views:
            ctx = browser.new_context(viewport={"width": vw, "height": vh})
            page = ctx.new_page()
            url = f"{args.base_url.rstrip('/')}{route}"
            page.goto(url, wait_until="domcontentloaded")
            wait_for_scene_settled(page, args.settle_ms)
            out_png = posters_dir / f"{label}.png"
            page.screenshot(path=str(out_png))
            ctx.close()
            records.append(
                {
                    "shot_id": label,
                    "url": url,
                    "viewport": [vw, vh],
                    "poster": str(out_png.relative_to(REPO_ROOT)),
                    "poster_sha256": sha256_file(out_png),
                    "provenance": "webgl_playwright_capture",
                    "blender_rendered": False,
                }
            )

        browser.close()

    teaser_outputs: dict[str, str] = {}
    if args.mode == "full" and args.build_teaser and ffmpeg_bin is not None:
        teaser_outputs = build_teaser_from_clips(
            ffmpeg_bin, manifest, clips_dir, args.out_dir / "teaser"
        )

    capture_manifest = {
        "schema_version": "1.0",
        "provenance": "webgl_playwright_capture",
        "blender_rendered": False,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "base_url": args.base_url,
        "chromium_version": chromium_version,
        "webgl": webgl_info,
        "mode": args.mode,
        "captures": records,
        "teaser_outputs": teaser_outputs,
    }
    manifest_out = args.out_dir / "capture_manifest.json"
    manifest_out.parent.mkdir(parents=True, exist_ok=True)
    manifest_out.write_text(json.dumps(capture_manifest, indent=2), encoding="utf-8")
    print(f"[studio.capture_webgl_media] Wrote manifest -> {manifest_out}")
    return 0


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Capture deterministic WebGL media via Playwright.")
    parser.add_argument("--base-url", default="http://127.0.0.1:4173")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--mode", choices=("posters", "full"), default="posters")
    parser.add_argument("--settle-ms", type=int, default=900)
    parser.add_argument("--max-clip-sec", type=float, default=6.0)
    parser.add_argument("--build-teaser", action="store_true")
    parser.add_argument("--software-gl", action="store_true")
    return parser


if __name__ == "__main__":
    raise SystemExit(run_capture(build_arg_parser().parse_args()))
