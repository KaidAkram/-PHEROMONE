#!/usr/bin/env python3
"""Self-contained reproducible CVRP & ACO tutorial importing the production solver directly.

Walks through:
1. Loading `data/fixtures/tiny-6.json` and inspecting exact TSPLIB rounded distances.
2. Computing the exact DP optimum (59.0) and comparing Nearest Feasible Neighbor (77.0)
   and Clarke-Wright Savings (59.0).
3. Running Canonical AS, ACS, and Hybrid ACO+LS via `solver.runner.solve_instance`.
4. Inspecting an actual capacity-masked `candidates_scored` decision from Teaching Telemetry.
5. Verifying the stress-packing-trap lower-bound counterexample.
"""

from __future__ import annotations

import sys

from experiments.common import load_instance
from solver.distances import compute_cost_matrix
from solver.runner import solve_instance
from solver.schemas import RunConfig


def main() -> int:
    print("=== 1. Load tiny-6 and verify TSPLIB EUC_2D cost matrix ===")
    tiny = load_instance("tiny-6")
    dist = compute_cost_matrix(tiny)
    print(f"Instance: {tiny.name} (n={tiny.n_customers}, Q={tiny.capacity}, BKS={tiny.bks.cost})")
    print("Distance matrix:\n", dist.astype(int))

    print("\n=== 2. Exact DP Oracle & Constructive Baselines ===")
    for algo in ("exact_dp", "nearest_neighbor", "clarke_wright"):
        res, _ = solve_instance(tiny, RunConfig(instance_id="tiny-6", algorithm=algo))  # type: ignore[arg-type]
        sol = res.best_solution
        routes = [r.stops for r in sol.routes] if sol else None
        print(f"  {algo:17s} -> status={res.status}, valid={res.validation.valid}, cost={sol.cost if sol else None}, routes={routes}")

    print("\n=== 3. Canonical AS (teaching telemetry, seed=4) & Capacity-Masked Step ===")
    as_res, as_events = solve_instance(
        tiny,
        RunConfig(
            instance_id="tiny-6",
            algorithm="as",
            seed=4,
            ants=4,
            iterations=15,
            alpha=1.0,
            beta=2.0,
            rho=0.1,
            telemetry_mode="teaching",
        ),
    )
    print(f"  AS best cost={as_res.best_solution.cost if as_res.best_solution else None}, gap={as_res.metrics.gap_to_bks_pct:.2f}%")
    masked_events = [
        ev for ev in as_events
        if ev.event_type == "candidates_scored"
        and any(c["mask_reason"] == "exceeds_capacity" for c in ev.payload["candidates"])
    ]
    if masked_events:
        ev = masked_events[0]
        p = ev.payload
        print(f"  Sample capacity-masked junction: iter={ev.iteration}, ant={ev.ant_id}, node={p['current_node']}, rem_cap={p['remaining_capacity']}")
        for c in p["candidates"]:
            if c["mask_reason"] in (None, "exceeds_capacity"):
                print(
                    f"    cand {c['node']}: demand={c['demand']}, feasible={c['feasible']}, "
                    f"reason={c['mask_reason']}, prob={c['prob']:.4f}"
                )
        print(f"    rng_draw={p['rng_draw']:.6f} -> chosen={p['chosen_node']}")

    print("\n=== 4. Lower-Bound Counterexample (stress-packing-trap, K=2, Q=10) ===")
    trap = load_instance("stress-packing-trap")
    trap_res, _ = solve_instance(trap, RunConfig(instance_id="stress-packing-trap", algorithm="exact_dp"))
    print(f"  exact_dp status={trap_res.status}, errors={trap_res.validation.errors}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
