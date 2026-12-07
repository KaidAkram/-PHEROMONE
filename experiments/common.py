"""Shared instance loading, solver execution, metadata, and I/O helpers for experiments."""

from __future__ import annotations

import csv
import json
import os
import platform
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import matplotlib
import numpy as np
import scipy

from solver.distances import parse_vrp_file
from solver.runner import solve_instance
from solver.schemas import BKSInfo, FleetPolicy, Instance, Provenance, RunConfig, RunResult, TraceEvent

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
FIXTURES_DIR = DATA_DIR / "fixtures"
MANIFEST_PATH = DATA_DIR / "manifest.json"
ARTIFACTS_DIR = ROOT_DIR / "artifacts"
BENCHMARKS_DIR = ARTIFACTS_DIR / "benchmarks"
FIGURES_DIR = BENCHMARKS_DIR / "figures"
TRACES_DIR = ARTIFACTS_DIR / "traces"


def load_manifest() -> dict[str, Any]:
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def load_cvrplib_instance(instance_id: str) -> Instance:
    manifest = load_manifest()
    by_id = {item["id"]: item for item in manifest["instances"]}
    if instance_id not in by_id:
        raise KeyError(f"Unknown CVRPLIB instance {instance_id!r} in {MANIFEST_PATH}")
    m = by_id[instance_id]
    vrp_path = ROOT_DIR / m["path"]
    return parse_vrp_file(
        vrp_path,
        instance_id=instance_id,
        source="cvrplib",
        provenance=Provenance(
            url=m["source_url"],
            sha256=m["sha256"],
            license=m["license"],
            snapshot_date=m["bks_snapshot_date"],
            fleet_policy_source=m["fleet_convention"],
        ),
        fleet_policy=FleetPolicy(
            mode=m["fleet_policy"]["mode"],
            max_vehicles=m["fleet_policy"]["max_vehicles"],
        ),
        bks=BKSInfo(
            cost=m["bks_cost"],
            min_vehicles=m["bks_min_vehicles"],
            proven_optimal=m["proven_optimal"],
            comparable=m["comparable"],
            source=m["bks_source"],
        ),
    )


def load_fixture_instance(fixture_id: str) -> Instance:
    path = FIXTURES_DIR / f"{fixture_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"Fixture JSON not found: {path}")
    return Instance.model_validate_json(path.read_text(encoding="utf-8"))


def load_instance(instance_id: str) -> Instance:
    fixture_path = FIXTURES_DIR / f"{instance_id}.json"
    if fixture_path.exists():
        return load_fixture_instance(instance_id)
    return load_cvrplib_instance(instance_id)


def collect_environment_metadata() -> dict[str, Any]:
    git_rev: str | None = None
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=ROOT_DIR,
            capture_output=True,
            text=True,
            timeout=3,
        )
        if proc.returncode == 0:
            git_rev = proc.stdout.strip() or None
    except Exception:
        git_rev = None

    return {
        "timestamp_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_count": os.cpu_count(),
        "numpy_version": np.__version__,
        "scipy_version": scipy.__version__,
        "matplotlib_version": matplotlib.__version__,
        "git_revision": git_rev,
        "execution_mode": "sequential_single_core_per_run",
    }


def extract_run_row(
    *,
    suite: str,
    regime: str,
    tag: str,
    instance: Instance,
    config: RunConfig,
    result: RunResult,
) -> dict[str, Any]:
    sol = result.best_solution
    m = result.metrics
    return {
        "run_id": result.run_id,
        "suite": suite,
        "regime": regime,
        "tag": tag,
        "instance_id": instance.id,
        "source": instance.source,
        "n_customers": instance.n_customers,
        "edge_weight_type": instance.edge_weight_type,
        "capacity": instance.capacity,
        "fleet_mode": instance.fleet_policy.mode,
        "max_vehicles": instance.fleet_policy.max_vehicles,
        "algorithm": config.algorithm,
        "aco_variant": config.aco_variant if config.algorithm == "hybrid_aco" else config.algorithm,
        "local_search": config.local_search,
        "alpha": config.alpha,
        "effective_alpha": m.effective_alpha,
        "beta": config.beta,
        "rho": config.rho,
        "q0": config.q0,
        "xi": config.xi,
        "ants": config.ants,
        "iterations_config": config.iterations,
        "iterations_completed": len(result.history),
        "candidate_list_size": config.candidate_list_size,
        "ls_top_k": config.ls_top_k,
        "mmas_p_best": config.mmas_p_best,
        "tau_min": config.tau_min,
        "tau_max": config.tau_max,
        "stagnation_restart_limit": config.stagnation_restart_limit,
        "time_budget_sec": config.time_budget_sec,
        "seed": config.seed,
        "status": result.status,
        "feasible": result.status == "feasible" and result.validation.valid,
        "validation_valid": result.validation.valid,
        "has_valid_incumbent": bool(result.validation.valid and sol is not None),
        "cost": sol.cost if sol is not None else None,
        "vehicle_count": sol.vehicle_count if sol is not None else None,
        "bks_cost": instance.bks.cost,
        "bks_comparable": instance.bks.comparable,
        "bks_proven_optimal": instance.bks.proven_optimal,
        "gap_pct": m.gap_to_bks_pct,
        "baseline_cost": m.baseline_cost,
        "imp_over_nn_pct": m.improvement_over_baseline_pct,
        "tau0": m.tau0,
        "evaluations": m.evaluations,
        "feasible_constructions": m.feasible_constructions,
        "failed_constructions": m.failed_constructions,
        "time_to_first_feasible_ms": (
            round(m.time_to_first_feasible_ms, 4) if m.time_to_first_feasible_ms is not None else None
        ),
        "time_to_best_ms": round(m.time_to_best_ms, 4) if m.time_to_best_ms is not None else None,
        "total_elapsed_ms": round(m.elapsed_ms, 4),
        "reproducibility_level": m.reproducibility_level,
        "error_message": result.error_message,
    }


