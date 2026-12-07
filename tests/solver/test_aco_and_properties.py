from __future__ import annotations

import math
import threading

import numpy as np

from solver.aco import (
    compute_candidate_probabilities,
    compute_normalized_pheromone_entropy,
    extract_unique_undirected_edges,
    run_aco,
)
from solver.distances import compute_cost_matrix
from solver.exact import solve_exact_dp
from solver.fixtures import (
    make_empty_instance,
    make_fixed_fleet_packing_infeasible_instance,
    make_infeasible_demand_instance,
    make_single_customer_instance,
    make_tiny_clustered_instance,
    make_worked_example_instance,
    make_zero_distance_instance,
)
from solver.runner import solve_instance
from solver.schemas import FleetPolicy, Instance, RunConfig, TraceEvent
from solver.validator import validate_solution


def test_deterministic_seed_reproducibility_and_seed_variation() -> None:
    inst = make_tiny_clustered_instance()
    for algo in ("as", "acs", "mmas", "hybrid_aco"):
        cfg1 = RunConfig(
            instance_id=inst.id,
            algorithm=algo,  # type: ignore[arg-type]
            seed=777,
            ants=8,
            iterations=10,
            telemetry_mode="teaching",
        )
        cfg2 = RunConfig(
            instance_id=inst.id,
            algorithm=algo,  # type: ignore[arg-type]
            seed=777,
            ants=8,
            iterations=10,
            telemetry_mode="teaching",
        )
        r1, e1 = solve_instance(inst, cfg1, run_id="fixed-run")
        r2, e2 = solve_instance(inst, cfg2, run_id="fixed-run")

        assert r1.status == "feasible" and r2.status == "feasible"
        assert r1.best_solution == r2.best_solution
        assert r1.final_pheromone_matrix == r2.final_pheromone_matrix
        assert [h.best_cost for h in r1.history] == [h.best_cost for h in r2.history]
        assert len(e1) == len(e2)
        for ev1, ev2 in zip(e1, e2):
            assert ev1.seq == ev2.seq
            assert ev1.event_type == ev2.event_type
            assert ev1.iteration == ev2.iteration
            assert ev1.ant_id == ev2.ant_id
            p1 = {k: v for k, v in ev1.payload.items() if k != "elapsed_ms"}
            p2 = {k: v for k, v in ev2.payload.items() if k != "elapsed_ms"}
            assert p1 == p2

    # Different seed produces distinct random draws in teaching events
    cfg_a = RunConfig(
        instance_id=inst.id, algorithm="as", seed=1, ants=4, iterations=3, telemetry_mode="teaching"
    )
    cfg_b = RunConfig(
        instance_id=inst.id, algorithm="as", seed=2, ants=4, iterations=3, telemetry_mode="teaching"
    )
    _, ev_a = solve_instance(inst, cfg_a)
    _, ev_b = solve_instance(inst, cfg_b)
    draws_a = [e.payload["rng_draw"] for e in ev_a if e.event_type == "candidates_scored"]
    draws_b = [e.payload["rng_draw"] for e in ev_b if e.event_type == "candidates_scored"]
    assert draws_a != draws_b


def test_probabilities_sum_to_one_and_masked_infeasible_get_zero() -> None:
    # Numerical stability unit test (extreme exponents & tiny pheromone)
    tau_row = np.array([0.0, 1e-250, 1e-249, 1e-250], dtype=np.float64)
    eta_row = np.array([0.0, 1e6, 0.5, 0.1], dtype=np.float64)
    probs, scores, fallback = compute_candidate_probabilities(
        tau_row, eta_row, [1, 2, 3], alpha=20.0, beta=15.0
    )
    assert fallback is False
    assert np.all(np.isfinite(probs))
    assert math.isclose(float(np.sum(probs)), 1.0, abs_tol=1e-12)
    assert np.all(np.isfinite(scores))

    # Non-finite input triggers explicit uniform fallback
    bad_tau = np.array([0.0, np.nan, 1.0], dtype=np.float64)
    bad_eta = np.array([0.0, 1.0, 1.0], dtype=np.float64)
    probs_u, _, fb = compute_candidate_probabilities(bad_tau, bad_eta, [1, 2], 1.0, 1.0)
    assert fb is True
    assert np.allclose(probs_u, [0.5, 0.5])

    # Teaching-mode trace inspection across capacity & candidate-list masking
    inst = make_worked_example_instance()
    cfg = RunConfig(
        instance_id=inst.id,
        algorithm="acs",
        seed=42,
        ants=4,
        iterations=3,
        candidate_list_size=2,
        telemetry_mode="teaching",
    )
    res, events = solve_instance(inst, cfg)
    assert res.status == "feasible"
    scored = [e for e in events if e.event_type == "candidates_scored"]
    assert len(scored) > 0
    saw_capacity_mask = False
    saw_cl_fallback = False
    for ev in scored:
        cands = ev.payload["candidates"]
        feasible_cands = [c for c in cands if c["feasible"]]
        masked_cands = [c for c in cands if not c["feasible"]]
        assert len(feasible_cands) >= 1
        prob_sum = sum(c["prob"] for c in feasible_cands)
        assert math.isclose(prob_sum, 1.0, abs_tol=1e-9)
        for mc in masked_cands:
            assert mc["prob"] == 0.0
            assert mc["score"] == 0.0
            assert mc["mask_reason"] in (
                "already_visited",
                "exceeds_capacity",
                "outside_candidate_list",
            )
            if mc["mask_reason"] == "exceeds_capacity":
                saw_capacity_mask = True
        if not ev.payload["candidate_list_used"]:
            saw_cl_fallback = True
    assert saw_capacity_mask
    assert saw_cl_fallback


