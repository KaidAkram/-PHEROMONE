<div align="center">

<br />

<a href="#interactive-observatory">
  <img src="docs/media/pheromone-hero-banner.png" alt="PHEROMONE — Interactive 3D Vehicle Routing Observatory" width="100%" />
</a>

<br /><br />

# PHEROMONE

### *Order emerges from chaos.*
**An original pure-Python Ant Colony Optimization kernel, held-out CVRP benchmark study, 10-page research report, and interactive 3D WebGL observatory.**

<sub><b>Research Team:</b> Akram KAID · Nouar Mohamed Elhafnaoui · Mihi Badis</sub>

<p>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.13-172637?style=for-the-badge&logo=python&logoColor=B6DFC3" alt="Python 3.13" /></a>
  <a href="https://react.dev/"><img src="https://img.shields.io/badge/React_18_%2B_Three.js-R3F_WebGL-172637?style=for-the-badge&logo=threedotjs&logoColor=B6DFC3" alt="React + Three.js" /></a>
  <a href="https://fastapi.tiangolo.com/"><img src="https://img.shields.io/badge/FastAPI_%2B_SSE-ProcessPool-172637?style=for-the-badge&logo=fastapi&logoColor=B6DFC3" alt="FastAPI" /></a>
  <img src="https://img.shields.io/badge/Pytest_Contracts-49%2F49_Passed-35654D?style=for-the-badge" alt="49/49 Pytest Passed" />
  <img src="https://img.shields.io/badge/Benchmarks-2%2C759_Executions-34546D?style=for-the-badge" alt="2,759 Executions" />
  <img src="https://img.shields.io/badge/Wilcoxon--Holm-51_Tests-496C87?style=for-the-badge" alt="51 Wilcoxon-Holm Tests" />
</p>

<p>
  <a href="#-live-3d-observatory"><strong>3D Observatory</strong></a> ·
  <a href="#-interactive-3d-project-architecture"><strong>3D Architecture</strong></a> ·
  <a href="#-four-route-web-studio"><strong>Web Studio Tour</strong></a> ·
  <a href="#-mathematical-foundations"><strong>Mathematical Kernel</strong></a> ·
  <a href="#-calibrated-cvrplib-benchmarks"><strong>Benchmarks</strong></a> ·
  <a href="#-10-page-research-report"><strong>10-Page PDF Report</strong></a> ·
  <a href="#-run-locally-in-60-seconds"><strong>Quick Start</strong></a>
</p>

</div>

---

> **Scientific Thesis:** PHEROMONE studies the **static, symmetric, single-depot, homogeneous-fleet Capacitated Vehicle Routing Problem (CVRP)**. Rather than outsourcing search to an opaque C++ black box or inventing claims from hand-tuned demos, the repository implements **Ant System (AS)**, **Ant Colony System (ACS)**, a **CVRP MAX–MIN Ant System (MMAS)** adaptation, and **Hybrid ACO with exact-delta local search (`2-opt`, `relocate`, `swap`, and inter-route `2-opt*`)**—all audited by an independent zero-trust validator and cross-checked against **Held-Karp subset DP** and **SciPy HiGHS MILP** exact oracles on small fixtures. *Stochastic combinatorial optimization only; no neural model training or universal SOTA claim is made.*

---

## 🧭 Live 3D Observatory

Drag to orbit an architectural miniature city, separate stacked vehicle routes in Z/Y layers, inspect capacity-masked candidate probabilities computed by PCG64 RNG draws, follow live delivery vehicles along routes, or drop seamlessly into an accessible 2D SVG vector view when WebGL is unavailable.

<div align="center">
  <img src="docs/media/pheromone-city-demo.gif" alt="PHEROMONE 3D City Observatory live orbit and vehicle telemetry animation" width="880" />
  <br />
  <sub><b>Recorded WebGL capture on `/`</b> — Synthetic City-18 (`Q = 40`, seed `42`): Hybrid validated cost <b>364</b> across 4 routes (vs. Greedy Nearest Feasible Neighbor <b>458</b>, −20.52%). Decorative streets and vehicle motion illustrate graph edges; objective distances derive strictly from validated TSPLIB integer units.</sub>
</div>

---

## 🏛 Interactive 3D Project Architecture

