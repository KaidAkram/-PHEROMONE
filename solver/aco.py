from __future__ import annotations

import math
import time
import uuid
from typing import Any, Callable, Sequence

import numpy as np

from solver.baselines import clarke_wright_savings, nearest_feasible_neighbor
from solver.distances import compute_cost_matrix, compute_eta_matrix
from solver.local_search import apply_local_search, compute_routes_cost
from solver.schemas import (
    EdgePheromone,
    EventType,
    Instance,
    IterationStats,
    RunConfig,
    RunMetrics,
    RunResult,
    Solution,
    TraceEvent,
    ValidationReport,
)
from solver.validator import check_necessary_feasibility, validate_solution


def _is_cancelled(cancel_flag: Any) -> bool:
    if cancel_flag is None:
        return False
    if callable(cancel_flag):
        return bool(cancel_flag())
    return bool(cancel_flag.is_set())


def extract_unique_undirected_edges(routes: Sequence[Sequence[int]]) -> list[tuple[int, int]]:
    """Return sorted list of unique canonical undirected edges (u < v) traversed by routes."""
    edges: set[tuple[int, int]] = set()
    for route in routes:
        if not route:
            continue
        prev = 0
        for node in route:
            u, v = (prev, node) if prev < node else (node, prev)
            edges.add((u, v))
            prev = node
        u, v = (prev, 0) if prev < 0 else (0, prev)
        edges.add((u, v))
    return sorted(edges)


def compute_normalized_pheromone_entropy(tau: np.ndarray) -> float:
    """Compute normalized Shannon entropy H / ln(M) over upper-triangular off-diagonal trails.

    Equals 1.0 when trails are completely uniform and approaches 0.0 as trails concentrate.
    """
    n_tot = tau.shape[0]
    if n_tot <= 2:
        return 0.0
    tri_idx = np.triu_indices(n_tot, k=1)
    weights = tau[tri_idx]
    m = weights.size
    if m <= 1:
        return 0.0
    total = float(np.sum(weights))
    if not math.isfinite(total) or total <= 0.0:
        return 0.0
    probs = weights / total
    pos = probs[probs > 0.0]
    if pos.size <= 1:
        return 0.0
    h = float(-np.sum(pos * np.log(pos)))
    h_max = math.log(m)
    if h_max <= 0.0:
        return 0.0
    return float(min(1.0, max(0.0, h / h_max)))


def compute_candidate_probabilities(
    tau_row: np.ndarray,
    eta_row: np.ndarray,
    candidates: Sequence[int],
    alpha: float,
    beta: float,
) -> tuple[np.ndarray, np.ndarray, bool]:
    """Compute log-space stabilized transition probabilities over `candidates`.

    Returns (probs, raw_exp_scores, used_uniform_fallback).
    Guarantees finite probabilities summing to 1.0 over `candidates`.
    """
    k = len(candidates)
    if k == 0:
        return np.empty(0, dtype=np.float64), np.empty(0, dtype=np.float64), False
    if k == 1:
        t0 = max(float(tau_row[candidates[0]]), 1e-300)
        e0 = max(float(eta_row[candidates[0]]), 1e-300)
        log_w = alpha * math.log(t0) + beta * math.log(e0)
        score = math.exp(min(max(log_w, -700.0), 700.0)) if math.isfinite(log_w) else 1.0
        return np.array([1.0], dtype=np.float64), np.array([score], dtype=np.float64), False

    idx = np.asarray(candidates, dtype=np.int64)
    taus = np.maximum(tau_row[idx], 1e-300)
    etas = np.maximum(eta_row[idx], 1e-300)

    log_w = np.zeros(k, dtype=np.float64)
    if alpha != 0.0:
        log_w += alpha * np.log(taus)
    if beta != 0.0:
        log_w += beta * np.log(etas)

    if not np.all(np.isfinite(log_w)):
        uniform = np.full(k, 1.0 / k, dtype=np.float64)
        return uniform, np.ones(k, dtype=np.float64), True

    max_lw = float(np.max(log_w))
    shifted = np.exp(log_w - max_lw)
    denom = float(np.sum(shifted))
    if not math.isfinite(denom) or denom <= 0.0:
        uniform = np.full(k, 1.0 / k, dtype=np.float64)
        return uniform, np.ones(k, dtype=np.float64), True

    probs = shifted / denom
    # Exact normalization guard against IEEE drift
    probs = probs / float(np.sum(probs))

    # For inspection/telemetry display, also provide bounded positive score values
    clipped_lw = np.clip(log_w, -700.0, 700.0)
    raw_scores = np.exp(clipped_lw)
    return probs, raw_scores, False


def _roulette_pick(
    candidates: Sequence[int], probs: np.ndarray, rng: np.random.Generator
) -> tuple[int, float]:
    u = float(rng.random())
    cdf = 0.0
    for j, p in zip(candidates, probs):
        cdf += float(p)
        if u < cdf:
            return j, u
    return candidates[-1], u


def _top_pheromone_edges(tau: np.ndarray, k: int = 30) -> list[EdgePheromone]:
    n_tot = tau.shape[0]
    if n_tot <= 1:
        return []
    pairs: list[EdgePheromone] = []
    for u in range(n_tot):
        for v in range(u + 1, n_tot):
            pairs.append(EdgePheromone(u=u, v=v, tau=float(tau[u, v])))
    pairs.sort(key=lambda e: (-e.tau, e.u, e.v))
    return pairs[:k]


