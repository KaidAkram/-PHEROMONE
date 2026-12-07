# Independent scientific audit evidence

Production source was not edited. Scripts and generated results in this directory are audit evidence. Commands below all exited 0; the initial `scientific_probes.py` run exited 1 because an audit-output NumPy boolean needed conversion to Python bool, then was corrected and rerun successfully.

## Fresh positive checks

- `python memory/independent_audit/scientific_probes.py`: checked the full recorded tiny AS trace, independent numeric distances/masks/probabilities/PCG64 choices/AS updates, then compared fresh production events excluding wall timestamps and elapsed fields. 1042 events, 360 decisions, 756 masked candidate records, zero errors and zero semantic event mismatches. Maximum probability absolute error `3.3306690738754696e-16`; pheromone error `1.1102230246251565e-16`; fresh AS cost 61.0. Trace SHA-256 `d3c2826b0e041bc193069bb691afab47252411ef15c944cf20d3415cac13b26e`.
- Tiny exact DP and implemented HiGHS MILP both return feasible cost 59.0. `stress-packing-trap` both return `proven_infeasible`.
- `python memory/independent_audit/scientific_timing.py`: 12 sequential seed-0 wall-clock trials under requested 1.8 s / 4.0 s caps; every returned incumbent independently validates. Exact costs/status/timings are in JSON and log.

## HIGH: EXPLICIT matrix rows are coupled incorrectly to demand-record order

`solver/distances.py:283` uses demand row order as node order and `:314` treats the explicit matrix as indexed by that order. Reordering only DEMAND_SECTION changes exact DP cost from 202.0 to 12.0, both marked valid. Reproduction: `python memory/independent_audit/scientific_explicit_order.py`. The embedded FULL_MATRIX is `[[0,1,100],[1,0,5],[100,5,0]]`, depot 1, Q=1, customer demands=1. Demand rows ascending versus `3 1; 1 0; 2 1` must describe the same instance. Stored benchmarks are naturally ordered, so this probe does not show their costs are wrong.

Primary corroboration: Reinelt's original TSPLIB95 manual §1.2.3 identifies each demand by its node number (original author PDF mirror https://cdn.hackaday.io/files/1588026794184768/tsp95.pdf). Official tsplib95 source sorts demand node IDs and indexes explicit matrices by node IDs: https://tsplib95.readthedocs.io/en/stable/_modules/tsplib95/models.html (`get_nodes`, `_create_explicit_matrix`).

## HIGH: deadline termination is classified as cancellation, undermining feasibility conclusions

`solver/local_search.py:253` treats deadline expiry as cancelled; `solver/aco.py:689` propagates that to the whole run, and `:901` returns `cancelled` despite independently valid best_solution. Fresh requested trials:

| Instance / cap | AS | ACS | Hybrid | Hybrid status | Hybrid feasible constructions | Completed iterations |
|---|---:|---:|---:|---|---:|---:|
| M-n101-k10 / 1.8 s | 1021 | 1044 | 855 | cancelled | 23 | 1 |
| X-n101-k25 / 1.8 s | 36796 | 35878 | 29923 | cancelled | 18 | 1 |
| X-n200-k36 / 4.0 s | 66392 | 66042 | 61657 | cancelled | 5 | 0 |
| ORTEC-n242-k12 / 4.0 s | 158498 | 147951 | 135511 | cancelled | 10 | 0 |

All 12 incumbents validate; pure AS/ACS statuses are feasible. These are one seed per condition, not replicated median estimates. The evidence refutes the claim that Hybrid cannot find feasible solutions before iteration 1. Hybrid first-feasible times were 182.2408, 66.8094, 835.9073, 495.0363 ms. No external cancellation flag was passed.

## MEDIUM: invalid input error envelopes return HTTP 500

`api/main.py:292` and `:338` put raw Pydantic `exc.errors()` (including ValueError objects in ctx) into JSONResponse at `:156`. `python memory/independent_audit/scientific_api_invalid.py` observed custom depot mismatch, hybrid local_search='none', and beta='Infinity' each returning HTTP 500 INTERNAL_SERVER_ERROR TypeError. Controls beta='NaN' and missing algorithm return expected 422. Full request cases/results are preserved.

## MEDIUM: nonfinite optional trail/deposit parameters are accepted

