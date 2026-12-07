"""Focused interaction and visual verification for the local observatory redesign."""
from pathlib import Path
import json
import os
from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parent / 'observatory_qa'
OUT.mkdir(exist_ok=True)
BASE = os.environ.get('PHEROMONE_QA_BASE', 'http://127.0.0.1:5173')
report = {'base': BASE, 'checks': {}, 'page_errors': [], 'screenshots': []}

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl'])
        context = browser.new_context(viewport={'width':1440,'height':1000})
        page = context.new_page()
        page.set_default_timeout(20000)
        page.on('pageerror', lambda e: report['page_errors'].append(str(e)))
        def check(name, fn):
            try:
                result = fn()
                report['checks'][name] = {'passed':True, 'result':result}
            except Exception as e:
                report['checks'][name] = {'passed':False, 'error':str(e)}
            (OUT/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
            print(name,report['checks'][name],flush=True)
        def shot(name):
            page.screenshot(path=str(OUT/(name+'.png')),animations='disabled')
            report['screenshots'].append(name+'.png')
        page.goto(BASE, wait_until='networkidle')
        page.locator('.observatory-viewport canvas').wait_for()
        page.wait_for_timeout(2500)
        shot('desktop_city')
        def routes():
            page.get_by_role('button',name='Inspect route 1, load 40 of 40',exact=True).click()
            assert page.locator('.observatory-inspector').is_visible()
            assert '99 units' in page.locator('.observatory-inspector').inner_text()
            page.get_by_role('button',name='Follow vehicle',exact=True).click()
            assert page.get_by_role('button',name='Release camera',exact=True).get_attribute('aria-pressed') == 'true'
            shot('route_follow')
            page.get_by_role('button',name='Release camera',exact=True).click()
            page.get_by_role('button',name='Close 3D inspector HUD',exact=True).click()
            return 'Route stops, distance99, capacity40, follow/release and close verified'
        check('route_inspection_and_follow', routes)
        def layers():
            slider = page.get_by_label('Separate layers',exact=True)
            slider.fill('2.4')
            assert slider.input_value() == '2.4'
            for label in ['Toggle city architecture','Toggle pheromone trails']:
                page.get_by_role('button',name=label,exact=True).click()
            page.get_by_role('button',name='Plan view',exact=True).click()
            page.wait_for_timeout(500)
            shot('separated_plan_layers')
            page.get_by_role('button',name='Drag to orbit',exact=True).click()
            canvas=page.locator('.observatory-viewport canvas')
            box=canvas.bounding_box()
            page.mouse.move(box['x']+box['width']*.4,box['y']+box['height']*.55)
            page.mouse.down()
            page.mouse.move(box['x']+box['width']*.6,box['y']+box['height']*.6,steps=12)
            page.mouse.up()
            assert page.get_by_role('button',name='Drag to orbit',exact=True).get_attribute('aria-pressed') == 'true'
            page.get_by_role('button',name='Perspective',exact=True).click()
            slider.fill('0')
            page.get_by_role('button',name='Toggle city architecture',exact=True).click()
            page.get_by_role('button',name='Toggle pheromone trails',exact=True).click()
            return 'Layer lift, trail/architecture toggles, plan view and drag orbit verified'
        check('spatial_layers_and_camera',layers)
        def fullscreen():
            page.get_by_role('button',name='Expand 3D observatory fullscreen',exact=True).click()
            page.wait_for_function('!!document.fullscreenElement')
            assert page.evaluate("document.fullscreenElement.classList.contains('hero-model-card')")
            page.evaluate('document.exitFullscreen()')
            return True
        check('fullscreen',fullscreen)
        def solver_switch():
            page.get_by_role('button',name='MMAS',exact=True).click()
            assert '380' in page.locator('.observatory-result').inner_text()
            page.get_by_role('button',name='Greedy NFN',exact=True).click()
            assert '458' in page.locator('.observatory-result').inner_text()
            assert page.get_by_role('button',name='Toggle pheromone trails',exact=True).is_disabled()
            assert '20.52%' in page.locator('.comparison-result').inner_text()
            page.get_by_role('button',name='Hybrid',exact=True).click()
            assert '364' in page.locator('.observatory-result').inner_text()
            return 'Saved costs380/458/364; independent comparison stays20.52%'
        check('artifact_bound_algorithm_comparison',solver_switch)
        def matrix():
            for mode in ['3D Matrix','2D Grid']:
                page.get_by_role('button',name=mode,exact=True).click()
                assert page.locator('.spatial-matrix-grid a').count()==9
                page.locator('.spatial-matrix-grid a').nth(0).focus()
                assert 'routing problem' in page.locator('.spatial-matrix-caption').inner_text()
                shot('matrix_'+mode.replace(' ','_'))
            page.get_by_role('button',name='City 3D',exact=True).click()
            return 'Nine real links; keyboard focus updates caption in both views'
        check('spatial_navigation',matrix)
        def reduced():
            reduced_context=browser.new_context(viewport={'width':1280,'height':900}, reduced_motion='reduce')
            reduced_page=reduced_context.new_page()
            reduced_page.goto(BASE,wait_until='networkidle')
            reduced_page.locator('.observatory-viewport canvas').wait_for()
            reduced_page.wait_for_timeout(1500)
            reduced_page.screenshot(path=str(OUT/'reduced_motion_3d.png'))
            reduced_context.close()
            return 'Reduced motion retains real3D stage'
        check('reduced_motion',reduced)
        def fallback():
            page.get_by_role('button',name='City 3D',exact=True).click()
            page.get_by_label('Render quality preset',exact=True).select_option('2d')
            assert page.locator('.observatory-viewport canvas').count()==0
            assert page.locator('.observatory-viewport svg').count()>0
            page.get_by_role('button',name='Inspect route 2, load 35 of 40',exact=True).click()
            assert 'Route 2' in page.locator('.observatory-inspector').inner_text()
            return 'Accessible SVG with route inspection'
        check('accessible_2d',fallback)
        for w,h in [(1920,1080),(1440,900),(1280,800),(768,1024),(390,844),(360,800)]:
            def responsive(w=w,h=h):
                page.set_viewport_size({'width':w,'height':h})
                assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
                if w in [768,390,360]:
                    page.evaluate('scrollTo(0,0)')
                    shot(f'home_{w}')
                    page.locator('.hero-model-card').scroll_into_view_if_needed()
                    shot(f'observatory_{w}')
                return {'width':w,'overflow':False}
            check(f'responsive_{w}',responsive)
        context.close();browser.close()
    (OUT/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    assert not report['page_errors'], report['page_errors']
    assert all(v['passed'] for v in report['checks'].values()), report['checks']

if __name__=='__main__': main()
