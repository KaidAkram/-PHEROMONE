# PHEROMONE ? Eighteen-chapter defense guide

**Research Team / Presenters:** Akram KAID · Nouar Mohamed Elhafnaoui · Mihi Badis

This guide describes the current interactive presenter. It replaces the earlier eight-shot chapter mapping. The original script and independent audit are preserved under `memory/design/baseline/` and `memory/independent_audit/`.

Planned chapter allocations total **22:40** for the full lecture and **6:16** for the condensed cut. These are suggested speaker budgets, not measured talk durations. The presenter starts paused and chapters advance explicitly.

## Operating the deck

Open `/present?chapter=1`. `M` opens the eighteen-chapter index; `T` toggles the theory pane; `V` switches 2D/3D; Space or K plays/pauses; PageUp/PageDown or brackets select chapters; arrows scrub two seconds; R replays; N shows notes; F requests fullscreen; H hides controls; ? opens help. Shortcuts ignore inputs, focused buttons/links, modifier combinations and open dialogs. Escape closes dialogs. `?mode=capture` is preserved during chapter changes.

The city is original illustrative geometry. Routes, costs, masks, recorded choices and trail fields come from saved computation. The probability sandbox distinguishes recorded values from counterfactual recomputation.

## Chapter map

| Chapter | Topic | Full budget | Condensed budget |
|---|---|---:|---:|
| 01 | The Distribution Depot | 65 s | 18 s |
| 02 | Greedy Chaos vs. Combinatorics | 70 s | 20 s |
| 03 | Biological Stigmergy (Metaphor) | 65 s | 18 s |
| 04 | Capacity Masking & Set F_i | 85 s | 25 s |
| 05 | Transition Rule p_ij(alpha, beta) | 85 s | 22 s |
| 06 | TSPLIB EUC_2D & Exact Metrics | 65 s | 18 s |
| 07 | Canonical Ant System (AS) | 75 s | 20 s |
| 08 | Canonical ACS: q0 & Online Local Decay | 80 s | 22 s |
| 09 | Exact DP & SciPy HiGHS MILP Proof | 75 s | 20 s |
| 10 | Constructive Order & Trail Entropy | 70 s | 20 s |
| 11 | Intra-Route 2-opt Geometry | 75 s | 20 s |
| 12 | Inter-Route Relocate & Swap | 80 s | 22 s |
| 13 | Lamarckian Hybrid ACO & Complexity | 80 s | 22 s |
| 14 | Multi-Seed CVRPLIB Benchmarks | 85 s | 25 s |
| 15 | Wilcoxon Holm-Bonferroni Significance | 80 s | 22 s |
| 16 | Mechanism Ablations & Sensitivity | 75 s | 22 s |
| 17 | Equal Wall-Clock & Packing Traps | 80 s | 22 s |
| 18 | Validator Guarantees & Open Lab | 70 s | 18 s |

## Speaker notes and visual cues

### 01 ? The Distribution Depot

Open `/present?chapter=1`. Trace: `city_nn_baseline`. Teaching pane: **Formal CVRP Integer Set-Partitioning Model**.

18 Customers. Capacity Q = 40. How do decentralized agents partition a fleet?

Introduce the single-depot homogeneous-fleet CVRP on synthetic-city-18. Clarify that obsidian wireframe buildings frame spatial scale while optimization costs derive strictly from graph distances.

Qualification: State Space: Omega((n-1)! / 2^m) partitions x permutations

### 02 ? Greedy Chaos vs. Combinatorics

Open `/present?chapter=2`. Trace: `city_nn_baseline`. Teaching pane: **Why TSP Intuition Breaks on CVRP**.

Nearest Feasible Neighbor locks in crossing legs: Cost 458 across 4 routes.

Highlight how myopic greedy proximity picks heavy nearby customers first, stranding distant pockets into costly return detours. Contrast TSP vs NP-complete bin-packing + routing.

Qualification: NFN Time: O(n^2) deterministic, unbounded optimality gap (+30% to +74% observed)

### 03 ? Biological Stigmergy (Metaphor)

Open `/present?chapter=3`. Trace: `tiny_as_teaching`. Teaching pane: **From Ethology to Distributed Optimization**.

Positive feedback amplifies shorter paths before chemical trails evaporate.

State the scientific boundary explicitly: this double-bridge animation is a conceptual metaphor. Artificial ants in our solver are constructive algorithms walking a cost matrix and writing tau[i,j].

