from __future__ import annotations

from typing import Sequence

import numpy as np

from solver.distances import compute_cost_matrix
from solver.schemas import Instance
from solver.validator import check_necessary_feasibility


def nearest_feasible_neighbor(
    instance: Instance,
    cost_matrix: np.ndarray | None = None,
    *,
    allow_seed_restarts: bool = False,
) -> tuple[list[list[int]] | None, str | None]:
    """Construct CVRP routes via Nearest Feasible Neighbor with depot route restarts.

    Starts at depot 0, greedily picks the closest unvisited customer fitting within
    residual vehicle capacity (deterministic tie-break by lowest node index). When no
    remaining customer fits, closes the route, returns to depot 0, and starts a new route.
    If `allow_seed_restarts` is True and fixed fleet overflows, attempts deterministic
    heavy-demand-seeded route restarts before failing.
    """
    n = instance.n_customers
    if n == 0:
        return [], None

    infeas = check_necessary_feasibility(instance)
    if infeas:
        return None, "proven_infeasible: " + "; ".join(infeas)

    dist = cost_matrix if cost_matrix is not None else compute_cost_matrix(instance)
    demands = instance.demands_array()
    capacity = float(instance.capacity)
    policy = instance.fleet_policy
    max_vehicles = (
        policy.max_vehicles
        if policy.mode in ("fixed_max", "min_fleet_check") and policy.max_vehicles is not None
        else None
    )

    def _run_greedy(seed_first_by_demand: bool) -> list[list[int]]:
        unvisited = set(range(1, n + 1))
        routes: list[list[int]] = []
        while unvisited:
            route: list[int] = []
            cur_load = 0.0
            if seed_first_by_demand:
                # Heavy-first route seeding when greedy distance packing failed
                first = max(unvisited, key=lambda j: (demands[j], -dist[0, j], -j))
                route.append(first)
                cur_load += demands[first]
                unvisited.remove(first)
                cur_node = first
            else:
                cur_node = 0

            while unvisited:
                feasible = [
                    j for j in unvisited if cur_load + demands[j] <= capacity + 1e-9
                ]
                if not feasible:
                    break
                nxt = min(feasible, key=lambda j: (float(dist[cur_node, j]), j))
                route.append(nxt)
                cur_load += demands[nxt]
                unvisited.remove(nxt)
                cur_node = nxt
            routes.append(route)
        return routes

    routes = _run_greedy(seed_first_by_demand=False)
    if max_vehicles is not None and len(routes) > max_vehicles:
        if allow_seed_restarts:
            restarted = _run_greedy(seed_first_by_demand=True)
            if len(restarted) <= max_vehicles:
                return restarted, None
        return (
            None,
            f"Nearest Feasible Neighbor produced {len(routes)} routes, exceeding max_vehicles={max_vehicles}",
        )
    return routes, None


def clarke_wright_savings(
    instance: Instance,
    cost_matrix: np.ndarray | None = None,
    *,
    continue_for_fleet: bool = True,
) -> tuple[list[list[int]] | None, str | None]:
    """Construct CVRP routes via parallel Clarke-Wright Savings (1964) for symmetric costs.

    Verifies endpoint membership, performs valid symmetric route reversals when orienting
    merged routes, enforces capacity <= Q, and optionally continues non-positive-savings
    merges when fixed fleet max_vehicles is exceeded.
    """
    n = instance.n_customers
    if n == 0:
        return [], None

    infeas = check_necessary_feasibility(instance)
    if infeas:
        return None, "proven_infeasible: " + "; ".join(infeas)

    dist = cost_matrix if cost_matrix is not None else compute_cost_matrix(instance)
    if not np.allclose(dist, dist.T, rtol=0.0, atol=1e-9):
        raise ValueError("Clarke-Wright route reversal requires a symmetric distance matrix")

    demands = instance.demands_array()
    capacity = float(instance.capacity)
    policy = instance.fleet_policy
    max_vehicles = (
        policy.max_vehicles
        if policy.mode in ("fixed_max", "min_fleet_check") and policy.max_vehicles is not None
        else None
    )

    routes: dict[int, list[int]] = {i: [i] for i in range(1, n + 1)}
    loads: dict[int, float] = {i: float(demands[i]) for i in range(1, n + 1)}
    route_of: dict[int, int] = {i: i for i in range(1, n + 1)}

    savings: list[tuple[float, int, int]] = []
    for i in range(1, n + 1):
        d0i = float(dist[0, i])
        for j in range(i + 1, n + 1):
            s_ij = d0i + float(dist[0, j]) - float(dist[i, j])
            savings.append((s_ij, i, j))

    # Deterministic descending savings sort
    savings.sort(key=lambda item: (-item[0], item[1], item[2]))

    def _try_merge(i: int, j: int) -> bool:
        ra = route_of[i]
        rb = route_of[j]
        if ra == rb:
            return False
        if loads[ra] + loads[rb] > capacity + 1e-9:
            return False
        route_a = routes[ra]
        route_b = routes[rb]
        if i != route_a[0] and i != route_a[-1]:
            return False
        if j != route_b[0] and j != route_b[-1]:
            return False

        # Orient route_a so i is at tail, and route_b so j is at head
        if route_a[0] == i and len(route_a) > 1:
            route_a.reverse()
        if route_b[-1] == j and len(route_b) > 1:
            route_b.reverse()

        assert route_a[-1] == i and route_b[0] == j
        route_a.extend(route_b)
        loads[ra] += loads[rb]
        for node in route_b:
            route_of[node] = ra
        del routes[rb]
        del loads[rb]
        return True

    deferred: list[tuple[float, int, int]] = []
    for s_ij, i, j in savings:
        if s_ij > 1e-12:
            _try_merge(i, j)
        else:
            deferred.append((s_ij, i, j))

    if max_vehicles is not None and len(routes) > max_vehicles and continue_for_fleet:
        for _, i, j in deferred:
            _try_merge(i, j)
            if len(routes) <= max_vehicles:
                break

    ordered_routes = [routes[k] for k in sorted(routes.keys())]
    if max_vehicles is not None and len(ordered_routes) > max_vehicles:
        return (
            None,
            f"Clarke-Wright produced {len(ordered_routes)} routes, exceeding max_vehicles={max_vehicles}",
        )
    return ordered_routes, None
