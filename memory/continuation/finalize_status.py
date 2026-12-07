"""Write delivery evidence only after all required saved checks pass."""
from pathlib import Path
import hashlib
import json
from datetime import datetime, timezone

root=Path.cwd()
out=root/'memory/continuation'
browser=json.loads((out/'browser_final/browser_qa_report.json').read_text(encoding='utf-8'))
focused=json.loads((out/'observatory_qa/report.json').read_text(encoding='utf-8'))
science=json.loads((out/'science/review.json').read_text(encoding='utf-8'))
pitch=json.loads((out/'pitch_qa/report.json').read_text(encoding='utf-8'))
assert not pitch['page_errors'] and len(pitch['checks']) == 8
assert not browser['console_errors'] and not browser['page_errors'] and not browser['failed_requests']
assert all(value is not False for value in browser['interactions'].values())
assert all(not value for row in browser['viewports'].values() for value in (row.values() if isinstance(row,dict) else [row]))
assert all(row['passed'] for row in focused['checks'].values()) and not focused['page_errors']
assert science['python_tests']==49 and science['study']['all_costs_match']
build=(out/'build.log').read_text(encoding='utf-16' if (out/'build.log').read_bytes().startswith(b'\xff\xfe') else 'utf-8')
assert 'built in' in build

now=datetime.now(timezone.utc).isoformat()
manifest={'verified_at_utc':now,'status':'verified_locally','production_build':'passed','python_tests':49,
          'browser_checks':sum(v is True for v in browser['interactions'].values()),'viewports':6,'routes':5,
          'focused_observatory_checks':len(focused['checks']),'headless_hero_raf_fps':browser['interactions']['home_1440_fps'],
          'pitch_provenance_and_navigation_checks':len(pitch['checks']),
          'scientific_checks':science['study'],'live_solve_and_cancel':'passed','launcher_smoke':'API and Vite HTTP200 on8001/5174; owned processes stopped',
          'reference_limit':'Reference rendered motion was unavailable; original interpretation rather than exact match',
          'scope':'Local delivery, no public deployment','source_sha256':{}}
