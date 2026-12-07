import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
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
  Crosshair,
  Layers,
  Maximize2,
  Minus,
  Pause,
  Play,
  Plus,
  RotateCcw,
  Sliders,
  X,
} from 'lucide-react';
import { getRouteColor, type CandidatesScoredPayload, type Instance, type OfflineTraceBundle, type QualityPreset, type RunResult, type TraceEvent } from '../contracts/types';
import { BUNDLED_BENCHMARK_SUMMARY, getOfflineInstance, getOfflineTrace } from '../data/offlineData';
import { computeRouteDistance, reconstructReplayState } from '../engine/replayMachine';
import type { CameraMode, SceneMode } from '../three/CityScene3D';
import { LazyCityScene } from '../components/LazyCityScene';
import { MathFormula } from '../components/MathFormula';
import an32AcsArtifact from '../../../artifacts/traces/an32_acs.json';
import an32HybridArtifact from '../../../artifacts/traces/an32_hybrid_aco.json';
import '../styles/presenter.css';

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

const STUDY = BUNDLED_BENCHMARK_SUMMARY;
const STUDY_ROWS = (STUDY.standard_summary ?? []) as Record<string, any>[];
const STUDY_TESTS = (STUDY.wilcoxon_tests ?? []) as Record<string, any>[];
const STUDY_ABLATIONS = (STUDY.ablation_summary ?? []) as Record<string, any>[];
const STUDY_COUNTS = (STUDY.counts ?? {}) as Record<string, number>;
const TOTAL_RUNS = Object.values(STUDY_COUNTS).reduce((sum, count) => sum + Number(count), 0);
const CALIBRATION = STUDY.calibration_manifest as Record<string, any> | undefined;
const TEAM_MEMBERS = [
  'Akram KAID',
  'Nouar Mohamed Elhafnaoui',
  'Mihi Badis',
] as const;
const fixedHybrid = (id: string) => STUDY_ROWS.find(r => r.instance_id === id && r.algorithm === 'hybrid_aco' && r.regime === 'fixed_iterations');
const ablation = (tag: string) => STUDY_ABLATIONS.find(r => r.instance_id === 'A-n32-k5' && r.regime === 'mechanism_ablation' && r.tag === tag);
const fmt = (value: unknown, digits = 1) => value == null ? 'unavailable' : Number(value).toFixed(digits);
const AN32_FIXED = fixedHybrid('A-n32-k5');
const AN32_TEST = STUDY_TESTS.find(r => r.instance_id === 'A-n32-k5' && r.algo_a === 'acs' && r.algo_b === 'hybrid_aco' && r.regime === 'fixed_iterations');
const HYBRID_ACS_TESTS = STUDY_TESTS.filter(r => r.algo_a === 'acs' && r.algo_b === 'hybrid_aco' && r.regime === 'fixed_iterations');
const CITY_NFN = getOfflineTrace('city_nn_baseline')!;
const CITY_HYBRID = getOfflineTrace('city_hybrid_aco')!;
const CITY_CW = getOfflineTrace('city_cw_baseline')!;
const CITY_NFN_COST = CITY_NFN.result.best_solution?.cost ?? 0;
const CITY_HYBRID_COST = CITY_HYBRID.result.best_solution?.cost ?? 0;
const CURRENT_BUDGET_ROWS = STUDY_ROWS.filter(r => r.algorithm === 'hybrid_aco' && (r.regime === 'equal_wall_clock' || r.regime === 'scaling_probe'));
const BUDGET_RUNS = CURRENT_BUDGET_ROWS.reduce((sum, row) => sum + Number(row.n_seeds ?? 0), 0);
const BUDGET_VALID = CURRENT_BUDGET_ROWS.reduce((sum, row) => sum + Number(row.feasible_count ?? 0), 0);

