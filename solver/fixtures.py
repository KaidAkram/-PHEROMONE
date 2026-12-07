from __future__ import annotations

from solver.schemas import BKSInfo, FleetPolicy, Instance


def make_worked_example_instance() -> Instance:
    """Deterministic 6-customer synthetic EUC_2D CVRP instance for teaching and smoke tests."""
    return Instance.from_raw(
        instance_id="synthetic-worked-6",
        name="Synthetic Worked Example (n=6, Q=10)",
        source="synthetic",
        raw_nodes=[
            {"original_id": 100, "x": 0.0, "y": 0.0, "demand": 0},
            {"original_id": 101, "x": 3.0, "y": 4.0, "demand": 4},
            {"original_id": 102, "x": 6.0, "y": 4.0, "demand": 4},
            {"original_id": 103, "x": 5.0, "y": 0.0, "demand": 3},
            {"original_id": 104, "x": -4.0, "y": 3.0, "demand": 5},
            {"original_id": 105, "x": -7.0, "y": 1.0, "demand": 3},
            {"original_id": 106, "x": -3.0, "y": -2.0, "demand": 4},
        ],
        depot_id=100,
        capacity=10.0,
        fleet_policy=FleetPolicy(mode="unrestricted"),
        bks=BKSInfo(comparable=True),
    )


def make_tiny_clustered_instance(max_vehicles: int | None = None) -> Instance:
    """8-customer two-cluster synthetic EUC_2D instance."""
    policy = (
        FleetPolicy(mode="fixed_max", max_vehicles=max_vehicles)
        if max_vehicles is not None
        else FleetPolicy(mode="unrestricted")
    )
    return Instance.from_raw(
        instance_id="synthetic-cluster-8",
        name="Synthetic Two-Cluster (n=8, Q=12)",
        source="synthetic",
        raw_nodes=[
            {"original_id": "depot", "x": 0.0, "y": 0.0, "demand": 0},
            {"original_id": "E1", "x": 10.0, "y": 1.0, "demand": 3},
            {"original_id": "E2", "x": 12.0, "y": 3.0, "demand": 4},
            {"original_id": "E3", "x": 13.0, "y": -1.0, "demand": 5},
            {"original_id": "E4", "x": 9.0, "y": -2.0, "demand": 4},
            {"original_id": "W1", "x": -10.0, "y": 2.0, "demand": 4},
            {"original_id": "W2", "x": -12.0, "y": 4.0, "demand": 3},
            {"original_id": "W3", "x": -13.0, "y": -1.0, "demand": 5},
            {"original_id": "W4", "x": -9.0, "y": -3.0, "demand": 4},
        ],
        depot_id="depot",
        capacity=12.0,
        fleet_policy=policy,
    )


def make_zero_distance_instance() -> Instance:
    """Synthetic instance with coincident customers (zero distance edges)."""
    return Instance.from_raw(
        instance_id="synthetic-zero-dist-4",
        name="Synthetic Coincident Points (n=4, Q=10)",
        source="synthetic",
        raw_nodes=[
            {"original_id": 1, "x": 0.0, "y": 0.0, "demand": 0},
            {"original_id": 2, "x": 5.0, "y": 0.0, "demand": 4},
            {"original_id": 3, "x": 5.0, "y": 0.0, "demand": 4},
            {"original_id": 4, "x": 0.0, "y": 0.0, "demand": 3},
            {"original_id": 5, "x": -4.0, "y": 3.0, "demand": 5},
        ],
        depot_id=1,
        capacity=10.0,
    )


def make_empty_instance() -> Instance:
    """Depot-only instance (n=0 customers)."""
    return Instance.from_raw(
        instance_id="synthetic-empty-0",
        name="Synthetic Empty (n=0, Q=10)",
        source="synthetic",
        raw_nodes=[{"original_id": 1, "x": 0.0, "y": 0.0, "demand": 0}],
        depot_id=1,
        capacity=10.0,
    )


def make_single_customer_instance() -> Instance:
    """Single-customer instance (n=1)."""
    return Instance.from_raw(
        instance_id="synthetic-single-1",
        name="Synthetic Single Customer (n=1, Q=10)",
        source="synthetic",
        raw_nodes=[
            {"original_id": 1, "x": 0.0, "y": 0.0, "demand": 0},
            {"original_id": 2, "x": 3.0, "y": 4.0, "demand": 10},
        ],
        depot_id=1,
        capacity=10.0,
    )


def make_infeasible_demand_instance() -> Instance:
    """Instance where a customer demand exceeds vehicle capacity Q."""
    return Instance.from_raw(
        instance_id="synthetic-infeasible-demand",
        name="Synthetic Infeasible Demand",
        source="synthetic",
        raw_nodes=[
            {"original_id": 1, "x": 0.0, "y": 0.0, "demand": 0},
            {"original_id": 2, "x": 2.0, "y": 0.0, "demand": 11},
            {"original_id": 3, "x": 4.0, "y": 0.0, "demand": 3},
        ],
        depot_id=1,
        capacity=10.0,
    )


def make_fixed_fleet_packing_infeasible_instance() -> Instance:
    """Instance passing sum(demands) <= K*Q (18 <= 20) yet impossible to pack in K=2 vehicles."""
    return Instance.from_raw(
        instance_id="synthetic-packing-infeasible",
        name="Synthetic Fixed-Fleet Bin-Packing Infeasible",
        source="synthetic",
        raw_nodes=[
            {"original_id": 1, "x": 0.0, "y": 0.0, "demand": 0},
            {"original_id": 2, "x": 3.0, "y": 0.0, "demand": 6},
            {"original_id": 3, "x": 0.0, "y": 3.0, "demand": 6},
            {"original_id": 4, "x": -3.0, "y": 0.0, "demand": 6},
        ],
        depot_id=1,
        capacity=10.0,
        fleet_policy=FleetPolicy(mode="fixed_max", max_vehicles=2),
    )


_BUILTIN_BUILDERS = {
    "worked-6": make_worked_example_instance,
    "cluster-8": make_tiny_clustered_instance,
    "zero-dist-4": make_zero_distance_instance,
    "empty-0": make_empty_instance,
    "single-1": make_single_customer_instance,
    "infeasible-demand": make_infeasible_demand_instance,
    "packing-infeasible": make_fixed_fleet_packing_infeasible_instance,
}


def get_builtin_instance(name: str) -> Instance:
    if name not in _BUILTIN_BUILDERS:
        raise KeyError(
            f"Unknown built-in fixture {name!r}; available: {sorted(_BUILTIN_BUILDERS)}"
        )
    return _BUILTIN_BUILDERS[name]()
