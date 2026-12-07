"""Check production A-n32 presentation provenance and keyboard/mobile navigation."""
from pathlib import Path
import json
import socket
import subprocess
import sys
import time
import urllib.request
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent/'pitch_qa'
OUT.mkdir(exist_ok=True)

def main():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    log=(OUT/'preview.log').open('w',encoding='utf-8')
    process=subprocess.Popen(['npx.cmd','vite','preview','--configLoader','runner','--host','127.0.0.1','--port',str(port),'--strictPort'],cwd=ROOT/'web',stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
    base=f'http://127.0.0.1:{port}'
    report={'checks':{},'page_errors':[]}
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(base,timeout=1).close();break
            except OSError:time.sleep(.1)
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True,args=['--disable-gpu'])
            page=browser.new_page(viewport={'width':1440,'height':1000},reduced_motion='reduce')
            page.on('pageerror',lambda e:report['page_errors'].append(str(e)))
            page.goto(base+'/present?chapter=15',wait_until='networkidle')
            page.get_by_label('Render quality preset',exact=True).select_option('2d')
            for chapter in [15,16,17]:
                page.goto(base+f'/present?chapter={chapter}',wait_until='networkidle')
                text=page.locator('.presenter-stage-caption').inner_text()
                assert 'A-n32-k5' in text and 'synthetic-city' not in text,text
                assert 'ARCHIVED SOLUTION EXAMPLE' in text
                assert 'not an aggregate' in page.locator('.presenter-stage-footer').inner_text()
                assert page.locator('.presenter-stage-footer strong').inner_text() != '—'
                report['checks'][f'chapter{chapter}_actual_instance']=text
                page.screenshot(path=str(OUT/f'chapter{chapter}.png'))
                page.get_by_role('tab',name='Interactive',exact=True).click()
                assert 'RECORDED SOLVER TRACE' in page.locator('.presenter-stage-caption').inner_text()
                report['checks'][f'chapter{chapter}_interactive_replay']=True
            page.goto(base+'/',wait_until='networkidle')
            page.set_viewport_size({'width':390,'height':844})
            menu=page.get_by_role('button',name='Open navigation menu',exact=True)
            menu.click();assert page.get_by_role('button',name='Close navigation menu',exact=True).get_attribute('aria-expanded')=='true'
            page.get_by_role('navigation',name='Mobile primary',exact=True).get_by_role('link',name='Research',exact=True).click()
            page.get_by_role('heading',name='A result you can inspect.',exact=True).wait_for(state='visible')
            assert page.evaluate('scrollY')==0
            report['checks']['mobile_navigation_and_scroll_reset']=True
            page.keyboard.press('Control+k')
            dialog=page.get_by_role('dialog',name='Command palette',exact=True)
            assert dialog.is_visible()
            page.keyboard.press('Escape');assert not dialog.is_visible()
            report['checks']['command_palette_escape']=True
            browser.close()
    finally:
        subprocess.run(['taskkill','/F','/T','/PID',str(process.pid)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        log.close()
        (OUT/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    assert not report['page_errors'],report['page_errors']
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
