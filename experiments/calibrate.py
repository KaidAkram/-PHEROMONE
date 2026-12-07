#!/usr/bin/env python3
"""Held-out hyperparameter calibration strictly disjoint from evaluation benchmarks."""

from __future__ import annotations

import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from typing import Any

import numpy as np

from experiments.common import (
    BENCHMARKS_DIR,
    collect_environment_metadata,
    load_instance,
    run_jobs_parallel,
)
from solver.schemas import RunConfig

# Strictly disjoint calibration subset (excluded from held-out evaluation benchmarks A/E/B/F/M/X)
TUNING_INSTANCES = ["P-n16-k8", "synthetic-clustered-24", "synthetic-radial-20"]
HELD_OUT_EVAL_INSTANCES = [
    "E-n13-k4",
    "B-n31-k5",
    "A-n32-k5",
    "F-n72-k4",
    "M-n101-k10",
    "X-n101-k25",
    "X-n200-k36",
    "ORTEC-n242-k12",
]


def main() -> int:
    t0 = time.perf_counter()
    candidate_profiles: list[dict[str, Any]] = [
        {"profile_id": "acs_star_b2.5_r0.1_q0.9_k2", "aco_variant": "acs", "alpha": 1.0, "beta": 2.5, "rho": 0.1, "q0": 0.9, "xi": 0.1, "local_search": "2opt_relocate_swap_star", "ls_top_k": 2},
        {"profile_id": "acs_star_b2.5_r0.1_q0.9_k4", "aco_variant": "acs", "alpha": 1.0, "beta": 2.5, "rho": 0.1, "q0": 0.9, "xi": 0.1, "local_search": "2opt_relocate_swap_star", "ls_top_k": 4},
        {"profile_id": "acs_star_b3.5_r0.15_q0.9_k2", "aco_variant": "acs", "alpha": 1.0, "beta": 3.5, "rho": 0.15, "q0": 0.9, "xi": 0.1, "local_search": "2opt_relocate_swap_star", "ls_top_k": 2},
        {"profile_id": "acs_star_b3.0_r0.2_q0.85_k4", "aco_variant": "acs", "alpha": 1.0, "beta": 3.0, "rho": 0.2, "q0": 0.85, "xi": 0.1, "local_search": "2opt_relocate_swap_star", "ls_top_k": 4},
        {"profile_id": "mmas_star_b2.5_r0.2_k2", "aco_variant": "mmas", "alpha": 1.0, "beta": 2.5, "rho": 0.2, "q0": 0.0, "xi": 0.1, "local_search": "2opt_relocate_swap_star", "ls_top_k": 2},
        {"profile_id": "mmas_star_b2.5_r0.2_k4", "aco_variant": "mmas", "alpha": 1.0, "beta": 2.5, "rho": 0.2, "q0": 0.0, "xi": 0.1, "local_search": "2opt_relocate_swap_star", "ls_top_k": 4},
        {"profile_id": "mmas_star_b3.5_r0.15_k4", "aco_variant": "mmas", "alpha": 1.0, "beta": 3.5, "rho": 0.15, "q0": 0.0, "xi": 0.1, "local_search": "2opt_relocate_swap_star", "ls_top_k": 4},
    ]

    jobs: list[tuple[str, str, str, str, RunConfig]] = []
    seeds = [101, 102, 103, 104, 105]
    for iid in TUNING_INSTANCES:
        for prof in candidate_profiles:
            for seed in seeds:
                jobs.append((
                    "calibration",
                    "heldout_tuning",
                    prof["profile_id"],
                    iid,
                    RunConfig(
                        instance_id=iid,
                        algorithm="hybrid_aco",
                        aco_variant=prof["aco_variant"],
                        alpha=prof["alpha"],
                        beta=prof["beta"],
                        rho=prof["rho"],
                        q0=prof["q0"],
                        xi=prof["xi"],
                        local_search=prof["local_search"],
                        ls_top_k=prof["ls_top_k"],
                        ants=16,
                        iterations=30,
                        seed=seed,
                        telemetry_mode="benchmark",
                    ),
                ))

    print(f"[CALIBRATE] Evaluating {len(candidate_profiles)} profiles x {len(TUNING_INSTANCES)} tuning instances x {len(seeds)} seeds = {len(jobs)} runs...", flush=True)
    rows, _ = run_jobs_parallel(jobs, max_workers=10, progress_every=30, label="CALIBRATE")

    # Compute per-instance best median reference so multi-scale tuning costs normalize fairly
    ref_cost: dict[str, float] = {}
    for iid in TUNING_INSTANCES:
        costs = [float(r["cost"]) for r in rows if r["instance_id"] == iid and r["cost"] is not None]
        ref_cost[iid] = min(costs) if costs else 1.0

    scoreboard: list[dict[str, Any]] = []
    for prof in candidate_profiles:
        pid = prof["profile_id"]
        sub = [r for r in rows if r["tag"] == pid and r["cost"] is not None]
        rel_excess = [((float(r["cost"]) - ref_cost[r["instance_id"]]) / max(1e-9, ref_cost[r["instance_id"]])) * 100.0 for r in sub]
        times = [float(r["total_elapsed_ms"]) for r in sub if r["total_elapsed_ms"] is not None]
        mean_rel = float(np.mean(rel_excess)) if rel_excess else 999.0
        med_ms = float(np.median(times)) if times else 999999.0
        per_inst = {}
        for iid in TUNING_INSTANCES:
            ic = [float(r["cost"]) for r in sub if r["instance_id"] == iid]
            per_inst[iid] = round(float(np.median(ic)), 2) if ic else None
        scoreboard.append({
            "profile_id": pid,
            "config": {k: v for k, v in prof.items() if k != "profile_id"},
            "runs": len(sub),
            "mean_excess_pct": round(mean_rel, 4),
            "median_elapsed_ms": round(med_ms, 2),
            "per_instance_median": per_inst,
        })

    scoreboard.sort(key=lambda item: (item["mean_excess_pct"], item["median_elapsed_ms"], item["profile_id"]))
    winner = scoreboard[0]

    manifest_body = {
        "schema_version": "1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "tuning_instances": TUNING_INSTANCES,
        "held_out_evaluation_instances": HELD_OUT_EVAL_INSTANCES,
        "seeds": seeds,
        "ants": 16,
        "iterations": 30,
        "selection_criterion": "Min mean % excess above best tuning cost, tie-broken by lowest median wall-clock ms",
        "selected_profile_id": winner["profile_id"],
        "selected_config": winner["config"],
        "scoreboard": scoreboard,
        "environment": collect_environment_metadata(),
    }
    raw_bytes = (json.dumps(manifest_body, indent=2) + "\n").encode("utf-8")
    manifest_body["manifest_sha256"] = hashlib.sha256(raw_bytes).hexdigest()

    out_path = BENCHMARKS_DIR / "calibration_manifest.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(manifest_body, indent=2) + "\n", encoding="utf-8")
    print(f"[CALIBRATE] Winner={winner['profile_id']} (mean_excess={winner['mean_excess_pct']}%, median_ms={winner['median_elapsed_ms']}) -> {out_path} in {time.perf_counter()-t0:.2f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
