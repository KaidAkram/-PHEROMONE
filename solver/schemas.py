from __future__ import annotations

import math
from collections.abc import Mapping
from types import MappingProxyType
from typing import Annotated, Any, Literal, Sequence

import numpy as np
from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    PlainSerializer,
    field_validator,
    model_validator,
)

SCHEMA_VERSION: Literal["1.0"] = "1.0"

AlgorithmName = Literal[
    "nearest_neighbor",
    "clarke_wright",
    "as",
    "acs",
    "mmas",
    "hybrid_aco",
    "exact_dp",
]

LocalSearchMode = Literal[
    "none",
    "2opt",
    "2opt_relocate",
    "2opt_relocate_swap",
    "2opt_relocate_swap_star",
]

RunStatus = Literal[
    "feasible",
    "no_feasible_found",
    "invalid_input",
    "proven_infeasible",
    "cancelled",
    "error",
]

EventType = Literal[
    "run_started",
    "ant_started",
    "candidates_scored",
    "edge_selected",
    "route_closed",
    "ant_finished",
    "local_search_applied",
    "iteration_finished",
    "pheromone_delta",
    "pheromone_snapshot",
    "best_updated",
    "run_finished",
    "run_failed",
    "cancelled",
]


def _check_finite_number(val: float, name: str) -> float:
    if isinstance(val, bool) or not math.isfinite(float(val)):
        raise ValueError(f"{name} must be a finite number, got {val!r}")
    return float(val)


def _check_optional_finite_number(val: float | None, name: str) -> float | None:
    if val is None:
        return None
    return _check_finite_number(val, name)


def _freeze_mapping(val: Mapping[Any, Any]) -> Mapping[Any, Any]:
    if isinstance(val, MappingProxyType):
        return val
    return MappingProxyType(dict(val))


class _FrozenList(list):
    """Read-only list subclass preserving `== list` and JSON serialization while blocking mutation."""

    @staticmethod
    def _immutable(*_args: Any, **_kwargs: Any) -> Any:
        raise TypeError("Frozen schema collection does not support in-place mutation")

    __setitem__ = _immutable  # type: ignore[assignment]
    __delitem__ = _immutable  # type: ignore[assignment]
    append = _immutable  # type: ignore[assignment]
    clear = _immutable  # type: ignore[assignment]
    extend = _immutable  # type: ignore[assignment]
    insert = _immutable  # type: ignore[assignment]
    pop = _immutable  # type: ignore[assignment]
    remove = _immutable  # type: ignore[assignment]
    reverse = _immutable  # type: ignore[assignment]
    sort = _immutable  # type: ignore[assignment]
    __iadd__ = _immutable  # type: ignore[assignment]
    __imul__ = _immutable  # type: ignore[assignment]


def _freeze_list(val: Sequence[Any]) -> _FrozenList:
    if isinstance(val, _FrozenList):
        return val
    return _FrozenList(val)


def _freeze_matrix(val: Sequence[Sequence[float]] | None) -> _FrozenList | None:
    if val is None:
        return None
    return _FrozenList(_FrozenList(float(entry) for entry in row) for row in val)


_FrozenStrIntMap = Annotated[
    dict[str, int],
    AfterValidator(_freeze_mapping),
    PlainSerializer(lambda v: dict(v), return_type=dict[str, int], when_used="always"),
]
_FrozenIntIdMap = Annotated[
    dict[int, str | int],
    AfterValidator(_freeze_mapping),
    PlainSerializer(lambda v: dict(v), return_type=dict[int, str | int], when_used="always"),
]


class _StrictFrozenModel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", arbitrary_types_allowed=True)


class Node(_StrictFrozenModel):
    index: int = Field(ge=0)
    original_id: str | int
    x: float | None = None
    y: float | None = None
    demand: float = Field(ge=0.0)
    is_depot: bool = False

    @field_validator("x", "y")
    @classmethod
    def _validate_coord(cls, v: float | None) -> float | None:
        if v is None:
            return None
        return _check_finite_number(v, "coordinate")

    @field_validator("demand")
    @classmethod
    def _validate_demand(cls, v: float) -> float:
        d = _check_finite_number(v, "demand")
        if d < 0.0:
            raise ValueError(f"demand must be non-negative, got {d}")
        return d

    @model_validator(mode="after")
    def _validate_depot_demand(self) -> Node:
        if self.is_depot and abs(self.demand) > 1e-12:
            raise ValueError(f"Depot demand must be 0, got {self.demand}")
        return self


