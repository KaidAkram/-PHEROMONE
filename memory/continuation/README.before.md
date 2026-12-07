# PHEROMONE — Emergent Intelligence for Vehicle Routing

> **Order emerges from chaos.**  
> *PHEROMONE* is an interactive scientific research and visualization platform investigating **Ant Colony Optimization (ACO)** on the **single-depot, homogeneous-fleet Capacitated Vehicle Routing Problem (CVRP)**.  
> **Core Principle:** *The website is not the algorithm.* Every visible route, transition probability, pheromone weight, convergence band, and chart originates from validated computations of the pure-Python `solver/` kernel.

![PHEROMONE — Act I Obsidian Miniature City (WebGL Playwright Capture, blender_rendered: false)](studio/renders/webgl/posters/shot_01_city_wakes.png)

*Visual capture: Playwright Chromium WebGL (`studio/renders/webgl/posters/shot_01_city_wakes.png`, `provenance: "webgl_playwright_capture"`, `blender_rendered: false` per [ADR-003](docs/DECISIONS.md)).*

---

## 1. Problem & Scientific Design

Given a central depot `0`, customer set $V = \{1, \dots, n\}$ with nonnegative integer/rational demands $q_i \le Q$, and homogeneous vehicle capacity $Q$, CVRP minimizes total fleet distance subject to exact partition, single-visit, and route-capacity constraints.

Unlike TSP, capacity coupling creates packing constraints where the volume lower bound $\lceil \sum q_i / Q \rceil$ is **necessary but not sufficient**. PHEROMONE enforces scientific strictness throughout:

- **Exact TSPLIB Rounding ([solver/distances.py](solver/distances.py), `ADR-005`):** Euclidean instances use exact `floor(hypot(dx, dy) + 0.5)`, matching CVRPLIB Best-Known Solutions (BKS) rather than floating-point round-half-to-even (`round()`).
- **Solver-Independent Verification ([solver/validator.py](solver/validator.py)):** Every baseline, metaheuristic iteration winner, and exported trace passes independent audit for customer uniqueness, depot closure, capacity $Q$, fleet cap $K$, and exact recomputed distance.
- **Strict AS / ACS Separation (`ADR-004`, [solver/aco.py](solver/aco.py)):** Canonical **Ant System (AS)** (multi-ant deposit) and **Ant Colony System (ACS)** ($\alpha = 1$, pseudo-random rule $q_0$, online local decay $\xi$, best-only global deposit) remain mathematically separate rather than silently mixed.
- **Independent Exact Tiny Oracle ([solver/exact.py](solver/exact.py), `ADR-001`):** Exhaustive subset-partitioning Dynamic Programming (`exact_dp`) cross-checked against `scipy.optimize.milp` (HiGHS) proves optimality on tiny fixtures ($n \le 12\text{–}14$).
- **Wall-Clock vs. Fixed-Iteration Fairness ([experiments/](experiments/)):** Multi-seed studies separate fixed-iteration convergence diagnostics from matched CPU wall-clock experiments (`telemetry_mode="benchmark"`), with Holm-Bonferroni paired Wilcoxon significance tests.

---

## 2. Repository Architecture

```text
PHEROMONE/
├── solver/            # Pure-Python CVRP kernel: distances, validator, NFN, Clarke-Wright,
│                      #   canonical AS, ACS, Hybrid ACO (2-opt/relocate/swap), exact DP & HiGHS MILP, CLI
├── data/              # SHA-256 verified CVRPLIB instances (manifest.json) + 11 synthetic/adversarial fixtures
├── experiments/       # Reproducible benchmarks: smoke, stress, standard, sensitivity/ablations, analyze, report
├── api/               # FastAPI service: ProcessPoolExecutor workers, SQLite state, SSE streaming, CSV/JSON export
├── web/               # React 18 + TypeScript + Vite + Three.js/R3F + GSAP + KaTeX + SVG 2D fallback UI
├── studio/            # Procedural Blender Python builders (ADR-003 dry-run verified) & Playwright WebGL capture
├── docs/              # theory.md, report.md, presentation.md, CASE_STUDY.md, ARCHITECTURE.md, DECISIONS.md, STATUS.md
├── tests/             # Solver unit/property tests, contract tests, FastAPI tests & Playwright Chromium QA
└── artifacts/         # Executed benchmark CSV/JSONL/summary.json, 12 SVG/PNG plots, trace bundles, QA screenshots
```