Qualification: Memory Footprint: O(n^2) shared symmetric pheromone matrix

### 04 ? Capacity Masking & Set F_i

Open `/present?chapter=4`. Trace: `tiny_as_teaching`. Teaching pane: **Hard Feasibility Manifold & Depot Fallback**.

A real decision, precisely replayed: customer 3 is too heavy; customer 4 is already visited.

Inspect recorded tiny-6 seq 7: current customer 2, residual capacity 7. Customer 3 exceeds capacity and customer 4 is already visited. PCG64 draw 0.43345346966435216 chooses customer 1, whose recorded probability is 51.43%.

Qualification: Step Mask Check: O(n) per construction step (O(n^2) per full tour)

### 05 ? Transition Rule p_ij(alpha, beta)

Open `/present?chapter=5`. Trace: `tiny_as_teaching`. Teaching pane: **Normalized Log-Linear Transition Kernel**.

Balancing learned memory tau_ij^alpha against distance visibility eta_ij^beta.

Use the Interactive Sandbox on the right to vary alpha and beta live over tiny-6 candidate values tau and eta: observe how beta=0 reduces to blind random memory while high beta collapses toward greedy nearest neighbor.

Qualification: Scans unvisited nodes, then scores the eligible candidate subset; fallback can use the full feasible set

### 06 ? TSPLIB EUC_2D & Exact Metrics

Open `/present?chapter=6`. Trace: `en13_hybrid_aco`. Teaching pane: **Exact Metric Equivalence Contract**.

Why floor(hypot + 0.5) beats round(): 1-unit tie drift invalidates BKS claims.

Test coordinates like (0,0) -> (0,2.5) in the metric sandbox: Python round(2.5) produces 2 (round-half-to-even), whereas TSPLIB standard int(floor(2.5 + 0.5)) produces 3. Exact agreement guarantees honest CVRPLIB BKS comparison.

Qualification: Precomputed O(n^2) float64/int distance matrix & cached eta_matrix

### 07 ? Canonical Ant System (AS)

Open `/present?chapter=7`. Trace: `tiny_as_teaching`. Teaching pane: **Dorigo (1996) Global Colony Reinforcement**.

AS deposits C / L_a symmetrically across all feasible colony tours.

Show tiny-6 Iteration 1 exact pheromone delta table: first uniform evaporation reduces every tau by (1 - rho), then every feasible ant deposits Q_const / L_a symmetrically across undirected edges {i,j}.

Qualification: Iteration Update: O(n^2) evaporation + O(m * n) sparse trail deposit

### 08 ? Canonical ACS: q0 & Online Local Decay

Open `/present?chapter=8`. Trace: `en13_hybrid_aco`. Teaching pane: **Pseudo-Random Rule & Two-Level Memory**.

ACS fixes alpha=1, adds q0 greedy exploitation, local xi erosion, and best-only update.

Contrast Dorigo & Gambardella (1997) ACS with AS: as each ant steps along (i,j), local decay pulls tau back toward tau0 so subsequent ants in the same colony explore alternative branches.

Qualification: Online update: O(1) symmetric matrix write per construction edge step

### 09 ? Exact DP & SciPy HiGHS MILP Proof

Open `/present?chapter=9`. Trace: `tiny_as_teaching`. Teaching pane: **Held-Karp Subset Partitioning vs. 3-Index MILP**.

Independent subset-DP & HiGHS 3-index MILP cross-verify global opt = 59 on tiny-6.

Prove that we know our stochastic metaheuristics against exact ground truth: for tiny n <= 12, Held-Karp subset DP and 3-index MTZ/flow MILP run inside SciPy HiGHS and match identically.

Qualification: DP Time: O(3^n) submasks â€” exact proof certificate for small verification fixtures

### 10 ? Constructive Order & Trail Entropy

Open `/present?chapter=10`. Trace: `city_cw_baseline`. Teaching pane: **Colony Diversity & Shannon Trail Entropy**.

Clarke-Wright Savings (378) vs. Pure Constructive ACS (374) & Entropy H_norm.

Compare Clarke-Wright savings merging heuristic (378) against pure constructive AS/ACS on City-18. Point out why pure construction stalls slightly shy of optimal partitions without local search rearrangement.

Qualification: Clarke-Wright: O(n^2 log n) deterministic Â· Solid baseline (1.8% to 11.3% BKS gap)

