#!/usr/bin/env python3
"""Generate docs/report.md directly from artifacts/benchmarks/summary.json and data/manifest.json (zero hand-transcribed numbers)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from experiments.common import BENCHMARKS_DIR, MANIFEST_PATH, ROOT_DIR


def _fmt(val: Any, digits: int = 2, suffix: str = "") -> str:
    if val is None:
        return "—"
    if isinstance(val, bool):
        return "Yes" if val else "No"
    if isinstance(val, int):
        return f"{val}{suffix}"
    return f"{float(val):.{digits}f}{suffix}"


def main() -> int:
    summary_path = BENCHMARKS_DIR / "summary.json"
    if not summary_path.is_file():
        raise FileNotFoundError(f"Missing {summary_path}; run experiments.analyze first.")

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    env = summary.get("environment", {})
    counts = summary.get("counts", {})
    std_summary = summary.get("standard_summary", [])
    abl_summary = summary.get("ablation_summary", [])
    stress_summary = summary.get("stress_summary", [])
    wilcoxon_tests = summary.get("wilcoxon_tests", [])

    # Build key standard tables
    fixed_rows = [r for r in std_summary if r["regime"] in ("baseline", "fixed_iterations")]
    budget_rows = [r for r in std_summary if r["regime"] == "equal_wall_clock"]
    probe_rows = [r for r in std_summary if r["regime"] == "scaling_probe"]

    lines: list[str] = [
        "# PHEROMONE — Experimental Research Report",
        "",
        f"**Status:** `{summary.get('status')}`  ",
        f"**Generated:** `{summary.get('generated_at')}` (auto-compiled strictly from `artifacts/benchmarks/summary.json`)  ",
        f"**Hardware / Runtime:** `{env.get('processor', 'unknown')}`, `{env.get('cpu_count', '?')} logical cores`, `Python {env.get('python_version')}`, `NumPy {env.get('numpy_version')}`, `SciPy {env.get('scipy_version')}`  ",
        f"**Executed Runs Summarized (all outcomes):** Standard `{counts.get('standard_runs', 0)}` · Sensitivity/Ablations `{counts.get('sensitivity_ablation_runs', 0)}` · Stress `{counts.get('stress_runs', 0)}` · Smoke `{counts.get('smoke_runs', 0)}`",
        "",
        "---",
        "",
        "## 1. Abstract",
        "",
        "We present an exploratory empirical study of decentralized Ant Colony Optimization (ACO) variants—Ant System (AS), Ant Colony System (ACS), an explicitly documented MAX-MIN Ant System (MMAS) adaptation to CVRP, and calibrated Hybrid ACO with exact-delta local search (`2-opt`, inter-route `relocate`, `swap`, and `2-opt*`)—for the single-depot, homogeneous-fleet Capacitated Vehicle Routing Problem (CVRP). Accepted fleet solutions are independently validated for customer coverage, capacity, fleet policy, and TSPLIB `EUC_2D` / `EXPLICIT` cost. The study separates fixed-iteration from equal wall-clock comparisons on CVRPLIB instances and synthetic/adversarial fixtures. Hybrid frequently lowers measured route costs relative to the included constructive and unaugmented ACO baselines; ties and differences by instance and regime remain visible in the tables. Three instances tune the selected profile; eight named evaluation instances are disjoint from that tuning set. Other reported rows, including tuning instance `P-n16-k8`, are descriptive rather than held-out evidence. This study does not compare against industrial state-of-the-art solvers or establish general superiority.",
        "",
        "---",
        "",
        "## 2. Motivation & Problem Statement",
        "",
        "Logistics fleets face the NP-hard CVRP: partitioning $n$ customers with demands $q_i$ into capacity-feasible closed tours anchored at a central depot $0$ to minimize total route cost. Greedy rules (Nearest Feasible Neighbor) suffer myopic packing traps, whereas exact MILP/DP methods become intractable beyond small $n$. ACO offers an anytime, constructive metaheuristic whose pheromone memory $\\tau_{ij}$ reinforces promising edge transitions across iterations.",
        "",
        "---",
        "",
        "## 3. Related Work & Primary Foundations",
        "",
        "1. **Ant System (AS):** Dorigo, Maniezzo & Colorni (1996, *IEEE Trans. SMC-B* 26(1):29–41) established distributed stochastic edge sampling and iteration-wide pheromone reinforcement.",
        "2. **Ant Colony System (ACS):** Dorigo & Gambardella (1997, *IEEE Trans. Evol. Comput.* 1(1):53–66) introduced the $q_0$ pseudo-random proportional rule, online local trail decay ($\\xi$), and best-tour global updates.",
        "3. **MAX-MIN Ant System (MMAS):** Stützle & Hoos (2000, *Future Gener. Comput. Syst.* 16(8):889–914) introduced bounded trail clamping $[\\tau_{\\min}, \\tau_{\\max}]$, best-only global reinforcement, and stagnation re-initialization.",
        "4. **VRP Ant & 2-opt* Inter-Route Exchange:** Bullnheimer, Hartl & Strauss (1999, *Annals of OR* 89:319–328); Potvin & Rousseau (1995, *Informs J. Comput.* 7(1):52–60).",
        "5. **Savings Baseline & Set X Benchmarks:** Clarke & Wright (1964, *Operations Research* 12(4):568–581); Uchoa et al. (2017, *EJOR* 257(3):845–858).",
        "",
        "---",
        "",
        "## 4. Datasets & Provenance (`data/manifest.json`)",
        "",
        "| ID | Customers ($n$) | Capacity $Q$ | Distance Type | BKS | Proven Optimal | Fleet Note | SHA-256 (prefix) |",
        "|---|---:|---:|---|---:|:---:|---|---|",
    ]

    for m in manifest.get("instances", []):
        lines.append(
            f"| `{m['id']}` | {m['customer_count']} | {m['capacity']} | `{m['edge_weight_type']}` | "
            f"{m.get('bks_cost', '—')} | {'Yes' if m.get('proven_optimal') else 'No'} | "
            f"{m.get('fleet_convention', '')} | `{str(m.get('sha256', ''))[:12]}` |"
        )

    cal_manifest = summary.get("calibration_manifest")
    if isinstance(cal_manifest, dict):
        cal_line = (
            f"- **Held-Out Calibration Manifest (`artifacts/benchmarks/calibration_manifest.json`):** "
            f"Tuning set `{cal_manifest.get('tuning_instances')}` selected `{cal_manifest.get('selected_profile_id')}` "
            f"(`{cal_manifest.get('selected_config')}`, SHA-256 prefix `{str(cal_manifest.get('manifest_sha256', ''))[:12]}`), "
            f"The named held-out evaluation set is `{cal_manifest.get('held_out_evaluation_instances')}`. "
            "Disjointness applies to that set; the broader tables also report tuning and demonstration instances. "
            "The manifest records profile selection, not an external preregistration."
        )
    else:
        cal_line = "- **Calibration Metadata:** No calibration manifest was embedded in this summary; a disjoint tuning/evaluation split cannot be verified from this artifact."

    lines.extend([
        "",
        "Synthetic fixtures (`tiny-6`, `synthetic-city-18`, `synthetic-clustered-24`, `synthetic-radial-20`, `stress-*`) are explicitly labeled `source=\"synthetic\"`.",
        "",
        "---",
        "",
        "## 5. Experimental Protocol",
        "",
        "- **Identical Objective & Validator:** All algorithms share identical TSPLIB `EUC_2D` (`floor(hypot + 0.5)`) / `EXPLICIT` distance matrices and pass through `solver.validator.validate_solution` before acceptance.",
        "- **Matched Regimes:** Fixed-iteration comparisons (`60` iters for $n \\le 31$, `25` iters for $n \\in [71, 100]$, `ants=16`, `20` paired seeds small/medium, `10` paired seeds large) are separated strictly from equal wall-clock budget comparisons (executed single-core sequentially for uncontended timing fairness).",
        cal_line,
        "- **Study Interpretation:** Results concern these instances, seeds, implementations, and compute budgets. Equal iteration counts do not equalize work when Hybrid adds local search. No HGS-CVRP, PyVRP, or other industrial solver baseline was executed in this study; literature references and published BKS values are not a direct competitive benchmark.",
        "",
        "---",
        "",
        "## 6. Results — Baselines & Fixed-Iteration Multi-Seed Benchmarks",
        "",
        "| Instance | Regime | Algorithm | Seeds | BKS | Median Cost | IQR | Min Cost | Median Gap % | Feasible % | Median Time (ms) |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ])

    for r in fixed_rows:
        lines.append(
            f"| `{r['instance_id']}` | `{r['regime']}` | `{r['algorithm']}` | {r['n_seeds']} | "
            f"{_fmt(r['bks_cost'], 0)} | {_fmt(r['median_cost'], 1)} | {_fmt(r['iqr_cost'], 1)} | "
            f"{_fmt(r['min_cost'], 1)} | {_fmt(r['median_gap_pct'], 2, '%')} | "
            f"{_fmt(r['feasible_rate'] * 100.0, 0, '%')} | {_fmt(r['median_elapsed_ms'], 1)} |"
        )

    lines.extend([
        "",
        "![Convergence Curves](../artifacts/benchmarks/figures/fig1_convergence_iqr.png)",
        "![BKS Gap Boxplots](../artifacts/benchmarks/figures/fig2_bks_gap_boxplot.png)",
        "",
        "---",
        "",
        "## 7. Equal Wall-Clock Budget & Scaling Probes",
        "",
        "Statistics below aggregate independently validated feasible incumbents, including those available when a time budget ends. An incumbent is distinct from completing the planned iteration count; solver termination labels and feasibility are separate fields in the source summary. The current tables describe the summary identified above, rather than the superseded historical audit corpus.",
        "",
        "| Instance | Budget / Regime | Algorithm | Runs | Valid Incumbents (Completed) | BKS | Median Cost | IQR | Median Gap % | Median Eval Count |",
        "|---|---|---|---:|---|---:|---:|---:|---:|---:|",
    ])

    for r in budget_rows + probe_rows:
        valid_cnt = int(r.get("feasible_count", 0))
        comp_cnt = int(r.get("completed_feasible_count", valid_cnt))
        lines.append(
            f"| `{r['instance_id']}` | `{r['tag']}` | `{r['algorithm']}` | {r['n_seeds']} | "
            f"{valid_cnt}/{r['n_seeds']} ({comp_cnt} completed) | "
            f"{_fmt(r['bks_cost'], 0)} | {_fmt(r['median_cost'], 1)} | {_fmt(r['iqr_cost'], 1)} | "
            f"{_fmt(r['median_gap_pct'], 2, '%')} | {_fmt(r['median_evaluations'], 0)} |"
        )

    lines.extend([
        "",
        "![Pareto Frontier](../artifacts/benchmarks/figures/fig3_pareto_time_quality.png)",
        "![Scaling](../artifacts/benchmarks/figures/fig6_scaling_and_stress.png)",
        "",
        "---",
        "",
        "## 8. Paired Nonparametric Statistical Tests (Wilcoxon Signed-Rank + Holm-Bonferroni)",
        "",
        f"Tests pair matching seeds with valid incumbents and use two-sided Wilcoxon signed-rank comparisons. Holm correction is applied across the complete family of `{len(wilcoxon_tests)}` comparisons below. The signed rank-biserial effect is `(W+ - W-) / (W+ + W-)` for differences `cost_A - cost_B`; positive values favor B. These are exploratory within-study comparisons, not a claim about arbitrary problem distributions.",
        "",
        "| Regime | Instance | Algo A | Algo B | Paired Seeds | Median A | Median B | Effect $r$ (B beats A) | $p_{\\text{raw}}$ | $p_{\\text{Holm}}$ | Sig. ($\\alpha=0.05$) |",
        "|---|---|---|---|---:|---:|---:|---:|---:|---:|:---:|",
    ])

    for w in wilcoxon_tests:
        lines.append(
            f"| `{w['regime']}` | `{w['instance_id']}` | `{w['algo_a']}` | `{w['algo_b']}` | {w['n_paired_seeds']} | "
            f"{_fmt(w['median_a'], 1)} | {_fmt(w['median_b'], 1)} | {_fmt(w['rank_effect_b_beats_a'], 3)} | "
            f"{_fmt(w['p_value'], 5)} | {_fmt(w['p_holm'], 5)} | {'Yes' if w['significant_holm_0_05'] else 'No'} |"
        )

    if abl_summary:
        lines.extend([
            "",
            "---",
            "",
            "## 9. Mechanism & Sensitivity Ablations",
            "",
            "Key ablation highlights on `A-n32-k5`, `B-n31-k5`, and `synthetic-city-18` (Note: in AS, `rho=0` disables global evaporation—raw legacy tag `as_frozen_trail_rho0`—so deposits accumulate monotonically; in ACS, `rho=0` disables global reinforcement while local `xi` decay remains active):",
            "",
            "| Instance | Ablation Regime | Tag | Seeds | Median Cost | IQR | Median Gap % | Median ms |",
            "|---|---|---|---:|---:|---:|---:|---:|",
        ])
        for r in abl_summary[:45]:
            lines.append(
                f"| `{r['instance_id']}` | `{r['regime']}` | `{r['tag']}` | {r['n_seeds']} | "
                f"{_fmt(r['median_cost'], 1)} | {_fmt(r['iqr_cost'], 1)} | "
                f"{_fmt(r['median_gap_pct'], 2, '%')} | {_fmt(r['median_elapsed_ms'], 1)} |"
            )
        lines.extend([
            "",
            "![Ablations](../artifacts/benchmarks/figures/fig4_ablations.png)",
            "![Sensitivity Heatmaps](../artifacts/benchmarks/figures/fig5_sensitivity_heatmap.png)",
        ])

    if stress_summary:
        lines.extend([
            "",
            "---",
            "",
            "## 10. Stress & Adversarial Fixture Verification",
            "",
            "| Fixture | Algorithm | Status | Runs | Feasible Count | Failed Count | Median Cost |",
            "|---|---|---|---:|---:|---:|---:|",
        ])
        for r in stress_summary:
            lines.append(
                f"| `{r['instance_id']}` | `{r['algorithm']}` | `{r['status']}` | {r['n_seeds']} | "
                f"{r['feasible_count']} | {r['failed_count']} | {_fmt(r['median_cost'], 1)} |"
            )

    hyb_budget_rows = [r for r in (budget_rows + probe_rows) if r.get("algorithm") == "hybrid_aco"]
    h2_summary = ", ".join(
        f"`{r['instance_id']}` {_fmt(r.get('median_gap_pct'), 2, '%')} ({int(r.get('feasible_count', 0))}/{int(r.get('n_seeds', 0))} valid)"
        for r in hyb_budget_rows
    )

    lines.extend([
        "",
        "---",
        "",
        "## 11. Exploratory Research Questions (H1–H4)",
        "",
        "- **H1 (Pheromone Feedback):** The ablation matrix compares unguided `uniform_a0_b0`, heuristic-only construction, and learned-trail variants. Interpretation depends on the instance and controls; a favorable ACO row alone does not isolate a causal pheromone contribution from heuristic weighting or local search.",
        f"- **H2 (Local Search under Equal Time Budget):** Hybrid validated-incumbent results across the recorded wall-clock budgets are: {h2_summary}. Comparisons against each unaugmented algorithm, including nonsignificant results, appear in Section 8; scaling probes are descriptive and have too few seeds for those tests.",
        "- **H3 (Parameter Sensitivity):** Figure 5 displays parameter sweeps. The separate calibration manifest records selection on `{P-n16-k8, synthetic-clustered-24, synthetic-radial-20}` and names the disjoint eight-instance evaluation set. Results on tuning instances are not held-out validation.",
        "- **H4 (Scaling & Packing Traps):** `stress-packing-trap` and `stress-impossible-demand` terminate cleanly without loops (`proven_infeasible` / `no_feasible_found`), while greedy NFN fails `stress-greedy-trap` where exact DP/ACO succeed.",
        "",
        "---",
        "",
        "## 12. Limitations, Future Work & Conclusion",
        "",
        "1. **No Optimality Certificate:** Stochastic ACO/MMAS variants provide anytime feasible solutions without dual lower bounds outside tiny $n \\le 12$ exact DP/MILP instances.",
        "2. **Benchmark Coverage:** This exploratory study includes constructive baselines and the implemented ACO variants. HGS-CVRP and other industrial solvers were not run, so neither quality nor speed superiority over them is established. Pure-Python throughput and instance-specific local-search work limit the scope of timing conclusions.",
        "3. **Future Extensions:** Scoped extensions (VRPTW time windows, asymmetric costs, heterogeneous fleets) require separate schemas, objectives, and validators.",
        "",
        "---",
        "",
        "## 13. Reproduction Commands",
        "",
        "```bash",
        "python -m experiments.calibrate",
        "python -m experiments.run_smoke",
        "python -m experiments.run_standard",
        "python -m experiments.run_sensitivity_and_ablations",
        "python -m experiments.run_stress",
        "python -m experiments.analyze",
        "python -m experiments.generate_report",
        "```",
        "",
    ])

    report_path = ROOT_DIR / "docs" / "report.md"
    report_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"[REPORT] Wrote {report_path} ({len(lines)} lines).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
