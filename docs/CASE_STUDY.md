> **Audit Provenance & Recovery Note (`2026-12-05`).** The original `2026-12-02` `ALL GATES COMPLETE` claim and several baseline metrics (historical equal-budget status-filtered feasibility, stale test counts, and the nine solution-pairs wording) were refuted by the `2026-12-04` independent audit preserved untouched at [`memory/independent_audit/INDEPENDENT_AUDIT.md`](../memory/independent_audit/INDEPENDENT_AUDIT.md). Post-audit backend/statistical/frontend repairs, architectural atlas redesign, and updated verification measurements are documented in [`docs/STATUS.md`](STATUS.md) and [`artifacts/verification/AUDIT.md`](../artifacts/verification/AUDIT.md).

# PHEROMONE — Engineering & Design Case Study

**Subtitle:** *Emergent Intelligence for Vehicle Routing*  
**Domain:** Combinatorial Optimization (CVRP), Swarm Intelligence (AS / ACS / Hybrid ACO), Full-Stack Telemetry & Interactive 3D Scientific Storytelling  
**Status:** Post-Audit Recovery & Verification (`2026-12-05`) — Local research deliverable verified across solver, API, experiments, and Chromium WebGL captures (`blender_rendered: false` per `ADR-003`).

---

## 1. Executive Summary & Core Thesis

Most optimization projects split into two disconnected worlds: either dry terminal scripts whose mathematical mechanics remain opaque, or decorative animations that look futuristic while faking the underlying computation.

**PHEROMONE** bridges both disciplines around one strict principle: **the website is not the algorithm; every visible route, probability, pheromone trail, and metric must trace back to validated computation.**

The system explores how simple decentralized artificial agents discover coordinated, capacity-feasible delivery fleets for the single-depot, homogeneous-fleet **Capacitated Vehicle Routing Problem (CVRP)** through four interlocking pillars:

1. **Pure Scientific Solver Kernel (`solver/`):** Python 3.13 + NumPy + SciPy HiGHS tiny oracle, enforcing TSPLIB `EUC_2D` / `EXPLICIT` distance fidelity and solver-independent verification (`validator.py`).
2. **Reproducible Experimental Bench (`experiments/`):** Multi-seed paired benchmarks, equal wall-clock vs fixed-iteration comparisons, local-search ablations, and synthetic stress fixtures.
3. **Interactive Real-Time Telemetry (`api/` + `web/`):** Bounded worker processes streaming `schema_version = "1.0"` Server-Sent Events (SSE) into a React 18.3.1 + Vite 6.4.6 + Three.js/R3F + GSAP + KaTeX observatory, paired with an offline deterministic trace replay mode.
4. **Cinematic Studio & Presentation System (`studio/` + `/present`):** Manifest-driven storyboard with procedural Blender Python builders (`UNEXECUTED_BLENDER_MISSING` per `ADR-003`), an interactive 18-chapter `/present` defense atlas, and a real Playwright + `ffmpeg` WebGL capture pipeline.

---

## 2. Scientific Contract & Validator-First Design

In CVRP, a central depot `0` dispatches identical vehicles of capacity $Q$ to serve customer demands $q_1, \dots, q_n$ exactly once, minimizing total fleet route distance. Unlike TSP, capacity $Q$ tightly couples **partitioning** and **arc sequencing**—creating greedy packing traps where $\lceil \sum q_i / Q \rceil$ vehicles may not even be packable.

To prevent silent metric drift or invalid heuristic solutions:
- **Exact TSPLIB Rounding:** Euclidean instances use `floor(sqrt(dx^2 + dy^2) + 0.5)`, never floating-point `round()` bankers rounding (`ADR-005`).
- **Solver-Independent Auditing:** Every baseline (`nearest_neighbor`, `clarke_wright`), metaheuristic (`as`, `acs`, `hybrid_aco`), and exact tiny oracle (`exact_dp`, cross-checked with `scipy.optimize.milp` HiGHS) passes through `solver/validator.py` before any cost or pheromone update is accepted.
- **Strict Algorithmic Separation (`ADR-004`):** Canonical Ant System (multi-ant deposit `(1-rho)*tau + sum(C/L_a)`) and Ant Colony System (pseudo-random `q0`, canonical `alpha=1`, online local decay `xi`, best-only global deposit) are implemented cleanly without silent hybrid mixing.

---