def test_as_and_acs_pheromone_update_formulas_and_symmetry() -> None:
    # Small 3-customer instance: 1 is far, 2 & 3 share route or singleton
    inst = Instance.from_raw(
        instance_id="pher-check",
        name="Pheromone Check",
        raw_nodes=[
            {"original_id": 0, "x": 0.0, "y": 0.0, "demand": 0},
            {"original_id": 1, "x": 3.0, "y": 4.0, "demand": 10},  # singleton {0, 1}, cost 10
            {"original_id": 2, "x": 6.0, "y": 0.0, "demand": 4},
            {"original_id": 3, "x": 8.0, "y": 0.0, "demand": 4},
        ],
        depot_id=0,
        capacity=10.0,
    )
    tau0 = 0.25
    rho = 0.2
    dep_c = 2.0

    # 1. Canonical AS: 1 iteration, 2 ants; check exact (1-rho)*tau0 + sum(C/L_a) & no double deposit on {0,1}
    cfg_as = RunConfig(
        instance_id=inst.id,
        algorithm="as",
        seed=11,
        ants=2,
        iterations=1,
        rho=rho,
        tau0=tau0,
        deposit_constant=dep_c,
        telemetry_mode="teaching",
    )
    res_as, ev_as = run_aco(inst, cfg_as)
    assert res_as.status == "feasible"
    tau_mat = np.array(res_as.final_pheromone_matrix, dtype=np.float64)
    assert np.allclose(tau_mat, tau_mat.T, atol=1e-12)
    assert np.all(np.diag(tau_mat) == 0.0)

    ant_fin = [e for e in ev_as if e.event_type == "ant_finished" and e.payload["feasible"]]
    assert len(ant_fin) == 2

    # Independently recompute expected AS pheromone matrix
    expected_tau = np.full((4, 4), (1.0 - rho) * tau0, dtype=np.float64)
    np.fill_diagonal(expected_tau, 0.0)
    for af in ant_fin:
        l_a = af.payload["cost"]
        edges_a = extract_unique_undirected_edges(af.payload["routes"])
        # Confirm {0, 1} appears at most once even though customer 1 is a singleton route 0->1->0
        assert edges_a.count((0, 1)) == 1
        for u, v in edges_a:
            expected_tau[u, v] += dep_c / l_a
            expected_tau[v, u] += dep_c / l_a
    assert np.allclose(tau_mat, expected_tau, atol=1e-12)
    # Also verify no online local decay happened during AS construction
    edge_sel = [e for e in ev_as if e.event_type == "edge_selected"]
    assert all(math.isclose(e.payload["tau_before"], tau0) and math.isclose(e.payload["tau_after"], tau0) for e in edge_sel)

    # 2. Canonical ACS: q0=1.0 deterministic greedy; 2 iterations to observe online local decay on non-tau0 edges
    xi = 0.1
    cfg_acs = RunConfig(
        instance_id=inst.id,
        algorithm="acs",
        seed=11,
        ants=2,
        iterations=2,
        rho=rho,
        q0=1.0,
        xi=xi,
        tau0=tau0,
        telemetry_mode="teaching",
    )
    res_acs, ev_acs = run_aco(inst, cfg_acs)
    assert res_acs.status == "feasible"
    assert res_acs.config.alpha == 1.0
    tau_acs = np.array(res_acs.final_pheromone_matrix, dtype=np.float64)
    assert np.allclose(tau_acs, tau_acs.T, atol=1e-12)

    # Check iteration 2 ant 0 edge_selected: traversed edges that were reinforced in iter 1 (> tau0)
    # must strictly decay immediately via (1 - xi) * tau_before + xi * tau0!
    iter2_edges = [
        e for e in ev_acs if e.event_type == "edge_selected" and e.iteration == 2 and e.ant_id == 0
    ]
    assert len(iter2_edges) > 0
    for es in iter2_edges:
        tb = es.payload["tau_before"]
        ta = es.payload["tau_after"]
        assert math.isclose(ta, (1.0 - xi) * tb + xi * tau0, rel_tol=0.0, abs_tol=1e-12)

    # Non-best edges (unused in best tour) must stay at tau0 (NOT globally evaporated in ACS!)
    best_edges = set(extract_unique_undirected_edges([r.stops for r in res_acs.best_solution.routes]))  # type: ignore[union-attr]
    for u in range(4):
        for v in range(u + 1, 4):
            if (u, v) not in best_edges:
                assert math.isclose(tau_acs[u, v], tau0, abs_tol=1e-12)