Inside the running application at **`/docs#architecture-3d`** (and via `Ctrl+K → Interactive 3D Architecture`), you can orbit, slice, and **explode vertically across all 5 architectural tiers and 14 codebase modules**, highlight end-to-end execution flows (`Live SSE Pipeline`, `Exact Oracle & Contracts`, `Calibration & Evidence`), click any 3D monolith to inspect its source files and invariants, or toggle an accessible 2D SVG blueprint.

<div align="center">
  <img src="docs/media/pheromone-arch-3d.gif" alt="Interactive 3D System Architecture Studio with 5 floating tiers and animated data-flow conduits" width="920" />
  <br />
  <sub><b>Real WebGL capture from `/docs#architecture-3d`</b> — Explodable 5-tier architectural stack (`data/` → `solver/` → `api/ + experiments/` → `web/` → `tests/ + docs/ + output/`) with animated packet conduits and interactive module blueprint inspector.</sub>
</div>

<details>
<summary><strong>Explore Full Static & Pipeline Architecture Diagrams (Mermaid System Topology + Live SSE Sequence)</strong></summary>

```mermaid
flowchart TB
    classDef data fill:#132234,stroke:#6DA7C9,color:#EEF2ED,stroke-width:1.5px
    classDef kernel fill:#162C27,stroke:#38E8B0,color:#EEF2ED,stroke-width:1.5px
    classDef service fill:#172637,stroke:#94B2CB,color:#EEF2ED,stroke-width:1.5px
    classDef web fill:#1B2B3C,stroke:#B6DFC3,color:#EEF2ED,stroke-width:1.5px
    classDef qa fill:#292214,stroke:#F59E0B,color:#FEF3C7,stroke-width:1.5px

    subgraph T5 ["Tier 05 · Verification, Audits & Defense"]
        TESTS["tests/contracts + api + solver + Chromium E2E QA<br/>(49 pytests · 14 browser checks · 30 viewport passes)"]:::qa
        PDF["docs/report.md · docs/presentation.md · output/pdf/<br/>(Auto-compiled 10-page PDF publication & 18-ch deck)"]:::qa
    end

    subgraph T4 ["Tier 04 · Interactive Observatory & WebGL Studio (React 18 + R3F)"]
        REPLAY["web/src/engine/replayMachine.ts<br/>(Zero-error MMAS matrix/bound state reconstruction)"]:::web
        CITY["web/src/three/CityScene3D.tsx + ArchitectureScene3D.tsx<br/>(Interactive WebGL 3D City & 5-Tier Codebase Stack)"]:::web
        PAGES["web/src/pages/ (/ · /lab · /research · /present · /docs)<br/>(GSAP timelines · KaTeX math · 2D SVG accessible fallback)"]:::web
    end

    subgraph T3 ["Tier 03 · Worker API & Multi-Seed Benchmark Pipeline"]
        API["api/main.py + api/worker.py + api/storage.py<br/>(FastAPI ProcessPoolExecutor · Cooperative Cancel · SSE · SQLite)"]:::service
        EXP["experiments/run_*.py + analyze.py + generate_report.py<br/>(2,759 runs · 51 Wilcoxon-Holm paired tests · 12 SVG/PNG figs)"]:::service
    end

    subgraph T2 ["Tier 02 · Pure Scientific Solver Kernel (Zero UI/Web Imports)"]
        ACO["solver/aco.py + baselines.py<br/>(AS · canonical ACS α=1 · bounded MMAS · NFN · Clarke-Wright)"]:::kernel
        LS["solver/local_search.py<br/>(Exact-delta 2-opt · relocate · swap · 2-opt* · ls_top_k)"]:::kernel
        VAL["solver/validator.py<br/>(Independent partition · depot closure · Q · K · exact cost audit)"]:::kernel
        EXACT["solver/exact.py<br/>(Held-Karp subset DP ⇔ SciPy HiGHS 3-index MILP oracle)"]:::kernel
    end

    subgraph T1 ["Tier 01 · Provenance, Distance Contract & Calibration Split"]
        DATA["data/manifest.json + solver/fixtures.py<br/>(9 SHA-256 CVRPLIB mirrors + adversarial stress fixtures)"]:::data
        DIST["solver/distances.py + solver/schemas.py<br/>(TSPLIB EUC_2D floor(hypot+0.5) · EXPLICIT · Immutable Contracts)"]:::data
        CAL["experiments/calibrate.py → calibration_manifest.json<br/>(Disjoint 3-instance tuning → 8 held-out evaluation benchmarks)"]:::data
    end

    DATA --> DIST --> ACO
    DIST --> VAL
    DIST --> EXACT
    CAL --> EXP
    ACO <-->|"Polished Top-K Tours → τ"| LS
    ACO --> VAL
    EXACT -->|"Tiny-n Optimal / Infeasible Certs"| VAL
    VAL -->|"Validated RunResult + TraceEvents"| API
    VAL -->|"Raw JSONL Logs"| EXP
    API -->|"REST + Live SSE Stream"| REPLAY --> CITY --> PAGES
    EXP -->|"summary.json + 12 Figures"| PAGES
    VAL --> TESTS
    EXACT --> TESTS
    EXP --> PDF
    PAGES --> PDF
```

