# PHEROMONE — Verification & Gate Status (`docs/STATUS.md`)

**Last Updated:** 2026-12-02  
**Overall Project Status:** `ALL GATES COMPLETE` (with documented host boundary `ADR-003`: `blender.exe` absent on host -> Blender scripts verified syntactically & dry-run cleanly, visual captures generated via real Chromium WebGL + `ffmpeg`).

---

## Gate Summary (`G0` – `G7`)

| Gate | Scope | Status | Verification Evidence |
|---|---|---|---|
| **G0** | Environment audit, architecture & ADRs | `DONE` | [ARCHITECTURE.md](./ARCHITECTURE.md), [DECISIONS.md](./DECISIONS.md) (`ADR-001`–`ADR-006`) |
| **G1** | Pure-Python CVRP solver core, validator, baselines, AS/ACS/Hybrid ACO, exact DP + SciPy HiGHS MILP oracle, CLI & tests | `DONE` | [pyproject.toml](../pyproject.toml), `solver/`, `tests/solver/` (`33` solver + `2` contract checks passing) |
| **G2** | Verified CVRPLIB manifest (SHA-256), synthetic/stress fixtures, theory monograph, 2,483 benchmark runs, statistical analysis, SVG/PNG figures & report | `DONE` | [manifest.json](../data/manifest.json), [theory.md](./theory.md), [report.md](./report.md), [summary.json](../artifacts/benchmarks/summary.json) |
| **G3** | FastAPI backend, bounded `ProcessPoolExecutor` workers, SSE streaming + `after_seq`, cancellation, SQLite persistence & integration tests | `DONE` | `api/`, `tests/api/test_api.py` (`7` API tests passing) |
| **G4** | Interactive React + Vite + Three.js/R3F + GSAP + KaTeX web app (`/`, `/lab`, `/research`, `/present`, `/docs`), offline trace replay & 2D SVG accessible fallback | `DONE` | `web/src/`, Vite `6.4.6` clean TypeScript + production bundle |
| **G5** | Live full-stack Playwright Chromium verification across 6 viewports (`1920x1080` down to `360x800`), zero console/page/HTTP errors, screenshot review | `DONE` | [browser_qa_report.json](../artifacts/verification/browser_qa_report.json), `artifacts/verification/screenshots/` |
| **G6** | Procedural cinematic studio builders (`studio/`), manifest-driven WebGL poster capture (`capture_webgl_media.py`), presenter script & case study populated from real artifacts | `DONE` | [studio/README.md](../studio/README.md), [capture_manifest.json](../studio/renders/webgl/capture_manifest.json), [presentation.md](./presentation.md), [CASE_STUDY.md](./CASE_STUDY.md) |
| **G7** | Root documentation, independent final verification sweep, & audit report | `DONE` | [README.md](../README.md), [AUDIT.md](../artifacts/verification/AUDIT.md) |

---

## Host Tooling & Documented Boundaries (`ADR-003`)

- **Host OS & Runtime:** Windows 11, Python `3.13.13`, NumPy `2.4.6`, SciPy `1.18.0` (HiGHS `milp`), FastAPI `0.140.0`, Playwright `1.65.1` + Chromium `158.0.8127.18`, Node `v24.14.1`, `ffmpeg 8.1.2`.
- **Blender (`studio/*.py`):** `blender.exe` is **not installed** on this workstation (`ADR-003`). Procedural Blender Python builders pass `py_compile`, `build_shots.py --validate-only`, and `render_pipeline.py --dry-run` (exiting explicitly with `UNEXECUTED_BLENDER_MISSING` — never fabricating `.blend` renders). All visual stills in `studio/renders/webgl/posters/` carry explicit metadata `"provenance": "webgl_playwright_capture"` and `"blender_rendered": false`.
- **Temporary Directory Note (Windows):** `%LOCALAPPDATA%\Temp\pytest-of-...` on this host carries restrictive ACLs; `tests/api/test_api.py` creates workspace-local temporary directories via `tempfile.TemporaryDirectory(dir=...)`.
