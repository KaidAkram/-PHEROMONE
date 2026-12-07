#!/usr/bin/env python3
"""Standard benchmark suite: baselines, fixed-iteration ACO (parallelized deterministically), equal wall-clock ACO (sequential), and scaling probes."""

from __future__ import annotations

import json
import sys
import time
from typing import Any

from experiments.common import (
    BENCHMARKS_DIR,
    collect_environment_metadata,
    load_instance,
    run_config_checked,
    run_jobs_parallel,
    write_csv,
    write_jsonl,
)
from solver.schemas import RunConfig


def main() -> int:
    t0 = time.perf_counter()
    small_med_ids = [
        "tiny-6",
        "E-n13-k4",
        "P-n16-k8",
        "synthetic-city-18",
        "B-n31-k5",
        "A-n32-k5",
    ]
    large_ids = [
        "F-n72-k4",
        "M-n101-k10",
        "X-n101-k25",
    ]
    probe_ids = [
        "X-n200-k36",
        "ORTEC-n242-k12",
    ]
    all_ids = small_med_ids + large_ids + probe_ids

    rows: list[dict[str, Any]] = []
    hist_rows: list[dict[str, Any]] = []

    # 1. Deterministic baselines across all instances + Exact DP on tiny-6
    print("[STANDARD] Phase 1: Deterministic baselines...", flush=True)
    for iid in all_ids:
        inst = load_instance(iid)
        algos = ["nearest_neighbor", "clarke_wright"]
        if iid == "tiny-6":
            algos.append("exact_dp")
        for algo in algos:
            cfg = RunConfig(
                instance_id=inst.id,
                algorithm=algo,  # type: ignore[arg-type]
                seed=0,
                telemetry_mode="benchmark",
            )
            _, _, row, hist = run_config_checked(
                suite="standard",
                regime="baseline",
                tag="deterministic_baseline",
                instance=inst,
                config=cfg,
            )
            rows.append(row)
            hist_rows.extend(hist)

    # Load immutable held-out calibration config if present
    cal_path = BENCHMARKS_DIR / "calibration_manifest.json"
    cal_cfg: dict[str, Any] = {}
    if cal_path.is_file():
        cal_cfg = json.loads(cal_path.read_text(encoding="utf-8")).get("selected_config", {})
        print(f"[STANDARD] Loaded calibrated Hybrid profile from {cal_path.name}: {cal_cfg}", flush=True)

    def _make_cfg(iid: str, algo: str, *, seed: int, iters: int, time_budget: float | None = None) -> RunConfig:
        if algo == "hybrid_aco":
            return RunConfig(
                instance_id=iid,
                algorithm="hybrid_aco",
                aco_variant=cal_cfg.get("aco_variant", "acs"),
                alpha=cal_cfg.get("alpha", 1.0),
                beta=cal_cfg.get("beta", 2.5),
                rho=cal_cfg.get("rho", 0.1),
                q0=cal_cfg.get("q0", 0.9),
                xi=cal_cfg.get("xi", 0.1),
                local_search=cal_cfg.get("local_search", "2opt_relocate_swap_star"),
                ls_top_k=cal_cfg.get("ls_top_k", 4),
                seed=seed,
                ants=16,
                iterations=iters,
                time_budget_sec=time_budget,
                telemetry_mode="benchmark",
            )
        if algo == "mmas":
            return RunConfig(
                instance_id=iid,
                algorithm="mmas",
                alpha=1.0,
                beta=2.5,
                rho=0.2,
                seed=seed,
                ants=16,
                iterations=iters,
                time_budget_sec=time_budget,
                telemetry_mode="benchmark",
            )
        return RunConfig(
            instance_id=iid,
            algorithm=algo,  # type: ignore[arg-type]
            seed=seed,
            ants=16,
            iterations=iters,
            time_budget_sec=time_budget,
            telemetry_mode="benchmark",
        )

    # 2. Fixed-iteration regime (deterministic PCG64 seeds; parallelized across isolated workers)
    print("[STANDARD] Phase 2a: Fixed-iteration small/medium (20 seeds, 60 iters)...", flush=True)
    fixed_jobs: list[tuple[str, str, str, str, RunConfig]] = []
    for iid in small_med_ids:
        for algo in ["as", "acs", "mmas", "hybrid_aco"]:
            for seed in range(20):
                fixed_jobs.append((
                    "standard",
                    "fixed_iterations",
                    "small_medium_20seeds_60iter",
                    iid,
                    _make_cfg(iid, algo, seed=seed, iters=60),
                ))

    large_iters = {"F-n72-k4": 25, "M-n101-k10": 25, "X-n101-k25": 25}
    for iid in large_ids:
        iters = large_iters[iid]
        for algo in ["as", "acs", "mmas", "hybrid_aco"]:
            for seed in range(10):
                fixed_jobs.append((
                    "standard",
                    "fixed_iterations",
                    f"large_10seeds_{iters}iter",
                    iid,
                    _make_cfg(iid, algo, seed=seed, iters=iters),
                ))

    p_rows, p_hist = run_jobs_parallel(fixed_jobs, max_workers=10, progress_every=60, label="FIXED_ITERS")
    rows.extend(p_rows)
    hist_rows.extend(p_hist)

    # 3. Equal wall-clock budget comparison (strictly single-core sequential for uncontended timing fairness)
    print("[STANDARD] Phase 3: Equal wall-clock budget comparisons (sequential uncontended)...", flush=True)
    budget_spec = [
        ("B-n31-k5", 15, 0.8),
        ("A-n32-k5", 15, 0.8),
        ("F-n72-k4", 10, 1.5),
        ("M-n101-k10", 10, 1.8),
        ("X-n101-k25", 10, 1.8),
    ]
    for iid, n_seeds, budget_sec in budget_spec:
        inst = load_instance(iid)
        for algo in ["as", "acs", "mmas", "hybrid_aco"]:
            t_block = time.perf_counter()
            for seed in range(n_seeds):
                cfg = _make_cfg(inst.id, algo, seed=seed, iters=500, time_budget=budget_sec)
                _, _, row, hist = run_config_checked(
                    suite="standard",
                    regime="equal_wall_clock",
                    tag=f"budget_{budget_sec}s_{n_seeds}seeds",
                    instance=inst,
                    config=cfg,
                )
                rows.append(row)
                hist_rows.extend(hist)
            print(
                f"  done {iid:18s} | {algo:10s} | budget={budget_sec}s x {n_seeds} seeds in {time.perf_counter()-t_block:.1f}s",
                flush=True,
            )

    # 4. Bounded scaling probes on X-n200-k36 & ORTEC-n242-k12 (sequential n=3 seeds, 4.0s budget)
    print("[STANDARD] Phase 4: Bounded scaling probes (n=3 seeds, 4.0s budget)...", flush=True)
    for iid in probe_ids:
        inst = load_instance(iid)
        for algo in ["as", "acs", "mmas", "hybrid_aco"]:
            t_block = time.perf_counter()
            for seed in range(3):
                cfg = _make_cfg(inst.id, algo, seed=seed, iters=200, time_budget=4.0)
                _, _, row, hist = run_config_checked(
                    suite="standard",
                    regime="scaling_probe",
                    tag="scaling_probe_3seeds_4.0s",
                    instance=inst,
                    config=cfg,
                )
                rows.append(row)
                hist_rows.extend(hist)
            print(
                f"  done {iid:18s} | {algo:10s} | probe 3 seeds in {time.perf_counter()-t_block:.1f}s",
                flush=True,
            )

    out_dir = BENCHMARKS_DIR / "raw"
    write_csv(out_dir / "standard_runs.csv", rows)
    write_jsonl(out_dir / "standard_runs.jsonl", rows)
    write_jsonl(out_dir / "standard_history.jsonl", hist_rows)
    env = collect_environment_metadata()
    env["execution_mode"] = "parallel_10_workers_fixed_iters_and_sequential_single_core_equal_wall_clock"
    (out_dir / "standard_env.json").write_text(
        json.dumps(env, indent=2) + "\n",
        encoding="utf-8",
    )

    elapsed = time.perf_counter() - t0
    print(f"[STANDARD] Finished {len(rows)} runs and {len(hist_rows)} history rows in {elapsed:.1f}s.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
