from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json

root=Path.cwd()
out=root/'memory/scene_upgrade'
scene=json.loads((out/'qa/report.json').read_text(encoding='utf-8'))
browser=json.loads((out/'browser/browser_qa_report.json').read_text(encoding='utf-8'))
assert all(row['passed'] for row in scene['checks'].values())
assert not scene['page_errors'] and not scene['console_errors']
assert not browser.get('exception') and not browser['page_errors'] and not browser['console_errors'] and not browser['failed_requests']
assert all(value is not False for value in browser['interactions'].values())
assert all(not value for row in browser['viewports'].values() for value in (row.values() if isinstance(row,dict) else [row]))
old=json.loads((root/'memory/continuation/verification.json').read_text(encoding='utf-8'))
scientific={p:h for p,h in old['source_sha256'].items() if p.startswith(('solver/','api/','experiments/','web/src/data/'))}
assert all(hashlib.sha256((root/p).read_bytes()).hexdigest()==h for p,h in scientific.items())
files=['web/src/three/CityScene3D.tsx','web/src/three/CityEnvironment.tsx','web/src/components/LazyCityScene.tsx','web/src/pages/HomePage.tsx','web/src/pages/PresentPage.tsx','web/src/styles/presenter.css','web/src/styles/sceneExplorer.css','web/src/main.tsx','tests/web/scene_interaction_qa.py']
record={'verified_at_utc':datetime.now(timezone.utc).isoformat(),'status':'passed','scope':['Home routing observatory','Presenter city scene'],
        'build':'TypeScript and production Vite build passed','scene_checks':len(scene['checks']),
        'browser_interaction_checks':sum(v is True for v in browser['interactions'].values()),'routes':5,'viewport_sizes':6,
        'console_errors':0,'page_errors':0,'failed_http_requests':0,
        'unchanged_scientific_source_and_data_files':len(scientific),
        'rendering_observation':scene['checks']['paused_scene_stops_continuous_rendering']['result'],
        'camera_pixel_comparisons':scene['checks']['home_camera_and_selection_rendering']['result'],
        'features':['Architectural solid massing, facade windows, miniature roads, park clusters and depot apron',
                    'Direct orbit, wheel zoom, framing fit, reset, focus, auto orbit and vehicle-follow cameras',
                    'Keyboard customer/route selection, direct pick targets, capacity readout and route stop navigation',
                    'Presenter scene layers, saved result/event views, exact event seek and teaching decision protection',
                    'On-demand paused rendering with camera transitions and accessible SVG fallback'],
        'limits':['Decorative streets and vehicle motion are illustrative; graph costs remain authoritative',
                  'GPU draw sample is a local observation, not a device-wide frame-rate guarantee',
                  'Large lazy Three.js/offline-trace chunks still produce build size advisories'],
        'source_sha256':{p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in files}}
(out/'verification.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
status=root/'docs/STATUS.md'
text=status.read_text(encoding='utf-8')
marker='## Scene interaction refinement — 2026-12-07'
if marker not in text:
    text+='''

## Scene interaction refinement — 2026-12-07

The Home observatory and Presenter scenes received a further visual and interaction pass in response to the supplied screenshots. The city now uses solid architectural materials, facade detail, original miniature street/park geometry and a clearer depot apron. Oversized landmark clutter was removed. Camera fitting uses the actual view frustum; explicit zoom and focus can inspect details without altering solver geometry.

Both views support direct orbit, zoom/reset, customer and route selection, focus and vehicle following. Home adds customer lookup, fleet pace, labels, a capacity readout and clickable route stops. The Presenter adds an unobstructed scene toolbar, layer controls, customer/route inspectors, saved-result/event views, a real event scrubber and exact one-event stepping. Chapters 4/5 remain tied to their recorded probability decision. Pausing fleet playback no longer disables camera control.

Fresh verification: production build passed; ten scene checks passed (including screenshot pixel comparisons of actual camera movement); fourteen full-stack browser checks passed across five routes and six sizes, with zero console/page/request errors and no horizontal overflow. A local WebGL counter sampled zero draw calls during a paused 400 ms interval, then verified rendering resumed for auto orbit. This is a bounded local observation, not a general hardware performance promise. All 34 previously hashed solver/API/experiment and bundled-data files remained identical.

This scene checkpoint supersedes the earlier continuation manifest for the files it changes. See [new scene verification](../memory/scene_upgrade/verification.json), [rendered interaction checks](../memory/scene_upgrade/qa/report.json), [full browser report](../memory/scene_upgrade/browser/browser_qa_report.json), and [screenshots](../memory/scene_upgrade/qa/home_desktop.png). The user’s existing localhost server was kept running.
'''
    status.write_text(text,encoding='utf-8')
print(json.dumps({k:v for k,v in record.items() if k not in ['source_sha256','features']},indent=2))
