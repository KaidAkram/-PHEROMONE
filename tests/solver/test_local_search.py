from __future__ import annotations

import numpy as np

from solver.distances import compute_cost_matrix
from solver.local_search import apply_local_search, compute_routes_cost
from solver.schemas import FleetPolicy, Instance
from solver.validator import validate_solution


def test_two_opt_uncrosses_route_with_exact_delta() -> None:
    # Rectangle (0,0) -> (0,10) -> (10,0) -> (10,10) -> (0,0) has a crossing diagonal
    inst = Instance.from_raw(
        instance_id="ls-2opt",
        name="LS 2-opt Crossed",
        raw_nodes=[
            {"original_id": 0, "x": 0.0, "y": 0.0, "demand": 0},
            {"original_id": 1, "x": 0.0, "y": 10.0, "demand": 2},
            {"original_id": 2, "x": 10.0, "y": 0.0, "demand": 2},
            {"original_id": 3, "x": 10.0, "y": 10.0, "demand": 2},
        ],
        depot_id=0,
        capacity=10.0,
    )
    # Crossed order: 0 -> 1(0,10) -> 2(10,0) -> 3(10,10) -> 0
    crossed = [[1, 2, 3]]
    dist = compute_cost_matrix(inst)
    before = compute_routes_cost(crossed, dist)
    res = apply_local_search(inst, crossed, dist, mode="2opt", verify_deltas=True)
    assert res.improved is True
    assert res.after_cost < before
    assert res.after_cost == 40.0  # perimeter of 10x10 square
    rep, sol = validate_solution(inst, res.routes)
    assert rep.valid and sol is not None
    assert sol.cost == 40.0


def test_relocate_removes_empty_route_and_preserves_capacity() -> None:
    # Route [1, 2] and singleton route [3] near customer 2: relocate 3 into [1, 2, 3]
    inst = Instance.from_raw(
        instance_id="ls-relocate",
        name="LS Relocate",
        raw_nodes=[
            {"original_id": 0, "x": 0.0, "y": 0.0, "demand": 0},
            {"original_id": 1, "x": 5.0, "y": 0.0, "demand": 3},
            {"original_id": 2, "x": 10.0, "y": 0.0, "demand": 3},
            {"original_id": 3, "x": 11.0, "y": 0.0, "demand": 3},
        ],
        depot_id=0,
        capacity=10.0,
    )
    dist = compute_cost_matrix(inst)
    res = apply_local_search(inst, [[1, 2], [3]], dist, mode="2opt_relocate", verify_deltas=True)
    assert res.improved is True
    assert res.routes == [[1, 2, 3]]
    assert res.after_cost == 22.0
    rep, sol = validate_solution(inst, res.routes)
    assert rep.valid and sol is not None
    assert sol.vehicle_count == 1


def test_swap_improves_cross_route_without_violating_capacity() -> None:
    # Route 1 has (1 at x=-10, q=6) and (2 at x=+10, q=4)
    # Route 2 has (3 at x=+11, q=4) and (4 at x=-11, q=6)
    # Capacity=10 -> neither 1 nor 4 can relocate, only swap(2, 4) or swap(1, 3) works!
    inst = Instance.from_raw(
        instance_id="ls-swap",
        name="LS Swap",
        raw_nodes=[
            {"original_id": 0, "x": 0.0, "y": 0.0, "demand": 0},
            {"original_id": 1, "x": -10.0, "y": 0.0, "demand": 6},
            {"original_id": 2, "x": 10.0, "y": 0.0, "demand": 4},
            {"original_id": 3, "x": 11.0, "y": 0.0, "demand": 4},
            {"original_id": 4, "x": -11.0, "y": 0.0, "demand": 6},
        ],
        depot_id=0,
        capacity=10.0,
        fleet_policy=FleetPolicy(mode="fixed_max", max_vehicles=2),
    )
    dist = compute_cost_matrix(inst)
    # Initial routes mix west & east: [1, 2] (load 10), [3, 4] (load 10)
    # Wait: if swapped (1, 3) -> [3, 2] load=8 <= 10, [1, 4] load=12 > 10 (invalid!).
    # Wait: make demands [5, 5, 5, 5] with Q=10 so swap is capacity-feasible!
    inst_eq = Instance.from_raw(
        instance_id="ls-swap-eq",
        name="LS Swap Eq",
        raw_nodes=[
            {"original_id": 0, "x": 0.0, "y": 0.0, "demand": 0},
            {"original_id": 1, "x": -10.0, "y": 0.0, "demand": 5},
            {"original_id": 2, "x": 10.0, "y": 0.0, "demand": 5},
            {"original_id": 3, "x": 11.0, "y": 0.0, "demand": 5},
            {"original_id": 4, "x": -11.0, "y": 0.0, "demand": 5},
        ],
        depot_id=0,
        capacity=10.0,
        fleet_policy=FleetPolicy(mode="fixed_max", max_vehicles=2),
    )
    dist_eq = compute_cost_matrix(inst_eq)
    res_rel = apply_local_search(inst_eq, [[1, 2], [3, 4]], dist_eq, mode="2opt_relocate", verify_deltas=True)
    # Relocate cannot move anything since both routes are at 10/10 capacity
    assert res_rel.improved is False

    res_swap = apply_local_search(inst_eq, [[1, 2], [3, 4]], dist_eq, mode="2opt_relocate_swap", verify_deltas=True)
    assert res_swap.improved is True
    assert res_swap.after_cost == 44.0  # [-10,-11] cost 22 + [10,11] cost 22
    rep, sol = validate_solution(inst_eq, res_swap.routes)
    assert rep.valid and sol is not None


