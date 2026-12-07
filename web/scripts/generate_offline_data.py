from __future__ import annotations

import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from api.instances import InstanceRegistry  # noqa: E402
from solver.runner import solve_instance  # noqa: E402
from solver.schemas import RunConfig  # noqa: E402


def _build_smoke_fallback_summary(artifacts_dir: Path) -> dict:
    raw_dir = artifacts_dir / "benchmarks" / "raw"
    smoke_csv = raw_dir / "smoke_runs.csv"
    smoke_hist = raw_dir / "smoke_history.jsonl"
    smoke_env = raw_dir / "smoke_env.json"

    runs: list[dict] = []
    if smoke_csv.is_file():
        with smoke_csv.open("r", encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                runs.append(
                    {
                        "run_id": row["run_id"],
                        "regime": row["regime"],
                        "instance_id": row["instance_id"],
                        "source": row["source"],
                        "n_customers": int(row["n_customers"]),
                        "edge_weight_type": row["edge_weight_type"],
                        "capacity": float(row["capacity"]),
                        "fleet_mode": row["fleet_mode"],
                        "algorithm": row["algorithm"],
                        "local_search": row["local_search"],
                        "seed": int(row["seed"]),
                        "status": row["status"],
                        "feasible": row["feasible"] == "True",
                        "validation_valid": row["validation_valid"] == "True",
                        "cost": float(row["cost"]) if row["cost"] else None,
                        "vehicle_count": int(row["vehicle_count"]) if row["vehicle_count"] else None,
                        "bks_cost": float(row["bks_cost"]) if row["bks_cost"] else None,
                        "bks_comparable": row["bks_comparable"] == "True",
                        "gap_pct": float(row["gap_pct"]) if row["gap_pct"] else None,
                        "baseline_cost": float(row["baseline_cost"]) if row["baseline_cost"] else None,
                        "imp_over_nn_pct": float(row["imp_over_nn_pct"]) if row["imp_over_nn_pct"] else None,
                        "total_elapsed_ms": float(row["total_elapsed_ms"]) if row["total_elapsed_ms"] else None,
                        "error_message": row["error_message"] or None,
                    }
                )

    history_rows: list[dict] = []
    if smoke_hist.is_file():
        for line in smoke_hist.read_text(encoding="utf-8").splitlines():
            if line.strip():
                history_rows.append(json.loads(line))

    env_meta = json.loads(smoke_env.read_text(encoding="utf-8")) if smoke_env.is_file() else {}

    return {
        "schema_version": "1.0",
        "status": "smoke_only_standard_pending" if runs else "pending_experiments",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "note": (
            "Loaded verified smoke benchmark CSV rows while full standard CVRPLIB multi-seed "
            "suite (artifacts/benchmarks/summary.json) completes."
            if runs
            else "No benchmark summary artifact found yet."
        ),
        "environment": env_meta,
        "smoke_runs": runs,
        "smoke_history": history_rows,
    }


def main() -> None:
    out_dir = ROOT / "web" / "src" / "data"
    out_dir.mkdir(parents=True, exist_ok=True)

    registry = InstanceRegistry(data_dir=ROOT / "data")
    catalog = registry.list_instances()

    # Bundle full normalized instances for offline usage (all fixtures + key CVRPLIB small/medium)
    bundle_ids = [
        "tiny-6",
        "synthetic-city-18",
        "synthetic-cluster-8",
        "synthetic-worked-6",
        "synthetic-clustered-24",
        "synthetic-radial-20",
        "E-n13-k4",
        "P-n16-k8",
        "B-n31-k5",
        "A-n32-k5",
        "stress-coincident",
        "stress-demand-eq-q",
        "stress-empty",
        "stress-greedy-trap",
        "stress-impossible-demand",
        "stress-packing-trap",
        "stress-single-customer",
    ]
    full_instances: dict[str, dict] = {}
    for iid in bundle_ids:
        inst = registry.get_instance(iid)
        if inst is not None:
            full_instances[inst.id] = inst.model_dump()

    instances_bundle = {
        "schema_version": "1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "catalog": catalog,
        "instances": full_instances,
    }
    (out_dir / "instances.json").write_text(
        json.dumps(instances_bundle, separators=(",", ":")), encoding="utf-8"
    )

    # Generate real deterministic offline traces from solver.runner.solve_instance
    specs = [
        {
            "trace_key": "tiny_as_teaching",
            "title": "Tiny-6 Canonical AS Teaching Trace (seed=4)",
            "instance_id": "tiny-6",
            "config": RunConfig(
                instance_id="tiny-6",
                algorithm="as",
                seed=4,
                ants=3,
                iterations=5,
                alpha=1.0,
                beta=2.0,
                rho=0.1,
                telemetry_mode="teaching",
            ),
            "run_id": "11111111-1111-4111-8111-000000000001",
        },
        {
            "trace_key": "tiny_hybrid_teaching",
            "title": "Tiny-6 Hybrid ACO+LS Trace (seed=42)",
            "instance_id": "tiny-6",
            "config": RunConfig(
                instance_id="tiny-6",
                algorithm="hybrid_aco",
                seed=42,
                ants=4,
                iterations=6,
                alpha=1.0,
                beta=2.5,
                rho=0.1,
                q0=0.9,
                xi=0.1,
                local_search="2opt_relocate_swap",
                telemetry_mode="teaching",
            ),
            "run_id": "11111111-1111-4111-8111-000000000002",
        },
        {
            "trace_key": "city_nn_baseline",
            "title": "Synthetic City-18 Nearest Feasible Neighbor Baseline",
            "instance_id": "synthetic-city-18",
            "config": RunConfig(
                instance_id="synthetic-city-18",
                algorithm="nearest_neighbor",
                seed=0,
                telemetry_mode="teaching",
            ),
            "run_id": "11111111-1111-4111-8111-000000000003",
        },
        {
            "trace_key": "city_cw_baseline",
            "title": "Synthetic City-18 Clarke-Wright Savings Baseline",
            "instance_id": "synthetic-city-18",
            "config": RunConfig(
                instance_id="synthetic-city-18",
                algorithm="clarke_wright",
                seed=0,
                telemetry_mode="teaching",
            ),
            "run_id": "11111111-1111-4111-8111-000000000004",
        },
        {
            "trace_key": "city_hybrid_aco",
            "title": "Synthetic City-18 Hybrid ACO+LS (seed=42)",
            "instance_id": "synthetic-city-18",
            "config": RunConfig(
                instance_id="synthetic-city-18",
                algorithm="hybrid_aco",
                seed=42,
                ants=6,
                iterations=12,
                alpha=1.0,
                beta=2.5,
                rho=0.1,
                q0=0.9,
                xi=0.1,
                local_search="2opt_relocate_swap_star",
                telemetry_mode="teaching",
            ),
            "run_id": "11111111-1111-4111-8111-000000000005",
        },
        {
            "trace_key": "city_mmas_benchmark",
            "title": "Synthetic City-18 Canonical MMAS (seed=42)",
            "instance_id": "synthetic-city-18",
            "config": RunConfig(
                instance_id="synthetic-city-18",
                algorithm="mmas",
                seed=42,
                ants=12,
                iterations=24,
                alpha=1.0,
                beta=2.5,
                rho=0.2,
                telemetry_mode="benchmark",
            ),
            "run_id": "11111111-1111-4111-8111-000000000009",
        },
        {
            "trace_key": "city_as_benchmark",
            "title": "Synthetic City-18 Canonical AS (seed=42)",
            "instance_id": "synthetic-city-18",
            "config": RunConfig(
                instance_id="synthetic-city-18",
                algorithm="as",
                seed=42,
                ants=12,
                iterations=24,
                alpha=1.0,
                beta=2.5,
                rho=0.1,
                telemetry_mode="benchmark",
            ),
            "run_id": "11111111-1111-4111-8111-000000000006",
        },
        {
            "trace_key": "cluster8_acs",
            "title": "Cluster-8 Canonical ACS Teaching Trace (seed=42)",
            "instance_id": "synthetic-cluster-8",
            "config": RunConfig(
                instance_id="synthetic-cluster-8",
                algorithm="acs",
                seed=42,
                ants=6,
                iterations=10,
                alpha=1.0,
                beta=2.5,
                rho=0.1,
                q0=0.9,
                xi=0.1,
                telemetry_mode="teaching",
            ),
            "run_id": "11111111-1111-4111-8111-000000000007",
        },
        {
            "trace_key": "en13_hybrid_aco",
            "title": "CVRPLIB E-n13-k4 Hybrid ACO+LS (seed=0)",
            "instance_id": "E-n13-k4",
            "config": RunConfig(
                instance_id="E-n13-k4",
                algorithm="hybrid_aco",
                seed=0,
                ants=8,
                iterations=15,
                alpha=1.0,
                beta=2.5,
                rho=0.1,
                q0=0.9,
                xi=0.1,
                local_search="2opt_relocate_swap_star",
                telemetry_mode="benchmark",
            ),
            "run_id": "11111111-1111-4111-8111-000000000008",
        },
    ]

    traces_out: dict[str, dict] = {}
    for spec in specs:
        inst = registry.get_instance(spec["instance_id"])
        assert inst is not None, f"Missing instance {spec['instance_id']}"
        res, evs = solve_instance(inst, spec["config"], run_id=spec["run_id"])
        assert res.validation.valid, f"Invalid trace generated for {spec['trace_key']}"
        traces_out[spec["trace_key"]] = {
            "trace_key": spec["trace_key"],
            "title": spec["title"],
            "instance_id": inst.id,
            "config": spec["config"].model_dump(),
            "result": res.model_dump(),
            "events": [e.model_dump() for e in evs],
        }
        print(
            f"Generated {spec['trace_key']}: cost={res.best_solution.cost} "
            f"vehicles={res.best_solution.vehicle_count} events={len(evs)}"
        )

    offline_bundle = {
        "schema_version": "1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": "solver.runner.solve_instance",
        "traces": traces_out,
    }
    (out_dir / "offline_traces.json").write_text(
        json.dumps(offline_bundle, separators=(",", ":")), encoding="utf-8"
    )

    # Benchmark summary: copy artifacts/benchmarks/summary.json if ready, else verified smoke summary
    summary_path = ROOT / "artifacts" / "benchmarks" / "summary.json"
    if summary_path.is_file():
        bench_data = json.loads(summary_path.read_text(encoding="utf-8"))
        print("Loaded authoritative artifacts/benchmarks/summary.json")
    else:
        bench_data = _build_smoke_fallback_summary(ROOT / "artifacts")
        print(f"Loaded fallback benchmark summary: status={bench_data['status']} rows={len(bench_data.get('smoke_runs', []))}")

    (out_dir / "benchmark_summary.json").write_text(
        json.dumps(bench_data, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