---

## 3. Quickstart & Local Setup

### Prerequisites
- **Python 3.11+** (verified on `3.13.13`) with `numpy`, `scipy`, `pydantic`, `fastapi`, `uvicorn`, `pytest`, `matplotlib`, `playwright`
- **Node.js 20+** (verified on `v24.14.1` / `npm 11.1.0`)
- *(Optional)* **Blender 3.6+/4.x** for procedural studio `.blend` renders (`studio/*.py` run cleanly in `--dry-run` / `--validate-only` when Blender is absent)

### Step 1 — Install Python Solver & Backend Dependencies

**Windows (PowerShell):**
```powershell
python -m pip install -e ".[dev]"
python -m pip install fastapi uvicorn matplotlib playwright httpx
python -m playwright install chromium
```

**macOS / Linux (bash/zsh):**
```bash
python3 -m pip install -e ".[dev]"
python3 -m pip install fastapi uvicorn matplotlib playwright httpx
python3 -m playwright install chromium
```

### Step 2 — Solve via CLI (`solver/cli.py`)

```powershell
# Quick solved example on tiny-6 using built-in identifier or JSON path
python -m solver.cli solve --instance builtin:tiny-6 --algorithm hybrid_aco --seed 42
python -m solver.cli solve --instance data/fixtures/tiny-6.json --algorithm hybrid_aco --seed 42

# Validated CVRPLIB benchmark solve with JSON trace output (supports builtin:E-n13-k4, etc.)
python -m solver.cli solve --instance data/cvrplib/A-n32-k5.vrp --algorithm hybrid_aco --ants 16 --iterations 80 --local-search 2opt_relocate_swap --seed 42 --include-events --out artifacts/traces/sample_an32.json

# Hand-worked tutorial trace matching docs/theory.md
python -m experiments.tutorial_walkthrough
```

### Step 3 — Start Backend API + Interactive Web App

Open **Terminal 1** (FastAPI solver backend):
```powershell
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Open **Terminal 2** (React + Three.js frontend):
```powershell
cd web
npm install
npm run dev
```
Then open **`http://localhost:5173`** (or preview built assets cleanly via `npm run build` and `npm run preview -- --host 127.0.0.1 --port 4173`).

> **Zero-Backend Fallback:** If FastAPI is offline, `/lab` and `/present` automatically fall back to deterministic playback of schema-validated trace bundles (`web/src/data/offline_traces.json`) clearly badged **`OFFLINE REPLAY`**. If WebGL fails or low-power accessibility is desired, switch the top-right quality preset to **`2D Accessible`**.

---

## 4. Interactive Web Experience (`web/`)

| Route | Purpose |
|---|---|
| **`/`** | 8-Act Scrollytelling Narrative (`GSAP ScrollTrigger` + `Three.js/R3F` + `KaTeX`): CVRP chaos, illustrative biological metaphor banner, real frozen `tiny-6` decision junction, pheromone evaporation vs reinforcement, split-screen baseline comparison, and empirical preview. |
| **`/lab`** | Full Interactive Optimization Workbench: live SSE FastAPI solves + cancellation, `Play / Pause / Step / Prev Iter / Next Iter` scrubber, Candidate & Probability Inspector, Route Inspector with `validator.py` badges, Custom City Editor, Compare view, JSON/CSV export. |
| **`/research`** | Formal CVRP & AS/ACS equations, worked trace maps, interactive benchmark summary tables, Holm-Bonferroni paired Wilcoxon table, and all 6 experimental SVG plots. |
| **`/present`** | Fullscreen **18-chapter interactive theory & defense deck** (`?chapter=1..18`): `1–9`/`0` jump chapters, `M` chapter index matrix, `T` Theory & Sandbox drawer (`alpha`/`beta`/`q0`/`rho` calculators, TSPLIB probe, live trace scrubbing), `V` `2D | 3D` view toggle, `Space/K` play/pause, `PageUp/PageDown`/`[`/`]` navigate, `F` fullscreen, `H` hide HUD, `?` shortcuts. |
| **`/docs`** | Reproducible CLI commands, schema contracts (`v1.0`), validation guarantees, and project scope boundaries. |

