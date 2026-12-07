import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  BookOpen,
  ChevronLeft,
  ChevronRight,
  Clock,
  Eye,
  EyeOff,
  Grid,
  HelpCircle,
  Maximize2,
  Pause,
  Play,
  RotateCcw,
  Sliders,
  X,
} from 'lucide-react';
import type { QualityPreset } from '../contracts/types';
import { BUNDLED_BENCHMARK_SUMMARY, getOfflineInstance, getOfflineTrace } from '../data/offlineData';
import { reconstructReplayState } from '../engine/replayMachine';
import type { SceneMode } from '../three/CityScene3D';
import { LazyCityScene } from '../components/LazyCityScene';
import { MathFormula } from '../components/MathFormula';

interface PresentPageProps {
  quality: QualityPreset;
  reducedMotion: boolean;
}

type SandboxType =
  | 'city_overview'
  | 'tsplib_metric'
  | 'capacity_probability'
  | 'pheromone_decay'
  | 'local_search_ablation'
  | 'benchmark_wilcoxon'
  | 'equal_wall_clock';

interface PresenterChapter {
  num: number;
  act: string;
  title: string;
  durationShortSec: number;
  durationFullSec: number;
  sceneMode: SceneMode;
  cameraPos: [number, number, number];
  traceKey: string;
  headline: string;
  keyFact: string;
  speakerNotes: string;
  theoryTitle: string;
  formulas: string[];
  theoryBullets: string[];
  pseudocode: string;
  complexity: string;
  sandbox: SandboxType;
}