```mermaid
sequenceDiagram
    autonumber
    actor User as Researcher (/lab)
    participant Web as ReplayMachine (TS)
    participant API as FastAPI + SQLite
    participant Pool as Bounded ProcessPool
    participant Kernel as ACO/MMAS + 2-opt*
    participant Audit as Zero-Trust Validator

    User->>Web: Configure instance, MMAS/Hybrid, seed & budget
    Web->>API: POST /runs (RunConfig schema v1.0)
    API->>Pool: Enqueue isolated solve + cooperative CancelFlag
    API-->>Web: 202 Accepted { run_id } + EventSource /runs/{id}/events
    loop Every Iteration t = 1..T
        Pool->>Kernel: Construct capacity-masked colony (F_i, PCG64 draws)
        Kernel->>Kernel: Polish top ls_top_k tours via 2-opt/relocate/swap/2-opt*
        Kernel->>Audit: Independently validate routes, demands <= Q, exact distance
        Audit-->>Pool: Validated tour (only validated solutions may update tau)
        Pool-->>API: Emit TraceEvent (bounds, deposits, resets, entropy H_norm)
        API-->>Web: Stream SSE checkpoint delta → live 3D City & convergence plot
    end
    API-->>Web: Final RunResult + reproducible JSON/CSV export
```

</details>

---

## 🧩 Five-Route Web Studio

Every surface shares the same validated data contracts (`schema_version = "1.0"`), keyboard shortcuts (`Ctrl+K` Command Palette, presenter chapter hotkeys), reduced-motion compliance, and automatic **2D SVG fallback**.

<div align="center">
  <img src="docs/media/pheromone-pages-grid.png" alt="Four primary PHEROMONE web studio routes: City Observatory, Live Lab, Research Atlas, and 18-Chapter Defense Deck" width="100%" />
</div>

| Route | Interactive Capabilities |
|---|---|
| **[`/` — 8-Act Narrative Observatory](web/src/pages/HomePage.tsx)** | Interactive miniature 3D city (`Hybrid` / `MMAS` / `Greedy NFN`), route layer elevation (`0`–`2.4`), truck-follow camera, Double-Bridge stigmergy $\rho$ simulator, frozen step probability inspector, pheromone matrix viewer, and responsive 9-module Spatial Index. |
| **[`/lab` — Live Solver Workbench](web/src/pages/LabPage.tsx)** | Live Python `ProcessPool` solving over **SSE**, full replay timeline scrubbing (`Play / Step / Iter / Cancel`), clickable vehicles (`Follow in 3D`), capacity-masked decision probability inspector, custom interactive node/demand **Instance Editor**, side-by-side Run Compare, and verified JSON/CSV export. |
| **[`/research` — Empirical Atlas](web/src/pages/ResearchPage.tsx)** | Interactive theory cards with KaTeX math, carousel over 6 dual-theme SVG/PNG benchmark figures (`Fig 1`–`Fig 6`), 51-comparison **Wilcoxon + Holm-Bonferroni** statistical matrix, fixed-iteration vs. equal-wall-clock accordion explorer, ablations, stress suite, and disclosed calibration split. |
| **[`/present` — 18-Chapter Defense Deck](web/src/pages/PresentPage.tsx)** | Guided fullscreen presentation (22-minute defense / 6-minute talk modes), synchronized stage camera poses, exact step calculators (`tiny-6 seq 7`, TSPLIB vs. Python rounding, single-edge evaporation), speaker cues, and `18-chapter` navigation drawer. |
| **[`/docs` — Reproduction & 3D Architecture](web/src/pages/DocsPage.tsx)** | One-click Launch/CLI command copier, zero-trust contract cards, explicit scientific limits (`ADR-001`–`ADR-005`), primary bibliography, and the embedded **Interactive 3D System Architecture Studio (`#architecture-3d`)**. |

