#!/usr/bin/env python3
"""Fast deterministic smoke benchmark across core small instances and stress boundaries."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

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
    core_ids = ["tiny-6", "synthetic-city-18", "E-n13-k4", "P-n16-k8"]
    stress_ids = [
        "stress-coincident",
        "stress-demand-eq-q",
        "stress-single-customer",
        "stress-empty",
        "stress-impossible-demand",
        "stress-packing-trap",
        "stress-greedy-trap",
    ]
    rows = []
    hist_rows = []

    for iid in core_ids:
        inst = load_instance(iid)
        for algo in ["nearest_neighbor", "clarke_wright", "as", "acs", "hybrid_aco"]:
            seeds = [0] if algo in ("nearest_neighbor", "clarke_wright") else [0, 1]
            for seed in seeds:
                cfg = RunConfig(
                    instance_id=inst.id,
                    algorithm=algo,  # type: ignore[arg-type]
                    seed=seed,
                    ants=8,
                    iterations=15,
                    telemetry_mode="benchmark",
                )
                _, _, row, hist = run_config_checked(
                    suite="smoke",
                    regime="smoke_core",
                    tag="smoke",
                    instance=inst,
                    config=cfg,
                )
                rows.append(row)
                hist_rows.extend(hist)

    for iid in stress_ids:
        inst = load_instance(iid)
        for algo in ["nearest_neighbor", "clarke_wright", "acs", "hybrid_aco", "exact_dp"]:
            cfg = RunConfig(
                instance_id=inst.id,
                algorithm=algo,  # type: ignore[arg-type]
                seed=0,
                ants=8,
                iterations=15,
                telemetry_mode="benchmark",
            )
            _, _, row, hist = run_config_checked(
                suite="smoke",
                regime="smoke_stress",
                tag="smoke",
                instance=inst,
                config=cfg,
            )
            rows.append(row)
            hist_rows.extend(hist)

    out_dir = BENCHMARKS_DIR / "raw"
    write_csv(out_dir / "smoke_runs.csv", rows)
    write_jsonl(out_dir / "smoke_runs.jsonl", rows)
    write_jsonl(out_dir / "smoke_history.jsonl", hist_rows)
    (out_dir / "smoke_env.json").write_text(
        json.dumps(collect_environment_metadata(), indent=2) + "\n",
        encoding="utf-8",
    )

    elapsed = time.perf_counter() - t0
    print(f"[SMOKE] Completed {len(rows)} runs in {elapsed:.2f}s.")
    for r in rows[:10]:
        print(
            f"  {r['instance_id']:22s} | {r['algorithm']:16s} | seed={r['seed']} | "
            f"status={r['status']:17s} | cost={r['cost']} | valid={r['validation_valid']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
