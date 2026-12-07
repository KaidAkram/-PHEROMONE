# PHEROMONE — Independent Verification and Research Code Audit

**Audit date:** 2026-12-04. **Baseline:** repository state recorded in [source_sha256_before.json](source_sha256_before.json), before any application redesign or fixes. **Verdict:** the historical blanket claim `ALL GATES COMPLETE` is **not independently sustained**. No CRITICAL defect was observed. Multiple HIGH scientific/data-contract defects were reproduced. The existing automated tests pass, but do not cover the reproduced failures.

This report separates freshly executed checks, arithmetic recomputation of historical artifacts, source-only concerns, and historical screenshots. Original scientific source and original benchmark artifacts were not edited during the audit. Audit scripts, logs, generated builds, and isolated run storage are verification outputs. Subsequent redesign work must not be presented as part of this baseline audit.

The original source hashes include `solver/aco.py = 16f46f72e506cc8907181df094532cabfee0d204d2c3f208af7b332148fb083a`, `solver/distances.py = bc42dec9e4548e3f36236f4ee77d5a2d695d9a7fac68cf8b6c510d6e8139a595`, and `web/src/engine/replayMachine.ts = 51fd28e1094133dd5d410d8ab7843772bb1107f271fef2d3ce669ce166085691`. The complete inventory is linked above.

## 1. System comprehension summary

### Architecture and scientific contract

The pure Python `solver/` package defines Pydantic schema version **1.0**, normalizes the depot to index 0 with reversible original IDs, builds symmetric TSPLIB `EUC_2D` or explicit cost matrices, and shares one validator across deterministic baselines, ACO variants, and an exact subset-partitioning oracle. The objective is total depot-to-depot fleet cost; vehicle count is a constraint where configured, not an implicit second objective. Customer-only stop lists are the internal route representation; depot departure/return arcs are added in validation and visualization.

The validator independently rebuilds the cost matrix, checks exact customer coverage, rejects duplicate/out-of-range/internal-depot stops and empty routes, checks route capacities and configured fleet caps, and reconstructs route and total costs. This is a strong design boundary, but it cannot detect a matrix parsed against the wrong original node IDs, and mutable nested instance collections can invalidate earlier schema checks.

Nearest Feasible Neighbor uses deterministic distance/index tie-breaking. Clarke-Wright orders savings and reverses endpoint routes before capacity-feasible merges. Local search applies intra-route 2-opt and inter-route relocate/swap with exact symmetric edge deltas, capacity checks, and empty-route removal. The exact DP computes optimal feasible subset tours and an optimal partition; the implemented HiGHS MILP independently includes load and visit-order constraints. Neither heuristic feasibility nor a flat convergence curve proves optimality.

AS and ACS have materially separate code paths. AS uses roulette selection, iteration-wide evaporation, and deposits from all validated feasible ants on distinct undirected edges. ACS fixes alpha = 1 in canonical mode, uses the q0 greedy/roulette decision, applies local xi updates immediately, and globally updates only reference-best edges. Hybrid applies local search before selecting/depositing the polished solution. `SeedSequence.spawn()` supplies per-iteration/per-ant PCG64 streams. Teaching mode records decisions, masks, choices, and trail changes; benchmark mode reduces detail. There is a small numerical positive-trail floor. The documentary claim ACS starts at 1/L differs from code 1/(nL); the code follows the author-hosted canonical convention.

`experiments/` loads manifest/fixture instances, runs fixed-iteration jobs in isolated worker processes, runs wall-clock comparisons sequentially, saves scalar CSV/JSONL records and iteration histories, aggregates statistics, computes paired Wilcoxon/Holm tests, and generates report/figure artifacts. The current scalar aggregation conflates terminal status with feasibility, which materially distorts H2 conclusions.

`api/` exposes health, instances, benchmark summary, run creation/list/status, SSE replay/resume, cancellation, final results, and JSON/CSV export. CPU work runs in a two-worker spawn-based ProcessPoolExecutor, with queue limits, Manager IPC, throttled cancellation polling, buffered event fanout, UUID path validation, and SQLite plus atomic JSON persistence. The default CORS allowlist covers local origins. SQLite connections are explicitly closed. These boundaries are sensible for a local research application; passing the seven existing API tests is not proof that every error/deadline/overflow path is correct.

The React/TypeScript frontend consumes recorded bundles and live REST/SSE. It does not run the optimization algorithm in the browser. `replayMachine.ts` reconstructs playback state; SVG and R3F render the same graph layer. Decorative building geometry, the biological fork, camera movement, and truck playback are illustrative. They must remain distinct from solver wall-clock time, learned trail values, and objective distances. The biological metaphor is explicitly labeled, but reproduced replay and presenter defects violate the stronger claim that every displayed scientific value matches recorded telemetry.

### Five routes and the presenter

