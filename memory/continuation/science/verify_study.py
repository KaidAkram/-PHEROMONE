"""Recompute saved study counts/medians and reproduce named fixed-seed costs.

This is a bounded verification sample, not another significance study or an
uncontended timing benchmark. It never overwrites the preserved corpus.
"""
from __future__ import annotations

import hashlib
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from experiments.common import collect_environment_metadata, load_instance
from solver.runner import solve_instance
from solver.schemas import RunConfig
from solver.validator import validate_solution


def main() -> None:
    directory = ROOT / "artifacts" / "benchmarks"
    summary = json.loads((directory / "summary.json").read_text(encoding="utf-8"))
    calibration = json.loads((directory / "calibration_manifest.json").read_text(encoding="utf-8"))
    corpus = {}
    hashes = {}
    for name in ("smoke", "standard", "sensitivity_ablation", "stress"):
        path = directory / "raw" / f"{name}_runs.jsonl"
        corpus[name] = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
        hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        assert len(corpus[name]) == summary["counts"][f"{name}_runs"]
    raw = corpus["standard"]
    median_checks = 0
    for group in summary["standard_summary"]:
        rows = [r for r in raw if all(r[key] == group[key] for key in ("instance_id", "algorithm", "regime", "tag"))]
        costs = [r["cost"] for r in rows if r.get("validation_valid") and r.get("cost") is not None]
        assert len(rows) == group["n_seeds"]
        assert len(costs) == group["feasible_count"]
        if costs:
            assert abs(statistics.median(costs) - group["median_cost"]) < 1e-9
        median_checks += 1

    reproduced = []
    for instance_id in ("E-n13-k4", "B-n31-k5", "A-n32-k5"):
        instance = load_instance(instance_id)
        for algorithm in ("as", "acs", "mmas", "hybrid_aco"):
            row = next(r for r in raw if r["instance_id"] == instance_id and r["algorithm"] == algorithm
                       and r["regime"] == "fixed_iterations" and r["seed"] == 0)
            kwargs = {key: row[key] for key in ("algorithm", "seed", "ants", "alpha", "beta", "rho", "q0", "xi", "local_search")}
            kwargs.update(instance_id=instance_id, iterations=row["iterations_config"], telemetry_mode="benchmark")
            if algorithm == "hybrid_aco":
                kwargs.update(calibration["selected_config"])
            config = RunConfig(**kwargs)
            result, _ = solve_instance(instance, config)
            assert result.best_solution is not None
            validation, _ = validate_solution(instance, [r.stops for r in result.best_solution.routes],
                                               claimed_cost=result.best_solution.cost)
            assert validation.valid
            assert result.best_solution.cost == row["cost"], (instance_id, algorithm, result.best_solution.cost, row["cost"])
            reproduced.append({"instance_id": instance_id, "algorithm": algorithm, "seed": 0,
                               "config": config.model_dump(), "saved_cost": row["cost"],
                               "fresh_cost": result.best_solution.cost, "validation_valid": validation.valid})
            print(f"Verified {instance_id} {algorithm}: {result.best_solution.cost}", flush=True)

    for filename, expected_hash in hashes.items():
        assert hashlib.sha256((directory / "raw" / filename).read_bytes()).hexdigest() == expected_hash

    report = {"status": "passed", "environment": collect_environment_metadata(),
              "summary_generated_at": summary["generated_at"],
              "corpus_counts": {key: len(value) for key, value in corpus.items()},
              "total_runs": sum(map(len, corpus.values())), "raw_sha256": hashes,
              "standard_median_checks": median_checks, "fixed_seed_reproductions": reproduced,
              "limitations": ["12 fixed-seed reproductions, not a full 2,759-run rerun.",
                              "Wall-clock values are not compared while other development tasks run.",
                              "Current calibration metadata supplies the recorded Hybrid elite configuration."]}
    (Path(__file__).parent / "study_verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("status", "total_runs", "standard_median_checks")}))


if __name__ == "__main__":
    main()
