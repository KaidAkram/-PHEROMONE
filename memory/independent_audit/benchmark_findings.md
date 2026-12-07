# Independent benchmark and statistics audit evidence

Recomputation command: `python memory/independent_audit/benchmark_recompute.py`, observed exit code **0**.
The script reads original source/artifacts and writes only under `memory/independent_audit/`.

## Arithmetic and artifact parity

- Raw CSV/JSONL rows: standard **671**, sensitivity/ablation **1450**, stress **295**, smoke **67**; total **2483**, all distinct run IDs. Every raw CSV field matches its JSONL partner after representation normalization.
- There are **2203** distinct configurations across suites, **120** repeated-configuration groups and **280** extra executions of already represented configurations. Repeated executions have distinct run IDs; this does not invalidate the executed-run total but the total is not a count of independent distinct scientific conditions.
- All **322** summary rows (**71 standard, 91 ablation, 108 sensitivity, 52 stress**) and **8320** compared fields exactly match independent aggregation of the saved rows. All saved scalar BKS-gap and baseline-improvement fields recompute without error.
- All **18** stored Wilcoxon test statistics, p-values, Holm adjustments, and significance flags match recomputation with SciPy. On A-n32-k5 ACS vs Hybrid, raw p = **1.9073486328125e-06**, unrounded Holm p = **3.4332275390625e-05**; summary stores **0.000034**, five-decimal prose/table stores **0.00003**. These are different display precisions, not a changed result.
- `summary.json` SHA-256: `26aa829260631205e106d20b057eb93ccd894510a0e890c4eb3b5e7d2537fa3e`.
- `web/src/data/benchmark_summary.json` SHA-256: `6004773230a1e2dc50379189ac8a92805130d85de5f8900841c27b1f0ee3776a`. Parsed JSON is equal; files are not byte-identical.
- Saved raw rows contain scalar costs/validation booleans and history, not every final route or immutable source snapshot. These checks prove arithmetic consistency, not independent route revalidation or complete reexecution of all 2483 solves.

## HIGH: H2 failure narrative contradicts its raw data

`experiments/common.py:153` defines feasible solely as `result.status == "feasible"`; `experiments/analyze.py:157` then removes every other status from cost/gap summaries. A local-search deadline sets the same flag used for cancellation in `solver/aco.py:689-690`, even when valid incumbent solutions already exist, and the final branch beginning at `solver/aco.py:901` returns `cancelled`.

There are **66** Hybrid equal-time/scaling runs. All **66** records have `validation_valid=True`, a numeric incumbent, positive `feasible_constructions`, and a time to first feasible below the stated budget. **60** have terminal status `cancelled`, **6** have status `feasible`. None has `no_feasible_found`. "Valid incumbent" in the following table means the saved record reports valid; the raw rows omit route sequences, so those old routes cannot all be independently revalidated from the rows alone.

| Instance | Budget seconds | Runs | Status feasible / cancelled | Valid incumbents | Median cost across valid incumbents | Median TTFF ms | Max TTFF ms | Completed-iteration counts |
|---|---:|---:|---|---:|---:|---:|---:|---|
| B-n31-k5 | 0.8 | 15 | 4 / 11 | 15 | 672 | 9.5195 | 20.9836 | 3–8 |
| A-n32-k5 | 0.8 | 15 | 1 / 14 | 15 | 796 | 11.0627 | 21.8280 | 3–5 |
| F-n72-k4 | 1.5 | 10 | 1 / 9 | 10 | 263.5 | 60.8899 | 105.1074 | 1–2 |
| M-n101-k10 | 1.8 | 10 | 0 / 10 | 10 | 856 | 102.5471 | 291.8305 | 5 runs at 0; 5 runs at 1 |
| X-n101-k25 | 1.8 | 10 | 0 / 10 | 10 | 29908.5 | 167.3426 | 254.0219 | all 0 |
| X-n200-k36 | 4.0 | 3 | 0 / 3 | 3 | 61657 | 599.0847 | 1242.8045 | all 0 |
| ORTEC-n242-k12 | 4.0 | 3 | 0 / 3 | 3 | 135754 | 476.6342 | 555.9166 | all 0 |

The documented 0% solution-feasibility result is false. The A/F reported cost medians 831/285 are selected from **one** status-feasible seed each and omit 14/9 valid incumbents. `docs/report.md:293`, README:129, presentation:151, CASE_STUDY:100–103, old AUDIT:44, and research/presenter text repeat the incorrect interpretation. `deadline_raw_evidence.json` contains all underlying rows including run IDs and exact timings.

If the 60 valid cancelled incumbents are included, all 10 equal-time paired AS/ACS-vs-Hybrid comparisons have positive rank effect 1 and Holm-adjusted p < .05 across the expanded 28-test family. This is a diagnostic reanalysis of existing rounded scalar records, not a claim that every incumbent was returned at an exactly identical hard deadline; measured total runtimes overrun budgets slightly. Full values are in `wilcoxon_valid_incumbents.json`.

## MEDIUM: Effect size labeled as ranks uses sign counts

`experiments/analyze.py:234-238` computes a rank-sum denominator but does not use it. The stored `rank_effect_b_beats_a` is (wins - losses)/nonzero pairs, not rank-biserial correlation. Examples (AS→ACS): A-n32 stored **-0.5**, actual signed-rank-biserial **-0.8**; B-n31 **-0.8** vs **-0.919048**; E-n13 **-0.9** vs **-0.990476**; M-n101 **-0.4** vs **-0.654545**; X-n101 **0.4** vs **0.309091**; City18 **-0.2** vs **-0.385714**. Hybrid headline comparisons all have same-sign nonzero differences, so their effect 1 and seven significant wins survive.