| Route | Design and behavior understood | Verification boundary |
|---|---|---|
| `/` | Eight GSAP narrative acts, synthetic City18 hero, CSS 3D/2D architectural matrix, actual tiny decision scrubber, baseline/Hybrid comparison, evidence preview. | Source reviewed; historical desktop/mobile screenshots inspected. Fresh read-only source-server browser checks and responsive sweep completed; the production live-run harness remains incomplete. |
| `/lab` | Live solve/cancel, parameter controls, replay and iteration scrubbers, candidate/route/trail inspectors, saved-run comparison, custom editor/generators, accessible 2D, convergence/entropy. Canvas remains mounted while Editor is open. | Production replay and generator payload probes reproduce defects; read-only controls and all six viewport widths were freshly checked; complete production live-run coverage remains incomplete. |
| `/research` | Four theory modules, six selectable artifact SVGs, Wilcoxon table, regime/instance/ablation/stress explorer. | Parsed benchmark JSON matches the authoritative summary; static explanatory text inherits scientific interpretation errors. |
| `/present` | Eighteen chapter definitions, URL chapter navigation, talk timers, keyboard controls, matrix drawer, equations/code/interactive drawers, probability/rounding/trail/budget demonstrations, capture framing. | Probability sandbox contradicts its claimed trace. The historical screenshot visibly repeats the incorrect frozen-step claim. |
| `/docs` | Launch/CLI instructions, architecture, scientific bounds, citations, copy controls. | Advertised `builtin:tiny-6` and benchmark builtin commands fail against the actual CLI registry. |

`studio/` contains eight-shot Blender builders, a dry-run/cache pipeline, and a separate browser capture pipeline. Blender absence is honestly declared; existing raster media is explicitly Chromium WebGL output. However, builder trace normalization can substitute preview geometry while labeling it artifact-derived, and old eight-shot-to-chapter mappings need qualification after the presenter became eighteen chapters.

## 2. Verification matrix — master specification G0–G7

These gate meanings follow [the master specification](../../PHEROMONE_Antigravity_Master_Prompt.txt), not the reordered labels in `docs/STATUS.md`. A passing command is reported separately from the broader gate verdict.

| Gate | Master scope | Fresh command/evidence and exact observed result | Independent verdict |
|---|---|---|---|
| **G0** | Foundation: actual source tree, environment/versions, git-safe plan, schemas, research scope, reproducible setup and license inventory. | [environment.json](environment.json): Python 3.13.13, NumPy 2.4.6, SciPy 1.18.0, Pydantic 2.13.2, pytest 9.1.1, FastAPI 0.140.0, Playwright 1.65.1. Source hashes saved; the root verifier rechecked all 121 original source hashes with zero drift before freezing this report. `web/package.json` requests React 18 rather than documented React 19. Python dependencies are broad lower bounds, not a pinned environment; clean-checkout installation was not attempted. | **PARTIAL** — environment observed; complete clean reproducibility not established. |
| **G1** | Solver fixtures/properties, feasibility, reproducibility, tiny optima, rounding, probabilities/masks, update rules, exact local-search deltas, edge cases, cancellation and event/final parity. | `python -m pytest -v tests/contracts/ tests/api/ tests/solver/`: **exit 0,42 passed,2 warnings,40.12s**,0 failed/0 skipped. Breakdown33 solver+7 API+2 contracts. [pytest.log](pytest.log). Tutorial **exit 0**. Independent tiny trace1042 events/360 decisions/756 masked records;0 errors/0 fresh semantic mismatches. DP/MILP59.0 agreement and packing infeasibility agreement. EXPLICIT ID-order counterexample202→12 reproduced. | **FAIL** — tests pass but parser/invariant defects remain. |
| **G2** | Executed smoke/raw/report, honest standard/research coverage, BKS comparability and all numeric UI labels checked against artifacts. | Independent recompute **exit 0**:2483 raw rows/distinct IDs;322 aggregate rows/8320 fields;0 aggregate/scalar metric errors;18p/Holm tests reproduced. [benchmark_recompute.json](benchmark_recompute.json). Raw suite totals67/671/1450/295. No full rerun of2483 solves. H2 no-feasible narrative contradicted by raw status/incumbent fields and fresh timing probes. | **FAIL** — arithmetic integrity passes; scientific interpretation does not. |
| **G3** | API lifecycle/contract/cancel/invalid input/timeout/reconnect/offline integration; production build and TypeScript. | Seven existing API tests pass within42. Independent invalid inputs return 500 where422expected; nonfinite trail contracts fail; reduced-cap buffer loses terminal. `npx.cmd tsc --noEmit` **exit 0**. `npm.cmd run build` **exit 1**, esbuild parent-directory ACL/config load error. Source-unchanged `npx.cmd vite build --configLoader native` **exit 0**, **11.96s**, matching historical chunk identities/sizes, with >500kBchunk warning. [build.log](build.log),[build_native.log](build_native.log). | **FAIL** — fallback build works; default build and uncovered API/frontend contracts fail. |
| **G4** | Real frontend/API browser verification of every CTA/editor/switch/run/replay/scrub/cancel/toggle/export/navigation/mobile/keyboard/reduced-motion; console/network/overflow and WebGL fallback. | Original E2E **exit 1** during startup (ACL/config and occupied port 8000); isolated harness **exit 1** after live solve/cancel, timing out on Routes after Compare. Extended harness **exit 0** catches its own selector/screenshot errors and is not a clean pass. Supplemental read-only browser script **exit 0** on pre-existing source server 5173: all five routes × six viewports = **30 measured cases**, zero horizontal overflow, empty console/page/HTTP/failed-request error arrays. Selected controls worked; home matrix/grid assertions are false in its report. [browser_existing/report.json](browser_existing/report.json). | **PARTIAL** — substantial fresh browser evidence, not a complete production full-stack pass. |
| **G5** | Visual quality, legibility, framing, contrast, clipping/geometry, motion/device behavior, measured frame times and actual bundle budgets. | Fresh desktop/mobile screenshots reviewed; native-build bundle metrics observed. The 30-case sweep has zero root overflow, but presenter mobile panel clipping/scroll and HUD overlap remain. Historical 26 FPS under SwiftShader was **not freshly reproduced**. No fresh frame-time sample. | **PARTIAL** — responsive root widths verified; visual defects and performance evidence limits remain. |
| **G6** | Independent objectives/probabilities, fairness/citations/provenance/failure interpretation, axes/colors, no heuristic optimality/fake savings, imagery/computation separation. | Independent probabilities/trails/PCG64 and DP/MILP checks pass on named fixtures. BKS/citation primary crosswalk completed, including explicitly labeled indexed CVRPLIB corroboration. H2, rank-effect, documentary MILP, replay/presenter, and studio provenance defects remain. | **FAIL**. |
| **G7** | Clean setup if feasible, documented launch processes, offline replay, report/figures/raw/presentation/evidence, locally deployable output, honest incomplete status. | Artifacts and fallback deployable build exist; offline recorded data exists. Advertised CLI builtin commands fail; default build fails under present ACL; clean installation not tested; browser gate incomplete. Existing `ALL GATES COMPLETE` overstates this evidence. | **FAIL** — not ready for unqualified independent sign-off. |

