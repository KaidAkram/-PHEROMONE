#!/usr/bin/env python3
"""Stress & adversarial suite across synthetic geometries and infeasibility traps."""

from __future__ import annotations

import json
import sys
import time

from experiments.common import (
    BENCHMARKS_DIR,
    collect_environment_metadata,
    load_instance,
    run_config_checked,
    write_csv,
    write_jsonl,
)
from solver.schemas import RunConfig


def main() -> int:
    t0 = time.perf_counter()
    tiny_stress = [
        "stress-coincident",
        "stress-demand-eq-q",
        "stress-single-customer",
        "stress-empty",
        "stress-impossible-demand",
        "stress-packing-trap",
        "stress-greedy-trap",
    ]
    spatial_stress = [
        "synthetic-clustered-24",
        "synthetic-radial-20",
    ]

    rows = []
    hist_rows = []

    for iid in tiny_stress:
        inst = load_instance(iid)
        # Exact DP oracle + deterministic baselines
        for algo in ["exact_dp", "nearest_neighbor", "clarke_wright"]:
            cfg = RunConfig(
                instance_id=inst.id,
                algorithm=algo,  # type: ignore[arg-type]
                seed=0,
                telemetry_mode="benchmark",
            )
            _, _, row, hist = run_config_checked(
                suite="stress",
                regime="stress_boundary",
                tag=iid,
                instance=inst,
                config=cfg,
            )
            rows.append(row)
            hist_rows.extend(hist)

        # Stochastic ACOs across 10 paired seeds
        for algo in ["as", "acs", "hybrid_aco"]:
            for seed in range(10):
                cfg = RunConfig(
                    instance_id=inst.id,
                    algorithm=algo,  # type: ignore[arg-type]
                    seed=seed,
                    ants=12,
                    iterations=30,
                    telemetry_mode="benchmark",
                )
                _, _, row, hist = run_config_checked(
                    suite="stress",
                    regime="stress_boundary",
                    tag=iid,
                    instance=inst,
                    config=cfg,
                )
                rows.append(row)
                hist_rows.extend(hist)

    for iid in spatial_stress:
        inst = load_instance(iid)
        for algo in ["nearest_neighbor", "clarke_wright"]:
            cfg = RunConfig(
                instance_id=inst.id,
                algorithm=algo,  # type: ignore[arg-type]
                seed=0,
                telemetry_mode="benchmark",
            )
            _, _, row, hist = run_config_checked(
                suite="stress",
                regime="stress_spatial",
                tag=iid,
                instance=inst,
                config=cfg,
            )
            rows.append(row)
            hist_rows.extend(hist)

        for algo in ["as", "acs", "hybrid_aco"]:
            for seed in range(10):
                cfg = RunConfig(
                    instance_id=inst.id,
                    algorithm=algo,  # type: ignore[arg-type]
                    seed=seed,
                    ants=16,
                    iterations=60,
                    telemetry_mode="benchmark",
                )
                _, _, row, hist = run_config_checked(
                    suite="stress",
                    regime="stress_spatial",
                    tag=iid,
                    instance=inst,
                    config=cfg,
                )
                rows.append(row)
                hist_rows.extend(hist)

    out_dir = BENCHMARKS_DIR / "raw"
    write_csv(out_dir / "stress_runs.csv", rows)
    write_jsonl(out_dir / "stress_runs.jsonl", rows)
    write_jsonl(out_dir / "stress_history.jsonl", hist_rows)
    (out_dir / "stress_env.json").write_text(
        json.dumps(collect_environment_metadata(), indent=2) + "\n",
        encoding="utf-8",
    )

    elapsed = time.perf_counter() - t0
    print(f"[STRESS] Completed {len(rows)} runs in {elapsed:.2f}s.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