## MEDIUM: rho=0 ablation misidentified

`experiments/run_sensitivity_and_ablations.py:79` calls AS with rho=0 `as_frozen_trail_rho0`; AS still adds feasible-ant deposits in `solver/aco.py:765-775`. It is cumulative memory without evaporation, not a no-learning/frozen-trail control. `experiments/analyze.py:409` and `experiments/generate_report.py:163` propagate the false claim into a figure and report. ACS with rho=0 and initially uniform tau does remain uniform under its local update, a different special case.

## MEDIUM: Runtime claim and benchmark baseline qualification

The report abstract (`docs/report.md:12`; generator line 52) says near-optimal medium results occur within sub-second runtimes without tying the claim to a specific budget/statistic. Saved fixed-iteration Hybrid medians on B-n31 and A-n32 are **10657.5753 ms** and **15214.8427 ms**. Corrected equal-budget incumbents do include B672/A796 under nominal0.8s, so the broad phrase is underqualified rather than categorically disproven. Fixed-iteration timings were executed with ten workers (`run_standard.py:112`), so they measure wall-clock contention as well as work, and are not uncontended single-core speed measurements. The 4-second scaling probes have only three seeds; they cannot establish a fitted superlinear scaling law.

Primary Uchoa source distinguishes rounded/fixed-route ABEFMP benchmark conventions from unrestricted Set X. All selected fixed-iteration final ACO route counts happen to match historical K, so those final solutions are valid under that count. Two deterministic reference rows exceed it: P-n16-k8 CW has **9** routes at **482** (K=8), F-n72-k4 CW has **5** routes at **254** (K=4). They are feasible under the project's explicit unrestricted objective, but their advertised comparability to historical fixed-K optimums needs qualification. No unrestricted-optimum equivalence proof is saved.

## LOW: Provenance and stale documentation

- All raw environment records have `git_revision: null` and omit source/config/data file hashes or an immutable source snapshot. Current source can be hashed now but cannot establish which exact revision produced old raw data.
- The tuning set includes B-n31-k5; the ablation evaluation set also includes B-n31-k5 (`run_sensitivity_and_ablations.py:23-24`). The explicitly held-out A/F/M/X set remains distinct. Do not describe every evaluated instance as held out. No tuning-selection step or frozen-default manifest is implemented.
- `docs/CASE_STUDY.md:92` describes nine `.vrp/.sol` pairs, although X-n200 has no `.sol`; eight pairs plus one standalone `.vrp` are present.
- `generate_report.py` emits only `abl_summary[:45]`, omitting all A-n32 ablation rows from its report table while making claims about them; the full JSON and research accordion do contain them.
- `analyze.py:542-543` marks status complete when nonempty standard and ablation files exist; it does not verify expected run coverage. This is a weak completion gate, not evidence that the present count is wrong.
- Figure 3 aggregates different instances and mixes contended fixed-iteration timings with uncontended equal-time timings, and does not calculate a Pareto frontier. Figure 6 plots only fixed iterations (varying from 60 to 12–15 across sizes), despite the research label saying scaling probe and equal-time tradeoffs. Charts do not support the more specific labels.

## Primary-source checks (2026-12-04)

1. Dorigo's author bibliography verifies AS 1996 (26(1),29–41) and ACS 1997 (1(1),53–66): https://iridia.ulb.ac.be/~mdorigo/ACO/publications.html . IEEE DOI page was CAPTCHA-blocked; publication metadata corroborated by author listing.
2. Author-hosted overview by Dorigo/Di Caro/Gambardella gives ACS initial tau0 = 1/(n L_nn), not 1/L_nn, and the online local/global distinctions: https://iridia.ulb.ac.be/~mdorigo/Published_papers/All_Dorigo_papers/DorDicGam1999al.pdf (PDF text lines 1200–1207). Thus the code's nL initialization is consistent with this canonical convention; theory.md's ACS-specific 1/L statement is the source of drift.
3. Uchoa et al. author preprint: https://optimization-online.org/wp-content/uploads/2014/10/4597.pdf . Pages 2–4 describe historical ABEFMP fixed-route and rounding conventions; pages 14–16 define Set X filename k via exact bin packing and leave routes unrestricted. The table lists X101 cost27591 and26 routes. E-n13 origin is Dantzig & Ramser1959 (not simply Christofides/Eilon), and BKS247/A784/B672/F237/M820/P450 agree with local manifest.
4. CVRPLIB direct page opens failed in web tool, but indexed primary result https://galgos.inf.puc-rio.br/cvrplib/ shows X-n200-k36 UB58578, opt yes. The indexed instance list also corroborates A-n32-k5 UB784, opt yes: https://galgos.inf.puc-rio.br/cvrplib/index.php/en/instances?view=vrp . Treat this as indexed verification, not successful live retrieval.
5. Hartl author bibliography corroborates Bullnheimer/Hartl/Strauss1999 Annals89,319–328: https://homepage.univie.ac.at/richard.hartl/publications/ . A later direct Springer publisher URL opened successfully and states the same volume/pages: https://link.springer.com/article/10.1023/A:1018940026670 . The initial DOI resolver open failed; this was resolved using the publisher article URL.
6. INFORMS publisher page for Clarke/Wright1964 is accessible: https://pubsonline.informs.org/doi/abs/10.1287/opre.12.4.568 .
