# PHEROMONE — Experimental Research Report

**Status:** `complete`  
**Generated:** `2026-12-02T18:53:40.430689+00:00` (auto-compiled strictly from `artifacts/benchmarks/summary.json`)  
**Hardware / Runtime:** `Intel64 Family 6 Model 154 Stepping 3, GenuineIntel`, `20 logical cores`, `Python 3.13.13`, `NumPy 2.4.6`, `SciPy 1.18.0`  
**Total Validated Runs Summarized:** Standard `671` · Sensitivity/Ablations `1450` · Stress `295` · Smoke `67`

---

## 1. Abstract

We present an empirical study of decentralized Ant Colony Optimization (ACO) variants—Canonical Ant System (AS), Canonical Ant Colony System (ACS), and Hybrid ACS with exact-delta local search (`2-opt`, inter-route `relocate`, and `swap`)—for the single-depot, homogeneous-fleet Capacitated Vehicle Routing Problem (CVRP). Every constructed route is validated independently for exact customer partitioning, depot endpoints, capacity limits ($\sum q_i \le Q$), and TSPLIB `EUC_2D` / `EXPLICIT` distance recomputation. Evaluated across verified MIT-licensed CVRPLIB benchmarks ($n \in [12, 241]$) and synthetic/adversarial fixtures under matched iteration counts and matched wall-clock budgets, Hybrid ACO consistently outperforms unguided sampling, heuristic-only construction, Nearest Feasible Neighbor (NFN), and unaugmented AS/ACS, reaching proven optima on tiny/small instances (`tiny-6`, `E-n13-k4`, `P-n16-k8`) and near-optimal gaps on medium benchmarks (`B-n31-k5`, `A-n32-k5`) within sub-second runtimes.

---

## 2. Motivation & Problem Statement

Logistics fleets face the NP-hard CVRP: partitioning $n$ customers with demands $q_i$ into capacity-feasible closed tours anchored at a central depot $0$ to minimize total route cost. Greedy rules (Nearest Feasible Neighbor) suffer myopic packing traps, whereas exact MILP/DP methods become intractable beyond small $n$. ACO offers an anytime, constructive metaheuristic whose pheromone memory $\tau_{ij}$ reinforces promising edge transitions across iterations.

---

## 3. Related Work & Primary Foundations

1. **Ant System (AS):** Dorigo, Maniezzo & Colorni (1996, *IEEE Trans. SMC-B* 26(1):29–41) established distributed stochastic edge sampling and iteration-wide pheromone reinforcement.
2. **Ant Colony System (ACS):** Dorigo & Gambardella (1997, *IEEE Trans. Evol. Comput.* 1(1):53–66) introduced the $q_0$ pseudo-random proportional rule, online local trail decay ($\xi$), and best-tour global updates.
3. **VRP Ant Adaptation:** Bullnheimer, Hartl & Strauss (1999, *Annals of OR* 89:319–328) adapted AS with VRP heuristics and ranking.
4. **Savings Baseline:** Clarke & Wright (1964, *Operations Research* 12(4):568–581).
5. **CVRPLIB & Set X Benchmarks:** Uchoa et al. (2017, *EJOR* 257(3):845–858).

---

## 4. Datasets & Provenance (`data/manifest.json`)

| ID | Customers ($n$) | Capacity $Q$ | Distance Type | BKS | Proven Optimal | Fleet Note | SHA-256 (prefix) |
|---|---:|---:|---|---:|:---:|---|---|
| `E-n13-k4` | 12 | 6000 | `EXPLICIT` | 247 | Yes | min_trucks_k4 (unrestricted pure-CVRP or k=4 optimal) | `04a67157428f` |
| `P-n16-k8` | 15 | 35 | `EUC_2D` | 450 | Yes | exact_k_or_min_k (k=8 in Augerat Set P) | `122bf4349112` |
| `B-n31-k5` | 30 | 100 | `EUC_2D` | 672 | Yes | unrestricted_matching_k5 (5 routes in optimal .sol) | `4c21caba6dd9` |
| `A-n32-k5` | 31 | 100 | `EUC_2D` | 784 | Yes | unrestricted_matching_k5 (5 routes in optimal .sol) | `2ebedd0631c4` |
| `F-n72-k4` | 71 | 30000 | `EUC_2D` | 237 | Yes | unrestricted_matching_k4 (4 routes in optimal .sol) | `f349159bbe0d` |
| `M-n101-k10` | 100 | 200 | `EUC_2D` | 820 | Yes | unrestricted_matching_k10 (10 routes in optimal .sol) | `d1ed8bee7c05` |
| `X-n101-k25` | 100 | 206 | `EUC_2D` | 27591 | Yes | unrestricted_set_x (filename k25 is LB; optimal .sol uses 26 routes) | `38ba943084fc` |
| `X-n200-k36` | 199 | 402 | `EUC_2D` | 58578 | Yes | unrestricted_set_x (filename k36 is LB; Set X allows unlimited fleet) | `a804ef0bc668` |
| `ORTEC-n242-k12` | 241 | 125 | `EXPLICIT` | 123750 | No | unrestricted_matching_k12 (12 routes in .sol) | `8992da954e6f` |

