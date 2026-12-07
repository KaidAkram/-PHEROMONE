from __future__ import annotations

import numpy as np
import pytest

from solver.distances import compute_cost_matrix
from solver.fixtures import (
    make_empty_instance,
    make_fixed_fleet_packing_infeasible_instance,
    make_infeasible_demand_instance,
    make_worked_example_instance,
)
from solver.schemas import FleetPolicy
from solver.validator import (
    check_necessary_feasibility,
    routes_with_depot,
    strip_depot_endpoints,
    validate_solution,
)


def test_validate_solution_accepts_valid_routes_and_recomputes_cost() -> None:
    inst = make_worked_example_instance()
    # Customers 1,2 (demand 8 <= 10), 3 (demand 3), 4,5 (demand 8 <= 10), 6 (demand 4)
    routes = [[1, 2, 3], [4, 5], [6]]
    # Note: route [1,2,3] has load 4+4+3=11 > 10, so split cleanly:
    routes = [[1, 2], [3], [4, 5], [6]]
    report, sol = validate_solution(inst, routes)
    assert report.valid is True
    assert report.customer_coverage_ok is True
    assert report.capacity_ok is True
    assert report.fleet_ok is True
    assert sol is not None
    assert sol.vehicle_count == 4
    assert sol.cost == report.recomputed_cost
    assert sol.routes[0].original_stops == [101, 102]
    assert routes_with_depot(routes) == [[0, 1, 2, 0], [0, 3, 0], [0, 4, 5, 0], [0, 6, 0]]


def test_validator_rejects_missing_and_duplicate_customers() -> None:
    inst = make_worked_example_instance()

    # Missing customer 6
    rep_miss, sol_miss = validate_solution(inst, [[1, 2], [3], [4, 5]])
    assert rep_miss.valid is False
    assert rep_miss.customer_coverage_ok is False
    assert sol_miss is None
    assert any("Missing customer" in e for e in rep_miss.errors)

    # Duplicate customer 2
    rep_dup, sol_dup = validate_solution(inst, [[1, 2], [2, 3], [4, 5], [6]])
    assert rep_dup.valid is False
    assert rep_dup.customer_coverage_ok is False
    assert sol_dup is None
    assert any("Duplicate" in e for e in rep_dup.errors)


def test_validator_rejects_capacity_violation() -> None:
    inst = make_worked_example_instance()
    # [1, 2, 3] demand = 4 + 4 + 3 = 11 > 10
    rep, sol = validate_solution(inst, [[1, 2, 3], [4, 5], [6]])
    assert rep.valid is False
    assert rep.capacity_ok is False
    assert sol is None
    assert any("exceeds vehicle capacity" in e for e in rep.errors)


def test_validator_rejects_internal_depot_and_empty_routes() -> None:
    inst = make_worked_example_instance()

    rep_depot, sol_depot = validate_solution(inst, [[1, 0, 2], [3], [4, 5], [6]])
    assert rep_depot.valid is False
    assert rep_depot.customer_coverage_ok is False
    assert sol_depot is None
    assert any("internal depot" in e for e in rep_depot.errors)

    rep_empty, sol_empty = validate_solution(inst, [[1, 2], [], [3], [4, 5], [6]])
    assert rep_empty.valid is False
    assert rep_empty.customer_coverage_ok is False
    assert sol_empty is None
    assert any("empty" in e for e in rep_empty.errors)

    with pytest.raises(ValueError, match="Internal depot"):
        strip_depot_endpoints([0, 1, 0, 2, 0])


def test_validator_rejects_fleet_overflow_and_cost_mismatch() -> None:
    inst = make_worked_example_instance().model_copy(
        update={"fleet_policy": FleetPolicy(mode="fixed_max", max_vehicles=3)}
    )
    # 4 routes violates max_vehicles=3
    rep_fleet, sol_fleet = validate_solution(inst, [[1, 2], [3], [4, 5], [6]])
    assert rep_fleet.valid is False
    assert rep_fleet.fleet_ok is False
    assert sol_fleet is None
    assert any("max_vehicles" in e for e in rep_fleet.errors)

    # Valid 3 routes: [1, 2], [3, 4], [5, 6] (loads 8, 8, 7 <= 10) with wrong claimed_cost
    rep_cost, sol_cost = validate_solution(inst, [[1, 2], [3, 4], [5, 6]], claimed_cost=1.0)
    assert rep_cost.valid is False
    assert sol_cost is None
    assert any("mismatches recomputed cost" in e for e in rep_cost.errors)

    # Tampered distance matrix rejected
    bad_mat = compute_cost_matrix(inst)
    bad_mat[0, 1] += 100.0
    bad_mat[1, 0] += 100.0
    rep_mat, sol_mat = validate_solution(inst, [[1, 2], [3, 4], [5, 6]], dist_matrix=bad_mat)
    assert rep_mat.valid is False
    assert sol_mat is None


def test_necessary_feasibility_and_empty_instance() -> None:
    empty = make_empty_instance()
    assert check_necessary_feasibility(empty) == []
    rep, sol = validate_solution(empty, [])
    assert rep.valid is True
    assert sol is not None
    assert sol.cost == 0.0
    assert sol.vehicle_count == 0

    infeas_dem = make_infeasible_demand_instance()
    reasons = check_necessary_feasibility(infeas_dem)
    assert len(reasons) == 1
    assert "exceeds capacity" in reasons[0]

    # Sum of demands = 18 <= 2 * 10 = 20, so necessary check passes even though bin-packing fails
    pack_infeas = make_fixed_fleet_packing_infeasible_instance()
    assert check_necessary_feasibility(pack_infeas) == []