### 11 ? Intra-Route 2-opt Geometry

Open `/present?chapter=11`. Trace: `city_hybrid_aco`. Teaching pane: **Exact O(1) Incremental 2-opt Delta**.

Reversing route segment (i..j) uncrosses Euclidean chords in O(1) delta time.

Show how swapping two non-adjacent edges (a,b) and (c,d) for (a,c) and (b,d) removes crossings strictly inside each vehicle route without altering cumulative truck load.

Qualification: Single Intra-Route 2-opt Sweep: O(sum L_r^2) <= O(n^2) with exact delta checks

### 12 ? Inter-Route Relocate & Swap

Open `/present?chapter=12`. Trace: `city_hybrid_aco`. Teaching pane: **Capacity-Guarded Inter-Route Operators**.

Breaking route walls cuts A-n32-k5 gap from 16.26% (2-opt only) down to 0.13%.

Reveal the crucial mechanism ablation: intra-route 2-opt cannot fix wrong truck assignments! Relocate moves customer u from route r1 into route r2 if load(r2) + q_u <= Q; swap exchanges u <-> v across routes.

Qualification: Inter-Route Sweep: O(n^2) cross-route pairs bounded per pass by time/pass guard

### 13 ? Lamarckian Hybrid ACO & Complexity

Open `/present?chapter=13`. Trace: `city_hybrid_aco`. Teaching pane: **Lamarckian Search Geometry & Honest Big-O**.

City-18 converges from 458 to validated cost 364 across 4 routes (-20.52%).

Explain why ACO + local search works synergistically: stochastic construction jumps between discrete partition basins, while 2-opt+relocate+swap projects each sample onto its basin minimum so tau learns basin structure cleanly.

Qualification: Full unvisited scans plus repeated local-search sweeps: measure the actual matched wall-clock cost

### 14 ? Multi-Seed CVRPLIB Benchmarks

Open `/present?chapter=14`. Trace: `en13_hybrid_aco`. Teaching pane: **Fixed-Iteration Empirical Protocol (CVRPLIB)**.

Fixed-iter Hybrid reaches 0.00% gap up to B-n31-k5 and 0.13% on A-n32-k5.

Walk through the fixed-iteration CVRPLIB benchmark suite: tiny-6 (59), E-n13-k4 (247), P-n16-k8 (450), and B-n31-k5 (672) all hit 0.00% median BKS gap across 20 paired seeds; A-n32-k5 hits 785.0 (0.13%); M-n101-k10 reaches 3.48%.

Qualification: Held-Out Generalization: 0.00% to 5.24% median BKS gap under fixed iterations

### 15 ? Wilcoxon Holm-Bonferroni Significance

Open `/present?chapter=15`. Trace: `an32_hybrid_aco`. Teaching pane: **Nonparametric Paired Hypothesis Validation**.

Hybrid ACO beats ACS significantly (p_holm < 0.05, effect 1.000) across all 7 non-tied maps.

Inspect the paired Wilcoxon signed-rank test suite with Holm-Bonferroni family-wise correction: on every non-saturated benchmark (E-n13, City-18, B-n31, A-n32, F-n72, M-n101, X-n101), Hybrid dominates ACS on 100% of paired seeds.

Qualification: Statistical Power: 7/7 non-saturated benchmarks significant at alpha = 0.05

### 16 ? Mechanism Ablations & Sensitivity

Open `/present?chapter=16`. Trace: `an32_hybrid_aco`. Teaching pane: **Complementary Ablation Decomposition (H1 & H3)**.

A-n32-k5 ladder: uniform 1638.5 -> heuristic 1008.5 -> ACS 950.0 -> Hybrid 785.0.

Break down our mechanism ablation matrix cleanly on A-n32-k5 (BKS 784): disabling both tau and eta yields 108.99% gap (1638.5); heuristic-only sits at 28.64%; canonical AS/ACS hit 11.86%/21.17%; full Hybrid hits 0.13%.

Qualification: Ablation Suite: 1,450 controlled runs isolation-testing alpha, rho, ants, cl & LS

### 17 ? Equal Wall-Clock & Packing Traps

Open `/present?chapter=17`. Trace: `an32_acs`. Teaching pane: **Anytime Quality, Termination & Feasibility (H2 & H4)**.

A deadline is a termination reason. It does not erase a feasible incumbent.