## 3. Key Architecture & Engineering Decisions

| Decision | Choice Made | Why It Mattered |
|---|---|---|
| **Exact Tiny Oracle (`ADR-001`)** | `scipy.optimize.milp` (HiGHS) cross-checking subset-partitioning DP | Verifies global optima on tiny fixtures ($n \le 12\text{–}14$) cleanly inside Python 3.13 without external commercial solver licenses. |
| **Media Execution Honesty (`ADR-003`)** | Keep procedural Blender scripts complete (`studio/*.py`), explicitly mark unexecuted without Blender, and run Playwright + `ffmpeg` WebGL captures | Host lacks `blender.exe` while `ffmpeg 8.1.2` and `playwright 1.65.1` Chromium are verified installed. Zero fake Blender claims; real browser captures labeled `webgl_playwright_capture`. |
| **Single Motion & Chart Stack (`ADR-006`)** | GSAP ScrollTrigger for narrative choreography, R3F for instanced 3D city/trails, KaTeX for math, custom accessible SVG charts bound directly to artifact JSON | Avoids bloated charting wrappers and guarantees an accessible 2D SVG/Canvas fallback when WebGL is unavailable or disabled. |
| **Process Isolation & Offline Parity** | `ProcessPoolExecutor` workers + SQLite/atomic JSON persistence + offline trace bundle (`web/src/data/offline_traces.json`) | Keeps FastAPI's async loop responsive during solves and enables zero-backend static replay without misrepresenting recorded playback as live computation. |

---

## 4. Visual Direction & Cartographic Design System

### Architectural Miniature Aesthetic
Inspired conceptually by museum-grade architectural models, logistics control rooms, and scientific macro cartography (and drawing structural storytelling inspiration from `CertifiedCodeBoy/Robotics-project@dc8062817fd6ebf587fd0ab2c3a766510c0228da` per `ADR-002`, with 100% original assets and code), the visual identity pairs restrained dark contrast with semantic color coding:

| Token | Hex | Semantic Role |
|---|---|---|
| **Obsidian** | `#080C12` | Matte architectural plinth & world backdrop |
| **Graphite** | `#152330` | Procedural architectural massing blocks (collision-checked clear of nodes) |
| **Pheromone Mint** | `#38E8B0` | Emissive pheromone matrix tubes & Route V1 / convergence cues |
| **Electric Blue** | `#5CB8FF` | Central depot monolith beacon & Route V2 telemetry |
| **Amber** | `#FFAD5C` | Customer demand pins & baseline crossing overhead |
| **Ivory** | `#EDEFE9` | Primary typography, high-contrast markers & Route V4 |
| **Muted Slate** | `#4A5A6B` | Masked/infeasible candidates (`q_j > Q_rem`) & low-confidence arcs |

### Visual Integrity Guardrails
1. **Routes vs. Pheromone Separation:** Best vehicle routes render as distinct piecewise-linear colored & styled paths (`solid`, `dashed`, `dotted`, `dash_dot`) elevated cleanly above the normalized pheromone matrix layer (`tau_ij`), never conflating the two.
2. **Metaphor Boundary:** Chapter 3's stylized biological ant fork is explicitly labeled `ILLUSTRATIVE BIOLOGICAL METAPHOR`; artificial ants are never confused with stylized vehicle trucks.
3. **Decorative City Independence:** Procedural city blocks sit purely between graph vertices as visual spatial context—solver edge costs never derive from decorative streets.

---

## 5. Studio Storyboard & Media Pipeline

The 8-shot storyboard (`studio/manifest.json`, `66 seconds` @ `24 fps`) tracks the full scientific narrative:

1. `shot_01_city_wakes` (8s) — Depot & demand initialization
2. `shot_02_problem_overhead` (8s) — Nearest Neighbor baseline crossing overhead
3. `shot_03_macro_ant_fork` (8s) — Illustrative macro stigmergy fork
4. `shot_04_capacity_decision` (10s) — Frozen real trace junction (`F_i` capacity masking & `p_ij`)
5. `shot_05_pheromone_evaporation` (8s) — Evaporation vs reinforcement on stored `tau_ij`
6. `shot_06_fleet_convergence` (9s) — Split-screen baseline vs Hybrid ACO+LS
7. `shot_07_evidence_comparison` (9s) — Multi-seed convergence bands & Pareto trade-offs
8. `shot_08_your_turn` (6s) — Pull-back finale into `/lab`