const CHAPTERS: PresenterChapter[] = [
  {
    num: 1,
    act: 'Act I · Problem',
    title: 'The Distribution Depot',
    durationShortSec: 18,
    durationFullSec: 65,
    sceneMode: 'city',
    cameraPos: [16, 13, 18],
    traceKey: 'city_nn_baseline',
    headline: '18 Customers. Capacity Q = 40. How do decentralized agents partition a fleet?',
    keyFact: 'Single-depot homogeneous CVRP · Complete undirected graph G = (V, E)',
    speakerNotes:
      'Introduce the single-depot homogeneous-fleet CVRP on synthetic-city-18. Clarify that obsidian wireframe buildings frame spatial scale while optimization costs derive strictly from graph distances.',
    theoryTitle: 'Formal CVRP Integer Set-Partitioning Model',
    formulas: [
      String.raw`\min \sum_{r=1}^{m} \sum_{t=0}^{s_r} c_{v_{r,t},\,v_{r,t+1}}`,
      String.raw`\text{s.t.}\quad \bigsqcup_{r=1}^{m} S_r = V \setminus \{0\},\qquad \sum_{i \in S_r} q_i \le Q,\qquad m \le K`,
    ],
    theoryBullets: [
      'Central depot node 0 dispatches m identical trucks each bounded strictly by payload Q.',
      'Every customer i in {1..n} must appear in exactly one closed tour (0 -> ... -> 0).',
      'Total fleet travel cost sums exact integer or matrix edge costs across all active routes.',
    ],
    pseudocode: `for each route S_r in solution:
  assert S_r starts & ends at depot 0
  assert sum(demand[i] for i in S_r) <= Q
assert disjoint_union(S_1..S_m) == {1..n}`,
    complexity: 'State Space: Omega((n-1)! / 2^m) partitions x permutations',
    sandbox: 'city_overview',
  },
  {
    num: 2,
    act: 'Act I · Problem',
    title: 'Greedy Chaos vs. Combinatorics',
    durationShortSec: 20,
    durationFullSec: 70,
    sceneMode: 'city',
    cameraPos: [4, 22, 11],
    traceKey: 'city_nn_baseline',
    headline: 'Nearest Feasible Neighbor locks in crossing legs: Cost 458 across 4 routes.',
    keyFact: 'TSP is a single permutation; CVRP couples partitioning with arc sequencing',
    speakerNotes:
      'Highlight how myopic greedy proximity picks heavy nearby customers first, stranding distant pockets into costly return detours. Contrast TSP vs NP-complete bin-packing + routing.',
    theoryTitle: 'Why TSP Intuition Breaks on CVRP',
    formulas: [
      String.raw`K_{\min}^{\text{vol}} = \left\lceil \frac{\sum q_i}{Q} \right\rceil \le K^{\star}_{\text{pack}}`,
      String.raw`|P_{\text{A-n32}}| \sim 31! \approx 8.2 \times 10^{33}`,
    ],
    theoryBullets: [
      'A single-route TSP ordering ignores route breaks; splitting a tour into capacity bins changes optimal edge geometry.',
      'Even testing if all items pack into K vehicles reduces directly to NP-complete Bin Packing.',
      'On tiny-6 (Q=15), NFN produces cost 77 across 3 routes whereas exact DP needs only 2 routes (cost 59).',
    ],
    pseudocode: `NearestFeasibleNeighbor(instance):
  while unvisited:
    candidates = [j for j in unvisited if demand[j] <= Q_rem]
    if candidates empty: close route to 0; open fresh truck
    else: append argmin_j cost[curr][j]`,
    complexity: 'NFN Time: O(n^2) deterministic, unbounded optimality gap (+30% to +74% observed)',
    sandbox: 'city_overview',
  },
  {
    num: 3,
    act: 'Act II · Stigmergy',
    title: 'Biological Stigmergy (Metaphor)',
    durationShortSec: 18,
    durationFullSec: 65,
    sceneMode: 'macro_ants',
    cameraPos: [0, 10, 13],
    traceKey: 'tiny_as_teaching',
    headline: 'Positive feedback amplifies shorter paths before chemical trails evaporate.',
    keyFact: 'Illustrative biological fork (NOT solver telemetry) -> shared memory matrix tau[i,j]',
    speakerNotes:
      'State the scientific boundary explicitly: this double-bridge animation is a conceptual metaphor. Artificial ants in our solver are constructive algorithms walking a cost matrix and writing tau[i,j].',
    theoryTitle: 'From Ethology to Distributed Optimization',
    formulas: [
      String.raw`\frac{d\phi_s}{dt} = r_s - \lambda\phi_s \implies \tau_{ij} \leftarrow (1-\rho)\tau_{ij} + \Delta\tau_{ij}`,
    ],
    theoryBullets: [
      'Stigmergy enables agent-to-agent coordination without central broadcast — state lives on the environment graph.',
      'Shorter cycles traverse faster, multiplying reinforcement per unit time relative to long detours.',
      'In CVRP, artificial ants construct complete feasible multi-truck partitions before reinforcing trails.',
    ],
    pseudocode: `Biological Forager <-> Artificial CVRP Ant:
  Pheromone trail phi(x)   <-> Shared matrix tau[i, j]
  Local scent gradient     <-> Heuristic eta[i, j] = 1 / max(c[i, j], eps)
  Carrying capacity limit  <-> Residual load feasibility F_i`,
    complexity: 'Memory Footprint: O(n^2) shared symmetric pheromone matrix',
    sandbox: 'pheromone_decay',
  },
  {
    num: 4,
    act: 'Act II · Theory',
    title: 'Capacity Masking & Set F_i',
    durationShortSec: 25,
    durationFullSec: 85,
    sceneMode: 'city',
    cameraPos: [11, 11, 12],
    traceKey: 'tiny_as_teaching',
    headline: 'Frozen tiny-6 step: Customer 3 masked (q=8 > rem=7), p(2→4)=62.33%.',
    keyFact: 'Zero probability strictly outside capacity-feasible unvisited neighborhood F_i',
    speakerNotes:
      'Walk step-by-step through seq=7 on tiny-6: ant rests at Customer #2 with residual Q_rem = 7. Heavy neighbor #3 (q=8) is masked with exceeds_capacity so its selection probability is strictly 0.',
    theoryTitle: 'Hard Feasibility Manifold & Depot Fallback',
    formulas: [
      String.raw`F_i = \bigl\{\, j \in U \;:\; q_j \le Q_{\text{rem}} \,\bigr\}, \qquad j \notin F_i \implies p_{ij} \equiv 0`,
      String.raw`F_i = \emptyset \;\wedge\; U \neq \emptyset \;\implies\; \text{return to depot } 0,\; r \leftarrow r+1`,
    ],
    theoryBullets: [
      'Unlike penalty-based GAs that sample invalid routes and repair later, ACO builds strictly inside the feasible manifold.',
      'Even if remaining demand stays non-zero, an exhausted Q_rem closes the route cleanly to depot 0.',
      'If a fixed fleet cap K is exhausted with unvisited customers, failed_constructions is logged transparently — never concealed.',
    ],
    pseudocode: `feasible_F = [j for j in unvisited if demand[j] <= Q_rem]
if not feasible_F:
  route.append(0)
  if routes_used < K_max: open_new_vehicle()
  else: return FAILED_CONSTRUCTION`,
    complexity: 'Step Mask Check: O(n) per construction step (O(n^2) per full tour)',
    sandbox: 'capacity_probability',
  },
  {
    num: 5,
    act: 'Act II · Theory',
    title: 'Transition Rule p_ij(alpha, beta)',
    durationShortSec: 22,
    durationFullSec: 85,
    sceneMode: 'city',
    cameraPos: [12, 10, 11],
    traceKey: 'tiny_as_teaching',
    headline: 'Balancing learned memory tau_ij^alpha against distance visibility eta_ij^beta.',
    keyFact: 'Probabilities strictly sum to 1.000000 across F_i via PCG64 deterministic RNG draws',
    speakerNotes:
      'Use the Interactive Sandbox on the right to vary alpha and beta live over tiny-6 candidate values tau and eta: observe how beta=0 reduces to blind random memory while high beta collapses toward greedy nearest neighbor.',
    theoryTitle: 'Normalized Log-Linear Transition Kernel',
    formulas: [
      String.raw`p_{ij}(t) = \frac{\left[\tau_{ij}(t)\right]^{\alpha}\,\left[\eta_{ij}\right]^{\beta}}{\sum_{k \in F_i} \left[\tau_{ik}(t)\right]^{\alpha}\,\left[\eta_{ik}\right]^{\beta}}, \qquad \eta_{ij} = \frac{1}{\max(c_{ij}, \epsilon)}`,
    ],
    theoryBullets: [
      'alpha weights historical collective reinforcement (alpha=0 disables trail learning completely).',
      'beta weights greedy spatial desirability eta_ij (beta=0 relies purely on uniform/trail cues: 109% gap in ablations!).',
      'If sum(scores) underflows to 0 on extreme exponents, solver explicitly logs used_uniform_fallback over F_i.',
    ],
    pseudocode: `weights = [(max(tau[i,j], eps_tau)**alpha) * (eta[i,j]**beta) for j in F_i]
W = sum(weights)
probs = [w / W for w in weights] if W > 0 else [1/len(F_i)]*len(F_i)
u = rng.random()  # PCG64(seed) -> recorded verbatim in trace`,
    complexity: 'Softmax-free multiplicative scoring over |F_i| <= candidate_list_size candidates',
    sandbox: 'capacity_probability',
  },
  {
    num: 6,
    act: 'Act II · Contract',
    title: 'TSPLIB EUC_2D & Exact Metrics',
    durationShortSec: 18,
    durationFullSec: 65,
    sceneMode: 'city',
    cameraPos: [15, 16, 13],
    traceKey: 'en13_hybrid_aco',
    headline: 'Why floor(hypot + 0.5) beats round(): 1-unit tie drift invalidates BKS claims.',
    keyFact: 'ADR-005 contract: Halfway floats round up in TSPLIB EUC_2D; EXPLICIT preserves matrices',
    speakerNotes:
      'Test coordinates like (0,0) -> (0,2.5) in the metric sandbox: Python round(2.5) produces 2 (round-half-to-even), whereas TSPLIB standard int(floor(2.5 + 0.5)) produces 3. Exact agreement guarantees honest CVRPLIB BKS comparison.',
    theoryTitle: 'Exact Metric Equivalence Contract',
    formulas: [
      String.raw`d_{\text{EUC\_2D}}(i,j) = \left\lfloor \sqrt{\Delta x_{ij}^2 + \Delta y_{ij}^2} + 0.5 \right\rfloor \;\neq\; \text{round}(\|\Delta\|)`,
    ],
    theoryBullets: [
      'All EUC_2D benchmarks (A, B, F, M, P, Set X) use integer-rounded pairwise edge distances.',
      'Matrix instances (E-n13-k4, ORTEC-n242-k12) parse LOWER_DIAG_ROW / FULL_MATRIX weights cleanly.',
      'Symmetric undirected invariant c_{ij} == c_{ji} enforced at load time and verified in unit tests.',
    ],
    pseudocode: `def euc_2d(ax, ay, bx, by) -> int:
    return math.floor(math.hypot(ax - bx, ay - by) + 0.5)  # ADR-005`,
    complexity: 'Precomputed O(n^2) float64/int distance matrix & cached eta_matrix',
    sandbox: 'tsplib_metric',
  },
  {
    num: 7,
    act: 'Act II · Memory',
    title: 'Canonical Ant System (AS)',
    durationShortSec: 20,
    durationFullSec: 75,
    sceneMode: 'city',
    cameraPos: [13, 14, 14],
    traceKey: 'tiny_as_teaching',
    headline: 'AS deposits C / L_a symmetrically across all feasible colony tours.',
    keyFact: 'ADR-004: Strict separation — AS never triggers online xi decay or q0 selection',
    speakerNotes:
      'Show tiny-6 Iteration 1 exact pheromone delta table: first uniform evaporation reduces every tau by (1 - rho), then every feasible ant deposits Q_const / L_a symmetrically across undirected edges {i,j}.',
    theoryTitle: 'Dorigo (1996) Global Colony Reinforcement',
    formulas: [
      String.raw`\tau_{ij} \leftarrow (1 - \rho)\,\tau_{ij} + \sum_{a \in \mathcal{F}_{\text{iter}}} \Delta\tau_{ij}^{a}, \qquad \Delta\tau_{ij}^{a} = \begin{cases} \dfrac{C}{L_a}, & \{i,j\} \in E(S_a) \\ 0, & \text{otherwise} \end{cases}`,
    ],
    theoryBullets: [
      'Undirected symmetric edges enforce a single normalized deposit increment per route arc traversal.',
      'Higher evaporation rho accelerates forgetting noisy tours; rho = 0 disables forgetting (degenerate frozen-trail baseline).',
      'Tau0 initializes uniformly to m / (n * L_NN) grounded cleanly on Nearest Feasible Neighbor length.',
    ],
    pseudocode: `tau *= (1.0 - rho)
for sol in feasible_colony_solutions:
  delta = C / sol.cost
  for (u, v) in unique_undirected_edges(sol):
    tau[u, v] = tau[v, u] = tau[u, v] + delta`,
    complexity: 'Iteration Update: O(n^2) evaporation + O(m * n) sparse trail deposit',
    sandbox: 'pheromone_decay',
  },
  {
    num: 8,
    act: 'Act II · Memory',
    title: 'Canonical ACS: q0 & Online Local Decay',
    durationShortSec: 22,
    durationFullSec: 80,
    sceneMode: 'city',
    cameraPos: [14, 13, 15],
    traceKey: 'en13_hybrid_aco',
    headline: 'ACS fixes alpha=1, adds q0 greedy exploitation, local xi erosion, and best-only update.',
    keyFact: 'Local decay (1-xi)*tau + xi*tau0 actively deters copycat ants inside the same iteration',
    speakerNotes:
      'Contrast Dorigo & Gambardella (1997) ACS with AS: as each ant steps along (i,j), local decay pulls tau back toward tau0 so subsequent ants in the same colony explore alternative branches.',
    theoryTitle: 'Pseudo-Random Rule & Two-Level Memory',
    formulas: [
      String.raw`j = \begin{cases} \arg\max_{k \in F_i} \left[\tau_{ik} \eta_{ik}^{\beta}\right], & u \le q_0 \\ J \sim p_{ik}\;(\alpha=1), & u > q_0 \end{cases}`,
      String.raw`\tau_{ij}^{\text{loc}} \leftarrow (1-\xi)\tau_{ij} + \xi\tau_0, \qquad \tau_{ij}^{\text{glob}} \leftarrow (1-\rho)\tau_{ij} + \frac{\rho}{L_{\text{best}}}`,
    ],
    theoryBullets: [
      'Setting q0 = 0.9 balances 90% exploitation of proven edges with 10% stochastic exploration.',
      'Only the validated global-best (or declared iteration-best) tour updates tau globally at iteration end.',
      'Canonical schema locks alpha = 1 in strict ACS unless allow_generalized_alpha is explicitly enabled.',
    ],
    pseudocode: `if rng.random() <= q0:
  j = argmax_{k in F_i} (tau[i,k] * eta[i,k]**beta)
else:
  j = sample(F_i, probs)
tau[i,j] = tau[j,i] = (1 - xi) * tau[i,j] + xi * tau0  # online diversity erosion`,
    complexity: 'Online update: O(1) symmetric matrix write per construction edge step',
    sandbox: 'pheromone_decay',
  },
  {
    num: 9,
    act: 'Act II · Exact Oracle',
    title: 'Exact DP & SciPy HiGHS MILP Proof',
    durationShortSec: 20,
    durationFullSec: 75,
    sceneMode: 'city',
    cameraPos: [10, 12, 11],
    traceKey: 'tiny_as_teaching',
    headline: 'Independent subset-DP & HiGHS 3-index MILP cross-verify global opt = 59 on tiny-6.',
    keyFact: 'Routes (0, 3, 4, 5, 0) + (0, 1, 2, 6, 0) load 15/15 and 14/15 · Zero duality gap',
    speakerNotes:
      'Prove that we know our stochastic metaheuristics against exact ground truth: for tiny n <= 12, Held-Karp subset DP and 3-index MTZ/flow MILP run inside SciPy HiGHS and match identically.',
    theoryTitle: 'Held-Karp Subset Partitioning vs. 3-Index MILP',
    formulas: [
      String.raw`\text{DP}(S) = \min_{T \subseteq S,\, q(T) \le Q} \Bigl[\,\text{TSP}^{\star}(0 \cup T) + \text{DP}(S \setminus T)\,\Bigr]`,
      String.raw`u_i^r - u_j^r + Q\,x_{ij}^r \le Q - q_j \quad (\text{HiGHS MILP})`,
    ],
    theoryBullets: [
      'Exhaustive feasible-subset partitioning runs in ~0.5 ms on tiny-6 vs exponential blowup past n > 14.',
      'Exact DP and HiGHS agree 100% across diverse tiny tests in tests/solver/test_exact_and_baselines.py.',
      'Crucially proves packing infeasibility on stress-packing-trap (sum(q)=20 <= 2*10, yet 3 items of q=6 cannot pack into 2 bins).',
    ],
    pseudocode: `DP[mask] = min(best_single_route[sub] + DP[mask ^ sub]
               for sub in feasible_subsets_of(mask))`,
    complexity: 'DP Time: O(3^n) submasks — exact proof certificate for small verification fixtures',
    sandbox: 'capacity_probability',
  },
  {
    num: 10,
    act: 'Act III · Constructive Basin',
    title: 'Constructive Order & Trail Entropy',
    durationShortSec: 20,
    durationFullSec: 70,
    sceneMode: 'city',
    cameraPos: [15, 14, 16],
    traceKey: 'city_cw_baseline',
    headline: 'Clarke-Wright Savings (378) vs. Pure Constructive ACS (374) & Entropy H_norm.',
    keyFact: 'Shannon edge-selection entropy quantifies diversity collapse before cost plateaus',
    speakerNotes:
      'Compare Clarke-Wright savings merging heuristic (378) against pure constructive AS/ACS on City-18. Point out why pure construction stalls slightly shy of optimal partitions without local search rearrangement.',
    theoryTitle: 'Colony Diversity & Shannon Trail Entropy',
    formulas: [
      String.raw`H_{\text{norm}}(\tau) = -\frac{1}{n \log n} \sum_{i=1}^{n} \sum_{j \neq i} \tilde{p}_{ij} \log \tilde{p}_{ij}, \qquad \Delta_{\text{CW}}(i,j) = c_{0i} + c_{0j} - c_{ij}`,
    ],
    theoryBullets: [
      'Pure constructive ants lack backtracking: one early sub-optimal arc locks downstream residual capacity.',
      'Normalized entropy H_norm monitors whether candidate choice distributions have collapsed prematurely onto one basin.',
      'Pure ACS often converges prematurely unless coupled with local search or online trail erosion xi.',
    ],
    pseudocode: `ClarkeWrightSavings:
  start with n single-stop routes (0 -> i -> 0)
  sort positive savings s[i,j] = c[0,i] + c[0,j] - c[i,j] descending
  merge endpoints (i,j) iff separate routes & load(A)+load(B) <= Q`,
    complexity: 'Clarke-Wright: O(n^2 log n) deterministic · Solid baseline (1.8% to 11.3% BKS gap)',
    sandbox: 'local_search_ablation',
  },
  {
    num: 11,
    act: 'Act III · Local Search',
    title: 'Intra-Route 2-opt Geometry',
    durationShortSec: 20,
    durationFullSec: 75,
    sceneMode: 'city',
    cameraPos: [12, 16, 12],
    traceKey: 'city_hybrid_aco',
    headline: 'Reversing route segment (i..j) uncrosses Euclidean chords in O(1) delta time.',
    keyFact: 'Symmetric EUC_2D leaves reversed middle segment length unchanged & preserves total demand',
    speakerNotes:
      'Show how swapping two non-adjacent edges (a,b) and (c,d) for (a,c) and (b,d) removes crossings strictly inside each vehicle route without altering cumulative truck load.',
    theoryTitle: 'Exact O(1) Incremental 2-opt Delta',
    formulas: [
      String.raw`\Delta_{\text{2-opt}} = \bigl(c_{a,c} + c_{b,d}\bigr) - \bigl(c_{a,b} + c_{c,d}\bigr) < 0 \quad\text{(valid only for symmetric } c_{uv} = c_{vu}\text{)}`,
    ],
    theoryBullets: [
      'Because symmetric TSP cost satisfies c(u,v) == c(v,u), reversing intermediate stops keeps internal segment sum invariant.',
      'Re-allocates zero customer mass between vehicles, so capacity Q and fleet count K stay invariant trivially.',
      'Unit property tests assert delta_2opt matches full Validator cost recomputation within 1e-12 tolerance on every randomized move.',
    ],
    pseudocode: `for route in solution.routes:
  for i in range(1, len(route)-1):
    for j in range(i+1, len(route)):
      delta = c[a,c] + c[b,d] - c[a,b] - c[c,d]
      if delta < 0: route[i:j+1] = reversed(route[i:j+1])`,
    complexity: 'Single Intra-Route 2-opt Sweep: O(sum L_r^2) <= O(n^2) with exact delta checks',
    sandbox: 'local_search_ablation',
  },
  {
    num: 12,
    act: 'Act III · Local Search',
    title: 'Inter-Route Relocate & Swap',
    durationShortSec: 22,
    durationFullSec: 80,
    sceneMode: 'city',
    cameraPos: [14, 15, 16],
    traceKey: 'city_hybrid_aco',
    headline: 'Breaking route walls cuts A-n32-k5 gap from 16.26% (2-opt only) down to 0.13%.',
    keyFact: 'Relocate shifts customers to spare-capacity trucks (eliminating empty routes cleanly)',
    speakerNotes:
      'Reveal the crucial mechanism ablation: intra-route 2-opt cannot fix wrong truck assignments! Relocate moves customer u from route r1 into route r2 if load(r2) + q_u <= Q; swap exchanges u <-> v across routes.',
    theoryTitle: 'Capacity-Guarded Inter-Route Operators',
    formulas: [
      String.raw`\text{Relocate}(u: r_1 \!\to\! r_2):\; \text{load}(r_2)+q_u \le Q, \quad \Delta < 0`,
      String.raw`\text{Swap}(u \!\leftrightarrow\! v):\; \text{load}(r_1) - q_u + q_v \le Q,\;\; \text{load}(r_2) - q_v + q_u \le Q`,
    ],
    theoryBullets: [
      'When relocate empties r1 completely, the truck returns cleanly to fleet reserve — strictly lowering vehicle count.',
      'On A-n32-k5, 2-opt alone achieves 911.5 (16.26% gap); enabling relocate + swap plunges median cost to 785.0 (0.13%).',
      'Every accepted inter-route move respects capacity inequality strictly before applying in-place.',
    ],
    pseudocode: `if load[r2] + q[u] <= Q:
  if insert_cost_delta + remove_cost_delta < 0:
    move_customer(u, r1 -> r2)
    if len(r1) == 0: remove_empty_route(r1)`,
    complexity: 'Inter-Route Sweep: O(n^2) cross-route pairs bounded per pass by time/pass guard',
    sandbox: 'local_search_ablation',
  },
  {
    num: 13,
    act: 'Act III · Hybridization',
    title: 'Lamarckian Hybrid ACO & Complexity',
    durationShortSec: 22,
    durationFullSec: 80,
    sceneMode: 'city',
    cameraPos: [14, 15, 16],
    traceKey: 'city_hybrid_aco',
    headline: 'City-18 converges from 458 to validated cost 364 across 4 routes (-20.52%).',
    keyFact: 'Lamarckian feedback writes polished local optima back into shared pheromone memory',
    speakerNotes:
      'Explain why ACO + local search works synergistically: stochastic construction jumps between discrete partition basins, while 2-opt+relocate+swap projects each sample onto its basin minimum so tau learns basin structure cleanly.',
    theoryTitle: 'Lamarckian Search Geometry & Honest Big-O',
    formulas: [
      String.raw`S_a^{\text{opt}} = \text{LocalSearch}\bigl(\text{Construct}(S_a \mid \tau)\bigr), \qquad T_{\text{total}} = \mathcal{O}\!\left(I \cdot m \cdot \bigl(n k + p_{\text{LS}}\, n^2\bigr)\right)`,
    ],
    theoryBullets: [
      'Pheromone deposits come strictly from validated post-local-search tours S_a^opt (Lamarckian inheritance).',
      'We explicitly account for O(p_LS * n^2) overhead — local search is NEVER free O(1) compute!',
      'Hybrid ACO + LS acts as a swarm-guided iterated local search over capacity-feasible neighborhoods.',
    ],
    pseudocode: `for ant in colony:
  S_raw = acs_construct(tau, eta, q0, xi)
  S_opt = two_opt_relocate_swap(S_raw)
  validate_solution(S_opt)
update_global_best(S_opt); reinforce_tau(best)`,
    complexity: 'Real Per-Iter Cost: O(m * (n*k + p_LS*n^2)) — requires matched wall-clock testing!',
    sandbox: 'local_search_ablation',
  },
  {
    num: 14,
    act: 'Act IV · Evidence',
    title: 'Multi-Seed CVRPLIB Benchmarks',
    durationShortSec: 25,
    durationFullSec: 85,
    sceneMode: 'city',
    cameraPos: [18, 12, 18],
    traceKey: 'en13_hybrid_aco',
    headline: 'Fixed-iter Hybrid reaches 0.00% gap up to B-n31-k5 and 0.13% on A-n32-k5.',
    keyFact: '2,483 total executed runs · Zero cherry-picked minimums · Median + IQR reported',
    speakerNotes:
      'Walk through the fixed-iteration CVRPLIB benchmark suite: tiny-6 (59), E-n13-k4 (247), P-n16-k8 (450), and B-n31-k5 (672) all hit 0.00% median BKS gap across 20 paired seeds; A-n32-k5 hits 785.0 (0.13%); M-n101-k10 reaches 3.48%.',
    theoryTitle: 'Fixed-Iteration Empirical Protocol (CVRPLIB)',
    formulas: [
      String.raw`\text{Gap}_{\text{BKS}}(\%) = 100 \times \frac{\text{MedianCost} - \text{BKS}}{\text{BKS}}, \qquad \text{IQR} = Q_{75} - Q_{25}`,
    ],
    theoryBullets: [
      'Held-out defaults (beta=2.5, rho=0.1, q0=0.9, xi=0.1) tuned strictly on {P-n16-k8, B-n31-k5, clustered-24}.',
      'Evaluated cleanly on held-out A-n32-k5, F-n72-k4, M-n101-k10, and X-n101-k25.',
      'All metrics generated automatically from executed CSV/JSONL solver logs via analyze.py & generate_report.py.',
    ],
    pseudocode: `Small/Med (n<=31): 60 iters x 16 ants x 20 paired seeds
Large (n=71..100): 12-15 iters x 16 ants x 10 paired seeds
Probes (n=199,241): NFN & CW + 4.0s equal-time scaling runs`,
    complexity: 'Held-Out Generalization: 0.00% to 5.24% median BKS gap under fixed iterations',
    sandbox: 'benchmark_wilcoxon',
  },
  {
    num: 15,
    act: 'Act IV · Statistics',
    title: 'Wilcoxon Holm-Bonferroni Significance',
    durationShortSec: 22,
    durationFullSec: 80,
    sceneMode: 'city',
    cameraPos: [17, 13, 17],
    traceKey: 'an32_hybrid_aco',
    headline: 'Hybrid ACO beats ACS significantly (p_holm < 0.05, effect 1.000) across all 7 non-tied maps.',
    keyFact: 'A-n32-k5: p_holm = 0.00003 (Hybrid 785.0 vs ACS 962.5 across 20 paired seeds)',
    speakerNotes:
      'Inspect the paired Wilcoxon signed-rank test suite with Holm-Bonferroni family-wise correction: on every non-saturated benchmark (E-n13, City-18, B-n31, A-n32, F-n72, M-n101, X-n101), Hybrid dominates ACS on 100% of paired seeds.',
    theoryTitle: 'Nonparametric Paired Hypothesis Validation',
    formulas: [
      String.raw`H_0: \text{Median}(L_{\text{Hybrid}} - L_{\text{ACS}}) = 0 \quad\xrightarrow{\text{Wilcoxon + Holm}}\quad p_{(i)} \le \frac{\alpha}{m - i + 1}`,
    ],
    theoryBullets: [
      'Nonparametric paired Wilcoxon signed-rank handles skewed heuristic gap distributions without normality assumptions.',
      'Holm-Bonferroni step-down adjustment controls family-wise Type-I error across all 18 comparisons simultaneously.',
      'Rank effect r = 1.000 confirms every single paired seed favored Hybrid over canonical ACS on non-tied instances.',
    ],
    pseudocode: `diffs = [cost_acs[s] - cost_hybrid[s] for s in paired_seeds]
W, p_raw = wilcoxon(diffs)
p_holm = holm_step_down(sorted_p_values)`,
    complexity: 'Statistical Power: 7/7 non-saturated benchmarks significant at alpha = 0.05',
    sandbox: 'benchmark_wilcoxon',
  },
  {
    num: 16,
    act: 'Act IV · Ablations',
    title: 'Mechanism Ablations & Sensitivity',
    durationShortSec: 22,
    durationFullSec: 75,
    sceneMode: 'city',
    cameraPos: [15, 16, 15],
    traceKey: 'an32_hybrid_aco',
    headline: 'A-n32-k5 ladder: uniform 1638.5 -> heuristic 1008.5 -> ACS 950.0 -> Hybrid 785.0.',
    keyFact: 'Pheromone memory, heuristic distance, AND cross-route local search each earn their place',
    speakerNotes:
      'Break down our mechanism ablation matrix cleanly on A-n32-k5 (BKS 784): disabling both tau and eta yields 108.99% gap (1638.5); heuristic-only sits at 28.64%; canonical AS/ACS hit 11.86%/21.17%; full Hybrid hits 0.13%.',
    theoryTitle: 'Complementary Ablation Decomposition (H1 & H3)',
    formulas: [
      String.raw`\Delta_{\text{mem}} = 1008.5 \to 877.0\;(\text{AS}), \qquad \Delta_{\text{LS}} = 911.5 \to 785.0\;(\text{Hybrid})`,
    ],
    theoryBullets: [
      'Confirms H1: pheromone memory alpha > 0 reliably lowers cost well below heuristic-only sampling (beta=2.5, alpha=0).',
      'Colony size sweep (4 -> 32 ants) shows Hybrid reaches 784.0 exact median on A-n32-k5 at 32 ants.',
      'Evaporation rho sweep (0.0 -> 0.5) shows frozen-trail rho=0 degrades ACS to 27.68% gap vs 21.17% at rho=0.1.',
    ],
    pseudocode: `uniform_a0_b0 (1638.5) -> heuristic_a0_b2.5 (1008.5)
  -> canonical_acs (950.0) -> hybrid_2opt (911.5)
  -> canonical_as (877.0)  -> hybrid_2opt_relocate_swap (785.0)`,
    complexity: 'Ablation Suite: 1,450 controlled runs isolation-testing alpha, rho, ants, cl & LS',
    sandbox: 'local_search_ablation',
  },
  {
    num: 17,
    act: 'Act IV · Honest Limits',
    title: 'Equal Wall-Clock & Packing Traps',
    durationShortSec: 22,
    durationFullSec: 80,
    sceneMode: 'city',
    cameraPos: [19, 13, 19],
    traceKey: 'an32_acs',
    headline: 'Honest Negative (H2): Under 1.8s caps at n >= 100, Hybrid times out before Iteration 1.',
    keyFact: 'Pure AS/ACS hit 100% feasibility at 1.8s-4.0s while full LS hits 0.0% (no_feasible_found)',
    speakerNotes:
      'Present our strongest scientific honesty proof: under matched 0.8s-1.5s caps on n <= 71, completed Hybrid runs win in cost though feasibility drops (26.7%/6.7%/10.0%). At 1.8s on n >= 100, full 2opt+relocate+swap over 16 ants fails to complete Iteration 1!',
    theoryTitle: 'Compute-Budget Phase Transition (H2 & H4)',
    formulas: [
      String.raw`T_{\text{iter}}(\text{Hybrid}_{16}) > 1.8\text{s} \;\;(n \ge 100) \;\implies\; P(\text{feasible}) \to 0.0\%`,
    ],
    theoryBullets: [
      'Every single equal-wall-clock experiment ran strictly single-core sequential with benchmark telemetry.',
      'On tight anytime budgets for large graphs, lighter constructive AS/ACS or candidate-bounded LS outperforms full O(n^2) sweeps.',
      'On stress-greedy-trap, both NFN and Clarke-Wright fail while ACO & DP succeed (44.0); on stress-packing-trap, ACO logs no_feasible_found while exact_dp proves infeasibility.',
    ],
    pseudocode: `EqualWallClockGuard:
  telemetry_mode = "benchmark"  # zero teaching-event overhead
  single_core_sequential()      # zero worker IPC skew
  report BOTH feasible_rate AND median_cost`,
    complexity: 'Regime Boundary: Full LS dominates fixed-iters; unhybridized ACO stays feasible under strict caps',
    sandbox: 'equal_wall_clock',
  },
  {
    num: 18,
    act: 'Act V · Verification',
    title: 'Validator Guarantees & Open Lab',
    durationShortSec: 18,
    durationFullSec: 70,
    sceneMode: 'city',
    cameraPos: [16, 13, 17],
    traceKey: 'city_hybrid_aco',
    headline: '42 verified pytest contracts, transparent boundaries, and your interactive laboratory.',
    keyFact: 'Static symmetric homogeneous CVRP only — never overclaiming industrial HGS/VRPTW',
    speakerNotes:
      'Summarize our engineering standard (TSPLIB exactness, independent validator audit, 42/42 passing contracts, explicit static symmetric bounds) and open /lab live for audience interaction.',
    theoryTitle: 'Five Deterministic Validator Axioms',
    formulas: [
      String.raw`\bigsqcup_r S_r = V\!\setminus\!\{0\},\quad \forall r:\; q(S_r)\le Q,\quad |R|\le K,\quad \sum c = L`,
    ],
    theoryBullets: [
      'No Optimality Guarantee: Beyond n <= 12 DP/HiGHS proofs, ACO supplies validated feasible upper bounds only.',
      'Strict Scope Limits: Static deterministic symmetric costs — time windows (VRPTW), one-way speeds, and heterogeneous fleets need new schemas.',
      'Open Reproduction: Live FastAPI SSE lab (/lab), statistical tables & 6 SVGs (/research), CLI & tests (/docs).',
    ],
    pseudocode: `$ python -m pytest -v tests/contracts/ tests/api/ tests/solver/  # 42 passed
$ python -u tests/web/e2e_browser_qa.py  # 0 console/http/overflow errors`,
    complexity: 'Everything verifiable locally — zero fabricated curves, zero hidden fallbacks',
    sandbox: 'city_overview',
  },
];

