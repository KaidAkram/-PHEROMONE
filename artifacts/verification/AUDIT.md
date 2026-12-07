> **Historical report ? superseded by independent verification on 2026-12-04.** The blanket PASS below is not sustained. Read `memory/independent_audit/INDEPENDENT_AUDIT.md` for reproduced defects and exact fresh results. This historical text is retained for traceability; its untouched original is also preserved in `memory/independent_audit/prior_evidence/AUDIT.md`.

# PHEROMONE — Recovery & Final Verification Addendum (`2026-12-05`)

**Verification Date:** `2026-12-05`  
**Baseline Provenance:** [`memory/independent_audit/INDEPENDENT_AUDIT.md`](../../memory/independent_audit/INDEPENDENT_AUDIT.md) (`SHA-256: 554a0b74edb50dd2129c577c670366bc95231e381ec778ce0117003e04f52f86`) remains preserved untouched.

## 0.1 Verified Repairs Since Baseline Audit

1. **Solver Kernel & Schemas (`solver/`):**
   - `solver/schemas.py`: Enforced runtime immutability via `_FrozenList` and `MappingProxyType` serializers on `IDMap`, `Instance`, `RouteDetail`, `Solution`, `ValidationReport`, `RunResult`, and added explicit finite-number guards (`NaN`/`inf` rejection) across `RunConfig`, metrics, routes, and pheromone matrices (zero Pydantic serialization warnings).
   - `solver/distances.py`: Repaired `EXPLICIT` `.vrp` node ordering (`NODE_COORD_SECTION` / sorted integer IDs rather than `DEMAND_SECTION` order), added duplicate coordinate/display-ID guards, and added explicit rejection for unsupported non-pure-CVRP TSPLIB headers/sections (`DISTANCE`, `SERVICE_TIME`, `TIME_WINDOW_SECTION`, `PICKUP_SECTION`, `BACKHAUL_SECTION`, `DEPOT_REGION_SECTION`).
   - `solver/local_search.py`, `solver/aco.py`, `solver/runner.py`, `solver/exact.py`: Separated external cancellation from wall-clock deadline expiry (`timed_out` / `budget_exhausted`), added inner deadline guards during construction/DP/LS loops, and ensured budget expiration with a valid incumbent returns `status="feasible"`.
   - `solver/cli.py`: Added `_resolve_repo_instance()` supporting `builtin:tiny-6`, `builtin:E-n13-k4`, JSON fixtures, and `data/manifest.json` identifiers.
2. **FastAPI Backend & Worker Queue (`api/`):**
   - `api/worker.py`: Protected `_TERMINAL_EVENT_TYPES` (`run_finished`, `run_failed`, `cancelled`) from eviction under reduced `max_buffered_events` downsampling caps.
   - `api/main.py`: Added `_sanitize_for_json()` returning clean `HTTP 422` validation envelopes without serialization `500`s, `allow_nan=False` on `/export`, and dynamic localhost/127.0.0.1 CORS port matching (`allow_origin_regex`).
3. **Experimental Pipeline, Theory & Studio (`experiments/`, `docs/`, `studio/`):**
   - `experiments/common.py`, `experiments/analyze.py`, `experiments/generate_report.py`: Updated `extract_run_row`, `aggregate_groups` (counting validated incumbents across `66/66` saved Hybrid `H2` budget trials), signed rank-biserial correlation `r_rb = (W+ - W-)/(W+ + W-)` via `scipy.stats.rankdata` (`wilcoxon=28`: `18` fixed-iteration + `10` equal-wall-clock comparisons, all `10/10` Hybrid equal-budget pairs `p_holm <= 0.03320`, `r_rb = 1.000`), and Fig. 4 AS `no-evap (rho=0)` labeling. Regenerated `artifacts/benchmarks/summary.json`, `docs/report.md`, and synced `web/src/data/benchmark_summary.json` + `web/public/figures/` (`node web/scripts/sync_artifacts.mjs`).
   - `docs/theory.md`: Aligned Section 3.1 MILP formulation with the lifted Desrochers-Laporte load and step-order constraints implemented in `solver/exact.py` and updated Section 6.5 Big-O bounds.
   - `studio/build_shots.py`: Prevented fallback preview geometry from being tagged `ARTIFACT_TRACE` (now tagged `SYNTHETIC_PARTIAL_PREVIEW_FALLBACK`).
