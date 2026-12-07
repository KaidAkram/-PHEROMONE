#!/usr/bin/env python3
"""Aggregate raw benchmark CSV/JSONL files, run paired Wilcoxon tests, render SVG/PNG figures, and emit summary.json."""

from __future__ import annotations

import csv
import json
import math
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import rankdata, wilcoxon

from experiments.common import BENCHMARKS_DIR, FIGURES_DIR, collect_environment_metadata

RAW_DIR = BENCHMARKS_DIR / "raw"

# PHEROMONE Dark Scientific Theme
BG_OBSIDIAN = "#080C12"
BG_GRAPHITE = "#152330"
MINT = "#38E8B0"
BLUE = "#5CB8FF"
AMBER = "#FFAD5C"
IVORY = "#EDEFE9"
MUTED = "#94A3B8"
RED = "#F87171"

ALGO_COLORS = {
    "nearest_neighbor": AMBER,
    "clarke_wright": "#A78BFA",
    "as": BLUE,
    "acs": "#38BDF8",
    "mmas": "#C084FC",
    "hybrid_aco": MINT,
    "exact_dp": IVORY,
}


def _configure_mpl() -> None:
    plt.rcParams.update({
        "figure.facecolor": BG_OBSIDIAN,
        "axes.facecolor": "#0B111A",
        "axes.edgecolor": "#263648",
        "axes.labelcolor": IVORY,
        "text.color": IVORY,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "grid.color": "#1C2B3B",
        "grid.linestyle": "--",
        "grid.alpha": 0.65,
        "legend.facecolor": "#0E1622",
        "legend.edgecolor": "#263648",
        "font.size": 9.5,
    })


def _to_float(v: Any) -> float | None:
    if v is None or v == "":
        return None
    try:
        f = float(v)
        return f if math.isfinite(f) else None
    except (TypeError, ValueError):
        return None


