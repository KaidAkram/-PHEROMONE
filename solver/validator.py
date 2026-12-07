from __future__ import annotations

import math
from typing import Sequence

import numpy as np

from solver.distances import compute_cost_matrix
from solver.schemas import Instance, RouteDetail, Solution, ValidationReport


def check_necessary_feasibility(instance: Instance) -> list[str]:
    """Check deterministic necessary conditions for CVRP feasibility.

    Returns a list of infeasibility proof messages (empty if necessary checks pass).
    Note: passing necessary checks does NOT prove feasibility (bin-packing can still fail).
    """
    reasons: list[str] = []
    n = instance.n_customers
    if n == 0:
        return reasons

    q_max = instance.capacity
    total_demand = 0.0
    for node in instance.nodes[1:]:
        if node.demand > q_max + 1e-9:
            reasons.append(
                f"Customer index {node.index} (original_id={node.original_id!r}) "
                f"demand {node.demand} exceeds capacity {q_max}"
            )
        total_demand += node.demand

    policy = instance.fleet_policy
    if policy.mode in ("fixed_max", "min_fleet_check") and policy.max_vehicles is not None:
        fleet_cap = policy.max_vehicles * q_max
        if total_demand > fleet_cap + 1e-9:
            reasons.append(
                f"Total customer demand {total_demand} exceeds fleet capacity "
                f"{policy.max_vehicles} * {q_max} = {fleet_cap}"
            )
    return reasons


def routes_with_depot(routes: Sequence[Sequence[int]]) -> list[list[int]]:
    """Convert canonical customer-only routes [[c1, ...], ...] to explicit [[0, c1, ..., 0], ...]."""
    return [[0, *r, 0] for r in routes]


def strip_depot_endpoints(raw_route: Sequence[int]) -> list[int]:
    """Strip outer depot endpoints [0, c1, ..., ck, 0] and reject internal depot visits."""
    if len(raw_route) < 3 or raw_route[0] != 0 or raw_route[-1] != 0:
        raise ValueError(f"Explicit route must begin and end at depot 0 with >=1 customer: {list(raw_route)}")
    inner = list(raw_route[1:-1])
    if 0 in inner:
        raise ValueError(f"Internal depot visit 0 detected inside route: {list(raw_route)}")
    return inner


def validate_solution(
    instance: Instance,
    routes: Sequence[Sequence[int]],
    dist_matrix: np.ndarray | None = None,
    *,
    claimed_cost: float | None = None,
    cost_tol: float = 1e-6,
) -> tuple[ValidationReport, Solution | None]:
    """Solver-independent CVRP validator.

    Verifies:
    - Canonical structure (no empty internal routes, no depot 0 inside customer stops)
    - Exact partition of customers {1..n} (each visited once and only once)
    - Capacity <= Q for every route
    - Fleet count <= max_vehicles when fixed_max or min_fleet_check
    - Authoritative distance matrix consistency & exact cost recomputation
    """
    errors: list[str] = []
    n = instance.n_customers
    auth_dist = compute_cost_matrix(instance)

    if dist_matrix is not None:
        if dist_matrix.shape != auth_dist.shape or not np.allclose(
            dist_matrix, auth_dist, rtol=0.0, atol=1e-9
        ):
            errors.append(
                "Provided distance matrix does not match authoritative instance cost matrix"
            )

    seen: set[int] = set()
    duplicates: list[int] = []
    invalid_stops: list[int] = []
    has_empty_route = False
    has_internal_depot = False
    capacity_ok = True
    all_indices_valid = True

    if n > 0 and len(routes) == 0:
        errors.append(f"No routes provided for instance with {n} customers")

    for v_idx, route in enumerate(routes):
        if len(route) == 0:
            has_empty_route = True
            errors.append(f"Route #{v_idx} is empty; empty routes are forbidden")
            continue

        route_load = 0.0
        for stop in route:
            if isinstance(stop, bool) or not isinstance(stop, (int, np.integer)):
                all_indices_valid = False
                errors.append(f"Route #{v_idx} contains non-integer stop {stop!r}")
                continue
            s = int(stop)
            if s == 0:
                has_internal_depot = True
                all_indices_valid = False
                errors.append(f"Route #{v_idx} contains internal depot visit 0")
                continue
            if s < 1 or s > n:
                all_indices_valid = False
                invalid_stops.append(s)
                errors.append(f"Route #{v_idx} contains out-of-range customer index {s} (valid 1..{n})")
                continue
            if s in seen:
                duplicates.append(s)
            seen.add(s)
            route_load += instance.nodes[s].demand

        if route_load > instance.capacity + 1e-9:
            capacity_ok = False
            errors.append(
                f"Route #{v_idx} load {route_load} exceeds vehicle capacity {instance.capacity}"
            )

    if duplicates:
        errors.append(f"Duplicate customer visits: {sorted(set(duplicates))}")

    missing = sorted(set(range(1, n + 1)) - seen)
    if missing:
        errors.append(f"Missing customer visits: {missing}")

    customer_coverage_ok = (
        not has_empty_route
        and not has_internal_depot
        and not invalid_stops
        and not duplicates
        and not missing
        and all_indices_valid
        and len(seen) == n
    )

    fleet_ok = True
    policy = instance.fleet_policy
    if policy.mode in ("fixed_max", "min_fleet_check") and policy.max_vehicles is not None:
        if len(routes) > policy.max_vehicles:
            fleet_ok = False
            errors.append(
                f"Vehicle count {len(routes)} exceeds fleet_policy.max_vehicles={policy.max_vehicles}"
            )

    recomputed_cost: float | None = None
    route_details: list[RouteDetail] = []

    if all_indices_valid and not has_empty_route:
        total_cost = 0.0
        for v_idx, route in enumerate(routes):
            stops = [int(s) for s in route]
            seq = [0, *stops, 0]
            seg_dists = [float(auth_dist[seq[k], seq[k + 1]]) for k in range(len(seq) - 1)]
            route_dist = float(math.fsum(seg_dists))
            route_load = float(math.fsum(instance.nodes[s].demand for s in stops))
            total_cost += route_dist
            route_details.append(
                RouteDetail(
                    vehicle_index=v_idx,
                    stops=stops,
                    original_stops=instance.map_to_original(stops),
                    load=route_load,
                    capacity=float(instance.capacity),
                    utilization=route_load / float(instance.capacity),
                    distance=route_dist,
                    segment_distances=seg_dists,
                )
            )
        recomputed_cost = float(total_cost)
        if claimed_cost is not None:
            if not math.isfinite(claimed_cost) or abs(float(claimed_cost) - recomputed_cost) > cost_tol:
                errors.append(
                    f"Claimed cost {claimed_cost} mismatches recomputed cost {recomputed_cost}"
                )

    valid = len(errors) == 0 and customer_coverage_ok and capacity_ok and fleet_ok
    report = ValidationReport(
        valid=valid,
        errors=errors,
        recomputed_cost=recomputed_cost,
        customer_coverage_ok=customer_coverage_ok,
        capacity_ok=capacity_ok,
        fleet_ok=fleet_ok,
    )
    if not valid:
        return report, None

    assert recomputed_cost is not None
    solution = Solution(
        cost=recomputed_cost,
        vehicle_count=len(route_details),
        routes=route_details,
    )
    return report, solution
