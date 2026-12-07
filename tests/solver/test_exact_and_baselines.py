from __future__ import annotations

import math

import numpy as np

from solver.baselines import clarke_wright_savings, nearest_feasible_neighbor
from solver.distances import compute_cost_matrix
from solver.exact import solve_cvrp_milp_exact, solve_exact_dp
from solver.fixtures import (
    make_fixed_fleet_packing_infeasible_instance,
    make_tiny_clustered_instance,
    make_worked_example_instance,
    make_zero_distance_instance,
)
from solver.schemas import FleetPolicy, Instance
from solver.validator import validate_solution


def _make_random_tiny_instance(seed: int, n: int, *, fixed_k: int | None = None, zero_demand_idx: int | None = None) -> Instance:
    rng = np.random.default_rng(seed)
    raw = [{"original_id": 1, "x": 0.0, "y": 0.0, "demand": 0}]
    for i in range(1, n + 1):
        dem = 0 if i == zero_demand_idx else int(rng.integers(1, 6))
        raw.append(
            {
                "original_id": i + 1,
                "x": float(rng.integers(-20, 21)),
                "y": float(rng.integers(-20, 21)),
                "demand": dem,
            }
        )
    policy = (
        FleetPolicy(mode="fixed_max", max_vehicles=fixed_k)
        if fixed_k is not None
        else FleetPolicy(mode="unrestricted")
    )
    return Instance.from_raw(
        instance_id=f"rand-tiny-{seed}-n{n}",
        name=f"Random Tiny {seed}",
        raw_nodes=raw,
        depot_id=1,
        capacity=10.0,
        fleet_policy=policy,
    )


def test_exact_dp_matches_highs_milp_on_diverse_tiny_instances() -> None:
    instances: list[Instance] = [
        make_worked_example_instance(),
        make_tiny_clustered_instance(),
        make_tiny_clustered_instance(max_vehicles=3),
        make_zero_distance_instance(),
        # Full truckload demand == Q
        Instance.from_raw(
            instance_id="demand-eq-q",
            name="Demand == Q",
            raw_nodes=[
                {"original_id": 0, "x": 0.0, "y": 0.0, "demand": 0},
                {"original_id": 1, "x": 3.0, "y": 4.0, "demand": 10},
                {"original_id": 2, "x": 6.0, "y": 0.0, "demand": 5},
                {"original_id": 3, "x": 7.0, "y": 1.0, "demand": 5},
                {"original_id": 4, "x": -3.0, "y": 4.0, "demand": 10},
            ],
            depot_id=0,
            capacity=10.0,
        ),
        # Explicit symmetric matrix
        Instance.from_raw(
            instance_id="explicit-tiny-5",
            name="Explicit Tiny 5",
            raw_nodes=[
                {"original_id": "D", "demand": 0},
                {"original_id": "A", "demand": 4},
                {"original_id": "B", "demand": 4},
                {"original_id": "C", "demand": 3},
                {"original_id": "E", "demand": 5},
            ],
            depot_id="D",
            capacity=8.0,
            edge_weight_type="EXPLICIT",
            explicit_matrix=[
                [0, 4, 5, 7, 8],
                [4, 0, 2, 6, 9],
                [5, 2, 0, 5, 8],
                [7, 6, 5, 0, 3],
                [8, 9, 8, 3, 0],
            ],
        ),
        # Zero-demand customer MTZ subtour guard check
        _make_random_tiny_instance(seed=99, n=6, zero_demand_idx=3),
    ]

    for seed in (10, 20, 30, 40):
        instances.append(_make_random_tiny_instance(seed=seed, n=7))

    for inst in instances:
        dp_rep, dp_sol, dp_status = solve_exact_dp(inst)
        milp_rep, milp_sol, milp_status = solve_cvrp_milp_exact(inst)

        assert dp_status == "feasible", f"{inst.id}: DP status {dp_status}"
        assert milp_status == "feasible", f"{inst.id}: MILP status {milp_status}"
        assert dp_rep.valid and dp_sol is not None
        assert milp_rep.valid and milp_sol is not None
        assert math.isclose(dp_sol.cost, milp_sol.cost, rel_tol=0.0, abs_tol=1e-6), (
            f"{inst.id}: DP cost {dp_sol.cost} != MILP cost {milp_sol.cost}"
        )


def test_exact_dp_and_milp_prove_fixed_fleet_packing_infeasible() -> None:
    inst = make_fixed_fleet_packing_infeasible_instance()
    dp_rep, dp_sol, dp_status = solve_exact_dp(inst)
    milp_rep, milp_sol, milp_status = solve_cvrp_milp_exact(inst)

    assert dp_status == "proven_infeasible"
    assert dp_sol is None
    assert not dp_rep.valid

    assert milp_status == "proven_infeasible"
    assert milp_sol is None
    assert not milp_rep.valid


def test_baselines_valid_and_clarke_wright_route_reversals() -> None:
    inst = make_worked_example_instance()
    _, opt_sol, _ = solve_exact_dp(inst)
    assert opt_sol is not None

    nn_routes, nn_err = nearest_feasible_neighbor(inst)
    assert nn_err is None and nn_routes is not None
    nn_rep, nn_sol = validate_solution(inst, nn_routes)
    assert nn_rep.valid and nn_sol is not None
    assert nn_sol.cost >= opt_sol.cost - 1e-9

    cw_routes, cw_err = clarke_wright_savings(inst)
    assert cw_err is None and cw_routes is not None
    cw_rep, cw_sol = validate_solution(inst, cw_routes)
    assert cw_rep.valid and cw_sol is not None
    assert cw_sol.cost >= opt_sol.cost - 1e-9


def test_clarke_wright_orientation_reversal_exactness() -> None:
    # Line geometry requiring route reversal during Clarke-Wright parallel merge
    inst = Instance.from_raw(
        instance_id="cw-orient",
        name="CW Orientation",
        raw_nodes=[
            {"original_id": 0, "x": 0.0, "y": 0.0, "demand": 0},
            {"original_id": 1, "x": 10.0, "y": 0.0, "demand": 3},
            {"original_id": 2, "x": 9.0, "y": 0.0, "demand": 3},
            {"original_id": 3, "x": 8.0, "y": 0.0, "demand": 3},
            {"original_id": 4, "x": 7.0, "y": 0.0, "demand": 3},
        ],
        depot_id=0,
        capacity=12.0,
    )
    cw_routes, cw_err = clarke_wright_savings(inst)
    assert cw_err is None and cw_routes is not None
    rep, sol = validate_solution(inst, cw_routes)
    assert rep.valid and sol is not None
    # Optimal single round trip 0 -> 7 -> 8 -> 9 -> 10 -> 0 = 20
    assert sol.cost == 20.0
    assert sol.vehicle_count == 1


def test_baselines_report_fixed_fleet_packing_failure_cleanly() -> None:
    inst = make_fixed_fleet_packing_infeasible_instance()
    nn_routes, nn_err = nearest_feasible_neighbor(inst)
    assert nn_routes is None and nn_err is not None

    cw_routes, cw_err = clarke_wright_savings(inst)
    assert cw_routes is None and cw_err is not None