class FleetPolicy(_StrictFrozenModel):
    mode: Literal["unrestricted", "fixed_max", "min_fleet_check"] = "unrestricted"
    max_vehicles: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def _validate_policy(self) -> FleetPolicy:
        if self.mode in ("fixed_max", "min_fleet_check") and self.max_vehicles is None:
            raise ValueError(f"FleetPolicy mode={self.mode!r} requires max_vehicles >= 1")
        if self.mode == "unrestricted" and self.max_vehicles is not None:
            raise ValueError("FleetPolicy mode='unrestricted' must have max_vehicles=None")
        return self


class Provenance(_StrictFrozenModel):
    url: str | None = None
    sha256: str | None = None
    license: str | None = None
    snapshot_date: str | None = None
    fleet_policy_source: str | None = None


class BKSInfo(_StrictFrozenModel):
    cost: float | None = None
    min_vehicles: int | None = Field(default=None, ge=1)
    proven_optimal: bool = False
    comparable: bool = True
    source: str | None = None

    @field_validator("cost")
    @classmethod
    def _validate_cost(cls, v: float | None) -> float | None:
        if v is None:
            return None
        c = _check_finite_number(v, "bks.cost")
        if c < 0.0:
            raise ValueError("bks.cost must be non-negative")
        return c


class IDMap(_StrictFrozenModel):
    """Reversible mapping between internal indices (0=depot, 1..n=customers) and original IDs."""

    to_internal: _FrozenStrIntMap
    to_original: _FrozenIntIdMap

    def internal_of(self, original_id: str | int) -> int:
        key = str(original_id)
        if key not in self.to_internal:
            raise KeyError(f"Unknown original node ID: {original_id!r}")
        return self.to_internal[key]

    def original_of(self, index: int) -> str | int:
        if index not in self.to_original:
            raise KeyError(f"Unknown internal node index: {index!r}")
        return self.to_original[index]


