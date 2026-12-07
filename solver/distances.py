from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Literal

import numpy as np

from solver.schemas import BKSInfo, FleetPolicy, Instance, Provenance

_SUPPORTED_EDGE_WEIGHT_TYPES = {"EUC_2D", "EXPLICIT"}
_SUPPORTED_EXPLICIT_FORMATS = {
    "FULL_MATRIX",
    "LOWER_ROW",
    "UPPER_ROW",
    "LOWER_DIAG_ROW",
    "UPPER_DIAG_ROW",
}


def tsplib_euc_2d(x1: float, y1: float, x2: float, y2: float) -> int:
    """Exact TSPLIB EUC_2D integer rounding: floor(hypot(dx, dy) + 0.5).

    Never uses Python's round() (bankers round-half-to-even).
    """
    dx = float(x1) - float(x2)
    dy = float(y1) - float(y2)
    return int(math.floor(math.hypot(dx, dy) + 0.5))


def compute_cost_matrix(instance: Instance) -> np.ndarray:
    """Return symmetric (n+1, n+1) cost matrix in internal index order (0=depot, 1..n=customers)."""
    n_tot = instance.n_nodes
    if instance.edge_weight_type == "EXPLICIT":
        assert instance.explicit_matrix is not None
        mat = np.array(instance.explicit_matrix, dtype=np.float64)
        if mat.shape != (n_tot, n_tot):
            raise ValueError(f"Expected explicit matrix shape {(n_tot, n_tot)}, got {mat.shape}")
        return mat

    mat = np.zeros((n_tot, n_tot), dtype=np.float64)
    coords = [(float(node.x), float(node.y)) for node in instance.nodes]  # type: ignore[arg-type]
    for i in range(n_tot):
        xi, yi = coords[i]
        for j in range(i + 1, n_tot):
            xj, yj = coords[j]
            d = float(tsplib_euc_2d(xi, yi, xj, yj))
            mat[i, j] = d
            mat[j, i] = d
    return mat


def compute_eta_matrix(cost_matrix: np.ndarray, epsilon: float = 1e-6) -> np.ndarray:
    """Compute heuristic visibility matrix eta_ij = 1 / max(c_ij, epsilon), with eta_ii = 0."""
    if not math.isfinite(epsilon) or epsilon <= 0.0:
        raise ValueError(f"epsilon must be finite and > 0, got {epsilon}")
    eta = 1.0 / np.maximum(cost_matrix, epsilon)
    np.fill_diagonal(eta, 0.0)
    if not np.all(np.isfinite(eta)):
        raise ValueError("Non-finite entries encountered in eta_matrix")
    return eta


def _parse_id_token(token: str) -> int | str:
    try:
        return int(token)
    except ValueError:
        return token


def _parse_explicit_weights(
    tokens: list[str], dimension: int, fmt: str
) -> list[list[float]]:
    if fmt not in _SUPPORTED_EXPLICIT_FORMATS:
        raise ValueError(f"Unsupported EDGE_WEIGHT_FORMAT: {fmt!r}")

    vals: list[float] = []
    for tok in tokens:
        v = float(tok)
        if not math.isfinite(v) or v < 0.0:
            raise ValueError(f"Invalid explicit edge weight {tok!r}: must be finite and >= 0")
        vals.append(v)

    mat = [[0.0] * dimension for _ in range(dimension)]
    if fmt == "FULL_MATRIX":
        expected = dimension * dimension
        if len(vals) != expected:
            raise ValueError(f"FULL_MATRIX expected {expected} weights, got {len(vals)}")
        idx = 0
        for i in range(dimension):
            for j in range(dimension):
                mat[i][j] = vals[idx]
                idx += 1
    elif fmt == "LOWER_ROW":
        expected = dimension * (dimension - 1) // 2
        if len(vals) != expected:
            raise ValueError(f"LOWER_ROW expected {expected} weights, got {len(vals)}")
        idx = 0
        for i in range(1, dimension):
            for j in range(i):
                w = vals[idx]
                mat[i][j] = w
                mat[j][i] = w
                idx += 1
    elif fmt == "UPPER_ROW":
        expected = dimension * (dimension - 1) // 2
        if len(vals) != expected:
            raise ValueError(f"UPPER_ROW expected {expected} weights, got {len(vals)}")
        idx = 0
        for i in range(dimension - 1):
            for j in range(i + 1, dimension):
                w = vals[idx]
                mat[i][j] = w
                mat[j][i] = w
                idx += 1
    elif fmt == "LOWER_DIAG_ROW":
        expected = dimension * (dimension + 1) // 2
        if len(vals) != expected:
            raise ValueError(f"LOWER_DIAG_ROW expected {expected} weights, got {len(vals)}")
        idx = 0
        for i in range(dimension):
            for j in range(i + 1):
                w = vals[idx]
                mat[i][j] = w
                mat[j][i] = w
                idx += 1
    elif fmt == "UPPER_DIAG_ROW":
        expected = dimension * (dimension + 1) // 2
        if len(vals) != expected:
            raise ValueError(f"UPPER_DIAG_ROW expected {expected} weights, got {len(vals)}")
        idx = 0
        for i in range(dimension):
            for j in range(i, dimension):
                w = vals[idx]
                mat[i][j] = w
                mat[j][i] = w
                idx += 1

    # Validate symmetry and zero diagonal
    for i in range(dimension):
        if abs(mat[i][i]) > 1e-12:
            raise ValueError(f"EXPLICIT matrix diagonal [{i}][{i}]={mat[i][i]} must be 0")
        for j in range(i + 1, dimension):
            if abs(mat[i][j] - mat[j][i]) > 1e-9:
                raise ValueError(
                    f"EXPLICIT matrix must be symmetric: [{i}][{j}]={mat[i][j]} != [{j}][{i}]={mat[j][i]}"
                )
    return mat


