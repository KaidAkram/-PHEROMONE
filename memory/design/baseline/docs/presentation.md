# PHEROMONE — Presentation Script, Stage Cues & Oral Defense Q&A

**Project:** PHEROMONE — Emergent Intelligence for Vehicle Routing  
**Tagline:** *Order emerges from chaos.*  
**Scope:** Single-depot, homogeneous-fleet Capacitated Vehicle Routing Problem (CVRP) solved via canonical Ant System (AS), Ant Colony System (ACS), and Hybrid ACO + Local Search (`2-opt`, `relocate`, `swap`), validated independently and compared against baselines and exact tiny-instance oracles.  
**Default Format:** 18-Chapter Interactive Theory & Proof Deck (`22m Full Lecture` / `6m Condensed Cut`).

## Presenter Controls Quick Reference (`/present`)

| Control / Key | Action | Notes |
|---|---|---|
| `1` – `9`, `0` | Jump directly to Chapter 1–10 | Or click `[04 / 18]` matrix drawer (`M`) for Chapters 1–18 |
| `PageUp` / `PageDown` / `[` / `]` | Previous / Next Chapter (`01..18`) | Syncs WebGL camera rig, Theory Drawer & trace step |
| `Space` / `K` | Play / Pause current timeline | Pauses visual replay only; does not cancel a background API solve |
| `T` | Toggle Theory & Interactive Sandbox Drawer | Switch between `Equations`, `Interactive` calculators & `Code` |
| `V` | Toggle `2D | 3D` Spatial Mode | Switch seamlessly between procedural WebGL city & 2D SVG map |
| `Left` / `Right` | Scrub chapter clock (-/+ 2s) | Scrubs constructive ant steps cleanly |
| `R` | Replay active chapter from `t=0` | Rewinds deterministic trace state |
| `F` / `H` / `N` / `?` | Fullscreen / Hide HUD / Notes / Help | Keyboard-first defense controls |

### 18-Chapter Syllabus Map

1. **01** · Act I: *The Distribution Depot* (`synthetic-city-18`) — Formal set-partitioning CVRP model
2. **02** · Act I: *Greedy Chaos vs. Combinatorics* — NFN (`458`) vs TSP & bin-packing hardness
3. **03** · Act II: *Biological Stigmergy (Metaphor)* — Illustrative fork vs matrix $\tau_{ij}$
4. **04** · Act II: *Capacity Masking & Set $F_i$* — Frozen `tiny-6` `seq=7` (`#3` masked $q=8 > 7$)
5. **05** · Act II: *Transition Rule $p_{ij}(\alpha, \beta)$* — Live interactive $\alpha/\beta$ probability sandbox
6. **06** · Act II: *TSPLIB `EUC_2D` Contract* — Interactive `floor(hypot+0.5)` vs bankers `round()` probe
7. **07** · Act II: *Canonical Ant System (AS)* — Evaporation $(1-\rho)$ & multi-ant deposit $C/L_a$
8. **08** · Act II: *Canonical ACS ($q_0$ & $\xi$)* — Pseudo-random rule, local erosion & best-only deposit
9. **09** · Act II: *Exact DP & HiGHS MILP Proof* — `tiny-6` global opt `59` vs heuristics
10. **10** · Act III: *Constructive Order & Entropy $H_{\text{norm}}$* — Clarke-Wright (`378`) & pure ACS (`374`)
11. **11** · Act III: *Intra-Route `2-opt` Geometry* — $O(1)$ delta crossing removal
12. **12** · Act III: *Inter-Route `Relocate` & `Swap`* — Breaking route walls (`A-n32-k5`: `16.26%` $\to$ `0.13%`)
13. **13** · Act III: *Lamarckian Hybrid ACO & Complexity* — $O(I m (n k + p_{\text{LS}} n^2))$ & `City-18` `364`
14. **14** · Act IV: *Multi-Seed CVRPLIB Benchmarks* — `0.00%–5.24%` fixed-iteration gaps across 9 maps
15. **15** · Act IV: *Holm-Bonferroni Wilcoxon Tests* — 7/7 non-saturated wins ($p_{\text{Holm}} = 0.00003$ on `A-n32-k5`)
16. **16** · Act IV: *Mechanism Ablations & Sensitivity* — `1638.5` uniform $\to$ `785.0` Hybrid ladder
17. **17** · Act IV: *Equal Wall-Clock (`H2`) & Packing Traps* — Honest `1.8s` timeout at $n \ge 100$ vs `AS`/`ACS`
18. **18** · Act V: *Validator Axioms, Scope Limits & Live `/lab`* — 5 deterministic checks & interactive lab

---