class Instance(_StrictFrozenModel):
    schema_version: Literal["1.0"] = SCHEMA_VERSION
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    source: str = "custom"
    provenance: Provenance = Field(default_factory=Provenance)
    edge_weight_type: Literal["EUC_2D", "EXPLICIT"] = "EUC_2D"
    objective_unit: Literal["integer_tsplib", "float"] = "integer_tsplib"
    depot_id: str | int = 1
    nodes: tuple[Node, ...]
    id_map: IDMap
    capacity: float = Field(gt=0.0)
    fleet_policy: FleetPolicy = Field(default_factory=FleetPolicy)
    explicit_matrix: tuple[tuple[float, ...], ...] | None = None
    bks: BKSInfo = Field(default_factory=BKSInfo)

    @field_validator("capacity")
    @classmethod
    def _validate_capacity(cls, v: float) -> float:
        c = _check_finite_number(v, "capacity")
        if c <= 0.0:
            raise ValueError(f"capacity must be > 0, got {c}")
        return c

    @model_validator(mode="before")
    @classmethod
    def _populate_id_map_if_missing(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        out = dict(data)
        nodes_raw = out.get("nodes")
        if out.get("id_map") is None and isinstance(nodes_raw, (list, tuple)) and len(nodes_raw) > 0:
            to_internal: dict[str, int] = {}
            to_original: dict[int, str | int] = {}
            for item in nodes_raw:
                if isinstance(item, Node):
                    idx, oid = item.index, item.original_id
                elif isinstance(item, dict):
                    idx, oid = item["index"], item["original_id"]
                else:
                    return out
                to_internal[str(oid)] = int(idx)
                to_original[int(idx)] = oid
            out["id_map"] = {"to_internal": to_internal, "to_original": to_original}
        return out

    @model_validator(mode="after")
    def _validate_instance_invariants(self) -> Instance:
        if len(self.nodes) < 1:
            raise ValueError("Instance must have at least 1 node (the depot)")

        n_total = len(self.nodes)
        seen_orig: set[str] = set()
        for expected_idx, node in enumerate(self.nodes):
            if node.index != expected_idx:
                raise ValueError(
                    f"Nodes must be normalized in index order 0..n; expected index {expected_idx}, got {node.index}"
                )
            if expected_idx == 0:
                if not node.is_depot:
                    raise ValueError("Node 0 must have is_depot=True")
                if abs(node.demand) > 1e-12:
                    raise ValueError("Depot node 0 must have demand=0")
                if str(node.original_id) != str(self.depot_id):
                    raise ValueError(
                        f"depot_id ({self.depot_id!r}) must match node[0].original_id ({node.original_id!r})"
                    )
            else:
                if node.is_depot:
                    raise ValueError(f"Only node 0 may be depot; node {expected_idx} has is_depot=True")
            oid_str = str(node.original_id)
            if oid_str in seen_orig:
                raise ValueError(f"Duplicate original_id {node.original_id!r}")
            seen_orig.add(oid_str)

        # Verify reversible id_map matches nodes bijectively
        if len(self.id_map.to_internal) != n_total or len(self.id_map.to_original) != n_total:
            raise ValueError("id_map size does not match number of nodes")
        for node in self.nodes:
            oid_str = str(node.original_id)
            if self.id_map.to_internal.get(oid_str) != node.index:
                raise ValueError(f"id_map.to_internal mismatch for {node.original_id!r}")
            if str(self.id_map.to_original.get(node.index)) != oid_str:
                raise ValueError(f"id_map.to_original mismatch for index {node.index}")

        # Edge weight requirements
        if self.edge_weight_type == "EUC_2D":
            if self.explicit_matrix is not None:
                raise ValueError("explicit_matrix must be None when edge_weight_type == 'EUC_2D'")
            for node in self.nodes:
                if node.x is None or node.y is None:
                    raise ValueError(
                        f"Node {node.index} (original_id={node.original_id!r}) missing x/y for EUC_2D"
                    )
        else:
            if self.explicit_matrix is None:
                raise ValueError("explicit_matrix is required when edge_weight_type == 'EXPLICIT'")
            if len(self.explicit_matrix) != n_total:
                raise ValueError(
                    f"explicit_matrix row count {len(self.explicit_matrix)} != node count {n_total}"
                )
            for i, row in enumerate(self.explicit_matrix):
                if len(row) != n_total:
                    raise ValueError(f"explicit_matrix row {i} length {len(row)} != {n_total}")
                for j, val in enumerate(row):
                    v = _check_finite_number(val, f"explicit_matrix[{i}][{j}]")
                    if v < 0.0:
                        raise ValueError(f"explicit_matrix[{i}][{j}]={v} must be >= 0")
                    if i == j and abs(v) > 1e-12:
                        raise ValueError(f"explicit_matrix diagonal [{i}][{i}]={v} must be 0")
            for i in range(n_total):
                for j in range(i + 1, n_total):
                    if abs(float(self.explicit_matrix[i][j]) - float(self.explicit_matrix[j][i])) > 1e-9:
                        raise ValueError(
                            f"explicit_matrix must be symmetric: [{i}][{j}]={self.explicit_matrix[i][j]} "
                            f"!= [{j}][{i}]={self.explicit_matrix[j][i]}"
                        )
        return self

    @classmethod
    def from_raw(
        cls,
        *,
        instance_id: str,
        name: str,
        raw_nodes: Sequence[dict[str, Any]],
        depot_id: str | int,
        capacity: float,
        edge_weight_type: Literal["EUC_2D", "EXPLICIT"] = "EUC_2D",
        objective_unit: Literal["integer_tsplib", "float"] = "integer_tsplib",
        source: str = "custom",
        provenance: Provenance | None = None,
        fleet_policy: FleetPolicy | None = None,
        explicit_matrix: list[list[float]] | None = None,
        bks: BKSInfo | None = None,
    ) -> Instance:
        """Normalize raw node records (depot -> index 0, customers -> 1..n) with reversible id_map."""
        depot_str = str(depot_id)
        depot_item: dict[str, Any] | None = None
        customer_items: list[dict[str, Any]] = []
        raw_order_indices: list[int] = []

        for pos, item in enumerate(raw_nodes):
            oid = item["original_id"]
            if str(oid) == depot_str:
                if depot_item is not None:
                    raise ValueError(f"Duplicate depot_id {depot_id!r} in raw_nodes")
                depot_item = item
                depot_orig_pos = pos
            else:
                customer_items.append(item)
                raw_order_indices.append(pos)

        if depot_item is None:
            raise ValueError(f"depot_id {depot_id!r} not found in raw_nodes")

        normalized_nodes: list[Node] = [
            Node(
                index=0,
                original_id=depot_item["original_id"],
                x=depot_item.get("x"),
                y=depot_item.get("y"),
                demand=float(depot_item.get("demand", 0.0)),
                is_depot=True,
            )
        ]
        perm: list[int] = [depot_orig_pos]
        for idx, (orig_pos, item) in enumerate(zip(raw_order_indices, customer_items), start=1):
            normalized_nodes.append(
                Node(
                    index=idx,
                    original_id=item["original_id"],
                    x=item.get("x"),
                    y=item.get("y"),
                    demand=float(item["demand"]),
                    is_depot=False,
                )
            )
            perm.append(orig_pos)

        reordered_matrix: tuple[tuple[float, ...], ...] | None = None
        if explicit_matrix is not None:
            n_tot = len(normalized_nodes)
            if len(explicit_matrix) != n_tot:
                raise ValueError("explicit_matrix dimension mismatch")
            reordered_matrix = tuple(
                tuple(float(explicit_matrix[perm[i]][perm[j]]) for j in range(n_tot))
                for i in range(n_tot)
            )

        return cls(
            id=instance_id,
            name=name,
            source=source,
            provenance=provenance or Provenance(),
            edge_weight_type=edge_weight_type,
            objective_unit=objective_unit,
            depot_id=depot_item["original_id"],
            nodes=tuple(normalized_nodes),
            capacity=capacity,
            fleet_policy=fleet_policy or FleetPolicy(),
            explicit_matrix=reordered_matrix,
            bks=bks or BKSInfo(),
        )

    @property
    def n_customers(self) -> int:
        return len(self.nodes) - 1

    @property
    def n_nodes(self) -> int:
        return len(self.nodes)

    def demands_array(self) -> np.ndarray:
        return np.array([node.demand for node in self.nodes], dtype=np.float64)

    def map_to_original(self, stops: Sequence[int]) -> list[str | int]:
        return [self.id_map.original_of(idx) for idx in stops]

    def map_to_internal(self, original_stops: Sequence[str | int]) -> list[int]:
        return [self.id_map.internal_of(oid) for oid in original_stops]


class RunConfig(_StrictFrozenModel):
    schema_version: Literal["1.0"] = SCHEMA_VERSION
    instance_id: str = Field(min_length=1)
    algorithm: AlgorithmName
    seed: int = Field(default=42, ge=0)
    ants: int = Field(default=16, ge=1, le=200)
    iterations: int = Field(default=60, ge=1, le=1000)
    time_budget_sec: float | None = Field(default=None, ge=0.1, le=120.0)
    alpha: float = Field(default=1.0, ge=0.0)
    beta: float = Field(default=2.5, ge=0.0)
    rho: float = Field(default=0.1, ge=0.0, le=1.0)
    q0: float = Field(default=0.9, ge=0.0, le=1.0)
    xi: float = Field(default=0.1, ge=0.0, le=1.0)
    local_search: LocalSearchMode = "none"
    candidate_list_size: int | None = Field(default=None, ge=1)
    telemetry_mode: Literal["teaching", "benchmark"] = "benchmark"
    tau0: float | None = Field(default=None, gt=0.0)

    # Documented optional controls for canonical fidelity vs labelled variants
    allow_generalized_alpha: bool = False
    aco_variant: Literal["acs", "as", "mmas"] = "acs"
    acs_global_best_mode: Literal["best_so_far", "iteration_best"] = "best_so_far"
    deposit_constant: float | None = Field(default=None, gt=0.0)
    epsilon: float = Field(default=1e-6, gt=0.0)
    tau_min: float | None = Field(default=None, gt=0.0)
    tau_max: float | None = Field(default=None, gt=0.0)
    mmas_p_best: float = Field(default=0.05, gt=0.0, lt=1.0)
    ls_top_k: int | None = Field(default=None, ge=1)
    stagnation_restart_limit: int | None = Field(default=None, ge=1)

    @field_validator("alpha", "beta", "rho", "q0", "xi", "epsilon", "mmas_p_best")
    @classmethod
    def _validate_finite_floats(cls, v: float) -> float:
        return _check_finite_number(v, "hyperparameter")

    @field_validator("time_budget_sec", "tau0", "deposit_constant", "tau_min", "tau_max")
    @classmethod
    def _validate_optional_finite_floats(cls, v: float | None) -> float | None:
        return _check_optional_finite_number(v, "hyperparameter")

    @model_validator(mode="before")
    @classmethod
    def _default_hybrid_ls(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        out = dict(data)
        if out.get("algorithm") == "hybrid_aco" and "local_search" not in out:
            out["local_search"] = "2opt_relocate_swap"
        return out

    @model_validator(mode="after")
    def _validate_algorithm_rules(self) -> RunConfig:
        # Canonical ACS fixes alpha=1.0 unless generalized variant flag is explicitly set.
        if self.algorithm == "acs" and not self.allow_generalized_alpha:
            if abs(self.alpha - 1.0) > 1e-12:
                object.__setattr__(self, "alpha", 1.0)
        if self.algorithm == "hybrid_aco":
            if self.local_search == "none":
                raise ValueError("hybrid_aco requires local_search != 'none'")
            if self.aco_variant == "acs" and not self.allow_generalized_alpha:
                if abs(self.alpha - 1.0) > 1e-12:
                    object.__setattr__(self, "alpha", 1.0)
        if self.tau_min is not None and self.tau_max is not None:
            if self.tau_min > self.tau_max:
                raise ValueError(f"tau_min ({self.tau_min}) must be <= tau_max ({self.tau_max})")
        return self


class RouteDetail(_StrictFrozenModel):
    vehicle_index: int = Field(ge=0)
    stops: Annotated[list[int], AfterValidator(_freeze_list)]
    original_stops: Annotated[list[str | int], AfterValidator(_freeze_list)]
    load: float = Field(ge=0.0)
    capacity: float = Field(gt=0.0)
    utilization: float = Field(ge=0.0)
    distance: float = Field(ge=0.0)
    segment_distances: Annotated[list[float], AfterValidator(_freeze_list)]

    @field_validator("load", "capacity", "utilization", "distance")
    @classmethod
    def _validate_route_floats(cls, v: float) -> float:
        return _check_finite_number(v, "route metric")

    @field_validator("segment_distances")
    @classmethod
    def _validate_segment_distances(cls, v: list[float]) -> _FrozenList:
        for idx, val in enumerate(v):
            _check_finite_number(val, f"segment_distances[{idx}]")
        return _freeze_list(v)

    def with_depot_endpoints(self) -> list[int]:
        return [0, *self.stops, 0]


class Solution(_StrictFrozenModel):
    cost: float = Field(ge=0.0)
    vehicle_count: int = Field(ge=0)
    routes: Annotated[list[RouteDetail], AfterValidator(_freeze_list)]

    @field_validator("cost")
    @classmethod
    def _validate_solution_cost(cls, v: float) -> float:
        return _check_finite_number(v, "solution.cost")


class ValidationReport(_StrictFrozenModel):
    valid: bool
    errors: Annotated[list[str], AfterValidator(_freeze_list)] = Field(default_factory=_FrozenList)
    recomputed_cost: float | None = None
    customer_coverage_ok: bool
    capacity_ok: bool
    fleet_ok: bool

    @field_validator("recomputed_cost")
    @classmethod
    def _validate_recomputed_cost(cls, v: float | None) -> float | None:
        return _check_optional_finite_number(v, "validation.recomputed_cost")


class IterationStats(_StrictFrozenModel):
    iteration: int = Field(ge=1)
    best_cost: float | None = None
    iter_best_cost: float | None = None
    iter_mean_cost: float | None = None
    failed_ants: int = Field(ge=0)
    unique_edges: int = Field(ge=0)
    normalized_entropy: float = Field(ge=0.0, le=1.0)
    elapsed_ms: float = Field(ge=0.0)

    @field_validator("best_cost", "iter_best_cost", "iter_mean_cost")
    @classmethod
    def _validate_optional_costs(cls, v: float | None) -> float | None:
        return _check_optional_finite_number(v, "iteration cost")

    @field_validator("normalized_entropy", "elapsed_ms")
    @classmethod
    def _validate_iter_metrics(cls, v: float) -> float:
        return _check_finite_number(v, "iteration metric")


class RunMetrics(_StrictFrozenModel):
    tau0: float | None = None
    deposit_constant: float | None = None
    effective_alpha: float | None = None
    evaluations: int = Field(default=0, ge=0)
    feasible_constructions: int = Field(default=0, ge=0)
    failed_constructions: int = Field(default=0, ge=0)
    elapsed_ms: float = Field(default=0.0, ge=0.0)
    time_to_first_feasible_ms: float | None = None
    time_to_best_ms: float | None = None
    improvement_over_baseline_pct: float | None = None
    baseline_name: str | None = None
    baseline_cost: float | None = None
    gap_to_bks_pct: float | None = None
    reproducibility_level: str = "exact_deterministic_seeded"

    @field_validator(
        "tau0",
        "deposit_constant",
        "effective_alpha",
        "time_to_first_feasible_ms",
        "time_to_best_ms",
        "improvement_over_baseline_pct",
        "baseline_cost",
        "gap_to_bks_pct",
    )
    @classmethod
    def _validate_optional_metrics(cls, v: float | None) -> float | None:
        return _check_optional_finite_number(v, "run metric")

    @field_validator("elapsed_ms")
    @classmethod
    def _validate_elapsed(cls, v: float) -> float:
        return _check_finite_number(v, "elapsed_ms")


class EdgePheromone(_StrictFrozenModel):
    u: int = Field(ge=0)
    v: int = Field(ge=0)
    tau: float = Field(ge=0.0)

    @field_validator("tau")
    @classmethod
    def _validate_tau(cls, v: float) -> float:
        return _check_finite_number(v, "edge tau")


class RunResult(_StrictFrozenModel):
    schema_version: Literal["1.0"] = SCHEMA_VERSION
    run_id: str
    status: RunStatus
    instance_id: str
    config: RunConfig
    validation: ValidationReport
    best_solution: Solution | None = None
    metrics: RunMetrics
    history: Annotated[list[IterationStats], AfterValidator(_freeze_list)] = Field(
        default_factory=_FrozenList
    )
    final_pheromone_top_edges: Annotated[list[EdgePheromone], AfterValidator(_freeze_list)] = Field(
        default_factory=_FrozenList
    )
    final_pheromone_matrix: list[list[float]] | None = None
    error_message: str | None = None

    @field_validator("final_pheromone_matrix")
    @classmethod
    def _validate_final_tau_matrix(
        cls, v: Sequence[Sequence[float]] | None
    ) -> _FrozenList | None:
        if v is None:
            return None
        for i, row in enumerate(v):
            for j, val in enumerate(row):
                _check_finite_number(val, f"final_pheromone_matrix[{i}][{j}]")
        return _freeze_matrix(v)


class TraceEvent(_StrictFrozenModel):
    schema_version: Literal["1.0"] = SCHEMA_VERSION
    run_id: str
    seq: int = Field(ge=1)
    seed: int = Field(ge=0)
    iteration: int = Field(ge=0)
    ant_id: int | None = None
    event_type: EventType
    monotonic_ts_ms: float = Field(ge=0.0)
    payload: dict[str, Any] = Field(default_factory=dict)
