"""Read-only verification of redesigned presenter and Research on source server."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path(__file__).with_name('presenter_verification')
out.mkdir(exist_ok=True)
report = {'checks': {}, 'viewports': {}, 'page_errors': [], 'console_errors': [], 'failed_requests': []}
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=['--disable-gpu'])
    page = browser.new_page(viewport={'width': 1440, 'height': 900}, reduced_motion='reduce')
    page.set_default_timeout(20000)
    page.on('pageerror', lambda e: report['page_errors'].append(str(e)))
    page.on('console', lambda m: report['console_errors'].append(m.text) if m.type == 'error' else None)
    page.on('requestfailed', lambda r: report['failed_requests'].append({'url':r.url,'failure':r.failure}))
    page.goto('http://127.0.0.1:5173/present?chapter=4', wait_until='networkidle')
    page.get_by_role('tab', name='Interactive', exact=True).click()
    text = page.locator('.presenter-theory').inner_text()
    assert '51.43%' in text and 'already_visited' in text and '62.33%' not in text
    report['checks']['initial_real_decision'] = text
    page.screenshot(path=str(out/'chapter4_desktop.png'), animations='disabled')
    page.get_by_label('Recorded decision', exact=True).select_option('learned')
    assert 'Nonuniform recorded trails' in page.locator('.presenter-theory').inner_text()
    report['checks']['nonuniform_decision'] = page.locator('.presenter-theory').inner_text()
    page.get_by_role('button', name='Open 18-chapter matrix', exact=True).click()
    dialog = page.get_by_role('dialog', name='18-Chapter Navigation Matrix')
    assert dialog.locator('.presenter-matrix button').count() == 18
    dialog.locator('.presenter-matrix button').last.click()
    assert 'chapter=18' in page.url
    report['checks']['matrix18'] = True
    page.get_by_role('button', name='Next chapter', exact=True).is_disabled()
    page.get_by_role('tab', name='Interactive', exact=True).click()
    page.screenshot(path=str(out/'chapter18_desktop.png'), animations='disabled')
    page.goto('http://127.0.0.1:5173/present?chapter=17', wait_until='networkidle')
    page.get_by_role('tab', name='Interactive', exact=True).click()
    page.get_by_role('button', name='Equal Clock', exact=True).click()
    assert '29908.5' in page.locator('.presenter-theory').inner_text()
    assert page.locator('.presenter-theory tbody tr').count() == 7
    report['checks']['audited_budget'] = True
    page.goto('http://127.0.0.1:5173/present?chapter=4&mode=capture', wait_until='networkidle')
    page.locator('body').click(position={'x': 10, 'y': 200})
    page.keyboard.press('PageDown')
    assert 'chapter=5' in page.url and 'mode=capture' in page.url
    assert page.locator('.presenter-controls').count() == 0
    report['checks']['capture_preserved'] = True
    page.goto('http://127.0.0.1:5173/present?chapter=4.5', wait_until='networkidle')
    assert 'chapter=1' in page.url
    report['checks']['invalid_chapter_normalized'] = True
    for width, height in [(1920,1080),(1440,900),(1280,800),(768,1024),(390,844),(360,800)]:
        page.set_viewport_size({'width':width,'height':height})
        for route in ['/present?chapter=4', '/present?chapter=18', '/research']:
            page.goto('http://127.0.0.1:5173'+route, wait_until='networkidle')
            if 'chapter=4' in route:
                page.get_by_role('tab', name='Interactive', exact=True).click()
            metrics=page.evaluate('({width:innerWidth,scrollWidth:document.documentElement.scrollWidth})')
            assert metrics['width']==width and metrics['scrollWidth']<=width, metrics
            report['viewports'][f'{width}x{height} {route}']=metrics
            if width in [360,390] and 'chapter=4' in route:
                page.screenshot(path=str(out/f'chapter4_{width}.png'), full_page=True, animations='disabled')
    page.goto('http://127.0.0.1:5173/research', wait_until='networkidle')
    page.get_by_role('button', name='Equal Wall-Clock', exact=True).click()
    assert 'Audited incumbent reanalysis' in page.inner_text('body')
    report['checks']['research_audit_notice']=True
    browser.close()
(out/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
assert not report['page_errors'] and not report['console_errors'] and not report['failed_requests'], report
print(json.dumps({'checks':list(report['checks']), 'viewport_cases':len(report['viewports']), 'errors':report['page_errors']+report['console_errors']+report['failed_requests']}))
