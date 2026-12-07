from __future__ import annotations

import math

import numpy as np
import pytest
from pydantic import ValidationError

from solver.distances import (
    compute_cost_matrix,
    compute_eta_matrix,
    parse_sol_text,
    parse_vrp_text,
    tsplib_euc_2d,
)
from solver.schemas import FleetPolicy, Instance, RunConfig


def test_tsplib_euc_2d_rounding_vs_bankers_round() -> None:
    # Python round(0.5) == 0, round(2.5) == 2 (bankers), TSPLIB must give 1 and 3
    assert round(0.5) == 0
    assert round(2.5) == 2
    assert tsplib_euc_2d(0.0, 0.0, 0.5, 0.0) == 1
    assert tsplib_euc_2d(0.0, 0.0, 2.5, 0.0) == 3
    assert tsplib_euc_2d(0.0, 0.0, 1.4999, 0.0) == 1
    assert tsplib_euc_2d(0.0, 0.0, 1.5, 0.0) == 2
    assert tsplib_euc_2d(0.0, 0.0, 3.0, 4.0) == 5
    assert tsplib_euc_2d(10.0, 20.0, 10.0, 20.0) == 0


def test_instance_immutability_and_reversible_id_map() -> None:
    inst = Instance.from_raw(
        instance_id="id-map-test",
        name="ID Map Test",
        raw_nodes=[
            {"original_id": "C_A", "x": 1.0, "y": 2.0, "demand": 3},
            {"original_id": "DEPOT_X", "x": 0.0, "y": 0.0, "demand": 0},
            {"original_id": "C_B", "x": 4.0, "y": 5.0, "demand": 2},
        ],
        depot_id="DEPOT_X",
        capacity=10.0,
    )
    assert inst.nodes[0].original_id == "DEPOT_X"
    assert inst.nodes[0].is_depot is True
    assert inst.nodes[1].original_id == "C_A"
    assert inst.nodes[2].original_id == "C_B"
    assert inst.map_to_internal(["C_B", "C_A"]) == [2, 1]
    assert inst.map_to_original([1, 2]) == ["C_A", "C_B"]
    assert inst.id_map.internal_of("DEPOT_X") == 0
    assert inst.id_map.original_of(0) == "DEPOT_X"

    with pytest.raises(ValidationError):
        inst.capacity = 20.0  # type: ignore[misc]


def test_schema_rejects_invalid_inputs() -> None:
    with pytest.raises(ValidationError):
        FleetPolicy(mode="fixed_max", max_vehicles=None)

    with pytest.raises(ValidationError):
        FleetPolicy(mode="unrestricted", max_vehicles=3)

    with pytest.raises(ValidationError):
        Instance.from_raw(
            instance_id="bad-cap",
            name="Bad Cap",
            raw_nodes=[{"original_id": 1, "x": 0.0, "y": 0.0, "demand": 0}],
            depot_id=1,
            capacity=0.0,
        )

    with pytest.raises(ValidationError):
        Instance.from_raw(
            instance_id="bad-depot-demand",
            name="Bad Depot Demand",
            raw_nodes=[{"original_id": 1, "x": 0.0, "y": 0.0, "demand": 2}],
            depot_id=1,
            capacity=10.0,
        )


def test_run_config_canonical_acs_and_hybrid_validation() -> None:
    # Canonical ACS forces alpha=1.0 unless allow_generalized_alpha=True
    cfg = RunConfig(instance_id="x", algorithm="acs", alpha=2.5)
    assert cfg.alpha == 1.0

    cfg_gen = RunConfig(
        instance_id="x", algorithm="acs", alpha=2.5, allow_generalized_alpha=True
    )
    assert cfg_gen.alpha == 2.5

    # Hybrid ACO defaults local_search when omitted, rejects explicit 'none'
    cfg_hyb = RunConfig(instance_id="x", algorithm="hybrid_aco")
    assert cfg_hyb.local_search == "2opt_relocate_swap"
    assert cfg_hyb.alpha == 1.0

    with pytest.raises(ValidationError):
        RunConfig(instance_id="x", algorithm="hybrid_aco", local_search="none")