// Real tiny-6 decision candidates recorded in tiny6_as_teaching (seq=7) for live probability simulator
const TINY6_DEMO_CANDIDATES = [
  { node: 1, demand: 5, tau: 0.002165, eta: 0.2, feasible: true, reason: null },
  { node: 3, demand: 8, tau: 0.002165, eta: 0.142857, feasible: false, reason: 'exceeds_capacity (8 > 7)' },
  { node: 4, demand: 4, tau: 0.002165, eta: 0.25, feasible: true, reason: null },
  { node: 5, demand: 3, tau: 0.002165, eta: 0.142857, feasible: true, reason: null },
  { node: 6, demand: 5, tau: 0.002165, eta: 0.083333, feasible: true, reason: null },
];

export function PresentPage({ quality, reducedMotion }: PresentPageProps) {
  const [searchParams, setSearchParams] = useSearchParams();
  const isCaptureMode = searchParams.get('mode') === 'capture';
  const initialChapter = Math.max(1, Math.min(CHAPTERS.length, Number(searchParams.get('chapter') || 1)));
  const [chapterIdx, setChapterIdx] = useState<number>(initialChapter - 1);
  const [paused, setPaused] = useState(false);
  const [hideHud, setHideHud] = useState(false);
  const [showHelp, setShowHelp] = useState(false);
  const [showMatrixDrawer, setShowMatrixDrawer] = useState(false);
  const [showTheoryPanel, setShowTheoryPanel] = useState(!isCaptureMode);
  const [theoryTab, setTheoryTab] = useState<'theory' | 'sandbox' | 'pseudo'>('theory');
  const [showNotes, setShowNotes] = useState(true);
  const [talkMode, setTalkMode] = useState<'full' | 'short'>('full');
  const [local2D, setLocal2D] = useState(false);
  const [talkSec, setTalkSec] = useState(0);
  const [chapterSec, setChapterSec] = useState(0);

  // Interactive Sandbox Parameters (client-side educational evaluators bound to real trace numbers)
  const [simAlpha, setSimAlpha] = useState(1.0);
  const [simBeta, setSimBeta] = useState(2.5);
  const [simRho, setSimRho] = useState(0.1);
  const [simQ0, setSimQ0] = useState(0.9);
  const [simDx, setSimDx] = useState(0);
  const [simDy, setSimDy] = useState(2.5);
  const [simStepOffset, setSimStepOffset] = useState(0);
  const [benchRegime, setBenchRegime] = useState<'fixed_iterations' | 'equal_wall_clock'>('fixed_iterations');

  const chapter = CHAPTERS[chapterIdx] ?? CHAPTERS[0];
  const trace = useMemo(() => getOfflineTrace(chapter.traceKey) ?? getOfflineTrace('city_hybrid_aco')!, [chapter.traceKey]);
  const instance = useMemo(
    () => getOfflineInstance(trace.instance_id) ?? getOfflineInstance('synthetic-city-18')!,
    [trace.instance_id]
  );

  // Compute playback event index synced with chapter clock (+ optional manual step offset)
  const targetEventIdx = useMemo(() => {
    const dur = talkMode === 'short' ? chapter.durationShortSec : chapter.durationFullSec;
    const frac = Math.min(1, chapterSec / Math.max(4, dur * 0.65));
    const base = Math.floor(frac * trace.events.length);
    return Math.max(0, Math.min(trace.events.length - 1, base + simStepOffset));
  }, [chapter, talkMode, chapterSec, trace.events.length, simStepOffset]);

  const replayState = useMemo(
    () => reconstructReplayState(instance, trace.events, trace.result, targetEventIdx),
    [instance, trace.events, trace.result, targetEventIdx]
  );

  const goChapter = useCallback(
    (nextIdx: number) => {
      const clamped = Math.max(0, Math.min(CHAPTERS.length - 1, nextIdx));
      setChapterIdx(clamped);
      setChapterSec(0);
      setSimStepOffset(0);
      setShowMatrixDrawer(false);
      setSearchParams({ chapter: String(clamped + 1) }, { replace: true });
    },
    [setSearchParams]
  );

  useEffect(() => {
    const p = Number(searchParams.get('chapter'));
    if (p >= 1 && p <= CHAPTERS.length && p - 1 !== chapterIdx) {
      setChapterIdx(p - 1);
      setChapterSec(0);
      setSimStepOffset(0);
    }
  }, [searchParams, chapterIdx]);

  useEffect(() => {
    if (paused) return;
    const t = window.setInterval(() => {
      setTalkSec((s) => s + 0.25);
      setChapterSec((s) => s + 0.25);
    }, 250);
    return () => window.clearInterval(t);
  }, [paused]);

  // Comprehensive Keyboard Controls (1..9 -> Ch1..9, 0 -> Ch10, [ / ] / PageUp / PageDown -> Prev/Next Ch)
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement || e.target instanceof HTMLSelectElement) {
        return;
      }
      if (e.key === 'PageDown' || e.key === 'Enter' || e.key === ']' || e.key.toLowerCase() === 'l') {
        e.preventDefault();
        goChapter(chapterIdx + 1);
      } else if (e.key === 'PageUp' || e.key === '[' || e.key.toLowerCase() === 'j') {
        e.preventDefault();
        goChapter(chapterIdx - 1);
      } else if (e.key === ' ' || e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setPaused((p) => !p);
      } else if (e.key === 'ArrowRight') {
        e.preventDefault();
        setChapterSec((s) => s + 2);
      } else if (e.key === 'ArrowLeft') {
        e.preventDefault();
        setChapterSec((s) => Math.max(0, s - 2));
      } else if (e.key.toLowerCase() === 'r') {
        setChapterSec(0);
        setSimStepOffset(0);
      } else if (e.key.toLowerCase() === 'h') {
        setHideHud((h) => !h);
      } else if (e.key.toLowerCase() === 't') {
        setShowTheoryPanel((v) => !v);
      } else if (e.key.toLowerCase() === 'v') {
        setLocal2D((v) => !v);
      } else if (e.key.toLowerCase() === 'n') {
        setShowNotes((n) => !n);
      } else if (e.key.toLowerCase() === 'm') {
        setShowMatrixDrawer((m) => !m);
      } else if (e.key.toLowerCase() === 'f') {
        if (!document.fullscreenElement) {
          document.documentElement.requestFullscreen?.().catch(() => {});
        } else {
          document.exitFullscreen?.().catch(() => {});
        }
      } else if (e.key === '?') {
        setShowHelp((v) => !v);
      } else if (/^[1-9]$/.test(e.key)) {
        goChapter(Number(e.key) - 1);
      } else if (e.key === '0') {
        goChapter(9);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [chapterIdx, goChapter]);

  // Interactive probability computation matching solver formula exactly
  const simulatedProbs = useMemo(() => {
    const raw = TINY6_DEMO_CANDIDATES.map((c) => {
      if (!c.feasible) return { ...c, weight: 0, prob: 0 };
      const w = Math.pow(c.tau, simAlpha) * Math.pow(c.eta, simBeta);
      return { ...c, weight: w, prob: 0 };
    });
    const sumW = raw.reduce((s, r) => s + r.weight, 0);
    return raw.map((r) => ({ ...r, prob: sumW > 0 ? r.weight / sumW : r.feasible ? 0.25 : 0 }));
  }, [simAlpha, simBeta]);

  // Real TSPLIB rounding probe
  const euclidRaw = Math.hypot(simDx, simDy);
  const tsplibInt = Math.floor(euclidRaw + 0.5);
  const jsBankersRounded = Math.round(euclidRaw * 1e9) / 1e9;
  const pyBankersExample =
    Math.abs((euclidRaw % 1) - 0.5) < 1e-9 && Math.floor(euclidRaw) % 2 === 0 ? Math.floor(euclidRaw) : Math.round(euclidRaw);

  const summaryRows = useMemo(() => {
    const rows = Array.isArray(BUNDLED_BENCHMARK_SUMMARY.standard_summary)
      ? (BUNDLED_BENCHMARK_SUMMARY.standard_summary as any[])
      : [];
    return rows.filter((r) => r.regime === benchRegime && (r.algorithm === 'hybrid_aco' || r.algorithm === 'acs' || r.algorithm === 'as'));
  }, [benchRegime]);

  const wilcoxonRows = useMemo(
    () =>
      Array.isArray(BUNDLED_BENCHMARK_SUMMARY.wilcoxon_tests)
        ? (BUNDLED_BENCHMARK_SUMMARY.wilcoxon_tests as any[]).filter((w) => w.algo_a === 'acs' && w.algo_b === 'hybrid_aco')
        : [],
    []
  );

  const formatTimer = (sec: number) => {
    const m = Math.floor(sec / 60);
    const s = Math.floor(sec % 60);
    return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
  };

  const effectiveQuality: QualityPreset = local2D ? '2d' : quality;

  return (
    <div style={{ position: 'relative', minHeight: 'calc(100vh - 58px)', background: '#060A13', overflow: 'hidden' }}>
      {/* Fullscreen Procedural 3D / 2D Stage */}
      <div style={{ position: 'absolute', inset: 0 }}>
        <LazyCityScene
          instance={instance}
          routes={replayState.bestRoutes.length > 0 ? replayState.bestRoutes : replayState.activeRoutes}
          routeDetails={replayState.bestRouteDetails}
          pheromoneEdges={replayState.pheromoneEdges}
          candidates={replayState.candidatesSnapshot}
          quality={effectiveQuality}
          cameraMode="narrative"
          sceneMode={chapter.sceneMode}
          narrativePose={{ position: chapter.cameraPos, target: [0, 0, 0] }}
          showRoutes={chapter.num !== 1}
          showPheromone={chapter.num >= 4}
          showVehicles={chapter.num >= 2 && chapter.num !== 4 && chapter.num !== 5}
          reducedMotion={reducedMotion || paused}
          height="100%"
          title={`Presenter Chapter ${chapter.num}`}
        />
      </div>

      {/* Data-Synchronized Broadcast & Theory Overlays */}
      <div
        style={{
          position: 'relative',
          zIndex: 5,
          minHeight: 'calc(100vh - 58px)',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
          padding: '1.1rem 1.4rem 5.4rem',
          pointerEvents: 'none',
          gap: '0.85rem',
        }}
      >
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'flex-start',
            flexWrap: 'wrap',
            gap: '0.9rem',
          }}
        >
          {/* Left Editorial Headline Card */}
          <div className="panel" style={{ padding: '0.85rem 1.05rem', maxWidth: 620, pointerEvents: 'auto' }}>
            <div style={{ display: 'flex', gap: '0.45rem', alignItems: 'center', marginBottom: '0.4rem', flexWrap: 'wrap' }}>
              <span className="badge badge-mint">{chapter.act}</span>
              <span className="badge font-mono">
                Chapter {chapter.num} / {CHAPTERS.length}
              </span>
              <span className="font-mono" style={{ fontSize: '0.68rem', color: 'var(--ivory-muted)' }}>
                ev {targetEventIdx + 1}/{trace.events.length} · cost {replayState.bestCost ?? '—'}
              </span>
            </div>
            <h1 style={{ fontSize: 'clamp(1.25rem, 2.4vw, 1.95rem)', lineHeight: 1.12 }}>{chapter.headline}</h1>
            <p className="font-mono" style={{ margin: '0.42rem 0 0', fontSize: '0.79rem', color: 'var(--blue)' }}>
              {chapter.keyFact}
            </p>
            {/* Subtle progress bar across all 18 chapters */}
            <div style={{ marginTop: '0.55rem', height: 2, background: 'rgba(148,179,255,0.16)', borderRadius: 2, overflow: 'hidden' }}>
              <div
                style={{
                  width: `${((chapterIdx + 1) / CHAPTERS.length) * 100}%`,
                  height: '100%',
                  background: 'linear-gradient(90deg, #38E8B0, #5CB8FF)',
                  transition: 'width 280ms var(--ease-out-expo)',
                }}
              />
            </div>
          </div>

          {/* Right Interactive Theory & Sandbox Drawer (or clean formula on mode=capture) */}
          {isCaptureMode && chapter.num === 4 ? (
            <div className="panel" style={{ padding: '0.7rem 1rem', pointerEvents: 'auto' }}>
              <MathFormula
                display
                tex={String.raw`p_{ij} = \frac{\tau_{ij}^{\alpha}\eta_{ij}^{\beta}}{\sum_{k \in F_i} \tau_{ik}^{\alpha}\eta_{ik}^{\beta}}`}
              />
            </div>
          ) : (
            showTheoryPanel &&
            !hideHud && (
              <aside
                className="panel"
                aria-label="Interactive Theory Studio"
                style={{
                  width: 'min(100%, 490px)',
                  maxHeight: '62vh',
                  overflowY: 'auto',
                  padding: '0.85rem 1rem',
                  pointerEvents: 'auto',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '0.65rem',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
                  <div style={{ fontSize: '0.74rem', color: 'var(--mint)', fontWeight: 700 }} className="font-mono">
                    {chapter.theoryTitle}
                  </div>
                  <div className="seg-capsule">
                    <button
                      type="button"
                      className={`seg-btn ${theoryTab === 'theory' ? 'active-mint' : ''}`}
                      onClick={() => setTheoryTab('theory')}
                      style={{ minHeight: 22, padding: '0.1rem 0.5rem', fontSize: '0.69rem' }}
                    >
                      <BookOpen size={11} /> Equations
                    </button>
                    <button
                      type="button"
                      className={`seg-btn ${theoryTab === 'sandbox' ? 'active-mint' : ''}`}
                      onClick={() => setTheoryTab('sandbox')}
                      style={{ minHeight: 22, padding: '0.1rem 0.5rem', fontSize: '0.69rem' }}
                    >
                      <Sliders size={11} /> Interactive
                    </button>
                    <button
                      type="button"
                      className={`seg-btn ${theoryTab === 'pseudo' ? 'active-mint' : ''}`}
                      onClick={() => setTheoryTab('pseudo')}
                      style={{ minHeight: 22, padding: '0.1rem 0.5rem', fontSize: '0.69rem' }}
                    >
                      Code
                    </button>
                  </div>
                </div>

                {theoryTab === 'theory' && (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '0.55rem' }}>
                    {chapter.formulas.map((tex, i) => (
                      <div key={i} className="panel-solid" style={{ padding: '0.45rem 0.65rem', overflowX: 'auto' }}>
                        <MathFormula display tex={tex} />
                      </div>
                    ))}
                    <ul style={{ margin: 0, paddingLeft: '1.1rem', fontSize: '0.79rem', color: 'var(--ivory-muted)', lineHeight: 1.5 }}>
                      {chapter.theoryBullets.map((b, i) => (
                        <li key={i} style={{ marginBottom: '0.25rem' }}>
                          {b}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {theoryTab === 'sandbox' && (
                  <div className="panel-solid" style={{ padding: '0.75rem', display: 'flex', flexDirection: 'column', gap: '0.55rem' }}>
                    {chapter.sandbox === 'capacity_probability' && (
                      <>
                        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
                          <label className="field-label font-mono">
                            alpha (pheromone) = {simAlpha.toFixed(1)}
                            <input
                              type="range"
                              min={0}
                              max={3}
                              step={0.1}
                              value={simAlpha}
                              onChange={(e) => setSimAlpha(Number(e.target.value))}
                              style={{ accentColor: '#38E8B0' }}
                            />
                          </label>
                          <label className="field-label font-mono">
                            beta (visibility) = {simBeta.toFixed(1)}
                            <input
                              type="range"
                              min={0}
                              max={5}
                              step={0.1}
                              value={simBeta}
                              onChange={(e) => setSimBeta(Number(e.target.value))}
                              style={{ accentColor: '#5CB8FF' }}
                            />
                          </label>
                        </div>
                        <div className="font-mono" style={{ fontSize: '0.72rem', color: 'var(--ivory-muted)' }}>
                          Live <code style={{ color: 'var(--ivory)' }}>tiny-6</code> decision response (Q_rem = 7):
                        </div>
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.3rem' }}>
                          {simulatedProbs.map((c) => (
                            <div key={c.node} style={{ display: 'grid', gridTemplateColumns: '48px 1fr 64px', gap: '0.4rem', alignItems: 'center', fontSize: '0.72rem' }} className="font-mono">
                              <span style={{ color: c.feasible ? '#EDEFE9' : '#F87171' }}>#{c.node} (q={c.demand})</span>
                              <div style={{ height: 7, background: '#070B12', borderRadius: 4, overflow: 'hidden' }}>
                                <div
                                  style={{
                                    width: `${(c.prob * 100).toFixed(1)}%`,
                                    height: '100%',
                                    background: c.feasible ? 'linear-gradient(90deg, #38E8B0, #5CB8FF)' : '#F87171',
                                    transition: 'width 140ms ease',
                                  }}
                                />
                              </div>
                              <span style={{ textAlign: 'right', color: c.feasible ? '#38E8B0' : '#F87171' }}>
                                {c.feasible ? `${(c.prob * 100).toFixed(1)}%` : 'MASKED'}
                              </span>
                            </div>
                          ))}
                        </div>
                      </>
                    )}

                    {chapter.sandbox === 'tsplib_metric' && (
                      <>
                        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
                          <label className="field-label font-mono">
                            Delta X
                            <input
                              type="number"
                              step={0.5}
                              className="field-input font-mono"
                              value={simDx}
                              onChange={(e) => setSimDx(Number(e.target.value) || 0)}
                            />
                          </label>
                          <label className="field-label font-mono">
                            Delta Y
                            <input
                              type="number"
                              step={0.5}
                              className="field-input font-mono"
                              value={simDy}
                              onChange={(e) => setSimDy(Number(e.target.value) || 0)}
                            />
                          </label>
                        </div>
                        <div className="font-mono" style={{ fontSize: '0.75rem', lineHeight: 1.65 }}>
                          <div>Continuous hypot(dx, dy) = {jsBankersRounded}</div>
                          <div style={{ color: 'var(--mint)' }}>TSPLIB floor(d + 0.5) = {tsplibInt}</div>
                          <div style={{ color: pyBankersExample !== tsplibInt ? 'var(--danger)' : 'var(--ivory-muted)' }}>
                            Python round(d) = {pyBankersExample}{' '}
                            {pyBankersExample !== tsplibInt ? '<- MISMATCH DETECTED!' : '(agrees)'}
                          </div>
                        </div>
                      </>
                    )}

                    {chapter.sandbox === 'pheromone_decay' && (
                      <>
                        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
                          <label className="field-label font-mono">
                            Evaporation rho = {simRho.toFixed(2)}
                            <input
                              type="range"
                              min={0}
                              max={0.8}
                              step={0.05}
                              value={simRho}
                              onChange={(e) => setSimRho(Number(e.target.value))}
                              style={{ accentColor: '#FFAD5C' }}
                            />
                          </label>
                          <label className="field-label font-mono">
                            ACS greedy q0 = {simQ0.toFixed(2)}
                            <input
                              type="range"
                              min={0}
                              max={1}
                              step={0.05}
                              value={simQ0}
                              onChange={(e) => setSimQ0(Number(e.target.value))}
                              style={{ accentColor: '#38E8B0' }}
                            />
                          </label>
                        </div>
                        <div className="font-mono" style={{ fontSize: '0.73rem', color: 'var(--ivory-muted)', lineHeight: 1.6 }}>
                          <div>Initial tiny-6 tau0 = 0.002165</div>
                          <div>After evaporation (1 - rho)*tau0 = {((1 - simRho) * 0.002165).toFixed(6)}</div>
                          <div style={{ color: 'var(--mint)' }}>
                            After AS tour deposit (L=59, C=1): {(((1 - simRho) * 0.002165) + 1 / 59).toFixed(6)}
                          </div>
                          <div>ACS greedy selection probability: {(simQ0 * 100).toFixed(0)}% deterministic / {((1 - simQ0) * 100).toFixed(0)}% roulette</div>
                        </div>
                      </>
                    )}

                    {(chapter.sandbox === 'city_overview' || chapter.sandbox === 'local_search_ablation') && (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.45rem' }}>
                        <div className="font-mono" style={{ fontSize: '0.72rem', color: 'var(--ivory-muted)' }}>
                          Trace Playback Micro-Step (adjust chapter frame directly):
                        </div>
                        <div style={{ display: 'flex', gap: '0.4rem', alignItems: 'center' }}>
                          <button type="button" className="btn" style={{ minHeight: 28, padding: '0.1rem 0.5rem', fontSize: '0.72rem' }} onClick={() => setSimStepOffset((v) => v - 5)}>
                            -5 Events
                          </button>
                          <button type="button" className="btn btn-blue" style={{ minHeight: 28, padding: '0.1rem 0.5rem', fontSize: '0.72rem' }} onClick={() => setSimStepOffset((v) => v + 5)}>
                            +5 Events
                          </button>
                          <span className="font-mono" style={{ fontSize: '0.72rem', color: 'var(--mint)' }}>
                            Best: {replayState.bestCost ?? '—'} · Iter: {replayState.iteration}
                          </span>
                        </div>
                        <div className="font-mono" style={{ fontSize: '0.71rem', color: 'var(--ivory-muted)' }}>
                          A-n32-k5 Verified Ablation Ladder (BKS = 784): uniform 1638.5 → heuristic 1008.5 → ACS 950.0 → 2-opt 911.5 → Hybrid 785.0.
                        </div>
                      </div>
                    )}

                    {(chapter.sandbox === 'benchmark_wilcoxon' || chapter.sandbox === 'equal_wall_clock') && (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.45rem' }}>
                        <div style={{ display: 'flex', gap: '0.35rem', alignItems: 'center', justifyContent: 'space-between' }}>
                          <span className="font-mono" style={{ fontSize: '0.71rem', color: 'var(--ivory-muted)' }}>
                            Regime Filter:
                          </span>
                          <div className="seg-capsule">
                            <button
                              type="button"
                              className={`seg-btn ${benchRegime === 'fixed_iterations' ? 'active-mint' : ''}`}
                              onClick={() => setBenchRegime('fixed_iterations')}
                              style={{ minHeight: 20, padding: '0.08rem 0.45rem', fontSize: '0.67rem' }}
                            >
                              Fixed Iters
                            </button>
                            <button
                              type="button"
                              className={`seg-btn ${benchRegime === 'equal_wall_clock' ? 'active-mint' : ''}`}
                              onClick={() => setBenchRegime('equal_wall_clock')}
                              style={{ minHeight: 20, padding: '0.08rem 0.45rem', fontSize: '0.67rem' }}
                            >
                              Equal Clock
                            </button>
                          </div>
                        </div>
                        <div style={{ maxHeight: 165, overflowY: 'auto' }}>
                          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.69rem' }} className="font-mono">
                            <thead>
                              <tr style={{ color: 'var(--ivory-muted)', borderBottom: '1px solid var(--border-subtle)' }}>
                                <th align="left">Map</th>
                                <th align="left">Algo</th>
                                <th align="right">Med</th>
                                <th align="right">Gap</th>
                                <th align="right">Feas</th>
                              </tr>
                            </thead>
                            <tbody>
                              {summaryRows.slice(0, 12).map((r, i) => (
                                <tr key={i} style={{ borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                                  <td>{r.instance_id}</td>
                                  <td style={{ color: r.algorithm === 'hybrid_aco' ? '#38E8B0' : '#5CB8FF' }}>{r.algorithm}</td>
                                  <td align="right">{r.median_cost != null ? Number(r.median_cost).toFixed(1) : '—'}</td>
                                  <td align="right">{r.median_gap_pct != null ? `${Number(r.median_gap_pct).toFixed(2)}%` : '—'}</td>
                                  <td align="right">{r.feasible_rate != null ? `${(Number(r.feasible_rate) * 100).toFixed(0)}%` : '—'}</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                        {chapter.sandbox === 'benchmark_wilcoxon' && wilcoxonRows.length > 0 && (
                          <div className="font-mono" style={{ fontSize: '0.68rem', color: 'var(--mint)' }}>
                            Wilcoxon sig (p_holm &lt; 0.05): {wilcoxonRows.filter((w) => w.significant_holm_0_05).length}/{wilcoxonRows.length} comparisons (Hybrid vs ACS).
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                )}

                {theoryTab === 'pseudo' && (
                  <div className="panel-solid" style={{ padding: '0.65rem 0.75rem' }}>
                    <pre className="font-mono" style={{ margin: 0, fontSize: '0.73rem', color: '#EDEFE9', overflowX: 'auto', lineHeight: 1.48 }}>
                      {chapter.pseudocode}
                    </pre>
                    <div className="font-mono" style={{ marginTop: '0.45rem', fontSize: '0.7rem', color: 'var(--amber)' }}>
                      {chapter.complexity}
                    </div>
                  </div>
                )}
              </aside>
            )
          )}
        </div>

        {/* Bottom Speaker Cue Card */}
        {showNotes && !hideHud && (
          <div className="panel" style={{ padding: '0.65rem 0.95rem', maxWidth: 780, pointerEvents: 'auto', alignSelf: 'center' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.75rem' }}>
              <span style={{ fontSize: '0.69rem', color: 'var(--amber)', textTransform: 'uppercase', letterSpacing: '0.07em' }} className="font-mono">
                ■ Speaker Cue · {chapter.title} ({chapter.num}/18)
              </span>
              <span className="font-mono" style={{ fontSize: '0.68rem', color: 'var(--slate-muted)' }}>
                [{formatTimer(chapterSec)} / {talkMode === 'short' ? chapter.durationShortSec : chapter.durationFullSec}s]
              </span>
            </div>
            <p style={{ margin: '0.22rem 0 0', fontSize: '0.84rem', color: 'var(--ivory)' }}>{chapter.speakerNotes}</p>
          </div>
        )}
      </div>

      {/* Expandable 18-Chapter Spatial Matrix Drawer (tubaozkan.com wireframe drawer inspiration) */}
      {showMatrixDrawer && !hideHud && (
        <div
          role="dialog"
          aria-label="18-Chapter Navigation Matrix"
          style={{
            position: 'fixed',
            bottom: 66,
            left: '50%',
            transform: 'translateX(-50%)',
            zIndex: 35,
            width: 'min(95vw, 860px)',
            maxHeight: '58vh',
            overflowY: 'auto',
            padding: '0.9rem',
          }}
          className="panel-solid"
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.6rem' }}>
            <span className="font-mono" style={{ fontSize: '0.76rem', color: 'var(--mint)' }}>
              CHAPTER INDEX MATRIX (01 – 18 · KEYS 1–9, 0, [ / ])
            </span>
            <button type="button" className="btn" style={{ minHeight: 26, padding: '0.1rem 0.45rem' }} onClick={() => setShowMatrixDrawer(false)}>
              <X size={14} />
            </button>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(175px, 1fr))', gap: '0.45rem' }}>
            {CHAPTERS.map((c, idx) => (
              <button
                key={c.num}
                type="button"
                onClick={() => goChapter(idx)}
                className="wireframe-card"
                style={{
                  textAlign: 'left',
                  padding: '0.5rem 0.65rem',
                  cursor: 'pointer',
                  borderColor: idx === chapterIdx ? '#38E8B0' : undefined,
                  background: idx === chapterIdx ? 'rgba(56, 232, 176, 0.14)' : undefined,
                }}
              >
                <div className="font-mono" style={{ fontSize: '0.64rem', color: idx === chapterIdx ? 'var(--mint)' : 'var(--blue)' }}>
                  {String(c.num).padStart(2, '0')} · {c.act}
                </div>
                <div style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--ivory)', marginTop: '0.15rem' }}>
                  {c.title}
                </div>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Presenter Control HUD */}
      {!hideHud ? (
        <div
          style={{
            position: 'fixed',
            bottom: 10,
            left: '50%',
            transform: 'translateX(-50%)',
            zIndex: 30,
            width: 'min(97vw, 1140px)',
            background: 'rgba(8, 13, 24, 0.92)',
            backdropFilter: 'blur(12px)',
            border: '1px solid rgba(148, 179, 255, 0.22)',
            borderRadius: 10,
            padding: '0.45rem 0.8rem',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            flexWrap: 'wrap',
            gap: '0.45rem',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
            <button type="button" className="btn" disabled={chapterIdx === 0} onClick={() => goChapter(chapterIdx - 1)} aria-label="Previous chapter" style={{ minHeight: 30, padding: '0.2rem 0.5rem' }}>
              <ChevronLeft size={15} />
            </button>
            <button type="button" className="btn btn-primary" onClick={() => setPaused((p) => !p)} aria-label={paused ? 'Play' : 'Pause'} style={{ minHeight: 30, padding: '0.2rem 0.6rem' }}>
              {paused ? <Play size={14} /> : <Pause size={14} />}
            </button>
            <button type="button" className="btn" disabled={chapterIdx === CHAPTERS.length - 1} onClick={() => goChapter(chapterIdx + 1)} aria-label="Next chapter" style={{ minHeight: 30, padding: '0.2rem 0.5rem' }}>
              <ChevronRight size={15} />
            </button>
            <button
              type="button"
              className="btn"
              onClick={() => {
                setChapterSec(0);
                setSimStepOffset(0);
              }}
              aria-label="Replay chapter"
              style={{ minHeight: 30, padding: '0.2rem 0.5rem' }}
            >
              <RotateCcw size={13} />
            </button>

            <button
              type="button"
              className={`btn ${showMatrixDrawer ? 'btn-primary' : 'btn-blue'}`}
              onClick={() => setShowMatrixDrawer((v) => !v)}
              aria-label="Open 18-chapter matrix"
              style={{ minHeight: 30, padding: '0.2rem 0.6rem', fontSize: '0.73rem' }}
            >
              <Grid size={13} /> {String(chapter.num).padStart(2, '0')} / {CHAPTERS.length}
            </button>
          </div>

          {/* 18-Chapter Compact Scrub Strip */}
          <div className="hide-md" style={{ display: 'flex', gap: '0.2rem', alignItems: 'center' }}>
            {CHAPTERS.map((c, idx) => (
              <button
                key={c.num}
                type="button"
                aria-label={`Jump to chapter ${c.num}`}
                title={`${c.num}. ${c.title}`}
                onClick={() => goChapter(idx)}
                style={{
                  width: 20,
                  height: 22,
                  borderRadius: 4,
                  border: idx === chapterIdx ? '1px solid #38E8B0' : '1px solid rgba(148,179,255,0.18)',
                  background: idx === chapterIdx ? 'var(--mint)' : idx < chapterIdx ? 'rgba(56,232,176,0.16)' : 'rgba(16,28,48,0.85)',
                  color: idx === chapterIdx ? 'var(--bg-obsidian)' : 'var(--ivory)',
                  fontSize: '0.66rem',
                  fontWeight: 700,
                  cursor: 'pointer',
                  padding: 0,
                }}
              >
                {c.num}
              </button>
            ))}
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', fontSize: '0.74rem' }} className="font-mono">
            <Clock size={13} color="#5CB8FF" />
            <span>{formatTimer(talkSec)}</span>

            <div className="seg-capsule" aria-label="Presenter Spatial 2D/3D Toggle">
              <button
                type="button"
                className={`seg-btn ${local2D ? 'active-mint' : ''}`}
                onClick={() => setLocal2D(true)}
                style={{ minHeight: 20, padding: '0.06rem 0.42rem', fontSize: '0.67rem' }}
              >
                2D
              </button>
              <button
                type="button"
                className={`seg-btn ${!local2D ? 'active' : ''}`}
                onClick={() => setLocal2D(false)}
                style={{ minHeight: 20, padding: '0.06rem 0.42rem', fontSize: '0.67rem' }}
              >
                3D
              </button>
            </div>

            <button
              type="button"
              className="btn"
              style={{ minHeight: 28, padding: '0.12rem 0.45rem', fontSize: '0.71rem' }}
              onClick={() => setTalkMode((m) => (m === 'full' ? 'short' : 'full'))}
            >
              {talkMode === 'full' ? '22m' : '6m'}
            </button>
            <button
              type="button"
              className={`btn ${showTheoryPanel ? 'btn-primary' : ''}`}
              style={{ minHeight: 28, padding: '0.12rem 0.45rem', fontSize: '0.71rem' }}
              onClick={() => setShowTheoryPanel((v) => !v)}
            >
              Theory
            </button>
            <button
              type="button"
              className="btn"
              style={{ minHeight: 28, padding: '0.12rem 0.45rem', fontSize: '0.71rem' }}
              onClick={() => setShowNotes((n) => !n)}
            >
              Notes
            </button>
            <button
              type="button"
              className="btn"
              aria-label="Hide presenter HUD (H)"
              style={{ minHeight: 28, padding: '0.12rem 0.42rem' }}
              onClick={() => setHideHud(true)}
            >
              <EyeOff size={13} />
            </button>
            <button
              type="button"
              className="btn"
              aria-label="Toggle fullscreen (F)"
              style={{ minHeight: 28, padding: '0.12rem 0.42rem' }}
              onClick={() => {
                if (!document.fullscreenElement) document.documentElement.requestFullscreen?.().catch(() => {});
                else document.exitFullscreen?.().catch(() => {});
              }}
            >
              <Maximize2 size={13} />
            </button>
            <button
              type="button"
              className="btn"
              aria-label="Keyboard shortcuts (?)"
              style={{ minHeight: 28, padding: '0.12rem 0.42rem' }}
              onClick={() => setShowHelp((v) => !v)}
            >
              <HelpCircle size={13} />
            </button>
            <Link to="/lab" className="btn btn-blue" style={{ minHeight: 28, padding: '0.12rem 0.5rem', fontSize: '0.71rem', textDecoration: 'none' }}>
              Lab
            </Link>
          </div>
        </div>
      ) : (
        <button
          type="button"
          className="btn"
          onClick={() => setHideHud(false)}
          style={{ position: 'fixed', bottom: 14, right: 14, zIndex: 30, opacity: 0.78 }}
          aria-label="Show presenter HUD"
        >
          <Eye size={14} /> Show HUD (H)
        </button>
      )}

      {showHelp && (
        <div
          role="dialog"
          aria-modal="true"
          onClick={() => setShowHelp(false)}
          style={{ position: 'fixed', inset: 0, zIndex: 60, background: 'rgba(4,7,14,0.82)', display: 'grid', placeItems: 'center', padding: '1rem' }}
        >
          <div className="panel-solid" onClick={(e) => e.stopPropagation()} style={{ maxWidth: 460, width: '100%', padding: '1.25rem' }}>
            <h2 style={{ fontSize: '1.15rem', marginBottom: '0.75rem' }}>Presenter Keyboard Controls (18 Chapters)</h2>
            <ul style={{ margin: 0, paddingLeft: '1.1rem', fontSize: '0.82rem', color: 'var(--ivory-muted)', lineHeight: 1.75 }} className="font-mono">
              <li>PageDown / Enter / ] / L: Next chapter (01–18)</li>
              <li>PageUp / [ / J: Previous chapter</li>
              <li>1 – 9, 0: Jump directly to chapters 1–10</li>
              <li>M: Toggle 18-chapter visual matrix drawer</li>
              <li>T: Toggle Theory &amp; Interactive Sandbox drawer</li>
              <li>V: Toggle 2D Vector / 3D WebGL view</li>
              <li>Space / K: Pause / Play · Left / Right: Scrub -/+2s</li>
              <li>R: Replay chapter · N: Notes · H: Hide HUD · F: Fullscreen</li>
            </ul>
            <button type="button" className="btn btn-primary" style={{ marginTop: '1rem', width: '100%' }} onClick={() => setShowHelp(false)}>
              Close
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