def parse_vrp_text(
    text: str,
    *,
    instance_id: str | None = None,
    source: str = "cvrplib",
    provenance: Provenance | None = None,
    fleet_policy: FleetPolicy | None = None,
    bks: BKSInfo | None = None,
) -> Instance:
    """Parse a TSPLIB/VRPLIB .vrp specification string into a validated, normalized Instance."""
    headers: dict[str, str] = {}
    coord_rows: list[tuple[int | str, float, float]] = []
    display_rows: list[tuple[int | str, float, float]] = []
    demand_rows: list[tuple[int | str, float]] = []
    depot_ids: list[int | str] = []
    edge_weight_tokens: list[str] = []

    section: str | None = None
    depot_terminated = False

    known_sections = {
        "NODE_COORD_SECTION",
        "DISPLAY_DATA_SECTION",
        "DEMAND_SECTION",
        "DEPOT_SECTION",
        "EDGE_WEIGHT_SECTION",
        "EOF",
    }
    unsupported_sections = {
        "TIME_WINDOW_SECTION",
        "PICKUP_SECTION",
        "BACKHAUL_SECTION",
        "DEPOT_REGION_SECTION",
    }

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        upper = line.upper()
        if upper in unsupported_sections:
            raise ValueError(f"Unsupported non-pure-CVRP TSPLIB section {upper!r}")
        if upper in known_sections:
            if upper == "EOF":
                break
            section = upper
            continue

        if section is None:
            if ":" not in line:
                raise ValueError(f"Malformed TSPLIB header line: {raw_line!r}")
            key, val = line.split(":", 1)
            headers[key.strip().upper()] = val.strip()
            continue

        if section == "NODE_COORD_SECTION":
            parts = line.split()
            if len(parts) < 3:
                raise ValueError(f"Malformed NODE_COORD_SECTION row: {raw_line!r}")
            coord_rows.append((_parse_id_token(parts[0]), float(parts[1]), float(parts[2])))
        elif section == "DISPLAY_DATA_SECTION":
            parts = line.split()
            if len(parts) < 3:
                raise ValueError(f"Malformed DISPLAY_DATA_SECTION row: {raw_line!r}")
            display_rows.append((_parse_id_token(parts[0]), float(parts[1]), float(parts[2])))
        elif section == "DEMAND_SECTION":
            parts = line.split()
            if len(parts) < 2:
                raise ValueError(f"Malformed DEMAND_SECTION row: {raw_line!r}")
            demand_rows.append((_parse_id_token(parts[0]), float(parts[1])))
        elif section == "DEPOT_SECTION":
            for tok in line.split():
                if tok == "-1":
                    depot_terminated = True
                    break
                if depot_terminated:
                    raise ValueError("Unexpected tokens after -1 in DEPOT_SECTION")
                depot_ids.append(_parse_id_token(tok))
        elif section == "EDGE_WEIGHT_SECTION":
            edge_weight_tokens.extend(line.split())

    for unsupported_hdr in ("DISTANCE", "SERVICE_TIME"):
        if unsupported_hdr in headers:
            raise ValueError(
                f"Unsupported non-pure-CVRP TSPLIB header {unsupported_hdr!r}; "
                "distance/service-time side constraints are out of scope for pure CVRP"
            )

    vrp_type = headers.get("TYPE", "CVRP").upper()
    if vrp_type != "CVRP":
        raise ValueError(f"Unsupported TSPLIB TYPE {vrp_type!r}; only 'CVRP' is supported")

    if "DIMENSION" not in headers:
        raise ValueError("Missing required TSPLIB header: DIMENSION")
    if "CAPACITY" not in headers:
        raise ValueError("Missing required TSPLIB header: CAPACITY")
    if "EDGE_WEIGHT_TYPE" not in headers:
        raise ValueError("Missing required TSPLIB header: EDGE_WEIGHT_TYPE")

    dimension = int(headers["DIMENSION"])
    if dimension < 1:
        raise ValueError(f"DIMENSION must be >= 1, got {dimension}")
    capacity = float(headers["CAPACITY"])
    edge_weight_type = headers["EDGE_WEIGHT_TYPE"].upper()
    if edge_weight_type not in _SUPPORTED_EDGE_WEIGHT_TYPES:
        raise ValueError(
            f"Unsupported EDGE_WEIGHT_TYPE {edge_weight_type!r}; supported: {sorted(_SUPPORTED_EDGE_WEIGHT_TYPES)}"
        )

    if len(demand_rows) != dimension:
        raise ValueError(f"DEMAND_SECTION has {len(demand_rows)} entries, expected DIMENSION={dimension}")

    if not depot_ids:
        raise ValueError("DEPOT_SECTION missing depot ID")
    if len(depot_ids) > 1:
        raise ValueError(f"Single-depot CVRP expected 1 depot in DEPOT_SECTION, got {len(depot_ids)}: {depot_ids}")
    depot_id = depot_ids[0]

    coords_by_id: dict[str, tuple[float, float]] = {}
    ordered_ids: list[int | str] = []

    if edge_weight_type == "EUC_2D":
        if len(coord_rows) != dimension:
            raise ValueError(
                f"NODE_COORD_SECTION has {len(coord_rows)} entries, expected DIMENSION={dimension}"
            )
        for oid, x, y in coord_rows:
            k = str(oid)
            if k in coords_by_id:
                raise ValueError(f"Duplicate node ID {oid!r} in NODE_COORD_SECTION")
            coords_by_id[k] = (x, y)
            ordered_ids.append(oid)
    else:
        # EXPLICIT: optional NODE_COORD_SECTION / DISPLAY_DATA_SECTION for coordinates only
        coord_source = coord_rows or display_rows
        coord_ordered_ids: list[int | str] = []
        for oid, x, y in coord_source:
            k = str(oid)
            if k in coords_by_id:
                raise ValueError(f"Duplicate node ID {oid!r} in coordinate/display section")
            coords_by_id[k] = (x, y)
            coord_ordered_ids.append(oid)

    demands_by_id: dict[str, float] = {}
    demand_ordered_ids: list[int | str] = []
    for oid, dem in demand_rows:
        k = str(oid)
        if k in demands_by_id:
            raise ValueError(f"Duplicate node ID {oid!r} in DEMAND_SECTION")
        demands_by_id[k] = dem
        demand_ordered_ids.append(oid)

    if edge_weight_type == "EXPLICIT":
        # EDGE_WEIGHT_SECTION follows canonical node index order (sorted numeric IDs
        # or coordinate section order if present), NEVER DEMAND_SECTION record order.
        if coord_rows and len(coord_rows) == dimension:
            if set(str(x) for x in coord_ordered_ids) != set(demands_by_id.keys()):
                raise ValueError("Node IDs in NODE_COORD_SECTION and DEMAND_SECTION do not match")
            ordered_ids = coord_ordered_ids
        elif all(isinstance(oid, int) for oid in demand_ordered_ids):
            ordered_ids = sorted(demand_ordered_ids, key=lambda x: int(x))  # type: ignore[arg-type]
        elif display_rows and len(display_rows) == dimension and set(str(x) for x in coord_ordered_ids) == set(demands_by_id.keys()):
            ordered_ids = coord_ordered_ids
        else:
            ordered_ids = demand_ordered_ids
    else:
        if set(str(x) for x in ordered_ids) != set(demands_by_id.keys()):
            raise ValueError("Node IDs in NODE_COORD_SECTION and DEMAND_SECTION do not match")

    if str(depot_id) not in demands_by_id:
        raise ValueError(f"Depot ID {depot_id!r} missing from DEMAND_SECTION")

    raw_nodes: list[dict[str, Any]] = []
    for oid in ordered_ids:
        k = str(oid)
        xy = coords_by_id.get(k)
        raw_nodes.append(
            {
                "original_id": oid,
                "x": xy[0] if xy is not None else None,
                "y": xy[1] if xy is not None else None,
                "demand": demands_by_id[k],
            }
        )

    explicit_matrix: list[list[float]] | None = None
    objective_unit: Literal["integer_tsplib", "float"] = "integer_tsplib"

    if edge_weight_type == "EXPLICIT":
        fmt = headers.get("EDGE_WEIGHT_FORMAT", "").upper()
        if not fmt:
            raise ValueError("EDGE_WEIGHT_FORMAT is required when EDGE_WEIGHT_TYPE == 'EXPLICIT'")
        if not edge_weight_tokens:
            raise ValueError("EDGE_WEIGHT_SECTION is missing or empty for EXPLICIT instance")
        explicit_matrix = _parse_explicit_weights(edge_weight_tokens, dimension, fmt)
        # Note: explicit_matrix is indexed in parsed raw_nodes order; Instance.from_raw
        # permutes it seamlessly when depot is moved to index 0!
        is_all_int = all(
            abs(v - round(v)) <= 1e-12 for row in explicit_matrix for v in row
        )
        objective_unit = "integer_tsplib" if is_all_int else "float"

    name = headers.get("NAME", instance_id or "unnamed_cvrp")
    inst_id = instance_id or name

    return Instance.from_raw(
        instance_id=inst_id,
        name=name,
        raw_nodes=raw_nodes,
        depot_id=depot_id,
        capacity=capacity,
        edge_weight_type=edge_weight_type,  # type: ignore[arg-type]
        objective_unit=objective_unit,
        source=source,
        provenance=provenance,
        fleet_policy=fleet_policy,
        explicit_matrix=explicit_matrix,
        bks=bks,
    )