def test_local_search_randomized_delta_and_feasibility_property() -> None:
    rng = np.random.default_rng(12345)
    for trial in range(25):
        n = int(rng.integers(5, 14))
        cap = 15.0
        raw = [{"original_id": 0, "x": 0.0, "y": 0.0, "demand": 0}]
        for i in range(1, n + 1):
            raw.append(
                {
                    "original_id": i,
                    "x": float(rng.integers(-25, 26)),
                    "y": float(rng.integers(-25, 26)),
                    "demand": int(rng.integers(1, 8)),
                }
            )
        inst = Instance.from_raw(
            instance_id=f"ls-prop-{trial}",
            name=f"LS Prop {trial}",
            raw_nodes=raw,
            depot_id=0,
            capacity=cap,
        )
        dist = compute_cost_matrix(inst)
        # Random valid permutation partitioned greedily by capacity
        perm = rng.permutation(np.arange(1, n + 1)).tolist()
        init_routes: list[list[int]] = []
        cur: list[int] = []
        load = 0.0
        for c in perm:
            q = inst.nodes[c].demand
            if load + q > cap:
                init_routes.append(cur)
                cur = [c]
                load = q
            else:
                cur.append(c)
                load += q
        if cur:
            init_routes.append(cur)

        for mode in ("2opt", "2opt_relocate", "2opt_relocate_swap", "2opt_relocate_swap_star"):
            res = apply_local_search(
                inst,
                init_routes,
                dist,
                mode=mode,  # type: ignore[arg-type]
                verify_deltas=True,
            )
            assert res.after_cost <= res.before_cost + 1e-12
            rep, sol = validate_solution(inst, res.routes, dist_matrix=dist, claimed_cost=res.after_cost)
            assert rep.valid and sol is not None
            assert sol.vehicle_count <= len(init_routes)


def test_two_opt_star_untangles_crossed_route_tails_with_exact_delta() -> None:
    # Two horizontal corridors crossed vertically: (0 -> 1(10,0) -> 3(20,10) -> 0) and (0 -> 2(10,10) -> 4(20,0) -> 0)
    inst = Instance.from_raw(
        instance_id="ls-2opt-star",
        name="LS 2-opt* Crossed Tails",
        raw_nodes=[
            {"original_id": 0, "x": 0.0, "y": 5.0, "demand": 0},
            {"original_id": 1, "x": 10.0, "y": 0.0, "demand": 3},
            {"original_id": 2, "x": 10.0, "y": 10.0, "demand": 3},
            {"original_id": 3, "x": 20.0, "y": 10.0, "demand": 3},
            {"original_id": 4, "x": 20.0, "y": 0.0, "demand": 3},
        ],
        depot_id=0,
        capacity=8.0,
    )
    dist = compute_cost_matrix(inst)
    crossed = [[1, 3], [2, 4]]
    before = compute_routes_cost(crossed, dist)
    res = apply_local_search(inst, crossed, dist, mode="2opt_relocate_swap_star", verify_deltas=True)
    assert res.improved is True
    assert res.after_cost < before
    rep, sol = validate_solution(inst, res.routes, dist_matrix=dist, claimed_cost=res.after_cost)
    assert rep.valid and sol is not None
