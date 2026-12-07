"""Hash-cached Blender EEVEE render orchestrator and ffmpeg encoder for PHEROMONE.

Checks for an installed Blender binary before invoking any render job. On hosts
without Blender (ADR-003), reports explicit `UNEXECUTED_BLENDER_MISSING` status
and never fabricates `.blend` renders or MP4/WebM media.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST = REPO_ROOT / "studio/manifest.json"
DEFAULT_CACHE_PATH = REPO_ROOT / "studio/cache/render_cache.json"

QUALITY_PRESETS: dict[str, dict[str, Any]] = {
    "preview": {"scale_pct": 50, "samples": 16, "crf_mp4": 22, "crf_webm": 34},
    "balanced": {"scale_pct": 100, "samples": 32, "crf_mp4": 19, "crf_webm": 30},
    "master": {"scale_pct": 100, "samples": 64, "crf_mp4": 18, "crf_webm": 28},
}


def find_blender_binary(explicit: str | None = None) -> Path | None:
    """Locate a real Blender 4.x/5.x binary if installed on the host."""
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit))
    env_bin = os.environ.get("BLENDER_BIN")
    if env_bin:
        candidates.append(Path(env_bin))
    which_bin = shutil.which("blender")
    if which_bin:
        candidates.append(Path(which_bin))

    # Standard Windows install path discovery
    program_files = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Blender Foundation"
    if program_files.exists():
        for exe in sorted(program_files.glob("Blender */blender.exe"), reverse=True):
            candidates.append(exe)

    for cand in candidates:
        if cand.exists() and cand.is_file():
            return cand
    return None


def find_ffmpeg_binary() -> Path | None:
    path = shutil.which("ffmpeg")
    return Path(path) if path else None


def probe_tool_version(binary: Path, flag: str = "--version") -> str | None:
    try:
        proc = subprocess.run(
            [str(binary), flag],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        first_line = (proc.stdout or proc.stderr or "").strip().splitlines()
        return first_line[0] if first_line else None
    except (OSError, subprocess.SubprocessError):
        return None


def compute_shot_cache_hash(
    shot_spec: dict[str, Any],
    quality: str,
    trace_path: Path | None,
) -> str:
    """Hash studio builder code, shot spec, quality preset, and resolved trace artifact."""
    h = hashlib.sha256()
    for rel in ("studio/materials.py", "studio/city_assets.py", "studio/build_shots.py"):
        h.update((REPO_ROOT / rel).read_bytes())
    h.update(json.dumps(shot_spec, sort_keys=True).encode("utf-8"))
    h.update(json.dumps(QUALITY_PRESETS[quality], sort_keys=True).encode("utf-8"))
    if trace_path and trace_path.exists():
        h.update(trace_path.read_bytes())
    else:
        h.update(b"NO_TRACE_ARTIFACT_STANDALONE")
    return h.hexdigest()


def compute_unique_render_ranges(
    frame_range: list[int],
    hold_frames: list[list[int]] | None,
) -> tuple[list[tuple[int, int]], list[dict[str, int]]]:
    """Split [start, end] into active ranges + static hold frames to avoid redundant renders."""
    f_start, f_end = int(frame_range[0]), int(frame_range[1])
    holds = sorted((int(a), int(b)) for a, b in (hold_frames or []) if b > a)
    if not holds:
        return [(f_start, f_end)], []

    active_ranges: list[tuple[int, int]] = []
    hold_directives: list[dict[str, int]] = []
    cursor = f_start
    for h_start, h_end in holds:
        clamped_start = max(cursor, h_start)
        clamped_end = min(f_end, h_end)
        if clamped_start > cursor:
            active_ranges.append((cursor, clamped_start))
        elif clamped_start == cursor:
            active_ranges.append((clamped_start, clamped_start))
        hold_directives.append(
            {
                "source_frame": clamped_start,
                "hold_until_frame": clamped_end,
                "duplicate_count": max(0, clamped_end - clamped_start),
            }
        )
        cursor = clamped_end + 1
    if cursor <= f_end:
        active_ranges.append((cursor, f_end))
    return active_ranges, hold_directives


def materialize_hold_frames(frames_dir: Path, hold_directives: list[dict[str, int]]) -> int:
    """Duplicate rendered anchor frame across static hold intervals before ffmpeg encode."""
    copied = 0
    for item in hold_directives:
        src = frames_dir / f"{item['source_frame']:04d}.png"
        if not src.exists():
            continue
        for f_num in range(item["source_frame"] + 1, item["hold_until_frame"] + 1):
            dst = frames_dir / f"{f_num:04d}.png"
            if not dst.exists():
                shutil.copy2(src, dst)
                copied += 1
    return copied


def encode_shot_media(
    ffmpeg_bin: Path,
    frames_dir: Path,
    out_mp4: Path,
    out_webm: Path,
    out_poster: Path,
    fps: int = 24,
    crf_mp4: int = 18,
    crf_webm: int = 28,
) -> None:
    """Encode sequential PNG frames into seek-friendly H.264 MP4, VP9 WebM, and poster PNG."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    out_webm.parent.mkdir(parents=True, exist_ok=True)
    out_poster.parent.mkdir(parents=True, exist_ok=True)

    input_pattern = str(frames_dir / "%04d.png")
    gop = max(1, int(fps))  # 1-second GOP for crisp HTML/scroll scrubbing seek latency

    mp4_cmd = [
        str(ffmpeg_bin), "-y",
        "-framerate", str(fps),
        "-i", input_pattern,
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", str(crf_mp4),
        "-g", str(gop),
        "-keyint_min", str(gop),
        "-sc_threshold", "0",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    subprocess.run(mp4_cmd, check=True)

    webm_cmd = [
        str(ffmpeg_bin), "-y",
        "-framerate", str(fps),
        "-i", input_pattern,
        "-c:v", "libvpx-vp9",
        "-crf", str(crf_webm),
        "-b:v", "0",
        "-g", str(gop),
        str(out_webm),
    ]
    subprocess.run(webm_cmd, check=True)

    # Extract middle frame as poster still
    frames = sorted(frames_dir.glob("*.png"))
    if frames:
        shutil.copy2(frames[len(frames) // 2], out_poster)


def encode_vertical_crop(
    ffmpeg_bin: Path,
    input_mp4: Path,
    output_vertical_mp4: Path,
    fps: int = 24,
) -> None:
    """Center-crop a 16:9 master clip to 9:16 (1080x1920) respecting safe areas."""
    output_vertical_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(ffmpeg_bin), "-y",
        "-i", str(input_mp4),
        "-vf", "crop=ih*9/16:ih:(iw-ih*9/16)/2:0,scale=1080:1920",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "19",
        "-g", str(fps),
        "-movflags", "+faststart",
        str(output_vertical_mp4),
    ]
    subprocess.run(cmd, check=True)


def load_cache(cache_path: Path) -> dict[str, Any]:
    if cache_path.exists():
        return json.loads(cache_path.read_text(encoding="utf-8"))
    return {"schema_version": "1.0", "shots": {}}


def save_cache(cache_path: Path, cache_data: dict[str, Any]) -> None:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = cache_path.with_suffix(".tmp")
    tmp.write_text(json.dumps(cache_data, indent=2), encoding="utf-8")
    tmp.replace(cache_path)


def render_shot_in_blender(
    blender_bin: Path,
    blend_file: Path,
    frames_dir: Path,
    active_ranges: list[tuple[int, int]],
    preset: dict[str, Any],
    resume: bool,
) -> None:
    """Execute headless Blender EEVEE rendering for uncached/missing frame intervals."""
    frames_dir.mkdir(parents=True, exist_ok=True)
    for r_start, r_end in active_ranges:
        # Skip frames already present when --resume is enabled
        missing = [
            f for f in range(r_start, r_end + 1)
            if not resume or not (frames_dir / f"{f:04d}.png").exists()
        ]
        if not missing:
            continue
        expr = (
            f"import bpy; s=bpy.context.scene; "
            f"s.render.resolution_percentage={preset['scale_pct']}; "
            f"s.eevee.taa_render_samples={preset['samples']} if hasattr(s,'eevee') else None"
        )
        cmd = [
            str(blender_bin),
            "--background",
            str(blend_file),
            "--python-expr", expr,
            "--render-output", str(frames_dir / "####"),
            "--render-format", "PNG",
            "--frame-start", str(min(missing)),
            "--frame-end", str(max(missing)),
            "--render-anim",
        ]
        subprocess.run(cmd, check=True)


def run_pipeline(args: argparse.Namespace) -> int:
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    blender_bin = find_blender_binary(args.blender_bin)
    ffmpeg_bin = find_ffmpeg_binary()

    status_report: dict[str, Any] = {
        "schema_version": "1.0",
        "status": "READY" if blender_bin else "UNEXECUTED_BLENDER_MISSING",
        "blender_available": blender_bin is not None,
        "blender_binary": str(blender_bin) if blender_bin else None,
        "blender_version": probe_tool_version(blender_bin) if blender_bin else None,
        "ffmpeg_available": ffmpeg_bin is not None,
        "ffmpeg_binary": str(ffmpeg_bin) if ffmpeg_bin else None,
        "ffmpeg_version": probe_tool_version(ffmpeg_bin, "-version") if ffmpeg_bin else None,
        "quality": args.quality,
        "planned_shots": [],
    }

    cache = load_cache(args.cache_path)
    shots = [
        s for s in manifest["shots"]
        if args.shots == "all" or s["shot_id"] in {x.strip() for x in args.shots.split(",")}
    ]

    for shot_spec in shots:
        shot_id = shot_spec["shot_id"]
        trace_rel = shot_spec.get("trace_source", {}).get("artifact_path")
        trace_path = (REPO_ROOT / trace_rel) if trace_rel else None
        shot_hash = compute_shot_cache_hash(shot_spec, args.quality, trace_path)
        active_ranges, hold_directives = compute_unique_render_ranges(
            shot_spec["frame_range"], shot_spec.get("hold_frames")
        )
        cached_entry = cache["shots"].get(shot_id, {})
        outputs = shot_spec["expected_outputs"]
        mp4_exists = (REPO_ROOT / outputs["blender_mp4"]).exists()
        cache_hit = cached_entry.get("hash") == shot_hash and mp4_exists

        status_report["planned_shots"].append(
            {
                "shot_id": shot_id,
                "cache_hash": shot_hash,
                "cache_hit": cache_hit,
                "active_render_ranges": active_ranges,
                "hold_directives": hold_directives,
            }
        )

    if blender_bin is None:
        status_report["next_step_when_blender_installed"] = (
            f"python studio/render_pipeline.py --quality {args.quality} --shots {args.shots}"
        )
        print(json.dumps(status_report, indent=2))
        if args.write_status:
            out_status = REPO_ROOT / "studio/renders/blender_status.json"
            out_status.parent.mkdir(parents=True, exist_ok=True)
            out_status.write_text(json.dumps(status_report, indent=2), encoding="utf-8")
        return 2 if args.require_blender else 0

    if args.dry_run:
        print(json.dumps(status_report, indent=2))
        return 0

    if ffmpeg_bin is None:
        print("[studio.render_pipeline] Error: ffmpeg is required for encoding.", file=sys.stderr)
        return 3

    preset = QUALITY_PRESETS[args.quality]
    for shot_spec, plan in zip(shots, status_report["planned_shots"]):
        shot_id = shot_spec["shot_id"]
        if plan["cache_hit"] and not args.force:
            print(f"[studio.render_pipeline] Cache hit for {shot_id} ({plan['cache_hash'][:12]}).")
            continue

        outputs = shot_spec["expected_outputs"]
        blend_file = REPO_ROOT / outputs["blend_file"]
        if not blend_file.exists():
            subprocess.run(
                [
                    str(blender_bin), "--background", "--python",
                    str(REPO_ROOT / "studio/build_shots.py"),
                    "--", "--manifest", str(args.manifest), "--shots", shot_id,
                ],
                check=True,
            )

        frames_dir = REPO_ROOT / outputs["blender_frames_dir"]
        render_shot_in_blender(
            blender_bin, blend_file, frames_dir,
            plan["active_render_ranges"], preset, resume=args.resume,
        )
        materialize_hold_frames(frames_dir, plan["hold_directives"])
        encode_shot_media(
            ffmpeg_bin,
            frames_dir,
            REPO_ROOT / outputs["blender_mp4"],
            REPO_ROOT / outputs["blender_webm"],
            REPO_ROOT / outputs["blender_poster"],
            fps=int(shot_spec.get("fps", manifest.get("fps", 24))),
            crf_mp4=preset["crf_mp4"],
            crf_webm=preset["crf_webm"],
        )
        cache["shots"][shot_id] = {
            "hash": plan["cache_hash"],
            "quality": args.quality,
            "mp4": outputs["blender_mp4"],
            "webm": outputs["blender_webm"],
            "poster": outputs["blender_poster"],
        }
        save_cache(args.cache_path, cache)
        print(f"[studio.render_pipeline] Completed {shot_id}.")

    return 0


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="PHEROMONE Blender + ffmpeg render pipeline.")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--cache-path", type=Path, default=DEFAULT_CACHE_PATH)
    parser.add_argument("--shots", default="all", help="Comma-separated shot IDs or 'all'")
    parser.add_argument("--quality", choices=tuple(QUALITY_PRESETS), default="preview")
    parser.add_argument("--blender-bin", default=None, help="Explicit path to Blender binary.")
    parser.add_argument("--resume", action="store_true", help="Resume partial frame directories.")
    parser.add_argument("--force", action="store_true", help="Ignore render cache hits.")
    parser.add_argument("--dry-run", action="store_true", help="Inspect hashes and tools only.")
    parser.add_argument("--write-status", action="store_true", help="Write blender_status.json when missing.")
    parser.add_argument("--require-blender", action="store_true", help="Exit with code 2 if Blender is missing.")
    return parser


if __name__ == "__main__":
    raise SystemExit(run_pipeline(build_arg_parser().parse_args()))