def _estimate_initial_tour_length(instance: Instance, dist: np.ndarray) -> tuple[float, str]:
    n = instance.n_customers
    if n == 0:
        return 1.0, "empty"
    nn_routes, _ = nearest_feasible_neighbor(instance, dist, allow_seed_restarts=True)
    if nn_routes is not None:
        length = compute_routes_cost(nn_routes, dist)
        return max(length, 1.0), "nearest_neighbor"
    cw_routes, _ = clarke_wright_savings(instance, dist, continue_for_fleet=True)
    if cw_routes is not None:
        length = compute_routes_cost(cw_routes, dist)
        return max(length, 1.0), "clarke_wright"
    # Fallback upper bound: round-trip star tour
    star = float(2.0 * np.sum(dist[0, 1:]))
    return max(star, 1.0), "star_fallback"


def _compute_mmas_bounds(
    best_len: float,
    rho: float,
    n_customers: int,
    p_best: float,
) -> tuple[float, float]:
    """Compute canonical MAX-MIN Ant System trail bounds (Stützle & Hoos, 2000)."""
    rho_eff = max(rho, 0.02)
    tau_max = 1.0 / (rho_eff * max(best_len, 1e-6))
    n_eff = max(2, n_customers)
    root_p = math.pow(min(max(p_best, 1e-6), 0.99), 1.0 / n_eff)
    avg = max(2.0, n_eff / 2.0)
    denom = max(1e-9, (avg - 1.0) * root_p)
    tau_min = tau_max * (1.0 - root_p) / denom
    tau_min = min(tau_max, max(1e-12, tau_min))
    return float(tau_min), float(tau_max)


