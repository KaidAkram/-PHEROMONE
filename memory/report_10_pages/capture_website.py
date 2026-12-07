"""Fresh report screenshots from the local application, with source and run provenance."""
from pathlib import Path
from datetime import datetime, timezone
import json
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent/'assets'
BASE='http://127.0.0.1:5173'

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    manifest={'captured_at_utc':datetime.now(timezone.utc).isoformat(),'base':BASE,'screenshots':{},'page_errors':[]}
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=['--use-gl=angle','--use-angle=swiftshader','--enable-webgl'])
        context=browser.new_context(viewport={'width':1440,'height':1050},device_scale_factor=2,reduced_motion='reduce',accept_downloads=True)
        page=context.new_page();page.set_default_timeout(25000)
        page.on('pageerror',lambda e:manifest['page_errors'].append(str(e)))
        def go(path):
            page.goto(BASE+path,wait_until='networkidle');page.locator('h1').wait_for();page.wait_for_timeout(350)
        def shot(name,locator,note):
            locator.scroll_into_view_if_needed();page.mouse.move(4,4);page.wait_for_timeout(250)
            locator.screenshot(path=str(OUT/(name+'.png')),animations='disabled')
            manifest['screenshots'][name]={'url':page.url,'file':name+'.png','note':note}
            print(name,flush=True)
        try:
            go('/');page.locator('.observatory-viewport canvas').wait_for();page.wait_for_timeout(1200)
            assert 'HYBRID ACS' in page.locator('.observatory-result').inner_text()
            shot('home_city',page.locator('.observatory-viewport'),'Archived City-18 ACS-backed Hybrid, seed42, cost364; illustrative city geometry')
            shot('home_observatory',page.locator('.hero-model-card'),'Full interactive observatory with real saved route metadata')
            shot('home_camera_controls',page.locator('.observatory-settings'),'Camera and layer controls outside the scene')
            page.get_by_role('button',name='Inspect route 1, load 40 of 40',exact=True).click()
            shot('home_route_inspector',page.locator('.observatory-inspector'),'Route1 saved distance99, load40/40; selectable stops')
            page.get_by_role('button',name='3D Matrix',exact=True).click()
            shot('home_matrix',page.locator('.spatial-matrix'),'Spatial navigation index with nine real research links')

            go('/present?chapter=4');page.get_by_role('tab',name='Interactive',exact=True).click()
            assert '51.43%' in page.locator('.presenter-theory-content').inner_text()
            shot('decision_probabilities',page.locator('.presenter-theory table').first,'Actual tiny-6 AS seed4 decisionseq7; not the separate hypothetical theory example')
            shot('decision_scene',page.locator('.presenter-stage'),'Pinned decision snapshot, capacity mask and actual replay metadata')

            go('/lab');page.get_by_label('Render quality preset',exact=True).select_option('2d')
            page.get_by_label('Benchmark / Synthetic Instance').select_option('tiny-6')
            page.get_by_label('Algorithm').select_option('hybrid_aco')
            page.get_by_role('button',name='Apply Tuned',exact=True).click()
            page.get_by_label('Iters (1–500)').fill('12')
            # The run is supplemental local evidence, never appended to benchmark raw records.
            live=page.get_by_role('button',name='Run Live Solve',exact=True)
            live.wait_for();assert live.is_enabled(),'Local solver API is required for the report live-run example'
            live.click()
            page.wait_for_function("!document.body.innerText.includes('Solving...') && document.body.innerText.includes('Run finished')",timeout=30000)
            with page.expect_download() as download:
                page.get_by_role('button',name='Result JSON',exact=True).click()
            download.value.save_as(str(OUT/'live_tiny6_result.json'))
            result=json.loads((OUT/'live_tiny6_result.json').read_text(encoding='utf-8'))
            assert result['validation']['valid']
            manifest['live_run']={'run_id':result['run_id'],'instance_id':result['instance_id'],'config':result['config'],'cost':result['best_solution']['cost'],'validation':result['validation']}
            # Show the final received event instead of mixing current-decision and final-result KPIs.
            range_inputs=page.locator('input[type=range]')
            for i in range(range_inputs.count()):
                item=range_inputs.nth(i)
                max_value=item.get_attribute('max')
                if max_value and int(float(max_value))>50:
                    item.fill(max_value);break
            page.get_by_label('Render quality preset',exact=True).select_option('balanced')
            page.evaluate('scrollTo(0,0)');page.wait_for_timeout(500)
            page.screenshot(path=str(OUT/'lab_overview.png'),animations='disabled')
            manifest['screenshots']['lab_overview']={'url':page.url,'file':'lab_overview.png','note':'Fresh validated tiny-6 live run; full workbench at its final received event'}
            shot('lab_controls',page.locator('.lab-controls'),'Configuration controls for the supplemental report run')
            shot('lab_scene',page.locator('.lab-stage .city-scene-stage'),'Fresh live tiny6 result visualized with the upgraded miniature city renderer')
            shot('lab_inspector',page.locator('.lab-inspector'),'Independent route audit and exact saved route details')
            page.get_by_role('button',name='Editor',exact=True).click()
            shot('lab_editor',page.locator('.lab-inspector'),'Custom instance editing controls; no benchmark or user scenario is overwritten')

            go('/research')
            shot('research_summary',page.locator('.research-statbar'),'Artifact-derived counts and cautious paired significance summary')
            page.evaluate('scrollTo(0,0)');page.screenshot(path=str(OUT/'research_overview.png'),animations='disabled')
            manifest['screenshots']['research_overview']={'url':page.url,'file':'research_overview.png','note':'Research question, recorded corpus and study design'}
            page.get_by_role('tab',name='Fig 4 · Ablations',exact=True).click()
            # Preserve the actual study figure, not a replacement chart drawn for this report.
            figures=page.locator('.research-figure-grid .research-card-white')
            if not figures.count():figures=page.locator('figure').first
            if figures.count():shot('research_figure',figures.first,'Mechanism ablation figure from preserved experimental artifacts')

            go('/present?chapter=1')
            shot('presenter_stage',page.locator('.presenter-stage'),'Chapter1 saved NFN example: City18, seed0, cost458; orbit and replay controls')
            shot('presenter_model',page.locator('.presenter-model'),'Actual City18 baseline routes in the presenter')
            shot('presenter_toolbar',page.locator('.presenter-scene-toolbar'),'Manual camera and layer controls remain usable while playback is paused')
            shot('presenter_replay',page.locator('.presenter-replay-instrument'),'Saved-result and event-replay modes use distinct source states')
            page.get_by_role('button',name='Open 18-chapter matrix',exact=True).click()
            shot('presenter_index',page.locator('.presenter-dialog'),'All18 chapters form the guided research defense')
            page.keyboard.press('Escape')

            go('/docs')
            page.screenshot(path=str(OUT/'docs_overview.png'),animations='disabled')
            manifest['screenshots']['docs_overview']={'url':page.url,'file':'docs_overview.png','note':'Launch and CLI documentation; source commands remain separately selectable'}
            shot('docs_launch',page.locator('pre').first,'Documented API and frontend launch commands')
        finally:
            (OUT/'capture_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
            browser.close()
    assert not manifest['page_errors'],manifest['page_errors']

if __name__=='__main__':main()
