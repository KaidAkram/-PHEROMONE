#!/usr/bin/env python3
"""Deterministic generator and verifier for PHEROMONE synthetic & stress fixtures.

Generates schema_version="1.0" JSON instances matching docs/ARCHITECTURE.md §3.1
inside data/fixtures/ (plus TSPLIB .vrp files for standard Euclidean fixtures),
and solves small instances exactly via subset-partitioning dynamic programming
to record verified exact optima / infeasibility proofs.
"""

from __future__ import annotations

import itertools
import json
import math
from pathlib import Path
import random
import sys
from typing import Any


FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
SNAPSHOT_DATE = "2026-12-02"


def tsplib_euc_2d(x1: float, y1: float, x2: float, y2: float) -> int:
    return int(math.floor(math.hypot(x1 - x2, y1 - y2) + 0.5))


def distance_matrix(nodes: list[dict[str, Any]]) -> list[list[int]]:
    n = len(nodes)
    mat = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            d = tsplib_euc_2d(nodes[i]["x"], nodes[i]["y"], nodes[j]["x"], nodes[j]["y"])
            mat[i][j] = d
            mat[j][i] = d
    return mat


def solve_exact_dp(
    nodes: list[dict[str, Any]],
    capacity: int,
    max_vehicles: int | None = None,
) -> tuple[int | None, int | None, list[tuple[int, ...]] | None]:
    """Exact subset-partitioning DP for tiny CVRP instances (n <= 12)."""
    customers = [node["index"] for node in nodes if not node["is_depot"]]
    n_cust = len(customers)
    if n_cust == 0:
        return 0, 0, []
    for c in customers:
        if nodes[c]["demand"] > capacity:
            return None, None, None

    dist = distance_matrix(nodes)
    best_route: dict[int, tuple[int, tuple[int, ...]]] = {}

    for r_len in range(1, n_cust + 1):
        for comb in itertools.combinations(customers, r_len):
            load = sum(nodes[c]["demand"] for c in comb)
            if load > capacity:
                continue
            mask = sum(1 << (c - 1) for c in comb)
            best_c: int | None = None
            best_seq: tuple[int, ...] | None = None
            for perm in itertools.permutations(comb):
                seq = (0, *perm, 0)
                cost = sum(dist[seq[k]][seq[k + 1]] for k in range(len(seq) - 1))
                if best_c is None or cost < best_c:
                    best_c = cost
                    best_seq = seq
            assert best_c is not None and best_seq is not None
            best_route[mask] = (best_c, best_seq)

    full_mask = (1 << n_cust) - 1
    # DP state: (mask, route_count) -> (cost, routes)
    dp: dict[tuple[int, int], tuple[int, list[tuple[int, ...]]]] = {(0, 0): (0, [])}
    limit_k = max_vehicles if max_vehicles is not None else n_cust

    for mask in range(1, full_mask + 1):
        sub = mask
        while sub:
            if sub in best_route:
                rc, seq = best_route[sub]
                prev_mask = mask ^ sub
                for k in range(limit_k):
                    prev = dp.get((prev_mask, k))
                    if prev is None:
                        continue
                    cand_cost = prev[0] + rc
                    key = (mask, k + 1)
                    cur = dp.get(key)
                    if cur is None or cand_cost < cur[0]:
                        dp[key] = (cand_cost, [*prev[1], seq])
            sub = (sub - 1) & mask

    best_overall: tuple[int, int, list[tuple[int, ...]]] | None = None
    for k in range(1, limit_k + 1):
        res = dp.get((full_mask, k))
        if res is not None:
            if best_overall is None or res[0] < best_overall[0]:
                best_overall = (res[0], k, res[1])

    if best_overall is None:
        return None, None, None
    return best_overall