Warnings in the fresh pytest run were Starlette/httpx deprecation and inability to write the pytest node-ID cache under current ACLs. These were warnings, not skipped tests. The existing historical audit instead says42 passed/1warning/20.33s; that is a historical measurement, not the new result.

### CLI, tutorial, studio, and scientific commands

| Command | Exit/result observed | Evidence |
|---|---|---|
| `python -m experiments.tutorial_walkthrough` | **0**; tiny DP 59, NFN 77, CW 59; teaching AS 61,gap 3.39%; packing trap proven infeasible. | [tutorial.log](tutorial.log) |
| `python -m solver.cli solve --instance builtin:tiny-6 --algorithm exact_dp` | **1**, unknown builtin `tiny-6`. | [cli_tiny.log](cli_tiny.log) |
| `python -m solver.cli solve --instance builtin:E-n13-k4 --algorithm hybrid_aco --ants 16 --iterations 60 --seed 42` | **1**, unknown builtin `E-n13-k4`. The actual command uses spaced arguments. | [cli_e13.log](cli_e13.log) |
| Equivalent path-based tiny DP and E-n13 Hybrid commands | **0** each, valid costs**59.0/247.0**. | [cli_tiny_path.json](cli_tiny_path.json),[cli_e13_path.json](cli_e13_path.json) |
| `python -m solver.cli validate --instance data/cvrplib/A-n32-k5.vrp --sol data/cvrplib/A-n32-k5.sol` | **0**, recomputed cost **784.0**; argparse accepts `--sol` as an unambiguous abbreviation of `--solution`. | [cli_validate.log](cli_validate.log) |
| `python studio/build_shots.py --validate-only` | **0**,8 shots resolve; `blender_available:false`. Resolution success alone does not prove correct trace content. | [studio_validate.log](studio_validate.log),[studio_resolution.json](studio_resolution.json) |
| `python studio/render_pipeline.py --dry-run` | **0**, `UNEXECUTED_BLENDER_MISSING`. | [studio_dryrun.log](studio_dryrun.log) |
| Independent scientific/EXPLICIT/API/event-buffer probes | Final executions**0**, with reproduced errors described below. An initial scientific audit-script execution exited1 due to a NumPy boolean JSON serialization issue in audit code; corrected before successful rerun. | [scientific_findings.md](scientific_findings.md),[scientific_probes.log](scientific_probes.log) |

The CLI E-n13 command in the table is descriptive; the actual requested spelling was `--ants 16 --iterations 60 --seed 42`. No unsupported success is inferred from a different builtin name.

### Production bundle parity

The following are **Vite-reported decimal kB/gzip kB**, freshly emitted by the native-config-loader build. Do not substitute Python gzip-byte counts from [production_default_assets.json](production_default_assets.json), which use a different compression measurement. Original asset bytes/hashes are separately saved there.

