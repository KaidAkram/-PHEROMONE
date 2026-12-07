#!/usr/bin/env python3
"""Export schema-validated deterministic replay trace bundles into artifacts/traces/."""

from __future__ import annotations

import json
import sys
import time

from experiments.common import TRACES_DIR, load_instance
from solver.runner import solve_instance
from solver.schemas import SCHEMA_VERSION, RunConfig


def export_bundle(filename: str, instance_id: str, config: RunConfig) -> dict:
    inst = load_instance(instance_id)
    assert config.instance_id == inst.id
    result, events = solve_instance(inst, config)
    assert result.status == "feasible" and result.validation.valid, (
        f"Trace export {filename} invalid: {result.status} {result.validation.errors}"
    )
    bundle = {
        "schema_version": SCHEMA_VERSION,
        "instance": inst.model_dump(),
        "result": result.model_dump(),
        "events": [ev.model_dump() for ev in events],
    }
    out_path = TRACES_DIR / filename
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")
    size_kb = out_path.stat().st_size / 1024.0
    print(
        f"[TRACE] {filename:26s} | algo={config.algorithm:16s} | "
        f"cost={result.best_solution.cost if result.best_solution else None:6.1f} | "
        f"events={len(events):5d} | size={size_kb:7.1f} KB"
    )
    return bundle


def main() -> int:
    t0 = time.perf_counter()
    TRACES_DIR.mkdir(parents=True, exist_ok=True)

    specs = [
        (
            "tiny6_as_teaching.json",
            "tiny-6",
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
        ),
        (
            "city18_nn_baseline.json",
            "synthetic-city-18",
            RunConfig(
                instance_id="synthetic-city-18",
                algorithm="nearest_neighbor",
                seed=0,
                telemetry_mode="teaching",
            ),
        ),
        (
            "city18_cw_baseline.json",
            "synthetic-city-18",
            RunConfig(
                instance_id="synthetic-city-18",
                algorithm="clarke_wright",
                seed=0,
                telemetry_mode="teaching",
            ),
        ),
        (
            "city18_hybrid_aco.json",
            "synthetic-city-18",
            RunConfig(
                instance_id="synthetic-city-18",
                algorithm="hybrid_aco",
                seed=42,
                ants=10,
                iterations=30,
                local_search="2opt_relocate_swap",
                telemetry_mode="teaching",
            ),
        ),
        (
            "an32_acs.json",
            "A-n32-k5",
            RunConfig(
                instance_id="A-n32-k5",
                algorithm="acs",
                seed=7,
                ants=16,
                iterations=60,
                telemetry_mode="benchmark",
            ),
        ),
        (
            "an32_hybrid_aco.json",
            "A-n32-k5",
            RunConfig(
                instance_id="A-n32-k5",
                algorithm="hybrid_aco",
                seed=7,
                ants=16,
                iterations=60,
                local_search="2opt_relocate_swap",
                telemetry_mode="benchmark",
            ),
        ),
    ]

    for fname, iid, cfg in specs:
        export_bundle(fname, iid, cfg)

    print(f"[TRACE] Exported {len(specs)} validated trace bundles in {time.perf_counter()-t0:.2f}s.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