---

## ∑ Mathematical Foundations

<details open>
<summary><strong>Core Equations Implemented Verbatim in <code>solver/</code> & Replayed Byte-for-Byte in TypeScript</strong></summary>

1. **Capacitated Vehicle Routing Objective & Set Partitioning (`solver/validator.py`, `solver/exact.py`)**

$$\min \sum_{r=1}^{m} \sum_{t=0}^{s_r} c_{v_{r,t},\,v_{r,t+1}} \qquad \text{s.t.} \quad \bigsqcup_{r=1}^{m} S_r = V \setminus \{0\},\quad \sum_{i \in S_r} q_i \le Q,\quad m \le K_{\text{cap}}$$

2. **Capacity-Masked Transition Kernel with Log-Space Stabilization (`solver/aco.py`)**

$$F_i = \left\{\, j \in U \;:\; q_j \le Q_{\text{rem}} \,\right\}, \qquad p_{ij} = \begin{cases} \dfrac{\tau_{ij}^{\alpha}\,\eta_{ij}^{\beta}}{\sum_{k \in F_i} \tau_{ik}^{\alpha}\,\eta_{ik}^{\beta}}, & j \in F_i, \\[8pt] 0, & j \notin F_i, \end{cases} \qquad \eta_{ij} = \frac{1}{\max(c_{ij}, 10^{-9})}$$

3. **Strict Algorithm Separation (`ADR-004` — AS vs. ACS vs. CVRP MMAS)**

$$\begin{aligned}
\textbf{Ant System (1996):}\quad & \tau_{ij} \leftarrow (1-\rho)\tau_{ij} + \sum_{a \in \mathcal{A}_{\text{feas}}} \frac{C}{L_a}\,\mathbf{1}_{\{\{i,j\}\in E_a\}} \\
\textbf{Ant Colony System (1997):}\quad & \tau_{ij}^{\text{loc}} \leftarrow (1-\xi)\tau_{ij} + \xi\tau_0 \quad(\alpha = 1,\; q_0\text{-greedy}), \qquad \tau_{ij}^{\text{glob}} \leftarrow (1-\rho)\tau_{ij} + \frac{\rho}{L_{\text{best}}}\;\;(\{i,j\}\in E_{\text{best}}) \\
\textbf{MMAS Adaptation (2000):}\quad & \tau_{\max} = \frac{1}{\max(\rho,0.02)\,L_{\text{best}}},\quad \tau_{\min} = \min\!\left(\tau_{\max},\max\!\left(10^{-12},\frac{\tau_{\max}(1-\sqrt[n]{p_{\text{best}}})}{(\frac{n}{2}-1)\sqrt[n]{p_{\text{best}}}}\right)\right),\quad \tau_{ij} \leftarrow \operatorname{clip}_{[\tau_{\min},\tau_{\max}]}(\cdot)
\end{aligned}$$

4. **TSPLIB `EUC_2D` Contract (`ADR-005`) & Inter-Route `2-opt*` (`solver/local_search.py`)**
   - Integer edge lengths enforce $\lfloor \sqrt{\Delta x^2 + \Delta y^2} + 0.5 \rfloor$ rather than Python round-half-to-even (`round(2.5) = 2` vs. TSPLIB `3`).
   - Inter-route `2-opt*` evaluates both direct tail exchange $A_1\!+\!B_2,\;A_2\!+\!B_1$ and reversed join $A_1\!+\!\text{rev}(A_2),\;\text{rev}(B_1)\!+\!B_2$ in $O(1)$ using prefix demand arrays while strictly guarding capacity $\le Q$ on every candidate route.

</details>

---

## 📊 Calibrated CVRPLIB Benchmarks & Evidence

All summary statistics below are compiled automatically from **2,759 persisted executions** (`887` standard + `1,510` sensitivity/ablation + `295` stress + `67` smoke) in [`artifacts/benchmarks/summary.json`](artifacts/benchmarks/summary.json) and [`docs/report.md`](docs/report.md).

