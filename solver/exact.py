from __future__ import annotations

import math
import time
from typing import Any

import numpy as np
from scipy import sparse
from scipy.optimize import Bounds, LinearConstraint, milp

from solver.distances import compute_cost_matrix
from solver.schemas import Instance, Solution, ValidationReport
from solver.validator import check_necessary_feasibility, validate_solution


def _is_cancelled(cancel_flag: Any) -> bool:
    if cancel_flag is None:
        return False
    if callable(cancel_flag):
        return bool(cancel_flag())
    return bool(cancel_flag.is_set())


def solve_exact_dp(
    instance: Instance,
    *,
    max_customers: int = 12,
    cancel_flag: Any = None,
    deadline: float | None = None,
) -> tuple[ValidationReport, Solution | None, str]:
    """Exact tiny-instance CVRP solver via Held-Karp subset TSP + set-partitioning DP.

    Returns (validation_report, solution_or_none, status_str) where status_str is one of:
    'feasible', 'proven_infeasible', 'invalid_input', 'cancelled'.
    """
    n = instance.n_customers
    if n > max_customers:
        report = ValidationReport(
            valid=False,
            errors=[f"Exact DP oracle bounded to n <= {max_customers} customers (got n={n})"],
            recomputed_cost=None,
            customer_coverage_ok=False,
            capacity_ok=False,
            fleet_ok=False,
        )
        return report, None, "invalid_input"

    if n == 0:
        report, sol = validate_solution(instance, [])
        return report, sol, "feasible"

    infeas = check_necessary_feasibility(instance)
    if infeas:
        report = ValidationReport(
            valid=False,
            errors=infeas,
            recomputed_cost=None,
            customer_coverage_ok=False,
            capacity_ok=False,
            fleet_ok=False,
        )
        return report, None, "proven_infeasible"

    dist = compute_cost_matrix(instance)
    demands = instance.demands_array()
    capacity = float(instance.capacity)
    policy = instance.fleet_policy
    max_vehicles = (
        min(policy.max_vehicles, n)
        if policy.mode in ("fixed_max", "min_fleet_check") and policy.max_vehicles is not None
        else n
    )

    full_mask = (1 << n) - 1
    num_masks = 1 << n

    # Subset total demands via LSB recurrence
    subset_demand = np.zeros(num_masks, dtype=np.float64)
    for mask in range(1, num_masks):
        lsb = mask & -mask
        bit_idx = lsb.bit_length() - 1
        subset_demand[mask] = subset_demand[mask ^ lsb] + demands[bit_idx + 1]

    feasible_mask = subset_demand <= capacity + 1e-9

    # Global Held-Karp DP over all capacity-feasible subsets starting from depot 0
    inf = math.inf
    hk_cost = np.full((num_masks, n), inf, dtype=np.float64)
    hk_parent = np.full((num_masks, n), -1, dtype=np.int16)

    for i in range(n):
        m = 1 << i
        if feasible_mask[m]:
            hk_cost[m, i] = float(dist[0, i + 1])

    for mask in range(1, num_masks):
        if _is_cancelled(cancel_flag):
            report = ValidationReport(
                valid=False,
                errors=["Exact DP cancelled"],
                recomputed_cost=None,
                customer_coverage_ok=False,
                capacity_ok=False,
                fleet_ok=False,
            )
            return report, None, "cancelled"
        if deadline is not None and time.perf_counter() >= deadline:
            report = ValidationReport(
                valid=False,
                errors=["Exact DP exceeded wall-clock time_budget_sec before completing"],
                recomputed_cost=None,
                customer_coverage_ok=False,
                capacity_ok=False,
                fleet_ok=False,
            )
            return report, None, "no_feasible_found"
        if not feasible_mask[mask]:
            continue
        for last in range(n):
            if not (mask & (1 << last)):
                continue
            cur = float(hk_cost[mask, last])
            if math.isinf(cur):
                continue
            last_node = last + 1
            rem = full_mask ^ mask
            while rem:
                lsb = rem & -rem
                nxt = lsb.bit_length() - 1
                rem ^= lsb
                nmask = mask | lsb
                if not feasible_mask[nmask]:
                    continue
                cand = cur + float(dist[last_node, nxt + 1])
                if cand < hk_cost[nmask, nxt]:
                    hk_cost[nmask, nxt] = cand
                    hk_parent[nmask, nxt] = last

    # Extract minimum single-route cost and last customer for every feasible subset mask
    route_cost: dict[int, float] = {}
    route_last: dict[int, int] = {}
    buckets: list[list[int]] = [[] for _ in range(n)]

    for mask in range(1, num_masks):
        if not feasible_mask[mask]:
            continue
        best_c = inf
        best_l = -1
        for last in range(n):
            if mask & (1 << last):
                c = float(hk_cost[mask, last]) + float(dist[last + 1, 0])
                if c < best_c:
                    best_c = c
                    best_l = last
        if best_l >= 0 and math.isfinite(best_c):
            route_cost[mask] = best_c
            route_last[mask] = best_l
            lsb_idx = (mask & -mask).bit_length() - 1
            buckets[lsb_idx].append(mask)

    def _reconstruct_route(mask: int) -> list[int]:
        seq: list[int] = []
        cur_mask = mask
        cur_last = route_last[mask]
        while cur_last != -1:
            seq.append(cur_last + 1)
            prev = int(hk_parent[cur_mask, cur_last])
            cur_mask ^= 1 << cur_last
            cur_last = prev
        seq.reverse()
        return seq

    # Set-partitioning DP over (k_vehicles, state_mask)
    if max_vehicles == n:
        # Unrestricted fleet: vehicle count never constrains optimality
        dp = np.full(num_masks, inf, dtype=np.float64)
        choice = np.full(num_masks, 0, dtype=np.int32)
        dp[0] = 0.0
        for state in range(num_masks - 1):
            if _is_cancelled(cancel_flag):
                report = ValidationReport(
                    valid=False,
                    errors=["Exact DP cancelled"],
                    recomputed_cost=None,
                    customer_coverage_ok=False,
                    capacity_ok=False,
                    fleet_ok=False,
                )
                return report, None, "cancelled"
            if deadline is not None and time.perf_counter() >= deadline:
                report = ValidationReport(
                    valid=False,
                    errors=["Exact DP exceeded wall-clock time_budget_sec before completing"],
                    recomputed_cost=None,
                    customer_coverage_ok=False,
                    capacity_ok=False,
                    fleet_ok=False,
                )
                return report, None, "no_feasible_found"
            base = float(dp[state])
            if math.isinf(base):
                continue
            rem = full_mask ^ state
            lsb_idx = (rem & -rem).bit_length() - 1
            for sub in buckets[lsb_idx]:
                if sub & state:
                    continue
                nstate = state | sub
                cand = base + route_cost[sub]
                if cand < dp[nstate]:
                    dp[nstate] = cand
                    choice[nstate] = sub

        if math.isinf(dp[full_mask]):
            report = ValidationReport(
                valid=False,
                errors=["No feasible set partition found by exact DP"],
                recomputed_cost=None,
                customer_coverage_ok=False,
                capacity_ok=False,
                fleet_ok=False,
            )
            return report, None, "proven_infeasible"

        chosen_masks: list[int] = []
        cur = full_mask
        while cur:
            sub = int(choice[cur])
            chosen_masks.append(sub)
            cur ^= sub
    else:
        # Fleet-bounded exact DP tracking exact route count k <= max_vehicles
        dp_k = np.full((max_vehicles + 1, num_masks), inf, dtype=np.float64)
        choice_k = np.full((max_vehicles + 1, num_masks), 0, dtype=np.int32)
        dp_k[0, 0] = 0.0

        for k in range(max_vehicles):
            if _is_cancelled(cancel_flag):
                report = ValidationReport(
                    valid=False,
                    errors=["Exact DP cancelled"],
                    recomputed_cost=None,
                    customer_coverage_ok=False,
                    capacity_ok=False,
                    fleet_ok=False,
                )
                return report, None, "cancelled"
            if deadline is not None and time.perf_counter() >= deadline:
                report = ValidationReport(
                    valid=False,
                    errors=["Exact DP exceeded wall-clock time_budget_sec before completing"],
                    recomputed_cost=None,
                    customer_coverage_ok=False,
                    capacity_ok=False,
                    fleet_ok=False,
                )
                return report, None, "no_feasible_found"
            for state in range(num_masks - 1):
                base = float(dp_k[k, state])
                if math.isinf(base):
                    continue
                rem = full_mask ^ state
                lsb_idx = (rem & -rem).bit_length() - 1
                for sub in buckets[lsb_idx]:
                    if sub & state:
                        continue
                    nstate = state | sub
                    cand = base + route_cost[sub]
                    if cand < dp_k[k + 1, nstate]:
                        dp_k[k + 1, nstate] = cand
                        choice_k[k + 1, nstate] = sub

        best_k = -1
        best_cost = inf
        for k in range(1, max_vehicles + 1):
            if dp_k[k, full_mask] < best_cost:
                best_cost = float(dp_k[k, full_mask])
                best_k = k

        if best_k == -1 or math.isinf(best_cost):
            report = ValidationReport(
                valid=False,
                errors=[
                    f"Exact DP proved instance infeasible within max_vehicles={max_vehicles}"
                ],
                recomputed_cost=None,
                customer_coverage_ok=False,
                capacity_ok=False,
                fleet_ok=False,
            )
            return report, None, "proven_infeasible"

        chosen_masks = []
        cur = full_mask
        k_cur = best_k
        while cur:
            sub = int(choice_k[k_cur, cur])
            chosen_masks.append(sub)
            cur ^= sub
            k_cur -= 1

    routes = [_reconstruct_route(m) for m in chosen_masks]
    routes.sort(key=lambda r: r[0])
    report, sol = validate_solution(instance, routes, dist_matrix=dist)
    if not report.valid or sol is None:
        return report, None, "error"
    return report, sol, "feasible"