def parse_vrp_file(
    path: str | Path,
    *,
    instance_id: str | None = None,
    source: str = "cvrplib",
    provenance: Provenance | None = None,
    fleet_policy: FleetPolicy | None = None,
    bks: BKSInfo | None = None,
) -> Instance:
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    return parse_vrp_text(
        text,
        instance_id=instance_id or p.stem,
        source=source,
        provenance=provenance,
        fleet_policy=fleet_policy,
        bks=bks,
    )


def parse_sol_text(
    text: str,
    instance: Instance | None = None,
    *,
    indexing: Literal["auto", "internal_1_to_n", "original_id"] = "auto",
) -> tuple[list[list[int]] | list[list[int | str]], float | None]:
    """Parse CVRPLIB .sol route file.

    Returns (routes, declared_cost). When `instance` is supplied, maps stops to
    canonical internal customer indices `1..n`.
    """
    raw_routes: list[list[int | str]] = []
    declared_cost: float | None = None

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        lower = line.lower()
        if lower.startswith("route"):
            if ":" not in line:
                raise ValueError(f"Malformed route line in .sol: {raw_line!r}")
            _, rhs = line.split(":", 1)
            tokens = rhs.strip().split()
            if not tokens:
                raise ValueError(f"Empty route line in .sol: {raw_line!r}")
            raw_routes.append([_parse_id_token(tok) for tok in tokens])
        elif lower.startswith("cost"):
            parts = line.split()
            if len(parts) < 2:
                raise ValueError(f"Malformed Cost line in .sol: {raw_line!r}")
            declared_cost = float(parts[1])

    if instance is None:
        return raw_routes, declared_cost

    n = instance.n_customers
    flat_tokens = [tok for r in raw_routes for tok in r]

    mode = indexing
    if mode == "auto":
        all_ints = all(isinstance(tok, int) for tok in flat_tokens)
        if all_ints and flat_tokens:
            int_vals = [int(tok) for tok in flat_tokens]
            orig_cust_keys = {str(node.original_id) for node in instance.nodes[1:]}
            all_match_orig = all(str(v) in orig_cust_keys for v in int_vals)
            all_match_internal = all(1 <= v <= n for v in int_vals)
            if all_match_internal and not all_match_orig:
                mode = "internal_1_to_n"
            elif all_match_orig and not all_match_internal:
                mode = "original_id"
            elif all_match_internal and all_match_orig:
                # Standard CVRPLIB convention: depot is original_id=1 and .sol shifts customers to 1..n.
                # If 1 appears in .sol while depot original_id is 1, it must be internal_1_to_n.
                if str(instance.depot_id) == "1" and 1 in int_vals:
                    mode = "internal_1_to_n"
                else:
                    mode = "internal_1_to_n"
            else:
                raise ValueError("Solution stop IDs match neither internal 1..n nor original customer IDs")
        else:
            mode = "original_id"

    mapped_routes: list[list[int]] = []
    for r in raw_routes:
        if mode == "internal_1_to_n":
            conv = []
            for tok in r:
                if not isinstance(tok, int) or not (1 <= tok <= n):
                    raise ValueError(f"Invalid internal customer index {tok!r} (expected 1..{n})")
                conv.append(tok)
            mapped_routes.append(conv)
        else:
            conv = []
            for tok in r:
                idx = instance.id_map.internal_of(tok)
                if idx == 0:
                    raise ValueError(f"Depot original_id {tok!r} cannot appear inside .sol customer stops")
                conv.append(idx)
            mapped_routes.append(conv)

    return mapped_routes, declared_cost