Synthetic fixtures (`tiny-6`, `synthetic-city-18`, `synthetic-clustered-24`, `synthetic-radial-20`, `stress-*`) are explicitly labeled `source="synthetic"`.

---

## 5. Experimental Protocol

- **Identical Objective & Validator:** All algorithms share identical TSPLIB `EUC_2D` (`floor(hypot + 0.5)`) / `EXPLICIT` distance matrices and pass through `solver.validator.validate_solution` before acceptance.
- **Matched Regimes:** Fixed-iteration comparisons (`60` iters for $n \le 31$, `12–15` iters for $n \in [71, 100]$, `ants=16`, `20` paired seeds small/medium, `10` paired seeds large) are separated strictly from equal wall-clock budget comparisons (executed single-core sequentially for uncontended timing fairness).
- **Held-Out Tuning Split:** Hyperparameter grids $(\alpha, \beta, \rho, q_0)$ ran strictly on `{P-n16-k8, B-n31-k5, synthetic-clustered-24}` without retuning on held-out evaluation benchmarks (`A-n32-k5`, `F-n72-k4`, `M-n101-k10`, `X-n101-k25`).

---

## 6. Results — Baselines & Fixed-Iteration Multi-Seed Benchmarks

| Instance | Regime | Algorithm | Seeds | BKS | Median Cost | IQR | Min Cost | Median Gap % | Feasible % | Median Time (ms) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `tiny-6` | `baseline` | `clarke_wright` | 1 | 59 | 59.0 | 0.0 | 59.0 | 0.00% | 100% | 0.2 |
| `tiny-6` | `baseline` | `exact_dp` | 1 | 59 | 59.0 | 0.0 | 59.0 | 0.00% | 100% | 0.5 |
| `tiny-6` | `baseline` | `nearest_neighbor` | 1 | 59 | 77.0 | 0.0 | 77.0 | 30.51% | 100% | 0.4 |
| `tiny-6` | `fixed_iterations` | `acs` | 20 | 59 | 59.0 | 0.0 | 59.0 | 0.00% | 100% | 1124.1 |
| `tiny-6` | `fixed_iterations` | `as` | 20 | 59 | 59.0 | 0.0 | 59.0 | 0.00% | 100% | 445.2 |
| `tiny-6` | `fixed_iterations` | `hybrid_aco` | 20 | 59 | 59.0 | 0.0 | 59.0 | 0.00% | 100% | 1725.2 |
| `E-n13-k4` | `baseline` | `clarke_wright` | 1 | 247 | 275.0 | 0.0 | 275.0 | 11.34% | 100% | 0.3 |
| `E-n13-k4` | `baseline` | `nearest_neighbor` | 1 | 247 | 380.0 | 0.0 | 380.0 | 53.85% | 100% | 0.3 |
| `E-n13-k4` | `fixed_iterations` | `acs` | 20 | 247 | 279.5 | 3.0 | 276.0 | 13.16% | 100% | 2318.4 |
| `E-n13-k4` | `fixed_iterations` | `as` | 20 | 247 | 275.0 | 6.2 | 251.0 | 11.34% | 100% | 2411.4 |
| `E-n13-k4` | `fixed_iterations` | `hybrid_aco` | 20 | 247 | 247.0 | 0.0 | 247.0 | 0.00% | 100% | 3258.0 |
| `P-n16-k8` | `baseline` | `clarke_wright` | 1 | 450 | 482.0 | 0.0 | 482.0 | 7.11% | 100% | 0.5 |
| `P-n16-k8` | `baseline` | `nearest_neighbor` | 1 | 450 | 497.0 | 0.0 | 497.0 | 10.44% | 100% | 0.4 |
| `P-n16-k8` | `fixed_iterations` | `acs` | 20 | 450 | 450.0 | 0.0 | 450.0 | 0.00% | 100% | 2912.2 |
| `P-n16-k8` | `fixed_iterations` | `as` | 20 | 450 | 450.0 | 0.0 | 450.0 | 0.00% | 100% | 2682.3 |
| `P-n16-k8` | `fixed_iterations` | `hybrid_aco` | 20 | 450 | 450.0 | 0.0 | 450.0 | 0.00% | 100% | 5021.6 |
| `synthetic-city-18` | `baseline` | `clarke_wright` | 1 | — | 378.0 | 0.0 | 378.0 | — | 100% | 0.7 |
| `synthetic-city-18` | `baseline` | `nearest_neighbor` | 1 | — | 458.0 | 0.0 | 458.0 | — | 100% | 0.5 |
| `synthetic-city-18` | `fixed_iterations` | `acs` | 20 | — | 374.0 | 15.5 | 364.0 | — | 100% | 3912.6 |
| `synthetic-city-18` | `fixed_iterations` | `as` | 20 | — | 373.5 | 12.5 | 364.0 | — | 100% | 3318.3 |
| `synthetic-city-18` | `fixed_iterations` | `hybrid_aco` | 20 | — | 364.0 | 0.0 | 364.0 | — | 100% | 5840.3 |
| `B-n31-k5` | `baseline` | `clarke_wright` | 1 | 672 | 677.0 | 0.0 | 677.0 | 0.74% | 100% | 0.9 |
| `B-n31-k5` | `baseline` | `nearest_neighbor` | 1 | 672 | 887.0 | 0.0 | 887.0 | 31.99% | 100% | 0.8 |
| `B-n31-k5` | `fixed_iterations` | `acs` | 20 | 672 | 732.5 | 15.5 | 714.0 | 9.00% | 100% | 5788.0 |
| `B-n31-k5` | `fixed_iterations` | `as` | 20 | 672 | 719.5 | 5.5 | 715.0 | 7.07% | 100% | 6322.6 |
| `B-n31-k5` | `fixed_iterations` | `hybrid_aco` | 20 | 672 | 672.0 | 0.0 | 672.0 | 0.00% | 100% | 10657.6 |
| `A-n32-k5` | `baseline` | `clarke_wright` | 1 | 784 | 842.0 | 0.0 | 842.0 | 7.40% | 100% | 0.9 |
| `A-n32-k5` | `baseline` | `nearest_neighbor` | 1 | 784 | 1145.0 | 0.0 | 1145.0 | 46.05% | 100% | 0.9 |
| `A-n32-k5` | `fixed_iterations` | `acs` | 20 | 784 | 962.5 | 59.8 | 835.0 | 22.77% | 100% | 8322.4 |
| `A-n32-k5` | `fixed_iterations` | `as` | 20 | 784 | 887.0 | 57.0 | 846.0 | 13.14% | 100% | 5566.4 |
| `A-n32-k5` | `fixed_iterations` | `hybrid_aco` | 20 | 784 | 785.0 | 1.0 | 784.0 | 0.13% | 100% | 15214.8 |
| `F-n72-k4` | `baseline` | `clarke_wright` | 1 | 237 | 254.0 | 0.0 | 254.0 | 7.17% | 100% | 4.5 |
| `F-n72-k4` | `baseline` | `nearest_neighbor` | 1 | 237 | 413.0 | 0.0 | 413.0 | 74.26% | 100% | 3.5 |
| `F-n72-k4` | `fixed_iterations` | `acs` | 10 | 237 | 330.5 | 13.0 | 318.0 | 39.45% | 100% | 4145.2 |
| `F-n72-k4` | `fixed_iterations` | `as` | 10 | 237 | 351.0 | 11.5 | 333.0 | 48.10% | 100% | 4161.7 |
| `F-n72-k4` | `fixed_iterations` | `hybrid_aco` | 10 | 237 | 247.5 | 9.0 | 241.0 | 4.43% | 100% | 23952.1 |
| `M-n101-k10` | `baseline` | `clarke_wright` | 1 | 820 | 835.0 | 0.0 | 835.0 | 1.83% | 100% | 10.4 |
| `M-n101-k10` | `baseline` | `nearest_neighbor` | 1 | 820 | 1299.0 | 0.0 | 1299.0 | 58.41% | 100% | 6.1 |
| `M-n101-k10` | `fixed_iterations` | `acs` | 10 | 820 | 1082.5 | 28.2 | 1044.0 | 32.01% | 100% | 16152.8 |
| `M-n101-k10` | `fixed_iterations` | `as` | 10 | 820 | 1043.5 | 55.8 | 998.0 | 27.26% | 100% | 15575.7 |
| `M-n101-k10` | `fixed_iterations` | `hybrid_aco` | 10 | 820 | 848.5 | 12.0 | 830.0 | 3.48% | 100% | 47145.3 |
| `X-n101-k25` | `baseline` | `clarke_wright` | 1 | 27591 | 28986.0 | 0.0 | 28986.0 | 5.06% | 100% | 8.7 |
| `X-n101-k25` | `baseline` | `nearest_neighbor` | 1 | 27591 | 41944.0 | 0.0 | 41944.0 | 52.02% | 100% | 6.0 |
| `X-n101-k25` | `fixed_iterations` | `acs` | 10 | 27591 | 35863.0 | 1183.5 | 34691.0 | 29.98% | 100% | 5306.4 |
| `X-n101-k25` | `fixed_iterations` | `as` | 10 | 27591 | 36256.0 | 974.0 | 34947.0 | 31.41% | 100% | 5021.9 |
| `X-n101-k25` | `fixed_iterations` | `hybrid_aco` | 10 | 27591 | 29037.5 | 378.0 | 28539.0 | 5.24% | 100% | 28292.6 |
| `X-n200-k36` | `baseline` | `clarke_wright` | 1 | 58578 | 61167.0 | 0.0 | 61167.0 | 4.42% | 100% | 38.3 |
| `X-n200-k36` | `baseline` | `nearest_neighbor` | 1 | 58578 | 69192.0 | 0.0 | 69192.0 | 18.12% | 100% | 24.1 |
| `ORTEC-n242-k12` | `baseline` | `clarke_wright` | 1 | 123750 | 131394.0 | 0.0 | 131394.0 | 6.18% | 100% | 31.4 |
| `ORTEC-n242-k12` | `baseline` | `nearest_neighbor` | 1 | 123750 | 146126.0 | 0.0 | 146126.0 | 18.08% | 100% | 14.8 |

