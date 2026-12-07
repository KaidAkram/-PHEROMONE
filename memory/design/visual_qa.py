"""Read-only UI verification on pre-existing source Vite server, no process changes."""
from pathlib import Path
import json
import os
import time
from playwright.sync_api import sync_playwright

OUT=Path(os.environ.get('PHEROMONE_QA_OUTPUT',str(Path(__file__).resolve().parents[2]/'artifacts/verification/redesign')))
OUT.mkdir(parents=True,exist_ok=True)
BASE=os.environ.get('PHEROMONE_QA_BASE','http://127.0.0.1:5173')
report={'server_provenance':os.environ.get('PHEROMONE_QA_PROVENANCE','pre-existing Vite source dev server, not isolated production preview'),
        'checks':{},'viewports':{},'console_errors':[],'page_errors':[],'http_errors':[], 'failed_requests':[]}

def main():
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=['--disable-gpu'])
        c=b.new_context(viewport={'width':1440,'height':900},reduced_motion='reduce')
        page=c.new_page();page.set_default_timeout(15000)
        page.on('console',lambda m:report['console_errors'].append(m.text) if m.type=='error' else None)
        page.on('pageerror',lambda e:report['page_errors'].append(str(e)))
        page.on('response',lambda r:report['http_errors'].append({'status':r.status,'url':r.url}) if r.status>=400 else None)
        page.on('requestfailed',lambda r:report['failed_requests'].append({'url':r.url,'error':r.failure}))
        def save(): (OUT/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        def go(route):
            page.goto(BASE+route,wait_until='networkidle');page.locator('h1').wait_for(state='attached')
            page.wait_for_timeout(150)
        def shot(name): page.screenshot(path=str(OUT/(name+'.png')),animations='disabled',timeout=30000)
        def check(name,fn):
            try:report['checks'][name]={'completed':True,'result':fn()}
            except Exception as e:report['checks'][name]={'completed':False,'error':str(e)}
            print(name,json.dumps(report['checks'][name])[:700],flush=True);save()
        def home():
            go('/');shot('home_top')
            resources=page.evaluate("performance.getEntriesByType('resource').map(r=>({url:r.name,bytes:r.encodedBodySize}))")
            report['home_resources']=resources
            assert not any('offline_traces.json' in r['url'] for r in resources), 'Full replay fetched on initial overview'
            page.get_by_role('button',name='3D Matrix',exact=True).click();matrix=page.locator('.spatial-matrix-grid a').count()==9;shot('home_matrix')
            page.get_by_role('button',name='2D Grid',exact=True).click();grid=page.locator('.spatial-matrix-grid a').count()==9
            assert matrix and grid
            page.get_by_role('button',name='City 3D',exact=True).click()
            page.locator('#act-04').scroll_into_view_if_needed();before=page.locator('#act-04').inner_text();page.get_by_role('button',name='Next decision').click();after=page.locator('#act-04').inner_text();shot('home_act04')
            return {'matrix':matrix,'grid':grid,'step_changed':before!=after}
        check('home',home)
        def lab():
            go('/lab');page.get_by_label('Render quality preset',exact=True).select_option('2d')
            a=page.get_by_label('Algorithm');a.select_option('acs');locked=page.get_by_label('alpha (locked)').is_disabled();a.select_option('as');as_note='q0 & xi are inactive' in page.inner_text('body');a.select_option('hybrid_aco')
            page.get_by_role('button',name='Reset',exact=True).click();page.get_by_role('button',name='Next Iter',exact=True).click();page.get_by_role('button',name='Prev Iter',exact=True).click()
            page.get_by_role('button',name='Editor',exact=True).click();page.get_by_role('button',name='Gen Clustered (16)',exact=True).click();generated='custom-scenario-16c' in page.inner_text('body')
            # Do not launch or cancel work on an existing user's API server.
            page.get_by_role('button',name='Compare',exact=True).click();compare='Side-by-Side Convergence' in page.inner_text('body');page.get_by_role('button',name='Routes',exact=True).click();page.evaluate('scrollTo(0,0)');shot('lab_2d')
            assert locked and as_note and generated and compare
            return {'acs_alpha_locked':locked,'as_inactive_note':as_note,'generated':generated,'compare':compare,'routes_click':True,'live_solve':'isolated harness completed earlier; not repeated on user API'}
        check('lab_readonly',lab)
        def research():
            go('/research');tabs=page.get_by_role('tab');names=tabs.all_text_contents()
            for i in range(tabs.count()):tabs.nth(i).click()
            for name in ['Equal Wall-Clock','Ablations','Stress']:
                buttons=page.get_by_role('button',name=name,exact=True)
                if buttons.count():buttons.click()
            shot('research');return {'figure_tabs':names}
        check('research',research)
        def present():
            go('/present?chapter=4');page.get_by_label('Render quality preset',exact=True).select_option('2d')
            page.get_by_role('tab',name='Interactive',exact=True).click();text=page.inner_text('body');shot('present_ch4_sandbox')
            assert '51.43%' in text and 'already_visited' in text
            page.get_by_role('button',name='Open 18-chapter matrix',exact=True).click();matrix=page.locator('.presenter-matrix button').count()==18;page.keyboard.press('Escape')
            page.get_by_role('button',name='Keyboard shortcuts (?)',exact=True).click();help_ok=page.get_by_role('dialog',name='Presenter keyboard controls',exact=True).is_visible();page.keyboard.press('Escape')
            go('/present?chapter=18');page.get_by_label('Render quality preset',exact=True).select_option('2d');ch18='18 / 18' in page.inner_text('body').upper();shot('present_ch18')
            assert matrix and help_ok and ch18
            return {'masked':'MASKED' in text,'chapter4_sandbox_text':text,'matrix':matrix,'help':help_ok,'chapter18':ch18}
        check('presenter',present)
        def docs():
            go('/docs');shot('docs');page.keyboard.press('Control+k');palette=page.get_by_role('dialog',name='Command palette').is_visible();page.keyboard.press('Escape');return {'palette':palette}
        check('docs',docs)
        for w,h in [(1920,1080),(1440,900),(1280,800),(768,1024),(390,844),(360,800)]:
            def view(w=w,h=h):
                page.set_viewport_size({'width':w,'height':h});page.wait_for_function('innerWidth === '+str(w));rows={}
                for route in ['/','/lab','/research','/present?chapter=4','/docs']:
                    go(route)
                    rows[route]=page.evaluate('({width:innerWidth,scrollWidth:document.documentElement.scrollWidth,overflow:document.documentElement.scrollWidth>innerWidth})')
                    assert not rows[route]['overflow'], f'Horizontal overflow at {w} {route}'
                    if w in [390,360] and route in ['/research','/present?chapter=4','/docs']:shot(route.split('?')[0][1:]+'_'+str(w))
                report['viewports'][f'{w}x{h}']=rows;return rows
            check(f'viewport_{w}x{h}',view)
        c.close();b.close();save()
    return 0
if __name__=='__main__':raise SystemExit(main())
