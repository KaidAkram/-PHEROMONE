#!/usr/bin/env python3
"""Hyperparameter tuning (reserved subset) and mechanism ablations (evaluation subset), parallelized deterministically."""

from __future__ import annotations

import json
import sys
import time
from typing import Any

from experiments.common import (
    BENCHMARKS_DIR,
    collect_environment_metadata,
    run_jobs_parallel,
    write_csv,
    write_jsonl,
)
from solver.schemas import RunConfig


def main() -> int:
    t0 = time.perf_counter()
    tuning_ids = ["P-n16-k8", "synthetic-clustered-24", "synthetic-radial-20"]
    ablation_ids = ["synthetic-city-18", "B-n31-k5", "A-n32-k5"]

    jobs: list[tuple[str, str, str, str, RunConfig]] = []

    # 1. Tuning subset ONLY (5 paired seeds, 45 iterations)
    for iid in tuning_ids:
        for alpha in [0.5, 1.0, 2.0, 3.0]:
            for beta in [1.0, 2.0, 2.5, 4.0]:
                for seed in range(5):
                    jobs.append((
                        "sensitivity",
                        "tuning_grid_as_alpha_beta",
                        f"alpha={alpha}_beta={beta}",
                        iid,
                        RunConfig(
                            instance_id=iid,
                            algorithm="as",
                            seed=seed,
                            ants=16,
                            iterations=45,
                            alpha=alpha,
                            beta=beta,
                            rho=0.1,
                            telemetry_mode="benchmark",
                        ),
                    ))

    for iid in tuning_ids:
        for rho in [0.05, 0.1, 0.25, 0.5]:
            for q0 in [0.0, 0.5, 0.8, 0.9, 0.98]:
                for seed in range(5):
                    jobs.append((
                        "sensitivity",
                        "tuning_grid_acs_rho_q0",
                        f"rho={rho}_q0={q0}",
                        iid,
                        RunConfig(
                            instance_id=iid,
                            algorithm="acs",
                            seed=seed,
                            ants=16,
                            iterations=45,
                            alpha=1.0,
                            beta=2.5,
                            rho=rho,
                            q0=q0,
                            xi=0.1,
                            telemetry_mode="benchmark",
                        ),
                    ))

    # 2. Mechanism & Component Ablations on evaluation instances (10 paired seeds, 60 iterations)
    mech_configs: list[tuple[str, dict[str, Any]]] = [
        ("uniform_a0_b0", dict(algorithm="as", alpha=0.0, beta=0.0, rho=0.1, local_search="none")),
        ("heuristic_only_a0_b2.5", dict(algorithm="as", alpha=0.0, beta=2.5, rho=0.1, local_search="none")),
        ("as_frozen_trail_rho0", dict(algorithm="as", alpha=1.0, beta=2.5, rho=0.0, local_search="none")),
        ("canonical_as", dict(algorithm="as", alpha=1.0, beta=2.5, rho=0.1, local_search="none")),
        ("canonical_acs", dict(algorithm="acs", alpha=1.0, beta=2.5, rho=0.1, q0=0.9, xi=0.1, local_search="none")),
        ("canonical_mmas", dict(algorithm="mmas", alpha=1.0, beta=2.5, rho=0.2, local_search="none")),
        ("hybrid_2opt", dict(algorithm="hybrid_aco", aco_variant="acs", alpha=1.0, beta=2.5, rho=0.1, q0=0.9, xi=0.1, local_search="2opt")),
        ("hybrid_2opt_relocate_swap", dict(algorithm="hybrid_aco", aco_variant="acs", alpha=1.0, beta=2.5, rho=0.1, q0=0.9, xi=0.1, local_search="2opt_relocate_swap")),
        ("hybrid_2opt_relocate_swap_star", dict(algorithm="hybrid_aco", aco_variant="acs", alpha=1.0, beta=2.5, rho=0.1, q0=0.9, xi=0.1, local_search="2opt_relocate_swap_star", ls_top_k=4)),
    ]
    for iid in ablation_ids:
        for label, params in mech_configs:
            for seed in range(10):
                jobs.append((
                    "ablation",
                    "mechanism_ablation",
                    label,
                    iid,
                    RunConfig(
                        instance_id=iid,
                        seed=seed,
                        ants=16,
                        iterations=60,
                        telemetry_mode="benchmark",
                        **params,  # type: ignore[arg-type]
                    ),
                ))

    # 3. Evaporation rho sweep
    for iid in ablation_ids:
        for algo in ["as", "acs"]:
            for rho in [0.0, 0.05, 0.1, 0.25, 0.5]:
                for seed in range(10):
                    jobs.append((
                        "ablation",
                        "evaporation_sweep",
                        f"{algo}_rho={rho}",
                        iid,
                        RunConfig(
                            instance_id=iid,
                            algorithm=algo,  # type: ignore[arg-type]
                            seed=seed,
                            ants=16,
                            iterations=60,
                            alpha=1.0,
                            beta=2.5,
                            rho=rho,
                            telemetry_mode="benchmark",
                        ),
                    ))

    # 4. Colony size m sweep
    for iid in ablation_ids:
        for algo in ["acs", "hybrid_aco"]:
            for ants in [4, 8, 16, 32]:
                for seed in range(10):
                    jobs.append((
                        "ablation",
                        "colony_size_sweep",
                        f"{algo}_ants={ants}",
                        iid,
                        RunConfig(
                            instance_id=iid,
                            algorithm=algo,  # type: ignore[arg-type]
                            seed=seed,
                            ants=ants,
                            iterations=60,
                            telemetry_mode="benchmark",
                        ),
                    ))

    # 5. Candidate list size kappa sweep
    for iid in ["B-n31-k5", "A-n32-k5"]:
        for algo in ["acs", "hybrid_aco"]:
            for kappa in [5, 10, 20, None]:
                for seed in range(10):
                    jobs.append((
                        "ablation",
                        "candidate_list_sweep",
                        f"{algo}_cl={kappa if kappa is not None else 'full'}",
                        iid,
                        RunConfig(
                            instance_id=iid,
                            algorithm=algo,  # type: ignore[arg-type]
                            seed=seed,
                            ants=16,
                            iterations=60,
                            candidate_list_size=kappa,
                            telemetry_mode="benchmark",
                        ),
                    ))

    print(f"[SENSITIVITY/ABLATION] Launching {len(jobs)} deterministic fixed-iteration runs across workers...", flush=True)
    rows, hist_rows = run_jobs_parallel(jobs, max_workers=10, progress_every=100, label="SENS_ABL")

    out_dir = BENCHMARKS_DIR / "raw"
    write_csv(out_dir / "sensitivity_ablation_runs.csv", rows)
    write_jsonl(out_dir / "sensitivity_ablation_runs.jsonl", rows)
    write_jsonl(out_dir / "sensitivity_ablation_history.jsonl", hist_rows)
    env = collect_environment_metadata()
    env["execution_mode"] = "parallel_10_workers_fixed_iterations"
    (out_dir / "sensitivity_ablation_env.json").write_text(
        json.dumps(env, indent=2) + "\n",
        encoding="utf-8",
    )

    elapsed = time.perf_counter() - t0
    print(f"[SENSITIVITY/ABLATION] Completed {len(rows)} runs in {elapsed:.1f}s.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