def solve_cvrp_milp_exact(
    instance: Instance,
    *,
    max_customers: int = 9,
    time_limit_sec: float = 30.0,
) -> tuple[ValidationReport, Solution | None, str]:
    """Independent 3-index vehicle-flow + MTZ MILP oracle using SciPy HiGHS.

    Variables:
      x[i, j, k] in {0, 1}: vehicle k traverses arc i -> j (i != j, i,j in 0..n)
      u[i] in [q_i, Q]: cumulative load upon visiting customer i (i in 1..n)
      w[i] in [1, n]: visit order along route (guards subtours even if q_i == 0)
    """
    n = instance.n_customers
    if n > max_customers:
        report = ValidationReport(
            valid=False,
            errors=[f"HiGHS MILP oracle bounded to n <= {max_customers} customers (got n={n})"],
            recomputed_cost=None,
            customer_coverage_ok=False,
            capacity_ok=False,
            fleet_ok=False,
        )
        return report, None, "invalid_input"

    if n == 0:
        report, sol = validate_solution(instance, [])
        return report, sol, "feasible"

    infeas = check_necessary_feasibility(instance)
    if infeas:
        report = ValidationReport(
            valid=False,
            errors=infeas,
            recomputed_cost=None,
            customer_coverage_ok=False,
            capacity_ok=False,
            fleet_ok=False,
        )
        return report, None, "proven_infeasible"

    dist = compute_cost_matrix(instance)
    demands = instance.demands_array()
    capacity = float(instance.capacity)
    policy = instance.fleet_policy
    k_max = (
        min(policy.max_vehicles, n)
        if policy.mode in ("fixed_max", "min_fleet_check") and policy.max_vehicles is not None
        else n
    )
    n_tot = n + 1

    # Arc lookup indexing
    arc_pairs = [(i, j) for i in range(n_tot) for j in range(n_tot) if i != j]
    n_arcs = len(arc_pairs)
    arc_idx_map = {pair: idx for idx, pair in enumerate(arc_pairs)}

    n_x = k_max * n_arcs
    n_u = n
    n_w = n
    n_vars = n_x + n_u + n_w

    def x_id(k: int, i: int, j: int) -> int:
        return k * n_arcs + arc_idx_map[(i, j)]

    def u_id(i: int) -> int:
        return n_x + (i - 1)

    def w_id(i: int) -> int:
        return n_x + n_u + (i - 1)

    c = np.zeros(n_vars, dtype=np.float64)
    integrality = np.zeros(n_vars, dtype=np.int8)
    lb = np.zeros(n_vars, dtype=np.float64)
    ub = np.ones(n_vars, dtype=np.float64)

    for k in range(k_max):
        for i, j in arc_pairs:
            idx = x_id(k, i, j)
            c[idx] = float(dist[i, j])
            integrality[idx] = 1
            # Lexicographic route-order symmetry elimination:
            # ordering non-empty routes by min(R_0) < min(R_1) < ..., vehicle k cannot visit customer <= k.
            if (1 <= i <= k) or (1 <= j <= k):
                ub[idx] = 0.0
            # Two customers exceeding vehicle capacity together can never share an arc
            elif i >= 1 and j >= 1 and (demands[i] + demands[j] > capacity + 1e-9):
                ub[idx] = 0.0

    for i in range(1, n + 1):
        ui = u_id(i)
        lb[ui] = float(demands[i])
        ub[ui] = capacity
        wi = w_id(i)
        lb[wi] = 1.0
        ub[wi] = float(n)

    rows: list[int] = []
    cols: list[int] = []
    vals: list[float] = []
    con_lb: list[float] = []
    con_ub: list[float] = []
    row_idx = 0

    def add_row(terms: list[tuple[int, float]], lo: float, hi: float) -> None:
        nonlocal row_idx
        for col, coef in terms:
            rows.append(row_idx)
            cols.append(col)
            vals.append(coef)
        con_lb.append(lo)
        con_ub.append(hi)
        row_idx += 1

    # 1. Each customer served exactly once
    for i in range(1, n + 1):
        terms = [
            (x_id(k, i, j), 1.0)
            for k in range(k_max)
            for j in range(n_tot)
            if j != i
        ]
        add_row(terms, 1.0, 1.0)

    # 2. Flow conservation for every vehicle k and node i
    for k in range(k_max):
        for i in range(n_tot):
            terms = []
            for j in range(n_tot):
                if j != i:
                    terms.append((x_id(k, j, i), 1.0))
                    terms.append((x_id(k, i, j), -1.0))
            add_row(terms, 0.0, 0.0)

    # 3. Each vehicle leaves depot at most once
    for k in range(k_max):
        terms = [(x_id(k, 0, j), 1.0) for j in range(1, n + 1)]
        add_row(terms, 0.0, 1.0)

    # 4. Capacity per vehicle k
    for k in range(k_max):
        terms = [
            (x_id(k, i, j), float(demands[i]))
            for i in range(1, n + 1)
            for j in range(n_tot)
            if j != i
        ]
        add_row(terms, -np.inf, capacity)

    # 5. Desrochers-Laporte lifted MTZ load constraints + lower-bound tightening
    for i in range(1, n + 1):
        lb_terms: list[tuple[int, float]] = [(u_id(i), 1.0)]
        for h in range(1, n + 1):
            if h == i or demands[h] <= 0.0:
                continue
            for k in range(k_max):
                lb_terms.append((x_id(k, h, i), -float(demands[h])))
        add_row(lb_terms, float(demands[i]), np.inf)

        for j in range(1, n + 1):
            if i == j:
                continue
            terms = [(u_id(i), 1.0), (u_id(j), -1.0)]
            lift = max(0.0, capacity - float(demands[i]) - float(demands[j]))
            for k in range(k_max):
                terms.append((x_id(k, i, j), capacity))
                if lift > 0.0:
                    terms.append((x_id(k, j, i), lift))
            add_row(terms, -np.inf, capacity - float(demands[j]))

    # 6. Lifted MTZ step-order constraints (prevents cycles even when demands == 0)
    if n >= 2:
        step_lift = float(max(n - 2, 0))
        for i in range(1, n + 1):
            for j in range(1, n + 1):
                if i == j:
                    continue
                terms = [(w_id(i), 1.0), (w_id(j), -1.0)]
                for k in range(k_max):
                    terms.append((x_id(k, i, j), float(n)))
                    if step_lift > 0.0:
                        terms.append((x_id(k, j, i), step_lift))
                add_row(terms, -np.inf, float(n - 1))

    # 7. Exact lexicographic + vehicle-count symmetry breaking
    for k in range(k_max - 1):
        terms = [(x_id(k, 0, j), 1.0) for j in range(1, n + 1)] + [
            (x_id(k + 1, 0, j), -1.0) for j in range(1, n + 1)
        ]
        add_row(terms, 0.0, np.inf)

    for k in range(1, k_max):
        for i in range(k + 1, n + 1):
            terms = [(x_id(k, i, j), 1.0) for j in range(n_tot) if j != i] + [
                (x_id(k - 1, r, j), -1.0)
                for r in range(k, i)
                for j in range(n_tot)
                if j != r
            ]
            add_row(terms, -np.inf, 0.0)

    A = sparse.csc_matrix((vals, (rows, cols)), shape=(row_idx, n_vars), dtype=np.float64)
    res = milp(
        c=c,
        integrality=integrality,
        bounds=Bounds(lb, ub),
        constraints=LinearConstraint(A, np.array(con_lb), np.array(con_ub)),
        options={"time_limit": time_limit_sec, "mip_rel_gap": 0.0},
    )

    if res.status == 2:
        report = ValidationReport(
            valid=False,
            errors=["HiGHS MILP proved CVRP instance infeasible"],
            recomputed_cost=None,
            customer_coverage_ok=False,
            capacity_ok=False,
            fleet_ok=False,
        )
        return report, None, "proven_infeasible"

    if res.status != 0 or res.x is None:
        report = ValidationReport(
            valid=False,
            errors=[f"HiGHS MILP did not solve to optimality: status={res.status} ({res.message})"],
            recomputed_cost=None,
            customer_coverage_ok=False,
            capacity_ok=False,
            fleet_ok=False,
        )
        return report, None, "error"

    x_sol = res.x
    routes: list[list[int]] = []
    for k in range(k_max):
        succ: dict[int, int] = {}
        for i, j in arc_pairs:
            if x_sol[x_id(k, i, j)] > 0.5:
                succ[i] = j
        if 0 not in succ:
            continue
        route: list[int] = []
        cur = succ[0]
        guard = 0
        while cur != 0:
            route.append(cur)
            cur = succ[cur]
            guard += 1
            if guard > n:
                raise RuntimeError("Cycle detected while reconstructing MILP route")
        if route:
            routes.append(route)

    routes.sort(key=lambda r: r[0])
    report, sol = validate_solution(
        instance,
        routes,
        dist_matrix=dist,
        claimed_cost=float(res.fun),
        cost_tol=1e-5,
    )
    if not report.valid or sol is None:
        return report, None, "error"
    return report, sol, "feasible"