`solver/schemas.py:390,396,398,399` have positivity checks but the finite validator at `:402` omits tau0/deposit_constant/tau_min/tau_max. Infinity is accepted for all four; the first three produce feasible runs with nonfinite pheromone. `python memory/independent_audit/scientific_api_nonfinite.py` sent legal JSON string tau0='Infinity': POST202, result200 with trail numbers serialized as null, export200 containing non-standard JSON Infinity. This is a schema/telemetry/export contract failure, not an observed server crash.

## MEDIUM: frozen schema is shallow and validator trusts mutated instance internals

`solver/schemas.py:61` freezes attributes, but lists/dicts at `:136,160,164` remain mutable. An in-place nodes.pop and ID map update succeed. Mutating one explicit matrix entry makes it asymmetric; `validate_solution` still returns valid and cost1199 for the probe. Revalidation of Instance after mutation is absent. This requires in-process collection mutation and is not evidence of an unauthenticated remote exploit.

## MEDIUM: unsupported .vrp side constraints are silently ignored

`solver/distances.py:195` accepts arbitrary header keys and later only uses core fields; a fixture with DISTANCE=1 and SERVICE_TIME=50 returns feasible distance10. `data/fetch_cvrplib.py:343` rejects such headers, so downloader and public solver parser have inconsistent acceptance. Evidence in scientific_probes.json.

## MEDIUM: displayed arc MILP does not cover the allowed zero-demand domain

`docs/theory.md:95-112` displays load-only MTZ and says it was tested verbatim. With two zero-demand customers, depot edges100 and customer edge1, disconnected customer cycle1↔2 has objective2 and satisfies every displayed constraint (six classes independently checked True). Actual CVRP optimum is201, agreed by DP and implemented MILP. The implemented MILP is stronger: order variables in `solver/exact.py:289` and constraints `:448` eliminate this cycle. The finding is in the theory/formulation, not the implemented exact oracle.

## MEDIUM: complexity bounds do not match loops

- `docs/theory.md:260` candidate-list bound O(m*n*kappa) ignores full unvisited-set feasibility scanning in `solver/aco.py:435-436` before every restricted choice at `:488`.
- `docs/theory.md:261` bounded-pass O(Pmax*n²) LS bound ignores that `_two_opt_route` loops to local optimum at `solver/local_search.py:67` inside every outer pass at `:252`; max_passes does not bound those inner repeated scans.

## Timing accounting limitation

`solver/aco.py:900` records elapsed time before baseline recomputation `:955` and result-edge construction; external runtimes exceed recorded elapsed times and budgets. Maximum observed external runtime was4459.0060ms for ORTEC AS with a4.0s cap, while reported elapsed was4005.7055ms. All per-condition values are retained in scientific_timing.json. Hard caps are not end-to-end deadlines.

## Additional scope/debt

AS/ACS only close routes when feasible_all is empty (`solver/aco.py:439`), with no voluntary early-return action despite the spec's stated policy. This restricts explored partitions, particularly for nonmetric explicit matrices, but is not an invalid-solution bug or a claim that heuristics should prove optimality.

## MEDIUM: filled event buffers discard the solver terminal event

`python memory/independent_audit/scientific_event_buffer.py` exited0. This calls the real worker entry, watcher, storage, subscribe and HTTP export/SSE handlers; only multiprocessing transport was replaced by a synchronous recording queue and already-completed Future. A reduced configured cap200 bounds the probe, with a cap20000 negative control on the identical tinyAS ants4/iterations200 configuration.

- Cap200: worker sends201 events including run_finished at seq13980. `_broadcast_event` retains200 and drops the terminal; persisted trace and HTTP export contain zero terminal events. Last stored event is pheromone_snapshot seq3497. Reconnect returns200 events, done=True, no terminal. HTTP SSE terminates via stream_end, so this is trace/contract loss, not an observed connection hang.
- Cap20000: all13980 events retained, one run_finished terminal persisted/exported/replayed, no downsampling.

`api/worker.py` appends only while len(state.events)<cap in `_broadcast_event`; the later repair branch `len(events_copy)>cap` can never repair that dropped terminal. Default25000 exhaustion was not stress-tested. Output is in scientific_event_buffer.json.

## Source-only: baseline/exact configured deadlines are unused

`solver/runner.py` passes only cancel_flag into exact DP and baseline local search, without deriving/passing a deadline from config.time_budget_sec. Greedy baseline functions do not poll cancellation within their loops. `api/worker.py` computes wall_limit=min(config budget, worker cap) but creates its deadline from max_wall_clock_sec only; thus baseline/exact own config.time_budget_sec has no enforcement through this path (hard worker cancellation is separate). This statement is based on source, not a fresh baseline timeout measurement.
