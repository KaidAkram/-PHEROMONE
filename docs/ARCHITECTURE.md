# PHEROMONE — Architecture & Shared Contract

## 1. System Overview

PHEROMONE is a four-pillar research engineering system and interactive 3D scientific web experience studying Ant Colony Optimization (ACO) for the single-depot, homogeneous-fleet Capacitated Vehicle Routing Problem (CVRP).

```
+-----------------------------------------------------------------------------+
|                        PRESENTATION & INTERACTIVE LAYER                      |
|  web/ (React 18 + TypeScript + Vite + Three.js / R3F + GSAP + KaTeX + SVG)   |
|  Routes: / (8-act narrative) | /lab | /research | /present | /docs           |
|  Fallback: Static offline replay via artifacts/traces/*.json + SVG 2D mode  |
+------------------------------+-----------------------+-----------------------+
                               | REST + SSE            | Build-time / static
                               v                       v
+--------------------------------------+   +----------------------------------+
|            API SERVICE               |   |        EXPERIMENTS & STUDIO      |
|  api/ (FastAPI + SQLite + SSE)       |   |  experiments/ (benchmarks, CSV,  |
|  - Bounded ProcessPoolExecutor       |   |    SVG/PNG figures, ablations)   |
|  - Run queue, quotas, cancellation   |   |  studio/ (Blender Python scripts |
|  - Atomic run snapshots & exports    |   |    + Playwright/ffmpeg captures) |
+------------------+-------------------+   +----------------+-----------------+
                   |                                        |
                   v                                        v
+-----------------------------------------------------------------------------+
|                         PURE SCIENTIFIC SOLVER KERNEL                        |
|  solver/ (Python 3.13 + NumPy + SciPy HiGHS MILP for tiny oracle)            |
|  - Immutable Instance, Solution, RunConfig, TraceEvent (schema_version="1")  |
|  - Exact TSPLIB EUC_2D rounding & EXPLICIT symmetric distance matrix         |
|  - Solver-independent validator (exact coverage, endpoints, Q, K, cost)      |
|  - Baselines: Nearest Feasible Neighbor, Clarke-Wright Savings               |
|  - ACO: Canonical Ant System (AS), Ant Colony System (ACS), Hybrid ACO+LS    |
|  - Local Search: intra-route 2-opt, inter-route relocate, swap (exact delta) |
|  - Exact tiny oracle: feasible-subset DP + SciPy HiGHS arc MILP validator    |
+-----------------------------------------------------------------------------+
```

## 2. File Ownership & Agent Boundaries

To prevent merge conflicts and maintain clean separation between scientific core, experiments, backend/frontend, studio media, and verification:

| Role / Agent | Owned Directories / Files | Primary Responsibilities |
|---|---|---|
| Coordinator (Principal) | `docs/ARCHITECTURE.md`, `docs/DECISIONS.md`, `docs/STATUS.md`, `README.md`, root scripts, final QA | Shared contracts, environment setup, integration, release audit |
| `@science-engineer` | `solver/`, `tests/solver/` | Schemas, exact distances, validator, baselines, AS/ACS/Hybrid ACO, local search, exact oracle, CLI, unit & property tests |
| `@experiments-scientist` | `data/`, `experiments/`, `artifacts/benchmarks/`, `artifacts/traces/`, `docs/theory.md`, `docs/report.md` | Verified CVRPLIB & synthetic datasets + manifest, smoke/standard/ablation/sensitivity/stress benchmarks, CSV/JSONL/SVG/PNG figures, mathematical theory & research report |
| `@experience-architect` | `api/`, `web/`, `tests/api/`, `tests/web/` | FastAPI + worker pool + SSE + SQLite persistence, React/TS/Three.js/GSAP/KaTeX web app (`/`, `/lab`, `/research`, `/present`, `/docs`), offline replay, quality presets |
| `@studio-director` | `studio/`, `docs/presentation.md`, `docs/CASE_STUDY.md` | Procedural Blender Python scene scripts (`studio/*.py`, explicitly marked unexecuted without Blender), storyboard manifest, WebGL/Playwright+ffmpeg poster/clip pipeline, talk script & case study |
| `@verifier` | `tests/contracts/`, `artifacts/verification/` | Independent objective/probability/pheromone recomputation, schema contract tests, API/browser E2E verification, FPS/bundle audit, final `AUDIT.md` |

## 3. Shared Data & Event Contract (`schema_version = "1.0"`)