def test_parse_vrp_euc2d_and_non_default_depot() -> None:
    vrp_text = """
    NAME : toy-euc2d
    TYPE : CVRP
    DIMENSION : 4
    EDGE_WEIGHT_TYPE : EUC_2D
    CAPACITY : 10
    NODE_COORD_SECTION
    10 3.0 4.0
    20 0.0 0.0
    30 0.5 0.0
    40 6.0 8.0
    DEMAND_SECTION
    10 4
    20 0
    30 3
    40 5
    DEPOT_SECTION
    20
    -1
    EOF
    """
    inst = parse_vrp_text(vrp_text)
    assert inst.n_customers == 3
    assert inst.depot_id == 20
    assert inst.nodes[0].original_id == 20
    assert inst.map_to_internal([10, 30, 40]) == [1, 2, 3]
    cost = compute_cost_matrix(inst)
    assert cost.shape == (4, 4)
    assert np.allclose(cost, cost.T)
    assert cost[0, 1] == 5.0
    assert cost[0, 2] == 1.0  # TSPLIB floor(0.5 + 0.5) = 1
    assert cost[0, 3] == 10.0


def test_parse_vrp_explicit_formats_equivalent() -> None:
    base_header = """
    NAME : explicit-toy
    TYPE : CVRP
    DIMENSION : 4
    EDGE_WEIGHT_TYPE : EXPLICIT
    CAPACITY : 10
    """
    tail = """
    DEMAND_SECTION
    1 0
    2 3
    3 4
    4 5
    DEPOT_SECTION
    1
    -1
    EOF
    """
    full = (
        base_header
        + "EDGE_WEIGHT_FORMAT : FULL_MATRIX\nEDGE_WEIGHT_SECTION\n"
        + "0 2 5 7\n2 0 4 6\n5 4 0 3\n7 6 3 0\n"
        + tail
    )
    lower = (
        base_header
        + "EDGE_WEIGHT_FORMAT : LOWER_ROW\nEDGE_WEIGHT_SECTION\n"
        + "2\n5 4\n7 6 3\n"
        + tail
    )
    upper = (
        base_header
        + "EDGE_WEIGHT_FORMAT : UPPER_ROW\nEDGE_WEIGHT_SECTION\n"
        + "2 5 7\n4 6\n3\n"
        + tail
    )
    m_full = compute_cost_matrix(parse_vrp_text(full))
    m_lower = compute_cost_matrix(parse_vrp_text(lower))
    m_upper = compute_cost_matrix(parse_vrp_text(upper))
    assert np.array_equal(m_full, m_lower)
    assert np.array_equal(m_full, m_upper)


def test_parse_vrp_rejects_unsupported_types() -> None:
    bad_ewt = """
    NAME : geo-bad
    TYPE : CVRP
    DIMENSION : 2
    EDGE_WEIGHT_TYPE : GEO
    CAPACITY : 10
    NODE_COORD_SECTION
    1 0 0
    2 1 1
    DEMAND_SECTION
    1 0
    2 5
    DEPOT_SECTION
    1
    -1
    EOF
    """
    with pytest.raises(ValueError, match="Unsupported EDGE_WEIGHT_TYPE"):
        parse_vrp_text(bad_ewt)

    bad_type = bad_ewt.replace("TYPE : CVRP", "TYPE : TSP").replace("GEO", "EUC_2D")
    with pytest.raises(ValueError, match="Unsupported TSPLIB TYPE"):
        parse_vrp_text(bad_type)


def test_eta_matrix_guards_zero_distance_and_diagonal() -> None:
    cost = np.array([[0.0, 0.0, 5.0], [0.0, 0.0, 5.0], [5.0, 5.0, 0.0]])
    eta = compute_eta_matrix(cost, epsilon=1e-6)
    assert eta[0, 0] == 0.0
    assert eta[1, 1] == 0.0
    assert math.isclose(eta[0, 1], 1e6)
    assert math.isclose(eta[0, 2], 0.2)
    assert cost[0, 1] == 0.0  # cost_matrix untouched


