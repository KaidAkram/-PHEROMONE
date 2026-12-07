"""Independent browser probes. Application source untouched; isolated API/storage.

Uses the audit build configured for port 8017. Each assertion records its result;
expected defect reproductions are separate from baseline error counts.
"""
from __future__ import annotations
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import traceback
import urllib.request
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'memory/independent_audit/browser_extended'
OUT.mkdir(parents=True, exist_ok=True)
BASE = 'http://127.0.0.1:3000'
API = 'http://127.0.0.1:8018'
report = {'tests': {}, 'baseline_errors': [], 'baseline_console_errors': [], 'baseline_http_errors': [],
          'baseline_request_failures': [], 'viewports': {}, 'screenshots': [], 'expected_defects': {}}

def check(name, fn):
    try:
        value = fn()
        report['tests'][name] = {'executed': True, 'value': value}
        print(name, json.dumps(value, ensure_ascii=True)[:800], flush=True)
    except Exception as exc:
        report['tests'][name] = {'executed': False, 'error': str(exc), 'traceback': traceback.format_exc()}
        print(name, 'ERROR', str(exc)[:500], flush=True)
    (OUT / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')

def shot(page, name):
    path = OUT / (name + '.png')
    page.screenshot(path=str(path), animations='disabled', timeout=20000)
    report['screenshots'].append(str(path.relative_to(ROOT)))

def wait_server(url):
    for _ in range(100):
        try:
            if urllib.request.urlopen(url, timeout=1).status == 200:
                return
        except Exception:
            time.sleep(.15)
    raise RuntimeError('Server not ready: ' + url)

def load(page, route):
    page.goto(BASE + route, wait_until='networkidle')
    page.locator('h1').wait_for(state='attached')
    page.wait_for_timeout(120)

def main():
    for port in (8018,3000):
        with socket.socket() as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(('127.0.0.1',port))
    env = os.environ.copy()
    env['PHEROMONE_RUNS_DIR'] = str(OUT / 'runs')
    logs = [(OUT/'api.log').open('w'), (OUT/'web.log').open('w')]
    procs = [subprocess.Popen([sys.executable,'-m','uvicorn','api.main:app','--host','127.0.0.1','--port','8018'],cwd=ROOT,env=env,stdout=logs[0],stderr=subprocess.STDOUT),
             subprocess.Popen(['npx.cmd','vite','preview','--host','127.0.0.1','--port','3000','--strictPort','--configLoader','native'],cwd=ROOT/'web',env=env,stdout=logs[1],stderr=subprocess.STDOUT)]
    try:
        wait_server(API+'/health'); wait_server(BASE)
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True,args=['--disable-gpu'])
            report['chromium'] = browser.version
            ctx = browser.new_context(viewport={'width':1440,'height':900})
            ctx.add_init_script("""const oldGetContext=HTMLCanvasElement.prototype.getContext;
              HTMLCanvasElement.prototype.getContext=function(type,...args){
                if(type==='webgl'||type==='webgl2'||type==='experimental-webgl') return null;
                return oldGetContext.call(this,type,...args);
              };""")
            page = ctx.new_page()
            page.set_default_timeout(8000)
            page.on('pageerror',lambda e: report['baseline_errors'].append(str(e)))
            page.on('console',lambda e: report['baseline_console_errors'].append(e.text) if e.type=='error' else None)
            page.on('response',lambda r: report['baseline_http_errors'].append({'status':r.status,'url':r.url}) if r.status>=400 else None)
            page.on('requestfailed',lambda r:report['baseline_request_failures'].append({'url':r.url,'failure':r.failure}))

            def home():
                load(page,'/')
                resources = page.evaluate("performance.getEntriesByType('resource').filter(x=>x.name.includes('/assets/')).map(x=>({url:x.name,bytes:x.encodedBodySize,decoded:x.decodedBodySize}))")
                report['home_initial_resources'] = resources
                page.get_by_role('button',name='3D Matrix',exact=True).click()
                matrix = page.get_by_role('link',name='Open Module',exact=True).is_visible()
                page.get_by_role('button',name='2D Grid',exact=True).click()
                grid = page.get_by_role('link',name='Open Module',exact=True).is_visible()
                page.get_by_role('button',name='City 3D',exact=True).click()
                fallback = 'WebGL unavailable' in page.inner_text('body')
                page.locator('#act-04').scroll_into_view_if_needed()
                before=page.locator('#act-04').inner_text()
                page.get_by_role('button',name='Next decision',exact=True).click()
                after=page.locator('#act-04').inner_text()
                shot(page,'home_act04')
                return {'matrix':matrix,'grid':grid,'automatic_webgl_fallback':fallback,'decision_changed':before!=after}
            check('home_flows',home)

            def live_lab():
                load(page,'/lab')
                page.get_by_label('Render quality preset',exact=True).select_option('2d')
                algo=page.get_by_label('Algorithm')
                algo.select_option('acs'); locked=page.get_by_label('alpha (locked)',exact=True).is_disabled()
                algo.select_option('as'); as_note='q0 & xi are inactive' in page.inner_text('body')
                algo.select_option('hybrid_aco')
                page.get_by_label('Benchmark / Synthetic Instance',exact=True).select_option('tiny-6')
                page.get_by_label('Iters (1–500)',exact=True).fill('6')
                page.get_by_role('button',name='Run Live Solve',exact=True).wait_for(state='visible')
                with page.expect_response(lambda r:r.url.endswith('/runs') and r.request.method=='POST') as created:
                    page.get_by_role('button',name='Run Live Solve',exact=True).click()
                create_body=created.value.json(); rid=create_body.get('run_id')
                page.wait_for_function("!document.body.innerText.includes('Solving...')",timeout=20000)
                page.wait_for_timeout(500)
                res=page.request.get(API+f'/runs/{rid}/result').json()
                page.get_by_role('button',name='Reset',exact=True).click()
                page.get_by_role('button',name='Next Iter',exact=True).click()
                page.get_by_role('button',name='Prev Iter',exact=True).click()
                page.get_by_role('button',name='Compare',exact=True).click()
                compare='Side-by-Side Convergence' in page.inner_text('body')
                page.get_by_role('button',name='Routes',exact=True).click()
                shot(page,'lab_live_2d')
                page.get_by_label('Benchmark / Synthetic Instance',exact=True).select_option('A-n32-k5')
                page.get_by_label('Iters (1–500)',exact=True).fill('120')
                page.get_by_role('button',name='Run Live Solve',exact=True).click()
                page.get_by_role('button',name='Cancel',exact=True).click()
                page.wait_for_function("!document.body.innerText.includes('Solving...')",timeout=20000)
                return {'acs_alpha_locked':locked,'as_note':as_note,'create_status':created.value.status,
                        'result_status':res['status'],'valid':res['validation']['valid'],'cost':res['best_solution']['cost'],
                        'compare':compare,'cancelled_text':'cancelled' in page.inner_text('body').lower()}
            check('lab_live_controls_scrub_cancel_compare',live_lab)

            def research():
                load(page,'/research')
                tabs=page.get_by_role('tab'); names=tabs.all_text_contents()
                for i in range(tabs.count()): tabs.nth(i).click()
                for name in ['Fixed Iterations','Equal Wall-Clock','Ablations','Stress']:
                    b=page.get_by_role('button',name=name,exact=True)
                    if b.count(): b.click()
                shot(page,'research')
                return {'figure_tab_count':len(names),'figure_tabs':names,'body_has_raw_count':'2,483' in page.inner_text('body')}
            check('research_tabs',research)

            def presenter():
                load(page,'/present?chapter=4')
                page.get_by_role('button',name='Pause',exact=True).click()
                page.get_by_role('button',name='Interactive',exact=True).click()
                body=page.inner_text('body')
                shot(page,'present_ch4_sandbox')
                page.keyboard.press('m'); count=page.get_by_role('dialog').count()
                drawer='CHAPTER INDEX MATRIX' in page.inner_text('body').upper()
                page.keyboard.press('m')
                page.keyboard.press('?'); help_ok='Presenter Keyboard Controls' in page.inner_text('body');page.keyboard.press('?')
                load(page,'/present?chapter=18')
                ch18='CHAPTER 18 / 18' in page.inner_text('body').upper()
                page.get_by_role('button',name='Interactive',exact=True).click()
                shot(page,'present_ch18')
                return {'chapter4_masked':'MASKED' in body,'sandbox_text':body,'matrix_drawer':drawer,'dialog_count':count,'keyboard_help':help_ok,'chapter18':ch18}
            check('presenter_ch4_ch18_sandbox_matrix',presenter)

            def docs():
                load(page,'/docs')
                for text in ['02 / 04','03 / 04','04 / 04']:
                    page.get_by_role('button').filter(has_text=text).first.click()
                shot(page,'docs')
                page.keyboard.press('Control+k'); palette=page.get_by_role('dialog',name='Command palette').is_visible()
                page.keyboard.press('Escape')
                return {'module_buttons_work':True,'keyboard_palette':palette}
            check('docs_navigation_palette',docs)

            for width,height in [(1920,1080),(1440,900),(1280,800),(768,1024),(390,844),(360,800)]:
                def viewport_probe(w=width,h=height):
                    page.set_viewport_size({'width':w,'height':h}); page.wait_for_function('innerWidth === '+str(w)); rows={}
                    for route in ['/','/lab','/research','/present?chapter=4','/docs']:
                        load(page,route)
                        rows[route]=page.evaluate("""() => ({scrollWidth:document.documentElement.scrollWidth,width:innerWidth,
                          overflow:document.documentElement.scrollWidth>innerWidth,
                          offscreen:[...document.querySelectorAll('main h1,main h2,main pre,main .katex-display,main svg')].map(e=>({tag:e.tagName,text:e.textContent.slice(0,90),left:e.getBoundingClientRect().left,right:e.getBoundingClientRect().right,width:e.getBoundingClientRect().width})).filter(x=>x.width>0&&(x.right>innerWidth+2||x.left< -2)).slice(0,12)})""")
                        if w in [360,390] and route in ['/research','/present?chapter=4','/docs']:
                            shot(page,f'{route.split("?")[0][1:]}_{w}')
                    report['viewports'][f'{w}x{h}']=rows
                    return rows
                check(f'viewport_{width}x{height}',viewport_probe)

            def offline():
                oc=browser.new_context(viewport={'width':1280,'height':800},reduced_motion='reduce')
                oc.add_init_script("HTMLCanvasElement.prototype.getContext = function(){return null}")
                oc.route(API+'/**',lambda r:r.abort())
                op=oc.new_page(); load(op,'/lab')
                offline='OFFLINE REPLAY' in op.inner_text('body').upper()
                disabled=op.get_by_role('button',name='Run Live Solve',exact=True).is_disabled()
                op.get_by_role('button',name='Reset',exact=True).click();op.get_by_role('button',name='Next Iter',exact=True).click()
                rm=op.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches")
                shot(op,'offline_reduced_motion_lab');oc.close()
                return {'offline_badge':offline,'live_disabled':disabled,'replay_scrubs':True,'reduced_motion':rm}
            check('offline_reduced_motion',offline)

            # Expected defect reproductions use a separate context/list of errors.
            dc=browser.new_context(viewport={'width':1440,'height':900})
            dc.add_init_script("HTMLCanvasElement.prototype.getContext = function(){return null}")
            dp=dc.new_page();dp.set_default_timeout(8000)
            defects=[];dp.on('pageerror',lambda e:defects.append(str(e)))
            def generated_invalid():
                load(dp,'/lab'); dp.get_by_role('button',name='Editor',exact=True).click()
                dp.get_by_role('button',name='Gen Clustered (16)',exact=True).click()
                with dp.expect_response(lambda r:r.url.endswith('/runs') and r.request.method=='POST') as resp:
                    dp.get_by_role('button',name='Run Live Solve',exact=True).click()
                payload=resp.value.request.post_data_json
                value={'http_status':resp.value.status,'response':resp.value.text(),'depot_id':payload['instance']['depot_id'],'depot_original_id':payload['instance']['nodes'][0]['original_id']}
                dp.wait_for_timeout(150);shot(dp,'generated_scenario_error')
                report['expected_defects']['generator']=value
                return value
            check('defect_generated_scenario',generated_invalid)
            def invalid_import():
                load(dp,'/lab')
                dp.locator('input[type=file]').set_input_files({'name':'invalid.json','mimeType':'application/json','buffer':b'{"nodes":[],"capacity":1}'})
                dp.wait_for_timeout(400)
                value={'page_errors':list(defects),'body_text':dp.inner_text('body')[:300]}
                shot(dp,'invalid_import_blank'); report['expected_defects']['invalid_import']=value
                return value
            check('defect_invalid_import',invalid_import)
            dc.close();ctx.close();browser.close()
    finally:
        for p in procs:
            subprocess.run(['taskkill','/F','/T','/PID',str(p.pid)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        for f in logs:f.close()
        (OUT/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return 0

if __name__=='__main__':raise SystemExit(main())