## Part 1: Full 13-Minute 5-Act Talk Script (~140 wpm Pacing)

### Summary Timing Table

| Act | Duration | Cumulative | Routes / Chapters | Core Focus |
|---|---|---|---|---|
| **Act I** | 2:00 (~280 words) | 0:00 – 2:00 | `/present?chapter=1`, `chapter=2` | Real-world CVRP motivation, TSP vs CVRP, combinatorial explosion |
| **Act II** | 3:00 (~420 words) | 2:00 – 5:00 | `/present?chapter=3`, `4`, `5` | Stigmergy metaphor vs algorithm, `p_ij` capacity masking, AS vs ACS math |
| **Act III** | 4:00 (~560 words) | 5:00 – 9:00 | `/lab` | Live (or recorded) ACO Lab walkthrough: config, trace inspection, validation |
| **Act IV** | 3:00 (~420 words) | 9:00 – 12:00 | `/present?chapter=6`, `chapter=7` | Split-screen convergence, multi-seed evidence, ablations, negative results |
| **Act V** | 1:00 (~140 words) | 12:00 – 13:00 | `/present?chapter=8` | Honest limitations, scope boundaries, reproducible takeaways |

---

### Act I — The Problem & Real-World Motivation (0:00 – 2:00)

**[SCREEN CUE 0:00 — `/present?chapter=1` | `shot_01_city_wakes`]**  
*Visual: Fullscreen obsidian miniature city (`#080C12`) wakes. Central electric-blue depot beacon pulses at node `0`. Amber customer pins illuminate proportionally to demand `q_i`. Vehicles sit stationary at the depot.*

> "Every morning, a single distribution depot faces a silent geometric puzzle. Here we have one central hub, a fleet of identical vehicles—each carrying at most capacity $Q$—and dozens of customers, each requiring an exact delivery demand $q_i$.  
>
> Our task is the single-depot, homogeneous-fleet **Capacitated Vehicle Routing Problem**, or **CVRP**. Every customer must be visited exactly once, every route must start and end at the depot, no route's cumulative demand may exceed $Q$, and our objective is strict: minimize total Euclidean or matrix-defined travel cost across the entire fleet."

**[SCREEN CUE 0:50 — `/present?chapter=2` | `shot_02_problem_overhead`]**  
*Visual: Camera climbs overhead (`elevated_overhead_tilt`). Amber piecewise-linear routes from a real validated Nearest Feasible Neighbor baseline draw across the city, revealing crossing arcs and wasted depot returns. Side-by-side TSP vs CVRP miniature panel toggles on.*

> "At first glance, CVRP looks like the Traveling Salesman Problem with extra trucks. That intuition is misleading. In TSP, you optimize one Hamiltonian cycle. In CVRP, capacity $Q$ couples **partitioning** and **sequencing** simultaneously. Sending a truck to one nearby heavy customer can strand three lighter customers on a long, expensive detour back to the depot.  
>
> Look at this validated Nearest Feasible Neighbor baseline—computed by our solver on `synthetic-city-18` with cost `458` across `4` routes (`city18_nn_baseline.json`). It satisfies every constraint, yet greedy myopia locks in crossing arcs. Exact methods—like dynamic programming over subsets or Mixed-Integer Linear Programming—prove optimality on tiny instances, but because CVRP generalizes TSP, exact search explodes factorially as $n$ grows. We need a principled metaheuristic."

**[TRANSITION -> ACT II]**  
> "So how can simple decentralized decisions discover coordinated, capacity-respecting routes without brute-force search? Nature solved a closely related routing puzzle millions of years ago."

---

### Act II — Swarm Intelligence Theory & Equations (2:00 – 5:00)

**[SCREEN CUE 2:00 — `/present?chapter=3` | `shot_03_macro_ant_fork`]**  
*Visual: Macro camera tracks stylized dark-chitin ant explorers (`ExplorerAnt`) at a binary fork. Banner explicitly reads `ILLUSTRATIVE BIOLOGICAL METAPHOR — NOT SOLVER TELEMETRY`. Short branch brightens in pheromone mint (`#38E8B0`); long branch fades. Scene dissolves into abstract graph nodes.*

> "First, an explicit scientific boundary: this animation is an **illustrative metaphor**, not solver output. Biological ants coordinate via **stigmergy**—indirect communication through chemical trails left on the terrain. Shorter paths complete round-trips faster, accumulating higher trail density before evaporation erodes stale paths.  
>
> In PHEROMONE, artificial ants are **not** literal delivery trucks driving streets. Each artificial ant is a randomized constructive algorithm walking our graph to assemble one complete, feasible fleet solution."