- **Disjoint Calibration Disclosure ([`calibration_manifest.json`](artifacts/benchmarks/calibration_manifest.json)):** Candidate parameter sets were evaluated across **3 tuning instances** (`P-n16-k8`, `synthetic-clustered-24`, `synthetic-radial-20` $\times 5$ seeds $= 105$ runs), selecting **`mmas_star_b3.5_r0.15_k4`** (`aco_variant="mmas"`, $\alpha=1.0$, $\beta=3.5$, $\rho=0.15$, `2opt_relocate_swap_star`, `ls_top_k=4`). **Eight evaluation instances** (`E-n13-k4`, `B-n31-k5`, `A-n32-k5`, `F-n72-k4`, `M-n101-k10`, `X-n101-k25`, `X-n200-k36`, `ORTEC-n242-k12`) remain strictly held out from tuning (`P-n16-k8` in the table below is descriptive tuning data).

### Fixed-Iteration Paired-Seed Medians (CVRPLIB & Synthetic Benchmarks)

| Instance | $n$ | BKS | Seeds | NFN | Clarke-Wright | AS Median | ACS Median | MMAS Median | **Calibrated Hybrid** | **Hybrid BKS Gap** |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [`tiny-6`](data/fixtures/tiny-6.json) | 6 | **59** *(DP/MILP)* | 20 | 77.0 | 59.0 | 59.0 | 59.0 | 59.0 | **59.0** | **0.00%** |
| [`E-n13-k4`](data/cvrplib/E-n13-k4.vrp) *(EXPLICIT)* | 12 | **247** | 20 | 380.0 | 275.0 | 275.0 | 279.5 | 258.0 | **247.0** | **0.00%** |
| [`P-n16-k8`](data/cvrplib/P-n16-k8.vrp) *(tuning)* | 15 | **450** | 20 | 497.0 | 482.0 | 450.0 | 450.0 | 450.0 | **450.0** | **0.00%** |
| [`synthetic-city-18`](data/fixtures/synthetic-city-18.json) | 18 | — | 20 | 458.0 | 378.0 | 373.5 | 374.0 | 364.0 | **364.0** | — |
| [`B-n31-k5`](data/cvrplib/B-n31-k5.vrp) | 30 | **672** | 20 | 887.0 | 677.0 | 719.5 | 732.5 | 724.0 | **672.0** | **0.00%** |
| [`A-n32-k5`](data/cvrplib/A-n32-k5.vrp) | 31 | **784** | 20 | 1145.0 | 842.0 | 887.0 | 962.5 | 849.5 | **784.0** | **0.00%** |
| [`F-n72-k4`](data/cvrplib/F-n72-k4.vrp) | 71 | **237** | 10 | 413.0 | 254.0 | 344.0 | 326.5 | 359.5 | **244.5** | **3.16%** |
| [`M-n101-k10`](data/cvrplib/M-n101-k10.vrp) | 100 | **820** | 10 | 1299.0 | 835.0 | 1027.5 | 1057.5 | 1073.5 | **822.0** *(min 820)* | **0.24%** |
| [`X-n101-k25`](data/cvrplib/X-n101-k25.vrp) | 100 | **27591** | 10 | 41944.0 | 28986.0 | 35689.5 | 35506.0 | 36419.5 | **28602.0** | **3.66%** |

<details>
<summary><strong>Equal Wall-Clock Budgets, 51 Paired Wilcoxon-Holm Tests & Mechanism Ablation Figures</strong></summary>

- **Equal Wall-Clock Incumbent Gaps (`Hybrid` — sequential single-core uncontended runs):** `B-n31-k5` (`0.8s`): **0.15%** (`15/15` valid) · `A-n32-k5` (`0.8s`): **0.13%** (`15/15` valid, `785.0` vs ACS `1031.0`, $p_{\text{Holm}} = 0.00305$) · `F-n72-k4` (`1.5s`): **4.64%** (`10/10` valid) · `M-n101-k10` (`1.8s`): **2.50%** (`10/10` valid) · `X-n101-k25` (`1.8s`): **5.90%** (`10/10` valid) · Scaling probes (`4.0s`, 3 seeds): `X-n200-k36` **3.72%** (`60760.0`) · `ORTEC-n242-k12` **10.24%** (`136422.0`).
- **Statistical Matrix:** Across the full **51-comparison family** in `summary.json`, paired Wilcoxon signed-rank tests with Holm–Bonferroni correction give $p_{\text{Holm}} = 0.00010$ (`A-n32-k5` fixed-iter Hybrid vs. ACS), $0.00401$ (`B-n31-k5`), $0.00349$ (`E-n13-k4`), and $+1.000$ signed rank-biserial effect favoring Hybrid across all non-saturated benchmarks.
- **Adversarial & Stress Traps (`295` runs):** On `stress-greedy-trap`, Greedy NFN and Clarke-Wright both fail (`no_feasible_found`), whereas AS/ACS/Hybrid and exact DP succeed (`44.0`). On `stress-packing-trap` and `stress-impossible-demand`, exact DP certifies `proven_infeasible` while heuristics never hang or misreport success.