interface PresenterTraceArtifact { instance: Instance; result: RunResult; events: TraceEvent[] }
const A_N32_ARTIFACTS: Record<string, PresenterTraceArtifact> = {
  an32_acs: an32AcsArtifact as unknown as PresenterTraceArtifact,
  an32_hybrid_aco: an32HybridArtifact as unknown as PresenterTraceArtifact,
};
function presenterTrace(key: string): OfflineTraceBundle {
  const artifact = A_N32_ARTIFACTS[key];
  if (artifact) return { trace_key: key, title: `Archived ${artifact.result.config.algorithm} example`, instance_id: artifact.instance.id, config: artifact.result.config, result: artifact.result, events: artifact.events };
  const bundled = getOfflineTrace(key);
  if (!bundled) throw new Error(`Missing presenter trace: ${key}`);
  return bundled;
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
      'Team (Akram KAID, Nouar Mohamed Elhafnaoui, Mihi Badis): introduce the single-depot homogeneous-fleet CVRP on synthetic-city-18. Clarify that obsidian wireframe buildings frame spatial scale while optimization costs derive strictly from graph distances.',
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
    headline: `Nearest Feasible Neighbor: cost ${CITY_NFN_COST} across ${CITY_NFN.result.best_solution?.routes.length} routes.`,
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
    headline: 'A real decision, precisely replayed: customer 3 is too heavy; customer 4 is already visited.',
    keyFact: 'Zero probability strictly outside capacity-feasible unvisited neighborhood F_i',
    speakerNotes:
      'Inspect recorded tiny-6 seq 7: current customer 2, residual capacity 7. Customer 3 exceeds capacity and customer 4 is already visited. PCG64 draw 0.43345346966435216 chooses customer 1, whose recorded probability is 51.43%.',
    theoryTitle: 'Hard Feasibility Manifold & Depot Fallback',
    formulas: [
      String.raw`F_i = \bigl\{\, j \in U \;:\; q_j \le Q_{\text{rem}} \,\bigr\}, \qquad j \notin F_i \implies p_{ij} \equiv 0`,
      String.raw`F_i = \emptyset \;\wedge\; U \neq \emptyset \;\implies\; \text{return to depot } 0,\; r \leftarrow r+1`,
    ],
    theoryBullets: [
      'Each next stop respects the current mask. A complete construction can still fail a fixed fleet limit; successful routes are independently validated.',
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
    complexity: 'Scans unvisited nodes, then scores the eligible candidate subset; fallback can use the full feasible set',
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
      'Higher rho accelerates forgetting. In AS, rho=0 still permits deposits: memory accumulates rather than freezing.',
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
      'Subset-partitioning DP is exponential and is reserved for tiny verification instances, not industrial-size routing.',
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
    headline: `Clarke-Wright savings: validated cost ${CITY_CW.result.best_solution?.cost}. What does trail concentration tell us?`,
    keyFact: 'Global upper-triangle pheromone entropy measures trail concentration, not decision uncertainty',
    speakerNotes:
      'Inspect the archived Clarke-Wright fleet on City-18. Use the benchmark table for distributions of stochastic algorithms rather than comparing unrelated single seeds. Trail entropy describes concentration, not an optimality gap.',
    theoryTitle: 'Colony Diversity & Shannon Trail Entropy',
    formulas: [
      String.raw`H_{\mathrm{norm}}=-\frac{\sum_{i<j}p_{ij}\log p_{ij}}{\log {N\choose2}},\quad p_{ij}=\frac{\tau_{ij}}{\sum_{u<v}\tau_{uv}}`,
    ],
    theoryBullets: [
      'Pure constructive ants lack backtracking: one early sub-optimal arc locks downstream residual capacity.',
      'The kernel normalizes pheromone across all undirected edges. This global statistic differs from any individual capacity-masked choice distribution.',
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
    headline: `City-18: greedy ${CITY_NFN_COST}, recorded Hybrid ${CITY_HYBRID_COST} across ${CITY_HYBRID.result.best_solution?.routes.length} routes (${fmt(100 * (CITY_NFN_COST - CITY_HYBRID_COST) / CITY_NFN_COST, 2)}% lower cost).`,
    keyFact: 'Lamarckian feedback writes polished local optima back into shared pheromone memory',
    speakerNotes:
      'The city teaching trace is an ACS Hybrid example, separate from the calibrated MMAS benchmark profile. Construction proposes route partitions; 2-opt, relocate, swap and 2-opt* refine selected ants before trail reinforcement. A local-search stopping rule does not prove the global optimum or a basin minimum.',
    theoryTitle: 'Lamarckian Search Geometry & Honest Big-O',
    formulas: [
      String.raw`S_a^{\text{opt}} = \text{LocalSearch}\bigl(\text{Construct}(S_a \mid \tau)\bigr), \qquad T_{\text{total}} = \mathcal{O}\!\left(I \cdot m \cdot \bigl(n k + p_{\text{LS}}\, n^2\bigr)\right)`,
    ],
    theoryBullets: [
      'Pheromone deposits come strictly from validated post-local-search tours S_a^opt (Lamarckian inheritance).',
      'A neighborhood sweep examines quadratic move sets; repeated improvement loops and validation add further work. Local search consumes the wall-clock budget.',
      'Hybrid ACO + LS acts as a swarm-guided iterated local search over capacity-feasible neighborhoods.',
    ],
    pseudocode: `solutions = [construct_with_selected_variant(tau, eta) for ant in colony]
for S in selected_elite_solutions:
  improve_with_capacity_guarded_local_search(S)
for S in solutions: validate_solution(S)
update_global_best(solutions); reinforce_tau(selected_reference)`,
    complexity: 'Full unvisited scans plus repeated local-search sweeps: measure the actual matched wall-clock cost',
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
    headline: `A-n32-k5: calibrated Hybrid median ${fmt(AN32_FIXED?.median_cost)}, ${fmt(AN32_FIXED?.median_gap_pct, 2)}% BKS gap across ${AN32_FIXED?.n_seeds} seeds.`,
    keyFact: `${TOTAL_RUNS.toLocaleString()} recorded runs · Median and IQR · Tuning split disclosed`,
    speakerNotes:
      `Use the saved aggregate table: A-n32-k5 median ${fmt(AN32_FIXED?.median_cost)} (${fmt(AN32_FIXED?.median_gap_pct, 2)}%); M-n101-k10 median ${fmt(fixedHybrid('M-n101-k10')?.median_cost)} (${fmt(fixedHybrid('M-n101-k10')?.median_gap_pct, 2)}%). These are paired-seed summary statistics, separate from the individual archived trace displayed on stage. P-n16-k8 is a calibration instance.`,
    theoryTitle: 'Fixed-Iteration Empirical Protocol (CVRPLIB)',
    formulas: [
      String.raw`\text{Gap}_{\text{BKS}}(\%) = 100 \times \frac{\text{MedianCost} - \text{BKS}}{\text{BKS}}, \qquad \text{IQR} = Q_{75} - Q_{25}`,
    ],
    theoryBullets: [
      `Selected profile: ${CALIBRATION?.selected_profile_id ?? 'see calibration manifest'}. The MMAS kernel is a disclosed CVRP adaptation, combined with elite local search and 2-opt*.`,
      `Tuning instances: ${(CALIBRATION?.tuning_instances ?? []).join(', ')}. Held out from this calibration: ${(CALIBRATION?.held_out_evaluation_instances ?? []).join(', ')}.`,
      'All metrics generated automatically from executed CSV/JSONL solver logs via analyze.py & generate_report.py.',
    ],
    pseudocode: `Small/Med (n<=31): 60 iters x 16 ants x 20 paired seeds
Large (n=71..100): 25 iters x 16 ants x 10 paired seeds
Probes (n=199,241): NFN & CW + 4.0s equal-time scaling runs`,
    complexity: 'Within-project benchmark evaluation; no industrial state-of-the-art or deployment generalization claim',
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
    headline: `${HYBRID_ACS_TESTS.filter(t => t.significant_holm_0_05).length}/${HYBRID_ACS_TESTS.length} fixed-iteration Hybrid-versus-ACS comparisons are significant after Holm adjustment.`,
    keyFact: `A-n32-k5: p_Holm = ${AN32_TEST?.p_holm ?? 'unavailable'} · medians ${fmt(AN32_TEST?.median_a)} vs ${fmt(AN32_TEST?.median_b)} · n = ${AN32_TEST?.n_paired_seeds}`,
    speakerNotes:
      `Inspect paired seeds and execution regimes separately. The current archive applies Holm correction across ${STUDY_TESTS.length} comparisons, including MMAS. A rank effect of +1 indicates every nonzero paired difference favors Hybrid; it does not exclude tied seeds or establish performance on unseen instances.`,
    theoryTitle: 'Nonparametric Paired Hypothesis Validation',
    formulas: [
      String.raw`H_0:\;d=L_{\mathrm{ACS}}-L_{\mathrm{Hybrid}}\text{ is symmetric about }0,\qquad p_{(i)}\le\frac{\alpha}{m-i+1}\;\text{(Holm step-down)}`,
    ],
    theoryBullets: [
      'Paired Wilcoxon uses signed ranks of nonzero paired differences. A location-shift interpretation assumes symmetry of differences; normality is not required.',
      `Holm-Bonferroni adjustment covers all ${STUDY_TESTS.length} comparisons in one family. Regime and pair count stay visible in the Research table.`,
      'Signed rank-biserial correlation r = (W+ - W-) / (W+ + W-) equals +1 when all nonzero differences favor B. Report ties, paired sample size and cost differences alongside p-values.',
    ],
    pseudocode: `diffs = [cost_acs[s] - cost_hybrid[s] for s in paired_seeds]
W, p_raw = wilcoxon(diffs)
p_holm = holm_step_down(sorted_p_values)`,
    complexity: 'Statistical significance is a property of the recorded comparisons, not a universal solver guarantee',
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
    headline: `A-n32-k5 ablations: uniform ${fmt(ablation('uniform_a0_b0')?.median_cost)}, heuristic ${fmt(ablation('heuristic_only_a0_b2.5')?.median_cost)}, ACS Hybrid ${fmt(ablation('hybrid_2opt_relocate_swap')?.median_cost)}.`,
    keyFact: `ACS Hybrid + 2-opt* median ${fmt(ablation('hybrid_2opt_relocate_swap_star')?.median_cost)} · Separate configurations, not one improvement trajectory`,
    speakerNotes:
      'Break down our mechanism ablation matrix cleanly on A-n32-k5 (BKS 784): disabling both tau and eta yields 108.99% gap (1638.5); heuristic-only sits at 28.64%; canonical AS/ACS hit 11.86%/21.17%; full Hybrid hits 0.13%.',
    theoryTitle: 'Complementary Ablation Decomposition (H1 & H3)',
    formulas: [
      String.raw`\Delta_{\text{mem}} = 1008.5 \to 877.0\;(\text{AS}), \qquad \Delta_{\text{LS}} = 911.5 \to 785.0\;(\text{Hybrid})`,
    ],
    theoryBullets: [
      'The A-n32-k5 recorded ablations support a contribution from memory relative to heuristic-only sampling. This is a configuration-specific observation, not a guarantee for all CVRP instances.',
      'Colony size sweep (4 -> 32 ants) shows Hybrid reaches 784.0 exact median on A-n32-k5 at 32 ants.',
      'ACS rho=0 retains the initially uniform trail under its local rule; AS rho=0 instead accumulates deposits. These controls have different meanings.',
    ],
    pseudocode: `uniform_a0_b0 (1638.5) -> heuristic_a0_b2.5 (1008.5)
  -> canonical_acs (950.0) -> hybrid_2opt (911.5)
  -> canonical_as (877.0)  -> hybrid_2opt_relocate_swap (785.0)`,
    complexity: `${STUDY_COUNTS.sensitivity_ablation_runs?.toLocaleString() ?? 'See archive'} sensitivity/ablation records · distinct from the calibrated MMAS profile`,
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
    headline: 'A deadline is a termination reason. It does not erase a feasible incumbent.',
    keyFact: `Current archive: ${BUDGET_VALID}/${BUDGET_RUNS} Hybrid budget records report a validated incumbent`,
    speakerNotes:
      'Historical audit records exposed an aggregation defect: valid incumbents were omitted when termination was cancelled. Those records remain preserved. The current equal-time table uses the newer generated benchmark summary, not historical costs. Completed iterations, incumbent availability and termination reason are distinct fields; total elapsed time can include final validation.',
    theoryTitle: 'Anytime Quality, Termination & Feasibility (H2 & H4)',
    formulas: [
      String.raw`\text{termination}=\text{cancelled}\;\not\Rightarrow\;\text{incumbent infeasible}`,
    ],
    theoryBullets: [
      'Every single equal-wall-clock experiment ran strictly single-core sequential with benchmark telemetry.',
      'Local search consumes budget and reduces completed iterations. Compare the quality of every valid incumbent, including cancelled runs, before claiming an equal-time winner.',
      'On stress-greedy-trap, both NFN and Clarke-Wright fail while ACO & DP succeed (44.0); on stress-packing-trap, ACO logs no_feasible_found while exact_dp proves infeasibility.',
    ],
    pseudocode: `EqualWallClockAudit:
  telemetry_mode = "benchmark"  # reduced event detail
  run_sequentially_with_deadline()
  report termination, valid_incumbent, cost, elapsed
  keep valid incumbents even when cancelled`,
    complexity: 'Protocol boundary: fixed iterations and equal wall-clock answer different questions',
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
    headline: 'Independent validation. Reproducible checks. A laboratory you can inspect.',
    keyFact: 'Static symmetric homogeneous CVRP only — never overclaiming industrial HGS/VRPTW',
    speakerNotes:
      'Separate evidence from guarantees. The contract, API and solver test suites exercise distance parsing, immutable schemas, strict error envelopes, terminal event retention, deadlines, MMAS replay and local-search invariants. Use the current verification report for executed test counts and commands, rather than treating a static slide as a live test result.',
    theoryTitle: 'Five Deterministic Validator Axioms',
    formulas: [
      String.raw`\bigsqcup_r S_r = V\!\setminus\!\{0\},\quad \forall r:\; q(S_r)\le Q,\quad |R|\le K,\quad \sum c = L`,
    ],
    theoryBullets: [
      'No Optimality Guarantee: Beyond n <= 12 DP/HiGHS proofs, ACO supplies validated feasible upper bounds only.',
      'Strict Scope Limits: Static deterministic symmetric costs — time windows (VRPTW), one-way speeds, and heterogeneous fleets need new schemas.',
      'Open Reproduction: Live FastAPI SSE lab (/lab), statistical tables & 6 SVGs (/research), CLI & tests (/docs).',
    ],
    pseudocode: `$ python -m pytest -v tests/contracts/ tests/api/ tests/solver/
$ python -u tests/web/e2e_browser_qa.py  # live built-bundle Chromium verification`,
    complexity: 'Evidence is inspectable; passing tests are bounded checks, not universal guarantees',
    sandbox: 'city_overview',
  },
];


function chapterNumber(value: string | null) {
  const num = Number(value ?? 1);
  return Number.isInteger(num) && num >= 1 && num <= CHAPTERS.length ? num : 1;
}

export function PresentPage({ quality, reducedMotion }: PresentPageProps) {
  const [searchParams, setSearchParams] = useSearchParams();
  const isCaptureMode = searchParams.get('mode') === 'capture';
  const [chapterIdx, setChapterIdx] = useState(chapterNumber(searchParams.get('chapter')) - 1);
  const [paused, setPaused] = useState(true);
  const [hideHud, setHideHud] = useState(false);
  const [showHelp, setShowHelp] = useState(false);
  const [showMatrixDrawer, setShowMatrixDrawer] = useState(false);
  const [showTheoryPanel, setShowTheoryPanel] = useState(!isCaptureMode);
  const [theoryTab, setTheoryTab] = useState<'theory' | 'sandbox' | 'pseudo'>('theory');
  const [showNotes, setShowNotes] = useState(false);
  const [talkMode, setTalkMode] = useState<'full' | 'short'>('full');
  const [local2D, setLocal2D] = useState(false);
  const [talkSec, setTalkSec] = useState(0);
  const [chapterSec, setChapterSec] = useState(0);
  const [simAlpha, setSimAlpha] = useState(1);
  const [simBeta, setSimBeta] = useState(2);
  const [simRho, setSimRho] = useState(0.1);
  const [simQ0, setSimQ0] = useState(0.9);
  const [simDx, setSimDx] = useState(0);
  const [simDy, setSimDy] = useState(2.5);
  const [simStepOffset, setSimStepOffset] = useState(0);
  const [decisionMode, setDecisionMode] = useState<'initial' | 'learned'>('initial');
  const [benchRegime, setBenchRegime] = useState<'fixed_iterations' | 'equal_wall_clock'>('fixed_iterations');
  const [cameraMode, setCameraMode] = useState<CameraMode>('orbit');
  const [cameraZoom, setCameraZoom] = useState(1);
  const [cameraResetKey, setCameraResetKey] = useState(0);
  const [autoRotate, setAutoRotate] = useState(false);
  const [selectedNode, setSelectedNode] = useState<number | null>(null);
  const [selectedRouteIdx, setSelectedRouteIdx] = useState<number | null>(null);
  const [followRouteIdx, setFollowRouteIdx] = useState<number | null>(null);
  const [focusKey, setFocusKey] = useState(0);
  const [sceneView, setSceneView] = useState<'result' | 'replay'>(() => {
    const initial = chapterNumber(searchParams.get('chapter'));
    return initial === 1 || (initial >= 15 && initial <= 17) ? 'result' : 'replay';
  });
  const [manualEventIdx, setManualEventIdx] = useState<number | null>(null);
  const [showSceneRoutes, setShowSceneRoutes] = useState(true);
  const [showSceneTrails, setShowSceneTrails] = useState(false);
  const [showSceneLabels, setShowSceneLabels] = useState(false);
  const [showSceneCity, setShowSceneCity] = useState(true);
  const [showSceneVehicles, setShowSceneVehicles] = useState(true);
  const [sceneRouteLift, setSceneRouteLift] = useState(0);
  const [fleetSpeed, setFleetSpeed] = useState(1);
  const [renderer, setRenderer] = useState<'3d' | '2d'>(quality === '2d' ? '2d' : '3d');
  const dialogRef = useRef<HTMLDivElement>(null);

  const chapter = CHAPTERS[chapterIdx];
  const trace = useMemo(() => presenterTrace(chapter.traceKey), [chapter.traceKey]);
  const isDecisionChapter = chapter.num === 4 || chapter.num === 5;
  const isCityChapter = chapter.sceneMode === 'city';
  const showArchivedResult = !isDecisionChapter && sceneView === 'result';
  const is3DScene = !local2D && quality !== '2d' && renderer === '3d';
  const instance = useMemo(() => A_N32_ARTIFACTS[chapter.traceKey]?.instance ?? getOfflineInstance(trace.instance_id)!, [chapter.traceKey, trace.instance_id]);
  const teachingTrace = useMemo(() => getOfflineTrace('tiny_as_teaching')!, []);
  const decisionEvent = useMemo(() => {
    const events = teachingTrace.events.filter(e => e.event_type === 'candidates_scored');
    if (decisionMode === 'learned') {
      return events.find(e => {
        const candidates = (e.payload as unknown as CandidatesScoredPayload).candidates.filter(c => c.feasible);
        return candidates.length > 1 && Math.max(...candidates.map(c => c.tau)) - Math.min(...candidates.map(c => c.tau)) > 1e-10;
      }) ?? events[0];
    }
    return events.find(e => e.seq === 7) ?? events[0];
  }, [teachingTrace, decisionMode]);
  const decision = decisionEvent.payload as unknown as CandidatesScoredPayload;
  const equalTrails = new Set(decision.candidates.filter(c => c.feasible).map(c => c.tau.toPrecision(12))).size <= 1;
  const simulatedProbs = useMemo(() => {
    const rows = decision.candidates.map(c => ({ ...c, weight: c.feasible ? c.tau ** simAlpha * c.eta ** simBeta : 0 }));
    const sum = rows.reduce((total, c) => total + c.weight, 0);
    const feasibleCount = rows.filter(c => c.feasible).length;
    return rows.map(c => ({ ...c, recordedProb: c.prob, prob: c.feasible ? (sum > 0 ? c.weight / sum : 1 / feasibleCount) : 0 }));
  }, [decision, simAlpha, simBeta]);

  const targetEventIdx = useMemo(() => {
    if (chapter.num === 4 || chapter.num === 5) return Math.max(0, trace.events.findIndex(e => e.seq === decisionEvent.seq));
    if (manualEventIdx != null) return Math.max(0, Math.min(trace.events.length - 1, Math.floor(manualEventIdx)));
    const duration = talkMode === 'short' ? chapter.durationShortSec : chapter.durationFullSec;
    const index = Math.floor(Math.min(1, chapterSec / (duration * 0.65)) * (trace.events.length - 1)) + simStepOffset;
    return Math.max(0, Math.min(trace.events.length - 1, index));
  }, [chapter, trace, chapterSec, talkMode, simStepOffset, decisionEvent, manualEventIdx]);
  const replay = useMemo(() => reconstructReplayState(instance, trace.events, trace.result, targetEventIdx), [instance, trace, targetEventIdx]);
  const sceneRoutes = useMemo(() => showArchivedResult ? trace.result.best_solution?.routes.map(route => route.stops) ?? [] : replay.bestRoutes.length ? replay.bestRoutes : replay.activeRoutes, [showArchivedResult, trace.result.best_solution, replay.bestRoutes, replay.activeRoutes]);
  const sceneRouteDetails = useMemo(() => sceneRoutes.map((stops, index) => {
    const authoritative = (showArchivedResult ? trace.result.best_solution?.routes : replay.bestRouteDetails)?.[index];
    if (authoritative && authoritative.stops.join(',') === stops.join(',')) return authoritative;
    const detail = computeRouteDistance(instance, stops);
    return { vehicle_index: index, stops, original_stops: stops.map(stop => instance.nodes[stop]?.original_id ?? stop), load: detail.load, capacity: instance.capacity, utilization: detail.load / instance.capacity, distance: detail.distance, segment_distances: detail.segments };
  }), [sceneRoutes, showArchivedResult, trace.result.best_solution, replay.bestRouteDetails, instance]);
  const selectedCustomer = selectedNode == null ? null : instance.nodes.find(node => node.index === selectedNode) ?? null;
  const selectedRoute = selectedRouteIdx == null ? null : sceneRouteDetails[selectedRouteIdx] ?? null;
  const customerRouteIdx = selectedNode == null || selectedNode === 0 ? -1 : sceneRoutes.findIndex(stops => stops.includes(selectedNode));
  const displayedEventIdx = showArchivedResult ? Math.max(0, trace.events.length - 1) : targetEventIdx;
  const clearSceneSelection = useCallback(() => { setSelectedNode(null); setSelectedRouteIdx(null); setFollowRouteIdx(null); }, []);
  const selectSceneCustomer = useCallback((index: number) => {
    setSelectedNode(index); setSelectedRouteIdx(null); setFollowRouteIdx(null); setAutoRotate(false);
  }, []);
  const selectSceneRoute = useCallback((index: number | null) => {
    setSelectedRouteIdx(index); setSelectedNode(null); setFollowRouteIdx(null); setAutoRotate(false);
    if (index != null) setShowSceneRoutes(true);
  }, []);
  const seekReplay = useCallback((index: number) => {
    if (isDecisionChapter) return;
    setManualEventIdx(Math.max(0, Math.min(trace.events.length - 1, Math.round(index))));
    setSceneView('replay'); setPaused(true); setSimStepOffset(0);
  }, [isDecisionChapter, trace.events.length]);
  const togglePlayback = useCallback(() => {
    if (!paused) { setPaused(true); return; }
    if (showArchivedResult) { setSceneView('replay'); setManualEventIdx(0); setChapterSec(0); setPaused(false); }
    else if (targetEventIdx >= trace.events.length - 1 && !isDecisionChapter) { setManualEventIdx(0); setChapterSec(0); setPaused(false); }
    else setPaused(value => !value);
  }, [paused, showArchivedResult, targetEventIdx, trace.events.length, isDecisionChapter]);
  const resetSceneCamera = useCallback(() => {
    setFollowRouteIdx(null); setAutoRotate(false); setCameraZoom(1); setCameraResetKey(key => key + 1);
  }, []);
  const goChapter = useCallback((index: number) => {
    const next = Math.max(0, Math.min(CHAPTERS.length - 1, index));
    setChapterIdx(next); setChapterSec(0); setSimStepOffset(0); setManualEventIdx(null); setShowMatrixDrawer(false);
    setSearchParams(previous => { const nextParams = new URLSearchParams(previous); nextParams.set('chapter', String(next + 1)); return nextParams; }, { replace: true });
  }, [setSearchParams]);
  useEffect(() => {
    const normalized = chapterNumber(searchParams.get('chapter'));
    setChapterIdx(normalized - 1);
    if (searchParams.get('chapter') !== String(normalized)) {
      setSearchParams(previous => { const next = new URLSearchParams(previous); next.set('chapter', String(normalized)); return next; }, { replace: true });
    }
  }, [searchParams, setSearchParams]);
  useEffect(() => {
    clearSceneSelection(); setManualEventIdx(null); setChapterSec(0); setSimStepOffset(0);
    setSceneView(chapter.num === 1 || (chapter.num >= 15 && chapter.num <= 17) ? 'result' : 'replay');
    setShowSceneTrails(chapter.num >= 4 && chapter.num <= 8);
    setCameraZoom(1); setCameraResetKey(key => key + 1); setAutoRotate(false);
  }, [chapter.num, clearSceneSelection]);
  useEffect(() => {
    if (selectedRouteIdx != null && selectedRouteIdx >= sceneRoutes.length) clearSceneSelection();
  }, [selectedRouteIdx, sceneRoutes.length, clearSceneSelection]);
  useEffect(() => { if (reducedMotion) setPaused(true); }, [reducedMotion]);
  useEffect(() => {
    if (paused || isCaptureMode) return;
    const duration = talkMode === 'short' ? chapter.durationShortSec : chapter.durationFullSec;
    const eventAdvance = Math.max(1, trace.events.length - 1) / (duration * .65) * .25;
    const timer = window.setInterval(() => {
      setTalkSec(s => s + .25); setChapterSec(s => s + .25);
      setManualEventIdx(index => index == null ? null : Math.min(trace.events.length - 1, index + eventAdvance));
    }, 250);
    return () => window.clearInterval(timer);
  }, [paused, isCaptureMode, talkMode, chapter.durationShortSec, chapter.durationFullSec, trace.events.length]);

  // Modal navigation has one focus owner and restores the invoking control.
  useEffect(() => {
    if (!showHelp && !showMatrixDrawer) return;
    const previous = document.activeElement as HTMLElement | null;
    const dialog = dialogRef.current;
    const controls = () => Array.from(dialog?.querySelectorAll<HTMLElement>('button, a[href], input, select, [tabindex="0"]') ?? []);
    controls()[0]?.focus();
    const trap = (event: KeyboardEvent) => {
      if (event.key === 'Escape') { event.preventDefault(); setShowHelp(false); setShowMatrixDrawer(false); }
      if (event.key !== 'Tab') return;
      const list = controls(); const first = list[0]; const last = list[list.length - 1];
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus(); }
      else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus(); }
    };
    document.addEventListener('keydown', trap);
    return () => { document.removeEventListener('keydown', trap); previous?.focus(); };
  }, [showHelp, showMatrixDrawer]);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.ctrlKey || event.metaKey || event.altKey || showHelp || showMatrixDrawer) return;
      const target = event.target as HTMLElement;
      if (target.closest('input,textarea,select,[contenteditable="true"],[role="dialog"]')) return;
      if (event.key !== '?' && target.closest('button,a')) return;
      const key = event.key.toLowerCase();
      if (['PageDown', 'Enter', ']'].includes(event.key) || key === 'l') { event.preventDefault(); goChapter(chapterIdx + 1); }
      else if (['PageUp', '['].includes(event.key) || key === 'j') { event.preventDefault(); goChapter(chapterIdx - 1); }
      else if (key === ' ' || key === 'k') { event.preventDefault(); togglePlayback(); }
      else if (key === 'arrowright' || key === 'arrowleft') {
        event.preventDefault();
        const duration = talkMode === 'short' ? chapter.durationShortSec : chapter.durationFullSec;
        seekReplay(displayedEventIdx + (key === 'arrowright' ? 1 : -1) * 2 * trace.events.length / (duration * .65));
      }
      else if (key === 'r') { setChapterSec(0); setSimStepOffset(0); setManualEventIdx(null); resetSceneCamera(); }
      else if (key === 'escape') clearSceneSelection();
      else if (key === 'h') setHideHud(v => !v);
      else if (key === 't') setShowTheoryPanel(v => !v);
      else if (key === 'v') setLocal2D(v => !v);
      else if (key === 'n') setShowNotes(v => !v);
      else if (key === 'm') setShowMatrixDrawer(true);
      else if (key === '?') setShowHelp(true);
      else if (key === 'f') toggleFullscreen();
      else if (/^[1-9]$/.test(key)) goChapter(Number(key) - 1);
      else if (key === '0') goChapter(9);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [chapterIdx, goChapter, showHelp, showMatrixDrawer, togglePlayback, talkMode, chapter.durationShortSec, chapter.durationFullSec, seekReplay, displayedEventIdx, trace.events.length, resetSceneCamera, clearSceneSelection]);

  const toggleFullscreen = () => {
    if (!document.fullscreenElement) document.documentElement.requestFullscreen?.().catch(() => {});
    else document.exitFullscreen?.().catch(() => {});
  };
  const timer = (sec: number) => `${String(Math.floor(sec / 60)).padStart(2, '0')}:${String(Math.floor(sec % 60)).padStart(2, '0')}`;
  const euclid = Math.hypot(simDx, simDy);
  const floor = Math.floor(euclid);
  const pythonRound = Math.abs(euclid % 1 - .5) < 1e-10 ? (floor % 2 ? floor + 1 : floor) : Math.round(euclid);
  const rows = (BUNDLED_BENCHMARK_SUMMARY.standard_summary as Record<string, any>[]).filter(r => r.regime === 'fixed_iterations' && r.algorithm === 'hybrid_aco');
  const tests = (BUNDLED_BENCHMARK_SUMMARY.wilcoxon_tests as Record<string, any>[]).filter(
    r => r.regime === 'fixed_iterations' && r.algo_a === 'acs' && r.algo_b === 'hybrid_aco'
  );
  const tau0 = teachingTrace.result.metrics.tau0 ?? 0;

  return <div className={`presenter ${isCaptureMode ? 'presenter--capture' : ''} ${hideHud ? 'presenter--hidden' : ''}`}>
    <header className="presenter-heading">
      <div className="presenter-kicker"><span>PHEROMONE / RESEARCH DEFENSE</span><span>{String(chapter.num).padStart(2,'0')} / 18 · {chapter.act}</span></div>
      <div className="presenter-heading-row"><h1>{chapter.title}</h1><button className="btn" onClick={() => setShowMatrixDrawer(true)} aria-label="Open 18-chapter matrix"><Grid size={16}/> Chapter index</button></div>
      <p className="presenter-thesis">{chapter.headline}</p>
      <div className="presenter-team-bar" aria-label="Research team">
        <span className="presenter-team-label">RESEARCH TEAM</span>
        <ul className="presenter-team-list">
          {TEAM_MEMBERS.map((member) => (
            <li key={member}>{member}</li>
          ))}
        </ul>
      </div>
    </header>

    <div className={`presenter-workspace ${showTheoryPanel && !hideHud && !isCaptureMode ? 'has-theory' : ''}`}>
      <section className="presenter-stage" aria-label="Recorded solver scene">
        <div className="presenter-stage-caption"><span>{chapter.sceneMode === 'macro_ants' ? 'ILLUSTRATIVE METAPHOR' : showArchivedResult ? 'ARCHIVED SOLUTION EXAMPLE' : 'RECORDED SOLVER TRACE'}</span><span>{trace.instance_id} · {trace.config.algorithm === 'hybrid_aco' ? `${(trace.config.aco_variant ?? 'aco').toUpperCase()} Hybrid` : trace.config.algorithm.toUpperCase()} · seed {trace.config.seed}</span></div>
        {!hideHud && !isCaptureMode && <div className="presenter-scene-toolbar" aria-label="Scene controls">
          <div className="presenter-camera-switch" role="group" aria-label="Presenter camera">
            {([['orbit', 'Explore'], ['overhead', 'Plan'], ['narrative', 'Story']] as const).map(([mode, label]) => <button key={mode} type="button" aria-pressed={cameraMode === mode && followRouteIdx == null} disabled={!is3DScene} onClick={() => { setCameraMode(mode); setFollowRouteIdx(null); setAutoRotate(false); }}>{label}</button>)}
          </div>
          <div className="presenter-scene-camera-tools">
            <button type="button" aria-label="Zoom presenter scene out" disabled={!is3DScene || cameraZoom <= .55} onClick={() => { setFollowRouteIdx(null); setCameraZoom(value => Math.max(.55, +(value - .15).toFixed(2))); }}><Minus size={16}/></button>
            <button type="button" aria-label="Zoom presenter scene in" disabled={!is3DScene || cameraZoom >= 1.8} onClick={() => { setFollowRouteIdx(null); setCameraZoom(value => Math.min(1.8, +(value + .15).toFixed(2))); }}><Plus size={16}/></button>
            <button type="button" aria-label="Reset presenter camera" disabled={!is3DScene} onClick={resetSceneCamera}><RotateCcw size={15}/><span>Reset view</span></button>
          </div>
          <details className="presenter-scene-layers">
            <summary><Layers size={15}/> Layers</summary>
            <div className="presenter-scene-layer-panel">
              <span className="presenter-scene-panel-title">Show in this view</span>
              <label><input type="checkbox" checked={showSceneRoutes} onChange={event => setShowSceneRoutes(event.target.checked)}/> Route connections</label>
              <label><input type="checkbox" checked={showSceneTrails} onChange={event => setShowSceneTrails(event.target.checked)}/> Recorded pheromone trails</label>
              <label><input type="checkbox" checked={showSceneLabels} onChange={event => setShowSceneLabels(event.target.checked)}/> Customer demand labels</label>
              <label><input type="checkbox" checked={showSceneCity} disabled={!is3DScene} onChange={event => setShowSceneCity(event.target.checked)}/> Architectural city</label>
              <label><input type="checkbox" checked={showSceneVehicles} disabled={!is3DScene} onChange={event => setShowSceneVehicles(event.target.checked)}/> Fleet vehicles</label>
              <label><input type="checkbox" checked={autoRotate} disabled={!is3DScene || reducedMotion} onChange={event => { setAutoRotate(event.target.checked); setCameraMode('orbit'); setFollowRouteIdx(null); }}/> Auto orbit{reducedMotion ? ' (reduced motion)' : ''}</label>
              <label className="presenter-scene-range">Separate routes visually <output>{sceneRouteLift.toFixed(1)}</output><input aria-label="Presenter route height" type="range" min={0} max={3} step={.25} value={sceneRouteLift} disabled={!is3DScene} onChange={event => setSceneRouteLift(+event.target.value)}/></label>
              <label className="presenter-scene-range">Fleet playback speed <output>{fleetSpeed.toFixed(1)}×</output><input aria-label="Presenter fleet speed" type="range" min={.5} max={2} step={.25} value={fleetSpeed} disabled={!is3DScene} onChange={event => setFleetSpeed(+event.target.value)}/></label>
              <p>Geometry and vehicle motion are illustrative. Neither changes route costs.</p>
            </div>
          </details>
          <span className="presenter-renderer-label">{is3DScene ? '3D' : '2D accessible'}</span>
        </div>}
        <div className="presenter-model"><LazyCityScene instance={instance} routes={sceneRoutes}
          routeDetails={sceneRouteDetails} pheromoneEdges={showArchivedResult ? trace.result.final_pheromone_top_edges : replay.pheromoneEdges} candidates={showArchivedResult ? null : replay.candidatesSnapshot}
          selectedNode={selectedNode} selectedRouteIdx={selectedRouteIdx} followRouteIdx={followRouteIdx}
          onSelectNode={selectSceneCustomer} onSelectRoute={selectSceneRoute} onBackgroundClick={clearSceneSelection}
          quality={local2D ? '2d' : quality} cameraMode={isCaptureMode ? 'narrative' : cameraMode} sceneMode={chapter.sceneMode}
          cameraResetKey={cameraResetKey} cameraZoom={cameraZoom} autoRotate={autoRotate}
          focusNode={selectedNode} focusRouteIdx={selectedRouteIdx} focusKey={focusKey} onRendererChange={setRenderer}
          narrativePose={{ position: chapter.cameraPos, target: [0,0,0] }} showRoutes={showSceneRoutes}
          showPheromone={showSceneTrails} showVehicles={showSceneVehicles && !isDecisionChapter} showDemandLabels={showSceneLabels}
          showCityDecoration={showSceneCity} routeLift={sceneRouteLift} truckSpeed={fleetSpeed} animateVehicles={!paused && !isCaptureMode}
          reducedMotion={reducedMotion || isCaptureMode} height="100%" title={`Presenter Chapter ${chapter.num}`}/>
          {!hideHud && !isCaptureMode && <div className="presenter-gesture-cue" aria-hidden="true">{is3DScene ? cameraMode === 'orbit' && followRouteIdx == null ? 'Drag to orbit · scroll to zoom · select a beacon or truck' : followRouteIdx != null ? `Following R${followRouteIdx + 1} · choose a camera view to exit` : 'Explore unlocks the camera · select a beacon to inspect' : 'Select a customer or route to inspect'}</div>}
        </div>
        {!hideHud && !isCaptureMode && isCityChapter && <div className="presenter-scene-inspection">
          <div className="presenter-scene-selectors">
            <label><span>Inspect customer</span><select aria-label="Inspect presenter customer" value={selectedNode ?? ''} onChange={event => event.target.value === '' ? clearSceneSelection() : selectSceneCustomer(Number(event.target.value))}><option value="">Select a beacon</option>{instance.nodes.map(node => <option key={node.index} value={node.index}>{node.is_depot ? 'Depot #0' : `Customer #${node.index} · demand ${node.demand}`}</option>)}</select></label>
            <label><span>Inspect route</span><select aria-label="Inspect presenter route" value={selectedRouteIdx ?? ''} disabled={!sceneRoutes.length} onChange={event => selectSceneRoute(event.target.value === '' ? null : Number(event.target.value))}><option value="">{sceneRoutes.length ? `${sceneRoutes.length} visible routes` : 'No route at this event'}</option>{sceneRouteDetails.map((route, index) => <option key={index} value={index}>R{index + 1} · load {route.load}/{route.capacity} · cost {route.distance}</option>)}</select></label>
          </div>
          {(selectedCustomer || selectedRoute) ? <div className="presenter-selection-detail" role="status" aria-live="polite">
            <div className="presenter-selection-copy">
              <strong>{selectedRoute ? <><span className="presenter-route-swatch" style={{ background: getRouteColor(selectedRouteIdx ?? 0, false) }}/>Route R{(selectedRouteIdx ?? 0) + 1}</> : selectedCustomer?.is_depot ? 'Distribution depot #0' : `Customer #${selectedCustomer?.index}`}</strong>
              {selectedRoute ? <><span>{selectedRoute.stops.length} customers · load {selectedRoute.load}/{selectedRoute.capacity} · {showArchivedResult || replay.bestRoutes.length ? 'distance' : 'closed-loop preview distance'} {selectedRoute.distance}</span><small>0 → {selectedRoute.stops.join(' → ')} → 0</small></> : <><span>Demand {selectedCustomer?.demand} · vehicle capacity {instance.capacity}{customerRouteIdx >= 0 ? ` · served by R${customerRouteIdx + 1} in this view` : selectedCustomer?.is_depot ? ` · ${sceneRoutes.length} visible routes` : ' · not assigned in this event'}</span><small>{selectedCustomer?.x != null && selectedCustomer?.y != null ? `Graph coordinates (${selectedCustomer.x}, ${selectedCustomer.y})` : 'Schematic position · costs come from the matrix'}</small></>}
            </div>
            <div className="presenter-selection-actions">
              <button type="button" disabled={!is3DScene} onClick={() => { setCameraMode('orbit'); setFollowRouteIdx(null); setAutoRotate(false); setFocusKey(value => value + 1); }}><Crosshair size={15}/> Focus</button>
              {selectedRoute && <button type="button" disabled={!is3DScene || !showSceneVehicles} aria-pressed={followRouteIdx === selectedRouteIdx} onClick={() => { setFollowRouteIdx(followRouteIdx === selectedRouteIdx ? null : selectedRouteIdx); setAutoRotate(false); }}>{followRouteIdx === selectedRouteIdx ? 'Exit follow' : 'Follow truck'}</button>}
              <button type="button" aria-label="Clear presenter selection" onClick={clearSceneSelection}><X size={15}/></button>
            </div>
          </div> : <p className="presenter-selection-hint">Select a beacon, truck, or an item above. Inspect its demand, assigned route and graph distance.</p>}
        </div>}
        {!hideHud && !isCaptureMode && <div className="presenter-replay-instrument" aria-label="Recorded event replay">
          <div className="presenter-replay-heading">
            {isDecisionChapter ? <span className="presenter-pinned-decision">Teaching decision · seq {decisionEvent.seq}</span> : <div className="presenter-replay-view" role="group" aria-label="Presenter data view"><button type="button" aria-pressed={showArchivedResult} disabled={!trace.result.best_solution} onClick={() => { setSceneView('result'); setPaused(true); clearSceneSelection(); }}>Saved result</button><button type="button" aria-pressed={!showArchivedResult} onClick={() => { setSceneView('replay'); setPaused(true); clearSceneSelection(); }}>Event replay</button></div>}
            <span className="presenter-replay-event-type">{isCityChapter ? showArchivedResult ? 'Final validated solution' : trace.events[targetEventIdx]?.event_type.replaceAll('_', ' ') : 'Illustrative metaphor · recorded source available'}</span>
          </div>
          <div className="presenter-replay-track">
            <button type="button" aria-label="Previous recorded event" disabled={isDecisionChapter || displayedEventIdx <= 0} onClick={() => seekReplay(displayedEventIdx - 1)}><ChevronLeft size={17}/></button>
            <input type="range" aria-label="Presenter recorded event" aria-valuetext={`Event ${trace.events[displayedEventIdx]?.seq ?? 0} of ${trace.events.length}${isDecisionChapter ? ', pinned teaching decision' : ''}`} min={0} max={Math.max(0, trace.events.length - 1)} step={1} value={displayedEventIdx} disabled={isDecisionChapter || !trace.events.length} onChange={event => seekReplay(+event.target.value)}/>
            <button type="button" aria-label="Next recorded event" disabled={isDecisionChapter || displayedEventIdx >= trace.events.length - 1} onClick={() => seekReplay(displayedEventIdx + 1)}><ChevronRight size={17}/></button>
            <span className="presenter-replay-position">{trace.events[displayedEventIdx]?.seq ?? 0} / {trace.events.length}</span>
          </div>
          {isDecisionChapter && <p>Snapshot stays tied to the selected recorded decision. Use Interactive to inspect its probabilities or choose the later decision.</p>}
        </div>}
        <div className="presenter-stage-footer"><span>{showArchivedResult ? 'Saved result · not an aggregate · playback in Interactive' : `Event ${trace.events[targetEventIdx]?.seq} / iteration ${replay.iteration}`}</span><span>{showArchivedResult ? 'Example cost' : 'Best at event'} <strong>{showArchivedResult ? trace.result.best_solution?.cost ?? '—' : replay.bestCost ?? '—'}</strong></span></div>
        <p className="presenter-key-fact">{chapter.keyFact}</p>
      </section>

      {showTheoryPanel && !hideHud && !isCaptureMode && <aside className="presenter-theory" aria-label="Interactive Theory Studio">
        <div className="presenter-theory-heading"><span>THEORY / INSPECT</span><button className="btn presenter-icon" aria-label="Close theory panel" onClick={() => setShowTheoryPanel(false)}><X size={17}/></button></div>
        <h2>{chapter.theoryTitle}</h2>
        <div className="presenter-tabs" role="tablist" aria-label="Theory view">
          <button role="tab" aria-selected={theoryTab === 'theory'} onClick={() => setTheoryTab('theory')}><BookOpen size={15}/> Equations</button>
          <button role="tab" aria-selected={theoryTab === 'sandbox'} onClick={() => setTheoryTab('sandbox')}><Sliders size={15}/> Interactive</button>
          <button role="tab" aria-selected={theoryTab === 'pseudo'} onClick={() => setTheoryTab('pseudo')}>Code</button>
        </div>
        <div className="presenter-theory-content" role="tabpanel">
          {theoryTab === 'theory' && <>{chapter.formulas.map((tex,i) => <div className="presenter-equation" key={i} tabIndex={0} aria-label={`Equation ${i + 1}, scroll horizontally if needed`}><MathFormula display tex={tex}/></div>)}<ul>{chapter.theoryBullets.map(b => <li key={b}>{b}</li>)}</ul></>}
          {theoryTab === 'pseudo' && <><pre>{chapter.pseudocode}</pre><p className="presenter-qualification">{chapter.complexity}</p></>}
          {theoryTab === 'sandbox' && <>
            {chapter.sandbox === 'capacity_probability' && <>
              <label className="presenter-field">Recorded decision<select aria-label="Recorded decision" value={decisionMode} onChange={e => setDecisionMode(e.target.value as 'initial'|'learned')}><option value="initial">Initial step · seq 7</option><option value="learned">Later nonuniform trail</option></select></label>
              <p>tiny-6 · seq {decisionEvent.seq} · current #{decision.current_node} · remaining capacity {decision.remaining_capacity}</p><p className="presenter-decision-summary">Recorded choice #{decision.chosen_node} · masked {decision.candidates.filter(c => !c.feasible).map(c => `#${c.node} (${c.mask_reason?.replaceAll("_", " ")})`).join(", ")}</p>
              <div className="presenter-fields"><label>alpha (pheromone) = {simAlpha.toFixed(1)}<input type="range" min={0} max={3} step={.1} value={simAlpha} onChange={e => setSimAlpha(+e.target.value)}/></label><label>beta (visibility) = {simBeta.toFixed(1)}<input type="range" min={0} max={5} step={.1} value={simBeta} onChange={e => setSimBeta(+e.target.value)}/></label></div>
              <p className="presenter-qualification">{equalTrails ? 'Equal trails: alpha cancels in normalization. Select a later decision to inspect learned memory.' : 'Nonuniform recorded trails: alpha now changes their relative influence.'}</p>
              <div className="presenter-table-scroll"><table><thead><tr><th>Customer</th><th>Recorded p</th><th>What-if p</th></tr></thead><tbody>{simulatedProbs.map(c => <tr key={c.node}><th>#{c.node} · q={c.demand}</th><td>{(c.recordedProb*100).toFixed(2)}%</td><td>{c.feasible ? `${(c.prob*100).toFixed(2)}%` : <span title={c.mask_reason ?? ''}>MASKED · {c.mask_reason}</span>}</td></tr>)}</tbody></table></div>
              <p>Recorded PCG64 draw {decision.rng_draw.toPrecision(8)} → customer #{decision.chosen_node}.</p><p className="presenter-qualification">What-if values recompute the same recorded mask, tau and eta with the controls above. They do not rerun the solver or change the recorded choice.</p>
            </>}
            {chapter.sandbox === 'tsplib_metric' && <><div className="presenter-fields"><label>Delta X<input type="number" step={.5} value={simDx} onChange={e => setSimDx(Number(e.target.value)||0)}/></label><label>Delta Y<input type="number" step={.5} value={simDy} onChange={e => setSimDy(Number(e.target.value)||0)}/></label></div><dl className="presenter-values"><div><dt>Euclidean length</dt><dd>{euclid.toFixed(6)}</dd></div><div><dt>TSPLIB floor(d + 0.5)</dt><dd>{Math.floor(euclid + .5)}</dd></div><div><dt>Python ties-to-even round</dt><dd>{pythonRound}</dd></div></dl><p className="presenter-qualification">The graph cost is the integer metric. Decorative streets and playback speed do not change it.</p></>}
            {chapter.sandbox === 'pheromone_decay' && <><p className="presenter-qualification">Counterfactual single-edge calculation, using the recorded tiny-6 initial tau. A deposit of 1/59 is an illustrative one-tour contribution, not the entire AS colony update.</p><div className="presenter-fields"><label>Evaporation rho = {simRho.toFixed(2)}<input type="range" min={0} max={.8} step={.05} value={simRho} onChange={e => setSimRho(+e.target.value)}/></label><label>ACS greedy q0 = {simQ0.toFixed(2)}<input type="range" min={0} max={1} step={.05} value={simQ0} onChange={e => setSimQ0(+e.target.value)}/></label></div><dl className="presenter-values"><div><dt>Recorded initial tau</dt><dd>{tau0.toPrecision(7)}</dd></div><div><dt>After evaporation</dt><dd>{((1-simRho)*tau0).toPrecision(7)}</dd></div><div><dt>Plus one 1/59 deposit</dt><dd>{((1-simRho)*tau0+1/59).toPrecision(7)}</dd></div></dl><p>ACS chooses the greedy branch with probability {(simQ0*100).toFixed(0)}%; the roulette branch can also choose that same edge.</p></>}
            {(chapter.sandbox === 'city_overview' || chapter.sandbox === 'local_search_ablation') && <><p>Inspect the recorded event stream. Playback is illustrative; the displayed best cost belongs to the selected event.</p><div className="presenter-actions"><button className="btn" onClick={() => seekReplay(displayedEventIdx - 5)}>-5 Events</button><button className="btn" onClick={() => seekReplay(displayedEventIdx + 5)}>+5 Events</button></div><dl className="presenter-values"><div><dt>Event</dt><dd>{trace.events[targetEventIdx]?.seq}</dd></div><div><dt>Best at event</dt><dd>{replay.bestCost ?? '—'}</dd></div><div><dt>Final validated cost</dt><dd>{trace.result.best_solution?.cost ?? '—'}</dd></div></dl>{chapter.sandbox === 'local_search_ablation' && <p>A-n32 ablation medians: uniform {fmt(ablation('uniform_a0_b0')?.median_cost)}; heuristic {fmt(ablation('heuristic_only_a0_b2.5')?.median_cost)}; ACS {fmt(ablation('canonical_acs')?.median_cost)}; 2-opt {fmt(ablation('hybrid_2opt')?.median_cost)}; ACS Hybrid {fmt(ablation('hybrid_2opt_relocate_swap')?.median_cost)}; ACS Hybrid + 2-opt* {fmt(ablation('hybrid_2opt_relocate_swap_star')?.median_cost)}. These are distinct configurations, separate from the calibrated MMAS profile and from the single recorded trace on stage.</p>}</>}
            {(chapter.sandbox === 'benchmark_wilcoxon' || chapter.sandbox === 'equal_wall_clock') && <>
              <div className="presenter-tabs"><button aria-pressed={benchRegime==='fixed_iterations'} onClick={()=>setBenchRegime('fixed_iterations')}>Fixed Iters</button><button aria-pressed={benchRegime==='equal_wall_clock'} onClick={()=>setBenchRegime('equal_wall_clock')}>Equal Clock</button></div>
              {benchRegime==='fixed_iterations' ? <>
                <p>Hybrid fixed-iteration medians · current saved benchmark summary. P-n16-k8 belongs to the tuning subset.</p>
                <div className="presenter-table-scroll"><table><thead><tr><th>Instance</th><th>Median</th><th>BKS gap</th></tr></thead><tbody>{rows.map(r=><tr key={r.instance_id}><th>{r.instance_id}</th><td>{Number(r.median_cost).toFixed(1)}</td><td>{r.median_gap_pct == null ? '—' : `${Number(r.median_gap_pct).toFixed(2)}%`}</td></tr>)}</tbody></table></div>
                <p>{tests.filter(t=>t.significant_holm_0_05).length}/{tests.length} Hybrid-versus-ACS comparisons significant after adjustment across the complete {STUDY_TESTS.length}-comparison family. See Research for paired sample sizes, ties and regimes.</p>
              </> : <>
                <p><strong>Current equal-time archive.</strong> {BUDGET_VALID}/{BUDGET_RUNS} Hybrid records report a validated incumbent. Historical cancelled-incumbent audit records are preserved separately.</p>
                <div className="presenter-table-scroll"><table><thead><tr><th>Instance / budget</th><th>Valid</th><th>Termination</th><th>Median</th></tr></thead><tbody>{CURRENT_BUDGET_ROWS.map(row=><tr key={`${row.instance_id}-${row.tag}`}><th>{row.instance_id}<small>{row.tag}</small></th><td>{row.feasible_count}/{row.n_seeds}</td><td>{Object.entries(row.termination_counts ?? {}).map(([status,n])=>`${n} ${status}`).join(' / ')}</td><td>{fmt(row.median_cost)}</td></tr>)}</tbody></table></div>
                <p className="presenter-qualification">A valid incumbent and a completed iteration are different outcomes. Time limits govern search; total elapsed time may include final validation and export work. These are local CPU experiments, not a deployment latency guarantee.</p>
              </>}
            </>}
          </>}
        </div>
      </aside>}
    </div>

    {showNotes && !hideHud && !isCaptureMode && <section className="presenter-notes"><span>SPEAKER CUE · {chapter.title}</span><p>{chapter.speakerNotes}</p><span>{timer(chapterSec)} / {talkMode==='full'?chapter.durationFullSec:chapter.durationShortSec}s</span></section>}
    {!hideHud && !isCaptureMode && <footer className="presenter-controls">
      <div className="presenter-actions"><button className="btn presenter-icon" disabled={!chapterIdx} onClick={()=>goChapter(chapterIdx-1)} aria-label="Previous chapter"><ChevronLeft size={19}/></button><button className="btn btn-primary" onClick={togglePlayback} aria-label={paused?'Play':'Pause'}>{paused?<Play size={16}/>:<Pause size={16}/>}</button><button className="btn presenter-icon" disabled={chapterIdx===17} onClick={()=>goChapter(chapterIdx+1)} aria-label="Next chapter"><ChevronRight size={19}/></button><button className="btn presenter-icon" onClick={()=>{setChapterSec(0);setSimStepOffset(0);setManualEventIdx(0);setSceneView('replay');setPaused(true);resetSceneCamera();}} aria-label="Replay chapter"><RotateCcw size={16}/></button><span className="presenter-timer"><Clock size={15}/>{timer(talkSec)}</span></div>
      <div className="presenter-chapter-strip">{CHAPTERS.map((c,i)=><button key={c.num} onClick={()=>goChapter(i)} aria-label={`Jump to chapter ${c.num}`} aria-current={i===chapterIdx?'step':undefined}>{String(c.num).padStart(2,'0')}</button>)}</div>
      <div className="presenter-actions"><div className="presenter-spatial" aria-label="Presenter Spatial 2D/3D Toggle"><button aria-pressed={local2D} onClick={()=>setLocal2D(true)}>2D</button><button aria-pressed={!local2D} onClick={()=>setLocal2D(false)}>3D</button></div><button className="btn" onClick={()=>setTalkMode(m=>m==='full'?'short':'full')}>{talkMode==='full'?'22m':'6m'}</button><button className="btn" aria-pressed={showTheoryPanel} onClick={()=>setShowTheoryPanel(v=>!v)}>Theory</button><button className="btn" aria-pressed={showNotes} onClick={()=>setShowNotes(v=>!v)}>Notes</button><button className="btn presenter-icon" aria-label="Hide presenter HUD (H)" onClick={()=>setHideHud(true)}><EyeOff size={16}/></button><button className="btn presenter-icon" aria-label="Toggle fullscreen (F)" onClick={toggleFullscreen}><Maximize2 size={16}/></button><button className="btn presenter-icon" aria-label="Keyboard shortcuts (?)" onClick={()=>setShowHelp(true)}><HelpCircle size={16}/></button><Link className="btn btn-violet" to="/lab">Lab</Link></div>
    </footer>}
    {hideHud && <button className="btn presenter-show-hud" onClick={()=>setHideHud(false)} aria-label="Show presenter HUD"><Eye size={16}/> Show HUD (H)</button>}

    {(showHelp || showMatrixDrawer) && <div className="presenter-modal-backdrop" onClick={()=>{setShowHelp(false);setShowMatrixDrawer(false);}}><div ref={dialogRef} role="dialog" aria-modal="true" aria-label={showHelp?'Presenter keyboard controls':'18-Chapter Navigation Matrix'} className={`presenter-dialog ${showMatrixDrawer?'presenter-dialog--matrix':''}`} onClick={e=>e.stopPropagation()}><div className="presenter-dialog-heading"><div><span>PHEROMONE / DEFENSE</span><h2>{showHelp?'Presenter keyboard controls':'18 chapters. One argument.'}</h2>{showMatrixDrawer && <p className="presenter-matrix-credits">Research team: {TEAM_MEMBERS.join(' · ')}</p>}</div><button className="btn presenter-icon" aria-label="Close dialog" onClick={()=>{setShowHelp(false);setShowMatrixDrawer(false);}}><X size={20}/></button></div>{showMatrixDrawer?<div className="presenter-matrix">{CHAPTERS.map((c,i)=><button key={c.num} onClick={()=>goChapter(i)} aria-current={i===chapterIdx?'step':undefined}><span>{String(c.num).padStart(2,'0')} / {c.act}</span><strong>{c.title}</strong><small>{c.durationFullSec}s · {c.sandbox.replaceAll('_',' ')}</small></button>)}</div>:<><dl className="presenter-shortcuts"><div><dt>PageDown / Enter / ] / L</dt><dd>Next chapter</dd></div><div><dt>PageUp / [ / J</dt><dd>Previous chapter</dd></div><div><dt>1–9 / 0</dt><dd>Chapters 1–10</dd></div><div><dt>M / T / V</dt><dd>Chapter matrix / theory / 2D–3D</dd></div><div><dt>Space / K · ← / →</dt><dd>Play/pause · scrub 2 seconds</dd></div><div><dt>R / N / H / F</dt><dd>Replay / notes / HUD / fullscreen</dd></div><div><dt>Escape / Tab</dt><dd>Close dialog / cycle controls</dd></div></dl><button className="btn btn-primary" onClick={()=>setShowHelp(false)}>Close</button></>}</div></div>}
  </div>;
}