---

## 5. Verified Empirical Summary (`docs/report.md`)

Across **`2,483` executed runs** (`671` standard, `1,450` sensitivity/ablation, `295` stress, `67` smoke; see full tables and methodology in [docs/report.md](docs/report.md) and [artifacts/benchmarks/summary.json](artifacts/benchmarks/summary.json)):

| Instance | $n$ | $Q$ | BKS | Nearest Neighbor | Clarke-Wright | AS Median (Gap) | ACS Median (Gap) | Hybrid ACO Median (Gap) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `tiny-6` | 6 | 15 | **59** | 77 (+30.51%) | 59 (0.00%) | 59.0 (0.00%) | 59.0 (0.00%) | **59.0 (0.00%)** |
| `E-n13-k4` | 12 | 6000 | **247** | 380 (+53.85%) | 275 (11.34%) | 275.0 (11.34%) | 279.5 (13.16%) | **247.0 (0.00%)** |
| `P-n16-k8` | 15 | 35 | **450** | 497 (+10.44%) | 482 (7.11%) | 450.0 (0.00%) | 450.0 (0.00%) | **450.0 (0.00%)** |
| `B-n31-k5` | 30 | 100 | **672** | 887 (+31.99%) | 677 (0.74%) | 719.5 (7.07%) | 732.5 (9.00%) | **672.0 (0.00%)** |
| `A-n32-k5` | 31 | 100 | **784** | 1145 (+46.05%) | 842 (7.40%) | 887.0 (13.14%) | 962.5 (22.77%) | **785.0 (0.13%)** |
| `F-n72-k4` | 71 | 30000 | **237** | 413 (+74.26%) | 254 (7.17%) | 351.0 (48.10%) | 330.5 (39.45%) | **247.5 (4.43%)** |
| `M-n101-k10` | 100 | 200 | **820** | 1299 (+58.41%) | 835 (1.83%) | 1043.5 (27.26%) | 1082.5 (32.01%) | **848.5 (3.48%)** |
| `X-n101-k25` | 100 | 206 | **27591** | 41944 (+52.02%) | 28986 (5.06%) | 36256.0 (31.41%) | 35863.0 (29.98%) | **29037.5 (5.24%)** |

