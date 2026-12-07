"""Read-only scene QA on the running local app, including actual rendered camera changes."""
from io import BytesIO
from pathlib import Path
import json
import os
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'memory/scene_upgrade/qa'
BASE=os.environ.get('PHEROMONE_QA_BASE','http://127.0.0.1:5173')

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    report={'base':BASE,'checks':{},'page_errors':[],'console_errors':[]}
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=['--use-gl=angle','--use-angle=swiftshader','--enable-webgl'])
        context=browser.new_context(viewport={'width':1600,'height':1100},reduced_motion='reduce')
        page=context.new_page();page.set_default_timeout(20000)
        page.on('pageerror',lambda e:report['page_errors'].append(str(e)))
        page.on('console',lambda m:report['console_errors'].append(m.text) if m.type=='error' else None)
        def check(name,fn):
            try:report['checks'][name]={'passed':True,'result':fn()}
            except Exception as error:report['checks'][name]={'passed':False,'error':str(error)}
            (OUT/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
            print(name,report['checks'][name],flush=True)
        def frame(canvas):
            page.wait_for_timeout(250)
            return Image.open(BytesIO(canvas.screenshot())).convert('RGB')
        def changed(a,b):
            assert a.size==b.size,(a.size,b.size)
            diff=ImageChops.difference(a,b).convert('L')
            return round(sum(v>18 for v in diff.tobytes())/(a.width*a.height),5)
        def home():
            page.goto(BASE+'/',wait_until='networkidle')
            canvas=page.locator('.observatory-viewport canvas');canvas.wait_for()
            page.wait_for_timeout(1600)
            assert page.get_by_role('button',name='Explore 3D',exact=True).get_attribute('aria-pressed')=='true'
            original=frame(canvas)
            page.get_by_role('button',name='Zoom in city',exact=True).click()
            zoom_delta=changed(original,frame(canvas));assert zoom_delta>.02,zoom_delta
            page.get_by_role('button',name='Reset city view',exact=True).click()
            reset_delta=changed(original,frame(canvas));assert reset_delta<.03,reset_delta
            page.get_by_label('Inspect a city customer',exact=True).select_option('2')
            assert 'Customer 2' in page.locator('.observatory-inspector').inner_text()
            selected=frame(canvas)
            page.get_by_role('button',name='Focus selected',exact=True).click()
            focus_delta=changed(selected,frame(canvas));assert focus_delta>.03,focus_delta
            page.screenshot(path=str(OUT/'home_customer_focus.png'))
            page.get_by_role('button',name='Reset city view',exact=True).click()
            before=frame(canvas);box=canvas.bounding_box()
            page.mouse.move(box['x']+box['width']*.37,box['y']+box['height']*.45);page.mouse.down()
            page.mouse.move(box['x']+box['width']*.55,box['y']+box['height']*.55,steps=12);page.mouse.up()
            drag_delta=changed(before,frame(canvas));assert drag_delta>.03,drag_delta
            assert page.locator('.observatory-inspector').count()==0,'Dragging selected a scene object'
            page.get_by_role('button',name='Reset city view',exact=True).click()
            page.get_by_role('button',name='Inspect route 1, load 40 of 40',exact=True).click()
            route=frame(canvas)
            page.get_by_role('button',name='Follow vehicle',exact=True).click()
            follow_delta=changed(route,frame(canvas));assert follow_delta>.03,follow_delta
            page.get_by_role('button',name='Release camera',exact=True).click()
            page.get_by_label('Separate layers',exact=True).fill('2.4')
            assert '364' in page.locator('.observatory-result').inner_text()
            page.get_by_role('button',name='Toggle customer labels',exact=True).click()
            page.get_by_label('Illustrative fleet pace',exact=True).select_option('2')
            page.screenshot(path=str(OUT/'home_lifted_routes.png'))
            page.get_by_role('button',name='Reset city view',exact=True).click()
            page.screenshot(path=str(OUT/'home_desktop.png'))
            page.get_by_role('button',name='Expand 3D observatory fullscreen',exact=True).click()
            page.wait_for_function('!!document.fullscreenElement')
            page.evaluate('document.exitFullscreen()')
            page.get_by_role('button',name='MMAS',exact=True).click();assert '380' in page.locator('.observatory-result').inner_text()
            page.get_by_role('button',name='Greedy NFN',exact=True).click();assert '458' in page.locator('.observatory-result').inner_text()
            page.get_by_role('button',name='Hybrid',exact=True).click();assert '364' in page.locator('.observatory-result').inner_text()
            return {'zoom_changed_fraction':zoom_delta,'reset_difference':reset_delta,'focus_changed_fraction':focus_delta,'drag_changed_fraction':drag_delta,'follow_changed_fraction':follow_delta}
        check('home_camera_and_selection_rendering',home)
        def presenter():
            page.goto(BASE+'/present?chapter=1',wait_until='networkidle')
            canvas=page.locator('.presenter-model canvas');canvas.wait_for();page.wait_for_timeout(700)
            before=frame(canvas)
            page.get_by_role('button',name='Zoom presenter scene in',exact=True).click()
            zoom_delta=changed(before,frame(canvas));assert zoom_delta>.02,zoom_delta
            page.get_by_role('button',name='Reset presenter camera',exact=True).click()
            page.get_by_label('Inspect presenter customer',exact=True).select_option('3')
            before=frame(canvas);page.get_by_role('button',name='Focus',exact=True).click()
            focus_delta=changed(before,frame(canvas));assert focus_delta>.03,focus_delta
            page.get_by_role('button',name='Reset presenter camera',exact=True).click()
            page.get_by_role('button',name='Event replay',exact=True).click()
            slider=page.get_by_role('slider',name='Presenter recorded event',exact=True)
            slider.fill('2');page.get_by_role('button',name='Next recorded event',exact=True).click();assert slider.input_value()=='3'
            page.get_by_role('button',name='Previous recorded event',exact=True).click();assert slider.input_value()=='2'
            page.get_by_role('button',name='Saved result',exact=True).click()
            page.screenshot(path=str(OUT/'presenter_desktop.png'))
            page.goto(BASE+'/present?chapter=4',wait_until='networkidle')
            page.get_by_role('tab',name='Interactive',exact=True).click()
            assert '51.43%' in page.locator('.presenter-theory-content').inner_text()
            assert page.get_by_role('slider',name='Presenter recorded event',exact=True).is_disabled()
            return {'zoom_changed_fraction':zoom_delta,'focus_changed_fraction':focus_delta,'exact_event_steps':True,'teaching_decision_preserved':True}
        check('presenter_rendered_camera_and_exact_replay',presenter)
        def fallback():
            page.goto(BASE+'/',wait_until='networkidle')
            page.get_by_label('Render quality preset',exact=True).select_option('2d')
            assert not page.locator('.observatory-viewport canvas').count()
            assert not page.get_by_role('button',name='Zoom in city',exact=True).count()
            page.get_by_label('Inspect a city customer',exact=True).select_option('4')
            assert 'Customer 4' in page.locator('.observatory-inspector').inner_text()
            return True
        check('accessible_fallback',fallback)
        def paused_rendering():
            active_context=browser.new_context(viewport={'width':1440,'height':1000},reduced_motion='no-preference')
            active_context.add_init_script('''window.__sceneDraws=0;
              for(const kind of [WebGLRenderingContext,WebGL2RenderingContext]) {
                for(const name of ['drawElements','drawArrays','drawElementsInstanced','drawArraysInstanced']) {
                  const original=kind.prototype[name];if(!original)continue;
                  kind.prototype[name]=function(...args){window.__sceneDraws++;return original.apply(this,args)};
                }
              }''')
            active=active_context.new_page();active.goto(BASE+'/',wait_until='networkidle')
            active.locator('.observatory-viewport canvas').wait_for();active.wait_for_timeout(1500)
            def draws():
                start=active.evaluate('window.__sceneDraws');active.wait_for_timeout(400)
                return active.evaluate('window.__sceneDraws')-start
            running=draws();assert running>10,running
            active.get_by_role('button',name='Pause 3D fleet animation',exact=True).click()
            active.mouse.move(5,5);active.wait_for_timeout(1500)
            paused=draws();assert paused < running*.25,(running,paused)
            active.get_by_role('button',name='Auto rotate city',exact=True).click();active.wait_for_timeout(400)
            rotating=draws();assert rotating>10,rotating
            active_context.close()
            return {'draw_calls_400ms_running':running,'draw_calls_400ms_paused':paused,'draw_calls_400ms_auto_orbit':rotating}
        check('paused_scene_stops_continuous_rendering',paused_rendering)
        for width,height in [(1920,1080),(1440,900),(1280,800),(768,1024),(390,844),(360,800)]:
            def responsive(width=width,height=height):
                page.set_viewport_size({'width':width,'height':height})
                for route in ['/','/present?chapter=1']:
                    page.goto(BASE+route,wait_until='networkidle')
                    page.locator('h1').wait_for()
                    assert not page.evaluate('document.documentElement.scrollWidth>innerWidth'),(width,route)
                    if width in [390,768]:page.screenshot(path=str(OUT/f'{"home" if route=="/" else "presenter"}_{width}.png'))
                return True
            check(f'responsive_{width}',responsive)
        browser.close()
    (OUT/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    assert not report['page_errors'],report['page_errors']
    assert not report['console_errors'],report['console_errors']
    assert all(row['passed'] for row in report['checks'].values()),report['checks']

if __name__=='__main__':main()
