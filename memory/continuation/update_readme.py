from pathlib import Path
import json

root=Path.cwd()
summary=json.loads((root/'artifacts/benchmarks/summary.json').read_text(encoding='utf-8'))
readme=root/'README.md'
snapshot=root/'memory/continuation/README.before.md'
if not snapshot.exists(): snapshot.write_bytes(readme.read_bytes())
table=['| Instance | AS median | ACS median | MMAS median | Hybrid median | Hybrid gap to BKS |','|---|---:|---:|---:|---:|---:|']
for instance in ['tiny-6','E-n13-k4','P-n16-k8','B-n31-k5','A-n32-k5','F-n72-k4','M-n101-k10','X-n101-k25']:
    rows={r['algorithm']:r for r in summary['standard_summary'] if r['instance_id']==instance and r['regime']=='fixed_iterations'}
    values=[f"{rows[a]['median_cost']:g}" for a in ['as','acs','mmas','hybrid_aco']]
    table.append('| '+ ' | '.join([instance,*values,f"{rows['hybrid_aco']['median_gap_pct']:.2f}%"] )+' |')
text='''# PHEROMONE — Emergent Intelligence for Vehicle Routing

**Order emerges from chaos.** An original Python implementation of ant colony optimization, a reproducible CVRP study, and an interactive 3D research observatory.

The project investigates the **static, symmetric, single-depot, homogeneous-fleet Capacitated Vehicle Routing Problem**. It implements Ant System, Ant Colony System, a MAX–MIN Ant System adaptation, and Hybrid ACO with 2-opt, relocate, swap and inter-route 2-opt*. This is stochastic optimization; no neural model or model retraining is claimed.

## Run locally

Python 3.11+ and Node.js 20+ are required. On Windows, use `npm.cmd` to avoid PowerShell's npm.ps1 execution-policy restriction.

```powershell
python -m pip install -e ".[dev]"
python -m pip install fastapi uvicorn matplotlib playwright httpx
npm.cmd --prefix web ci
python scripts/dev.py
```

Open **http://127.0.0.1:5173/**. The launcher checks readiness, connects the web app to the selected API port, and stops its two owned servers on Ctrl+C. Alternate ports: `python scripts/dev.py --api-port 8001 --web-port 5174`. For browser QA, also run `python -m playwright install chromium`.

On macOS/Linux use `npm` instead of `npm.cmd`. Alternatively start `python -m uvicorn api.main:app --host 127.0.0.1 --port 8000` and `npm.cmd --prefix web run dev` in separate terminals. The site supports clearly labeled recorded playback when the API is unavailable.

## Explore

| Route | Experience |
|---|---|
| `/` | Eight-act research story; a miniature city with route inspection, follow-vehicle camera, orbit, overhead view, visual route-layer separation, trail/architecture toggles, fullscreen, and a spatial research index. |
| `/lab` | Live Python solves, SSE event replay, capacity/probability inspectors, instance editor, algorithm controls, compare and JSON/CSV export. |
| `/research` | Theory, calibrated profile and split disclosure, artifact-derived fixed-iteration/equal-time results, ablations, stress outcomes and paired statistics. |
| `/present` | Eighteen interactive defense chapters, equations, calculators, keyboard controls and explicitly labeled archived solver examples. |
| `/docs` | Reproduction commands, contracts, provenance, scientific boundaries and primary references. |

The palette, typography and motion form an original architectural research atlas. The requested [Tuba Ozkan reference](https://tubaozkan.com/) informed navigation and content clarity; its rendered animations were unavailable on this host, so this is not a measured animation copy. Reduced motion, keyboard navigation and a 2D accessible SVG mode are supported. Decorative streets and vehicle motion illustrate a graph; they do not model road travel or solver wall time.

## Research evidence

The preserved corpus contains **2,759 executions**: 887 standard, 1,510 sensitivity/ablation, 295 stress and 67 smoke. This count includes recorded outcomes, not only successful solves. The current summary contains **51 Wilcoxon/Holm comparisons**. See [the generated report](docs/report.md), [summary](artifacts/benchmarks/summary.json), and [calibration manifest](artifacts/benchmarks/calibration_manifest.json).

The calibrated profile is MMAS Hybrid with `alpha=1`, `beta=3.5`, `rho=0.15`, `2opt_relocate_swap_star` and `ls_top_k=4`. Selection used three tuning instances and five seeds; eight explicitly named evaluation instances are held out. P-n16 is tuning data even though its descriptive result appears below. These exploratory comparisons do not establish industrial state of the art or universal superiority.

Fixed-iteration medians from the current saved summary (cost and gap are not mixed with equal-time results):

'''+ '\n'.join(table)+'''

The miniature City-18 example is separate: saved Hybrid cost **364**, greedy NFN **458** (20.52% reduction), four routes, Q=40, seed42. A good illustrative instance is not an aggregate performance guarantee.

## Correctness and verification

- Independent solution validation checks depot closure, exact customer partition, capacity, fleet constraints and recomputed objective.
- TSPLIB EUC_2D uses `floor(hypot(dx,dy)+0.5)`; EXPLICIT uses the authoritative cost matrix.
- Exact subset DP and independent HiGHS MILP cross-check tiny instances; larger heuristic runs carry no optimality proof.
- AS, ACS and MMAS conventions and adaptations are disclosed in [theory](docs/theory.md). MMAS telemetry includes effective bounds and explicit reset events; historical replay never invents a missing matrix.
- Fresh continuation evidence: **49 Python tests**, **87 independently recomputed standard aggregates**, **12 fixed-seed solves matching recorded costs**, and exact MMAS replay checks. This sampled verification did not rerun the full corpus or produce uncontended new timing comparisons. See [verification state](docs/STATUS.md) and [science evidence](memory/continuation/science/review.json).

```powershell
python -m pytest -v tests/contracts/ tests/api/ tests/solver/
npm.cmd --prefix web run build
python tests/web/e2e_browser_qa.py
python -m solver.cli solve --instance builtin:A-n32-k5 --algorithm hybrid_aco --aco-variant mmas --local-search 2opt_relocate_swap_star --ls-top-k 4 --beta 3.5 --rho 0.15 --seed 42
```

`python -m experiments.analyze` and `python -m experiments.generate_report` regenerate aggregation and report output from local evidence; `npm.cmd --prefix web run sync-artifacts` updates bundled web data afterward. Do not treat saved screenshots or old audit counts as fresh measurements.

## Repository

`solver/` — pure Python kernel · `api/` — FastAPI workers/SSE/exports · `experiments/` — benchmark and analysis pipelines · `data/` — fixtures and source hashes · `web/` — React/TypeScript/Three.js/GSAP · `tests/` — solver/API/contracts/browser QA · `studio/` — procedural media scripts · `artifacts/` — saved runs, tables, plots and traces.

Preserved audits: [independent baseline](memory/independent_audit/INDEPENDENT_AUDIT.md) and [prior verification](artifacts/verification/AUDIT.md). Fresh continuation evidence is stored separately in `memory/continuation/`. Blender is unavailable on this host; model screenshots are browser WebGL captures, not Blender renders. Local open-licensed model credits are in [ATTRIBUTION.md](web/public/models/ATTRIBUTION.md). No public deployment is claimed.
'''
readme.write_text(text,encoding='utf-8')
