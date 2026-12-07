# PHEROMONE — Experimental Research Report

**Status:** `complete`  
**Generated:** `2026-12-06T15:39:51.490933+00:00` (auto-compiled strictly from `artifacts/benchmarks/summary.json`)  
**Hardware / Runtime:** `Intel64 Family 6 Model 154 Stepping 3, GenuineIntel`, `20 logical cores`, `Python 3.13.13`, `NumPy 2.4.6`, `SciPy 1.18.0`  
**Executed Runs Summarized (all outcomes):** Standard `887` · Sensitivity/Ablations `1510` · Stress `295` · Smoke `67`

---

## 1. Abstract

We present an exploratory empirical study of decentralized Ant Colony Optimization (ACO) variants—Ant System (AS), Ant Colony System (ACS), an explicitly documented MAX-MIN Ant System (MMAS) adaptation to CVRP, and calibrated Hybrid ACO with exact-delta local search (`2-opt`, inter-route `relocate`, `swap`, and `2-opt*`)—for the single-depot, homogeneous-fleet Capacitated Vehicle Routing Problem (CVRP). Accepted fleet solutions are independently validated for customer coverage, capacity, fleet policy, and TSPLIB `EUC_2D` / `EXPLICIT` cost. The study separates fixed-iteration from equal wall-clock comparisons on CVRPLIB instances and synthetic/adversarial fixtures. Hybrid frequently lowers measured route costs relative to the included constructive and unaugmented ACO baselines; ties and differences by instance and regime remain visible in the tables. Three instances tune the selected profile; eight named evaluation instances are disjoint from that tuning set. Other reported rows, including tuning instance `P-n16-k8`, are descriptive rather than held-out evidence. This study does not compare against industrial state-of-the-art solvers or establish general superiority.

---

## 2. Motivation & Problem Statement

Logistics fleets face the NP-hard CVRP: partitioning $n$ customers with demands $q_i$ into capacity-feasible closed tours anchored at a central depot $0$ to minimize total route cost. Greedy rules (Nearest Feasible Neighbor) suffer myopic packing traps, whereas exact MILP/DP methods become intractable beyond small $n$. ACO offers an anytime, constructive metaheuristic whose pheromone memory $\tau_{ij}$ reinforces promising edge transitions across iterations.

---

## 3. Related Work & Primary Foundations

1. **Ant System (AS):** Dorigo, Maniezzo & Colorni (1996, *IEEE Trans. SMC-B* 26(1):29–41) established distributed stochastic edge sampling and iteration-wide pheromone reinforcement.
2. **Ant Colony System (ACS):** Dorigo & Gambardella (1997, *IEEE Trans. Evol. Comput.* 1(1):53–66) introduced the $q_0$ pseudo-random proportional rule, online local trail decay ($\xi$), and best-tour global updates.
3. **MAX-MIN Ant System (MMAS):** Stützle & Hoos (2000, *Future Gener. Comput. Syst.* 16(8):889–914) introduced bounded trail clamping $[\tau_{\min}, \tau_{\max}]$, best-only global reinforcement, and stagnation re-initialization.
4. **VRP Ant & 2-opt* Inter-Route Exchange:** Bullnheimer, Hartl & Strauss (1999, *Annals of OR* 89:319–328); Potvin & Rousseau (1995, *Informs J. Comput.* 7(1):52–60).
5. **Savings Baseline & Set X Benchmarks:** Clarke & Wright (1964, *Operations Research* 12(4):568–581); Uchoa et al. (2017, *EJOR* 257(3):845–858).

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
- **Matched Regimes:** Fixed-iteration comparisons (`60` iters for $n \le 31$, `25` iters for $n \in [71, 100]$, `ants=16`, `20` paired seeds small/medium, `10` paired seeds large) are separated strictly from equal wall-clock budget comparisons (executed single-core sequentially for uncontended timing fairness).
- **Held-Out Calibration Manifest (`artifacts/benchmarks/calibration_manifest.json`):** Tuning set `['P-n16-k8', 'synthetic-clustered-24', 'synthetic-radial-20']` selected `mmas_star_b3.5_r0.15_k4` (`{'aco_variant': 'mmas', 'alpha': 1.0, 'beta': 3.5, 'rho': 0.15, 'q0': 0.0, 'xi': 0.1, 'local_search': '2opt_relocate_swap_star', 'ls_top_k': 4}`, SHA-256 prefix `8adda85d6e0f`), The named held-out evaluation set is `['E-n13-k4', 'B-n31-k5', 'A-n32-k5', 'F-n72-k4', 'M-n101-k10', 'X-n101-k25', 'X-n200-k36', 'ORTEC-n242-k12']`. Disjointness applies to that set; the broader tables also report tuning and demonstration instances. The manifest records profile selection, not an external preregistration.
- **Study Interpretation:** Results concern these instances, seeds, implementations, and compute budgets. Equal iteration counts do not equalize work when Hybrid adds local search. No HGS-CVRP, PyVRP, or other industrial solver baseline was executed in this study; literature references and published BKS values are not a direct competitive benchmark.

---

## 6. Results — Baselines & Fixed-Iteration Multi-Seed Benchmarks