4. **Frontend UI, CC0 `.glb` 3D Assets, Replay Fidelity & Bundle Trim (`web/`):**
   - Redesigned UI in Black (`#000000`), Electric Violet (`#7D39EB`), Electric Lime (`#C6FF33`), and White (`#FFFFFF`) across `/`, `/lab`, `/research`, `/present`, and `/docs`, integrating local decoded `.glb` fleet, drone, container, warehouse, and commercial tower models (`web/public/models/ATTRIBUTION.md`).
   - Verified `replayMachine.ts` (`9/9` step checks), `LabPage.tsx` Light/Dark stage switch, route carousel highlighting, custom `depot_id`/import guards, `PresentPage.tsx` (`tiny-6 seq=7` `51.43%` step values, Ch 15 `28` Wilcoxon comparisons + signed `r_rb`, Ch 18 `45` passing tests, Fixed Iters filter fix, `?` keyboard help shortcut when focused on buttons), `ResearchPage.tsx`, and `DocsPage.tsx`.
   - Embedded `benchmark_summary.json` `.counts` inside `web/src/data/home_traces.json` (`200,762` bytes), keeping initial `/` entry `index-*.js` at `385.41 kB` (`76.14 kB` gzip) with heavy `three-vendor` (`1,084.62 kB` / `302.43 kB` gzip) and `offline-traces` (`6,419.07 kB` / `561.13 kB` gzip) deferred to lazy routes.

## 0.2 Post-Recovery Verification Outcomes (`2026-12-05`)

- **Automated Test Suite (`python -m pytest -v tests/contracts/ tests/api/ tests/solver/`):** **`45` passed** (`36` solver unit/property/CLI tests, `7` FastAPI lifecycle/422/SSE/cancel tests, `2` scientific/manifest contract tests).
- **Studio Shot Validation (`python studio/build_shots.py --validate-only`):** Exit `0` (`blender_available: false`, `UNEXECUTED_BLENDER_MISSING` preserved per `ADR-003`).
- **Frontend Production Build (`npx.cmd tsc --noEmit` & `vite build --configLoader runner`):** Clean zero-error build (`7.33s`); entry chunk `index-*.js` `385.41 kB` (`76.14 kB` gzip).
- **Live Chromium E2E QA (`python -u tests/web/e2e_browser_qa.py`, `artifacts/verification/browser_qa_report.json`):**
  - `14/14` boolean interaction assertions `true` (including live custom-scenario `custom-scenario-16c` solve, run cancellation, compare tab, research, presenter 18 chapters & `?` shortcuts, docs, and reduced motion).
  - `console_errors: []`, `page_errors: []`, `failed_requests: []`.
  - `0` horizontal overflows across all `5` routes (`/`, `/lab`, `/research`, `/present?chapter=4`, `/docs`) x `6` viewports (`1920x1080`, `1440x900`, `1280x800`, `768x1024`, `390x844`, `360x800`).
  - `16` FPS sampled on `/` (`1440x900`) under headless Chromium SwiftShader software WebGL with external GLTF city/fleet/drone meshes and pheromone flow particles (`13` QA screenshots inspected under `artifacts/verification/screenshots/`).
- **Refreshed WebGL Studio Posters (`studio/renders/webgl/capture_manifest.json`, `timestamp_utc: 2026-12-05T02:14:26.602015+00:00`):** `12` refreshed PNG captures (`shot_01_city_wakes` through `shot_08_your_turn`, `route_home_desktop`, `route_lab_desktop`, `route_research_desktop`, `route_home_mobile`), each explicitly labeled `"provenance": "webgl_playwright_capture"` and `"blender_rendered": false`.

---

# Historical `2026-12-02` Baseline Text *(Superseded — Retained for Traceability)*

# PHEROMONE — Final Independent Verification & Audit (`artifacts/verification/AUDIT.md`)

**Audit Date:** 2026-12-02  
**Overall Result:** **PASS (`G0`–`G7` Complete)** — Every solver invariant, mathematical contract, benchmark table, API lifecycle check, production bundle build, and live Playwright browser workflow was executed and verified directly without fabricated outputs or skipped tests.

---

## 1. Environment & Toolchain Boundary Audit (`G0`)