**[SCREEN CUE 2:55 — `/present?chapter=4` | `shot_04_capacity_decision`]**  
*Visual: Camera freezes on an actual recorded solver junction from `teaching_demo.json`. Infeasible heavy customers dim to muted slate (`#4A5A6B`) with `q_j > Q_rem` badge. Live KaTeX equation overlays alongside normalized probability bars and recorded RNG draw.*

> "Let's freeze a single real solver decision from our trace ledger (`tiny6_as_teaching.json`, `seq = 7`). Suppose an ant currently sits at customer `2` with residual capacity $Q_{\text{rem}} = 7$. First, we build the feasible unvisited neighborhood $F_i$: any customer already served (such as node `4`), or whose demand $q_j > Q_{\text{rem}}$, is masked out with probability strictly zero. Notice on screen how node `3` ($q_3 = 8 > Q_{\text{rem}} = 7$) triggers `exceeds_capacity` and is masked cleanly.  
>
> Over the remaining feasible candidates $j \in F_i$, the transition probability balances learned memory $\tau_{ij}$ and greedy heuristic visibility $\eta_{ij} = 1 / \max(c_{ij}, \epsilon)$:
> $$p_{ij} = \frac{\tau_{ij}^{\alpha} \, \eta_{ij}^{\beta}}{\sum_{k \in F_i} \tau_{ik}^{\alpha} \, \eta_{ik}^{\beta}}$$
> Here $\alpha$ weights collective pheromone history while $\beta$ weights inverse distance. Once $F_i$ empties—or a capacity-feasible depot return avoids a packing dead-end—the truck closes its loop to node `0` and dispatches a fresh vehicle if permitted."

**[SCREEN CUE 4:05 — `/present?chapter=5` | `shot_05_pheromone_evaporation`]**  
*Visual: Sweeping oblique view. Pheromone mint tubes (`#38E8B0`) pulse separately from the vehicle route layer (`best_solution`), with before/after numeric trail matrices shown in HTML overlay.*

> "Crucially, we keep two algorithmic families mathematically distinct—never silently mixing equations. In canonical **Ant System (AS)**, after every ant finishes, all edges evaporate by $(1 - \rho)$, and every feasible ant deposits $\Delta\tau^a = C / L_a$ inversely proportional to total fleet distance $L_a$.  
>
> In **Ant Colony System (ACS)**, we introduce a greedy-exploration parameter $q_0$: with probability $q_0$ the ant picks $\arg\max_{j \in F_i} \tau_{ij}\eta_{ij}^{\beta}$ (fixing canonical $\alpha=1$), and otherwise samples probabilistically. ACS also applies **online local decay** $(1-\xi)\tau_{ij} + \xi\tau_0$ as edges are traversed to deter copycat lock-in, followed by **global reinforcement** only on best-tour edges. And when paired with capacity-preserving local search—intra-route `2-opt` and inter-route `relocate`/`swap`—pheromone reinforces basin optima rather than noisy unpolished tours."

**[TRANSITION -> ACT III]**  
> "Equations on slides are easy to trust blindly. Let's open the live interactive laboratory and verify every probability, capacity check, and route in real time."

---

### Act III — Interactive ACO Lab Walkthrough (5:00 – 9:00)

**[SCREEN CUE 5:00 — `/lab` | Live Solver + Inspector]**  
*Visual: Full interactive split layout: left control dock, central 3D city/graph viewport, right Route & Candidate Inspector, bottom convergence plot & trace scrubber.*

> "Welcome to `/lab`. Everything rendered here talks directly to our Python 3.13 solver kernel over FastAPI and Server-Sent Events—or, when offline, replays schema-validated JSON traces deterministically without pretending to compute live.  
>
> Let's select a compact teaching instance so we can inspect individual ant decisions: `tiny-6` (`tiny6_as_teaching.json`) with `6` customers and vehicle capacity $Q = 15$ (alongside `synthetic-city-18` with `18` customers, $Q = 40$). Notice the interface immediately displays the necessary lower bound $\lceil \sum q_i / Q \rceil$—while reminding us that a packing bound alone never guarantees feasibility."

**[SCREEN CUE 6:00 — `/lab` | Run Baseline then Hybrid ACO]**  
*Operator Action: Select `Clarke-Wright Savings`, click **Launch** (record baseline cost). Then select `Hybrid ACO (ACS + 2-opt/Relocate)`, set fixed seed `42`, click **Launch** and scrub the Event Timeline.*