To support reproducible builds even when Blender is absent, `studio/render_pipeline.py` verifies host tooling via SHA-256 hash caching and exits cleanly with `UNEXECUTED_BLENDER_MISSING`, while `studio/capture_webgl_media.py` captures deterministic `1920x1080` WebGL posters and `ffmpeg` H.264/VP9 clips directly from the live React/Three.js frontend.

---

## 6. Verified Outcomes & Evidence

> **Post-Audit Verification (`2026-12-05`):** Data populated from `artifacts/benchmarks/summary.json`, `docs/report.md`, `artifacts/verification/browser_qa_report.json`, `artifacts/verification/AUDIT.md`, and `studio/renders/webgl/capture_manifest.json`. Baseline findings remain archived at `memory/independent_audit/INDEPENDENT_AUDIT.md`.

### 6.1 Solver & Contract Verification (`G1` / `G3`)
- **Automated Test Suite (`pytest -v tests/contracts/ tests/api/ tests/solver/`):** `45` passed (`36` solver unit/property/CLI tests in `tests/solver/`, `7` FastAPI lifecycle/SSE/cancel/422-validation tests in `tests/api/`, `2` schema/manifest contract tests in `tests/contracts/`), including regression guards for `EXPLICIT` node ordering, immutable Pydantic snapshots, finite-number checks, and deadline vs. cancellation separation.
- **Exact Tiny-Instance Oracle Agreement (`exact_dp` vs HiGHS MILP):** On `tiny-6` (`6` customers, $Q = 15$), both subset-partitioning DP and SciPy HiGHS 3-index MILP independently prove global optimum `59` (`[(0, 3, 4, 5, 0), (0, 1, 2, 6, 0)]`, verified across `tests/solver/` and `docs/theory.md`).
- **CVRPLIB SHA-256 & Benchmark Manifest (`data/manifest.json`):** `9` downloaded CVRPLIB `.vrp`/`.sol` pairs (`E-n13-k4`, `P-n16-k8`, `B-n31-k5`, `A-n32-k5`, `F-n72-k4`, `M-n101-k10`, `X-n101-k25`, `X-n200-k36`, `ORTEC-n242-k12`) plus `11` synthetic/adversarial JSON fixtures pass cryptographic SHA-256 integrity checks.

### 6.2 Multi-Seed Benchmark Outcomes (`G2` — `2,483` Executed Runs, `28` Wilcoxon/Holm Comparisons)

| Instance | $n$ (Customers) | $Q$ | Baseline (Clarke-Wright) | Hybrid ACO Median (IQR) | Median Gap to BKS | Equal-Budget Valid-Incumbent / Regime Notes |
|---|---|---|---|---|---|---|
| `B-n31-k5` | `30` | `100` | `677` | **`672.0` (`0.0`)** | **`0.00%`** | `20` seeds fixed (`10.66 s`); equal wall-clock: **`672.0` (`0.00%` gap, `15/15` valid incumbents, `4` completed)** |
| `A-n32-k5` | `31` | `100` | `842` | **`785.0` (`1.0`, min `784.0`)** | **`0.13%`** | `20` seeds fixed (`15.21 s`, Wilcoxon `p_holm = 3.4e-05` vs `acs` `962.5`); equal wall-clock: **`796.0` (`1.53%` gap, `15/15` valid, `1` completed)** |
| `M-n101-k10` | `100` | `200` | `835` | **`848.5` (`12.0`, min `830.0`)** | **`3.48%`** | `10` seeds fixed (`47.15 s`, Wilcoxon `p_holm = 0.0215` vs `acs` `1082.5`); equal wall-clock: **`856.0` (`4.39%` gap, `10/10` valid incumbents, `0` completed before budget limit)** |