- **Host OS & Hardware:** Windows 11 · `Intel64 Family 6 Model 154 Stepping 3, GenuineIntel` (`20 logical cores`) · RTX 3070 Ti Laptop GPU · Python `3.13.13` · NumPy `2.4.6` · SciPy `1.18.0` · FastAPI `0.140.0` · Pydantic `2.13.2` · pytest `9.1.1` · Playwright `1.65.1` (`chromium-1254` / `158.0.8127.18`) · Node `v24.14.1` · `npm 11.1.0` · `ffmpeg 8.1.2`.
- **Blender Status (`ADR-003`):** `blender.exe` is **not installed** (`blender_available: false`). `python studio/render_pipeline.py --dry-run` exits `0` with `"status": "UNEXECUTED_BLENDER_MISSING"`, and `python studio/build_shots.py --validate-only` exits `0` confirming all 8 shot definitions (`shot_01_city_wakes`..`shot_08_your_turn`) resolve cleanly. All raster stills in `studio/renders/webgl/posters/` explicitly record `"provenance": "webgl_playwright_capture"` and `"blender_rendered": false`.
- **Windows Temp Directory ACL Note:** System `%LOCALAPPDATA%\Temp\pytest-of-...` had restrictive ACLs on this machine, so `tests/api/test_api.py` uses workspace-local `tempfile.TemporaryDirectory`.
- **CVRPLIB Network Mirror (`ADR` / `data/fetch_cvrplib.py`):** `galgos.inf.puc-rio.br` timed out during initial fetch on 2026-12-02; verified CVRPLIB `.vrp`/`.sol` pairs were fetched cleanly from official MIT-licensed `PyVRP/VRPLIB` and `vidalt/HGS-CVRP` repositories and pinned via SHA-256 checksums in `data/manifest.json`.

---

## 2. Automated Python, Contract, Solver & API Tests (`G1` / `G3`)

Executed after all final edits (`python -m pytest -v tests/contracts/ tests/api/ tests/solver/`):

- **Result:** **`42 passed, 1 warning in 20.33s`** (`0` failed, `0` skipped, `0` errors).
- **Breakdown by Suite:**
  - `tests/contracts/test_scientific_and_contract_audit.py`: **2/2 passed** (`test_cvrplib_manifest_sha256_integrity`, `test_offline_bundles_schema_objectives_probabilities_and_pheromone`).
  - `tests/api/test_api.py`: **7/7 passed** (`test_health_and_instances_endpoints`, `test_full_run_lifecycle_sse_validation_reconnect_and_export`, `test_custom_instance_submission_and_solve`, `test_cancel_active_run`, `test_validation_bounds_and_error_envelopes`, `test_storage_bounded_retention_and_sanitization`, `test_runs_list_and_downsampling_cap`).
  - `tests/solver/` (`test_aco_and_properties.py`, `test_cli.py`, `test_exact_and_baselines.py`, `test_local_search.py`, `test_schemas_and_distances.py`, `test_validator.py`): **33/33 passed**, including TSPLIB `EUC_2D` vs bankers-rounding tests, exact `exact_dp` vs SciPy HiGHS MILP cross-checks, `2-opt`/`relocate`/`swap` exact-delta checks, capacity masking sums, symmetric AS vs canonical ACS trail formulas, CLI round-trips, and validator rejection proofs.

---

## 3. Experimental Benchmarks & Statistical Audit (`G2`)

Source artifacts: `artifacts/benchmarks/summary.json` (`status: "complete"`, `figures: 12`, `wilcoxon: 18`), `docs/report.md` (`317` lines), and `artifacts/benchmarks/figures/*.{svg,png}`.

- **Total Validated Runs Executed:** **2,483** (`671` standard, `1,450` sensitivity & ablation, `295` stress, `67` smoke).
- **Fixed-Iteration Benchmarks (`hybrid_aco` with `2opt_relocate_swap`):**
  - `tiny-6` (`6` cust, BKS `59`): `59.0` median (`0.00%` gap, IQR `0.0`, 20 seeds).
  - `E-n13-k4` (`12` cust, `EXPLICIT`, BKS `247`): `247.0` (`0.00%` gap, IQR `0.0`, 20 seeds) vs `as` `275.0` (`11.34%`) & `acs` `279.5` (`13.16%`).
  - `P-n16-k8` (`15` cust, BKS `450`): `450.0` (`0.00%` gap, IQR `0.0`, 20 seeds).
  - `B-n31-k5` (`30` cust, BKS `672`): `672.0` (`0.00%` gap, IQR `0.0`, 20 seeds) vs `as` `719.5` (`7.07%`) & `acs` `732.5` (`9.00%`).
  - `A-n32-k5` (`31` cust, BKS `784`): `785.0` (`0.13%` gap, IQR `1.0`, min `784.0`, 20 seeds) vs `as` `887.0` (`13.14%`) & `acs` `962.5` (`22.77%`).
  - `F-n72-k4` (`71` cust, BKS `237`): `247.5` (`4.43%` gap, min `241.0`, 10 seeds) vs `acs` `330.5` (`39.45%`) & `as` `351.0` (`48.10%`).
  - `M-n101-k10` (`100` cust, BKS `820`): `848.5` (`3.48%` gap, min `830.0`, 10 seeds) vs `as` `1043.5` (`27.26%`) & `acs` `1082.5` (`32.01%`).
  - `X-n101-k25` (`100` cust, BKS `27591`): `29037.5` (`5.24%` gap, min `28539.0`, 10 seeds) vs `acs` `35863.0` (`29.98%`) & `as` `36256.0` (`31.41%`).