| Chunk | Fresh kB | Fresh gzip kB | Historical AUDIT/CASE_STUDY parity |
|---|---:|---:|---|
| HTML |0.92|0.47|matches |
| CSS |81.27|31.48|matches |
| Initial JS |373.48|75.46|matches |
| CityScene3D |12.53|4.75|matches |
| ResearchPage |23.60|6.83|matches |
| LabPage |35.61|10.10|matches |
| PresentPage |52.58|17.89|matches |
| DocsPage |11.34|4.23|matches |
| GSAP |70.90|27.95|matches |
| KaTeX |261.06|77.49|matches |
| Three vendor |1011.17|280.58|matches |
| Offline traces |6419.07|561.13|matches size; **lazy/on-demand description is false** |

The offline chunk is a static dependency of eager HomePage through `offlineData.ts`. Manual chunk separation does not make it an on-demand import. Thus 373.48kB is not the complete first-route JS requirement. Scene-building code is dynamically imported, but graph/data loading must be assessed separately.

### Browser evidence and limitations before redesign

The historical `artifacts/verification/browser_qa_report.json` remains historical evidence. The original and isolated E2E runs failed as recorded above; an isolated Routes-click timeout is not by itself a reproduced product defect. The extended harness caught selector and screenshot errors and initially mislabeled a 1920 viewport that actually measured 1440; its exit 0 is not an all-pass result.

The corrected [browser_existing_readonly.py](browser_existing_readonly.py) exited **0** against the pre-existing Vite source server at 5173, with no API writes or process changes. Its [report](browser_existing/report.json) verifies exact root widths 1920, 1440, 1280, 768, 390 and 360 on all five routes: **30 cases, zero horizontal overflow**, `console_errors=[]`, `page_errors=[]`, `http_errors=[]`, `failed_requests=[]`. This is source-dev-server evidence, not a clean production-preview lifecycle pass.

Fresh successful checks include the Act 04 scrubber change, ACS alpha lock, AS inactive-parameter note, custom generation, Compare and Routes controls, all six Research figure tabs, presenter masking/matrix/help/chapter 18, and Docs command palette. The home matrix/grid booleans are **false**, despite the enclosing check being completed. Do not call those assertions passed. Live solve/cancel ran earlier in the isolated harness and was not repeated against the user's API. The generator's invalid payload is independently reproduced; generation alone does not establish solve success. Complete export/reconnect/reduced-motion/focus/WebGL-failure coverage remains unestablished.

### Exact master gate definitions

The following are quoted from the authoritative master specification, rather than treating similarly named historical status labels as equivalent:

> G0 foundation: actual source tree, environment/versions, git-safe plan, schemas, research scope, reproducible setup and license inventory. No unverified dependency assumptions.
> G1 solver: fixture and property tests cover route feasibility, reproducibility, known tiny optima, rounding, probabilities sum to one, infeasible masks, pheromone update order and values, local-search capacity and exact cost deltas, zero-distance, fleet exhaustion and cancellation. Independent validator passes every successful returned solution. Compare event-derived route against final solution. No fake tests or removed assertions.
> G2 experiments: at least smoke suite executed, raw artifacts and report generated from them; standard/research targets either executed or marked incomplete with precise commands and blockers. No claim of target completion without artifacts. Verify BKS comparability and all numeric UI labels against source files.
> G3 integration: API unit/integration tests, contract test, start-run -> stream -> final -> validate -> export, cancel run, invalid input, timeout/reconnect and offline replay. Production web build and TypeScript checks pass. No route changes on animation state alone.
> G4 browser: start real frontend and API; verify actual pages in Antigravity /browser and/or Playwright. Test every CTA, custom scenario editing, algorithm switch, run, replay, scrub, cancel, toggles, camera modes, export, navigation, mobile, keyboard and reduced motion. Inspect console, failed network requests, layout overflow and WebGL failure handling. Fix issues and rerun. Capture screenshots for home top/mid/end, lab during/after run, research, presenter and mobile. Do not present mocked browser screenshots.
> G5 visual quality: check camera framing, legible overlays, cinematic pacing, route contrast, loading, geometry intersection, aliasing, clipping, dark contrast, device constraints and layout consistency. Compare captured screenshots between iterations. Target smooth 60fps on a stated capable desktop, adaptive 30fps or 2D on lower-power hardware; measure rather than claim. Report device/browser, scene size, FPS or frame-time sampling and limitations. Budget initial JS/asset payload and lazy-load 3D and video. Record actual bundle sizes, not invented Lighthouse scores.
> G6 scientific audit: independent verifier recomputes objectives and probabilities, checks experimental fairness, citations, result provenance, failure statuses and interpretation. Review that chart axes/units and route colors/identifiers match. No optimality claim for heuristics. No fake savings. Distinguish explanatory imagery from computed outputs.
> G7 delivery: clean checkout setup verified if feasible; one documented launch command (or two processes with clear instructions); offline replay available; report, figures, raw metrics, presentation, evidence manifest and README present. Build output deployable locally. Publish nowhere without user approval. If a feature is incomplete, show status and reproduction instructions rather than hide it.

## 3. Quantitative cross-check table