| Instance | Regime | Algorithm | Seeds | BKS | Median Cost | IQR | Min Cost | Median Gap % | Feasible % | Median Time (ms) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `tiny-6` | `baseline` | `clarke_wright` | 1 | 59 | 59.0 | 0.0 | 59.0 | 0.00% | 100% | 0.4 |
| `tiny-6` | `baseline` | `exact_dp` | 1 | 59 | 59.0 | 0.0 | 59.0 | 0.00% | 100% | 0.6 |
| `tiny-6` | `baseline` | `nearest_neighbor` | 1 | 59 | 77.0 | 0.0 | 77.0 | 30.51% | 100% | 0.6 |
| `tiny-6` | `fixed_iterations` | `acs` | 20 | 59 | 59.0 | 0.0 | 59.0 | 0.00% | 100% | 513.6 |
| `tiny-6` | `fixed_iterations` | `as` | 20 | 59 | 59.0 | 0.0 | 59.0 | 0.00% | 100% | 509.1 |
| `tiny-6` | `fixed_iterations` | `hybrid_aco` | 20 | 59 | 59.0 | 0.0 | 59.0 | 0.00% | 100% | 675.1 |
| `tiny-6` | `fixed_iterations` | `mmas` | 20 | 59 | 59.0 | 0.0 | 59.0 | 0.00% | 100% | 493.9 |
| `E-n13-k4` | `baseline` | `clarke_wright` | 1 | 247 | 275.0 | 0.0 | 275.0 | 11.34% | 100% | 0.2 |
| `E-n13-k4` | `baseline` | `nearest_neighbor` | 1 | 247 | 380.0 | 0.0 | 380.0 | 53.85% | 100% | 0.3 |
| `E-n13-k4` | `fixed_iterations` | `acs` | 20 | 247 | 279.5 | 3.0 | 276.0 | 13.16% | 100% | 851.4 |
| `E-n13-k4` | `fixed_iterations` | `as` | 20 | 247 | 275.0 | 6.2 | 251.0 | 11.34% | 100% | 900.0 |
| `E-n13-k4` | `fixed_iterations` | `hybrid_aco` | 20 | 247 | 247.0 | 0.0 | 247.0 | 0.00% | 100% | 1198.2 |
| `E-n13-k4` | `fixed_iterations` | `mmas` | 20 | 247 | 258.0 | 16.2 | 247.0 | 4.45% | 100% | 804.1 |
| `P-n16-k8` | `baseline` | `clarke_wright` | 1 | 450 | 482.0 | 0.0 | 482.0 | 7.11% | 100% | 0.9 |
| `P-n16-k8` | `baseline` | `nearest_neighbor` | 1 | 450 | 497.0 | 0.0 | 497.0 | 10.44% | 100% | 0.5 |
| `P-n16-k8` | `fixed_iterations` | `acs` | 20 | 450 | 450.0 | 0.0 | 450.0 | 0.00% | 100% | 1127.3 |
| `P-n16-k8` | `fixed_iterations` | `as` | 20 | 450 | 450.0 | 0.0 | 450.0 | 0.00% | 100% | 1114.9 |
| `P-n16-k8` | `fixed_iterations` | `hybrid_aco` | 20 | 450 | 450.0 | 0.0 | 450.0 | 0.00% | 100% | 1595.4 |
| `P-n16-k8` | `fixed_iterations` | `mmas` | 20 | 450 | 450.0 | 0.0 | 450.0 | 0.00% | 100% | 1133.3 |
| `synthetic-city-18` | `baseline` | `clarke_wright` | 1 | — | 378.0 | 0.0 | 378.0 | — | 100% | 0.4 |
| `synthetic-city-18` | `baseline` | `nearest_neighbor` | 1 | — | 458.0 | 0.0 | 458.0 | — | 100% | 0.4 |
| `synthetic-city-18` | `fixed_iterations` | `acs` | 20 | — | 374.0 | 15.5 | 364.0 | — | 100% | 1782.5 |
| `synthetic-city-18` | `fixed_iterations` | `as` | 20 | — | 373.5 | 12.5 | 364.0 | — | 100% | 1525.9 |
| `synthetic-city-18` | `fixed_iterations` | `hybrid_aco` | 20 | — | 364.0 | 0.0 | 364.0 | — | 100% | 2284.1 |
| `synthetic-city-18` | `fixed_iterations` | `mmas` | 20 | — | 364.0 | 9.8 | 364.0 | — | 100% | 1655.1 |
| `B-n31-k5` | `baseline` | `clarke_wright` | 1 | 672 | 677.0 | 0.0 | 677.0 | 0.74% | 100% | 1.1 |
| `B-n31-k5` | `baseline` | `nearest_neighbor` | 1 | 672 | 887.0 | 0.0 | 887.0 | 31.99% | 100% | 1.1 |
| `B-n31-k5` | `fixed_iterations` | `acs` | 20 | 672 | 732.5 | 15.5 | 714.0 | 9.00% | 100% | 2995.6 |
| `B-n31-k5` | `fixed_iterations` | `as` | 20 | 672 | 719.5 | 5.5 | 715.0 | 7.07% | 100% | 2934.4 |
| `B-n31-k5` | `fixed_iterations` | `hybrid_aco` | 20 | 672 | 672.0 | 0.0 | 672.0 | 0.00% | 100% | 4896.0 |
| `B-n31-k5` | `fixed_iterations` | `mmas` | 20 | 672 | 724.0 | 5.8 | 715.0 | 7.74% | 100% | 2932.1 |
| `A-n32-k5` | `baseline` | `clarke_wright` | 1 | 784 | 842.0 | 0.0 | 842.0 | 7.40% | 100% | 1.0 |
| `A-n32-k5` | `baseline` | `nearest_neighbor` | 1 | 784 | 1145.0 | 0.0 | 1145.0 | 46.05% | 100% | 0.8 |
| `A-n32-k5` | `fixed_iterations` | `acs` | 20 | 784 | 962.5 | 59.8 | 835.0 | 22.77% | 100% | 2745.3 |
| `A-n32-k5` | `fixed_iterations` | `as` | 20 | 784 | 887.0 | 57.0 | 846.0 | 13.14% | 100% | 2797.8 |
| `A-n32-k5` | `fixed_iterations` | `hybrid_aco` | 20 | 784 | 784.0 | 0.0 | 784.0 | 0.00% | 100% | 4295.6 |
| `A-n32-k5` | `fixed_iterations` | `mmas` | 20 | 784 | 849.5 | 18.0 | 831.0 | 8.35% | 100% | 2667.0 |
| `F-n72-k4` | `baseline` | `clarke_wright` | 1 | 237 | 254.0 | 0.0 | 254.0 | 7.17% | 100% | 7.6 |
| `F-n72-k4` | `baseline` | `nearest_neighbor` | 1 | 237 | 413.0 | 0.0 | 413.0 | 74.26% | 100% | 3.7 |
| `F-n72-k4` | `fixed_iterations` | `acs` | 10 | 237 | 326.5 | 16.5 | 306.0 | 37.76% | 100% | 3599.5 |
| `F-n72-k4` | `fixed_iterations` | `as` | 10 | 237 | 344.0 | 15.5 | 322.0 | 45.15% | 100% | 2972.3 |
| `F-n72-k4` | `fixed_iterations` | `hybrid_aco` | 10 | 237 | 244.5 | 2.5 | 240.0 | 3.16% | 100% | 7272.3 |
| `F-n72-k4` | `fixed_iterations` | `mmas` | 10 | 237 | 359.5 | 11.5 | 331.0 | 51.69% | 100% | 3230.6 |
| `M-n101-k10` | `baseline` | `clarke_wright` | 1 | 820 | 835.0 | 0.0 | 835.0 | 1.83% | 100% | 11.0 |
| `M-n101-k10` | `baseline` | `nearest_neighbor` | 1 | 820 | 1299.0 | 0.0 | 1299.0 | 58.41% | 100% | 6.9 |
| `M-n101-k10` | `fixed_iterations` | `acs` | 10 | 820 | 1057.5 | 37.5 | 983.0 | 28.96% | 100% | 8176.2 |
| `M-n101-k10` | `fixed_iterations` | `as` | 10 | 820 | 1027.5 | 40.5 | 973.0 | 25.30% | 100% | 7117.1 |
| `M-n101-k10` | `fixed_iterations` | `hybrid_aco` | 10 | 820 | 822.0 | 1.8 | 820.0 | 0.24% | 100% | 16713.4 |
| `M-n101-k10` | `fixed_iterations` | `mmas` | 10 | 820 | 1073.5 | 43.5 | 1032.0 | 30.91% | 100% | 7471.3 |
| `X-n101-k25` | `baseline` | `clarke_wright` | 1 | 27591 | 28986.0 | 0.0 | 28986.0 | 5.06% | 100% | 9.6 |
| `X-n101-k25` | `baseline` | `nearest_neighbor` | 1 | 27591 | 41944.0 | 0.0 | 41944.0 | 52.02% | 100% | 6.3 |
| `X-n101-k25` | `fixed_iterations` | `acs` | 10 | 27591 | 35506.0 | 850.5 | 34337.0 | 28.69% | 100% | 6245.3 |
| `X-n101-k25` | `fixed_iterations` | `as` | 10 | 27591 | 35689.5 | 810.0 | 34079.0 | 29.35% | 100% | 6557.0 |
| `X-n101-k25` | `fixed_iterations` | `hybrid_aco` | 10 | 27591 | 28602.0 | 203.2 | 28344.0 | 3.66% | 100% | 18143.4 |
| `X-n101-k25` | `fixed_iterations` | `mmas` | 10 | 27591 | 36419.5 | 839.5 | 35666.0 | 32.00% | 100% | 6705.9 |
| `X-n200-k36` | `baseline` | `clarke_wright` | 1 | 58578 | 61167.0 | 0.0 | 61167.0 | 4.42% | 100% | 38.0 |
| `X-n200-k36` | `baseline` | `nearest_neighbor` | 1 | 58578 | 69192.0 | 0.0 | 69192.0 | 18.12% | 100% | 29.0 |
| `ORTEC-n242-k12` | `baseline` | `clarke_wright` | 1 | 123750 | 131394.0 | 0.0 | 131394.0 | 6.18% | 100% | 33.8 |
| `ORTEC-n242-k12` | `baseline` | `nearest_neighbor` | 1 | 123750 | 146126.0 | 0.0 | 146126.0 | 18.08% | 100% | 15.7 |