def test_parse_sol_text_mapping() -> None:
    vrp_text = """
    NAME : sol-test
    TYPE : CVRP
    DIMENSION : 4
    EDGE_WEIGHT_TYPE : EUC_2D
    CAPACITY : 10
    NODE_COORD_SECTION
    1 0 0
    2 3 4
    3 6 0
    4 0 5
    DEMAND_SECTION
    1 0
    2 4
    3 4
    4 4
    DEPOT_SECTION
    1
    -1
    EOF
    """
    inst = parse_vrp_text(vrp_text)
    sol_text = "Route #1: 1 2\nRoute #2: 3\nCost 25\n"
    routes, cost = parse_sol_text(sol_text, inst)
    assert routes == [[1, 2], [3]]
    assert cost == 25.0


def test_explicit_demand_order_independence_and_side_constraint_rejection() -> None:
    vrp_base = """
    NAME : explicit-order-test
    TYPE : CVRP
    DIMENSION : 3
    EDGE_WEIGHT_TYPE : EXPLICIT
    EDGE_WEIGHT_FORMAT : LOWER_ROW
    CAPACITY : 10
    EDGE_WEIGHT_SECTION
    1
    100 10
    {demands}
    DEPOT_SECTION
    1
    -1
    EOF
    """
    canonical = vrp_base.format(demands="DEMAND_SECTION\n1 0\n2 1\n3 9")
    reordered = vrp_base.format(demands="DEMAND_SECTION\n1 0\n3 9\n2 1")

    inst_can = parse_vrp_text(canonical)
    inst_reo = parse_vrp_text(reordered)

    # Node 2 has demand 1 (cost 1 to depot) and node 3 has demand 9 (cost 100 to depot, 10 to node 2).
    # Optimal partition must match regardless of DEMAND_SECTION line ordering: [0, 2, 3, 0]? No, 1+9=10 -> [2, 3] cost 1+10+100 = 111!
    # Wait: test that explicit_matrix and node demands pair identically by node ID:
    id2_can = inst_can.id_map.internal_of(2)
    id2_reo = inst_reo.id_map.internal_of(2)
    id3_can = inst_can.id_map.internal_of(3)
    id3_reo = inst_reo.id_map.internal_of(3)
    c_can = compute_cost_matrix(inst_can)
    c_reo = compute_cost_matrix(inst_reo)
    assert c_can[0, id2_can] == c_reo[0, id2_reo] == 1.0
    assert c_can[0, id3_can] == c_reo[0, id3_reo] == 100.0
    assert inst_can.nodes[id3_can].demand == inst_reo.nodes[id3_reo].demand == 9.0

    for bad_line in ("DISTANCE : 100\n", "SERVICE_TIME : 5\n"):
        with pytest.raises(ValueError, match="Unsupported non-pure-CVRP"):
            parse_vrp_text(canonical.replace("CAPACITY : 10", f"CAPACITY : 10\n{bad_line}"))

    with pytest.raises(ValueError, match="Unsupported non-pure-CVRP"):
        parse_vrp_text(canonical.replace("EOF", "TIME_WINDOW_SECTION\n1 0 10\nEOF"))


def test_frozen_containers_and_nonfinite_hyperparams_rejected() -> None:
    inst = Instance.from_raw(
        instance_id="freeze-test",
        name="Freeze Test",
        edge_weight_type="EXPLICIT",
        raw_nodes=[
            {"original_id": 1, "x": 0.0, "y": 0.0, "demand": 0},
            {"original_id": 2, "x": 1.0, "y": 0.0, "demand": 2},
        ],
        explicit_matrix=[[0.0, 5.0], [5.0, 0.0]],
        depot_id=1,
        capacity=10.0,
    )
    with pytest.raises(AttributeError):
        inst.nodes.append(inst.nodes[0])  # type: ignore[attr-defined]
    with pytest.raises(TypeError):
        inst.explicit_matrix[0][1] = 999.0  # type: ignore[index]
    with pytest.raises(TypeError):
        inst.id_map.to_internal["x"] = 99  # type: ignore[index]

    for kwargs in (
        {"tau0": float("inf")},
        {"deposit_constant": float("inf")},
        {"tau_min": float("nan")},
        {"tau_max": float("inf")},
        {"time_budget_sec": float("nan")},
    ):
        with pytest.raises(ValidationError):
            RunConfig(instance_id="freeze-test", algorithm="as", **kwargs)  # type: ignore[arg-type]