Summary SHA-256 is **26aa829260631205e106d20b057eb93ccd894510a0e890c4eb3b5e7d2537fa3e**. Web summary SHA-256 is **6004773230a1e2dc50379189ac8a92805130d85de5f8900841c27b1f0ee3776a**. Their parsed JSON values are equal; files are not byte-identical. The report and UI apply formatting/rounding, so the supported conclusion is numeric parity at displayed precision, not verbatim byte parity.

| Claim | Raw recomputation / summary | report.md | README | presentation.md | CASE_STUDY | Historical AUDIT | `/research` source/data |
|---|---|---|---|---|---|---|---|
| Total runs |671 standard+1450 sensitivity/ablation+295 stress+67 smoke=**2483**,2483 distinct IDs |matches |matches |standard671 and total narrative match |matches |matches |same parsed summary |
| A-n32 Hybrid fixed median/gap |**785.0 /0.1276%**,display0.13%;20 seeds |785.0/0.13% |matches |matches |matches |matches |same data/2decimal gap |
| B-n31 Hybrid fixed median/gap |**672.0 /0.0%**,20 seeds |672.0/0.00% |matches |matches |matches |matches |same data |
| F-n72 Hybrid fixed median/gap |**247.5 /4.4304%**,display4.43%;10 seeds |247.5/4.43% |matches |4.43% |not individually tabulated |matches |same data |
| M-n101 Hybrid fixed median/gap |**848.5 /3.4756%**,display3.48%;10 seeds |848.5/3.48% |matches |matches |matches |matches |same data |
| X-n101 Hybrid fixed median/gap |**29037.5 /5.2427%**,display5.24%;10 seeds |29037.5/5.24% |matches |matches |not individually tabulated |matches |same data |
| Hybrid vs ACS significance |**7/9**fixed comparisons significant,2 saturated; all 18 saved tests reproduce |matches |7 non-saturated |matches |selected comparisons match |matches |same data |
| A-n32 adjusted p |unrounded **0.000034332275390625**,JSON0.000034 |0.00003 |0.00003 |0.00003 |3.4e-05 |0.00003 |scientific notation from JSON |
| H2 large Hybrid no-feasible result |**Contradicted**:60 cancelled rows retain numeric incumbents and validation_valid; none is no_feasible_found |false interpretation repeated |same |same |same |same |same static interpretation; summary drops incumbents |
| rho0 AS frozen trails |**False**:deposition continues |false |not principal claim |Q&A correctly calls cumulative memory,contradicting report |not principal claim |not checked |figure inherits false title |
| Tests/build/performance |Fresh42 passed/2 warnings/40.12s;defaultbuild1,fallback0 |not applicable |test instructions |not applicable |historical42/26FPS |historical42/1warning/20.33s |no fresh browser/performance proof |

The original summary has71 standard,91 ablation,108 sensitivity, and 52 stress aggregate rows: **322 total**. Independent comparison checked **8320 fields**, with **0differences**. Each CSV matches its JSONL partner after representation normalization. All scalar reported gap/improvement formulas recompute. **2203 distinct configurations** are represented;120 configuration groups repeat across suites/families, yielding280 extra executions with unique IDs. The2483 total is an execution count, not2483 distinct independent scientific conditions.

Eight companion solution files are present for nine CVRPLIB instances; X-n200's missing `.sol` is correctly declared in the manifest. The two contract tests freshly verify manifest file hashes and bundled scientific values, but the raw benchmark rows do not save all final route sequences. It is therefore impossible to independently revalidate all 2483historical route solutions from those scalar rows alone; the full experiment campaign was not rerun.

### H2: corrected interpretation of saved records

| Hybrid instance / cap | Records | Status feasible/cancelled | Records reporting valid incumbent | Median incumbent using all such records | Maximum recorded first-feasible ms |
|---|---:|---|---:|---:|---:|
| B-n31/0.8s |15|4/11|15|672.0|20.9836|
| A-n32/0.8s |15|1/14|15|796.0|21.8280|
| F-n72/1.5s |10|1/9|10|263.5|105.1074|
| M-n101/1.8s |10|0/10|10|856.0|291.8305|
| X-n101/1.8s |10|0/10|10|29908.5|254.0219|
| X-n200/4.0s |3|0/3|3|61657.0|1242.8045|
| ORTEC/4.0s |3|0/3|3|135754.0|555.9166|

These are a diagnostic reanalysis of saved scalar records, not newly executed multi-seed estimates. Fresh independent seed0 trials additionally validate every returned incumbent: M AS1021/ACS1044/Hybrid855; X10136796/35878/29923; X20066392/66042/61657; ORTEC158498/147951/135511. Hybrid statuses were cancelled; first-feasible times were182.2408,66.8094,835.9073,495.0363ms. This directly refutes absence of feasible solutions. [scientific_timing.json](scientific_timing.json) retains the exact trials. The saved A/F831/285medians select only one status-feasible seed each and omit14/9 records marked valid.

## 4. Bugs, edge cases, visual weaknesses and technical debt