def test_hybrid_aco_monotonic_best_and_local_search_events() -> None:
    inst = make_tiny_clustered_instance()
    _, opt_sol, _ = solve_exact_dp(inst)
    assert opt_sol is not None

    cfg = RunConfig(
        instance_id=inst.id,
        algorithm="hybrid_aco",
        seed=42,
        ants=8,
        iterations=12,
        local_search="2opt_relocate_swap",
        telemetry_mode="teaching",
    )
    res, events = solve_instance(inst, cfg)
    assert res.status == "feasible"
    assert res.validation.valid is True
    assert res.best_solution is not None
    assert res.best_solution.cost >= opt_sol.cost - 1e-9
    # Non-increasing best_cost across iterations
    best_hist = [h.best_cost for h in res.history if h.best_cost is not None]
    assert all(best_hist[i] <= best_hist[i - 1] + 1e-12 for i in range(1, len(best_hist)))
    # Normalized entropy in [0, 1]
    assert all(0.0 <= h.normalized_entropy <= 1.0 for h in res.history)


def test_edge_cases_zero_dist_single_empty_infeasible_and_cancel() -> None:
    # 1. Zero distance coincident points + all coincident at depot
    z_inst = make_zero_distance_instance()
    for algo in ("nearest_neighbor", "clarke_wright", "as", "acs", "hybrid_aco", "exact_dp"):
        cfg = RunConfig(instance_id=z_inst.id, algorithm=algo, ants=4, iterations=4)  # type: ignore[arg-type]
        res, _ = solve_instance(z_inst, cfg)
        assert res.status == "feasible"
        assert res.validation.valid is True

    all_zero = Instance.from_raw(
        instance_id="all-zero",
        name="All Zero",
        raw_nodes=[
            {"original_id": 0, "x": 0.0, "y": 0.0, "demand": 0},
            {"original_id": 1, "x": 0.0, "y": 0.0, "demand": 5},
            {"original_id": 2, "x": 0.0, "y": 0.0, "demand": 5},
        ],
        depot_id=0,
        capacity=10.0,
    )
    for algo in ("as", "acs", "hybrid_aco"):
        res, _ = solve_instance(
            all_zero, RunConfig(instance_id=all_zero.id, algorithm=algo, ants=4, iterations=3)  # type: ignore[arg-type]
        )
        assert res.status == "feasible"
        assert res.best_solution is not None and res.best_solution.cost == 0.0

    # 2. Empty & single customer across all 6 algorithms
    for inst in (make_empty_instance(), make_single_customer_instance()):
        for algo in ("nearest_neighbor", "clarke_wright", "as", "acs", "hybrid_aco", "exact_dp"):
            cfg = RunConfig(instance_id=inst.id, algorithm=algo, ants=4, iterations=3)  # type: ignore[arg-type]
            res, _ = solve_instance(inst, cfg)
            assert res.status == "feasible"
            assert res.validation.valid is True

    # 3. Infeasible demand -> proven_infeasible
    inf_dem = make_infeasible_demand_instance()
    for algo in ("nearest_neighbor", "clarke_wright", "as", "acs", "hybrid_aco", "exact_dp"):
        res, _ = solve_instance(
            inf_dem, RunConfig(instance_id=inf_dem.id, algorithm=algo, ants=4, iterations=3)  # type: ignore[arg-type]
        )
        assert res.status == "proven_infeasible"
        assert res.best_solution is None

    # 4. Fixed-fleet packing failure -> no_feasible_found for ACO & baselines
    pack_fail = make_fixed_fleet_packing_infeasible_instance()
    for algo in ("nearest_neighbor", "clarke_wright", "as", "acs", "hybrid_aco"):
        res, _ = solve_instance(
            pack_fail, RunConfig(instance_id=pack_fail.id, algorithm=algo, ants=4, iterations=3)  # type: ignore[arg-type]
        )
        assert res.status == "no_feasible_found"
        assert res.best_solution is None

    # 5. Mid-run cancellation + monotonic timestamps
    clust = make_tiny_clustered_instance()
    cancel_ev = threading.Event()
    seen_events: list[TraceEvent] = []

    def _sink(ev: TraceEvent) -> None:
        seen_events.append(ev)
        if len(seen_events) >= 15:
            cancel_ev.set()

    res_canc, ev_canc = solve_instance(
        clust,
        RunConfig(
            instance_id=clust.id,
            algorithm="acs",
            seed=42,
            ants=10,
            iterations=50,
            telemetry_mode="teaching",
        ),
        trace_sink=_sink,
        cancel_flag=cancel_ev,
    )
    assert res_canc.status == "cancelled"
    assert ev_canc[-1].event_type == "cancelled"
    ts_list = [e.monotonic_ts_ms for e in ev_canc]
    assert all(ts_list[i] >= ts_list[i - 1] for i in range(1, len(ts_list)))
    seqs = [e.seq for e in ev_canc]
    assert seqs == list(range(1, len(ev_canc) + 1))