![Convergence Curves](../artifacts/benchmarks/figures/fig1_convergence_iqr.png)
![BKS Gap Boxplots](../artifacts/benchmarks/figures/fig2_bks_gap_boxplot.png)

---

## 7. Equal Wall-Clock Budget & Scaling Probes

Statistics below aggregate independently validated feasible incumbents, including those available when a time budget ends. An incumbent is distinct from completing the planned iteration count; solver termination labels and feasibility are separate fields in the source summary. The current tables describe the summary identified above, rather than the superseded historical audit corpus.

| Instance | Budget / Regime | Algorithm | Runs | Valid Incumbents (Completed) | BKS | Median Cost | IQR | Median Gap % | Median Eval Count |
|---|---|---|---:|---|---:|---:|---:|---:|---:|
| `B-n31-k5` | `budget_0.8s_15seeds` | `acs` | 15 | 15/15 (15 completed) | 672 | 772.0 | 43.5 | 14.88% | 132 |
| `B-n31-k5` | `budget_0.8s_15seeds` | `as` | 15 | 15/15 (15 completed) | 672 | 727.0 | 15.0 | 8.18% | 239 |
| `B-n31-k5` | `budget_0.8s_15seeds` | `hybrid_aco` | 15 | 15/15 (15 completed) | 672 | 673.0 | 3.0 | 0.15% | 1793 |
| `B-n31-k5` | `budget_0.8s_15seeds` | `mmas` | 15 | 15/15 (15 completed) | 672 | 740.0 | 9.5 | 10.12% | 215 |
| `A-n32-k5` | `budget_0.8s_15seeds` | `acs` | 15 | 15/15 (15 completed) | 784 | 1031.0 | 57.0 | 31.51% | 160 |
| `A-n32-k5` | `budget_0.8s_15seeds` | `as` | 15 | 15/15 (15 completed) | 784 | 920.0 | 93.0 | 17.35% | 431 |
| `A-n32-k5` | `budget_0.8s_15seeds` | `hybrid_aco` | 15 | 15/15 (15 completed) | 784 | 785.0 | 1.0 | 0.13% | 1412 |
| `A-n32-k5` | `budget_0.8s_15seeds` | `mmas` | 15 | 15/15 (15 completed) | 784 | 1037.0 | 47.0 | 32.27% | 140 |
| `F-n72-k4` | `budget_1.5s_10seeds` | `acs` | 10 | 10/10 (10 completed) | 237 | 338.0 | 14.5 | 42.62% | 95 |
| `F-n72-k4` | `budget_1.5s_10seeds` | `as` | 10 | 10/10 (10 completed) | 237 | 362.5 | 17.8 | 52.95% | 92 |
| `F-n72-k4` | `budget_1.5s_10seeds` | `hybrid_aco` | 10 | 10/10 (10 completed) | 237 | 248.0 | 2.2 | 4.64% | 5879 |
| `F-n72-k4` | `budget_1.5s_10seeds` | `mmas` | 10 | 10/10 (10 completed) | 237 | 361.5 | 12.5 | 52.53% | 392 |
| `M-n101-k10` | `budget_1.8s_10seeds` | `acs` | 10 | 10/10 (10 completed) | 820 | 1088.5 | 37.5 | 32.74% | 72 |
| `M-n101-k10` | `budget_1.8s_10seeds` | `as` | 10 | 10/10 (10 completed) | 820 | 1105.0 | 32.2 | 34.76% | 70 |
| `M-n101-k10` | `budget_1.8s_10seeds` | `hybrid_aco` | 10 | 10/10 (10 completed) | 820 | 840.5 | 24.8 | 2.50% | 2441 |
| `M-n101-k10` | `budget_1.8s_10seeds` | `mmas` | 10 | 10/10 (10 completed) | 820 | 1231.0 | 32.2 | 50.12% | 85 |
| `X-n101-k25` | `budget_1.8s_10seeds` | `acs` | 10 | 10/10 (10 completed) | 27591 | 36503.0 | 698.8 | 32.30% | 81 |
| `X-n101-k25` | `budget_1.8s_10seeds` | `as` | 10 | 10/10 (10 completed) | 27591 | 37008.0 | 460.5 | 34.13% | 82 |
| `X-n101-k25` | `budget_1.8s_10seeds` | `hybrid_aco` | 10 | 10/10 (10 completed) | 27591 | 29219.0 | 387.5 | 5.90% | 1860 |
| `X-n101-k25` | `budget_1.8s_10seeds` | `mmas` | 10 | 10/10 (10 completed) | 27591 | 38433.5 | 368.2 | 39.30% | 83 |
| `X-n200-k36` | `scaling_probe_3seeds_4.0s` | `acs` | 3 | 3/3 (3 completed) | 58578 | 66346.0 | 237.5 | 13.26% | 70 |
| `X-n200-k36` | `scaling_probe_3seeds_4.0s` | `as` | 3 | 3/3 (3 completed) | 58578 | 66272.0 | 289.0 | 13.13% | 77 |
| `X-n200-k36` | `scaling_probe_3seeds_4.0s` | `hybrid_aco` | 3 | 3/3 (3 completed) | 58578 | 60760.0 | 76.5 | 3.72% | 1965 |
| `X-n200-k36` | `scaling_probe_3seeds_4.0s` | `mmas` | 3 | 3/3 (3 completed) | 58578 | 68148.0 | 588.0 | 16.34% | 68 |
| `ORTEC-n242-k12` | `scaling_probe_3seeds_4.0s` | `acs` | 3 | 3/3 (3 completed) | 123750 | 146268.0 | 983.0 | 18.20% | 68 |
| `ORTEC-n242-k12` | `scaling_probe_3seeds_4.0s` | `as` | 3 | 3/3 (3 completed) | 123750 | 162629.0 | 2048.5 | 31.42% | 62 |
| `ORTEC-n242-k12` | `scaling_probe_3seeds_4.0s` | `hybrid_aco` | 3 | 3/3 (3 completed) | 123750 | 136422.0 | 2025.0 | 10.24% | 3009 |
| `ORTEC-n242-k12` | `scaling_probe_3seeds_4.0s` | `mmas` | 3 | 3/3 (3 completed) | 123750 | 229112.0 | 2497.0 | 85.14% | 70 |

