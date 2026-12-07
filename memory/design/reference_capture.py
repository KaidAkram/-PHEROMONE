"""Read-only reference inspection. Writes only memory/design/reference_* artifacts."""
from pathlib import Path
import json
import time
from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parent
OUT.mkdir(parents=True, exist_ok=True)
report = {"reference": "https://tubaozkan.com/", "pages": []}

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--disable-gpu"])
    report["browser_version"] = browser.version
    page = browser.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    for slug, url in [("home", "https://tubaozkan.com/"), ("point_of_view", "https://tubaozkan.com/point-of-view"), ("featured", "https://tubaozkan.com/featured")]:
        print(f"Opening {url}", flush=True)
        response = page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(3000)
        page.screenshot(path=str(OUT / f"reference_{slug}_1440.png"), full_page=True, timeout=60000)
        item = {"url": page.url, "http_status": response.status if response else None,
                "title": page.title(), "viewport": {"width": 1440, "height": 1000},
                "text": page.locator("body").inner_text(timeout=20000),
                "screenshot": str(OUT / f"reference_{slug}_1440.png")}
        item["styles"] = page.evaluate("""() => {
          const visible = e => !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length);
          const record = e => {const s=getComputedStyle(e);const r=e.getBoundingClientRect();return {tag:e.tagName,text:e.innerText?.slice(0,240),fontFamily:s.fontFamily,fontSize:s.fontSize,fontWeight:s.fontWeight,lineHeight:s.lineHeight,letterSpacing:s.letterSpacing,color:s.color,background:s.backgroundColor,border:s.border,borderRadius:s.borderRadius,position:s.position,x:r.x,y:r.y,width:r.width,height:r.height};};
          const selectors=['body','header','nav','main','h1','h2','h3','p','button','a'];
          return Object.fromEntries(selectors.map(sel=>[sel,[...document.querySelectorAll(sel)].filter(visible).slice(0,20).map(record)]));
        }""")
        item["links"] = page.locator("a").evaluate_all("els=>els.map(e=>({text:e.innerText,href:e.href,aria:e.getAttribute('aria-label')}))")
        item["buttons"] = page.locator("button").evaluate_all("els=>els.map(e=>({text:e.innerText,aria:e.getAttribute('aria-label')}))")
        item["canvas_count"] = page.locator("canvas").count()
        report["pages"].append(item)
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto("https://tubaozkan.com/", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(1500)
    page.screenshot(path=str(OUT / "reference_home_390.png"), full_page=True, timeout=60000)
    report["mobile_home_screenshot"] = str(OUT / "reference_home_390.png")
    report["page_errors"] = errors
    browser.close()

(OUT / "reference_inspection.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps({"pages": [{"url": r["url"], "status": r["http_status"], "title": r["title"], "canvas_count": r["canvas_count"]} for r in report["pages"]], "page_errors": errors}, indent=2), flush=True)