<div align="center">
  <img src="artifacts/benchmarks/figures/fig1_convergence_iqr.svg" alt="Median and IQR convergence curves across paired seeds" width="49%" />
  <img src="artifacts/benchmarks/figures/fig4_ablations.svg" alt="Component ablation study comparing uniform sampling, heuristic-only, canonical AS/ACS, MMAS, and local search" width="49%" />
</div>

</details>

---

## 📄 10-Page Research Report

Alongside [`docs/report.md`](docs/report.md) and [`docs/theory.md`](docs/theory.md), the repository ships an auto-verified, layout-checked **10-page illustrated technical publication** compiled directly from benchmark artifacts and real browser captures: [`output/pdf/PHEROMONE_Project_Report.pdf`](output/pdf/PHEROMONE_Project_Report.pdf).

<div align="center">
  <a href="output/pdf/PHEROMONE_Project_Report.pdf">
    <img src="docs/media/pheromone-report-strip.png" alt="Pages 1, 2, and 7 of the 10-page PHEROMONE Project Report PDF" width="96%" />
  </a>
  <br />
  <sub>Verified 10/10 pages (`memory/report_10_pages/verification.json`) · Zero broken images or block collisions.</sub>
</div>

---

## ⚡ Run Locally in 60 Seconds

Requires **Python 3.11+** and **Node.js 20+**. On Windows PowerShell, use `npm.cmd` (or `python scripts/dev.py`, which handles both servers and Readiness checks cleanly).

```powershell
# 1. Clone and install backend + frontend dependencies
git clone https://github.com/KaidAkram/-PHEROMONE.git
cd -PHEROMONE
python -m pip install -e ".[dev]"
python -m pip install fastapi uvicorn matplotlib playwright httpx
npm.cmd --prefix web ci

# 2. Launch API (8000) + React Observatory (5173) with single Ctrl+C shutdown
python scripts/dev.py
```

