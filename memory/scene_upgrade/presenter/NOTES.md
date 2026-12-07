# Presenter scene upgrade

Updated 2026-12-07. Source ownership: `web/src/pages/PresentPage.tsx` and `web/src/styles/presenter.css`. Root owns the shared camera/scene implementation and Home.

## Decisions

- Keep one scene, with controls above and inspection/replay below. No inspector covers the model.
- Default city chapters to a manually usable orbit camera; Plan and Story remain explicit camera modes. Zoom and reset use the shared camera contract.
- Customer/route selection is available through pickable geometry and native keyboard-accessible selects. Focus is deliberate; the shared rig responds to a changing focus key. Truck following is independent of route selection.
- The layer disclosure controls actual visibility, route elevation and playback speed. It never changes graph distances or route costs.
- Chapter 1 starts on the archived validated baseline result so all customers and route assignments are inspectable immediately. The archived result is visibly distinguished from an event replay, and its cost is not called an aggregate statistic.
- Replay range/previous/next use actual recorded event indices. The selected event's routes, candidates and best-so-far values drive the scene. A scrub creates an explicit cursor; subsequent playback advances that cursor.
- Chapters 4/5 remain tied to the exact selected teaching decision (initial seq 7 by default). Their scrubber is disabled with an explanation, preserving capacity mask and recorded probabilities. The existing Interactive decision selector remains available.
- Pausing replay stops vehicle playback without applying reduced-motion mode to camera controls. System reduced motion and capture mode continue to suppress animation.
- 2D/fallback mode keeps customer and route inspection, while disabling controls that require a 3D camera.

## Verification

`npm.cmd run typecheck` passed during implementation. Root performs the integrated build and final checks.

`python -u memory/scene_upgrade/presenter/qa_presenter.py` passed eight targeted checks against the existing Vite source server on port 5173:

1. Customer selection, camera mode, focus, zoom and reset.
2. Route load/distance inspection and truck-follow toggle.
3. Layer toggles and exact single-event stepping/scrubbing.
4. Chapter 4 retains seq 7 and recorded 51.43% probability.
5. Manual camera controls remain usable on paused teaching replay.
6. Accessible 2D customer selection and 3D-control disablement.
7. No horizontal overflow at 390px.
8. No horizontal overflow at 768px.

The run recorded zero console/page errors. Screenshots and `qa_report.json` are stored beside this note. This is targeted development-server verification, not a new full benchmark or a production performance measurement. Root's shared rig continued to evolve during integration; its final integrated QA is authoritative for camera rendering.