def make_instance(
    *,
    instance_id: str,
    name: str,
    coords_and_demands: list[tuple[float, float, int]],
    capacity: int,
    fleet_mode: str = "unrestricted",
    max_vehicles: int | None = None,
    bks_cost: int | None = None,
    bks_min_vehicles: int | None = None,
    proven_optimal: bool = False,
    comparable: bool = True,
    bks_source: str | None = None,
    notes: str = "",
) -> dict[str, Any]:
    nodes = [
        {
            "index": idx,
            "original_id": idx,
            "x": float(x),
            "y": float(y),
            "demand": int(q),
            "is_depot": idx == 0,
        }
        for idx, (x, y, q) in enumerate(coords_and_demands)
    ]
    return {
        "schema_version": "1.0",
        "id": instance_id,
        "name": name,
        "source": "synthetic",
        "provenance": {
            "url": None,
            "sha256": None,
            "license": (
                f"Original PHEROMONE synthetic fixture (MIT) — {notes}"
                if notes
                else "Original PHEROMONE synthetic fixture (MIT)"
            ),
            "snapshot_date": SNAPSHOT_DATE,
            "fleet_policy_source": "synthetic",
        },
        "edge_weight_type": "EUC_2D",
        "objective_unit": "integer_tsplib",
        "depot_id": 0,
        "nodes": nodes,
        "capacity": int(capacity),
        "fleet_policy": {
            "mode": fleet_mode,
            "max_vehicles": max_vehicles,
        },
        "explicit_matrix": None,
        "bks": {
            "cost": bks_cost,
            "min_vehicles": bks_min_vehicles,
            "proven_optimal": proven_optimal,
            "comparable": comparable,
            "source": bks_source,
        },
    }


def to_tsplib_vrp(instance: dict[str, Any]) -> str:
    nodes = instance["nodes"]
    lines = [
        f"NAME : {instance['id']}",
        f"COMMENT : Synthetic PHEROMONE fixture ({instance['name']}); TSPLIB 1-indexed node IDs",
        "TYPE : CVRP",
        f"DIMENSION : {len(nodes)}",
        "EDGE_WEIGHT_TYPE : EUC_2D",
        f"CAPACITY : {instance['capacity']}",
        "NODE_COORD_SECTION",
    ]
    for node in nodes:
        lines.append(f"{node['index'] + 1} {int(node['x']) if float(node['x']).is_integer() else node['x']} {int(node['y']) if float(node['y']).is_integer() else node['y']}")
    lines.append("DEMAND_SECTION")
    for node in nodes:
        lines.append(f"{node['index'] + 1} {node['demand']}")
    lines.extend(["DEPOT_SECTION", "1", "-1", "EOF"])
    return "\n".join(lines) + "\n"