def run_aco(
    instance: Instance,
    config: RunConfig,
    *,
    run_id: str | None = None,
    trace_sink: Callable[[TraceEvent], None] | None = None,
    cancel_flag: Any = None,
) -> tuple[RunResult, list[TraceEvent]]:
    """Execute Canonical AS, Canonical ACS, Canonical MMAS, or Hybrid ACO+LS on a CVRP Instance."""
    rid = run_id or str(uuid.uuid4())
    t_start = time.perf_counter()
    last_ts_ms = 0.0
    seq_counter = 0
    events: list[TraceEvent] = []

    def emit(
        event_type: EventType,
        iteration: int,
        ant_id: int | None = None,
        payload: dict[str, Any] | None = None,
    ) -> TraceEvent:
        nonlocal last_ts_ms, seq_counter
        seq_counter += 1
        now_ms = (time.perf_counter() - t_start) * 1000.0
        if now_ms < last_ts_ms:
            now_ms = last_ts_ms
        last_ts_ms = now_ms
        ev = TraceEvent(
            run_id=rid,
            seq=seq_counter,
            seed=config.seed,
            iteration=iteration,
            ant_id=ant_id,
            event_type=event_type,
            monotonic_ts_ms=now_ms,
            payload=payload or {},
        )
        events.append(ev)
        if trace_sink is not None:
            trace_sink(ev)
        return ev

    # Determine algorithmic mode cleanly without mixing AS, ACS, and MMAS formulas
    if config.algorithm == "as":
        aco_mode = "as"
        use_local_search = False
    elif config.algorithm == "acs":
        aco_mode = "acs"
        use_local_search = False
    elif config.algorithm == "mmas":
        aco_mode = "mmas"
        use_local_search = False
    elif config.algorithm == "hybrid_aco":
        aco_mode = config.aco_variant
        use_local_search = config.local_search != "none"
    else:
        raise ValueError(f"run_aco called with unsupported algorithm {config.algorithm!r}")

    effective_alpha = (
        1.0
        if (aco_mode == "acs" and not config.allow_generalized_alpha)
        else float(config.alpha)
    )
    reproducibility_level = (
        "seeded_with_wall_clock_budget"
        if config.time_budget_sec is not None
        else "exact_deterministic_seeded"
    )

    n = instance.n_customers
    dist = compute_cost_matrix(instance)
    eta = compute_eta_matrix(dist, epsilon=config.epsilon)
    demands = instance.demands_array()
    capacity = float(instance.capacity)
    policy = instance.fleet_policy
    max_vehicles = (
        policy.max_vehicles
        if policy.mode in ("fixed_max", "min_fleet_check") and policy.max_vehicles is not None
        else None
    )

    # Necessary feasibility pre-check
    infeas_reasons = check_necessary_feasibility(instance)
    if infeas_reasons:
        elapsed_ms = (time.perf_counter() - t_start) * 1000.0
        emit(
            "run_started",
            iteration=0,
            payload={"algorithm": config.algorithm, "aco_mode": aco_mode, "n_customers": n},
        )
        emit("run_failed", iteration=0, payload={"status": "proven_infeasible", "reasons": infeas_reasons})
        report = ValidationReport(
            valid=False,
            errors=infeas_reasons,
            recomputed_cost=None,
            customer_coverage_ok=False,
            capacity_ok=False,
            fleet_ok=False,
        )
        result = RunResult(
            run_id=rid,
            status="proven_infeasible",
            instance_id=instance.id,
            config=config,
            validation=report,
            best_solution=None,
            metrics=RunMetrics(
                tau0=None,
                effective_alpha=effective_alpha,
                elapsed_ms=elapsed_ms,
                reproducibility_level=reproducibility_level,
            ),
            error_message="; ".join(infeas_reasons),
        )
        return result, events

    # Empty customer edge case
    if n == 0:
        report, sol = validate_solution(instance, [], dist_matrix=dist)
        assert report.valid and sol is not None
        emit("run_started", iteration=0, payload={"algorithm": config.algorithm, "n_customers": 0})
        emit("best_updated", iteration=0, payload={"cost": 0.0, "vehicle_count": 0, "routes": []})
        elapsed_ms = (time.perf_counter() - t_start) * 1000.0
        emit("run_finished", iteration=0, payload={"status": "feasible", "cost": 0.0})
        result = RunResult(
            run_id=rid,
            status="feasible",
            instance_id=instance.id,
            config=config,
            validation=report,
            best_solution=sol,
            metrics=RunMetrics(
                tau0=1.0,
                effective_alpha=effective_alpha,
                evaluations=1,
                feasible_constructions=1,
                elapsed_ms=elapsed_ms,
                time_to_first_feasible_ms=elapsed_ms,
                time_to_best_ms=elapsed_ms,
                reproducibility_level=reproducibility_level,
            ),
        )
        return result, events

    # Initial trail strength tau0 & deposit constant
    l_init, init_source = _estimate_initial_tour_length(instance, dist)
    mmas_dyn_min, mmas_dyn_max = _compute_mmas_bounds(
        l_init, config.rho, n, config.mmas_p_best
    )
    initial_tau_min = config.tau_min
    initial_tau_max = config.tau_max
    if aco_mode == "mmas":
        initial_tau_min = config.tau_min if config.tau_min is not None else mmas_dyn_min
        initial_tau_max = config.tau_max if config.tau_max is not None else mmas_dyn_max
        initial_tau_min = min(initial_tau_min, initial_tau_max)
    if config.tau0 is not None:
        tau0 = float(config.tau0)
    elif aco_mode == "mmas":
        tau0 = float(config.tau_max) if config.tau_max is not None else mmas_dyn_max
    else:
        tau0 = float(1.0 / (max(n, 1) * l_init))
    if aco_mode == "mmas":
        # Report the actual initialized trail, including explicit overrides.
        tau0 = min(max(tau0, initial_tau_min), initial_tau_max)
    deposit_constant = (
        float(config.deposit_constant)
        if config.deposit_constant is not None
        else 1.0
    )

    tau = np.full((n + 1, n + 1), tau0, dtype=np.float64)
    np.fill_diagonal(tau, 0.0)

    # Precompute nearest-customer candidate lists for each node 0..n
    candidate_lists: list[list[int]] = []
    if config.candidate_list_size is not None:
        k_cl = min(config.candidate_list_size, n)
        for i in range(n + 1):
            neighbors = [j for j in range(1, n + 1) if j != i]
            neighbors.sort(key=lambda j: (float(dist[i, j]), j))
            candidate_lists.append(neighbors[:k_cl])

    is_teaching = config.telemetry_mode == "teaching"
    # Bound teaching event explosion only when caller runs teaching on very large instances
    teaching_soft_limit = 25000
    detail_downsampled = not is_teaching

    emit(
        "run_started",
        iteration=0,
        payload={
            "algorithm": config.algorithm,
            "aco_mode": aco_mode,
            "n_customers": n,
            "capacity": capacity,
            "fleet_policy": policy.model_dump(),
            "tau0": tau0,
            "init_tour_length": l_init,
            "init_source": init_source,
            "deposit_constant": deposit_constant if aco_mode == "as" else None,
            "effective_alpha": effective_alpha,
            "beta": config.beta,
            "rho": config.rho,
            "q0": config.q0 if aco_mode == "acs" else None,
            "xi": config.xi if aco_mode == "acs" else None,
            "tau_min": initial_tau_min,
            "tau_max": initial_tau_max,
            "pheromone_update_contract": "bounded_global_v1" if aco_mode == "mmas" else None,
            "local_search": config.local_search if use_local_search else "none",
            "local_search_deposits_pheromone": use_local_search,
            "detail_downsampled": detail_downsampled,
        },
    )

    # Deterministic SeedSequence root -> per-iteration child SeedSequences -> per-ant PCG64 RNGs
    root_ss = np.random.SeedSequence(config.seed)
    deadline = (
        t_start + config.time_budget_sec
        if config.time_budget_sec is not None
        else None
    )

    best_solution: Solution | None = None
    best_validation: ValidationReport | None = None
    best_routes: list[list[int]] | None = None
    evaluations = 0
    feasible_constructions = 0
    failed_constructions = 0
    time_to_first_feasible_ms: float | None = None
    time_to_best_ms: float | None = None
    stagnation_iters = 0
    cancelled = False
    budget_exhausted = False

    history: list[IterationStats] = []

    def _active_tau_bounds() -> tuple[float | None, float | None]:
        t_min = config.tau_min
        t_max = config.tau_max
        if aco_mode == "mmas":
            ref_len = best_solution.cost if best_solution is not None else l_init
            dyn_min, dyn_max = _compute_mmas_bounds(
                ref_len, config.rho, n, config.mmas_p_best
            )
            t_min = config.tau_min if config.tau_min is not None else dyn_min
            t_max = config.tau_max if config.tau_max is not None else dyn_max
            if t_min > t_max:
                t_min = t_max
        return t_min, t_max

    def _clip_tau_if_configured(mat: np.ndarray) -> None:
        # Underflow numerical guard; canonical AS/ACS stay uncapped unless tau_min/max set
        np.maximum(mat, 1e-300, out=mat)
        t_min, t_max = _active_tau_bounds()
        if t_min is not None:
            np.maximum(mat, t_min, out=mat)
        if t_max is not None:
            np.minimum(mat, t_max, out=mat)
        np.fill_diagonal(mat, 0.0)

    if aco_mode == "mmas":
        _clip_tau_if_configured(tau)

    for iteration in range(1, config.iterations + 1):
        if _is_cancelled(cancel_flag):
            cancelled = True
            break
        if deadline is not None and time.perf_counter() >= deadline:
            budget_exhausted = True
            break

        iter_ss = root_ss.spawn(1)[0]
        ant_seeds = iter_ss.spawn(config.ants)

        iter_feasible: list[tuple[int, list[list[int]], Solution]] = []
        iter_failed = 0
        iter_best_cost: float | None = None
        iter_improved_global = False
        iter_edge_set: set[tuple[int, int]] = set()

        emit_step_details = is_teaching and len(events) < teaching_soft_limit

        for ant_id in range(config.ants):
            if _is_cancelled(cancel_flag):
                cancelled = True
                break
            if deadline is not None and time.perf_counter() >= deadline:
                budget_exhausted = True
                break

            rng = np.random.Generator(np.random.PCG64(ant_seeds[ant_id]))
            if emit_step_details:
                emit("ant_started", iteration=iteration, ant_id=ant_id, payload={"vehicle_index": 0})

            unvisited = set(range(1, n + 1))
            routes: list[list[int]] = []
            cur_route: list[int] = []
            cur_node = 0
            cur_load = 0.0
            construct_failed_reason: str | None = None

            while unvisited:
                if _is_cancelled(cancel_flag):
                    cancelled = True
                    break
                if deadline is not None and time.perf_counter() >= deadline:
                    budget_exhausted = True
                    break

                feasible_all = [
                    j for j in sorted(unvisited) if cur_load + demands[j] <= capacity + 1e-9
                ]

                if not feasible_all:
                    # Must return to depot and close current route
                    if not cur_route:
                        construct_failed_reason = "No customer fits in empty vehicle"
                        break
                    routes.append(cur_route)
                    if aco_mode == "acs":
                        tau_b = float(tau[cur_node, 0])
                        new_t = (1.0 - config.xi) * tau_b + config.xi * tau0
                        if config.tau_min is not None:
                            new_t = max(new_t, config.tau_min)
                        if config.tau_max is not None:
                            new_t = min(new_t, config.tau_max)
                        new_t = max(new_t, 1e-300)
                        tau[cur_node, 0] = new_t
                        tau[0, cur_node] = new_t

                    if emit_step_details:
                        emit(
                            "route_closed",
                            iteration=iteration,
                            ant_id=ant_id,
                            payload={
                                "vehicle_index": len(routes) - 1,
                                "stops": list(cur_route),
                                "load": float(cur_load),
                                "distance": compute_routes_cost([cur_route], dist),
                            },
                        )

                    if max_vehicles is not None and len(routes) >= max_vehicles:
                        construct_failed_reason = (
                            f"Fixed fleet exhausted (max_vehicles={max_vehicles}, remaining={len(unvisited)})"
                        )
                        break

                    cur_node = 0
                    cur_load = 0.0
                    cur_route = []
                    feasible_all = [
                        j for j in sorted(unvisited) if demands[j] <= capacity + 1e-9
                    ]
                    if not feasible_all:
                        construct_failed_reason = "Remaining customer exceeds vehicle capacity"
                        break

                # Candidate list restriction with guaranteed fallback to full feasible_all
                used_cl = False
                if config.candidate_list_size is not None:
                    cl_feasible = [j for j in candidate_lists[cur_node] if j in feasible_all]
                    if cl_feasible:
                        active_candidates = cl_feasible
                        used_cl = True
                    else:
                        active_candidates = feasible_all
                else:
                    active_candidates = feasible_all

                probs, raw_scores, used_uniform = compute_candidate_probabilities(
                    tau[cur_node],
                    eta[cur_node],
                    active_candidates,
                    effective_alpha,
                    config.beta,
                )

                # Decision selection: ACS pseudo-random proportional rule vs AS roulette
                q_draw: float | None = None
                q0_used = False
                if aco_mode == "acs":
                    q_draw = float(rng.random())
                    if q_draw <= config.q0:
                        q0_used = True
                        # Canonical argmax of tau^alpha * eta^beta (tie-broken by smallest node index)
                        best_pos = int(np.argmax(probs))
                        chosen_node = active_candidates[best_pos]
                        rng_draw = q_draw
                    else:
                        chosen_node, rng_draw = _roulette_pick(active_candidates, probs, rng)
                else:
                    chosen_node, rng_draw = _roulette_pick(active_candidates, probs, rng)

                if emit_step_details:
                    active_set = set(active_candidates)
                    feasible_set = set(feasible_all)
                    prob_map = {j: float(p) for j, p in zip(active_candidates, probs)}
                    score_map = {j: float(s) for j, s in zip(active_candidates, raw_scores)}
                    cand_records = []
                    for j in range(1, n + 1):
                        if j == cur_node:
                            continue
                        if j in active_set:
                            reason = None
                            is_feas = True
                        elif j not in unvisited:
                            reason = "already_visited"
                            is_feas = False
                        elif j not in feasible_set:
                            reason = "exceeds_capacity"
                            is_feas = False
                        else:
                            reason = "outside_candidate_list"
                            is_feas = False
                        cand_records.append(
                            {
                                "node": j,
                                "demand": float(demands[j]),
                                "feasible": is_feas,
                                "mask_reason": reason,
                                "tau": float(tau[cur_node, j]),
                                "eta": float(eta[cur_node, j]),
                                "score": score_map.get(j, 0.0),
                                "prob": prob_map.get(j, 0.0),
                            }
                        )
                    emit(
                        "candidates_scored",
                        iteration=iteration,
                        ant_id=ant_id,
                        payload={
                            "vehicle_index": len(routes),
                            "current_node": cur_node,
                            "current_load": float(cur_load),
                            "capacity": capacity,
                            "remaining_capacity": float(capacity - cur_load),
                            "candidate_list_used": used_cl,
                            "candidates": cand_records,
                            "q0_used": q0_used,
                            "q_draw": q_draw,
                            "rng_draw": rng_draw,
                            "chosen_node": chosen_node,
                            "used_uniform_fallback": used_uniform,
                        },
                    )

                prev_node = cur_node
                tau_before = float(tau[prev_node, chosen_node])
                cur_route.append(chosen_node)
                cur_load += float(demands[chosen_node])
                unvisited.remove(chosen_node)
                cur_node = chosen_node

                # Canonical ACS online local trail update immediately visible to subsequent steps & ants
                if aco_mode == "acs":
                    new_t = (1.0 - config.xi) * tau_before + config.xi * tau0
                    if config.tau_min is not None:
                        new_t = max(new_t, config.tau_min)
                    if config.tau_max is not None:
                        new_t = min(new_t, config.tau_max)
                    new_t = max(new_t, 1e-300)
                    tau[prev_node, cur_node] = new_t
                    tau[cur_node, prev_node] = new_t

                if emit_step_details:
                    emit(
                        "edge_selected",
                        iteration=iteration,
                        ant_id=ant_id,
                        payload={
                            "vehicle_index": len(routes),
                            "from_node": prev_node,
                            "to_node": cur_node,
                            "distance": float(dist[prev_node, cur_node]),
                            "tau_before": tau_before,
                            "tau_after": float(tau[prev_node, cur_node]),
                        },
                    )

            if cancelled or budget_exhausted:
                break

            # Close final active route if construction didn't abort
            if construct_failed_reason is None and cur_route:
                routes.append(cur_route)
                if aco_mode == "acs":
                    tau_b = float(tau[cur_node, 0])
                    new_t = (1.0 - config.xi) * tau_b + config.xi * tau0
                    if config.tau_min is not None:
                        new_t = max(new_t, config.tau_min)
                    if config.tau_max is not None:
                        new_t = min(new_t, config.tau_max)
                    new_t = max(new_t, 1e-300)
                    tau[cur_node, 0] = new_t
                    tau[0, cur_node] = new_t
                if emit_step_details:
                    emit(
                        "route_closed",
                        iteration=iteration,
                        ant_id=ant_id,
                        payload={
                            "vehicle_index": len(routes) - 1,
                            "stops": list(cur_route),
                            "load": float(cur_load),
                            "distance": compute_routes_cost([cur_route], dist),
                        },
                    )

            if construct_failed_reason is not None or unvisited:
                iter_failed += 1
                failed_constructions += 1
                if emit_step_details:
                    emit(
                        "ant_finished",
                        iteration=iteration,
                        ant_id=ant_id,
                        payload={
                            "feasible": False,
                            "cost": None,
                            "vehicle_count": None,
                            "routes": None,
                            "reason": construct_failed_reason or "Incomplete coverage",
                        },
                    )
                continue

            # Validate raw constructed solution independently
            evaluations += 1
            val_report, ant_sol = validate_solution(instance, routes, dist_matrix=dist)
            if not val_report.valid or ant_sol is None:
                iter_failed += 1
                failed_constructions += 1
                if emit_step_details:
                    emit(
                        "ant_finished",
                        iteration=iteration,
                        ant_id=ant_id,
                        payload={
                            "feasible": False,
                            "cost": None,
                            "vehicle_count": None,
                            "routes": None,
                            "reason": "; ".join(val_report.errors),
                        },
                    )
                continue

            # Hybrid ACO local search: apply fast 2-opt or full configured neighborhood
            final_routes = [list(r.stops) for r in ant_sol.routes]
            final_sol = ant_sol
            final_val = val_report

            if use_local_search:
                per_ant_mode = "2opt" if (config.ls_top_k is not None and config.local_search != "2opt") else config.local_search
                ls_res = apply_local_search(
                    instance,
                    final_routes,
                    dist,
                    mode=per_ant_mode,  # type: ignore[arg-type]
                    cancel_flag=cancel_flag,
                    deadline=deadline,
                )
                if ls_res.cancelled:
                    cancelled = True
                if ls_res.timed_out:
                    budget_exhausted = True
                if ls_res.moves_accepted > 0:
                    evaluations += ls_res.moves_accepted
                    ls_val, ls_sol = validate_solution(instance, ls_res.routes, dist_matrix=dist)
                    if ls_val.valid and ls_sol is not None:
                        final_routes = ls_res.routes
                        final_sol = ls_sol
                        final_val = ls_val
                        if emit_step_details:
                            emit(
                                "local_search_applied",
                                iteration=iteration,
                                ant_id=ant_id,
                                payload={
                                    "mode": per_ant_mode,
                                    "phase": "per_ant",
                                    "before_cost": ls_res.before_cost,
                                    "after_cost": ls_res.after_cost,
                                    "improved": ls_res.improved,
                                    "moves_accepted": ls_res.moves_accepted,
                                    "routes": final_routes,
                                },
                            )

            feasible_constructions += 1
            now_ms = (time.perf_counter() - t_start) * 1000.0
            if time_to_first_feasible_ms is None:
                time_to_first_feasible_ms = now_ms

            iter_feasible.append((ant_id, final_routes, final_sol))
            for e in extract_unique_undirected_edges(final_routes):
                iter_edge_set.add(e)

            if iter_best_cost is None or final_sol.cost < iter_best_cost:
                iter_best_cost = final_sol.cost

            if best_solution is None or final_sol.cost < best_solution.cost - 1e-12:
                best_solution = final_sol
                best_validation = final_val
                best_routes = final_routes
                time_to_best_ms = now_ms
                iter_improved_global = True
                emit(
                    "best_updated",
                    iteration=iteration,
                    ant_id=ant_id,
                    payload={
                        "cost": final_sol.cost,
                        "vehicle_count": final_sol.vehicle_count,
                        "routes": final_routes,
                    },
                )

            if emit_step_details:
                emit(
                    "ant_finished",
                    iteration=iteration,
                    ant_id=ant_id,
                    payload={
                        "feasible": True,
                        "cost": final_sol.cost,
                        "vehicle_count": final_sol.vehicle_count,
                        "routes": final_routes,
                        "reason": None,
                    },
                )

            if cancelled or budget_exhausted:
                break

        # Elite cross-route refinement when ls_top_k restricts heavy LS to best ants
        if (
            not cancelled
            and not budget_exhausted
            and use_local_search
            and config.ls_top_k is not None
            and config.local_search != "2opt"
            and iter_feasible
        ):
            ranked = sorted(range(len(iter_feasible)), key=lambda idx: (iter_feasible[idx][2].cost, iter_feasible[idx][0]))
            for pos in ranked[: min(config.ls_top_k, len(ranked))]:
                e_ant, e_routes, e_sol = iter_feasible[pos]
                ls_res = apply_local_search(
                    instance,
                    e_routes,
                    dist,
                    mode=config.local_search,
                    cancel_flag=cancel_flag,
                    deadline=deadline,
                )
                if ls_res.cancelled:
                    cancelled = True
                if ls_res.timed_out:
                    budget_exhausted = True
                if ls_res.moves_accepted > 0:
                    evaluations += ls_res.moves_accepted
                    ls_val, ls_sol = validate_solution(instance, ls_res.routes, dist_matrix=dist)
                    if ls_val.valid and ls_sol is not None:
                        iter_feasible[pos] = (e_ant, ls_res.routes, ls_sol)
                        for edge in extract_unique_undirected_edges(ls_res.routes):
                            iter_edge_set.add(edge)
                        if iter_best_cost is None or ls_sol.cost < iter_best_cost:
                            iter_best_cost = ls_sol.cost
                        if emit_step_details:
                            emit(
                                "local_search_applied",
                                iteration=iteration,
                                ant_id=e_ant,
                                payload={
                                    "mode": config.local_search,
                                    "phase": "elite",
                                    "before_cost": ls_res.before_cost,
                                    "after_cost": ls_res.after_cost,
                                    "improved": ls_res.improved,
                                    "moves_accepted": ls_res.moves_accepted,
                                    "routes": ls_res.routes,
                                },
                            )
                        if best_solution is None or ls_sol.cost < best_solution.cost - 1e-12:
                            best_solution = ls_sol
                            best_validation = ls_val
                            best_routes = ls_res.routes
                            time_to_best_ms = (time.perf_counter() - t_start) * 1000.0
                            iter_improved_global = True
                            emit(
                                "best_updated",
                                iteration=iteration,
                                ant_id=e_ant,
                                payload={
                                    "cost": ls_sol.cost,
                                    "vehicle_count": ls_sol.vehicle_count,
                                    "routes": ls_res.routes,
                                },
                            )
                if cancelled or budget_exhausted:
                    break

        if cancelled or budget_exhausted:
            break

        # Global pheromone update (strictly separated AS vs ACS vs MMAS)
        delta_edges_payload: list[dict[str, Any]] = []
        if aco_mode == "as":
            # Canonical AS: global evaporation on all off-diagonal edges + sum of feasible deposits
            tau_prev = tau.copy() if emit_step_details else None
            tau *= 1.0 - config.rho
            if iter_feasible:
                deposit_mat = np.zeros_like(tau)
                for _, ant_routes, ant_sol in iter_feasible:
                    l_ant = max(ant_sol.cost, config.epsilon)
                    dep = deposit_constant / l_ant
                    for u, v in extract_unique_undirected_edges(ant_routes):
                        deposit_mat[u, v] += dep
                        deposit_mat[v, u] += dep
                tau += deposit_mat
            _clip_tau_if_configured(tau)
            if emit_step_details and tau_prev is not None:
                for u, v in sorted(iter_edge_set):
                    delta_edges_payload.append(
                        {
                            "u": u,
                            "v": v,
                            "tau_before": float(tau_prev[u, v]),
                            "tau_after": float(tau[u, v]),
                            "delta": float(tau[u, v] - tau_prev[u, v]),
                        }
                    )
                emit(
                    "pheromone_delta",
                    iteration=iteration,
                    payload={
                        "update_type": "as_all_feasible",
                        "rho": config.rho,
                        "deposit_constant": deposit_constant,
                        "feasible_ants": len(iter_feasible),
                        "edges": delta_edges_payload,
                    },
                )
        elif aco_mode == "mmas":
            # Canonical MMAS (Stützle & Hoos, 2000): all edges evaporate, only iter-best or best-so-far deposits, clamped to [tau_min, tau_max]
            tau_prev = tau.copy() if emit_step_details else None
            tau *= 1.0 - config.rho
            use_global = (
                config.acs_global_best_mode == "best_so_far"
                and best_routes is not None
                and best_solution is not None
                and (iteration % 3 == 0 or not iter_feasible)
            )
            if use_global and best_routes is not None and best_solution is not None:
                ref_routes = best_routes
                ref_cost = best_solution.cost
                source_tag = "best_so_far"
            elif iter_feasible:
                _, ref_routes, ref_sol = min(iter_feasible, key=lambda x: x[2].cost)
                ref_cost = ref_sol.cost
                source_tag = "iteration_best"
            else:
                ref_routes = None
                ref_cost = None
                source_tag = "none"

            if ref_routes is not None and ref_cost is not None:
                dep = 1.0 / max(ref_cost, config.epsilon)
                for u, v in extract_unique_undirected_edges(ref_routes):
                    tau[u, v] += dep
                    tau[v, u] += dep
            _clip_tau_if_configured(tau)
            if emit_step_details and tau_prev is not None:
                # A saved global-best edge can be absent from this iteration's
                # colony. Include it so teaching replay sees every deposit.
                updated_edges = iter_edge_set | set(
                    extract_unique_undirected_edges(ref_routes or [])
                )
                for u, v in sorted(updated_edges):
                    delta_edges_payload.append(
                        {
                            "u": u,
                            "v": v,
                            "tau_before": float(tau_prev[u, v]),
                            "tau_after": float(tau[u, v]),
                            "delta": float(tau[u, v] - tau_prev[u, v]),
                        }
                    )
                emit(
                    "pheromone_delta",
                    iteration=iteration,
                    payload={
                        "update_type": f"mmas_{source_tag}",
                        "rho": config.rho,
                        "ref_cost": ref_cost,
                        "tau_min": _active_tau_bounds()[0],
                        "tau_max": _active_tau_bounds()[1],
                        "pheromone_update_contract": "bounded_global_v1",
                        "edges": delta_edges_payload,
                    },
                )
        else:
            # Canonical ACS: global update ONLY on best tour edges (best-so-far or iteration-best)
            ref_routes: list[list[int]] | None = None
            ref_cost: float | None = None
            if config.acs_global_best_mode == "iteration_best":
                if iter_feasible:
                    _, ref_routes, ref_sol = min(iter_feasible, key=lambda x: x[2].cost)
                    ref_cost = ref_sol.cost
            else:
                if best_routes is not None and best_solution is not None:
                    ref_routes = best_routes
                    ref_cost = best_solution.cost

            if ref_routes is not None and ref_cost is not None:
                l_best = max(ref_cost, config.epsilon)
                inv_l = 1.0 / l_best
                best_edges = extract_unique_undirected_edges(ref_routes)
                for u, v in best_edges:
                    tb = float(tau[u, v])
                    ta = (1.0 - config.rho) * tb + config.rho * inv_l
                    if config.tau_min is not None:
                        ta = max(ta, config.tau_min)
                    if config.tau_max is not None:
                        ta = min(ta, config.tau_max)
                    ta = max(ta, 1e-300)
                    tau[u, v] = ta
                    tau[v, u] = ta
                    if emit_step_details:
                        delta_edges_payload.append(
                            {
                                "u": u,
                                "v": v,
                                "tau_before": tb,
                                "tau_after": ta,
                                "delta": ta - tb,
                            }
                        )
                if emit_step_details:
                    emit(
                        "pheromone_delta",
                        iteration=iteration,
                        payload={
                            "update_type": f"acs_global_{config.acs_global_best_mode}",
                            "rho": config.rho,
                            "ref_cost": ref_cost,
                            "edges": delta_edges_payload,
                        },
                    )

        # Labelled stagnation re-initialization (default 18 for MMAS, configurable for all variants)
        if iter_improved_global:
            stagnation_iters = 0
        else:
            stagnation_iters += 1
        restart_limit = config.stagnation_restart_limit if config.stagnation_restart_limit is not None else (18 if aco_mode == "mmas" else None)
        if restart_limit is not None and stagnation_iters >= restart_limit:
            _, t_max_bound = _active_tau_bounds()
            reset_val = t_max_bound if (aco_mode == "mmas" and t_max_bound is not None) else tau0
            tau.fill(reset_val)
            _clip_tau_if_configured(tau)
            np.fill_diagonal(tau, 0.0)
            if emit_step_details:
                emit(
                    "pheromone_delta",
                    iteration=iteration,
                    payload={
                        "update_type": f"{aco_mode}_restart",
                        "reset_tau": float(tau[0, 1]),
                        "tau_min": _active_tau_bounds()[0],
                        "tau_max": _active_tau_bounds()[1],
                        "edges": [],
                    },
                )
            stagnation_iters = 0

        iter_mean = (
            float(sum(x[2].cost for x in iter_feasible) / len(iter_feasible))
            if iter_feasible
            else None
        )
        entropy = compute_normalized_pheromone_entropy(tau)
        iter_elapsed = (time.perf_counter() - t_start) * 1000.0

        stats = IterationStats(
            iteration=iteration,
            best_cost=best_solution.cost if best_solution is not None else None,
            iter_best_cost=iter_best_cost,
            iter_mean_cost=iter_mean,
            failed_ants=iter_failed,
            unique_edges=len(iter_edge_set),
            normalized_entropy=entropy,
            elapsed_ms=iter_elapsed,
        )
        history.append(stats)

        emit(
            "iteration_finished",
            iteration=iteration,
            payload={**stats.model_dump(), "detail_downsampled": not emit_step_details},
        )

        if emit_step_details or (iteration % 5 == 0) or (iteration == config.iterations):
            emit(
                "pheromone_snapshot",
                iteration=iteration,
                payload={
                    "n_nodes": n + 1,
                    "normalized_entropy": entropy,
                    "top_edges": [e.model_dump() for e in _top_pheromone_edges(tau, 30)],
                    "matrix": tau.tolist() if n <= 40 and emit_step_details else None,
                },
            )

    total_elapsed_ms = (time.perf_counter() - t_start) * 1000.0
    if cancelled:
        status = "cancelled"
        emit(
            "cancelled",
            iteration=len(history),
            payload={"best_cost": best_solution.cost if best_solution else None},
        )
        final_val = (
            best_validation
            if best_validation is not None
            else ValidationReport(
                valid=False,
                errors=["Run cancelled before a feasible solution was found"],
                recomputed_cost=None,
                customer_coverage_ok=False,
                capacity_ok=False,
                fleet_ok=False,
            )
        )
    elif best_solution is None or best_validation is None:
        status = "no_feasible_found"
        err_msg = (
            "Wall-clock time budget expired before any feasible CVRP solution was completed"
            if budget_exhausted
            else "No feasible CVRP solution constructed within run budget/constraints"
        )
        final_val = ValidationReport(
            valid=False,
            errors=(err_msg,),
            recomputed_cost=None,
            customer_coverage_ok=False,
            capacity_ok=False,
            fleet_ok=False,
        )
        emit(
            "run_failed",
            iteration=len(history),
            payload={
                "status": status,
                "failed_constructions": failed_constructions,
                "budget_exhausted": budget_exhausted,
            },
        )
    else:
        status = "feasible"
        final_val = best_validation
        emit(
            "run_finished",
            iteration=len(history),
            payload={
                "status": status,
                "cost": best_solution.cost,
                "vehicle_count": best_solution.vehicle_count,
                "elapsed_ms": total_elapsed_ms,
                "budget_exhausted": budget_exhausted,
            },
        )

    # Gap & baseline improvement metrics (computed only if feasible & comparable)
    gap_pct: float | None = None
    imp_pct: float | None = None
    baseline_name: str | None = None
    baseline_cost: float | None = None

    if best_solution is not None:
        if instance.bks.cost is not None and instance.bks.cost > 0.0 and instance.bks.comparable:
            gap_pct = 100.0 * (best_solution.cost - instance.bks.cost) / instance.bks.cost
        nn_r, _ = nearest_feasible_neighbor(instance, dist)
        if nn_r is not None:
            b_val, b_sol = validate_solution(instance, nn_r, dist_matrix=dist)
            if b_val.valid and b_sol is not None and b_sol.cost > 0.0:
                baseline_name = "nearest_neighbor"
                baseline_cost = b_sol.cost
                imp_pct = 100.0 * (b_sol.cost - best_solution.cost) / b_sol.cost

    metrics = RunMetrics(
        tau0=tau0,
        deposit_constant=deposit_constant if aco_mode == "as" else None,
        effective_alpha=effective_alpha,
        evaluations=evaluations,
        feasible_constructions=feasible_constructions,
        failed_constructions=failed_constructions,
        elapsed_ms=total_elapsed_ms,
        time_to_first_feasible_ms=time_to_first_feasible_ms,
        time_to_best_ms=time_to_best_ms,
        improvement_over_baseline_pct=imp_pct,
        baseline_name=baseline_name,
        baseline_cost=baseline_cost,
        gap_to_bks_pct=gap_pct,
        reproducibility_level=reproducibility_level,
    )

    result = RunResult(
        run_id=rid,
        status=status,
        instance_id=instance.id,
        config=config,
        validation=final_val,
        best_solution=best_solution,
        metrics=metrics,
        history=history,
        final_pheromone_top_edges=_top_pheromone_edges(tau, 50),
        final_pheromone_matrix=tau.tolist() if n <= 40 else None,
        error_message=None if status == "feasible" else "; ".join(final_val.errors),
    )
    return result, events
