from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Any, Sequence

import numpy as np

from solver.distances import compute_cost_matrix
from solver.schemas import Instance, LocalSearchMode


@dataclass(frozen=True)
class LocalSearchResult:
    routes: list[list[int]]
    before_cost: float
    after_cost: float
    moves_accepted: int
    moves_checked: int
    improved: bool
    cancelled: bool
    timed_out: bool = False


def _is_cancelled(cancel_flag: Any) -> bool:
    if cancel_flag is None:
        return False
    if callable(cancel_flag):
        return bool(cancel_flag())
    return bool(cancel_flag.is_set())


def _stop_reason(cancel_flag: Any, deadline: float | None) -> str | None:
    if _is_cancelled(cancel_flag):
        return "cancel"
    if deadline is not None and time.perf_counter() >= deadline:
        return "deadline"
    return None


def compute_routes_cost(routes: Sequence[Sequence[int]], dist: Any) -> float:
    """Recompute exact symmetric depot-to-depot cost for a route collection."""
    d_mat = dist.tolist() if isinstance(dist, np.ndarray) else dist
    total = 0.0
    for r in routes:
        if not r:
            continue
        row0 = d_mat[0]
        c = float(row0[r[0]])
        for k in range(len(r) - 1):
            c += float(d_mat[r[k]][r[k + 1]])
        c += float(d_mat[r[-1]][0])
        total += c
    return float(total)


def _two_opt_route(
    route: list[int],
    d_mat: list[list[float]],
    *,
    cancel_flag: Any = None,
    deadline: float | None = None,
) -> tuple[bool, int, int, float, str | None]:
    """Apply first-improvement intra-route 2-opt until local optimum on a single route."""
    m = len(route)
    if m < 3:
        return False, 0, 0, 0.0, None

    total_delta = 0.0
    moves = 0
    checked = 0
    improved_any = True
    overall_improved = False

    while improved_any:
        improved_any = False
        for i in range(m - 1):
            reason = _stop_reason(cancel_flag, deadline)
            if reason is not None:
                return overall_improved, moves, checked, total_delta, reason
            a = 0 if i == 0 else route[i - 1]
            b = route[i]
            da = d_mat[a]
            db = d_mat[b]
            dab = da[b]
            for j in range(i + 2, m + 1):
                if i == 0 and j == m:
                    continue
                c = route[j - 1]
                d = 0 if j == m else route[j]
                checked += 1
                delta = (da[c] + db[d]) - (dab + d_mat[c][d])
                if delta < -1e-12:
                    route[i:j] = route[i:j][::-1]
                    total_delta += delta
                    moves += 1
                    overall_improved = True
                    improved_any = True
                    break
            if improved_any:
                break
    return overall_improved, moves, checked, total_delta, None


def _relocate_pass(
    routes: list[list[int]],
    loads: list[float],
    demands: list[float],
    capacity: float,
    d_mat: list[list[float]],
    *,
    verify_deltas: bool = False,
    cancel_flag: Any = None,
    deadline: float | None = None,
) -> tuple[bool, int, int, float, str | None]:
    """Perform one first-improvement inter-route 1-0 relocate pass."""
    checked = 0
    num_routes = len(routes)
    for r_from in range(num_routes):
        src = routes[r_from]
        src_len = len(src)
        for idx_from in range(src_len):
            reason = _stop_reason(cancel_flag, deadline)
            if reason is not None:
                return False, 0, checked, 0.0, reason
            u = src[idx_from]
            q_u = demands[u]
            du = d_mat[u]
            prev_u = 0 if idx_from == 0 else src[idx_from - 1]
            next_u = 0 if idx_from == src_len - 1 else src[idx_from + 1]
            delta_remove = d_mat[prev_u][next_u] - (d_mat[prev_u][u] + du[next_u])

            for r_to in range(num_routes):
                if r_to == r_from or loads[r_to] + q_u > capacity + 1e-9:
                    continue
                dst = routes[r_to]
                dst_len = len(dst)
                for ins_idx in range(dst_len + 1):
                    prev_v = 0 if ins_idx == 0 else dst[ins_idx - 1]
                    next_v = 0 if ins_idx == dst_len else dst[ins_idx]
                    checked += 1
                    delta_insert = (d_mat[prev_v][u] + du[next_v]) - d_mat[prev_v][next_v]
                    delta = delta_remove + delta_insert
                    if delta < -1e-12:
                        before = compute_routes_cost(routes, d_mat) if verify_deltas else 0.0
                        src.pop(idx_from)
                        dst.insert(ins_idx, u)
                        loads[r_from] -= q_u
                        loads[r_to] += q_u
                        if not src:
                            routes.pop(r_from)
                            loads.pop(r_from)
                        if verify_deltas:
                            after = compute_routes_cost(routes, d_mat)
                            if abs((after - before) - delta) > 1e-7:
                                raise AssertionError(
                                    f"Relocate delta mismatch: predicted={delta}, actual={after - before}"
                                )
                        return True, 1, checked, delta, None
    return False, 0, checked, 0.0, None


