"""Targeted presenter interaction checks against the existing local Vite server."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parent
BASE = "http://127.0.0.1:5173"


def main():
    report = {"checks": {}, "console_errors": [], "page_errors": []}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl"])
        context = browser.new_context(viewport={"width": 1440, "height": 1000}, reduced_motion="reduce")
        page = context.new_page()
        page.set_default_timeout(30000)
        page.on("pageerror", lambda e: report["page_errors"].append(str(e)))
        page.on("console", lambda msg: report["console_errors"].append(msg.text) if msg.type == "error" else None)
        try:
            page.goto(BASE + "/present?chapter=1", wait_until="networkidle")
            page.get_by_label("Inspect presenter customer").wait_for()
            page.get_by_label("Inspect presenter customer").select_option("3")
            assert "Customer #3" in page.locator(".presenter-selection-detail").inner_text()
            page.get_by_role("button", name="Focus", exact=True).click()
            page.get_by_role("button", name="Plan", exact=True).click()
            assert page.get_by_role("button", name="Plan", exact=True).get_attribute("aria-pressed") == "true"
            page.get_by_role("button", name="Zoom presenter scene in").click()
            page.get_by_role("button", name="Reset presenter camera").click()
            report["checks"]["customer_and_camera"] = True
            page.get_by_label("Inspect presenter route").select_option("0")
            detail = page.locator(".presenter-selection-detail").inner_text()
            assert "Route R1" in detail and "load" in detail
            page.get_by_role("button", name="Follow truck", exact=True).click()
            assert page.get_by_role("button", name="Exit follow", exact=True).is_visible()
            page.get_by_role("button", name="Exit follow", exact=True).click()
            page.get_by_role("button", name="Clear presenter selection").click()
            report["checks"]["route_inspection"] = True
            page.locator(".presenter-scene-layers summary").click()
            page.get_by_label("Customer demand labels", exact=True).check()
            page.get_by_label("Architectural city", exact=True).uncheck()
            page.get_by_label("Architectural city", exact=True).check()
            page.locator(".presenter-scene-layers summary").click()
            page.get_by_role("button", name="Event replay", exact=True).click()
            slider = page.get_by_role("slider", name="Presenter recorded event", exact=True)
            slider.fill("2")
            assert slider.input_value() == "2"
            page.get_by_role("button", name="Next recorded event", exact=True).click()
            assert slider.input_value() == "3"
            page.get_by_role("button", name="Previous recorded event", exact=True).click()
            assert slider.input_value() == "2"
            page.get_by_role("button", name="Saved result", exact=True).click()
            assert "ARCHIVED SOLUTION EXAMPLE" in page.locator(".presenter-stage-caption").inner_text()
            report["checks"]["layers_and_exact_event_steps"] = True
            page.screenshot(path=str(OUT / "presenter_desktop.png"), full_page=True, animations="disabled")

            page.goto(BASE + "/present?chapter=4", wait_until="networkidle")
            page.get_by_role("tab", name="Interactive", exact=True).click()
            assert "51.43%" in page.locator(".presenter-theory-content").inner_text()
            assert page.get_by_role("slider", name="Presenter recorded event", exact=True).is_disabled()
            assert "seq 7" in page.locator(".presenter-pinned-decision").inner_text()
            report["checks"]["teaching_snapshot_preserved"] = True
            page.get_by_label("Inspect presenter customer").select_option("3")
            page.get_by_role("button", name="Focus", exact=True).click()
            page.get_by_role("button", name="Explore", exact=True).click()
            report["checks"]["paused_teaching_camera"] = True

            page.goto(BASE + "/present?chapter=1", wait_until="networkidle")
            page.get_by_label("Render quality preset", exact=True).select_option("2d")
            assert page.get_by_role("button", name="Plan", exact=True).is_disabled()
            page.get_by_label("Inspect presenter customer").select_option("2")
            assert "Customer #2" in page.locator(".presenter-selection-detail").inner_text()
            report["checks"]["accessible_2d_selection"] = True

            for width, height in [(390, 844), (768, 1024)]:
                page.set_viewport_size({"width": width, "height": height})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"Overflow at {width}"
                report["checks"][f"no_overflow_{width}"] = True
                page.screenshot(path=str(OUT / f"presenter_{width}.png"), full_page=True, animations="disabled")
        finally:
            (OUT / "qa_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
            browser.close()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
