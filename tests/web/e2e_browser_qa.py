"""End-to-end real Chromium Playwright QA across routes, live API, offline mode, mobile, keyboard, and FPS."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
WEB_DIR = ROOT / "web"
OUT_DIR = ROOT / "artifacts" / "verification"
SHOTS_DIR = OUT_DIR / "screenshots"

API_PORT = 8000
WEB_PORT = 4173


def _wait_http_ok(url: str, timeout_s: float = 20.0, proc: subprocess.Popen[Any] | None = None) -> None:
    import urllib.request

    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if proc is not None and proc.poll() is not None:
            raise RuntimeError(f"Server exited prematurely (code={proc.returncode}) while waiting for {url}")
        try:
            with urllib.request.urlopen(url, timeout=1.5) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.25)
    raise RuntimeError(f"Timed out waiting for {url}")


def _find_free_port() -> int:
    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)

    api_port = _find_free_port()
    web_port = _find_free_port()
    while web_port == api_port:
        web_port = _find_free_port()

    env = os.environ.copy()
    env["PHEROMONE_RUNS_DIR"] = str(OUT_DIR / ".qa_runs")
    env["VITE_API_BASE_URL"] = f"http://127.0.0.1:{api_port}"

    api_log = (OUT_DIR / "qa_api.log").open("w", encoding="utf-8")
    web_log = (OUT_DIR / "qa_web.log").open("w", encoding="utf-8")

    api_proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "api.main:app", "--host", "127.0.0.1", "--port", str(api_port)],
        cwd=str(ROOT),
        env=env,
        stdout=api_log,
        stderr=subprocess.STDOUT,
    )
    web_proc = subprocess.Popen(
        [
            "npx.cmd",
            "vite",
            "preview",
            "--configLoader",
            "runner",
            "--host",
            "127.0.0.1",
            "--port",
            str(web_port),
            "--strictPort",
        ],
        cwd=str(WEB_DIR),
        env=env,
        stdout=web_log,
        stderr=subprocess.STDOUT,
    )

    report: dict[str, Any] = {
        "api_url": f"http://127.0.0.1:{api_port}",
        "web_url": f"http://127.0.0.1:{web_port}",
        "viewports": {},
        "interactions": {},
        "console_errors": [],
        "page_errors": [],
        "failed_requests": [],
        "screenshots": [],
    }

    try:
        _wait_http_ok(f"http://127.0.0.1:{api_port}/health", timeout_s=25.0, proc=api_proc)
        _wait_http_ok(f"http://127.0.0.1:{web_port}/", timeout_s=25.0, proc=web_proc)

        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl"],
            )

            # 1. Desktop 1440x900 full flow & screenshots
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            context.add_init_script(f"window.__PHEROMONE_API_BASE__ = 'http://127.0.0.1:{api_port}';")
            page = context.new_page()

            page.on("console", lambda m: report["console_errors"].append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda err: report["page_errors"].append(str(err)))
            page.on(
                "response",
                lambda r: report["failed_requests"].append(f"{r.status} {r.url}")
                if r.status >= 400 and "favicon" not in r.url
                else None,
            )

            # Home top -> mid -> end
            page.goto(f"http://127.0.0.1:{web_port}/", wait_until="networkidle")
            page.wait_for_timeout(800)
            assert page.locator("h1").is_visible()
            overflow_home = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
            report["viewports"]["desktop_1440_home_overflow"] = overflow_home

            # Sample rAF FPS on Home 3D stage
            fps = page.evaluate(
                """() => new Promise(resolve => {
                    let count = 0;
                    const t0 = performance.now();
                    function step() {
                        count++;
                        if (performance.now() - t0 >= 1000) {
                            resolve(Math.round((count * 1000) / (performance.now() - t0)));
                        } else {
                            requestAnimationFrame(step);
                        }
                    }
                    requestAnimationFrame(step);
                })"""
            )
            report["interactions"]["home_1440_fps"] = fps

            shot_home_top = SHOTS_DIR / "home_top_1440.png"
            page.screenshot(path=str(shot_home_top))
            report["screenshots"].append(str(shot_home_top.relative_to(ROOT)).replace("\\", "/"))

            # Test Hero 3D Matrix & 2D Grid spatial navigator toggle (tubaozkan.com inspired)
            page.get_by_role("button", name="3D Matrix").click()
            page.wait_for_timeout(300)
            matrix_ok = "Explore module" in page.inner_text("body")
            shot_matrix = SHOTS_DIR / "home_matrix_1440.png"
            page.screenshot(path=str(shot_matrix))
            report["screenshots"].append(str(shot_matrix.relative_to(ROOT)).replace("\\", "/"))
            page.get_by_role("button", name="City 3D").click()
            page.wait_for_timeout(200)
            report["interactions"]["hero_spatial_matrix_ok"] = bool(matrix_ok)

            # Scroll to Act 04 and test Next decision button
            page.locator("#act-04").scroll_into_view_if_needed()
            page.wait_for_timeout(600)
            before_step = page.locator("#act-04").inner_text()
            page.get_by_role("button", name="Next decision").click()
            page.wait_for_timeout(200)
            after_step = page.locator("#act-04").inner_text()
            report["interactions"]["act04_decision_step_changed"] = before_step != after_step
            shot_home_mid = SHOTS_DIR / "home_mid_act04_1440.png"
            page.screenshot(path=str(shot_home_mid))
            report["screenshots"].append(str(shot_home_mid.relative_to(ROOT)).replace("\\", "/"))

            # Scroll to Act 08
            page.locator("#act-08").scroll_into_view_if_needed()
            page.wait_for_timeout(500)
            shot_home_end = SHOTS_DIR / "home_end_1440.png"
            page.screenshot(path=str(shot_home_end))
            report["screenshots"].append(str(shot_home_end.relative_to(ROOT)).replace("\\", "/"))

            # Navigate via CTA -> /lab (Wait: Lab connects to offline 8000 default unless VITE_API_BASE_URL set, or let's verify live API badge)
            page.goto(f"http://127.0.0.1:{web_port}/lab", wait_until="networkidle")
            page.wait_for_timeout(800)
            # Keep functional SSE/control checks independent of software WebGL load.
            # Real WebGL is measured above and restored for the lab capture below.
            page.get_by_label("Render quality preset").select_option("2d")

            # Check algorithm controls visibility toggle (acs vs as vs hybrid_aco)
            algo_sel = page.get_by_label("Algorithm")
            algo_sel.select_option("as")
            page.wait_for_timeout(150)
            as_hides_q0 = "q0 & xi are inactive" in page.inner_text("body")
            algo_sel.select_option("acs")
            page.wait_for_timeout(150)
            acs_locks_alpha = page.get_by_label("alpha (locked)").is_disabled()
            algo_sel.select_option("hybrid_aco")
            page.wait_for_timeout(150)
            report["interactions"]["algo_controls_toggle_ok"] = bool(as_hides_q0 and acs_locks_alpha)

            # Test scrubber, Reset, and Next Iter
            page.get_by_role("button", name="Reset").click()
            page.wait_for_timeout(150)
            page.get_by_role("button", name="Next Iter").click()
            page.wait_for_timeout(200)

            # Test Custom Scenario Editor tab + LIVE SOLVE of generated custom scenario (verifies depot_id === node[0].original_id end-to-end)
            page.get_by_role("button", name="Editor").click()
            page.wait_for_timeout(200)
            page.get_by_role("button", name="Gen Clustered (16)").click()
            page.wait_for_timeout(200)
            report["interactions"]["editor_generated_custom"] = "custom-scenario-16c" in page.inner_text("body")
            live_btn = page.get_by_role("button", name="Run Live Solve")
            report["interactions"]["live_api_connected_in_lab"] = live_btn.is_enabled()
            if live_btn.is_enabled():
                page.get_by_label("Iters (1–500)").fill("6")
                live_btn.click()
                page.wait_for_function(
                    "() => !document.body.innerText.includes('Solving...') && document.body.innerText.includes('Run finished')",
                    timeout=20000,
                )
                page.wait_for_timeout(250)
            report["interactions"]["generated_custom_live_solve_ok"] = (
                "custom-scenario-16c" in page.inner_text("body")
                and "Validated incumbent" in page.inner_text("body")
                and "PASS" in page.inner_text("body")
            )

            # Reset to tiny-6 and test LIVE SOLVE via FastAPI + SSE!
            page.get_by_label("Benchmark / Synthetic Instance").select_option("tiny-6")
            page.get_by_label("Iters (1–500)").fill("12")
            page.wait_for_timeout(200)
            if live_btn.is_enabled():
                live_btn.click()
                page.wait_for_function(
                    "() => !document.body.innerText.includes('Solving...') && document.body.innerText.includes('Run finished')",
                    timeout=20000,
                )
                page.wait_for_timeout(300)
            body_after_tiny = page.inner_text("body")
            report["interactions"]["live_solve_completed_in_browser"] = (
                "Run finished" in body_after_tiny
                and "Validated incumbent" in body_after_tiny
                and "PASS" in body_after_tiny
            )

            # Test cancellation on a longer run (A-n32-k5, 120 iters)
            if page.get_by_role("button", name="Run Live Solve").is_enabled():
                page.get_by_label("Benchmark / Synthetic Instance").select_option("A-n32-k5")
                page.get_by_label("Iters (1–500)").fill("120")
                page.get_by_role("button", name="Run Live Solve").click()
                cancel_btn = page.get_by_role("button", name="Cancel")
                cancel_btn.wait_for(state="visible", timeout=5000)
                cancel_btn.click()
                page.wait_for_function(
                    "() => !document.body.innerText.includes('Solving...')",
                    timeout=30000,
                )
                page.wait_for_timeout(300)
                report["interactions"]["cancel_live_run_ok"] = "cancelled" in page.content().lower() or page.get_by_role("button", name="Run Live Solve").is_enabled()

            page.get_by_label("Benchmark / Synthetic Instance").select_option("tiny-6")
            page.wait_for_timeout(200)
            page.get_by_role("button", name="Compare").click()
            page.wait_for_timeout(200)
            report["interactions"]["compare_tab_rendered"] = "Side-by-Side Convergence" in page.content()
            page.get_by_label("Render quality preset").select_option("balanced")
            page.get_by_role("button", name="Routes", exact=True).click()
            page.wait_for_timeout(300)

            shot_lab = SHOTS_DIR / "lab_1440.png"
            page.screenshot(path=str(shot_lab))
            report["screenshots"].append(str(shot_lab.relative_to(ROOT)).replace("\\", "/"))

            # Test 2D Accessible Quality Preset switch
            page.get_by_label("Render quality preset").select_option("2d")
            page.wait_for_timeout(350)
            shot_lab_2d = SHOTS_DIR / "lab_2d_accessible_1440.png"
            page.screenshot(path=str(shot_lab_2d))
            report["screenshots"].append(str(shot_lab_2d.relative_to(ROOT)).replace("\\", "/"))
            page.get_by_label("Render quality preset").select_option("balanced")
            page.wait_for_timeout(350)

            # Research route
            page.goto(f"http://127.0.0.1:{web_port}/research", wait_until="networkidle")
            page.wait_for_timeout(500)
            shot_res_top = SHOTS_DIR / "research_top_1440.png"
            page.screenshot(path=str(shot_res_top))
            report["screenshots"].append(str(shot_res_top.relative_to(ROOT)).replace("\\", "/"))
            res_text_top = page.inner_text("body")
            expected_runs = sum(json.loads((ROOT / "artifacts" / "benchmarks" / "summary.json").read_text(encoding="utf-8"))["counts"].values())
            res_ok = page.get_by_role("heading", name="A result you can inspect.", exact=True).is_visible() and str(expected_runs) in res_text_top.replace(",", "")
            page.get_by_role("tab", name="Fig 4 · Ablations").click()
            page.wait_for_timeout(200)
            page.get_by_role("button", name="Equal Wall-Clock").click()
            page.wait_for_timeout(200)
            res_text = page.inner_text("body")
            report["interactions"]["research_loaded"] = bool(res_ok and ("B-n31-k5" in res_text or "M-n101-k10" in res_text))
            shot_res = SHOTS_DIR / "research_1440.png"
            page.screenshot(path=str(shot_res))
            report["screenshots"].append(str(shot_res.relative_to(ROOT)).replace("\\", "/"))

            # Presenter route (?chapter=4 interactive + ?chapter=18)
            page.goto(f"http://127.0.0.1:{web_port}/present?chapter=4", wait_until="networkidle")
            page.wait_for_timeout(600)
            page.get_by_role("tab", name="Interactive").click()
            page.wait_for_timeout(200)
            sandbox_ok = "MASKED" in page.inner_text("body") and "51.43%" in page.inner_text("body")
            page.get_by_role("tab", name="Equations").click()
            page.wait_for_timeout(200)
            page.keyboard.press("?")
            page.wait_for_timeout(200)
            help_visible = page.get_by_text("Presenter keyboard controls").is_visible()
            page.keyboard.press("Escape")
            page.wait_for_timeout(200)
            report["interactions"]["presenter_ch4_help_ok"] = bool(help_visible and sandbox_ok)
            shot_pres = SHOTS_DIR / "present_ch4_1440.png"
            page.screenshot(path=str(shot_pres))
            report["screenshots"].append(str(shot_pres.relative_to(ROOT)).replace("\\", "/"))

            page.goto(f"http://127.0.0.1:{web_port}/present?chapter=18", wait_until="networkidle")
            page.wait_for_timeout(500)
            ch18_ok = "18 / 18" in page.inner_text("body")
            page.get_by_role("button", name="Open 18-chapter matrix").click()
            page.wait_for_timeout(200)
            matrix_drawer_ok = "18 chapters. One argument." in page.inner_text("body")
            page.keyboard.press("Escape")
            page.wait_for_timeout(200)
            report["interactions"]["presenter_18_chapters_ok"] = bool(ch18_ok and matrix_drawer_ok)

            # Docs route
            page.goto(f"http://127.0.0.1:{web_port}/docs", wait_until="networkidle")
            page.wait_for_timeout(350)
            report["interactions"]["docs_loaded"] = (
                "Reproduce the work." in page.locator("h1").inner_text()
                and "Local Full-Stack Launch Commands" in page.inner_text("body")
                and "python -m uvicorn" in page.inner_text("body")
            )
            shot_docs = SHOTS_DIR / "docs_1440.png"
            page.screenshot(path=str(shot_docs))
            report["screenshots"].append(str(shot_docs.relative_to(ROOT)).replace("\\", "/"))

            # 2. Check all 5 routes across all 6 desktop, tablet & mobile viewports for overflow
            for vw, vh, label in [
                (1920, 1080, "1920x1080"),
                (1440, 900, "1440x900"),
                (1280, 800, "1280x800"),
                (768, 1024, "768x1024"),
                (390, 844, "390x844"),
                (360, 800, "360x800"),
            ]:
                page.set_viewport_size({"width": vw, "height": vh})
                route_ov: dict[str, bool] = {}
                for rname, rpath in [
                    ("home", "/"),
                    ("lab", "/lab"),
                    ("research", "/research"),
                    ("present_ch4", "/present?chapter=4"),
                    ("docs", "/docs"),
                ]:
                    page.goto(f"http://127.0.0.1:{web_port}{rpath}", wait_until="networkidle")
                    page.wait_for_timeout(300)
                    route_ov[f"{rname}_overflow"] = page.evaluate(
                        "document.documentElement.scrollWidth > window.innerWidth"
                    )
                report["viewports"][label] = route_ov
                if label == "360x800":
                    page.goto(f"http://127.0.0.1:{web_port}/", wait_until="networkidle")
                    page.wait_for_timeout(350)
                    sh = SHOTS_DIR / "home_mobile_360.png"
                    page.screenshot(path=str(sh))
                    report["screenshots"].append(str(sh.relative_to(ROOT)).replace("\\", "/"))
                    page.goto(f"http://127.0.0.1:{web_port}/present?chapter=4", wait_until="networkidle")
                    page.wait_for_timeout(350)
                    shp = SHOTS_DIR / "present_ch4_mobile_360.png"
                    page.screenshot(path=str(shp))
                    report["screenshots"].append(str(shp.relative_to(ROOT)).replace("\\", "/"))
                if label == "390x844":
                    page.goto(f"http://127.0.0.1:{web_port}/lab", wait_until="networkidle")
                    page.wait_for_timeout(350)
                    sh = SHOTS_DIR / "lab_mobile_390.png"
                    page.screenshot(path=str(sh))
                    report["screenshots"].append(str(sh.relative_to(ROOT)).replace("\\", "/"))

            # 3. Verify prefers-reduced-motion context
            rm_ctx = browser.new_context(viewport={"width": 1280, "height": 800}, reduced_motion="reduce")
            rm_ctx.add_init_script(f"window.__PHEROMONE_API_BASE__ = 'http://127.0.0.1:{api_port}';")
            rm_page = rm_ctx.new_page()
            rm_page.goto(f"http://127.0.0.1:{web_port}/", wait_until="networkidle")
            rm_page.wait_for_timeout(300)
            report["interactions"]["reduced_motion_loaded"] = rm_page.locator("h1").is_visible()
            rm_ctx.close()

            context.close()
            browser.close()

    except Exception as error:
        report["exception"] = str(error)
        raise
    finally:
        (OUT_DIR / "browser_qa_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        for p_proc in (api_proc, web_proc):
            try:
                if sys.platform == "win32":
                    subprocess.run(["taskkill", "/F", "/T", "/PID", str(p_proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                else:
                    p_proc.terminate()
            except Exception:
                pass
        api_log.close()
        web_log.close()

    (OUT_DIR / "browser_qa_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    assert not report["console_errors"], f"Console errors: {report['console_errors']}"
    assert not report["page_errors"], f"Page errors: {report['page_errors']}"
    assert not report["failed_requests"], f"Failed requests: {report['failed_requests']}"
    failed_checks = [k for k, v in report["interactions"].items() if v is False]
    assert not failed_checks, f"Failed interaction checks: {failed_checks}"
    for vp_name, vp_val in report["viewports"].items():
        if isinstance(vp_val, dict):
            bad_ov = [k for k, v in vp_val.items() if v]
            assert not bad_ov, f"Horizontal overflow on {vp_name}: {bad_ov}"
        else:
            assert not vp_val, f"Horizontal overflow on {vp_name}"
    return 0


if __name__ == "__main__":
    sys.exit(main())