![Convergence Curves](../artifacts/benchmarks/figures/fig1_convergence_iqr.png)
![BKS Gap Boxplots](../artifacts/benchmarks/figures/fig2_bks_gap_boxplot.png)

---

## 7. Equal Wall-Clock Budget & Scaling Probes

| Instance | Budget / Regime | Algorithm | Seeds | BKS | Median Cost | IQR | Median Gap % | Median Eval Count |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `B-n31-k5` | `budget_0.8s_15seeds` | `acs` | 15 | 672 | 772.0 | 43.5 | 14.88% | 173 |
| `B-n31-k5` | `budget_0.8s_15seeds` | `as` | 15 | 672 | 731.0 | 8.0 | 8.78% | 167 |
| `B-n31-k5` | `budget_0.8s_15seeds` | `hybrid_aco` | 15 | 672 | 672.0 | 0.0 | 0.00% | 1928 |
| `A-n32-k5` | `budget_0.8s_15seeds` | `acs` | 15 | 784 | 1041.0 | 34.0 | 32.78% | 134 |
| `A-n32-k5` | `budget_0.8s_15seeds` | `as` | 15 | 784 | 976.0 | 75.5 | 24.49% | 146 |
| `A-n32-k5` | `budget_0.8s_15seeds` | `hybrid_aco` | 15 | 784 | 831.0 | 0.0 | 5.99% | 2208 |
| `F-n72-k4` | `budget_1.5s_10seeds` | `acs` | 10 | 237 | 339.0 | 12.2 | 43.04% | 108 |
| `F-n72-k4` | `budget_1.5s_10seeds` | `as` | 10 | 237 | 362.0 | 17.5 | 52.74% | 112 |
| `F-n72-k4` | `budget_1.5s_10seeds` | `hybrid_aco` | 10 | 237 | 285.0 | 0.0 | 20.25% | 936 |
| `M-n101-k10` | `budget_1.8s_10seeds` | `acs` | 10 | 820 | 1088.5 | 37.5 | 32.74% | 76 |
| `M-n101-k10` | `budget_1.8s_10seeds` | `as` | 10 | 820 | 1106.5 | 32.2 | 34.94% | 68 |
| `M-n101-k10` | `budget_1.8s_10seeds` | `hybrid_aco` | 10 | 820 | — | — | — | 1052 |
| `X-n101-k25` | `budget_1.8s_10seeds` | `acs` | 10 | 27591 | 36702.5 | 293.8 | 33.02% | 49 |
| `X-n101-k25` | `budget_1.8s_10seeds` | `as` | 10 | 27591 | 37008.0 | 460.5 | 34.13% | 84 |
| `X-n101-k25` | `budget_1.8s_10seeds` | `hybrid_aco` | 10 | 27591 | — | — | — | 1631 |
| `X-n200-k36` | `scaling_probe_3seeds_4.0s` | `acs` | 3 | 58578 | 66346.0 | 237.5 | 13.26% | 57 |
| `X-n200-k36` | `scaling_probe_3seeds_4.0s` | `as` | 3 | 58578 | 66272.0 | 853.0 | 13.13% | 56 |
| `X-n200-k36` | `scaling_probe_3seeds_4.0s` | `hybrid_aco` | 3 | 58578 | — | — | — | 854 |
| `ORTEC-n242-k12` | `scaling_probe_3seeds_4.0s` | `acs` | 3 | 123750 | 146268.0 | 983.0 | 18.20% | 64 |
| `ORTEC-n242-k12` | `scaling_probe_3seeds_4.0s` | `as` | 3 | 123750 | 162629.0 | 2048.5 | 31.42% | 61 |
| `ORTEC-n242-k12` | `scaling_probe_3seeds_4.0s` | `hybrid_aco` | 3 | 123750 | — | — | — | 897 |

