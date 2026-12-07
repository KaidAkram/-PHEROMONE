#!/usr/bin/env python3
"""Reproducible CVRPLIB benchmark downloader and verifier for PHEROMONE.

Fetches MIT-licensed CVRPLIB benchmark `.vrp` and `.sol` files from verified
primary GitHub mirrors (`PyVRP/VRPLIB` and `vidalt/HGS-CVRP`, with optional
`vrp.galgos.inf.puc-rio.br` fallback), verifies TSPLIB/CVRPLIB structure,
recomputes exact route costs for `.sol` files, computes SHA-256 digests, and
writes `data/manifest.json`.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import socket
import sys
import urllib.error
import urllib.request
from typing import Any


DATA_DIR = Path(__file__).resolve().parent
CVRPLIB_DIR = DATA_DIR / "cvrplib"
MANIFEST_PATH = DATA_DIR / "manifest.json"
SNAPSHOT_DATE = "2026-12-02"


@dataclass(frozen=True)
class BenchmarkSpec:
    instance_id: str
    vrp_urls: tuple[str, ...]
    sol_urls: tuple[str, ...]
    license_name: str
    license_url: str
    fleet_convention: str
    fleet_mode: str
    max_vehicles: int | None
    expected_bks_cost: int | None
    expected_bks_min_vehicles: int | None
    bks_source: str
    proven_optimal: bool
    comparable: bool
    notes: str = ""


PYVRP_CVRPLIB = "https://raw.githubusercontent.com/PyVRP/VRPLIB/master/tests/data/cvrplib"
PYVRP_DATA = "https://raw.githubusercontent.com/PyVRP/VRPLIB/master/tests/data"
PYVRP_LICENSE = "https://raw.githubusercontent.com/PyVRP/VRPLIB/master/LICENSE.md"
HGS_CVRP = "https://raw.githubusercontent.com/vidalt/HGS-CVRP/main/Instances/CVRP"
HGS_LICENSE = "https://raw.githubusercontent.com/vidalt/HGS-CVRP/main/LICENSE"


BENCHMARKS: tuple[BenchmarkSpec, ...] = (
    BenchmarkSpec(
        instance_id="E-n13-k4",
        vrp_urls=(
            f"{PYVRP_CVRPLIB}/E-n13-k4.vrp",
            f"{PYVRP_DATA}/E-n13-k4.vrp",
            "http://vrp.galgos.inf.puc-rio.br/media/com_vrp/instances/E/E-n13-k4.vrp",
        ),
        sol_urls=(
            f"{PYVRP_CVRPLIB}/E-n13-k4.sol",
            f"{PYVRP_DATA}/E-n13-k4.sol",
            "http://vrp.galgos.inf.puc-rio.br/media/com_vrp/instances/E/E-n13-k4.sol",
        ),
        license_name="MIT (PyVRP/VRPLIB test corpus; Christofides & Eilon benchmark)",
        license_url=PYVRP_LICENSE,
        fleet_convention="min_trucks_k4 (unrestricted pure-CVRP or k=4 optimal)",
        fleet_mode="unrestricted",
        max_vehicles=None,
        expected_bks_cost=247,
        expected_bks_min_vehicles=4,
        bks_source="PyVRP/VRPLIB E-n13-k4.sol & Eilon et al. / CVRPLIB",
        proven_optimal=True,
        comparable=True,
        notes="EXPLICIT LOWER_ROW symmetric cost matrix; no display coordinates.",
    ),
    BenchmarkSpec(
        instance_id="P-n16-k8",
        vrp_urls=(
            f"{PYVRP_CVRPLIB}/P-n16-k8.vrp",
            f"{PYVRP_DATA}/P-n16-k8.vrp",
            "http://vrp.galgos.inf.puc-rio.br/media/com_vrp/instances/P/P-n16-k8.vrp",
        ),
        sol_urls=(
            f"{PYVRP_CVRPLIB}/P-n16-k8.sol",
            f"{PYVRP_DATA}/P-n16-k8.sol",
            "http://vrp.galgos.inf.puc-rio.br/media/com_vrp/instances/P/P-n16-k8.sol",
        ),
        license_name="MIT (PyVRP/VRPLIB test corpus; Augerat et al. Set P)",
        license_url=PYVRP_LICENSE,
        fleet_convention="exact_k_or_min_k (k=8 in Augerat Set P)",
        fleet_mode="unrestricted",
        max_vehicles=None,
        expected_bks_cost=450,
        expected_bks_min_vehicles=8,
        bks_source="PyVRP/VRPLIB P-n16-k8.sol & Augerat et al. / CVRPLIB",
        proven_optimal=True,
        comparable=True,
        notes="Tight-capacity small instance (15 customers, Q=35).",
    ),
    BenchmarkSpec(
        instance_id="B-n31-k5",
        vrp_urls=(
            f"{PYVRP_CVRPLIB}/B-n31-k5.vrp",
            f"{PYVRP_DATA}/B-n31-k5.vrp",
            "http://vrp.galgos.inf.puc-rio.br/media/com_vrp/instances/B/B-n31-k5.vrp",
        ),
        sol_urls=(
            f"{PYVRP_CVRPLIB}/B-n31-k5.sol",
            f"{PYVRP_DATA}/B-n31-k5.sol",
            "http://vrp.galgos.inf.puc-rio.br/media/com_vrp/instances/B/B-n31-k5.sol",
        ),
        license_name="MIT (PyVRP/VRPLIB test corpus; Augerat et al. Set B)",
        license_url=PYVRP_LICENSE,
        fleet_convention="unrestricted_matching_k5 (5 routes in optimal .sol)",
        fleet_mode="unrestricted",
        max_vehicles=None,
        expected_bks_cost=672,
        expected_bks_min_vehicles=5,
        bks_source="PyVRP/VRPLIB B-n31-k5.sol & Augerat et al. / CVRPLIB",
        proven_optimal=True,
        comparable=True,
        notes="Clustered Euclidean coordinates (30 customers, Q=100).",
    ),
    BenchmarkSpec(
        instance_id="A-n32-k5",
        vrp_urls=(
            f"{PYVRP_CVRPLIB}/A-n32-k5.vrp",
            f"{PYVRP_DATA}/A-n32-k5.vrp",
            "http://vrp.galgos.inf.puc-rio.br/media/com_vrp/instances/A/A-n32-k5.vrp",
        ),
        sol_urls=(
            f"{PYVRP_CVRPLIB}/A-n32-k5.sol",
            f"{PYVRP_DATA}/A-n32-k5.sol",
            "http://vrp.galgos.inf.puc-rio.br/media/com_vrp/instances/A/A-n32-k5.sol",
        ),
        license_name="MIT (PyVRP/VRPLIB test corpus; Augerat et al. Set A)",
        license_url=PYVRP_LICENSE,
        fleet_convention="unrestricted_matching_k5 (5 routes in optimal .sol)",
        fleet_mode="unrestricted",
        max_vehicles=None,
        expected_bks_cost=784,
        expected_bks_min_vehicles=5,
        bks_source="PyVRP/VRPLIB A-n32-k5.sol & Augerat et al. / CVRPLIB",
        proven_optimal=True,
        comparable=True,
        notes="Classic medium-small Augerat Set A benchmark (31 customers, Q=100).",
    ),
    BenchmarkSpec(
        instance_id="F-n72-k4",
        vrp_urls=(
            f"{PYVRP_CVRPLIB}/F-n72-k4.vrp",
            f"{PYVRP_DATA}/F-n72-k4.vrp",
            "http://vrp.galgos.inf.puc-rio.br/media/com_vrp/instances/F/F-n72-k4.vrp",
        ),
        sol_urls=(
            f"{PYVRP_CVRPLIB}/F-n72-k4.sol",
            f"{PYVRP_DATA}/F-n72-k4.sol",
            "http://vrp.galgos.inf.puc-rio.br/media/com_vrp/instances/F/F-n72-k4.sol",
        ),
        license_name="MIT (PyVRP/VRPLIB test corpus; Fisher problem 11)",
        license_url=PYVRP_LICENSE,
        fleet_convention="unrestricted_matching_k4 (4 routes in optimal .sol)",
        fleet_mode="unrestricted",
        max_vehicles=None,
        expected_bks_cost=237,
        expected_bks_min_vehicles=4,
        bks_source="PyVRP/VRPLIB F-n72-k4.sol & Fisher / CVRPLIB",
        proven_optimal=True,
        comparable=True,
        notes="71 customers, Q=30000, long routes.",
    ),
    BenchmarkSpec(
        instance_id="M-n101-k10",
        vrp_urls=(
            f"{PYVRP_CVRPLIB}/M-n101-k10.vrp",
            f"{PYVRP_DATA}/M-n101-k10.vrp",
            "http://vrp.galgos.inf.puc-rio.br/media/com_vrp/instances/M/M-n101-k10.vrp",
        ),
        sol_urls=(
            f"{PYVRP_CVRPLIB}/M-n101-k10.sol",
            f"{PYVRP_DATA}/M-n101-k10.sol",
            "http://vrp.galgos.inf.puc-rio.br/media/com_vrp/instances/M/M-n101-k10.sol",
        ),
        license_name="MIT (PyVRP/VRPLIB test corpus; Christofides et al. Set M)",
        license_url=PYVRP_LICENSE,
        fleet_convention="unrestricted_matching_k10 (10 routes in optimal .sol)",
        fleet_mode="unrestricted",
        max_vehicles=None,
        expected_bks_cost=820,
        expected_bks_min_vehicles=10,
        bks_source="PyVRP/VRPLIB M-n101-k10.sol & Christofides et al. / CVRPLIB",
        proven_optimal=True,
        comparable=True,
        notes="100 clustered customers, Q=200.",
    ),
    BenchmarkSpec(
        instance_id="X-n101-k25",
        vrp_urls=(
            f"{PYVRP_CVRPLIB}/X-n101-k25.vrp",
            f"{HGS_CVRP}/X-n101-k25.vrp",
            "http://vrp.galgos.inf.puc-rio.br/media/com_vrp/instances/X/X-n101-k25.vrp",
        ),
        sol_urls=(
            f"{PYVRP_CVRPLIB}/X-n101-k25.sol",
            f"{PYVRP_DATA}/X-n101-k25.sol",
            "http://vrp.galgos.inf.puc-rio.br/media/com_vrp/instances/X/X-n101-k25.sol",
        ),
        license_name="MIT (PyVRP/VRPLIB & vidalt/HGS-CVRP; Uchoa et al. 2017 Set X)",
        license_url=HGS_LICENSE,
        fleet_convention="unrestricted_set_x (filename k25 is LB; optimal .sol uses 26 routes)",
        fleet_mode="unrestricted",
        max_vehicles=None,
        expected_bks_cost=27591,
        expected_bks_min_vehicles=26,
        bks_source="PyVRP/VRPLIB X-n101-k25.sol & Uchoa et al. (2017) EJOR 257(3):845-858",
        proven_optimal=True,
        comparable=True,
        notes="Critical fleet-convention case: k25 is capacity LB, optimal BKS 27591 uses 26 routes.",
    ),
    BenchmarkSpec(
        instance_id="X-n200-k36",
        vrp_urls=(
            f"{HGS_CVRP}/X-n200-k36.vrp",
            "http://vrp.galgos.inf.puc-rio.br/media/com_vrp/instances/X/X-n200-k36.vrp",
        ),
        sol_urls=(
            "http://vrp.galgos.inf.puc-rio.br/media/com_vrp/instances/X/X-n200-k36.sol",
        ),
        license_name="MIT (vidalt/HGS-CVRP; Uchoa et al. 2017 Set X)",
        license_url=HGS_LICENSE,
        fleet_convention="unrestricted_set_x (filename k36 is LB; Set X allows unlimited fleet)",
        fleet_mode="unrestricted",
        max_vehicles=None,
        expected_bks_cost=58578,
        expected_bks_min_vehicles=36,
        bks_source="Uchoa et al. (2017) EJOR 257(3):845-858 / CVRPLIB",
        proven_optimal=True,
        comparable=True,
        notes="199 customers, Q=402; .sol unavailable in MIT GitHub mirrors if PUC-Rio unreachable.",
    ),
    BenchmarkSpec(
        instance_id="ORTEC-n242-k12",
        vrp_urls=(
            f"{PYVRP_CVRPLIB}/ORTEC-n242-k12.vrp",
        ),
        sol_urls=(
            f"{PYVRP_CVRPLIB}/ORTEC-n242-k12.sol",
        ),
        license_name="MIT (PyVRP/VRPLIB test corpus; ORTEC DIMACS Challenge CVRP)",
        license_url=PYVRP_LICENSE,
        fleet_convention="unrestricted_matching_k12 (12 routes in .sol)",
        fleet_mode="unrestricted",
        max_vehicles=None,
        expected_bks_cost=123750,
        expected_bks_min_vehicles=12,
        bks_source="PyVRP/VRPLIB ORTEC-n242-k12.sol & CVRPLIB DIMACS 2021",
        proven_optimal=False,
        comparable=True,
        notes="Real-world US grocery delivery EXPLICIT LOWER_ROW matrix (241 customers, Q=125); BKS not proven optimal.",
    ),
)


def _enable_ipv4_only() -> None:
    """Force IPv4 DNS resolution to prevent stalled IPv6 handshakes on Windows."""
    orig_getaddrinfo = socket.getaddrinfo

    def ipv4_getaddrinfo(*args: Any, **kwargs: Any) -> list[Any]:
        res = orig_getaddrinfo(*args, **kwargs)
        v4 = [item for item in res if item[0] == socket.AF_INET]
        return v4 if v4 else res

    socket.getaddrinfo = ipv4_getaddrinfo  # type: ignore[assignment]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch_first_available(urls: tuple[str, ...], timeout: int = 12) -> tuple[str, bytes]:
    errors: list[str] = []
    for url in urls:
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "PHEROMONE-DatasetFetcher/1.0"},
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if resp.status == 200:
                    return url, resp.read()
                errors.append(f"{url} -> HTTP {resp.status}")
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            errors.append(f"{url} -> {exc}")
    raise RuntimeError("All candidate URLs failed: " + "; ".join(errors))


def parse_vrp_text(text: str) -> dict[str, Any]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    headers: dict[str, str] = {}
    section: str | None = None
    coords: dict[int, tuple[float, float]] = {}
    demands: dict[int, int] = {}
    depots: list[int] = []
    edge_weights: list[int] = []

    section_headers = {
        "NODE_COORD_SECTION",
        "DEMAND_SECTION",
        "DEPOT_SECTION",
        "EDGE_WEIGHT_SECTION",
        "DISPLAY_DATA_SECTION",
        "EOF",
    }

    for line in lines:
        token = line.split()[0]
        if token in section_headers:
            section = token
            continue
        if section is None and ":" in line:
            k, v = line.split(":", 1)
            headers[k.strip().upper()] = v.strip()
        elif section == "NODE_COORD_SECTION":
            parts = line.split()
            coords[int(parts[0])] = (float(parts[1]), float(parts[2]))
        elif section == "DEMAND_SECTION":
            parts = line.split()
            demands[int(parts[0])] = int(float(parts[1]))
        elif section == "DEPOT_SECTION":
            node_id = int(line.split()[0])
            if node_id != -1:
                depots.append(node_id)
        elif section == "EDGE_WEIGHT_SECTION":
            edge_weights.extend(int(float(tok)) for tok in line.split())

    for unsupported in ("DISTANCE", "SERVICE_TIME", "TIME_WINDOW_SECTION"):
        if unsupported in headers:
            raise ValueError(f"Unsupported non-pure-CVRP header found: {unsupported}")

    if headers.get("TYPE", "").upper() != "CVRP":
        raise ValueError(f"Unexpected TYPE={headers.get('TYPE')}")

    dim = int(headers["DIMENSION"])
    capacity = int(float(headers["CAPACITY"]))
    ew_type = headers["EDGE_WEIGHT_TYPE"].upper()
    ew_format = headers.get("EDGE_WEIGHT_FORMAT", "").upper() or None
    depot_id = depots[0] if depots else 1

    if len(demands) != dim:
        raise ValueError(f"DEMAND_SECTION has {len(demands)} entries, expected {dim}")
    if demands.get(depot_id, -1) != 0:
        raise ValueError(f"Depot {depot_id} demand is {demands.get(depot_id)}, expected 0")

    dist = [[0] * dim for _ in range(dim)]
    if ew_type == "EUC_2D":
        if len(coords) != dim:
            raise ValueError(f"NODE_COORD_SECTION has {len(coords)} entries, expected {dim}")
        for i in range(1, dim + 1):
            xi, yi = coords[i]
            for j in range(i + 1, dim + 1):
                xj, yj = coords[j]
                d = int(math.floor(math.hypot(xi - xj, yi - yj) + 0.5))
                dist[i - 1][j - 1] = d
                dist[j - 1][i - 1] = d
    elif ew_type == "EXPLICIT":
        if ew_format != "LOWER_ROW":
            raise ValueError(f"Unsupported EXPLICIT format: {ew_format}")
        expected_len = dim * (dim - 1) // 2
        if len(edge_weights) != expected_len:
            raise ValueError(
                f"LOWER_ROW has {len(edge_weights)} entries, expected {expected_len}"
            )
        idx = 0
        for i in range(1, dim):
            for j in range(i):
                w = edge_weights[idx]
                idx += 1
                dist[i][j] = w
                dist[j][i] = w
    else:
        raise ValueError(f"Unsupported EDGE_WEIGHT_TYPE={ew_type}")

    total_demand = sum(demands.values())
    return {
        "name": headers["NAME"],
        "comment": headers.get("COMMENT", ""),
        "dimension": dim,
        "customer_count": dim - 1,
        "capacity": capacity,
        "edge_weight_type": ew_type,
        "edge_weight_format": ew_format,
        "depot_id": depot_id,
        "demands": demands,
        "coords": coords,
        "dist_matrix": dist,
        "total_demand": total_demand,
        "capacity_lower_bound_k": math.ceil(total_demand / capacity),
    }


def verify_sol_text(sol_text: str, parsed_vrp: dict[str, Any]) -> dict[str, Any]:
    routes: list[list[int]] = []
    declared_cost: int | None = None
    for raw_line in sol_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("Route"):
            rhs = line.split(":", 1)[1].strip()
            routes.append([int(x) for x in rhs.split()])
        elif line.lower().startswith("cost"):
            declared_cost = int(round(float(line.split()[1])))

    if not routes or declared_cost is None:
        raise ValueError("Missing routes or Cost line in .sol file")

    dim = parsed_vrp["dimension"]
    depot = parsed_vrp["depot_id"]
    demands = parsed_vrp["demands"]
    cap = parsed_vrp["capacity"]
    dist = parsed_vrp["dist_matrix"]

    flat = [c for r in routes for c in r]
    # CVRPLIB .sol convention: customers are 1..(dim-1) when depot==1, mapping to node_id = c + 1.
    if depot == 1 and min(flat) == 1 and max(flat) == dim - 1:
        offset = 1
    elif min(flat) == 2 and max(flat) == dim:
        offset = 0
    else:
        raise ValueError(
            f"Cannot map .sol customer IDs (min={min(flat)}, max={max(flat)}) for dim={dim}, depot={depot}"
        )

    visited: list[int] = []
    total_cost = 0
    for r_idx, route in enumerate(routes, start=1):
        if not route:
            raise ValueError(f"Empty route #{r_idx}")
        mapped = [c + offset for c in route]
        if depot in mapped:
            raise ValueError(f"Route #{r_idx} visits depot internally")
        load = sum(demands[node] for node in mapped)
        if load > cap:
            raise ValueError(f"Route #{r_idx} overload: {load} > {cap}")
        seq = [depot, *mapped, depot]
        rc = sum(dist[seq[k] - 1][seq[k + 1] - 1] for k in range(len(seq) - 1))
        total_cost += rc
        visited.extend(mapped)

    expected_customers = set(range(1, dim + 1)) - {depot}
    if len(visited) != len(expected_customers) or set(visited) != expected_customers:
        raise ValueError("Customer partition mismatch in .sol file")
    if total_cost != declared_cost:
        raise ValueError(
            f"Recomputed .sol cost {total_cost} != declared Cost {declared_cost}"
        )

    return {
        "sol_cost": declared_cost,
        "sol_recomputed_cost": total_cost,
        "sol_route_count": len(routes),
        "sol_customer_id_offset": offset,
        "sol_verified": True,
    }


def run(verify_only: bool = False, force: bool = False) -> dict[str, Any]:
    _enable_ipv4_only()
    CVRPLIB_DIR.mkdir(parents=True, exist_ok=True)
    now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    existing_by_id: dict[str, dict[str, Any]] = {}
    if MANIFEST_PATH.exists():
        try:
            old = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
            existing_by_id = {item["id"]: item for item in old.get("instances", [])}
        except (OSError, json.JSONDecodeError, KeyError):
            existing_by_id = {}

    entries: list[dict[str, Any]] = []
    for spec in BENCHMARKS:
        vrp_path = CVRPLIB_DIR / f"{spec.instance_id}.vrp"
        sol_path = CVRPLIB_DIR / f"{spec.instance_id}.sol"
        prev = existing_by_id.get(spec.instance_id, {})

        if verify_only:
            if not vrp_path.exists():
                raise FileNotFoundError(f"Missing local VRP file: {vrp_path}")
            vrp_bytes = vrp_path.read_bytes()
            vrp_url = prev.get("source_url", spec.vrp_urls[0])
            retrieved_at = prev.get("retrieved_at", now_iso)
        elif vrp_path.exists() and not force:
            vrp_bytes = vrp_path.read_bytes()
            vrp_url = prev.get("source_url", spec.vrp_urls[0])
            retrieved_at = prev.get("retrieved_at", now_iso)
        else:
            vrp_url, vrp_bytes = fetch_first_available(spec.vrp_urls)
            vrp_path.write_bytes(vrp_bytes)
            retrieved_at = now_iso

        vrp_sha = sha256_bytes(vrp_bytes)
        if verify_only and prev.get("sha256") and prev["sha256"] != vrp_sha:
            raise ValueError(f"{spec.instance_id}: SHA-256 mismatch vs manifest.json")
        parsed = parse_vrp_text(vrp_bytes.decode("utf-8", errors="replace"))

        sol_meta: dict[str, Any] = {
            "sol_path": None,
            "sol_url": None,
            "sol_sha256": None,
            "sol_route_count": None,
            "sol_recomputed_cost": None,
            "sol_verified": False,
        }

        sol_bytes: bytes | None = None
        sol_url: str | None = None
        if verify_only:
            if sol_path.exists():
                sol_bytes = sol_path.read_bytes()
                sol_url = prev.get("sol_url") or (spec.sol_urls[0] if spec.sol_urls else None)
        elif sol_path.exists() and not force:
            sol_bytes = sol_path.read_bytes()
            sol_url = prev.get("sol_url") or (spec.sol_urls[0] if spec.sol_urls else None)
        else:
            try:
                sol_url, sol_bytes = fetch_first_available(spec.sol_urls, timeout=8)
                sol_path.write_bytes(sol_bytes)
            except RuntimeError:
                sol_bytes = None
                sol_url = None

        if sol_bytes is not None:
            sol_sha = sha256_bytes(sol_bytes)
            if verify_only and prev.get("sol_sha256") and prev["sol_sha256"] != sol_sha:
                raise ValueError(f"{spec.instance_id}: .sol SHA-256 mismatch vs manifest.json")
            sol_info = verify_sol_text(sol_bytes.decode("utf-8", errors="replace"), parsed)
            if (
                spec.expected_bks_cost is not None
                and sol_info["sol_recomputed_cost"] != spec.expected_bks_cost
            ):
                raise ValueError(
                    f"{spec.instance_id}: .sol cost {sol_info['sol_recomputed_cost']} "
                    f"!= expected {spec.expected_bks_cost}"
                )
            sol_meta = {
                "sol_path": str(sol_path.relative_to(DATA_DIR.parent)).replace("\\", "/"),
                "sol_url": sol_url,
                "sol_sha256": sol_sha,
                **sol_info,
            }
            bks_cost = sol_info["sol_cost"]
            bks_min_vehicles = sol_info["sol_route_count"]
        else:
            bks_cost = spec.expected_bks_cost
            bks_min_vehicles = spec.expected_bks_min_vehicles

        # Cross-verify X-n101-k25 against second mirror if fetching live
        mirror_match: dict[str, Any] | None = prev.get("mirror_verification")
        if not verify_only and spec.instance_id == "X-n101-k25":
            try:
                alt_url, alt_bytes = fetch_first_available((f"{HGS_CVRP}/X-n101-k25.vrp",), timeout=8)
                alt_sha = sha256_bytes(alt_bytes)
                alt_parsed = parse_vrp_text(alt_bytes.decode("utf-8", errors="replace"))
                mirror_match = {
                    "mirror_url": alt_url,
                    "mirror_sha256": alt_sha,
                    "byte_identical": alt_sha == vrp_sha,
                    "lf_normalized_equal": (
                        vrp_bytes.replace(b"\r\n", b"\n") == alt_bytes.replace(b"\r\n", b"\n")
                    ),
                    "parsed_equivalent": (
                        parsed["coords"] == alt_parsed["coords"]
                        and parsed["demands"] == alt_parsed["demands"]
                        and parsed["dist_matrix"] == alt_parsed["dist_matrix"]
                    ),
                }
            except RuntimeError:
                pass

        entry = {
            "id": spec.instance_id,
            "path": str(vrp_path.relative_to(DATA_DIR.parent)).replace("\\", "/"),
            "source_url": vrp_url,
            "license": spec.license_name,
            "license_url": spec.license_url,
            "retrieved_at": retrieved_at,
            "sha256": vrp_sha,
            "edge_weight_type": parsed["edge_weight_type"],
            "edge_weight_format": parsed["edge_weight_format"],
            "total_nodes": parsed["dimension"],
            "customer_count": parsed["customer_count"],
            "capacity": parsed["capacity"],
            "total_demand": parsed["total_demand"],
            "capacity_lower_bound_k": parsed["capacity_lower_bound_k"],
            "fleet_convention": spec.fleet_convention,
            "fleet_policy": {
                "mode": spec.fleet_mode,
                "max_vehicles": spec.max_vehicles,
            },
            "bks_cost": bks_cost,
            "bks_min_vehicles": bks_min_vehicles,
            "bks_source": spec.bks_source,
            "bks_snapshot_date": SNAPSHOT_DATE,
            "proven_optimal": spec.proven_optimal,
            "comparable": spec.comparable,
            "comment": parsed["comment"],
            "notes": spec.notes,
            **sol_meta,
        }
        if mirror_match is not None:
            entry["mirror_verification"] = mirror_match
        entries.append(entry)

    manifest = {
        "schema_version": "1.0",
        "generated_at": now_iso,
        "snapshot_date": SNAPSHOT_DATE,
        "count": len(entries),
        "instances": entries,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch & verify MIT-licensed CVRPLIB datasets.")
    parser.add_argument("--verify-only", action="store_true", help="Verify local files without fetching.")
    parser.add_argument("--force", action="store_true", help="Re-download existing files.")
    args = parser.parse_args()

    manifest = run(verify_only=args.verify_only, force=args.force)
    for item in manifest["instances"]:
        print(
            f"[OK] {item['id']:14s} | n={item['customer_count']:3d} | Q={item['capacity']:5d} | "
            f"type={item['edge_weight_type']:8s} | BKS={item['bks_cost']} (routes={item['bks_min_vehicles']}) | "
            f"sol_verified={item['sol_verified']} | sha256={item['sha256'][:12]}..."
        )
    print(f"Wrote {MANIFEST_PATH} with {manifest['count']} verified CVRPLIB instances.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