def extract_history_rows(
    *,
    suite: str,
    regime: str,
    tag: str,
    instance: Instance,
    config: RunConfig,
    result: RunResult,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    bks = instance.bks.cost if (instance.bks.cost and instance.bks.comparable) else None
    for st in result.history:
        gap = (100.0 * (st.best_cost - bks) / bks) if (st.best_cost is not None and bks) else None
        rows.append(
            {
                "run_id": result.run_id,
                "suite": suite,
                "regime": regime,
                "tag": tag,
                "instance_id": instance.id,
                "algorithm": config.algorithm,
                "seed": config.seed,
                "iteration": st.iteration,
                "best_cost": st.best_cost,
                "gap_pct": gap,
                "iter_best_cost": st.iter_best_cost,
                "iter_mean_cost": st.iter_mean_cost,
                "failed_ants": st.failed_ants,
                "unique_edges": st.unique_edges,
                "normalized_entropy": st.normalized_entropy,
                "elapsed_ms": round(st.elapsed_ms, 4),
            }
        )
    return rows


def run_config_checked(
    *,
    suite: str,
    regime: str,
    tag: str,
    instance: Instance,
    config: RunConfig,
) -> tuple[RunResult, list[TraceEvent], dict[str, Any], list[dict[str, Any]]]:
    result, events = solve_instance(instance, config)
    if result.status == "feasible":
        assert result.validation.valid, (
            f"Validator rejected feasible result for {instance.id}/{config.algorithm}/seed={config.seed}: "
            f"{result.validation.errors}"
        )
    row = extract_run_row(
        suite=suite,
        regime=regime,
        tag=tag,
        instance=instance,
        config=config,
        result=result,
    )
    hist = extract_history_rows(
        suite=suite,
        regime=regime,
        tag=tag,
        instance=instance,
        config=config,
        result=result,
    )
    return result, events, row, hist


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row) + "\n")


def _worker_exec_job(job: tuple[str, str, str, str, dict[str, Any]]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    suite, regime, tag, instance_id, cfg_dict = job
    inst = load_instance(instance_id)
    cfg = RunConfig.model_validate(cfg_dict)
    _, _, row, hist = run_config_checked(
        suite=suite,
        regime=regime,
        tag=tag,
        instance=inst,
        config=cfg,
    )
    return row, hist


def run_jobs_parallel(
    jobs: list[tuple[str, str, str, str, RunConfig]],
    *,
    max_workers: int = 8,
    progress_every: int = 40,
    label: str = "BATCH",
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Execute deterministic fixed-iteration jobs across isolated worker processes."""
    if not jobs:
        return [], []
    serialized = [(s, r, t, iid, cfg.model_dump()) for (s, r, t, iid, cfg) in jobs]
    rows: list[dict[str, Any]] = []
    hist_rows: list[dict[str, Any]] = []
    workers = min(max_workers, len(serialized), max(1, (os.cpu_count() or 4) - 2))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for idx, (row, hist) in enumerate(pool.map(_worker_exec_job, serialized), start=1):
            rows.append(row)
            hist_rows.extend(hist)
            if idx % progress_every == 0 or idx == len(serialized):
                print(f"  [{label}] {idx}/{len(serialized)} runs complete", flush=True)
    return rows, hist_rows