Open **[http://127.0.0.1:5173/](http://127.0.0.1:5173/)** (or jump straight to **`/docs#architecture-3d`** for the interactive 3D stack studio, **`/lab`** for live solves, or **`/present`** for the 18-chapter talk).  
On macOS/Linux, use `npm` instead of `npm.cmd`, or launch manually in two terminals (`python -m uvicorn api.main:app --host 127.0.0.1 --port 8000` and `npm --prefix web run dev`). Even without the Python API running, the frontend automatically replays pre-validated deterministic solver traces cleanly.

<details>
<summary><strong>Direct Solver CLI, Test Suite & Reproduction Commands</strong></summary>

```powershell
# Exact Held-Karp DP certificate on tiny-6
python -m solver.cli solve --instance builtin:tiny-6 --algorithm exact_dp

# Canonical MMAS or Calibrated Hybrid (MMAS + 2-opt* elite k=4) on CVRPLIB A-n32-k5
python -m solver.cli solve --instance builtin:A-n32-k5 --algorithm mmas --ants 16 --iterations 60 --seed 42
python -m solver.cli solve --instance builtin:A-n32-k5 --algorithm hybrid_aco --aco-variant mmas --local-search 2opt_relocate_swap_star --ls-top-k 4 --beta 3.5 --rho 0.15 --seed 42

# Full verification & reproduction gates
python -m pytest -v tests/contracts/ tests/api/ tests/solver/        # 49 unit/API/contract tests
Push-Location web; npx.cmd tsc --noEmit; npx.cmd vite build --configLoader runner; Pop-Location
python -m playwright install chromium
python -u tests/web/e2e_browser_qa.py                                # 14 interaction + 30 responsive checks
python -u tests/web/scene_interaction_qa.py                          # Real WebGL pixel-delta camera QA
```

</details>

---

## 🔬 Verification, Repository Map & Scientific Boundaries

| Gate | Scope & Verified Result | Evidence |
|---|---|---|
| **Python Suite** | **49 / 49 passed** — immutable schemas, TSPLIB `EUC_2D`/`EXPLICIT`, probabilities summing to 1, HiGHS MILP/DP parity, MMAS bounds & stagnation reset replay, FastAPI worker/SSE/cancel | [`tests/`](tests/) |
| **Statistical Audit** | **87 / 87** standard medians recomputed exactly + **12** fixed-seed solves matched + **8** MMAS matrix checkpoints (`max error = 0`) | [`memory/continuation/science/`](memory/continuation/science/review.json) |
| **Live Browser & 3D** | **14 / 14** E2E interactions + **30 / 30** responsive viewport/route checks (`0` overflows, `0` console/page errors) + **3D Architecture camera & explode pixel deltas (`>14%`)** | [`artifacts/verification/`](artifacts/verification/browser_qa_report.json) |
| **Preserved Baselines** | Baseline scientific audit frozen (`SHA-256: 554a0b74...`) alongside scene-upgrade & 10-page report verification manifests | [`INDEPENDENT_AUDIT.md`](memory/independent_audit/INDEPENDENT_AUDIT.md) |

<details>
<summary><strong>Repository Directory Blueprint</strong></summary>

```text
-PHEROMONE/
├── solver/                 # Pure UI-free Python kernel (schemas, distances, validator, baselines, AS/ACS/MMAS, 2-opt*, exact DP/HiGHS, CLI)
├── api/                    # FastAPI app, ProcessPoolExecutor isolation, SSE streaming, SQLite persistence
├── experiments/            # Held-out calibration (calibrate.py), benchmark runners, Wilcoxon-Holm analyzer & report compiler
├── data/                   # Verified CVRPLIB mirrors, SHA-256 manifest.json, synthetic & adversarial stress fixtures
├── web/                    # React 18 + TypeScript + R3F Three.js + GSAP + KaTeX web studio
│   ├── src/pages/          # HomePage (/), LabPage (/lab), ResearchPage (/research), PresentPage (/present), DocsPage (/docs)
│   ├── src/three/          # CityScene3D.tsx, ArchitectureScene3D.tsx, CityEnvironment.tsx, ExternalModels.tsx
│   ├── src/engine/         # Deterministic ReplayMachine (reconstructs routes, probabilities, tau matrices & entropy)
│   └── public/models/      # Local open-licensed GLB fleet/depot models & ATTRIBUTION.md
├── studio/                 # Procedural Blender Python storyboard scripts (marked UNEXECUTED_BLENDER_MISSING per ADR-003)
├── docs/                   # theory.md, report.md, presentation.md, ARCHITECTURE.md, CASE_STUDY.md, STATUS.md, media/
├── output/pdf/             # Verified 10-page illustrated report (PHEROMONE_Project_Report.pdf)
├── artifacts/              # Raw CSV/JSONL benchmark corpus, summary.json, 12 SVG/PNG figures, exported traces & QA outputs
├── tests/                  # Pytest solver/API/contract tests + Playwright Chromium E2E & WebGL pixel-delta QA scripts
└── scripts/dev.py          # Single-command cross-platform local launcher for API + Web UI
```

</details>

### Explicit Scope Boundaries & Credits
- **Problem Domain:** Static, deterministic, symmetric, single-depot, homogeneous-fleet CVRP only. Time windows (`VRPTW`), asymmetric traffic networks, and heterogeneous fleets require separate formulations and validators.
- **No Unfounded Claims:** Exact optimality applies only on small instances via `exact_dp` / HiGHS MILP (`n <= 12`). Heuristic benchmark comparisons are within-project exploratory studies against AS/ACS/MMAS/NFN/Clarke-Wright—not an industrial SOTA comparison against HGS-CVRP or PyVRP.
- **Media & Assets (`ADR-003`):** Blender is unavailable on the build host, so studio `.py` scene builders remain preserved cleanly (`UNEXECUTED_BLENDER_MISSING`); all screenshots, GIFs, and report visuals are authentic browser WebGL captures. 3D model licenses are documented in [`web/public/models/ATTRIBUTION.md`](web/public/models/ATTRIBUTION.md).
- **Primary Foundations:** Dorigo, Maniezzo & Colorni (1996); Dorigo & Gambardella (1997); Stützle & Hoos (2000); Potvin & Rousseau (1995); Bullnheimer, Hartl & Strauss (1999); Clarke & Wright (1964); Uchoa et al. (2017); spatial narrative philosophy inspired by [Tuba Ozkan](https://tubaozkan.com/) and [Robotics-project](https://github.com/CertifiedCodeBoy/Robotics-project).