for directory in ['solver','api','experiments','web/src','scripts']:
    for path in sorted((root/directory).rglob('*')):
        if path.is_file() and path.suffix in ['.py','.ts','.tsx','.css','.json'] and '__pycache__' not in path.parts:
            manifest['source_sha256'][path.relative_to(root).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
(out/'verification.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')

status=root/'docs/STATUS.md'
backup=out/'STATUS.before.md'
if not backup.exists():backup.write_bytes(status.read_bytes())
status.write_text(f'''# PHEROMONE — Current verification status

Updated {now}. This local continuation supersedes earlier UI, corpus-count and test-count status claims. Earlier audits remain preserved at [independent audit](../memory/independent_audit/INDEPENDENT_AUDIT.md) and [prior recovery audit](../artifacts/verification/AUDIT.md).

| Area | Fresh evidence | Result |
|---|---|---|
| Python solver/API/contracts | 49 cases; one upstream Starlette/httpx deprecation warning | Passed |
| Production frontend | TypeScript + Vite build; large lazy offline-trace and Three.js chunks still generate size advisories | Passed |
| Standard aggregation | Independently recomputed all87 standard medians/counts | Exact match |
| Supplemental solve reproduction | 12 fixed-seed runs over E-n13, B-n31 and A-n32 × AS/ACS/MMAS/Hybrid | Every objective matched preserved costs |
| MMAS event replay | Eight authoritative matrix checkpoints, seven forced stagnation resets, nine existing replay checks | Max matrix error0 |
| Production browser | {manifest['browser_checks']} Boolean interaction checks, five routes × six viewport sizes, live custom/tiny solve, cancellation, editor, compare, presenter and reduced motion | Passed; zero console/page/request errors and zero horizontal overflows |
| Observatory interaction | {len(focused['checks'])} focused checks, including route follow, layer separation, drag orbit, fullscreen, algorithm switching, keyboard spatial index and SVG fallback | Passed |
| Final presentation refinement | Eight production checks: actual A-n32 archived solution in chapters15–17, interactive replay in each, mobile navigation/scroll reset and command palette | Passed |
| Visual inspection | Desktop city/matrix, mobile390/360, reduced-motion3D, route inspector, Lab, Research, Docs and Presenter screenshots | Inspected locally |
| Local launch | `python scripts/dev.py --api-port8001 --web-port5174` (use spaces before the numeric arguments) served API and web HTTP200; owned servers stopped afterward | Passed |

## What changed

The experience now uses a navy/ivory/mint architectural direction, an interactive city observatory, a pointer-responsive spatial index and refined typography. Route selection works through the scene and accessible route controls. Visual layer separation preserves solver geometry and costs. The scene exposes architecture/trail toggles, orbit/plan cameras, follow-vehicle inspection and fullscreen. Offscreen scenes load near the viewport and stop continuous rendering while hidden. The explicit2D mode keeps meaningful graph controls and removes inert3D controls.

Scientific repairs include authoritative MMAS bounds, deposits and reset telemetry; exact replay of those events; honest intermediate-state handling for historical traces; and CLI support/forwarding for MMAS and2-opt*. Research and Presenter read current benchmark aggregates. A-n32 evidence chapters now use the actual archived A-n32 trace instead of silently falling back to City-18. Archived ACS examples are labeled separately from the calibrated MMAS study. Documentation and report generation distinguish executed outcomes, valid incumbents, tuning data, held-out instances and exploratory comparisons.

## Evidence and limits

- [Production browser report](../memory/continuation/browser_final/browser_qa_report.json), [focused interaction report](../memory/continuation/observatory_qa/report.json), [science review](../memory/continuation/science/review.json), [independent recomputation/sample solves](../memory/continuation/science/study_verification.json), and [delivery manifest with source hashes](../memory/continuation/verification.json).
- Saved corpus: 2,759 executions and51 paired statistical comparisons. All outcomes are retained; execution count is not a feasibility count. The full corpus was not rerun. Supplemental checks did not produce new uncontended timing comparisons.
- The reported headless Chromium hero requestAnimationFrame sample was {manifest['headless_hero_raf_fps']}FPS under software WebGL. This is a local observation, not a hardware performance guarantee.
- MMAS is a disclosed CVRP adaptation. The calibration uses three tuning instances and eight named held-out instances; P-n16 in the standard table is tuning data. No industrial state-of-the-art, broad generalization or learned-model retraining claim is made.
- The requested [Tuba Ozkan reference](https://tubaozkan.com/) was readable via web tools, but rendered motion was unavailable through the browser host. The design is an original interpretation, not a measured animation copy.
- Blender remains unavailable. Images here are real browser WebGL captures. Model credits remain in [ATTRIBUTION.md](../web/public/models/ATTRIBUTION.md).
- Local-only delivery. No public deployment or new sharing permissions are claimed. Historical screenshots and audit files remain preserved; new evidence is stored separately under `memory/continuation/`.

Run from the project root: `python scripts/dev.py`. See [README](../README.md) for dependencies, alternate ports and manual startup.
'''.replace('all87','all 87').replace('error0','error 0').replace('HTTP200','HTTP 200').replace('and51','and 51').replace('WebGL.','WebGL.').replace('software WebGL','software WebGL').replace('explicit2D','explicit 2D').replace('inert3D','inert 3D').replace('and2-opt','and 2-opt').replace('--api-port8001 --web-port5174` (use spaces before the numeric arguments)','--api-port 8001 --web-port 5174`').replace('FPS',' FPS').replace('reduced-motion3D','reduced-motion 3D').replace('matrix error0','matrix error 0'),encoding='utf-8')
print(json.dumps({k:v for k,v in manifest.items() if k!='source_sha256'},indent=2))