- **Local-Search Ablation Impact on `A-n32-k5` (`784` BKS):** Removing inter-route local search (`hybrid_2opt`: `911.5`, `16.26%` gap) or all local search (`canonical_as`: `877.0`, `11.86%`; `canonical_acs`: `950.0`, `21.17%`; `heuristic_only_a0_b2.5`: `1008.5`, `28.64%`; `uniform_a0_b0`: `1638.5`, `108.99%`) trails full `hybrid_2opt_relocate_swap` (`785.0`, `0.13%` gap).
- **Tight Equal Wall-Clock Correction (`H2`) & Packing Traps:** Re-aggregating saved `H2` budget runs by `validation_valid=True` shows all `66/66` Hybrid ACO budget trials (`B-n31`, `A-n32`, `F-n72`, `M-n101`, `X-n101`, `X-n200`, `ORTEC-n242`) held validated incumbents before budget cutoff (`10/10` Wilcoxon/Holm tests vs `as`/`acs` confirm `p_holm <= 0.03320`, `r_rb = 1.000`). The kernel itself (`solver/`) was repaired so budget expiry with a valid incumbent reports `status="feasible"` (`timed_out=true`) rather than `"cancelled"`. Under `stress-packing-trap`, constructive/ACO variants return `no_feasible_found` and `exact_dp` returns `proven_infeasible`; on `stress-greedy-trap`, `nearest_neighbor` & `clarke_wright` fail (`no_feasible_found`) while `exact_dp`/`as`/`acs`/`hybrid_aco` find valid cost `44.0`.

### 6.3 Frontend Performance & Visual Verification (`G4` / `G5`)
- **Measured Production Bundle Size (Vite `6.4.6` Build with `--configLoader runner`):** Initial `/` entry chunk `index-*.js` is `385.41 kB` (`76.14 kB` gzip) by embedding only `home_traces.json` (`200,762` bytes) on `/`; heavy `three-vendor` (`1,084.62 kB` / `302.43 kB` gzip) and full `offline-traces` (`6,419.07 kB` / `561.13 kB` gzip) bundles load lazily only when `/lab`, `/research`, `/present`, or 3D routes mount. External open-licensed `.glb` models (`web/public/models/`, documented in [ATTRIBUTION.md](../web/public/models/ATTRIBUTION.md)) decode locally via `MeshoptDecoder` with zero runtime CDN calls.
- **Browser E2E & Sampled Frame Rate (`tests/web/e2e_browser_qa.py`):** `16` FPS sampled on `/` (`1440x900`) under headless Chromium `--use-angle=swiftshader` software WebGL with full GLTF city/fleet/drone meshes and pheromone flow particles (`0` console errors, `0` page errors, `0` failed HTTP requests, `14/14` passed interaction assertions including live custom-scenario solve + cancel and 18-chapter presenter sandbox, and `0` horizontal overflows across `1920x1080`, `1440x900`, `1280x800`, `768x1024`, `390x844`, and `360x800`).

#### Captured WebGL Visual Evidence *(Labeled `webgl_playwright_capture`, `blender_rendered: false`)*
- Home Hero (`shot_01_city_wakes`): [shot_01_city_wakes.png](../studio/renders/webgl/posters/shot_01_city_wakes.png)
- Frozen Capacity Decision (`shot_04_capacity_decision`): [shot_04_capacity_decision.png](../studio/renders/webgl/posters/shot_04_capacity_decision.png)
- Interactive Lab (`/lab`): [route_lab_desktop.png](../studio/renders/webgl/posters/route_lab_desktop.png)
- Research Benchmarks (`/research`): [route_research_desktop.png](../studio/renders/webgl/posters/route_research_desktop.png)
- Mobile Viewport (`390x844`): [route_home_mobile.png](../studio/renders/webgl/posters/route_home_mobile.png)

---

## 7. Recommended Theory & Code Study Path (Oral Defense Prep)

For preparing an oral walkthrough cleanly, study the codebase in this exact order:

1. **Mathematical Foundations (`docs/theory.md`):** Understand CVRP constraints, feasible masking $F_i$, why $\lceil \sum q_i / Q \rceil$ is only a lower bound, and the exact AS vs. ACS update equations (`ADR-004`).
2. **Independent Validation (`solver/validator.py` & `solver/distances.py`):** Verify how TSPLIB `EUC_2D` integer rounding and route capacity/coverage checks work independently of the heuristics.
3. **Constructive Solvers & Local Search (`solver/aco.py`, `solver/local_search.py`):** Trace one full iteration, confirming incremental `2-opt`/`relocate` delta checks match full route cost.
4. **Experimental Fairness (`experiments/` & `docs/report.md`):** Review multi-seed pairing, wall-clock vs. fixed-iteration splits, and honest failure disclosures.
5. **Presentation Choreography (`docs/presentation.md` & `/present`):** Rehearse the 13-minute 5-act script alongside `/lab` scrubbing and the 12 oral defense Q&A responses.