def _swap_pass(
    routes: list[list[int]],
    loads: list[float],
    demands: list[float],
    capacity: float,
    d_mat: list[list[float]],
    *,
    verify_deltas: bool = False,
    cancel_flag: Any = None,
    deadline: float | None = None,
) -> tuple[bool, int, int, float, str | None]:
    """Perform one first-improvement inter-route 1-1 swap pass."""
    checked = 0
    num_routes = len(routes)
    for r_a in range(num_routes):
        ra = routes[r_a]
        la = len(ra)
        load_a = loads[r_a]
        for i in range(la):
            reason = _stop_reason(cancel_flag, deadline)
            if reason is not None:
                return False, 0, checked, 0.0, reason
            u = ra[i]
            q_u = demands[u]
            du = d_mat[u]
            pa = 0 if i == 0 else ra[i - 1]
            na = 0 if i == la - 1 else ra[i + 1]
            dpa = d_mat[pa]
            dna = d_mat[na]
            old_a = dpa[u] + du[na]

            for r_b in range(r_a + 1, num_routes):
                rb = routes[r_b]
                lb = len(rb)
                load_b = loads[r_b]
                for j in range(lb):
                    v = rb[j]
                    q_v = demands[v]
                    if load_a - q_u + q_v > capacity + 1e-9:
                        continue
                    if load_b - q_v + q_u > capacity + 1e-9:
                        continue
                    pb = 0 if j == 0 else rb[j - 1]
                    nb = 0 if j == lb - 1 else rb[j + 1]
                    dv = d_mat[v]
                    checked += 1
                    delta_a = (dpa[v] + dv[na]) - old_a
                    delta_b = (d_mat[pb][u] + du[nb]) - (d_mat[pb][v] + dv[nb])
                    delta = delta_a + delta_b
                    if delta < -1e-12:
                        before = compute_routes_cost(routes, d_mat) if verify_deltas else 0.0
                        ra[i] = v
                        rb[j] = u
                        loads[r_a] = load_a - q_u + q_v
                        loads[r_b] = load_b - q_v + q_u
                        if verify_deltas:
                            after = compute_routes_cost(routes, d_mat)
                            if abs((after - before) - delta) > 1e-7:
                                raise AssertionError(
                                    f"Swap delta mismatch: predicted={delta}, actual={after - before}"
                                )
                        return True, 1, checked, delta, None
    return False, 0, checked, 0.0, None