Severity here refers to impact on scientific correctness, contracts, or usable research workflows; it is not a bug-bounty CVSS claim. **CRITICAL: NONE observed.**

### HIGH — reproducibly established

1. **EXPLICIT matrix identity depends on demand-section order.** `solver/distances.py:283,314` assigns matrix positions using demand-row order rather than explicit node identities. Reproduction: `python memory/independent_audit/scientific_explicit_order.py`. The same 3 node FULL_MATRIX/depot/Q instance returns exact DP **202.0** with ascending demand records and **12.0** when only those records are reordered; both report valid. [scientific_explicit_order.json](scientific_explicit_order.json). Naturally ordered stored benchmarks are not shown wrong by this counterexample.

2. **Deadline/cancellation/feasibility conflation produces false research conclusions.** `solver/local_search.py:253`, `solver/aco.py:689-690,901`, `experiments/common.py:153`, `experiments/analyze.py:157`, and `docs/report.md:293`. A local-search deadline becomes terminal cancelled even with a valid incumbent; summary feasibility is status==feasible. Reproduce the fresh timing script and benchmark recomputation. All 66 old Hybrid budget records carry numeric incumbents and validation_valid;60 are excluded from feasible summaries. README:129, presentation:151, CASE_STUDY:100-103, oldAUDIT:44, and research/presenter explanations repeat the false no_feasible_found claim.

3. **Playback overwrites authoritative sparse benchmark trails with an invented uniform matrix.** `web/src/engine/replayMachine.ts:263,313`. Execute `node memory/independent_audit/frontend_probes.cjs`. At A-n32 ACS seq 10/iteration 5, authoritative edge19–29 has tau **0.0002185645822046703**, while replay displays **0.00002817298211015636** and omits it from reconstructed top 45. Teaching AS delta playback also fails to evaporate five untouched edges before the next snapshot. [frontend_probes.json](frontend_probes.json). This affects intermediate scientific visualization, not the Python final objective.

4. **Presenter's claimed real frozen junction uses fabricated/mismatched candidate values.** `web/src/pages/PresentPage.tsx:154-175,588-594` and duplicated matrix/ticker copy. Actual tiny seq 7 is node 2,residual 7,node 4 already visited,p4=0, probabilities node 1**0.514285714285714**,node 5**0.35714285714285743**,node 6**0.12857142857142873**; recorded draw**0.43345346966435216** chooses 1. Sandbox instead marks 4 feasible, uses wrong eta values, and defaults to p4**0.5309501134506666**, while headline claims62.33%. Changing alpha has no effect because all hard-coded tau values are equal. Reproduce frontend probe; compare `artifacts/traces/tiny6_as_teaching.json` seq 7. The hand-worked Python-random example at residual 6 is a different experiment from the PCG64 recorded trace.

5. **Generated custom scenario fails the production schema.** `web/src/pages/LabPage.tsx:409-429`. The generator creates depot original_id 1 but spreads old depot_id 0 into the new instance. The source-mirrored generated payload fails production `Instance` validation: `depot_id (0) must match node[0].original_id (1)`. Reproduce frontend probe. The related API invalid-instance response is 500 instead of 422. Browser execution of the complete Editor→Gen→Run path was still pending at this checkpoint; payload/schema failure itself is executed evidence, not merely source inference.

### MEDIUM — reproduced defects or directly established claim errors