Explain the audit finding: the original summary counted status=feasible, excluding valid cancelled incumbents. At 1.8 seconds M-n101 and X-n101 retain median incumbent costs 856 and 29908.5. Completed iteration counts can be zero while valid routes already exist. End-to-end timing includes additional final work.

Qualification: Protocol boundary: fixed iterations and equal wall-clock answer different questions

### 18 ? Validator Guarantees & Open Lab

Open `/present?chapter=18`. Trace: `city_hybrid_aco`. Teaching pane: **Five Deterministic Validator Axioms**.

45 passing tests. Baseline audit preserved. A laboratory you can inspect.

Separate evidence from guarantees: the baseline audit uncovered parser, schema mutability, finite-check, timeout-classification, and statistical defects (`memory/independent_audit/INDEPENDENT_AUDIT.md`), which were then fixed and guarded by 45 passing pytest cases (`artifacts/verification/AUDIT.md`). Reproduction, honest limitations, and inspectable traces remain the standard. Open the Lab to inspect a run.

Qualification: Evidence is inspectable; passing tests are bounded checks, not universal guarantees

## Three-minute fallback route

1. **0:00?0:30 ? Chapter 1:** define single-depot symmetric CVRP, total fleet distance, exact coverage and capacity. Decorative buildings are not a road network.
2. **0:30?1:10 ? Chapters 4?5:** show real tiny-6 sequence 7 at customer 2, remaining capacity 7. Node 4 is already visited. Recorded probabilities for 1/5/6 are 51.43%/35.71%/12.86%; customer 3 is capacity-masked.
3. **1:10?1:40 ? Chapters 7?9:** separate AS from ACS and identify the independent DP/HiGHS optimum 59. A heuristic is not an optimality proof.
4. **1:40?2:15 ? Chapters 13?15:** explain capacity-preserving local search; A-n32 fixed-iteration median 785 versus BKS 784, with seven significant Hybrid-versus-ACS comparisons.
5. **2:15?2:45 ? Chapter 17:** show the corrected equal-budget table. All 66 saved Hybrid budget records contain validated incumbent flags; 60 terminate cancelled. The old 0%-feasible/no-feasible narrative was false.
6. **2:45?3:00 ? Chapter 18:** state CVRP/ACO scope, the preserved baseline audit (`memory/independent_audit/INDEPENDENT_AUDIT.md`), and the post-audit recovery verified across 45 pytest cases and Chromium E2E (`artifacts/verification/AUDIT.md`). Use the offline traces if the backend is unavailable.

## Scientific qualifications for the defense

- The 2,483 figure counts saved executions, including infeasible and cancelled outcomes; it does not mean 2,483 independent configurations or newly revalidated route certificates.
- Fixed-iteration runtime was measured during parallel worker execution; compare it carefully with sequential time-budget trials. The largest fixed-iteration fixtures use fewer iterations.
- Termination status, valid incumbent availability and end-to-end deadline compliance are distinct observations. Both `web/src/data/budget_incumbents.json` and regenerated `artifacts/benchmarks/summary.json` / `docs/report.md` report the corrected valid-incumbent H2 aggregation over preserved raw JSONL records (`66/66` Hybrid budget trials hold `validation_valid=True`).
- Old raw benchmark rows do not store full routes. Fresh seed-0 deadline trials independently validated incumbents; this does not revalidate every historical route.
- Small-instance exact proofs do not establish heuristic optimality or large-instance scaling laws. No industrial operational or fuel/CO2 claim is made.
- Baseline parser, mutability, finite-check, HTTP 422, deadline-status, and rank-biserial findings were recorded in `memory/independent_audit/INDEPENDENT_AUDIT.md` (retained unmodified for provenance) and repaired in subsequent commits verified in `artifacts/verification/AUDIT.md` and `docs/STATUS.md`.

## Q&A prompts

Explain why fixed-fleet packing can fail even when total demand fits; why ACS fixes alpha=1; how local search checks capacity and exact distance deltas; why the current entropy is a global upper-triangle trail statistic; how PCG64 child streams are seeded; what Holm correction does and does not establish; and why accepting an incumbent is different from normally completing a run.

## Reference and implementation credits

The website structure follows the user-selected https://tubaozkan.com/ as an editorial/interaction reference. Only accessible page text was inspected; outbound browser capture was blocked. No external assets or code were copied. Original scientific sources and dataset caveats are linked in `memory/independent_audit/primary_source_crosswalk.md`.