> "First, let's establish a strong deterministic baseline on `synthetic-city-18` using Clarke-Wright Savings: cost `378` across `5` routes (`city18_cw_baseline.json`, improving cleanly over Nearest Neighbor's `458`). Now let's switch to **Hybrid ACO** with `q0 = 0.9`, `beta = 2.5`, `rho = 0.1`, seed `42`, which converges to validated cost `364` across `4` routes (`-20.52%` vs NFN, `city18_hybrid_aco.json`).  
>
> Watch two separate visual layers update as SSE events arrive: the glowing mint network shows the **pheromone matrix**, while the distinct colored solid and dashed lines track the **best validated fleet solution**. Look at the bottom convergence chart—best-so-far cost decreases monotonically while iteration-best and edge-entropy fluctuate as ants explore."

**[SCREEN CUE 7:20 — `/lab` | Scrub Decision & Inspect Validation]**  
*Operator Action: Pause playback, scrub to an early `candidates_scored` event, click an active customer pin, toggle "Show Rejected Candidates", then highlight the `validator.py` green verification badge.*

> "Let's pause replay—note that pausing replay stops visual playback without mutating solver state—and click this customer stop. The inspector exposes exact recorded values: $\tau_{ij}$, $\eta_{ij}$, normalized probability, and the actual recorded RNG draw that selected the edge. Next, look at the Route Inspector: each route lists ordered stops, exact TSPLIB `EUC_2D` integer segment lengths, delivered load, and utilization percentage.  
>
> Every single solution—baseline, AS, ACS, Hybrid, or exact oracle—must pass `validator.py`, our solver-independent auditor checking full customer coverage, depot endpoints, no internal depot shortcuts, and $Q$ / $K$ limits before any metric is shown or exported."

**[TRANSITION -> ACT IV]**  
> "One lucky seed on one small map proves nothing. To make scientific claims, we need controlled multi-seed experiments, equal compute budgets, and ablations."

---

### Act IV — Empirical Evidence, Ablations & Tradeoffs (9:00 – 12:00)

**[SCREEN CUE 9:00 — `/present?chapter=6` | `shot_06_fleet_convergence`]**  
*Visual: Split-screen comparison on identical coordinates and TSPLIB rounding: Baseline vs Hybrid ACO, displaying run IDs, validated costs, vehicle counts, and computed delta.*

> "Here in Act VI, both sides render on identical coordinates and exact TSPLIB `floor(sqrt(dx² + dy²) + 0.5)` integer rounding. On `A-n32-k5` (published CVRPLIB BKS `784`), Clarke-Wright produces `842` and Nearest Neighbor `1145`, whereas Hybrid ACO achieves a 20-seed median of `785.0` (min `784.0`, `0.13%` median gap to BKS, `-31.44%` vs NFN); on `B-n31-k5` (`672` BKS), Hybrid ACO reaches `672.0` (`0.00%` BKS gap across all 20 seeds)."

**[SCREEN CUE 9:55 — `/present?chapter=7` | `shot_07_evidence_comparison`]**  
*Visual: Multi-seed convergence curves (median + IQR bands), local-search ablation bars, and runtime-quality Pareto curves rendered directly from benchmark CSV/JSON artifacts.*

> "Let's examine the full empirical suite in Chapter 7—always reporting **median and interquartile range across independent paired seeds**, never cherry-picking a minimum seed, and strictly separating fixed-iteration runs from equal wall-clock runs:
>
> 1. **Exact Tiny-Instance Verification:** On `tiny-6` (`6` customers, $Q = 15$), both our subset-partitioning Dynamic Programming oracle (`exact_dp`) and SciPy HiGHS MILP independently prove global optimum `59` (vs NFN `77`), confirming all three ACO variants (`as`, `acs`, `hybrid_aco`) reach `0.00%` median gap (`IQR = 0.0` across 20 seeds).
> 2. **Standard CVRPLIB Suite:** Across `9` fixed-iteration benchmark instances (`20` paired seeds on small/medium up to $n = 31$, `10` paired seeds on `F-n72-k4`, `M-n101-k10`, and `X-n101-k25`, totaling `671` standard runs), Hybrid ACO (`2opt_relocate_swap`) achieves `0.00%` median BKS gap on `tiny-6`, `E-n13-k4`, `P-n16-k8`, and `B-n31-k5`, `0.13%` (`IQR = 0.13%`) on `A-n32-k5`, `3.48%` on `M-n101-k10`, `4.43%` on `F-n72-k4`, and `5.24%` on `X-n101-k25` (grand median across the 8 BKS-comparable instances: `0.06%`). Paired Wilcoxon Holm-adjusted tests confirm `hybrid_aco` significantly beats `acs` (`p_holm < 0.05`, rank effect `1.000`) across all 7 non-saturated instances (`p_holm = 0.00003` on `A-n32-k5`).
> 3. **Ablations & Honest Tradeoffs:** On `A-n32-k5` (`784` BKS), full `hybrid_2opt_relocate_swap` (`785.0`, `0.13%` gap) dramatically outperforms intra-route-only `hybrid_2opt` (`911.5`, `16.26%` gap), `canonical_as` (`877.0`, `11.86%`), `canonical_acs` (`950.0`, `21.17%`), `heuristic_only_a0_b2.5` (`1008.5`, `28.64%`), and unguided `uniform_a0_b0` (`1638.5`, `108.99%`). **Crucial equal-time nuance:** under short `0.8 s–1.5 s` wall-clock limits on `B-n31-k5`/`A-n32-k5`/`F-n72-k4`, completed `hybrid_aco` runs achieve lower cost (`672`/`831`/`285`) than `as`/`acs`, yet its feasible rate drops (`26.7%`, `6.7%`, `10.0%`), and under strict `1.8 s` deadlines on $n=100$ (`M-n101-k10`, `X-n101-k25`), full `2opt_relocate_swap` over 16 ants yields `0.0%` feasible (`no_feasible_found` before Iteration 1) whereas unhybridized `as`/`acs` stay `100%` feasible (`32.7%–34.9%` gap). Under tight packing traps (`stress-packing-trap`), greedy/ACO variants report `no_feasible_found` while `exact_dp` proves infeasibility (`proven_infeasible`)."