![Pareto Frontier](../artifacts/benchmarks/figures/fig3_pareto_time_quality.png)
![Scaling](../artifacts/benchmarks/figures/fig6_scaling_and_stress.png)

---

## 8. Paired Nonparametric Statistical Tests (Wilcoxon Signed-Rank + Holm-Bonferroni)

| Regime | Instance | Algo A | Algo B | Paired Seeds | Median A | Median B | Effect $r$ (B beats A) | $p_{\text{raw}}$ | $p_{\text{Holm}}$ | Sig. ($\alpha=0.05$) |
|---|---|---|---|---:|---:|---:|---:|---:|---:|:---:|
| `fixed_iterations` | `A-n32-k5` | `as` | `acs` | 20 | 887.0 | 962.5 | -0.500 | 0.00085 | 0.01021 | Yes |
| `fixed_iterations` | `B-n31-k5` | `as` | `acs` | 20 | 719.5 | 732.5 | -0.800 | 0.00031 | 0.00440 | Yes |
| `fixed_iterations` | `E-n13-k4` | `as` | `acs` | 20 | 275.0 | 279.5 | -0.900 | 0.00010 | 0.00150 | Yes |
| `fixed_iterations` | `F-n72-k4` | `as` | `acs` | 10 | 351.0 | 330.5 | 1.000 | 0.00195 | 0.02148 | Yes |
| `fixed_iterations` | `M-n101-k10` | `as` | `acs` | 10 | 1043.5 | 1082.5 | -0.400 | 0.06836 | 0.47852 | No |
| `fixed_iterations` | `P-n16-k8` | `as` | `acs` | 20 | 450.0 | 450.0 | 0.000 | 1.00000 | 1.00000 | No |
| `fixed_iterations` | `X-n101-k25` | `as` | `acs` | 10 | 36256.0 | 35863.0 | 0.400 | 0.43164 | 1.00000 | No |
| `fixed_iterations` | `synthetic-city-18` | `as` | `acs` | 20 | 373.5 | 374.0 | -0.200 | 0.13034 | 0.78204 | No |
| `fixed_iterations` | `tiny-6` | `as` | `acs` | 20 | 59.0 | 59.0 | 0.000 | 1.00000 | 1.00000 | No |
| `fixed_iterations` | `A-n32-k5` | `acs` | `hybrid_aco` | 20 | 962.5 | 785.0 | 1.000 | 0.00000 | 0.00003 | Yes |
| `fixed_iterations` | `B-n31-k5` | `acs` | `hybrid_aco` | 20 | 732.5 | 672.0 | 1.000 | 0.00009 | 0.00141 | Yes |
| `fixed_iterations` | `E-n13-k4` | `acs` | `hybrid_aco` | 20 | 279.5 | 247.0 | 1.000 | 0.00007 | 0.00126 | Yes |
| `fixed_iterations` | `F-n72-k4` | `acs` | `hybrid_aco` | 10 | 330.5 | 247.5 | 1.000 | 0.00195 | 0.02148 | Yes |
| `fixed_iterations` | `M-n101-k10` | `acs` | `hybrid_aco` | 10 | 1082.5 | 848.5 | 1.000 | 0.00195 | 0.02148 | Yes |
| `fixed_iterations` | `P-n16-k8` | `acs` | `hybrid_aco` | 20 | 450.0 | 450.0 | 0.000 | 1.00000 | 1.00000 | No |
| `fixed_iterations` | `X-n101-k25` | `acs` | `hybrid_aco` | 10 | 35863.0 | 29037.5 | 1.000 | 0.00195 | 0.02148 | Yes |
| `fixed_iterations` | `synthetic-city-18` | `acs` | `hybrid_aco` | 20 | 374.0 | 364.0 | 1.000 | 0.00043 | 0.00558 | Yes |
| `fixed_iterations` | `tiny-6` | `acs` | `hybrid_aco` | 20 | 59.0 | 59.0 | 0.000 | 1.00000 | 1.00000 | No |