- **Statistical Significance (`28` Wilcoxon/Holm Comparisons):** Paired Wilcoxon Holm-adjusted tests (`18` fixed-iteration comparisons + `10` equal-wall-clock valid-incumbent checks) show `hybrid_aco` significantly improves over `acs` (`p_holm < 0.05`, signed rank-biserial `r_rb = (W+ - W-)/(W+ + W-) = 1.000`) on all 7 non-saturated fixed-iteration benchmarks (`p_holm = 0.00003` on `A-n32-k5`) and on all `10/10` equal-wall-clock pairs (`p_holm <= 0.03320`, `r_rb = 1.000`).
- **Mechanism Ablation (`A-n32-k5`, 10 seeds):** Full `hybrid_2opt_relocate_swap` (`785.0`, `0.13%` gap) outperforms intra-route-only `hybrid_2opt` (`911.5`, `16.26%`), `canonical_as` (`877.0`, `11.86%`), `canonical_acs` (`950.0`, `21.17%`), `heuristic_only_a0_b2.5` (`1008.5`, `28.64%`), and unguided `uniform_a0_b0` (`1638.5`, `108.99%`).
- **Corrected Equal-Wall-Clock Interpretation (`H2`):** All 66 saved Hybrid budget records contain numeric incumbents and `validation_valid=True`; 60 terminated `cancelled` under historical timeout handling, 6 `feasible`, and none `no_feasible_found`. Including validated incumbents in `experiments/analyze.py`, `artifacts/benchmarks/summary.json`, `docs/report.md`, `/research`, and `/present` gives medians B `672.0`, A `796.0`, F `263.5`, M `856.0`, X101 `29908.5`, X200 `61657.0`, and ORTEC `135754.0` (this is a reanalysis of preserved raw JSONL records; `solver/` has since been repaired so wall-clock deadline expiry with a valid incumbent returns `status="feasible"`). Baseline audit evidence remains preserved at [memory/independent_audit/INDEPENDENT_AUDIT.md](memory/independent_audit/INDEPENDENT_AUDIT.md).

---

## 6. Running Tests & Verification

```powershell
# Unit, property, contract, and FastAPI lifecycle tests (45 cases)
python -m pytest -v tests/contracts/ tests/api/ tests/solver/

# Full-stack live Playwright Chromium E2E & visual QA (starts FastAPI + Vite preview internally)
python -u tests/web/e2e_browser_qa.py

# Regenerate report, validate studio shot manifest, and capture WebGL posters
python -m experiments.analyze
python -m experiments.generate_report
python studio/build_shots.py --validate-only
```

---

## 7. Honest Limitations & Scope Boundaries

1. **Static Homogeneous Single-Depot Scope:** PHEROMONE handles static, deterministic, symmetric `EUC_2D` / `EXPLICIT` CVRP only. Time windows (VRPTW), asymmetric one-way road speeds, dynamic requests, and heterogeneous fleets are outside current scope.
2. **Heuristic Non-Optimality:** Beyond tiny exact DP / SciPy HiGHS instances ($n \le 12\text{–}14$), ACO gives no global optimality proof; modern memetic algorithms (e.g., HGS-CVRP, LKH-3) target industrial large-$n$ state-of-the-art gaps.
3. **Blender Absence (`ADR-003`):** `blender.exe` is unavailable on the build host, so `studio/*.py` Blender scripts were validated syntactically and in `--dry-run` mode (`UNEXECUTED_BLENDER_MISSING`), while all raster captures in `studio/renders/webgl/` are documented WebGL Chromium captures.

---

## 8. Literature & Reference Credits

- **Ant System:** M. Dorigo, V. Maniezzo, A. Colorni, *"Ant System: Optimization by a Colony of Cooperating Agents"*, IEEE Trans. Syst., Man, Cybern. B, 26(1):29–41, 1996.
- **Ant Colony System:** M. Dorigo & L. M. Gambardella, *"Ant Colony System: A Cooperative Learning Approach to the Traveling Salesman Problem"*, IEEE Trans. Evol. Comput., 1(1):53–66, 1997.
- **VRP ACO & Local Search / Savings:** B. Bullnheimer, R. F. Hartl, C. Strauss (1999); G. Clarke & J. W. Wright (1964).
- **Benchmarks & CVRPLIB:** E. Uchoa et al., *"New benchmark instances for the Capacitated Vehicle Routing Problem"*, EJOR 257(3), 2017; CVRPLIB & MIT-licensed `PyVRP/VRPLIB` / `vidalt/HGS-CVRP` mirrors documented in [data/manifest.json](data/manifest.json).
- **Procedural Storytelling Inspiration:** Structural narrative cadence inspired by `CertifiedCodeBoy/Robotics-project` (verified GitHub commit `dc8062817fd6ebf587fd0ab2c3a766510c0228da`), re-implemented cleanly from scratch with zero copied assets or code.