**[TRANSITION -> ACT V]**  
> "Let's close with what this system proves—and just as importantly, what it intentionally does not claim."

---

### Act V — Conclusion, Limitations & Open Artifacts (12:00 – 13:00)

**[SCREEN CUE 12:00 — `/present?chapter=8` | `shot_08_your_turn`]**  
*Visual: Camera pulls back over the illuminated converged city grid. End card shows routes `/lab`, `/research`, `/docs`, and artifact checksum provenance.*

> "PHEROMONE demonstrates four principles working in lockstep: rigorous CVRP mathematics, clean original AS/ACS/Hybrid algorithms with independent validation, reproducible multi-seed evidence, and transparent 3D visual storytelling where animation never alters computation.  
>
> Let us be completely explicit about limitations: ACO provides **no optimality guarantee** outside our exact tiny-instance oracle; parameter sensitivity to $\beta$, $\rho$, and $q_0$ persists; and our scope covers static, symmetric, single-depot homogeneous CVRP—meaning time windows, road closures, or heterogeneous fleets require distinct schemas and validators.  
>
> Everything—solver tests, benchmark CSVs, WebGL captures, and source code—is reproducible locally. Thank you; I welcome your questions."

---

## Part 2: Condensed 3-Minute Elevator / Portfolio Script (~420 Words)

| Time | Screen Cue | Spoken Script |
|---|---|---|
| **0:00 – 0:35** | `/present?chapter=1` -> `chapter=2` | "Logistics fleets face the Capacitated Vehicle Routing Problem: serve every customer demand $q_i$ once from a central depot without exceeding vehicle capacity $Q$, minimizing total route distance. Greedy heuristics like Nearest Neighbor trap fleets in crossing arcs, while exact MILP explodes combinatorially beyond small $n$. PHEROMONE investigates how Ant Colony Optimization discovers coordinated routes through decentralized memory." |
| **0:35 – 1:30** | `/present?chapter=4` -> `chapter=5` | "Each artificial ant walks the graph step-by-step. At any junction, customers whose demand exceeds residual capacity $Q_{\text{rem}}$ are masked out with zero probability. Over feasible candidates, $p_{ij} \propto \tau_{ij}^{\alpha}\eta_{ij}^{\beta}$ balances learned pheromone $\tau$ against inverse-distance visibility $\eta$. Evaporation $\rho$ clears stale decisions while validated feasible tours deposit pheromone, keeping Ant System, Ant Colony System ($q_0$ + local decay $\xi$), and Hybrid local search (`2-opt`, `relocate`) mathematically distinct." |
| **1:30 – 2:25** | `/lab` (Run / Replay) | "In our interactive WebGL lab, every node, probability bar, and RNG draw is backed by our Python solver kernel via FastAPI SSE—or deterministic offline trace replay. Every route passes a solver-independent validator checking exact coverage, depot bounds, capacity $Q$, and TSPLIB integer distance." |
| **2:25 – 3:00** | `/present?chapter=7` -> `chapter=8` | "Across `9` core benchmark instances over `10`–`20` paired seeds (`671` standard runs), Hybrid ACO (`2opt_relocate_swap`) hits `0.00%` BKS gap up to `B-n31-k5`, `0.13%` on `A-n32-k5` (`p_holm = 0.00003` vs `acs`), and `3.48%`–`5.24%` on `n = 71..100` under fixed iterations—dramatically outperforming local-search-free `canonical_as` (`877.0`) and `canonical_acs` (`950.0` vs `785.0` on `A-n32-k5`), while honestly timing out before Iteration 1 on tight `1.8 s` budgets for $n \ge 100$. Order emerges from structured memory—verified, reproducible, and open to inspect." |