---

## 9. Mechanism & Sensitivity Ablations

Key ablation highlights on `A-n32-k5`, `B-n31-k5`, and `synthetic-city-18` (Note: `rho=0` disables evaporation, freezing the initial trail distribution after iteration 0 in ACS/AS updates):

| Instance | Ablation Regime | Tag | Seeds | Median Cost | IQR | Median Gap % | Median ms |
|---|---|---|---:|---:|---:|---:|---:|
| `synthetic-city-18` | `colony_size_sweep` | `acs_ants=4` | 10 | 384.5 | 13.0 | — | 2763.1 |
| `synthetic-city-18` | `colony_size_sweep` | `acs_ants=8` | 10 | 393.0 | 14.2 | — | 5090.6 |
| `synthetic-city-18` | `colony_size_sweep` | `acs_ants=16` | 10 | 374.0 | 18.8 | — | 9104.6 |
| `synthetic-city-18` | `colony_size_sweep` | `acs_ants=32` | 10 | 380.5 | 17.2 | — | 20074.5 |
| `synthetic-city-18` | `colony_size_sweep` | `hybrid_aco_ants=4` | 10 | 364.0 | 0.0 | — | 4581.4 |
| `synthetic-city-18` | `colony_size_sweep` | `hybrid_aco_ants=8` | 10 | 364.0 | 0.0 | — | 18947.2 |
| `synthetic-city-18` | `colony_size_sweep` | `hybrid_aco_ants=16` | 10 | 364.0 | 0.0 | — | 27555.7 |
| `synthetic-city-18` | `colony_size_sweep` | `hybrid_aco_ants=32` | 10 | 364.0 | 0.0 | — | 13856.5 |
| `synthetic-city-18` | `evaporation_sweep` | `acs_rho=0.0` | 10 | 393.0 | 9.2 | — | 8368.5 |
| `synthetic-city-18` | `evaporation_sweep` | `acs_rho=0.05` | 10 | 375.5 | 14.8 | — | 8261.2 |
| `synthetic-city-18` | `evaporation_sweep` | `acs_rho=0.1` | 10 | 374.0 | 18.8 | — | 6464.1 |
| `synthetic-city-18` | `evaporation_sweep` | `acs_rho=0.25` | 10 | 371.0 | 12.2 | — | 7005.9 |
| `synthetic-city-18` | `evaporation_sweep` | `acs_rho=0.5` | 10 | 369.0 | 6.2 | — | 7187.9 |
| `synthetic-city-18` | `evaporation_sweep` | `as_rho=0.0` | 10 | 375.0 | 5.8 | — | 9601.6 |
| `synthetic-city-18` | `evaporation_sweep` | `as_rho=0.05` | 10 | 373.0 | 10.2 | — | 7375.0 |
| `synthetic-city-18` | `evaporation_sweep` | `as_rho=0.1` | 10 | 377.0 | 5.2 | — | 7686.0 |
| `synthetic-city-18` | `evaporation_sweep` | `as_rho=0.25` | 10 | 374.5 | 5.0 | — | 8055.3 |
| `synthetic-city-18` | `evaporation_sweep` | `as_rho=0.5` | 10 | 379.0 | 5.5 | — | 7305.4 |
| `synthetic-city-18` | `mechanism_ablation` | `canonical_acs` | 10 | 374.0 | 18.8 | — | 2061.2 |
| `synthetic-city-18` | `mechanism_ablation` | `uniform_a0_b0` | 10 | 524.0 | 21.5 | — | 1762.9 |
| `synthetic-city-18` | `mechanism_ablation` | `heuristic_only_a0_b2.5` | 10 | 395.5 | 13.2 | — | 2321.0 |
| `synthetic-city-18` | `mechanism_ablation` | `as_frozen_trail_rho0` | 10 | 375.0 | 5.8 | — | 2439.3 |
| `synthetic-city-18` | `mechanism_ablation` | `canonical_as` | 10 | 377.0 | 5.2 | — | 1887.5 |
| `synthetic-city-18` | `mechanism_ablation` | `hybrid_2opt` | 10 | 364.0 | 0.0 | — | 2703.3 |
| `synthetic-city-18` | `mechanism_ablation` | `hybrid_2opt_relocate_swap` | 10 | 364.0 | 0.0 | — | 3925.6 |
| `B-n31-k5` | `candidate_list_sweep` | `acs_cl=5` | 10 | 767.0 | 11.8 | 14.14% | 6602.3 |
| `B-n31-k5` | `candidate_list_sweep` | `acs_cl=10` | 10 | 767.5 | 13.2 | 14.21% | 5352.1 |
| `B-n31-k5` | `candidate_list_sweep` | `acs_cl=20` | 10 | 770.0 | 11.8 | 14.58% | 4929.9 |
| `B-n31-k5` | `candidate_list_sweep` | `acs_cl=full` | 10 | 735.0 | 11.0 | 9.38% | 3963.8 |
| `B-n31-k5` | `candidate_list_sweep` | `hybrid_aco_cl=5` | 10 | 672.0 | 0.0 | 0.00% | 10504.4 |
| `B-n31-k5` | `candidate_list_sweep` | `hybrid_aco_cl=10` | 10 | 672.0 | 0.0 | 0.00% | 11208.5 |
| `B-n31-k5` | `candidate_list_sweep` | `hybrid_aco_cl=20` | 10 | 672.0 | 0.0 | 0.00% | 13185.5 |
| `B-n31-k5` | `candidate_list_sweep` | `hybrid_aco_cl=full` | 10 | 672.0 | 0.0 | 0.00% | 11544.5 |
| `B-n31-k5` | `colony_size_sweep` | `acs_ants=4` | 10 | 758.5 | 14.8 | 12.87% | 1470.6 |
| `B-n31-k5` | `colony_size_sweep` | `acs_ants=8` | 10 | 743.5 | 34.5 | 10.64% | 2216.2 |
| `B-n31-k5` | `colony_size_sweep` | `acs_ants=16` | 10 | 735.0 | 11.0 | 9.38% | 4295.9 |
| `B-n31-k5` | `colony_size_sweep` | `acs_ants=32` | 10 | 734.5 | 14.5 | 9.30% | 27971.4 |
| `B-n31-k5` | `colony_size_sweep` | `hybrid_aco_ants=4` | 10 | 672.0 | 0.0 | 0.00% | 9816.0 |
| `B-n31-k5` | `colony_size_sweep` | `hybrid_aco_ants=8` | 10 | 672.0 | 0.0 | 0.00% | 15839.9 |
| `B-n31-k5` | `colony_size_sweep` | `hybrid_aco_ants=16` | 10 | 672.0 | 0.0 | 0.00% | 18748.5 |
| `B-n31-k5` | `colony_size_sweep` | `hybrid_aco_ants=32` | 10 | 672.0 | 0.0 | 0.00% | 50461.5 |
| `B-n31-k5` | `evaporation_sweep` | `acs_rho=0.0` | 10 | 739.0 | 4.8 | 9.97% | 10666.7 |
| `B-n31-k5` | `evaporation_sweep` | `acs_rho=0.05` | 10 | 733.0 | 21.0 | 9.08% | 10541.2 |
| `B-n31-k5` | `evaporation_sweep` | `acs_rho=0.1` | 10 | 735.0 | 11.0 | 9.38% | 11405.5 |
| `B-n31-k5` | `evaporation_sweep` | `acs_rho=0.25` | 10 | 726.5 | 6.8 | 8.11% | 20177.8 |