def _two_opt_star_pass(
    routes: list[list[int]],
    loads: list[float],
    demands: list[float],
    capacity: float,
    d_mat: list[list[float]],
    *,
    verify_deltas: bool = False,
    cancel_flag: Any = None,
    deadline: float | None = None,
) -> tuple[bool, int, int, float, str | None]:
    """Perform one first-improvement inter-route 2-opt* pass (Potvin & Rousseau 1995)."""
    checked = 0
    num_routes = len(routes)
    if num_routes < 2:
        return False, 0, 0, 0.0, None

    prefixes: list[list[float]] = []
    for r in routes:
        pref = [0.0]
        acc = 0.0
        for c in r:
            acc += demands[c]
            pref.append(acc)
        prefixes.append(pref)

    for r_a in range(num_routes):
        ra = routes[r_a]
        la = len(ra)
        load_a = loads[r_a]
        pref_a = prefixes[r_a]
        for r_b in range(r_a + 1, num_routes):
            reason = _stop_reason(cancel_flag, deadline)
            if reason is not None:
                return False, 0, checked, 0.0, reason
            rb = routes[r_b]
            lb = len(rb)
            load_b = loads[r_b]
            pref_b = prefixes[r_b]

            for i in range(la + 1):
                p_a = pref_a[i]
                s_a = load_a - p_a
                u_a = 0 if i == 0 else ra[i - 1]
                v_a = 0 if i == la else ra[i]
                d_ua_va = d_mat[u_a][v_a]
                du_a = d_mat[u_a]
                dv_a = d_mat[v_a]

                for j in range(lb + 1):
                    u_b = 0 if j == 0 else rb[j - 1]
                    v_b = 0 if j == lb else rb[j]
                    old_cost = d_ua_va + d_mat[u_b][v_b]
                    p_b = pref_b[j]
                    s_b = load_b - p_b

                    # Variant 1: A1 + B2 and B1 + A2 (direct suffix exchange)
                    if not ((i == 0 and j == 0) or (i == la and j == lb)):
                        if p_a + s_b <= capacity + 1e-9 and p_b + s_a <= capacity + 1e-9:
                            checked += 1
                            delta = (du_a[v_b] + d_mat[u_b][v_a]) - old_cost
                            if delta < -1e-12:
                                before = compute_routes_cost(routes, d_mat) if verify_deltas else 0.0
                                new_a = ra[:i] + rb[j:]
                                new_b = rb[:j] + ra[i:]
                                routes[r_a] = new_a
                                loads[r_a] = p_a + s_b
                                routes[r_b] = new_b
                                loads[r_b] = p_b + s_a
                                for k in (r_b, r_a):
                                    if not routes[k]:
                                        routes.pop(k)
                                        loads.pop(k)
                                if verify_deltas:
                                    after = compute_routes_cost(routes, d_mat)
                                    if abs((after - before) - delta) > 1e-7:
                                        raise AssertionError(
                                            f"2-opt* direct delta mismatch: predicted={delta}, actual={after - before}"
                                        )
                                return True, 1, checked, delta, None

                    # Variant 2: A1 + rev(B1) and rev(A2) + B2 (inverted join)
                    if not ((i == 0 and j == lb) or (i == la and j == 0)):
                        if p_a + p_b <= capacity + 1e-9 and s_a + s_b <= capacity + 1e-9:
                            checked += 1
                            delta = (du_a[u_b] + dv_a[v_b]) - old_cost
                            if delta < -1e-12:
                                before = compute_routes_cost(routes, d_mat) if verify_deltas else 0.0
                                new_a = ra[:i] + rb[:j][::-1]
                                new_b = ra[i:][::-1] + rb[j:]
                                routes[r_a] = new_a
                                loads[r_a] = p_a + p_b
                                routes[r_b] = new_b
                                loads[r_b] = s_a + s_b
                                for k in (r_b, r_a):
                                    if not routes[k]:
                                        routes.pop(k)
                                        loads.pop(k)
                                if verify_deltas:
                                    after = compute_routes_cost(routes, d_mat)
                                    if abs((after - before) - delta) > 1e-7:
                                        raise AssertionError(
                                            f"2-opt* inverted delta mismatch: predicted={delta}, actual={after - before}"
                                        )
                                return True, 1, checked, delta, None
    return False, 0, checked, 0.0, None