def test_event_derived_solution_matches_final_solution() -> None:
    inst = make_worked_example_instance()
    for algo in ("as", "acs", "hybrid_aco"):
        cfg = RunConfig(
            instance_id=inst.id,
            algorithm=algo,  # type: ignore[arg-type]
            seed=9,
            ants=6,
            iterations=8,
            telemetry_mode="teaching",
        )
        res, events = solve_instance(inst, cfg)
        assert res.status == "feasible" and res.best_solution is not None

        best_events = [e for e in events if e.event_type == "best_updated"]
        assert len(best_events) >= 1
        last_best = best_events[-1]
        final_routes = [r.stops for r in res.best_solution.routes]
        assert last_best.payload["routes"] == final_routes
        assert math.isclose(last_best.payload["cost"], res.best_solution.cost, abs_tol=1e-9)

        # Also cross-check winning (iteration, ant_id) ant_finished / route reconstruction
        win_it, win_ant = last_best.iteration, last_best.ant_id
        ant_fin = [
            e
            for e in events
            if e.event_type == "ant_finished" and e.iteration == win_it and e.ant_id == win_ant
        ]
        assert len(ant_fin) == 1
        assert ant_fin[0].payload["routes"] == final_routes

        if algo in ("as", "acs"):
            # Reconstruct raw routes directly from edge_selected events of winning ant!
            edge_evs = [
                e
                for e in events
                if e.event_type == "edge_selected" and e.iteration == win_it and e.ant_id == win_ant
            ]
            rebuilt: list[list[int]] = []
            cur_r: list[int] = []
            for ee in edge_evs:
                if ee.payload["from_node"] == 0 and cur_r:
                    rebuilt.append(cur_r)
                    cur_r = []
                cur_r.append(ee.payload["to_node"])
            if cur_r:
                rebuilt.append(cur_r)
            assert rebuilt == final_routes
            rep, sol = validate_solution(inst, rebuilt)
            assert rep.valid and sol is not None
            assert math.isclose(sol.cost, res.best_solution.cost, abs_tol=1e-9)


