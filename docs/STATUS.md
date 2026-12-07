# PHEROMONE — Current verification status

Updated 2026-12-07T00:25:29.881729+00:00. This local continuation supersedes earlier UI, corpus-count and test-count status claims. Earlier audits remain preserved at [independent audit](../memory/independent_audit/INDEPENDENT_AUDIT.md) and [prior recovery audit](../artifacts/verification/AUDIT.md).

| Area | Fresh evidence | Result |
|---|---|---|
| Python solver/API/contracts | 49 cases; one upstream Starlette/httpx deprecation warning | Passed |
| Production frontend | TypeScript + Vite build; large lazy offline-trace and Three.js chunks still generate size advisories | Passed |
| Standard aggregation | Independently recomputed all 87 standard medians/counts | Exact match |
| Supplemental solve reproduction | 12 fixed-seed runs over E-n13, B-n31 and A-n32 × AS/ACS/MMAS/Hybrid | Every objective matched preserved costs |
| MMAS event replay | Eight authoritative matrix checkpoints, seven forced stagnation resets, nine existing replay checks | Max matrix error 0 |
| Production browser | 14 Boolean interaction checks, five routes × six viewport sizes, live custom/tiny solve, cancellation, editor, compare, presenter and reduced motion | Passed; zero console/page/request errors and zero horizontal overflows |
| Observatory interaction | 13 focused checks, including route follow, layer separation, drag orbit, fullscreen, algorithm switching, keyboard spatial index and SVG fallback | Passed |
| Final presentation refinement | Eight production checks: actual A-n32 archived solution in chapters15–17, interactive replay in each, mobile navigation/scroll reset and command palette | Passed |
| Visual inspection | Desktop city/matrix, mobile390/360, reduced-motion 3D, route inspector, Lab, Research, Docs and Presenter screenshots | Inspected locally |
| Local launch | `python scripts/dev.py --api-port 8001 --web-port 5174` served API and web HTTP 200; owned servers stopped afterward | Passed |

## What changed

The experience now uses a navy/ivory/mint architectural direction, an interactive city observatory, a pointer-responsive spatial index and refined typography. Route selection works through the scene and accessible route controls. Visual layer separation preserves solver geometry and costs. The scene exposes architecture/trail toggles, orbit/plan cameras, follow-vehicle inspection and fullscreen. Offscreen scenes load near the viewport and stop continuous rendering while hidden. The explicit 2D mode keeps meaningful graph controls and removes inert 3D controls.

Scientific repairs include authoritative MMAS bounds, deposits and reset telemetry; exact replay of those events; honest intermediate-state handling for historical traces; and CLI support/forwarding for MMAS and 2-opt*. Research and Presenter read current benchmark aggregates. A-n32 evidence chapters now use the actual archived A-n32 trace instead of silently falling back to City-18. Archived ACS examples are labeled separately from the calibrated MMAS study. Documentation and report generation distinguish executed outcomes, valid incumbents, tuning data, held-out instances and exploratory comparisons.

## Evidence and limits

- [Production browser report](../memory/continuation/browser_final/browser_qa_report.json), [focused interaction report](../memory/continuation/observatory_qa/report.json), [science review](../memory/continuation/science/review.json), [independent recomputation/sample solves](../memory/continuation/science/study_verification.json), and [delivery manifest with source hashes](../memory/continuation/verification.json).
- Saved corpus: 2,759 executions and 51 paired statistical comparisons. All outcomes are retained; execution count is not a feasibility count. The full corpus was not rerun. Supplemental checks did not produce new uncontended timing comparisons.
- The reported headless Chromium hero requestAnimationFrame sample was 16 FPS under software WebGL. This is a local observation, not a hardware performance guarantee.
- MMAS is a disclosed CVRP adaptation. The calibration uses three tuning instances and eight named held-out instances; P-n16 in the standard table is tuning data. No industrial state-of-the-art, broad generalization or learned-model retraining claim is made.
- The requested [Tuba Ozkan reference](https://tubaozkan.com/) was readable via web tools, but rendered motion was unavailable through the browser host. The design is an original interpretation, not a measured animation copy.
- Blender remains unavailable. Images here are real browser WebGL captures. Model credits remain in [ATTRIBUTION.md](../web/public/models/ATTRIBUTION.md).
- Local-only delivery. No public deployment or new sharing permissions are claimed. Historical screenshots and audit files remain preserved; new evidence is stored separately under `memory/continuation/`.

Run from the project root: `python scripts/dev.py`. See [README](../README.md) for dependencies, alternate ports and manual startup.


## Scene interaction refinement — 2026-12-07

The Home observatory and Presenter scenes received a further visual and interaction pass in response to the supplied screenshots. The city now uses solid architectural materials, facade detail, original miniature street/park geometry and a clearer depot apron. Oversized landmark clutter was removed. Camera fitting uses the actual view frustum; explicit zoom and focus can inspect details without altering solver geometry.

Both views support direct orbit, zoom/reset, customer and route selection, focus and vehicle following. Home adds customer lookup, fleet pace, labels, a capacity readout and clickable route stops. The Presenter adds an unobstructed scene toolbar, layer controls, customer/route inspectors, saved-result/event views, a real event scrubber and exact one-event stepping. Chapters 4/5 remain tied to their recorded probability decision. Pausing fleet playback no longer disables camera control.

Fresh verification: production build passed; ten scene checks passed (including screenshot pixel comparisons of actual camera movement); fourteen full-stack browser checks passed across five routes and six sizes, with zero console/page/request errors and no horizontal overflow. A local WebGL counter sampled zero draw calls during a paused 400 ms interval, then verified rendering resumed for auto orbit. This is a bounded local observation, not a general hardware performance promise. All 34 previously hashed solver/API/experiment and bundled-data files remained identical.

This scene checkpoint supersedes the earlier continuation manifest for the files it changes. See [new scene verification](../memory/scene_upgrade/verification.json), [rendered interaction checks](../memory/scene_upgrade/qa/report.json), [full browser report](../memory/scene_upgrade/browser/browser_qa_report.json), and [screenshots](../memory/scene_upgrade/qa/home_desktop.png). The user’s existing localhost server was kept running.

## Interactive 3D System Architecture, Showcase Media & GitHub Delivery — 2026-12-07

- Added interactive 3D architecture stack (`web/src/data/architectureGraph.ts`, `web/src/three/ArchitectureScene3D.tsx`, `web/src/components/Architecture3DExplorer.tsx`, `web/src/styles/architecture.css`) integrated at `/docs#architecture-3d` and via Command Palette (`Ctrl+K`). Features 5 vertical tier slabs, 14 clickable module monoliths, animated pipeline conduits (`All Systems`, `Live SSE Pipeline`, `Exact Oracle & Contracts`, `Calibration & Evidence`), Explode Stack slider, Isometric/Front/Top/Reset camera presets, on-demand idle frame loop (`frameloop`), and accessible 2D SVG blueprint fallback.
- Verified end-to-end after final edits: `49/49` pytest tests pass; `tsc --noEmit` & `vite build --configLoader runner` pass; full Chromium QA (`tests/web/e2e_browser_qa.py`) passed `14/14` interactions across all `5` routes and `6` viewports (`0` console/page/HTTP errors, `0` overflow); and WebGL pixel-delta & media capture checks verified `front_camera_delta = 0.13949`, `explode_slider_delta = 0.12989`, inspector navigation, and 2D blueprint SVG fallback.
- Authored showcase `README.md` with animated WebGL GIF captures, Mermaid topology + SSE sequence diagrams, KaTeX equations, empirical tables, and 10-page PDF report links (`docs/media/`).