def _to_int(v: Any) -> int | None:
    if v is None or v == "":
        return None
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def _load_csv_rows(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    out: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            out.append({
                **row,
                "n_customers": int(row["n_customers"]),
                "capacity": float(row["capacity"]),
                "seed": int(row["seed"]),
                "feasible": row["feasible"] == "True",
                "validation_valid": row["validation_valid"] == "True",
                "bks_comparable": row["bks_comparable"] == "True",
                "bks_proven_optimal": row.get("bks_proven_optimal") == "True",
                "cost": _to_float(row["cost"]),
                "vehicle_count": _to_int(row["vehicle_count"]),
                "bks_cost": _to_float(row["bks_cost"]),
                "gap_pct": _to_float(row["gap_pct"]),
                "baseline_cost": _to_float(row["baseline_cost"]),
                "imp_over_nn_pct": _to_float(row["imp_over_nn_pct"]),
                "evaluations": _to_int(row["evaluations"]),
                "failed_constructions": _to_int(row["failed_constructions"]),
                "time_to_first_feasible_ms": _to_float(row["time_to_first_feasible_ms"]),
                "time_to_best_ms": _to_float(row["time_to_best_ms"]),
                "total_elapsed_ms": _to_float(row["total_elapsed_ms"]),
                "alpha": _to_float(row.get("alpha")),
                "beta": _to_float(row.get("beta")),
                "rho": _to_float(row.get("rho")),
                "q0": _to_float(row.get("q0")),
                "ants": _to_int(row.get("ants")),
            })
    return out


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def _stats(vals: list[float]) -> dict[str, float | None]:
    if not vals:
        return {
            "min": None, "q25": None, "median": None, "q75": None,
            "iqr": None, "mean": None, "std": None, "max": None,
        }
    arr = np.asarray(vals, dtype=np.float64)
    q25, med, q75 = np.percentile(arr, [25, 50, 75])
    return {
        "min": round(float(np.min(arr)), 4),
        "q25": round(float(q25), 4),
        "median": round(float(med), 4),
        "q75": round(float(q75), 4),
        "iqr": round(float(q75 - q25), 4),
        "mean": round(float(np.mean(arr)), 4),
        "std": round(float(np.std(arr, ddof=1)) if arr.size > 1 else 0.0, 4),
        "max": round(float(np.max(arr)), 4),
    }


def aggregate_groups(rows: list[dict[str, Any]], group_keys: tuple[str, ...]) -> list[dict[str, Any]]:
    buckets: dict[tuple[Any, ...], list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        buckets[tuple(r.get(k) for k in group_keys)].append(r)

    summary: list[dict[str, Any]] = []
    for key_vals, grp in buckets.items():
        g_map = dict(zip(group_keys, key_vals))
        n_total = len(grp)
        feas = [
            r
            for r in grp
            if r["cost"] is not None
            and (r["feasible"] or (r.get("validation_valid") and r.get("status") != "invalid_input"))
        ]
        completed_feas = [r for r in grp if r["feasible"] and r["cost"] is not None]
        term_counts: dict[str, int] = defaultdict(int)
        for r in grp:
            term_counts[str(r.get("status", "unknown"))] += 1
        costs = [float(r["cost"]) for r in feas]
        gaps = [float(r["gap_pct"]) for r in feas if r["gap_pct"] is not None]
        imps = [float(r["imp_over_nn_pct"]) for r in feas if r["imp_over_nn_pct"] is not None]
        times = [float(r["total_elapsed_ms"]) for r in grp if r["total_elapsed_ms"] is not None]
        ttff = [float(r["time_to_first_feasible_ms"]) for r in feas if r["time_to_first_feasible_ms"] is not None]
        ttb = [float(r["time_to_best_ms"]) for r in feas if r["time_to_best_ms"] is not None]
        evals = [float(r["evaluations"]) for r in grp if r["evaluations"] is not None]

        cs = _stats(costs)
        gs = _stats(gaps)
        ts = _stats(times)
        summary.append({
            **g_map,
            "n_customers": grp[0]["n_customers"],
            "n_seeds": n_total,
            "feasible_count": len(feas),
            "completed_feasible_count": len(completed_feas),
            "failed_count": n_total - len(feas),
            "feasible_rate": round(len(feas) / max(1, n_total), 4),
            "completed_feasible_rate": round(len(completed_feas) / max(1, n_total), 4),
            "termination_counts": dict(sorted(term_counts.items())),
            "bks_cost": grp[0]["bks_cost"],
            "bks_comparable": grp[0]["bks_comparable"],
            "min_cost": cs["min"],
            "q25_cost": cs["q25"],
            "median_cost": cs["median"],
            "q75_cost": cs["q75"],
            "iqr_cost": cs["iqr"],
            "mean_cost": cs["mean"],
            "std_cost": cs["std"],
            "median_gap_pct": gs["median"],
            "iqr_gap_pct": gs["iqr"],
            "mean_gap_pct": gs["mean"],
            "median_imp_over_nn_pct": _stats(imps)["median"],
            "median_elapsed_ms": ts["median"],
            "median_ttff_ms": _stats(ttff)["median"],
            "median_time_to_best_ms": _stats(ttb)["median"],
            "median_evaluations": _stats(evals)["median"],
        })
    summary.sort(key=lambda x: (x["n_customers"], str(x.get("instance_id")), str(x.get("regime")), str(x.get("algorithm"))))
    return summary


def compute_wilcoxon_tests(std_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Run paired Wilcoxon signed-rank tests across matching seeds for key hypotheses."""
    tests_out: list[dict[str, Any]] = []
    comparisons = [
        ("fixed_iterations", "as", "acs"),
        ("fixed_iterations", "acs", "mmas"),
        ("fixed_iterations", "acs", "hybrid_aco"),
        ("fixed_iterations", "mmas", "hybrid_aco"),
        ("equal_wall_clock", "as", "hybrid_aco"),
        ("equal_wall_clock", "acs", "hybrid_aco"),
        ("equal_wall_clock", "mmas", "hybrid_aco"),
    ]
    by_key: dict[tuple[str, str, str, int], float] = {}
    for r in std_rows:
        if r["cost"] is not None and (
            r["feasible"] or (r.get("validation_valid") and r.get("status") != "invalid_input")
        ):
            by_key[(r["regime"], r["instance_id"], r["algorithm"], r["seed"])] = float(r["cost"])

    instances = sorted({r["instance_id"] for r in std_rows if r["regime"] in ("fixed_iterations", "equal_wall_clock")}, key=lambda x: x)
    raw_pvals: list[float] = []

    for regime, algo_a, algo_b in comparisons:
        for iid in instances:
            seeds_a = {k[3]: v for k, v in by_key.items() if k[0] == regime and k[1] == iid and k[2] == algo_a}
            seeds_b = {k[3]: v for k, v in by_key.items() if k[0] == regime and k[1] == iid and k[2] == algo_b}
            common = sorted(set(seeds_a) & set(seeds_b))
            if len(common) < 6:
                continue
            xa = np.array([seeds_a[s] for s in common], dtype=np.float64)
            xb = np.array([seeds_b[s] for s in common], dtype=np.float64)
            diffs = xa - xb
            nonzero = diffs[np.abs(diffs) > 1e-12]
            if nonzero.size == 0:
                stat, p_val = 0.0, 1.0
                r_rb = 0.0
            else:
                res = wilcoxon(xa, xb, zero_method="wilcox", alternative="two-sided")
                stat = float(res.statistic)
                p_val = float(res.pvalue)
                abs_ranks = rankdata(np.abs(nonzero), method="average")
                w_pos = float(np.sum(abs_ranks[nonzero > 0]))
                w_neg = float(np.sum(abs_ranks[nonzero < 0]))
                denom = float(np.sum(abs_ranks))
                # Exact signed rank-biserial correlation: positive means algo_b < algo_a
                r_rb = round((w_pos - w_neg) / max(1.0, denom), 4)
            raw_pvals.append(p_val)
            tests_out.append({
                "regime": regime,
                "instance_id": iid,
                "algo_a": algo_a,
                "algo_b": algo_b,
                "n_paired_seeds": len(common),
                "median_a": round(float(np.median(xa)), 4),
                "median_b": round(float(np.median(xb)), 4),
                "median_diff_a_minus_b": round(float(np.median(diffs)), 4),
                "wilcoxon_W": round(stat, 4),
                "p_value": p_val,
                "rank_effect_b_beats_a": r_rb,
            })

    # Apply Holm-Bonferroni correction across family of tests
    m = len(tests_out)
    if m > 0:
        order = sorted(range(m), key=lambda idx: tests_out[idx]["p_value"])
        running_max = 0.0
        for rank_idx, orig_idx in enumerate(order):
            adj = min(1.0, tests_out[orig_idx]["p_value"] * (m - rank_idx))
            running_max = max(running_max, adj)
            tests_out[orig_idx]["p_holm"] = round(running_max, 6)
            tests_out[orig_idx]["p_value"] = round(tests_out[orig_idx]["p_value"], 6)
            tests_out[orig_idx]["significant_holm_0_05"] = running_max < 0.05
    return tests_out


def _save_fig(fig: plt.Figure, name: str) -> list[str]:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    paths: list[str] = []
    for ext in ("svg", "png"):
        p = FIGURES_DIR / f"{name}.{ext}"
        fig.savefig(p, dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor())
        paths.append(str(p.relative_to(BENCHMARKS_DIR.parent.parent)).replace("\\", "/"))
    plt.close(fig)
    return paths


def plot_fig1_convergence(std_hist: list[dict[str, Any]], std_rows: list[dict[str, Any]]) -> list[str]:
    targets = ["B-n31-k5", "A-n32-k5", "M-n101-k10"]
    bks_map = {r["instance_id"]: r["bks_cost"] for r in std_rows if r["bks_cost"] is not None}
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.3))
    for ax, iid in zip(axes, targets):
        sub = [h for h in std_hist if h["instance_id"] == iid and h["regime"] == "fixed_iterations"]
        for algo in ("as", "acs", "mmas", "hybrid_aco"):
            by_iter: dict[int, list[float]] = defaultdict(list)
            for h in sub:
                if h["algorithm"] == algo and h["best_cost"] is not None:
                    by_iter[int(h["iteration"])].append(float(h["best_cost"]))
            if not by_iter:
                continue
            iters = sorted(by_iter)
            meds = [float(np.median(by_iter[it])) for it in iters]
            q25s = [float(np.percentile(by_iter[it], 25)) for it in iters]
            q75s = [float(np.percentile(by_iter[it], 75)) for it in iters]
            c = ALGO_COLORS[algo]
            ax.plot(iters, meds, label=algo.upper(), color=c, linewidth=2.0)
            ax.fill_between(iters, q25s, q75s, color=c, alpha=0.16)
        if iid in bks_map:
            ax.axhline(bks_map[iid], color=AMBER, linestyle="--", linewidth=1.3, label=f"BKS ({int(bks_map[iid])})")
        ax.set_title(iid, fontweight="bold", color=IVORY)
        ax.set_xlabel("Iteration")
        ax.grid(True)
        ax.legend(fontsize=7.5, loc="upper right")
    axes[0].set_ylabel("Best-So-Far Cost (Median ± IQR)")
    fig.suptitle("Fixed-Iteration Convergence Curves Across Multi-Seed Runs", color=IVORY, fontsize=12, fontweight="bold", y=1.03)
    return _save_fig(fig, "fig1_convergence_iqr")


def plot_fig2_gap_boxplots(std_rows: list[dict[str, Any]]) -> list[str]:
    targets = ["P-n16-k8", "B-n31-k5", "A-n32-k5", "F-n72-k4", "M-n101-k10", "X-n101-k25"]
    fig, ax = plt.subplots(figsize=(13.2, 4.8))
    algos = ["as", "acs", "mmas", "hybrid_aco"]
    positions: list[float] = []
    data: list[list[float]] = []
    colors: list[str] = []
    xticks: list[float] = []

    for i, iid in enumerate(targets):
        base = i * 5.0
        xticks.append(base + 1.5)
        for j, algo in enumerate(algos):
            vals = [
                float(r["gap_pct"])
                for r in std_rows
                if r["instance_id"] == iid and r["regime"] == "fixed_iterations" and r["algorithm"] == algo and r["gap_pct"] is not None
            ]
            if vals:
                positions.append(base + j)
                data.append(vals)
                colors.append(ALGO_COLORS[algo])

    bp = ax.boxplot(data, positions=positions, widths=0.7, patch_artist=True, showfliers=True)
    for patch, col in zip(bp["boxes"], colors):
        patch.set_facecolor(col)
        patch.set_alpha(0.65)
        patch.set_edgecolor(IVORY)
    for elem in ("whiskers", "caps", "medians"):
        for item in bp[elem]:
            item.set_color(IVORY)
    ax.axhline(0.0, color=AMBER, linestyle="--", linewidth=1.1, label="BKS (0% gap)")
    ax.set_xticks(xticks)
    ax.set_xticklabels(targets, fontweight="bold")
    ax.set_ylabel("Optimality / BKS Gap (%)")
    ax.set_title("Per-Instance Gap-to-BKS Distribution (Fixed Iterations)", fontweight="bold")
    ax.grid(True, axis="y")
    for algo in algos:
        ax.plot([], [], color=ALGO_COLORS[algo], linewidth=6, label=algo.upper())
    ax.legend(loc="upper left")
    return _save_fig(fig, "fig2_bks_gap_boxplot")


def plot_fig3_pareto(std_summary: list[dict[str, Any]]) -> list[str]:
    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    for r in std_summary:
        if r["median_gap_pct"] is None or r["median_elapsed_ms"] is None:
            continue
        if r["regime"] not in ("fixed_iterations", "equal_wall_clock", "baseline"):
            continue
        c = ALGO_COLORS.get(r["algorithm"], IVORY)
        marker = "o" if r["regime"] == "fixed_iterations" else ("s" if r["regime"] == "equal_wall_clock" else "^")
        ax.scatter(max(1.0, r["median_elapsed_ms"]), r["median_gap_pct"], color=c, marker=marker, s=55, alpha=0.88)
    ax.set_xscale("log")
    ax.set_xlabel("Median Wall-Clock Runtime (ms, log scale)")
    ax.set_ylabel("Median Gap to BKS (%)")
    ax.set_title("Runtime vs. Solution Quality Trade-Off Across CVRPLIB Instances", fontweight="bold")
    ax.grid(True)
    for algo, col in ALGO_COLORS.items():
        if algo != "exact_dp":
            ax.scatter([], [], color=col, label=algo, s=45)
    ax.legend(loc="upper right", ncol=2, fontsize=8)
    return _save_fig(fig, "fig3_pareto_time_quality")


def plot_fig4_ablations(ablation_summary: list[dict[str, Any]]) -> list[str]:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 4.6))
    mech = [r for r in ablation_summary if r["regime"] == "mechanism_ablation" and r["instance_id"] == "A-n32-k5"]
    order = [
        "uniform_a0_b0",
        "heuristic_only_a0_b2.5",
        "as_frozen_trail_rho0",
        "canonical_as",
        "canonical_acs",
        "canonical_mmas",
        "hybrid_2opt",
        "hybrid_2opt_relocate_swap",
        "hybrid_2opt_relocate_swap_star",
    ]
    by_tag = {r["tag"]: r for r in mech}
    labels = [t for t in order if t in by_tag]
    vals = [by_tag[t]["median_gap_pct"] or 0.0 for t in labels]
    display_labels = [
        "as no-evap (rho=0)" if t == "as_frozen_trail_rho0" else t.replace("_", " ")
        for t in labels
    ]
    bars = ax1.barh(range(len(labels)), vals, color=[AMBER if "a0" in t or "rho0" in t else (BLUE if "hybrid" not in t else MINT) for t in labels])
    ax1.set_yticks(range(len(labels)))
    ax1.set_yticklabels(display_labels, fontsize=8)
    ax1.set_xlabel("Median Gap to BKS (%) on A-n32-k5")
    ax1.set_title("Mechanism Ablations (10 Paired Seeds)", fontweight="bold")
    ax1.invert_yaxis()
    ax1.grid(True, axis="x")
    for b, v in zip(bars, vals):
        ax1.text(v + 0.4, b.get_y() + b.get_height() / 2, f"{v:.1f}%", va="center", fontsize=8, color=IVORY)

    evap = [r for r in ablation_summary if r["regime"] == "evaporation_sweep" and r["instance_id"] == "A-n32-k5"]
    for algo, col in (("as", BLUE), ("acs", MINT)):
        pts = sorted(
            [(float(r["tag"].split("rho=")[1]), r["median_gap_pct"]) for r in evap if r["tag"].startswith(f"{algo}_") and r["median_gap_pct"] is not None]
        )
        if pts:
            ax2.plot([p[0] for p in pts], [p[1] for p in pts], marker="o", linewidth=2, color=col, label=algo.upper())
    ax2.set_xlabel("Evaporation Rate rho")
    ax2.set_ylabel("Median Gap to BKS (%) on A-n32-k5")
    ax2.set_title("Evaporation Sensitivity (rho=0: no AS evap / no ACS global update)", fontweight="bold")
    ax2.grid(True)
    ax2.legend()
    return _save_fig(fig, "fig4_ablations")


def plot_fig5_sensitivity(sens_rows: list[dict[str, Any]]) -> list[str]:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.5))
    sens_iid = "synthetic-clustered-24" if any(r["instance_id"] == "synthetic-clustered-24" for r in sens_rows) else "P-n16-k8"

    # Heatmap 1: AS alpha x beta on held-out calibration instance
    alphas = [0.5, 1.0, 2.0, 3.0]
    betas = [1.0, 2.0, 2.5, 4.0]
    mat1 = np.full((len(alphas), len(betas)), np.nan)
    for i, a in enumerate(alphas):
        for j, b in enumerate(betas):
            vals = [
                float(r["cost"])
                for r in sens_rows
                if r["regime"] == "tuning_grid_as_alpha_beta"
                and r["instance_id"] == sens_iid
                and r["alpha"] == a
                and r["beta"] == b
                and r["cost"] is not None
            ]
            if vals:
                mat1[i, j] = float(np.median(vals))
    im1 = ax1.imshow(mat1, cmap="viridis_r", aspect="auto")
    ax1.set_xticks(range(len(betas)))
    ax1.set_xticklabels([str(b) for b in betas])
    ax1.set_yticks(range(len(alphas)))
    ax1.set_yticklabels([str(a) for a in alphas])
    ax1.set_xlabel("beta (Heuristic Weight)")
    ax1.set_ylabel("alpha (Pheromone Weight)")
    ax1.set_title(f"AS Calibration Heatmap · {sens_iid} Cost")
    for i in range(len(alphas)):
        for j in range(len(betas)):
            if not np.isnan(mat1[i, j]):
                ax1.text(j, i, f"{mat1[i, j]:.0f}", ha="center", va="center", color=BG_OBSIDIAN if mat1[i, j] < np.nanmedian(mat1) else IVORY, fontsize=8, fontweight="bold")
    fig.colorbar(im1, ax=ax1, fraction=0.046)

    # Heatmap 2: ACS rho x q0 on held-out calibration instance
    rhos = [0.05, 0.1, 0.25, 0.5]
    q0s = [0.0, 0.5, 0.8, 0.9, 0.98]
    mat2 = np.full((len(rhos), len(q0s)), np.nan)
    for i, rh in enumerate(rhos):
        for j, qv in enumerate(q0s):
            vals = [
                float(r["cost"])
                for r in sens_rows
                if r["regime"] == "tuning_grid_acs_rho_q0"
                and r["instance_id"] == sens_iid
                and r["rho"] == rh
                and r["q0"] == qv
                and r["cost"] is not None
            ]
            if vals:
                mat2[i, j] = float(np.median(vals))
    im2 = ax2.imshow(mat2, cmap="viridis_r", aspect="auto")
    ax2.set_xticks(range(len(q0s)))
    ax2.set_xticklabels([str(q) for q in q0s])
    ax2.set_yticks(range(len(rhos)))
    ax2.set_yticklabels([str(r) for r in rhos])
    ax2.set_xlabel("q0 (Greedy Selection Prob)")
    ax2.set_ylabel("rho (Global Evaporation)")
    ax2.set_title(f"ACS Calibration Heatmap · {sens_iid} Cost (alpha=1)")
    for i in range(len(rhos)):
        for j in range(len(q0s)):
            if not np.isnan(mat2[i, j]):
                ax2.text(j, i, f"{mat2[i, j]:.0f}", ha="center", va="center", color=BG_OBSIDIAN if mat2[i, j] < np.nanmedian(mat2) else IVORY, fontsize=8, fontweight="bold")
    fig.colorbar(im2, ax=ax2, fraction=0.046)
    return _save_fig(fig, "fig5_sensitivity_heatmap")


def plot_fig6_scaling(std_summary: list[dict[str, Any]]) -> list[str]:
    fig, ax = plt.subplots(figsize=(10.5, 4.5))
    for algo in ("as", "acs", "mmas", "hybrid_aco"):
        pts = sorted(
            [
                (r["n_customers"], r["median_elapsed_ms"] / max(1.0, r.get("median_evaluations") or 1))
                for r in std_summary
                if r["algorithm"] == algo and r["regime"] in ("fixed_iterations", "scaling_probe") and r["median_elapsed_ms"]
            ]
        )
        # Plot total median elapsed ms vs n_customers for fixed_iterations
        fixed_pts = sorted(
            [
                (r["n_customers"], r["median_elapsed_ms"])
                for r in std_summary
                if r["algorithm"] == algo and r["regime"] == "fixed_iterations" and r["median_elapsed_ms"]
            ]
        )
        if fixed_pts:
            ax.plot([p[0] for p in fixed_pts], [p[1] for p in fixed_pts], marker="o", linewidth=2, color=ALGO_COLORS[algo], label=f"{algo.upper()} (fixed iters)")
    ax.set_yscale("log")
    ax.set_xlabel("Problem Size (Number of Customers n)")
    ax.set_ylabel("Median Total Solve Time (ms, log scale)")
    ax.set_title("Compute Time Scaling with Customer Count", fontweight="bold")
    ax.grid(True)
    ax.legend()
    return _save_fig(fig, "fig6_scaling_and_stress")


def main() -> int:
    _configure_mpl()
    smoke_rows = _load_csv_rows(RAW_DIR / "smoke_runs.csv")
    std_rows = _load_csv_rows(RAW_DIR / "standard_runs.csv")
    std_hist = _load_jsonl(RAW_DIR / "standard_history.jsonl")
    sens_abl_rows = _load_csv_rows(RAW_DIR / "sensitivity_ablation_runs.csv")
    stress_rows = _load_csv_rows(RAW_DIR / "stress_runs.csv")

    std_summary = aggregate_groups(std_rows, ("instance_id", "regime", "tag", "algorithm"))
    sens_rows = [r for r in sens_abl_rows if r["suite"] == "sensitivity"]
    abl_rows = [r for r in sens_abl_rows if r["suite"] == "ablation"]
    sens_summary = aggregate_groups(sens_rows, ("instance_id", "regime", "tag", "algorithm"))
    abl_summary = aggregate_groups(abl_rows, ("instance_id", "regime", "tag", "algorithm"))
    stress_summary = aggregate_groups(stress_rows, ("instance_id", "algorithm", "status"))

    wilcoxon_results = compute_wilcoxon_tests(std_rows)

    figures: list[str] = []
    if std_hist and std_rows:
        figures.extend(plot_fig1_convergence(std_hist, std_rows))
        figures.extend(plot_fig2_gap_boxplots(std_rows))
    if std_summary:
        figures.extend(plot_fig3_pareto(std_summary))
        figures.extend(plot_fig6_scaling(std_summary))
    if abl_summary:
        figures.extend(plot_fig4_ablations(abl_summary))
    if sens_rows:
        figures.extend(plot_fig5_sensitivity(sens_rows))

    has_std = len(std_rows) > 0
    has_abl = len(sens_abl_rows) > 0
    status = "complete" if (has_std and has_abl) else ("standard_only" if has_std else "smoke_only")

    cal_manifest_path = BENCHMARKS_DIR / "calibration_manifest.json"
    cal_manifest = (
        json.loads(cal_manifest_path.read_text(encoding="utf-8"))
        if cal_manifest_path.is_file()
        else None
    )

    summary_payload = {
        "schema_version": "1.0",
        "status": status,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "note": (
            f"Aggregated {len(std_rows)} standard runs, {len(sens_abl_rows)} sensitivity/ablation runs, "
            f"{len(stress_rows)} stress runs, and {len(smoke_rows)} smoke runs."
        ),
        "counts": {
            "smoke_runs": len(smoke_rows),
            "standard_runs": len(std_rows),
            "sensitivity_ablation_runs": len(sens_abl_rows),
            "stress_runs": len(stress_rows),
        },
        "calibration_manifest": cal_manifest,
        "environment": collect_environment_metadata(),
        "standard_summary": std_summary,
        "ablation_summary": abl_summary,
        "sensitivity_summary": sens_summary,
        "stress_summary": stress_summary,
        "wilcoxon_tests": wilcoxon_results,
        "figures": figures,
    }

    out_path = BENCHMARKS_DIR / "summary.json"
    out_path.write_text(json.dumps(summary_payload, indent=2) + "\n", encoding="utf-8")
    print(f"[ANALYZE] Wrote {out_path} (status={status}, figures={len(figures)}, wilcoxon={len(wilcoxon_results)}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