### 3.1 Instance Schema (`Instance`)
- `schema_version`: `"1.0"`
- `id`: `str`
- `name`: `str`
- `source`: `str` (e.g. `"synthetic"`, `"cvrplib"`, `"custom"`)
- `provenance`: `{ url, sha256, license, snapshot_date, fleet_policy_source }`
- `edge_weight_type`: `"EUC_2D"` | `"EXPLICIT"`
- `objective_unit`: `"integer_tsplib"` | `"float"`
- `depot_id`: `int | str` (normalized internally to index `0`; `id_map` preserves original TSPLIB/user IDs reversibly)
- `nodes`: `list[{ index: int, original_id: str|int, x: float|None, y: float|None, demand: int|float, is_depot: bool }]`
- `capacity`: `int | float` (`Q > 0`)
- `fleet_policy`: `{ mode: "unrestricted" | "fixed_max" | "min_fleet_check", max_vehicles: int | None }`
- `explicit_matrix`: `list[list[float]] | None` (only when `edge_weight_type == "EXPLICIT"`, validated symmetric non-negative)
- `bks`: `{ cost: float | None, min_vehicles: int | None, proven_optimal: bool, comparable: bool, source: str | None }`

### 3.2 RunConfig Schema (`RunConfig`)
- `schema_version`: `"1.0"`
- `instance_id`: `str`
- `algorithm`: `"nearest_neighbor"` | `"clarke_wright"` | `"as"` | `"acs"` | `"mmas"` | `"hybrid_aco"` | `"exact_dp"`
- `seed`: `int` (`>= 0`)
- `ants`: `int` (`1..200`, default `16`)
- `iterations`: `int` (`1..1000`, default `60`)
- `time_budget_sec`: `float | None` (`0.1..120.0`)
- `alpha`: `float` (`>= 0`, forced `1.0` in canonical `"acs"` unless explicit variant flag)
- `beta`: `float` (`>= 0`, default `2.5`)
- `rho`: `float` (`0.0 <= rho <= 1.0`, default `0.1` for AS / `0.1` global for ACS)
- `q0`: `float` (`0.0 <= q0 <= 1.0`, active only in `"acs"` / `"hybrid_aco"`)
- `xi`: `float` (`0.0 <= xi <= 1.0`, local update decay active only in `"acs"` / `"hybrid_aco"`)
- `local_search`: `"none"` | `"2opt"` | `"2opt_relocate"` | `"2opt_relocate_swap"` | `"2opt_relocate_swap_star"`
- `aco_variant`: `"acs"` | `"as"` | `"mmas"` (Hybrid backbone)
- `ls_top_k`: positive `int | None` (apply full cross-route search only to the best K ants; others receive intra-route 2-opt)
- `mmas_p_best`: `float` in `(0,1)`, default `0.05` (clipped to `[1e-6,0.99]` for bound computation)
- `tau_min`, `tau_max`: finite positive `float | None`, with explicit minimum no larger than explicit maximum
- `stagnation_restart_limit`: positive `int | None` (default effective MMAS limit `18`)
- `candidate_list_size`: `int | None`
- `telemetry_mode`: `"teaching"` | `"benchmark"`
- `tau0`: `float | None` (default `1 / (n * L_init)` for AS and ACS; effective upper bound for MMAS, clamped to its effective interval and recorded)

### 3.3 Solution & Result Schema (`RunResult`)
- `schema_version`: `"1.0"`
- `run_id`: `str`
- `status`: `"feasible"` | `"no_feasible_found"` | `"invalid_input"` | `"proven_infeasible"` | `"cancelled"` | `"error"`
- `instance_id`: `str`
- `config`: `RunConfig`
- `validation`: `{ valid: bool, errors: list[str], recomputed_cost: float | None, customer_coverage_ok: bool, capacity_ok: bool, fleet_ok: bool }`
- `best_solution`: `{ cost: float, vehicle_count: int, routes: list[{ vehicle_index: int, stops: list[int], original_stops: list[str|int], load: float, capacity: float, utilization: float, distance: float, segment_distances: list[float] }] } | None`
- `metrics`: `{ tau0: float, evaluations: int, feasible_constructions: int, failed_constructions: int, elapsed_ms: float, time_to_first_feasible_ms: float | None, time_to_best_ms: float | None, improvement_over_baseline_pct: float | None, gap_to_bks_pct: float | None, reproducibility_level: str }`
- `history`: `list[{ iteration: int, best_cost: float | None, iter_best_cost: float | None, iter_mean_cost: float | None, failed_ants: int, unique_edges: int, normalized_entropy: float, elapsed_ms: float }]`
- `final_pheromone_top_edges` / `final_pheromone_matrix` (for `n <= 40` full matrix, otherwise top-K edges + matrix summary)