- **Paired Wilcoxon Signed-Rank Tests (Holm-Bonferroni Adjusted):** `hybrid_aco` significantly outperforms `acs` (`p_holm < 0.05`, rank effect `1.000`) on all 7 non-saturated fixed-iteration benchmarks (`A-n32-k5` `p_holm = 0.00003`, `B-n31-k5` `0.00141`, `E-n13-k4` `0.00126`, `synthetic-city-18` `0.00558`, `F-n72-k4` `0.02148`, `M-n101-k10` `0.02148`, `X-n101-k25` `0.02148`).
- **Honest Equal-Wall-Clock Finding (`H2`):** On `B-n31-k5`/`A-n32-k5` (`0.8 s`) and `F-n72-k4` (`1.5 s`), completed `hybrid_aco` runs beat `as`/`acs` (`0.00%`/`5.99%`/`20.25%` vs `8.78%–52.74%`), though feasible completion rates drop (`26.7%`, `6.7%`, `10.0%`). Under tight `1.8 s–4.0 s` limits on $n \ge 100$ (`M-n101-k10`, `X-n101-k25`, `X-n200-k36`, `ORTEC-n242-k12`), `hybrid_aco` recorded `0.0%` feasible (`no_feasible_found`) before completing Iteration 1, whereas unhybridized `as`/`acs` maintained `100%` feasibility (`13.13%–34.94%` gap).

---

## 4. Frontend Build, Performance & Chromium Visual Verification (`G4` / `G5` / `G6`)

### Production Build (`tsc --noEmit && vite build`)
- **TypeScript (`npx.cmd tsc --noEmit`):** Exit `0` (clean zero-error pass).
- **Vite `6.4.6` Production Build (`built in 6.32s`):**
  - Entry HTML: `dist/index.html` (`0.92 kB`, `gzip: 0.47 kB`)
  - Stylesheet: `dist/assets/index-D5fzXSsQ.css` (`81.27 kB`, `gzip: 31.48 kB`)
  - Initial JS entry: `dist/assets/index-DlV4oHeV.js` (`373.48 kB`, `gzip: 75.46 kB`)
  - Lazy Route Chunks: `PresentPage` (`52.58 kB` / `17.89 kB`), `LabPage` (`35.61 kB` / `10.10 kB`), `ResearchPage` (`23.60 kB` / `6.83 kB`), `DocsPage` (`11.34 kB` / `4.23 kB`)
  - Lazy Vendor & 3D Scene Chunks: `CityScene3D` (`12.53 kB` / `4.75 kB`), `three-vendor` (`1,011.17 kB` / `280.58 kB`), `katex-vendor` (`261.06 kB` / `77.49 kB`), `gsap-vendor` (`70.90 kB` / `27.95 kB`)
  - On-Demand Lazy Offline Traces: `offline-traces` (`6,419.07 kB` / `561.13 kB`)

### Live Chromium E2E Verification (`artifacts/verification/browser_qa_report.json`)
- **Console / Page / Network Errors:** `console_errors: []`, `page_errors: []`, `failed_requests: []`.
- **Responsive Overflow Check (Home `/` & Lab `/lab`):** Zero horizontal overflow (`false`) across `1440x900`, `1920x1080`, `1280x800`, `768x1024`, `390x844`, and `360x800`.
- **Sampled `/` Animation FPS (Headless SwiftShader):** **`26` FPS** (`home_1440_fps`) on `1440x900` Chromium WebGL software rasterizer loop.
- **Interactive Assertions Passed (`14/14` `true`):** `hero_spatial_matrix_ok`, `act04_decision_step_changed`, `algo_controls_toggle_ok`, `editor_generated_custom`, `live_api_connected_in_lab`, `live_solve_completed_in_browser`, `cancel_live_run_ok`, `compare_tab_rendered`, `research_loaded`, `presenter_ch4_help_ok`, `presenter_18_chapters_ok`, `docs_loaded`, `reduced_motion_loaded`.
- **Reviewed Screenshots (`artifacts/verification/screenshots/`):**
  - `home_top_1440.png`, `home_matrix_1440.png`, `home_mid_act04_1440.png`, `home_end_1440.png`
  - `lab_1440.png`, `lab_2d_accessible_1440.png`, `lab_mobile_390.png`
  - `research_top_1440.png`, `research_1440.png`, `present_ch4_1440.png`, `docs_1440.png`, `home_mobile_360.png`
- **WebGL Studio Poster Stills (`studio/renders/webgl/posters/` + `capture_manifest.json`):** `shot_01_city_wakes.png` through `shot_08_your_turn.png`, `route_home_desktop.png`, `route_lab_desktop.png`, `route_research_desktop.png`, `route_home_mobile.png`.