---

## Part 3: Offline & Live-Demo Failure Fallback Protocol

If the FastAPI backend (`127.0.0.1:8000`), WebSocket/SSE stream, or hardware WebGL fails during presentation, follow this deterministic 3-tier recovery sequence without breaking narrative stride:

1. **Tier 1 — FastAPI / Solver Worker Offline (`POST /runs` fails or hangs):**
   - **Action:** Stay inside `/lab` or `/present` and click **"Load Verified Offline Trace"** (`web/src/data/offline_traces.json`).
   - **Explicit Disclosure Line:** *"Notice our offline banner just engaged: rather than blocking the talk on live worker startup, we are scrubbing an identical schema-validated `v1.0` recorded trace from our test suite—every probability and objective value comes from the same `solver/` kernel."*
2. **Tier 2 — WebGL Context Loss or Low-FPS Laptop GPU:**
   - **Action:** Switch Quality Preset to **`Accessible 2D`** (top-right toolbar or `/lab` header). The SVG/Canvas route renderer consumes the exact same route and pheromone data store at 60 fps with zero WebGL dependency.
   - **Explicit Disclosure Line:** *"Switching to our Accessible 2D cartographic projection keeps every decision matrix, route utilization bar, and convergence band visible without GPU overhead."*
3. **Tier 3 — Complete Browser / Vite Failure:**
   - **Action:** Open pre-captured WebGL poster stills in `studio/renders/webgl/posters/` alongside generated benchmark SVG figures in `artifacts/benchmarks/` and `docs/report.md`.
   - **Explicit Disclosure Line:** *"I am displaying the deterministic WebGL poster captures and raw benchmark SVGs directly from our verified `artifacts/` directory."*

---

## Part 4: Rigorous 12-Question Oral Defense Q&A Guide

### Q1. Why use Ant Colony Optimization (ACO) instead of Genetic Algorithms (GA), Particle Swarm Optimization (PSO), or Simulated Annealing (SA) for CVRP?
* **Answer:** CVRP is a **discrete combinatorial graph-routing + partitioning problem**, where naive crossover operators in standard GAs frequently produce duplicate or missing customers unless heavy repair/OX/PMX machinery is layered on, and canonical PSO is defined on continuous $\mathbb{R}^d$ velocity vectors requiring awkward random-key discretizations. ACO constructs solutions **edge-by-edge directly inside the feasible manifold**: capacity masking $F_i$ guarantees every partial move respects residual capacity $Q_{\text{rem}}$ naturally during construction. Furthermore, unlike single-trajectory SA—which lacks population-level structural memory—ACO maintains an explicit edge-level pheromone matrix $\tau_{ij}$ storing shared statistical evidence of which arcs survive across good partitions. *(Honest caveat: modern memetic GAs like HGS-CVRP and LKH-3 outperform pure ACO on very large CVRP benchmarks; we study ACO specifically for transparent constructive stigmergy + local search hybridization.)*

### Q2. Why is CVRP fundamentally harder in structure than TSP, even though both reduce to NP-hard routing?
* **Answer:** In TSP, a single permutation of $n$ customers defines a valid tour. In CVRP, we must simultaneously solve **capacity-constrained bin partitioning** and **intra-route TSP ordering**. Adding one customer $j$ to route $r$ changes $Q_{\text{rem}}$, potentially forcing an extra depot return (`0 -> i -> 0 -> j`) whose cost impact propagates to remaining unvisited customers. Moreover, verifying whether *any* feasible packing exists for a fixed fleet cap $K$ reduces directly to the NP-complete **Bin Packing Problem**, meaning even finding a feasible initial solution can be hard when $Q$ is tight (`sum(q_i) ≈ K * Q`).