def test_randomized_property_invariants_across_all_solvers() -> None:
    rng = np.random.default_rng(2026)
    for trial in range(10):
        n = int(rng.integers(4, 8))
        raw = [{"original_id": 1, "x": 0.0, "y": 0.0, "demand": 0}]
        for i in range(1, n + 1):
            raw.append(
                {
                    "original_id": i + 1,
                    "x": float(rng.integers(-15, 16)),
                    "y": float(rng.integers(-15, 16)),
                    "demand": int(rng.integers(1, 6)),
                }
            )
        inst = Instance.from_raw(
            instance_id=f"prop-{trial}",
            name=f"Prop {trial}",
            raw_nodes=raw,
            depot_id=1,
            capacity=10.0,
        )
        _, opt_sol, opt_status = solve_exact_dp(inst)
        assert opt_status == "feasible" and opt_sol is not None

        for algo in ("nearest_neighbor", "clarke_wright", "as", "acs", "hybrid_aco"):
            cfg = RunConfig(
                instance_id=inst.id,
                algorithm=algo,  # type: ignore[arg-type]
                seed=trial + 100,
                ants=6,
                iterations=6,
                telemetry_mode="benchmark",
            )
            res, _ = solve_instance(inst, cfg)
            assert res.status == "feasible"
            assert res.best_solution is not None
            rep, _ = validate_solution(
                inst,
                [r.stops for r in res.best_solution.routes],
                dist_matrix=compute_cost_matrix(inst),
                claimed_cost=res.best_solution.cost,
            )
            assert rep.valid
            assert res.best_solution.cost >= opt_sol.cost - 1e-9

    # Entropy helper sanity: uniform -> 1.0, concentrated -> < 1.0
    uniform = np.ones((5, 5), dtype=np.float64)
    np.fill_diagonal(uniform, 0.0)
    assert math.isclose(compute_normalized_pheromone_entropy(uniform), 1.0, abs_tol=1e-12)
    peaked = np.full((5, 5), 1e-4, dtype=np.float64)
    peaked[0, 1] = peaked[1, 0] = 10.0
    np.fill_diagonal(peaked, 0.0)
    assert compute_normalized_pheromone_entropy(peaked) < 0.3


def test_telemetry_modes_budgets_bounds_and_invalid_config_dispatch() -> None:
    inst = make_tiny_clustered_instance()

    # Teaching vs Benchmark event count & detail_downsampled flag
    _, ev_teach = solve_instance(
        inst,
        RunConfig(instance_id=inst.id, algorithm="acs", seed=5, ants=4, iterations=5, telemetry_mode="teaching"),
    )
    _, ev_bench = solve_instance(
        inst,
        RunConfig(instance_id=inst.id, algorithm="acs", seed=5, ants=4, iterations=5, telemetry_mode="benchmark"),
    )
    assert ev_teach[0].payload["detail_downsampled"] is False
    assert ev_bench[0].payload["detail_downsampled"] is True
    assert len(ev_bench) < len(ev_teach)
    assert all(e.event_type != "candidates_scored" for e in ev_bench)

    # Time budget stopping + reproducibility level labeling
    res_tb, _ = solve_instance(
        inst,
        RunConfig(
            instance_id=inst.id,
            algorithm="acs",
            seed=5,
            ants=10,
            iterations=1000,
            time_budget_sec=0.1,
            telemetry_mode="benchmark",
        ),
    )
    assert res_tb.status == "feasible"
    assert res_tb.metrics.reproducibility_level == "seeded_with_wall_clock_budget"
    assert len(res_tb.history) < 1000

    # Hybrid ACO with AS variant & generalized alpha
    res_hyb_as, _ = solve_instance(
        inst,
        RunConfig(
            instance_id=inst.id,
            algorithm="hybrid_aco",
            aco_variant="as",
            alpha=1.5,
            local_search="2opt",
            ants=4,
            iterations=4,
        ),
    )
    assert res_hyb_as.status == "feasible"
    assert res_hyb_as.metrics.effective_alpha == 1.5

    # Mismatched instance_id returns invalid_input
    res_bad, _ = solve_instance(
        inst,
        RunConfig(instance_id="wrong-id", algorithm="acs", ants=2, iterations=2),
    )
    assert res_bad.status == "invalid_input"

    # Exact oracle size guard (n > 12 -> invalid_input)
    big_nodes = [{"original_id": 0, "x": 0.0, "y": 0.0, "demand": 0}] + [
        {"original_id": i, "x": float(i), "y": 0.0, "demand": 1} for i in range(1, 14)
    ]
    big_inst = Instance.from_raw(
        instance_id="too-big-exact", name="Too Big", raw_nodes=big_nodes, depot_id=0, capacity=10.0
    )
    res_exact_big, _ = solve_instance(
        big_inst, RunConfig(instance_id=big_inst.id, algorithm="exact_dp")
    )
    assert res_exact_big.status == "invalid_input"