def build_all() -> list[tuple[dict[str, Any], bool]]:
    fixtures: list[tuple[dict[str, Any], bool]] = []

    # 1. tiny-6: hand-worked example & Act 04 canonical fixture
    tiny6_nodes = [
        (0, 0, 0),    # Depot
        (3, 4, 5),    # C1
        (7, 7, 4),    # C2
        (9, 7, 8),    # C3 (closest to C2, masked when rem=6)
        (7, 11, 4),   # C4
        (3, 12, 3),   # C5
        (-3, 7, 5),   # C6
    ]
    tiny6_tmp = make_instance(
        instance_id="tiny-6",
        name="Tiny-6 Hand-Worked & Act 04 Reference",
        coords_and_demands=tiny6_nodes,
        capacity=15,
    )
    opt_cost, opt_k, opt_routes = solve_exact_dp(tiny6_tmp["nodes"], 15)
    assert opt_cost == 59 and opt_k == 2, (opt_cost, opt_k, opt_routes)
    tiny6 = make_instance(
        instance_id="tiny-6",
        name="Tiny-6 Hand-Worked & Act 04 Reference",
        coords_and_demands=tiny6_nodes,
        capacity=15,
        bks_cost=opt_cost,
        bks_min_vehicles=opt_k,
        proven_optimal=True,
        comparable=True,
        bks_source=f"Exhaustive exact DP ({opt_routes})",
        notes="Synthetic 1-depot + 6-customer fixture; designed so C3 (d(2,3)=2, q=8) is capacity-masked after 0->1->2 (rem=6).",
    )
    fixtures.append((tiny6, True))

    # 2. synthetic-city-18: stylized miniature city districts for 3D hero & lab
    city18_nodes = [
        (50, 50, 0),   # 0: Central Logistics Hub (Depot)
        (54, 62, 7),   # 1: Civic North
        (61, 68, 9),   # 2: University Quarter
        (70, 74, 8),   # 3: Observatory Hill
        (76, 58, 10),  # 4: Tech Campus East
        (82, 49, 6),   # 5: Solar Park
        (74, 37, 11),  # 6: Freight Rail Yard
        (65, 29, 9),   # 7: Harbor East
        (55, 22, 12),  # 8: Container Quay
        (44, 24, 8),   # 9: Maritime Market
        (34, 31, 7),   # 10: South Foundry
        (24, 39, 10),  # 11: West Industrial
        (20, 51, 9),   # 12: Canal Warehouse
        (26, 63, 8),   # 13: Old Mill District
        (35, 72, 11),  # 14: Botanical Park
        (44, 78, 6),   # 15: Northgate
        (43, 57, 7),   # 16: Old Town Square
        (60, 46, 8),   # 17: Central Exchange
        (38, 44, 9),   # 18: Riverfront Arts
    ]
    city18 = make_instance(
        instance_id="synthetic-city-18",
        name="Synthetic Miniature City (18 Districts)",
        coords_and_demands=city18_nodes,
        capacity=40,
        notes="Synthetic 18-district miniature city for interactive 3D hero & lab storytelling.",
    )
    fixtures.append((city18, True))

    # 3. synthetic-clustered-24: 4 spatial clusters around central depot
    rng_cluster = random.Random(202601)
    cluster_centers = [(22, 78), (78, 78), (78, 22), (22, 22)]
    clustered24_nodes: list[tuple[float, float, int]] = [(50, 50, 0)]
    for cx, cy in cluster_centers:
        for _ in range(6):
            x = max(5, min(95, cx + rng_cluster.randint(-9, 9)))
            y = max(5, min(95, cy + rng_cluster.randint(-9, 9)))
            q = rng_cluster.randint(6, 13)
            clustered24_nodes.append((x, y, q))
    clustered24 = make_instance(
        instance_id="synthetic-clustered-24",
        name="Synthetic Clustered-24 (4 Quadrants)",
        coords_and_demands=clustered24_nodes,
        capacity=45,
        notes="Synthetic 24-customer clustered stress instance (seed=202601, 4 clusters x 6 nodes).",
    )
    fixtures.append((clustered24, True))

    # 4. synthetic-radial-20: 5 radial spokes x 4 nodes (inner & outer concentric rings)
    radial20_nodes: list[tuple[float, float, int]] = [(50, 50, 0)]
    rng_radial = random.Random(202602)
    for spoke in range(5):
        angle = 2.0 * math.pi * spoke / 5.0
        for ring_r in (15.0, 24.0, 33.0, 42.0):
            x = round(50.0 + ring_r * math.cos(angle))
            y = round(50.0 + ring_r * math.sin(angle))
            q = rng_radial.randint(5, 11)
            radial20_nodes.append((x, y, q))
    radial20 = make_instance(
        instance_id="synthetic-radial-20",
        name="Synthetic Radial-20 (5 Spokes x 4 Rings)",
        coords_and_demands=radial20_nodes,
        capacity=35,
        notes="Synthetic 20-customer radial spoke geometry (seed=202602).",
    )
    fixtures.append((radial20, True))

    # 5. stress-coincident: zero-distance duplicate coordinates
    coincident_nodes = [
        (0, 0, 0),
        (10, 10, 5),
        (10, 10, 4),  # coincident with C1 -> d(1,2)=0
        (25, 5, 6),
        (25, 5, 5),   # coincident with C3 -> d(3,4)=0
        (15, 22, 4),
        (-8, 12, 5),
    ]
    c_tmp = make_instance(
        instance_id="stress-coincident",
        name="Stress: Coincident Zero-Distance Customers",
        coords_and_demands=coincident_nodes,
        capacity=15,
    )
    c_opt, c_k, c_routes = solve_exact_dp(c_tmp["nodes"], 15)
    fixtures.append((
        make_instance(
            instance_id="stress-coincident",
            name="Stress: Coincident Zero-Distance Customers",
            coords_and_demands=coincident_nodes,
            capacity=15,
            bks_cost=c_opt,
            bks_min_vehicles=c_k,
            proven_optimal=True,
            comparable=True,
            bks_source=f"Exhaustive exact DP ({c_routes})",
            notes="Synthetic adversarial fixture with c_12=0 and c_34=0 testing epsilon guard in eta_ij=1/max(c_ij,eps).",
        ),
        False,
    ))

    # 6. stress-demand-eq-q: customers whose demand exactly equals Q
    eq_q_nodes = [
        (0, 0, 0),
        (12, 0, 20),  # q == Q
        (0, 15, 20),  # q == Q
        (-10, -10, 20),  # q == Q
        (8, 8, 7),
        (10, 10, 8),
        (5, 12, 5),
    ]
    eq_tmp = make_instance(
        instance_id="stress-demand-eq-q",
        name="Stress: Customer Demand Equal to Capacity (q_i == Q)",
        coords_and_demands=eq_q_nodes,
        capacity=20,
    )
    eq_opt, eq_k, eq_routes = solve_exact_dp(eq_tmp["nodes"], 20)
    fixtures.append((
        make_instance(
            instance_id="stress-demand-eq-q",
            name="Stress: Customer Demand Equal to Capacity (q_i == Q)",
            coords_and_demands=eq_q_nodes,
            capacity=20,
            bks_cost=eq_opt,
            bks_min_vehicles=eq_k,
            proven_optimal=True,
            comparable=True,
            bks_source=f"Exhaustive exact DP ({eq_routes})",
            notes="Synthetic adversarial fixture where 3 customers have q_i == Q=20, forcing dedicated out-and-back routes.",
        ),
        False,
    ))

    # 7. stress-single-customer: n = 1
    single_nodes = [
        (0, 0, 0),
        (30, 40, 7),
    ]
    s_tmp = make_instance(
        instance_id="stress-single-customer",
        name="Stress: Single Customer (n=1)",
        coords_and_demands=single_nodes,
        capacity=15,
    )
    s_opt, s_k, s_routes = solve_exact_dp(s_tmp["nodes"], 15)
    assert s_opt == 100 and s_k == 1
    fixtures.append((
        make_instance(
            instance_id="stress-single-customer",
            name="Stress: Single Customer (n=1)",
            coords_and_demands=single_nodes,
            capacity=15,
            bks_cost=s_opt,
            bks_min_vehicles=s_k,
            proven_optimal=True,
            comparable=True,
            bks_source=f"Exhaustive exact DP ({s_routes})",
            notes="Synthetic minimal non-empty fixture (1 depot + 1 customer, exact cost 100).",
        ),
        False,
    ))

    # 8. stress-empty: n = 0
    fixtures.append((
        make_instance(
            instance_id="stress-empty",
            name="Stress: Empty Customer Set (n=0)",
            coords_and_demands=[(0, 0, 0)],
            capacity=15,
            bks_cost=0,
            bks_min_vehicles=None,
            proven_optimal=True,
            comparable=True,
            bks_source="Trivial empty customer set (0 routes, cost 0)",
            notes="Synthetic boundary fixture with 0 customers; tests documented empty-instance policy.",
        ),
        False,
    ))

    # 9. stress-impossible-demand: q_i > Q
    fixtures.append((
        make_instance(
            instance_id="stress-impossible-demand",
            name="Stress: Impossible Demand (q_i > Q)",
            coords_and_demands=[
                (0, 0, 0),
                (5, 0, 6),
                (0, 5, 7),
                (8, 8, 20),  # q_3 = 20 > Q = 15
                (-5, 4, 5),
            ],
            capacity=15,
            bks_cost=None,
            bks_min_vehicles=None,
            proven_optimal=True,
            comparable=False,
            bks_source="Proven infeasible: customer 3 demand (20) > capacity (15)",
            notes="Synthetic infeasible fixture testing immediate q_i > Q infeasibility proof.",
        ),
        False,
    ))

    # 10. stress-packing-trap: fixed K=2 where ceil(sum q_i / Q) == 2 <= K yet bin-packing is impossible
    pack_nodes = [
        (0, 0, 0),
        (5, 0, 6),
        (0, 5, 6),
        (-5, 0, 6),
        (0, -5, 2),
    ]
    pack_tmp = make_instance(
        instance_id="stress-packing-trap",
        name="Stress: Fixed-K=2 Capacity Lower-Bound Counterexample",
        coords_and_demands=pack_nodes,
        capacity=10,
        fleet_mode="fixed_max",
        max_vehicles=2,
    )
    p_opt, p_k, _ = solve_exact_dp(pack_tmp["nodes"], 10, max_vehicles=2)
    assert p_opt is None, f"Expected packing-trap infeasible for K=2, got {p_opt}"
    fixtures.append((
        make_instance(
            instance_id="stress-packing-trap",
            name="Stress: Fixed-K=2 Capacity Lower-Bound Counterexample",
            coords_and_demands=pack_nodes,
            capacity=10,
            fleet_mode="fixed_max",
            max_vehicles=2,
            bks_cost=None,
            bks_min_vehicles=None,
            proven_optimal=True,
            comparable=False,
            bks_source="Proven infeasible for K=2: sum(q_i)=20 <= 2*10 so ceil(sum q/Q)=2, yet 3 customers have q=6 > Q/2.",
            notes="Proves ceil(sum q_i / Q) <= K is necessary only, NOT sufficient for feasibility.",
        ),
        False,
    ))

    # 11. stress-greedy-trap: fixed K=2 IS feasible, yet greedy packing fails unless depot return occurs early
    greedy_nodes = [
        (0, 0, 0),
        (3, 0, 3),   # closest to depot (d=3, q=3)
        (6, 0, 4),   # closest to C1 (d=3, q=4) -> greedy merges C1+C2 (load=7), stranding C3(q=6) and C4(q=6)
        (0, 8, 6),   # q=6
        (0, -8, 6),  # q=6
    ]
    g_tmp = make_instance(
        instance_id="stress-greedy-trap",
        name="Stress: Fixed-K=2 Solvable Greedy Packing Trap",
        coords_and_demands=greedy_nodes,
        capacity=10,
        fleet_mode="fixed_max",
        max_vehicles=2,
    )
    g_opt, g_k, g_routes = solve_exact_dp(g_tmp["nodes"], 10, max_vehicles=2)
    assert g_opt is not None and g_k == 2, (g_opt, g_k, g_routes)
    fixtures.append((
        make_instance(
            instance_id="stress-greedy-trap",
            name="Stress: Fixed-K=2 Solvable Greedy Packing Trap",
            coords_and_demands=greedy_nodes,
            capacity=10,
            fleet_mode="fixed_max",
            max_vehicles=2,
            bks_cost=g_opt,
            bks_min_vehicles=g_k,
            proven_optimal=True,
            comparable=True,
            bks_source=f"Exhaustive exact DP for K=2 ({g_routes})",
            notes="Solvable in K=2 ([0,1,3,0] + [0,2,4,0]), whereas greedy nearest-neighbor packs [0,1,2,0] and gets trapped needing 3 trucks.",
        ),
        False,
    ))

    return fixtures


def main() -> int:
    FIXTURES_DIR.mkdir(parents=True, exist_ok=True)
    fixtures = build_all()
    for inst, write_vrp in fixtures:
        json_path = FIXTURES_DIR / f"{inst['id']}.json"
        json_path.write_text(json.dumps(inst, indent=2) + "\n", encoding="utf-8")
        if write_vrp:
            vrp_path = FIXTURES_DIR / f"{inst['id']}.vrp"
            vrp_path.write_text(to_tsplib_vrp(inst), encoding="utf-8")
        print(
            f"[OK] {inst['id']:25s} | n={len(inst['nodes'])-1:2d} | Q={inst['capacity']:2d} | "
            f"fleet={inst['fleet_policy']['mode']}({inst['fleet_policy']['max_vehicles']}) | "
            f"opt={inst['bks']['cost']} (k={inst['bks']['min_vehicles']})"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