### Q3. How do you distinguish solution *correctness* from *optimality*?
* **Answer:** **Correctness (feasibility + exact accounting)** is deterministic and binary: our solver-independent `solver/validator.py` verifies every returned `Solution` by checking (1) every customer $1 \dots n$ appears exactly once across all routes, (2) every route starts and ends at depot `0` with no internal depot visits, (3) every route load $\sum q_i \le Q$, (4) non-empty route count $\le K$ under fixed-fleet policies, and (5) objective cost equals exact recomputed TSPLIB `EUC_2D` or `EXPLICIT` edge sum. **Optimality** can *only* be proven by exact methods: on tiny instances ($n \le 12\text{–}14$), our `exact_dp` feasible-subset partitioning oracle (cross-checked via `scipy.optimize.milp` HiGHS) proves global optimality. On larger CVRPLIB instances, ACO is a **stochastic heuristic**: a flat convergence curve indicates stagnation or local equilibrium, never a proof of optimality.

### Q4. How do you guarantee reproducibility for a stochastic algorithm, especially under concurrency or time budgets?
* **Answer:** Every run accepts an explicit integer `seed` and initializes isolated `numpy.random.Generator(PCG64(seed))` streams (never global `random` or global `np.random`). In parallel worker pools, each run or ant receives an independent child stream via `SeedSequence.spawn()`. Crucially, we record `reproducibility_level` explicitly in `RunResult.metrics`:
  - **Iteration-capped single-thread AS / sequential ACS:** *bit-exact deterministic* given `(instance, config, seed)`.
  - **Wall-clock budgeted runs (`time_budget_sec`):** *non-deterministic across differing CPU loads*, because OS scheduling governs how many iterations finish before the monotonic clock deadline; we disclose this honestly and separate fixed-iteration suites from equal-time suites.

### Q5. Why is $\lceil \sum q_i / Q \rceil$ insufficient for feasibility, and how do you avoid the greedy packing trap?
* **Answer:** $\lceil \sum_{i=1}^n q_i / Q \rceil$ is only a **necessary volume lower bound**, not sufficient for packability. For example, 3 customers each with demand $q_i = 6$ and capacity $Q = 10$ give $\lceil 18/10 \rceil = 2$, yet no two customers fit together ($6+6 > 10$), so at least **3** vehicles are strictly required! Furthermore, during sequential construction, an ant may greedily fill early vehicles in a fragmented way that strands remaining demands past fleet limit $K$ (the *greedy packing trap*). Our construction rules permit **capacity-feasible depot returns** when needed, support bounded retries (`failed_constructions` explicitly counted), and never claim `proven_infeasible` unless an exact packing check or $q_i > Q$ / $\sum q_i > KQ$ certificate proves impossibility—otherwise reporting explicit status `no_feasible_found`.

### Q6. Explain the exact mathematical difference between your Ant System (AS) and Ant Colony System (ACS) pheromone updates (`ADR-004`).
* **Answer:** We enforce strict separation per `ADR-004`:
  - **Canonical AS:** Every ant uses pure proportional sampling $p_{ij} \propto \tau_{ij}^\alpha \eta_{ij}^\beta$. After all $m$ ants construct solutions, global evaporation and multi-ant deposition execute once:
    $$\tau_{ij} \leftarrow (1 - \rho)\tau_{ij} + \sum_{a \in \text{feasible}} \Delta\tau_{ij}^a, \quad \Delta\tau_{ij}^a = \frac{C}{L_a} \text{ if } (i,j) \in E_a \text{ else } 0$$
    For symmetric graphs, undirected edge `{i, j}` is updated symmetrically once per traversal (preventing accidental double-deposit).
  - **Canonical ACS:** Uses the **pseudo-random proportional rule** with canonical $\alpha = 1$: draw $u \sim U(0,1)$; if $u \le q_0$ pick $\arg\max_{j \in F_i} \tau_{ij}\eta_{ij}^\beta$ (exploitation), else sample via $p_{ij}$. Immediately upon traversing edge $(i,j)$, the ant applies **online local update**: $\tau_{ij} \leftarrow (1-\xi)\tau_{ij} + \xi\tau_0$, reducing trail strength to encourage subsequent ants within the same iteration to diversify. At iteration end, **only** the best-so-far (or declared iteration-best) valid tour reinforces: $\tau_{ij} \leftarrow (1-\rho)\tau_{ij} + \rho / L_{\text{best}}$.

