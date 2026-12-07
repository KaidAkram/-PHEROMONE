from __future__ import annotations

import time
import uuid
from typing import Any, Callable

from solver.aco import run_aco
from solver.baselines import clarke_wright_savings, nearest_feasible_neighbor
from solver.distances import compute_cost_matrix
from solver.exact import solve_exact_dp
from solver.local_search import apply_local_search
from solver.schemas import (
    EventType,
    Instance,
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


def _compute_comparisons(
    instance: Instance,
    solution: Solution | None,
    dist_matrix: Any,
    algorithm: str,
) -> tuple[float | None, str | None, float | None, float | None]:
    if solution is None:
        return None, None, None, None
    gap_pct: float | None = None
    if instance.bks.cost is not None and instance.bks.cost > 0.0 and instance.bks.comparable:
        gap_pct = 100.0 * (solution.cost - instance.bks.cost) / instance.bks.cost

    imp_pct: float | None = None
    baseline_name: str | None = None
    baseline_cost: float | None = None
    if algorithm != "nearest_neighbor":
        nn_r, _ = nearest_feasible_neighbor(instance, dist_matrix)
        if nn_r is not None:
            b_val, b_sol = validate_solution(instance, nn_r, dist_matrix=dist_matrix)
            if b_val.valid and b_sol is not None and b_sol.cost > 0.0:
                baseline_name = "nearest_neighbor"
                baseline_cost = b_sol.cost
                imp_pct = 100.0 * (b_sol.cost - solution.cost) / b_sol.cost
    return imp_pct, baseline_name, baseline_cost, gap_pct


def solve_instance(
    instance: Instance,
    config: RunConfig,
    *,
    run_id: str | None = None,
    trace_sink: Callable[[TraceEvent], None] | None = None,
    cancel_flag: Any = None,
) -> tuple[RunResult, list[TraceEvent]]:
    """Unified CVRP solver entry point across baselines, AS, ACS, Hybrid ACO, and Exact DP."""
    rid = run_id or str(uuid.uuid4())
    t_start = time.perf_counter()

    if config.instance_id != instance.id:
        report = ValidationReport(
            valid=False,
            errors=[
                f"RunConfig.instance_id ({config.instance_id!r}) != Instance.id ({instance.id!r})"
            ],
            recomputed_cost=None,
            customer_coverage_ok=False,
            capacity_ok=False,
            fleet_ok=False,
        )
        ev = TraceEvent(
            run_id=rid,
            seq=1,
            seed=config.seed,
            iteration=0,
            event_type="run_failed",
            monotonic_ts_ms=0.0,
            payload={"status": "invalid_input", "errors": report.errors},
        )
        if trace_sink is not None:
            trace_sink(ev)
        return (
            RunResult(
                run_id=rid,
                status="invalid_input",
                instance_id=instance.id,
                config=config,
                validation=report,
                best_solution=None,
                metrics=RunMetrics(elapsed_ms=0.0, reproducibility_level="deterministic_non_stochastic"),
                error_message="; ".join(report.errors),
            ),
            [ev],
        )

    if config.algorithm in ("as", "acs", "mmas", "hybrid_aco"):
        return run_aco(
            instance,
            config,
            run_id=rid,
            trace_sink=trace_sink,
            cancel_flag=cancel_flag,
        )

    events: list[TraceEvent] = []
    last_ts_ms = 0.0
    seq_counter = 0

    def emit(
        event_type: EventType,
        iteration: int = 0,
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
            ant_id=None,
            event_type=event_type,
            monotonic_ts_ms=now_ms,
            payload=payload or {},
        )
        events.append(ev)
        if trace_sink is not None:
            trace_sink(ev)
        return ev

    emit(
        "run_started",
        iteration=0,
        payload={
            "algorithm": config.algorithm,
            "n_customers": instance.n_customers,
            "capacity": instance.capacity,
            "fleet_policy": instance.fleet_policy.model_dump(),
            "local_search": config.local_search,
            "detail_downsampled": False,
        },
    )

    if _is_cancelled(cancel_flag):
        elapsed_ms = (time.perf_counter() - t_start) * 1000.0
        emit("cancelled", iteration=0, payload={"best_cost": None})
        report = ValidationReport(
            valid=False,
            errors=["Cancelled prior to execution"],
            recomputed_cost=None,
            customer_coverage_ok=False,
            capacity_ok=False,
            fleet_ok=False,
        )
        return (
            RunResult(
                run_id=rid,
                status="cancelled",
                instance_id=instance.id,
                config=config,
                validation=report,
                best_solution=None,
                metrics=RunMetrics(
                    elapsed_ms=elapsed_ms,
                    reproducibility_level="deterministic_non_stochastic",
                ),
                error_message="; ".join(report.errors),
            ),
            events,
        )

    dist = compute_cost_matrix(instance)
    infeas = check_necessary_feasibility(instance)
    if infeas:
        elapsed_ms = (time.perf_counter() - t_start) * 1000.0
        emit("run_failed", iteration=0, payload={"status": "proven_infeasible", "reasons": infeas})
        report = ValidationReport(
            valid=False,
            errors=infeas,
            recomputed_cost=None,
            customer_coverage_ok=False,
            capacity_ok=False,
            fleet_ok=False,
        )
        return (
            RunResult(
                run_id=rid,
                status="proven_infeasible",
                instance_id=instance.id,
                config=config,
                validation=report,
                best_solution=None,
                metrics=RunMetrics(
                    elapsed_ms=elapsed_ms,
                    reproducibility_level="deterministic_non_stochastic",
                ),
                error_message="; ".join(infeas),
            ),
            events,
        )

    deadline = (
        t_start + config.time_budget_sec
        if config.time_budget_sec is not None
        else None
    )

    evaluations = 0
    if config.algorithm == "exact_dp":
        report, sol, status_str = solve_exact_dp(
            instance,
            cancel_flag=cancel_flag,
            deadline=deadline,
        )
        evaluations = 1
    elif config.algorithm in ("nearest_neighbor", "clarke_wright"):
        if config.algorithm == "nearest_neighbor":
            raw_routes, fail_msg = nearest_feasible_neighbor(instance, dist)
        else:
            raw_routes, fail_msg = clarke_wright_savings(instance, dist)
        evaluations = 1

        if raw_routes is None:
            status_str = "proven_infeasible" if (fail_msg and fail_msg.startswith("proven_infeasible")) else "no_feasible_found"
            report = ValidationReport(
                valid=False,
                errors=[fail_msg or "Baseline failed to construct feasible solution"],
                recomputed_cost=None,
                customer_coverage_ok=False,
                capacity_ok=False,
                fleet_ok=False,
            )
            sol = None
        else:
            final_routes = raw_routes
            if config.local_search != "none":
                ls_res = apply_local_search(
                    instance,
                    raw_routes,
                    dist,
                    mode=config.local_search,
                    cancel_flag=cancel_flag,
                    deadline=deadline,
                )
                if ls_res.cancelled:
                    elapsed_ms = (time.perf_counter() - t_start) * 1000.0
                    emit("cancelled", iteration=1, payload={"best_cost": None})
                    report = ValidationReport(
                        valid=False,
                        errors=["Cancelled during local search"],
                        recomputed_cost=None,
                        customer_coverage_ok=False,
                        capacity_ok=False,
                        fleet_ok=False,
                    )
                    return (
                        RunResult(
                            run_id=rid,
                            status="cancelled",
                            instance_id=instance.id,
                            config=config,
                            validation=report,
                            best_solution=None,
                            metrics=RunMetrics(
                                evaluations=evaluations,
                                elapsed_ms=elapsed_ms,
                                reproducibility_level="deterministic_non_stochastic",
                            ),
                            error_message="; ".join(report.errors),
                        ),
                        events,
                    )
                if ls_res.moves_accepted > 0:
                    evaluations += ls_res.moves_accepted
                    final_routes = ls_res.routes
                    emit(
                        "local_search_applied",
                        iteration=1,
                        payload={
                            "mode": config.local_search,
                            "before_cost": ls_res.before_cost,
                            "after_cost": ls_res.after_cost,
                            "improved": ls_res.improved,
                            "moves_accepted": ls_res.moves_accepted,
                            "routes": final_routes,
                        },
                    )
            report, sol = validate_solution(instance, final_routes, dist_matrix=dist)
            status_str = "feasible" if (report.valid and sol is not None) else "error"
    else:
        report = ValidationReport(
            valid=False,
            errors=[f"Unsupported algorithm: {config.algorithm!r}"],
            recomputed_cost=None,
            customer_coverage_ok=False,
            capacity_ok=False,
            fleet_ok=False,
        )
        sol = None
        status_str = "invalid_input"

    elapsed_ms = (time.perf_counter() - t_start) * 1000.0

    if status_str == "feasible" and sol is not None and report.valid:
        for r in sol.routes:
            emit(
                "route_closed",
                iteration=1,
                payload={
                    "vehicle_index": r.vehicle_index,
                    "stops": r.stops,
                    "load": r.load,
                    "distance": r.distance,
                },
            )
        emit(
            "best_updated",
            iteration=1,
            payload={
                "cost": sol.cost,
                "vehicle_count": sol.vehicle_count,
                "routes": [r.stops for r in sol.routes],
            },
        )
        emit(
            "run_finished",
            iteration=1,
            payload={"status": "feasible", "cost": sol.cost, "vehicle_count": sol.vehicle_count},
        )
        imp_pct, b_name, b_cost, gap_pct = _compute_comparisons(
            instance, sol, dist, config.algorithm
        )
        metrics = RunMetrics(
            tau0=None,
            evaluations=evaluations,
            feasible_constructions=1,
            failed_constructions=0,
            elapsed_ms=elapsed_ms,
            time_to_first_feasible_ms=elapsed_ms,
            time_to_best_ms=elapsed_ms,
            improvement_over_baseline_pct=imp_pct,
            baseline_name=b_name,
            baseline_cost=b_cost,
            gap_to_bks_pct=gap_pct,
            reproducibility_level="deterministic_non_stochastic",
        )
        return (
            RunResult(
                run_id=rid,
                status="feasible",
                instance_id=instance.id,
                config=config,
                validation=report,
                best_solution=sol,
                metrics=metrics,
            ),
            events,
        )

    if status_str == "cancelled":
        emit("cancelled", iteration=1, payload={"best_cost": None})
    else:
        emit("run_failed", iteration=1, payload={"status": status_str, "errors": report.errors})

    return (
        RunResult(
            run_id=rid,
            status=status_str,  # type: ignore[arg-type]
            instance_id=instance.id,
            config=config,
            validation=report,
            best_solution=None,
            metrics=RunMetrics(
                tau0=None,
                evaluations=evaluations,
                feasible_constructions=0,
                failed_constructions=1 if status_str == "no_feasible_found" else 0,
                elapsed_ms=elapsed_ms,
                reproducibility_level="deterministic_non_stochastic",
            ),
            error_message="; ".join(report.errors),
        ),
        events,
    )