def test_hybrid_deadline_vs_external_cancel_status() -> None:
    from experiments.common import load_instance

    inst_b31 = load_instance("B-n31-k5")
    res_budget, events_budget = solve_instance(
        inst_b31,
        RunConfig(
            instance_id="B-n31-k5",
            algorithm="hybrid_aco",
            seed=42,
            ants=16,
            iterations=200,
            local_search="2opt_relocate_swap",
            time_budget_sec=0.15,
            telemetry_mode="benchmark",
        ),
    )
    # Time budget expiration must NEVER masquerade as user cancellation
    assert res_budget.status != "cancelled"
    if res_budget.best_solution is not None:
        assert res_budget.status == "feasible"
        assert res_budget.validation.valid is True
        assert events_budget[-1].event_type == "run_finished"
    else:
        assert res_budget.status == "no_feasible_found"

    # Explicit external cancel_flag still returns cancelled cleanly
    cancel_flag = threading.Event()
    cancel_flag.set()
    res_canc, _ = solve_instance(
        inst_b31,
        RunConfig(instance_id="B-n31-k5", algorithm="hybrid_aco", ants=4, iterations=10),
        cancel_flag=cancel_flag,
    )
    assert res_canc.status == "cancelled"


def test_mmas_bounds_clamping_and_hybrid_elite_2opt_star() -> None:
    inst = make_tiny_clustered_instance()
    cfg = RunConfig(
        instance_id=inst.id,
        algorithm="mmas",
        seed=17,
        ants=8,
        iterations=12,
        rho=0.2,
        tau_min=1e-4,
        tau_max=0.05,
        telemetry_mode="teaching",
    )
    res, events = solve_instance(inst, cfg)
    assert res.status == "feasible"
    assert res.validation.valid is True
    assert res.final_pheromone_matrix is not None
    n = inst.n_customers
    for i in range(n + 1):
        for j in range(n + 1):
            v = res.final_pheromone_matrix[i][j]
            if i == j:
                assert v == 0.0
            else:
                assert 1e-4 - 1e-12 <= v <= 0.05 + 1e-12
    assert any(
        ev.event_type == "pheromone_delta" and str(ev.payload.get("update_type", "")).startswith("mmas_")
        for ev in events
    )

    hyb_cfg = RunConfig(
        instance_id=inst.id,
        algorithm="hybrid_aco",
        aco_variant="mmas",
        local_search="2opt_relocate_swap_star",
        ls_top_k=3,
        seed=17,
        ants=8,
        iterations=8,
        telemetry_mode="teaching",
    )
    res_h, _ = solve_instance(inst, hyb_cfg)
    assert res_h.status == "feasible"
    assert res_h.best_solution is not None and res_h.best_solution.cost >= 59.0


def test_mmas_teaching_trace_reconstructs_bounds_deposits_and_restarts() -> None:
    """Check every teaching checkpoint independently, including unvisited edges."""
    inst = make_tiny_clustered_instance()
    cfg = RunConfig(
        instance_id=inst.id, algorithm="mmas", seed=17, ants=2,
        iterations=9, rho=0.2, telemetry_mode="teaching",
        tau0=1.0, tau_min=1e-4, tau_max=0.05,
        stagnation_restart_limit=1,
    )
    result, events = solve_instance(inst, cfg)
    start = events[0].payload
    assert start["tau_min"] == cfg.tau_min
    assert start["tau_max"] == cfg.tau_max
    assert start["tau0"] == result.metrics.tau0 == cfg.tau_max
    mat = np.full((inst.n_customers + 1,) * 2, start["tau0"])
    np.fill_diagonal(mat, 0.0)
    restarts = 0
    for event in events:
        payload = event.payload
        if event.event_type == "pheromone_delta":
            low, high = payload["tau_min"], payload["tau_max"]
            if "reset_tau" in payload:
                mat.fill(payload["reset_tau"])
                restarts += 1
            else:
                mat *= 1.0 - payload["rho"]
            np.clip(mat, low, high, out=mat)
            np.fill_diagonal(mat, 0.0)
            for edge in payload["edges"]:
                mat[edge["u"], edge["v"]] = edge["tau_after"]
                mat[edge["v"], edge["u"]] = edge["tau_after"]
        elif event.event_type == "candidates_scored":
            for candidate in payload["candidates"]:
                assert math.isclose(
                    mat[payload["current_node"], candidate["node"]],
                    candidate["tau"], abs_tol=1e-12,
                )
        elif event.event_type == "pheromone_snapshot":
            np.testing.assert_allclose(mat, payload["matrix"], atol=1e-12, rtol=0)
    assert restarts > 0
    np.testing.assert_allclose(mat, result.final_pheromone_matrix, atol=1e-12, rtol=0)