### Q7. What is the real time and space complexity of your solver, including local search?
* **Answer:** Let $n$ be customer count, $m$ ants, $I$ iterations, and $k$ candidate-list size ($k = n$ if disabled):
  - **Space:** $O(n^2)$ for distance matrix $c_{ij}$ and pheromone matrix $\tau_{ij}$ (plus $O(n \cdot k)$ if candidate lists are pre-sorted).
  - **ACO Construction per iteration:** $O(m \cdot n \cdot k)$ (or $O(m \cdot n^2)$ without candidate lists), because each of $m$ ants performs $O(n)$ steps scanning up to $k$ candidates.
  - **Local Search (NEVER treated as $O(1)$!):** Intra-route `2-opt` evaluates $O(L_r^2)$ segment reversals per route of length $L_r$ per improvement pass ($\sum_r L_r^2 \le n^2$); inter-route `relocate` and `swap` scan $O(n^2)$ pairs per pass, capped by a documented improvement-pass budget or time guard, using exact $O(1)$ incremental cost deltas verified against full recomputation in unit tests.
  - **Total Time:** $O\big(I \cdot m \cdot (n \cdot k + p_{\text{LS}} \cdot n^2)\big)$ where $p_{\text{LS}}$ is accepted local search sweeps—which is precisely why equal wall-clock experiments are essential when comparing raw AS/ACS against Hybrid ACO+LS.

### Q8. How do you detect and mitigate pheromone stagnation and premature convergence?
* **Answer:** We instrument every iteration in `RunResult.history` with two structural diversity metrics beyond objective cost: `unique_edges` across the colony's solutions and **normalized edge-selection entropy** over the pheromone distribution. Stagnation appears when `unique_edges` collapses near $n + K$ and entropy drops sharply while `best_cost` plateaus. Mitigations built into the design include: (1) evaporation factor $\rho \in (0,1)$ ensuring unreinforced trails decay exponentially, (2) ACS online local decay $\xi$ actively penalizing already-chosen edges inside an iteration, (3) optional labeled stagnation-restart or explicit $\tau_{\min}/\tau_{\max}$ bounds (never masquerading as canonical AS unless bounds are inactive).

### Q9. How sensitive is performance to $\alpha, \beta, \rho, q_0$, and colony size $m$, and how did you avoid overfitting parameters?
* **Answer:** Too high $\beta$ collapses ACO into noisy nearest-neighbor myopia; too high $\alpha$ with low $\rho$ locks the colony onto early suboptimal basins; $q_0 \to 1$ strips exploration in ACS; $\rho = 0$ turns AS into pure cumulative memory without forgetting (degenerate special case). To prevent leakage, we tune hyperparameters strictly on a **declared tuning subset** of small/medium instances (`experiments/` tuning split) and evaluate the frozen defaults (`beta=2.5`, `rho=0.1`, `q0=0.9`, `xi=0.1`) on **held-out evaluation instances** across independent seeds, alongside single-factor sensitivity heatmaps in `/research`.

### Q10. How do you ensure wall-clock fairness when comparing algorithms with very different per-iteration costs?
* **Answer:** Comparing 100 iterations of raw AS against 100 iterations of Hybrid ACO + `2-opt/relocate/swap` is deeply unfair because local search performs thousands of extra candidate-neighborhood evaluations per iteration. Therefore, we run **two separated protocols**: (1) fixed-iteration / fixed-construction-budget diagnostics to study convergence per colony step, and (2) **equal wall-clock CPU budgets** on the same workstation hardware with `telemetry_mode="benchmark"` (disabling fine-grained teaching trace events so JSON serialization overhead does not penalize constructive iterations), reporting `evaluations`, `time_to_first_feasible_ms`, `time_to_best_ms`, and median/IQR solution quality.

### Q11. Why does pairing ACO with simple local search (`2-opt` + `relocate`) produce such a large empirical jump?
* **Answer:** Pure constructive ACO builds routes sequentially without look-ahead rearrangement: an ant might cross two nearby edges late in a route due to earlier stochastic choices. Intra-route `2-opt` eliminates Euclidean edge crossings locally, while inter-route `relocate` shifts misplaced boundary customers to neighboring routes with spare capacity. Crucially, under **Lamarckian pheromone deposition** (explicitly documented in `docs/theory.md`), the pheromone trail records the *basin optimum* discovered after local search rather than raw noisy construction paths—letting subsequent ants sample around high-quality route partitions while preserving global exploration across restarts.

### Q12. What are the strict boundaries of PHEROMONE, and what breaks if someone applies this directly to real-world delivery routing?
* **Answer:** PHEROMONE strictly solves **static, deterministic, single-depot, homogeneous-fleet CVRP** under symmetric `EUC_2D` TSPLIB or `EXPLICIT` cost matrices. Four real-world factors are intentionally out of scope unless modeled as separate extensions: (1) **Time windows (VRPTW)**, which require arrival-time propagation and lateness feasibility checks; (2) **Asymmetric / road-network travel times**, because real urban streets have one-way roads and turn penalties (our 3D city blocks are decorative context, never used for objective distances); (3) **Dynamic orders / stochastic travel delays**; and (4) **Heterogeneous fleets / multi-depot dispatch**. Any future extension must carry its own `Instance` schema, feasibility validator, and BKS/baseline provenance.