| Finding and exact source | Reproduction / observed evidence | Scope limit |
|---|---|---|
| Invalid error-envelope serialization, `api/main.py:156,292,338` | `scientific_api_invalid.py`: depot mismatch, hybrid without local search, beta Infinity return**HTTP 500 TypeError**; NaN/missing algorithm controls return 422. | Error path defect; no authentication bypass or remote exploit claimed. |
| Optional trail/deposit parameters omit finite checks, `solver/schemas.py:390,396,398-402` | Infinity accepted for tau0/deposit_constant/tau_min/tau_max. API tau0 string Infinity:POST202/result200 withnulltrails/export200containingnonstandardInfinity. [scientific_api_nonfinite.json](scientific_api_nonfinite.json) | First3 produce nonfinite trails; tau_max Infinity acceptance alone did not produce nonfinite output. |
| Frozen models are shallow, `solver/schemas.py:61,136,160,164` | In-place node/map/matrix mutation succeeds; asymmetric mutated matrix still validates a cost 1199 solution. [scientific_probes.json](scientific_probes.json) | Requires in-process mutation; not a demonstrated public remote exploit. |
| Public `.vrp` parser ignores side constraints, `solver/distances.py:195` | DISTANCE1/SERVICE_TIME50 input accepted and solved at distance 10; downloader rejects such headers. | Stored accepted manifest files are pure CVRP; arbitrary input contract is the problem. |
| Documented load-only MILP invalid for allowed zero demands, `docs/theory.md:95-112` | Disconnected1↔2 cycle cost 2 satisfies all six displayed constraint classes; true DP/implementedMILP 201. | Implemented MILP has visit-order constraints and is correct on this probe. |
| Effect-size label/formula mismatch, `experiments/analyze.py:234-238` | A AS→ACS sign imbalance−0.5vs. actual rank-biserial−0.8; six AS/ACS comparisons differ. | Saved p-values/Holm/headline Hybrid effect 1 remain correct. |
| AS rho=0misidentified as frozen, `run_sensitivity_and_ablations.py:79`, `analyze.py:409`, `generate_report.py:163` | AS deposit code still executes; source and saved ablation configuration establish cumulative learning. | ACS rho=0 initially uniform is a different special case. |
| Event cap loses terminal, `api/worker.py:_broadcast_event` and impossible later overflow-repair branch | Reduced-cap 200worker sends201 events including terminalseq 13980 but persisted/exported/reconnected trace has 0 terminal; cap 20000 control retainsall13980 andterminal. [scientific_event_buffer.json](scientific_event_buffer.json) | Real worker/watcher/storage/HTTP code; synchronous test transport; default 25000exhaustion not stress-tested. SSE does emit stream_end, so no connection hang claimed. |
| Complexity overclaims, `docs/theory.md:260-261` | Candidate-list selection still scans full unvisited in `aco.py:435-436`;2-opt inner while at `local_search.py:67`is not bounded by outer max_passes. | Documentation/analysis defect; not a route-feasibility failure. |
| Elapsed/deadline accounting excludes final work, `solver/aco.py:900,955` | ORTECAS4sprobe external**4459.0060ms**vs recorded**4005.7055ms**; baseline recomputation/result processing follow timing capture. | Observed on this host; hard end-to-end deadlines not established. |
| Studio fallback mislabeled artifact-derived, `studio/build_shots.py:97,105-144` | Resolution of7artifact-labeled shots yields identical8 node preview geometry/id artifact_instance; nested `result`is not extracted, and summary JSON is not a trace. [studio_resolution.json](studio_resolution.json) | Blender not installed or rendered; this is a latent pipeline/content-provenance defect, not evidence that existing WebGL posters are Blender fakes. |
| Offline traces advertised as lazy but eagerly imported, `App.tsx:7`, `HomePage.tsx:16`, `offlineData.ts:7` | Static import chain reaches 6.419MBtrace chunk from entry; native build confirms actual size. | Scene code is separately lazy; only data-loading claim is contradicted. |

### LOW / technical debt / source-only concerns

- `solver/fixtures.py:148` and `solver/cli.py:31` do not resolve advertised tiny/CVRPLIB builtin IDs. Both requested builtin solve commands fail with exit 1; path-based equivalents pass with exit 0.
- AS/ACS only close routes when no feasible customer remains (`solver/aco.py:439`). A voluntary early return is absent despite theory/Q&A policy claims. This limits search partitions without making returned routes invalid.
- Baseline/exact `time_budget_sec` is not passed as a solver deadline through `solver/runner.py`; worker deadline handling also uses its cap. This is a source-only concern; baseline timeout behavior was not freshly measured.
- Active SSE callbacks can update Lab state after editor/import/offline controls change `workingInstance`; completion fetch races with `isComputing=false` (`LabPage.tsx:224,326,340,884,1372`). Reused generated IDs weaken Compare's ID-only warning (`:411,1354`); imported JSON has insufficient validation (`:499,1146`). These remain source-only concerns.
- Completed-run SSE may return terminal without `stream_end`, routing the client through error recovery without saving the comparison (`apiClient.ts:148,168`; `LabPage.tsx:359`). This was not reproduced as a browser failure.
- Presenter navigation discards `mode=capture` and does not normalize fractional/nonnumeric chapters (`PresentPage.tsx:600,651`). Keyboard modal focus/recovery needs fuller accessibility checks.
- `docs/STATUS.md` swaps master gate meanings and calls all DONE. The historical audit claims 14 interaction assertions while listing 13 named flags.
- Python dependency declarations are broad lower bounds; React 19 prose contradicts the React 18 dependency. Historical raw records have `git_revision=null` and no immutable source/dependency fingerprint.
- Tuning includes B-n31, also used in ablations (`run_sensitivity_and_ablations.py:23-24`); the explicitly held-out A/F/M/X set is distinct. No frozen parameter-selection manifest binds the protocol. The report emits only the first 45 ablation rows (`generate_report.py:168`), omitting A-n32 table rows that its discussion interprets.
- Figure 3 mixes instances and contended fixed-iteration timing with sequential timing without computing a Pareto frontier. Figure 6 uses varying fixed-iteration budgets, 60 down to 12–15, rather than the equal-time scaling probe advertised by its UI label. Neither establishes an asymptotic scaling law.
- `docs/CASE_STUDY.md:92` overstates nine VRP/SOL pairs: there are eight pairs plus one instance without a SOL. All 12 existing poster hashes match [poster_hashes.json](poster_hashes.json), with `webgl_playwright_capture` provenance and `blender_rendered=false`.
- Studio's eight-shot capture mapping predates the 18-chapter deck. `shot06` now captures TSPLIB rounding (chapter 6), rather than the fleet topic named in the shot configuration. Dry-run success does not verify semantic framing.