![Pareto Frontier](../artifacts/benchmarks/figures/fig3_pareto_time_quality.png)
![Scaling](../artifacts/benchmarks/figures/fig6_scaling_and_stress.png)

---

## 8. Paired Nonparametric Statistical Tests (Wilcoxon Signed-Rank + Holm-Bonferroni)

Tests pair matching seeds with valid incumbents and use two-sided Wilcoxon signed-rank comparisons. Holm correction is applied across the complete family of `51` comparisons below. The signed rank-biserial effect is `(W+ - W-) / (W+ + W-)` for differences `cost_A - cost_B`; positive values favor B. These are exploratory within-study comparisons, not a claim about arbitrary problem distributions.

| Regime | Instance | Algo A | Algo B | Paired Seeds | Median A | Median B | Effect $r$ (B beats A) | $p_{\text{raw}}$ | $p_{\text{Holm}}$ | Sig. ($\alpha=0.05$) |
|---|---|---|---|---:|---:|---:|---:|---:|---:|:---:|
| `fixed_iterations` | `A-n32-k5` | `as` | `acs` | 20 | 887.0 | 962.5 | -0.800 | 0.00085 | 0.02892 | Yes |
| `fixed_iterations` | `B-n31-k5` | `as` | `acs` | 20 | 719.5 | 732.5 | -0.919 | 0.00031 | 0.01226 | Yes |
| `fixed_iterations` | `E-n13-k4` | `as` | `acs` | 20 | 275.0 | 279.5 | -0.991 | 0.00010 | 0.00419 | Yes |
| `fixed_iterations` | `F-n72-k4` | `as` | `acs` | 10 | 344.0 | 326.5 | 0.673 | 0.06445 | 0.83789 | No |
| `fixed_iterations` | `M-n101-k10` | `as` | `acs` | 10 | 1027.5 | 1057.5 | -0.491 | 0.19336 | 1.00000 | No |
| `fixed_iterations` | `P-n16-k8` | `as` | `acs` | 20 | 450.0 | 450.0 | 0.000 | 1.00000 | 1.00000 | No |
| `fixed_iterations` | `X-n101-k25` | `as` | `acs` | 10 | 35689.5 | 35506.0 | 0.164 | 0.69531 | 1.00000 | No |
| `fixed_iterations` | `synthetic-city-18` | `as` | `acs` | 20 | 373.5 | 374.0 | -0.386 | 0.13034 | 1.00000 | No |
| `fixed_iterations` | `tiny-6` | `as` | `acs` | 20 | 59.0 | 59.0 | 0.000 | 1.00000 | 1.00000 | No |
| `fixed_iterations` | `A-n32-k5` | `acs` | `mmas` | 20 | 962.5 | 849.5 | 0.943 | 0.00022 | 0.00894 | Yes |
| `fixed_iterations` | `B-n31-k5` | `acs` | `mmas` | 20 | 732.5 | 724.0 | 0.776 | 0.00232 | 0.06445 | No |
| `fixed_iterations` | `E-n13-k4` | `acs` | `mmas` | 20 | 279.5 | 258.0 | 1.000 | 0.00009 | 0.00401 | Yes |
| `fixed_iterations` | `F-n72-k4` | `acs` | `mmas` | 10 | 326.5 | 359.5 | -1.000 | 0.00195 | 0.06445 | No |
| `fixed_iterations` | `M-n101-k10` | `acs` | `mmas` | 10 | 1057.5 | 1073.5 | -0.600 | 0.10547 | 1.00000 | No |
| `fixed_iterations` | `P-n16-k8` | `acs` | `mmas` | 20 | 450.0 | 450.0 | 0.000 | 1.00000 | 1.00000 | No |
| `fixed_iterations` | `X-n101-k25` | `acs` | `mmas` | 10 | 35506.0 | 36419.5 | -0.964 | 0.00391 | 0.06445 | No |
| `fixed_iterations` | `synthetic-city-18` | `acs` | `mmas` | 20 | 374.0 | 364.0 | 0.804 | 0.00356 | 0.06445 | No |
| `fixed_iterations` | `tiny-6` | `acs` | `mmas` | 20 | 59.0 | 59.0 | 0.000 | 1.00000 | 1.00000 | No |
| `fixed_iterations` | `A-n32-k5` | `acs` | `hybrid_aco` | 20 | 962.5 | 784.0 | 1.000 | 0.00000 | 0.00010 | Yes |
| `fixed_iterations` | `B-n31-k5` | `acs` | `hybrid_aco` | 20 | 732.5 | 672.0 | 1.000 | 0.00009 | 0.00401 | Yes |
| `fixed_iterations` | `E-n13-k4` | `acs` | `hybrid_aco` | 20 | 279.5 | 247.0 | 1.000 | 0.00007 | 0.00349 | Yes |
| `fixed_iterations` | `F-n72-k4` | `acs` | `hybrid_aco` | 10 | 326.5 | 244.5 | 1.000 | 0.00195 | 0.06445 | No |
| `fixed_iterations` | `M-n101-k10` | `acs` | `hybrid_aco` | 10 | 1057.5 | 822.0 | 1.000 | 0.00195 | 0.06445 | No |
| `fixed_iterations` | `P-n16-k8` | `acs` | `hybrid_aco` | 20 | 450.0 | 450.0 | 0.000 | 1.00000 | 1.00000 | No |
| `fixed_iterations` | `X-n101-k25` | `acs` | `hybrid_aco` | 10 | 35506.0 | 28602.0 | 1.000 | 0.00195 | 0.06445 | No |
| `fixed_iterations` | `synthetic-city-18` | `acs` | `hybrid_aco` | 20 | 374.0 | 364.0 | 1.000 | 0.00043 | 0.01631 | Yes |
| `fixed_iterations` | `tiny-6` | `acs` | `hybrid_aco` | 20 | 59.0 | 59.0 | 0.000 | 1.00000 | 1.00000 | No |
| `fixed_iterations` | `A-n32-k5` | `mmas` | `hybrid_aco` | 20 | 849.5 | 784.0 | 1.000 | 0.00009 | 0.00401 | Yes |
| `fixed_iterations` | `B-n31-k5` | `mmas` | `hybrid_aco` | 20 | 724.0 | 672.0 | 1.000 | 0.00009 | 0.00401 | Yes |
| `fixed_iterations` | `E-n13-k4` | `mmas` | `hybrid_aco` | 20 | 258.0 | 247.0 | 1.000 | 0.00029 | 0.01158 | Yes |
| `fixed_iterations` | `F-n72-k4` | `mmas` | `hybrid_aco` | 10 | 359.5 | 244.5 | 1.000 | 0.00195 | 0.06445 | No |
| `fixed_iterations` | `M-n101-k10` | `mmas` | `hybrid_aco` | 10 | 1073.5 | 822.0 | 1.000 | 0.00195 | 0.06445 | No |
| `fixed_iterations` | `P-n16-k8` | `mmas` | `hybrid_aco` | 20 | 450.0 | 450.0 | 0.000 | 1.00000 | 1.00000 | No |
| `fixed_iterations` | `X-n101-k25` | `mmas` | `hybrid_aco` | 10 | 36419.5 | 28602.0 | 1.000 | 0.00195 | 0.06445 | No |
| `fixed_iterations` | `synthetic-city-18` | `mmas` | `hybrid_aco` | 20 | 364.0 | 364.0 | 1.000 | 0.00711 | 0.09953 | No |
| `fixed_iterations` | `tiny-6` | `mmas` | `hybrid_aco` | 20 | 59.0 | 59.0 | 0.000 | 1.00000 | 1.00000 | No |
| `equal_wall_clock` | `A-n32-k5` | `as` | `hybrid_aco` | 15 | 920.0 | 785.0 | 1.000 | 0.00006 | 0.00305 | Yes |
| `equal_wall_clock` | `B-n31-k5` | `as` | `hybrid_aco` | 15 | 727.0 | 673.0 | 1.000 | 0.00065 | 0.02393 | Yes |
| `equal_wall_clock` | `F-n72-k4` | `as` | `hybrid_aco` | 10 | 362.5 | 248.0 | 1.000 | 0.00195 | 0.06445 | No |
| `equal_wall_clock` | `M-n101-k10` | `as` | `hybrid_aco` | 10 | 1105.0 | 840.5 | 1.000 | 0.00195 | 0.06445 | No |
| `equal_wall_clock` | `X-n101-k25` | `as` | `hybrid_aco` | 10 | 37008.0 | 29219.0 | 1.000 | 0.00195 | 0.06445 | No |
| `equal_wall_clock` | `A-n32-k5` | `acs` | `hybrid_aco` | 15 | 1031.0 | 785.0 | 1.000 | 0.00006 | 0.00305 | Yes |
| `equal_wall_clock` | `B-n31-k5` | `acs` | `hybrid_aco` | 15 | 772.0 | 673.0 | 1.000 | 0.00065 | 0.02393 | Yes |
| `equal_wall_clock` | `F-n72-k4` | `acs` | `hybrid_aco` | 10 | 338.0 | 248.0 | 1.000 | 0.00195 | 0.06445 | No |
| `equal_wall_clock` | `M-n101-k10` | `acs` | `hybrid_aco` | 10 | 1088.5 | 840.5 | 1.000 | 0.00195 | 0.06445 | No |
| `equal_wall_clock` | `X-n101-k25` | `acs` | `hybrid_aco` | 10 | 36503.0 | 29219.0 | 1.000 | 0.00195 | 0.06445 | No |
| `equal_wall_clock` | `A-n32-k5` | `mmas` | `hybrid_aco` | 15 | 1037.0 | 785.0 | 1.000 | 0.00006 | 0.00305 | Yes |
| `equal_wall_clock` | `B-n31-k5` | `mmas` | `hybrid_aco` | 15 | 740.0 | 673.0 | 1.000 | 0.00065 | 0.02393 | Yes |
| `equal_wall_clock` | `F-n72-k4` | `mmas` | `hybrid_aco` | 10 | 361.5 | 248.0 | 1.000 | 0.00195 | 0.06445 | No |
| `equal_wall_clock` | `M-n101-k10` | `mmas` | `hybrid_aco` | 10 | 1231.0 | 840.5 | 1.000 | 0.00195 | 0.06445 | No |
| `equal_wall_clock` | `X-n101-k25` | `mmas` | `hybrid_aco` | 10 | 38433.5 | 29219.0 | 1.000 | 0.00195 | 0.06445 | No |

