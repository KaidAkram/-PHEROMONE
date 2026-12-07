from pathlib import Path
import json
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright

out=Path(__file__).resolve().parent/'assets'
manifest=json.loads((out/'capture_manifest.json').read_text(encoding='utf-8'))
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,args=['--use-gl=angle','--use-angle=swiftshader','--enable-webgl'])
    page=browser.new_page(viewport={'width':1440,'height':1050},device_scale_factor=2,reduced_motion='reduce')
    page.goto('http://127.0.0.1:5173/present?chapter=1',wait_until='networkidle')
    page.locator('.presenter-model canvas').wait_for();page.wait_for_timeout(900)
    for name,selector,note in [('presenter_model','.presenter-model','City18 saved baseline solution, NFN seed0 cost458'),('presenter_toolbar','.presenter-scene-toolbar','Camera and layer instruments'),('presenter_replay','.presenter-replay-instrument','Actual saved-result and event-replay controls')]:
        target=page.locator(selector);target.scroll_into_view_if_needed();page.mouse.move(4,4)
        target.screenshot(path=str(out/(name+'.png')),animations='disabled')
        manifest['screenshots'][name]={'url':page.url,'file':name+'.png','note':note,'captured_at_utc':datetime.now(timezone.utc).isoformat()}
    browser.close()
(out/'capture_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