### MEDIUM visual weaknesses — screenshot observations

Historical [home desktop](../../artifacts/verification/screenshots/home_top_1440.png) has readable headline/body hierarchy and clear CTAs; architectural blocks have lower contrast than functional nodes. The [360 px mobile home](../../artifacts/verification/screenshots/home_mobile_360.png) preserves readable text and stacked CTAs, with the city below the first screen. These are bounded observations, not an all-content visual pass.

The historical [chapter 4](../../artifacts/verification/screenshots/present_ch4_1440.png) repeats the false 62.33% claim while its trace advances. Large foreground buildings obscure graph regions. Headline, theory drawer, notes and controls compete for space. Bright mint edges dominate the selected graph, weakening projection readability.

Fresh [360 px Research](browser_existing/research_360.png) breaks the heading across six lines. Fresh [360 px presenter](browser_existing/present_360.png) has equation clipping/scroll within its panel and bottom-HUD overlap. Zero document-level overflow does not rule out clipped child content. These are **MEDIUM** presentation defects.

Fresh [Lab 2D](browser_existing/lab_2d.png), after custom generation with no active result and zero events, displays a bright uniform pheromone network. Its source is synthetic default tau 0.001/reconstructed edges, not measured solver telemetry. This corroborates the HIGH replay/provenance finding; generated state must not be presented as learned trail evidence.

No 60 FPS claim is supported by this fresh audit. Historical 26 FPS was measured under software SwiftShader; no fresh GPU/frame-time sampling replaces it. These observations describe the frozen baseline, not subsequent redesign work.

## 5. Scientific and defense-readiness critique

The project has a substantial scientific core: real raw records, multi-seed statistics, separate AS/ACS mechanisms, adversarial fixtures, and an independently recomputed tiny trace. Saved fixed-iteration medians and p-values are internally reproducible. No invented median or fabricated significance test was found. Tiny DP/MILP agreement and the packing-trap distinction were freshly confirmed.

The **H2 negative result is not established by these data**. It is a status/analysis/interpretation error: cancellation can coexist with a valid incumbent. All 66 saved Hybrid budget records report a valid incumbent, and 60 are cancelled. Fresh seed-0 trials independently validate all returned incumbents. A valid reanalysis must distinguish termination reason, incumbent feasibility, completed iterations, and quality at the actual deadline. Including saved valid incumbents changes A/F medians and restores paired equal-time comparisons; this diagnostic is not a replacement controlled multi-seed campaign or proof of end-to-end cap compliance.

Python does impose a speed ceiling through construction scans, matrix rebuilding/validation, local-search loops, trace overhead and final processing. The bounded 199/241-customer probes show few completed iterations, not industrial scalability or superiority against compiled solvers. Three seeds per scaling probe cannot establish population-wide performance or an asymptotic law. Fixed-iteration timings from ten concurrent workers are not uncontended single-core measurements.

H1 is plausible in tested conditions, but the rho=0 AS control still deposits pheromone and cannot prove no-learning behavior. H3 heatmaps show sensitivity; they do not establish every claimed causal entropy/stagnation relationship or a universal optimal interval. H4's named infeasibility fixtures are sound; broad scaling language exceeds the bounded protocol. Historical fixed-fleet BKS comparability needs qualification for two Clarke-Wright baselines (P uses 9 vs historical K=8; F uses 5 vs K=4). All saved final ACO fixed-iteration routes match the historical fleet sizes; this audit does not invalidate those headline medians. Set X permits unrestricted fleet counts, and its filename K is a minimum bin-packing count, not universally a volume ceiling.

Offline final solutions and tested Python trace have strong parity evidence. Intermediate replay trails and presenter sandbox do not. A defense must not use those incorrect values as proof that UI state equals exact solver state. Generated scenarios and advertised CLI examples also need correction before a reliable live defense. Blender absence is honestly disclosed, but dry-run success is neither trace-content verification nor Blender execution.

Primary author/publisher sources corroborate AS 1996, ACS 1997, Bullnheimer 1999, Clarke-Wright 1964 and Uchoa 2017 metadata. Indexed CVRPLIB tables corroborate BKS 247/450/672/784/237/820/27591/58578/123750 and eight proven-optimal flags, with ORTEC unproven. Direct CVRPLIB opens failed; indexed corroboration is not fresh file retrieval. [primary_source_crosswalk.md](primary_source_crosswalk.md) records exact links, access dates and failures. The author-hosted ACS overview confirms tau0=1/(n L_nn); Uchoa's preprint confirms Set X conventions.

**Defense readiness:** a serious research-engineering prototype with reproducible positive evidence, but **not ready for an unqualified independently verified/all-gates-complete claim**. Highest priorities are EXPLICIT node identity, termination/feasibility reporting, trace identity, and generated-scenario contracts. The fresh responsive sweep strengthens layout evidence without closing the complete production/browser/performance gate. Later fixes or redesign require a dated verification addendum; they must not erase this baseline.