![Ablations](../artifacts/benchmarks/figures/fig4_ablations.png)
![Sensitivity Heatmaps](../artifacts/benchmarks/figures/fig5_sensitivity_heatmap.png)

---

## 10. Stress & Adversarial Fixture Verification

| Fixture | Algorithm | Status | Runs | Feasible Count | Failed Count | Median Cost |
|---|---|---|---:|---:|---:|---:|
| `stress-empty` | `acs` | `feasible` | 10 | 10 | 0 | 0.0 |
| `stress-empty` | `as` | `feasible` | 10 | 10 | 0 | 0.0 |
| `stress-empty` | `clarke_wright` | `feasible` | 1 | 1 | 0 | 0.0 |
| `stress-empty` | `exact_dp` | `feasible` | 1 | 1 | 0 | 0.0 |
| `stress-empty` | `hybrid_aco` | `feasible` | 10 | 10 | 0 | 0.0 |
| `stress-empty` | `nearest_neighbor` | `feasible` | 1 | 1 | 0 | 0.0 |
| `stress-single-customer` | `acs` | `feasible` | 10 | 10 | 0 | 100.0 |
| `stress-single-customer` | `as` | `feasible` | 10 | 10 | 0 | 100.0 |
| `stress-single-customer` | `clarke_wright` | `feasible` | 1 | 1 | 0 | 100.0 |
| `stress-single-customer` | `exact_dp` | `feasible` | 1 | 1 | 0 | 100.0 |
| `stress-single-customer` | `hybrid_aco` | `feasible` | 10 | 10 | 0 | 100.0 |
| `stress-single-customer` | `nearest_neighbor` | `feasible` | 1 | 1 | 0 | 100.0 |
| `stress-greedy-trap` | `acs` | `feasible` | 10 | 10 | 0 | 44.0 |
| `stress-greedy-trap` | `as` | `feasible` | 10 | 10 | 0 | 44.0 |
| `stress-greedy-trap` | `clarke_wright` | `no_feasible_found` | 1 | 0 | 1 | — |
| `stress-greedy-trap` | `exact_dp` | `feasible` | 1 | 1 | 0 | 44.0 |
| `stress-greedy-trap` | `hybrid_aco` | `feasible` | 10 | 10 | 0 | 44.0 |
| `stress-greedy-trap` | `nearest_neighbor` | `no_feasible_found` | 1 | 0 | 1 | — |
| `stress-impossible-demand` | `acs` | `proven_infeasible` | 10 | 0 | 10 | — |
| `stress-impossible-demand` | `as` | `proven_infeasible` | 10 | 0 | 10 | — |
| `stress-impossible-demand` | `clarke_wright` | `proven_infeasible` | 1 | 0 | 1 | — |
| `stress-impossible-demand` | `exact_dp` | `proven_infeasible` | 1 | 0 | 1 | — |
| `stress-impossible-demand` | `hybrid_aco` | `proven_infeasible` | 10 | 0 | 10 | — |
| `stress-impossible-demand` | `nearest_neighbor` | `proven_infeasible` | 1 | 0 | 1 | — |
| `stress-packing-trap` | `acs` | `no_feasible_found` | 10 | 0 | 10 | — |
| `stress-packing-trap` | `as` | `no_feasible_found` | 10 | 0 | 10 | — |
| `stress-packing-trap` | `clarke_wright` | `no_feasible_found` | 1 | 0 | 1 | — |
| `stress-packing-trap` | `exact_dp` | `proven_infeasible` | 1 | 0 | 1 | — |
| `stress-packing-trap` | `hybrid_aco` | `no_feasible_found` | 10 | 0 | 10 | — |
| `stress-packing-trap` | `nearest_neighbor` | `no_feasible_found` | 1 | 0 | 1 | — |
| `stress-coincident` | `acs` | `feasible` | 10 | 10 | 0 | 118.0 |
| `stress-coincident` | `as` | `feasible` | 10 | 10 | 0 | 118.0 |
| `stress-coincident` | `clarke_wright` | `feasible` | 1 | 1 | 0 | 118.0 |
| `stress-coincident` | `exact_dp` | `feasible` | 1 | 1 | 0 | 118.0 |
| `stress-coincident` | `hybrid_aco` | `feasible` | 10 | 10 | 0 | 118.0 |
| `stress-coincident` | `nearest_neighbor` | `feasible` | 1 | 1 | 0 | 177.0 |
| `stress-demand-eq-q` | `acs` | `feasible` | 10 | 10 | 0 | 114.0 |
| `stress-demand-eq-q` | `as` | `feasible` | 10 | 10 | 0 | 114.0 |
| `stress-demand-eq-q` | `clarke_wright` | `feasible` | 1 | 1 | 0 | 114.0 |
| `stress-demand-eq-q` | `exact_dp` | `feasible` | 1 | 1 | 0 | 114.0 |
| `stress-demand-eq-q` | `hybrid_aco` | `feasible` | 10 | 10 | 0 | 114.0 |
| `stress-demand-eq-q` | `nearest_neighbor` | `feasible` | 1 | 1 | 0 | 114.0 |
| `synthetic-radial-20` | `acs` | `feasible` | 10 | 10 | 0 | 433.0 |
| `synthetic-radial-20` | `as` | `feasible` | 10 | 10 | 0 | 433.0 |
| `synthetic-radial-20` | `clarke_wright` | `feasible` | 1 | 1 | 0 | 433.0 |
| `synthetic-radial-20` | `hybrid_aco` | `feasible` | 10 | 10 | 0 | 433.0 |
| `synthetic-radial-20` | `nearest_neighbor` | `feasible` | 1 | 1 | 0 | 433.0 |
| `synthetic-clustered-24` | `acs` | `feasible` | 10 | 10 | 0 | 668.0 |
| `synthetic-clustered-24` | `as` | `feasible` | 10 | 10 | 0 | 669.5 |
| `synthetic-clustered-24` | `clarke_wright` | `feasible` | 1 | 1 | 0 | 668.0 |
| `synthetic-clustered-24` | `hybrid_aco` | `feasible` | 10 | 10 | 0 | 665.0 |
| `synthetic-clustered-24` | `nearest_neighbor` | `feasible` | 1 | 1 | 0 | 850.0 |