def apply_local_search(
    instance: Instance,
    routes: Sequence[Sequence[int]],
    cost_matrix: np.ndarray | None = None,
    *,
    mode: LocalSearchMode = "2opt_relocate_swap",
    verify_deltas: bool = False,
    max_passes: int = 200,
    cancel_flag: Any = None,
    deadline: float | None = None,
) -> LocalSearchResult:
    """Apply capacity-preserving exact-delta local search to a feasible CVRP route set."""
    dist = cost_matrix if cost_matrix is not None else compute_cost_matrix(instance)
    if not np.allclose(dist, dist.T, rtol=0.0, atol=1e-9):
        raise ValueError("Local search exact delta assumes a symmetric cost matrix")

    d_mat: list[list[float]] = dist.tolist()
    work_routes = [list(r) for r in routes if len(r) > 0]
    before_cost = compute_routes_cost(work_routes, d_mat)
    if mode == "none" or instance.n_customers <= 1 or not work_routes:
        return LocalSearchResult(
            routes=work_routes,
            before_cost=before_cost,
            after_cost=before_cost,
            moves_accepted=0,
            moves_checked=0,
            improved=False,
            cancelled=False,
        )

    demands = instance.demands_array().tolist()
    capacity = float(instance.capacity)
    loads = [float(math.fsum(demands[c] for c in r)) for r in work_routes]

    moves_accepted = 0
    moves_checked = 0
    cancelled = False
    timed_out = False

    use_relocate = mode in ("2opt_relocate", "2opt_relocate_swap", "2opt_relocate_swap_star")
    use_swap = mode in ("2opt_relocate_swap", "2opt_relocate_swap_star")
    use_star = mode == "2opt_relocate_swap_star"

    for _ in range(max_passes):
        reason = _stop_reason(cancel_flag, deadline)
        if reason == "cancel":
            cancelled = True
            break
        if reason == "deadline":
            timed_out = True
            break

        pass_improved = False

        # 1. Intra-route 2-opt on every route
        for r_idx in range(len(work_routes)):
            before_r = compute_routes_cost([work_routes[r_idx]], d_mat) if verify_deltas else 0.0
            imp, m_cnt, c_cnt, d_val, stop_reason = _two_opt_route(
                work_routes[r_idx],
                d_mat,
                cancel_flag=cancel_flag,
                deadline=deadline,
            )
            moves_accepted += m_cnt
            moves_checked += c_cnt
            if imp:
                pass_improved = True
                if verify_deltas:
                    after_r = compute_routes_cost([work_routes[r_idx]], d_mat)
                    if abs((after_r - before_r) - d_val) > 1e-7:
                        raise AssertionError(
                            f"2-opt delta mismatch: predicted={d_val}, actual={after_r - before_r}"
                        )
            if stop_reason == "cancel":
                cancelled = True
                break
            if stop_reason == "deadline":
                timed_out = True
                break
        if cancelled or timed_out:
            break

        # 2. Inter-route relocate (1-0)
        if use_relocate:
            imp, m_cnt, c_cnt, _, stop_reason = _relocate_pass(
                work_routes,
                loads,
                demands,
                capacity,
                d_mat,
                verify_deltas=verify_deltas,
                cancel_flag=cancel_flag,
                deadline=deadline,
            )
            moves_accepted += m_cnt
            moves_checked += c_cnt
            if stop_reason == "cancel":
                cancelled = True
                break
            if stop_reason == "deadline":
                timed_out = True
                break
            if imp:
                pass_improved = True
                continue

        # 3. Inter-route swap (1-1)
        if use_swap:
            imp, m_cnt, c_cnt, _, stop_reason = _swap_pass(
                work_routes,
                loads,
                demands,
                capacity,
                d_mat,
                verify_deltas=verify_deltas,
                cancel_flag=cancel_flag,
                deadline=deadline,
            )
            moves_accepted += m_cnt
            moves_checked += c_cnt
            if stop_reason == "cancel":
                cancelled = True
                break
            if stop_reason == "deadline":
                timed_out = True
                break
            if imp:
                pass_improved = True
                continue

        # 4. Inter-route 2-opt* (tail exchange)
        if use_star:
            imp, m_cnt, c_cnt, _, stop_reason = _two_opt_star_pass(
                work_routes,
                loads,
                demands,
                capacity,
                d_mat,
                verify_deltas=verify_deltas,
                cancel_flag=cancel_flag,
                deadline=deadline,
            )
            moves_accepted += m_cnt
            moves_checked += c_cnt
            if stop_reason == "cancel":
                cancelled = True
                break
            if stop_reason == "deadline":
                timed_out = True
                break
            if imp:
                pass_improved = True
                continue

        if not pass_improved:
            break

    after_cost = compute_routes_cost(work_routes, d_mat)
    return LocalSearchResult(
        routes=work_routes,
        before_cost=before_cost,
        after_cost=after_cost,
        moves_accepted=moves_accepted,
        moves_checked=moves_checked,
        improved=after_cost < before_cost - 1e-12,
        cancelled=cancelled,
        timed_out=timed_out,
    )