### 3.4 Trace Event Contract (`TraceEvent`)
Every emitted JSON event carries:
```json
{
  "schema_version": "1.0",
  "run_id": "uuid",
  "seq": 1,
  "seed": 42,
  "iteration": 1,
  "ant_id": 0,
  "event_type": "candidates_scored",
  "monotonic_ts_ms": 12.45,
  "payload": {}
}
```
Supported `event_type` values:
`run_started`, `ant_started`, `candidates_scored`, `edge_selected`, `route_closed`, `ant_finished`, `local_search_applied`, `iteration_finished`, `pheromone_delta`, `pheromone_snapshot`, `best_updated`, `run_finished`, `run_failed`, `cancelled`.

- **Teaching mode (`n <= 25`, `ants <= 20`, `iterations <= 80`)**: emits every `candidates_scored` (with exact feasible mask, masked reasons, `tau`, `eta`, `score = tau^alpha * eta^beta`, normalized `prob`, `rng_draw`, `q0_used`, `chosen_node`), `edge_selected`, `route_closed`, `pheromone_delta`, `pheromone_snapshot`, and `best_updated`.
- **Benchmark / Large mode**: samples or summarizes per-iteration snapshots (`detail_downsampled: true`), retaining exact authoritative `iteration_finished`, `best_updated`, `pheromone_snapshot` (periodic), and `run_finished`. Animation never mutates solver outputs.

MMAS teaching streams add `pheromone_update_contract: "bounded_global_v1"` to `run_started` and global `pheromone_delta` payloads. These deltas report the effective dynamic/explicit `tau_min` and `tau_max` and include reference-tour deposits even when those edges are absent from the current colony. A stagnation reset emits a separate delta with `reset_tau`. Replay applies whole-matrix evaporation/clamping, recorded deposits, and resets in that order. Historical schema-1.0 bundles without this additive contract remain readable: their full snapshots are authoritative, while intervening MMAS matrices stay unavailable. `local_search_applied.phase` distinguishes `per_ant` from `elite` polishing; `ant_finished` describes the completed per-ant phase, and later elite improvements arrive in their own events.

The solve and replay-export CLI expose the same ACO configuration, including `--algorithm mmas`, `--aco-variant mmas`, `--local-search 2opt_relocate_swap_star`, `--ls-top-k`, explicit trail bounds, and restart limits. For example:

```powershell
python -m solver.cli replay-export --instance builtin:tiny-6 --algorithm hybrid_aco --aco-variant mmas --local-search 2opt_relocate_swap_star --ls-top-k 4 --ants 8 --iterations 12 --out artifacts/traces/my_mmas_trace.json
```

## 4. Solver Execution & Security Boundaries

- CPU-intensive solves run inside a bounded `multiprocessing` / `ProcessPoolExecutor` worker pool (`max_workers=2`), never on FastAPI's async event loop.
- Request bounds enforced by API & worker: max customers `250`, max ants `100`, max iterations `500`, max wall-clock budget `60s`, max trace events per SSE buffer `25,000` (with snapshot+summary downsampling above threshold).
- Local persistence: SQLite database (`artifacts/runs/pheromone.db`) + atomic temporary-write-then-rename JSON trace files (`artifacts/runs/{run_id}.json`), no arbitrary path traversal, no code execution from uploaded files.
- Default CORS restricted to local origins (`localhost`, `127.0.0.1`).

## 5. Offline vs Live Architecture

- Live mode: Web frontend connects to FastAPI (`http://127.0.0.1:8000`) via REST + SSE (`GET /runs/{id}/events`), with sequence-based resume (`?after_seq=N`).
- Offline / Static Replay mode: Pre-computed, schema-validated trace bundles in `web/src/data/offline_traces.json` and `web/src/data/benchmark_summary.json` power `/`, `/research`, `/present`, and trace replay in `/lab` without requiring the backend. Live custom runs clearly indicate whether the local API solver is connected or running in offline-replay-only mode; the frontend never pretends an offline playback is a live solve.

## 6. Dependency Rationale

- **Python (`numpy`, `scipy`, `fastapi`, `uvicorn`, `sse-starlette`, `pydantic`, `pytest`, `matplotlib`)**: Vectorized math, built-in HiGHS `scipy.optimize.milp` for exact tiny-instance validation, typed FastAPI SSE server, reproducible plots.
- **Frontend (`react`, `react-dom`, `three`, `@react-three/fiber`, `@react-three/drei`, `gsap`, `katex`, `lucide-react`, `vite`, `typescript`)**: Procedural 3D city & pheromone scene graph, deterministic GSAP ScrollTrigger camera/act timelines, crisp mathematical typesetting via KaTeX, accessible SVG/2D fallback without heavy chart bloat.