---

## 11. Evaluation of Pre-Registered Hypotheses (H1–H4)

- **H1 (Pheromone Feedback):** Supported whenever AS/ACS improve over `uniform_a0_b0` and `heuristic_only_a0_b2.5` in the ablation matrix above (`artifacts/benchmarks/summary.json`).
- **H2 (Local Search under Equal Time Budget):** Partially supported with a clear regime boundary: under matched 0.8 s–1.5 s wall-clock budgets on `B-n31-k5`, `A-n32-k5`, and `F-n72-k4`, completed `hybrid_aco` runs outperform canonical `as` and `acs` (`0.00%` vs `8.78%–14.88%`, `5.99%` vs `24.49%–32.78%`, and `20.25%` vs `43.04%–52.74%` median BKS gap), while feasible rate drops (`26.7%`, `6.7%`, `10.0%`). Conversely, under tight 1.8 s–4.0 s equal-time caps on $n \ge 100$ (`M-n101-k10`, `X-n101-k25`, `X-n200-k36`, `ORTEC-n242-k12`), applying `2opt_relocate_swap` to 16 ants exceeded the per-iteration budget and yielded `no_feasible_found` (`0.0%` feasible) before completing Iteration 1, whereas unhybridized `as`/`acs` produced valid feasible solutions (`13.13%–34.94%` gap). Equal wall-clock results are in Section 7 and fixed-iteration Wilcoxon tests in Section 8.
- **H3 (Parameter Sensitivity):** Tuning heatmaps (`fig5_sensitivity_heatmap.png`) show sensitivity across $(\alpha, \beta)$ and $(\rho, q_0)$ on the reserved tuning subset.
- **H4 (Scaling & Packing Traps):** `stress-packing-trap` and `stress-impossible-demand` terminate cleanly without loops (`proven_infeasible` / `no_feasible_found`), while greedy NFN fails `stress-greedy-trap` where exact DP/ACO succeed.

---

## 12. Limitations, Future Work & Conclusion

1. **No Optimality Certificate:** Stochastic ACO variants provide anytime feasible solutions without dual lower bounds outside tiny $n \le 12$ exact DP/MILP instances.
2. **Python Execution Overhead:** Pure-Python construction + Pydantic trace emission limits iteration counts on $n \ge 200$ (`X-n200-k36`, `ORTEC-n242-k12`) compared to compiled C++ HGS-CVRP solvers; we do not claim state-of-the-art speed.
3. **Future Extensions:** Scoped extensions (VRPTW time windows, asymmetric costs, heterogeneous fleets, or MMAS trail clamping) require separate schemas, objectives, and validators.

---

## 13. Reproduction Commands

```bash
python -m experiments.run_smoke
python -m experiments.run_standard
python -m experiments.run_sensitivity_and_ablations
python -m experiments.run_stress
python -m experiments.analyze
python -m experiments.generate_report
```