---

## 9. Mechanism & Sensitivity Ablations

Key ablation highlights on `A-n32-k5`, `B-n31-k5`, and `synthetic-city-18` (Note: in AS, `rho=0` disables global evaporation—raw legacy tag `as_frozen_trail_rho0`—so deposits accumulate monotonically; in ACS, `rho=0` disables global reinforcement while local `xi` decay remains active):

| Instance | Ablation Regime | Tag | Seeds | Median Cost | IQR | Median Gap % | Median ms |
|---|---|---|---:|---:|---:|---:|---:|
| `synthetic-city-18` | `colony_size_sweep` | `acs_ants=4` | 10 | 384.5 | 13.0 | — | 384.9 |
| `synthetic-city-18` | `colony_size_sweep` | `acs_ants=8` | 10 | 393.0 | 14.2 | — | 740.7 |
| `synthetic-city-18` | `colony_size_sweep` | `acs_ants=16` | 10 | 374.0 | 18.8 | — | 1457.9 |
| `synthetic-city-18` | `colony_size_sweep` | `acs_ants=32` | 10 | 380.5 | 17.2 | — | 2902.0 |
| `synthetic-city-18` | `colony_size_sweep` | `hybrid_aco_ants=4` | 10 | 364.0 | 0.0 | — | 491.5 |
| `synthetic-city-18` | `colony_size_sweep` | `hybrid_aco_ants=8` | 10 | 364.0 | 0.0 | — | 1040.1 |
| `synthetic-city-18` | `colony_size_sweep` | `hybrid_aco_ants=16` | 10 | 364.0 | 0.0 | — | 2214.1 |
| `synthetic-city-18` | `colony_size_sweep` | `hybrid_aco_ants=32` | 10 | 364.0 | 0.0 | — | 4825.2 |
| `synthetic-city-18` | `evaporation_sweep` | `acs_rho=0.0` | 10 | 393.0 | 9.2 | — | 1497.5 |
| `synthetic-city-18` | `evaporation_sweep` | `acs_rho=0.05` | 10 | 375.5 | 14.8 | — | 1484.7 |
| `synthetic-city-18` | `evaporation_sweep` | `acs_rho=0.1` | 10 | 374.0 | 18.8 | — | 1531.7 |
| `synthetic-city-18` | `evaporation_sweep` | `acs_rho=0.25` | 10 | 371.0 | 12.2 | — | 1464.7 |
| `synthetic-city-18` | `evaporation_sweep` | `acs_rho=0.5` | 10 | 369.0 | 6.2 | — | 1479.8 |
| `synthetic-city-18` | `evaporation_sweep` | `as_rho=0.0` | 10 | 375.0 | 5.8 | — | 1284.7 |
| `synthetic-city-18` | `evaporation_sweep` | `as_rho=0.05` | 10 | 373.0 | 10.2 | — | 1368.9 |
| `synthetic-city-18` | `evaporation_sweep` | `as_rho=0.1` | 10 | 377.0 | 5.2 | — | 1487.9 |
| `synthetic-city-18` | `evaporation_sweep` | `as_rho=0.25` | 10 | 374.5 | 5.0 | — | 1540.4 |
| `synthetic-city-18` | `evaporation_sweep` | `as_rho=0.5` | 10 | 379.0 | 5.5 | — | 1476.2 |
| `synthetic-city-18` | `mechanism_ablation` | `canonical_acs` | 10 | 374.0 | 18.8 | — | 3122.6 |
| `synthetic-city-18` | `mechanism_ablation` | `uniform_a0_b0` | 10 | 524.0 | 21.5 | — | 3287.5 |
| `synthetic-city-18` | `mechanism_ablation` | `heuristic_only_a0_b2.5` | 10 | 395.5 | 13.2 | — | 3314.9 |
| `synthetic-city-18` | `mechanism_ablation` | `as_frozen_trail_rho0` | 10 | 375.0 | 5.8 | — | 2931.0 |
| `synthetic-city-18` | `mechanism_ablation` | `canonical_as` | 10 | 377.0 | 5.2 | — | 3039.6 |
| `synthetic-city-18` | `mechanism_ablation` | `hybrid_2opt` | 10 | 364.0 | 0.0 | — | 3791.9 |
| `synthetic-city-18` | `mechanism_ablation` | `hybrid_2opt_relocate_swap` | 10 | 364.0 | 0.0 | — | 3910.1 |
| `synthetic-city-18` | `mechanism_ablation` | `hybrid_2opt_relocate_swap_star` | 10 | 364.0 | 0.0 | — | 4170.1 |
| `synthetic-city-18` | `mechanism_ablation` | `canonical_mmas` | 10 | 365.5 | 7.5 | — | 2885.2 |
| `B-n31-k5` | `candidate_list_sweep` | `acs_cl=5` | 10 | 767.0 | 11.8 | 14.14% | 2346.7 |
| `B-n31-k5` | `candidate_list_sweep` | `acs_cl=10` | 10 | 767.5 | 13.2 | 14.21% | 2675.0 |
| `B-n31-k5` | `candidate_list_sweep` | `acs_cl=20` | 10 | 770.0 | 11.8 | 14.58% | 2994.0 |
| `B-n31-k5` | `candidate_list_sweep` | `acs_cl=full` | 10 | 735.0 | 11.0 | 9.38% | 3032.9 |
| `B-n31-k5` | `candidate_list_sweep` | `hybrid_aco_cl=5` | 10 | 672.0 | 0.0 | 0.00% | 7396.3 |
| `B-n31-k5` | `candidate_list_sweep` | `hybrid_aco_cl=10` | 10 | 672.0 | 0.0 | 0.00% | 5473.7 |
| `B-n31-k5` | `candidate_list_sweep` | `hybrid_aco_cl=20` | 10 | 672.0 | 0.0 | 0.00% | 6682.7 |
| `B-n31-k5` | `candidate_list_sweep` | `hybrid_aco_cl=full` | 10 | 672.0 | 0.0 | 0.00% | 6236.9 |
| `B-n31-k5` | `colony_size_sweep` | `acs_ants=4` | 10 | 758.5 | 14.8 | 12.87% | 677.5 |
| `B-n31-k5` | `colony_size_sweep` | `acs_ants=8` | 10 | 743.5 | 34.5 | 10.64% | 1288.8 |
| `B-n31-k5` | `colony_size_sweep` | `acs_ants=16` | 10 | 735.0 | 11.0 | 9.38% | 2518.2 |
| `B-n31-k5` | `colony_size_sweep` | `acs_ants=32` | 10 | 734.5 | 14.5 | 9.30% | 5092.5 |
| `B-n31-k5` | `colony_size_sweep` | `hybrid_aco_ants=4` | 10 | 672.0 | 0.0 | 0.00% | 1270.4 |
| `B-n31-k5` | `colony_size_sweep` | `hybrid_aco_ants=8` | 10 | 672.0 | 0.0 | 0.00% | 2523.3 |
| `B-n31-k5` | `colony_size_sweep` | `hybrid_aco_ants=16` | 10 | 672.0 | 0.0 | 0.00% | 4674.2 |
| `B-n31-k5` | `colony_size_sweep` | `hybrid_aco_ants=32` | 10 | 672.0 | 0.0 | 0.00% | 9163.5 |
| `B-n31-k5` | `evaporation_sweep` | `acs_rho=0.0` | 10 | 739.0 | 4.8 | 9.97% | 2609.4 |
| `B-n31-k5` | `evaporation_sweep` | `acs_rho=0.05` | 10 | 733.0 | 21.0 | 9.08% | 2498.0 |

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

## 11. Exploratory Research Questions (H1–H4)

- **H1 (Pheromone Feedback):** The ablation matrix compares unguided `uniform_a0_b0`, heuristic-only construction, and learned-trail variants. Interpretation depends on the instance and controls; a favorable ACO row alone does not isolate a causal pheromone contribution from heuristic weighting or local search.
- **H2 (Local Search under Equal Time Budget):** Hybrid validated-incumbent results across the recorded wall-clock budgets are: `B-n31-k5` 0.15% (15/15 valid), `A-n32-k5` 0.13% (15/15 valid), `F-n72-k4` 4.64% (10/10 valid), `M-n101-k10` 2.50% (10/10 valid), `X-n101-k25` 5.90% (10/10 valid), `X-n200-k36` 3.72% (3/3 valid), `ORTEC-n242-k12` 10.24% (3/3 valid). Comparisons against each unaugmented algorithm, including nonsignificant results, appear in Section 8; scaling probes are descriptive and have too few seeds for those tests.
- **H3 (Parameter Sensitivity):** Figure 5 displays parameter sweeps. The separate calibration manifest records selection on `{P-n16-k8, synthetic-clustered-24, synthetic-radial-20}` and names the disjoint eight-instance evaluation set. Results on tuning instances are not held-out validation.
- **H4 (Scaling & Packing Traps):** `stress-packing-trap` and `stress-impossible-demand` terminate cleanly without loops (`proven_infeasible` / `no_feasible_found`), while greedy NFN fails `stress-greedy-trap` where exact DP/ACO succeed.

---

## 12. Limitations, Future Work & Conclusion

1. **No Optimality Certificate:** Stochastic ACO/MMAS variants provide anytime feasible solutions without dual lower bounds outside tiny $n \le 12$ exact DP/MILP instances.
2. **Benchmark Coverage:** This exploratory study includes constructive baselines and the implemented ACO variants. HGS-CVRP and other industrial solvers were not run, so neither quality nor speed superiority over them is established. Pure-Python throughput and instance-specific local-search work limit the scope of timing conclusions.
3. **Future Extensions:** Scoped extensions (VRPTW time windows, asymmetric costs, heterogeneous fleets) require separate schemas, objectives, and validators.

---

## 13. Reproduction Commands

```bash
python -m experiments.calibrate
python -m experiments.run_smoke
python -m experiments.run_standard
python -m experiments.run_sensitivity_and_ablations
python -m experiments.run_stress
python -m experiments.analyze
python -m experiments.generate_report
```
