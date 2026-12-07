export type ArchFlowMode = 'all' | 'live_sse' | 'oracle_math' | 'research_pipeline';

export interface ArchLayerSpec {
  id: string;
  tier: number;
  name: string;
  shortLabel: string;
  accent: string;
  baseY: number;
  summary: string;
}

export interface ArchModuleSpec {
  id: string;
  layerId: string;
  name: string;
  shortName: string;
  role: string;
  files: string[];
  position: [number, number]; // [x, z] on its tier deck
  size: [number, number, number]; // [w, h, d]
  accent: string;
  summary: string;
  guarantees: string[];
  linkTo: string;
  linkLabel: string;
  flows: ArchFlowMode[];
}

export interface ArchEdgeSpec {
  id: string;
  from: string;
  to: string;
  protocol: string;
  flows: ArchFlowMode[];
  color: string;
}

export const ARCH_LAYERS: ArchLayerSpec[] = [
  {
    id: 'data',
    tier: 1,
    name: 'Layer 01 · Datasets, Provenance & Schemas',
    shortLabel: 'L1 DATA & CONTRACTS',
    accent: '#6DA7C9',
    baseY: -3.2,
    summary: 'SHA-256 verified CVRPLIB mirrors, synthetic stress fixtures, and strict schema_version 1.0 contracts.',
  },
  {
    id: 'solver',
    tier: 2,
    name: 'Layer 02 · Pure Scientific Solver Kernel',
    shortLabel: 'L2 SOLVER KERNEL',
    accent: '#B6DFC3',
    baseY: -1.6,
    summary: 'UI-independent Python optimization engine with AS, canonical ACS, CVRP MMAS, 2-opt*, HiGHS MILP & zero-trust validator.',
  },
  {
    id: 'service',
    tier: 3,
    name: 'Layer 03 · Worker API & Benchmark Engine',
    shortLabel: 'L3 API & BENCHMARKS',
    accent: '#94B2CB',
    baseY: 0.0,
    summary: 'Bounded FastAPI ProcessPoolExecutor streaming SSE events to SQLite while experiments generate paired-seed statistics.',
  },
  {
    id: 'web',
    tier: 4,
    name: 'Layer 04 · Interactive Observatory & State Machine',
    shortLabel: 'L4 WEB & WEBGL STUDIO',
    accent: '#B6DFC3',
    baseY: 1.6,
    summary: 'Deterministic replay state machine driving the R3F miniature 3D city, live Lab, Research Atlas & 18-chapter Presenter.',
  },
  {
    id: 'verification',
    tier: 5,
    name: 'Layer 05 · Verification, Audits & Defense',
    shortLabel: 'L5 QA & DEFENSE',
    accent: '#F59E0B',
    baseY: 3.2,
    summary: '49 pytest checks, Chromium E2E regression gates, preserved audits, docs/report.md, and the 10-page PDF report.',
  },
];

export const ARCH_MODULES: ArchModuleSpec[] = [
  {
    id: 'cvrplib_data',
    layerId: 'data',
    name: 'CVRPLIB & Stress Registry',
    shortName: 'data/manifest',
    role: 'Benchmark & Adversarial Inputs',
    files: ['data/manifest.json', 'data/cvrplib/', 'solver/fixtures.py', 'api/instances.py'],
    position: [-3.2, 0.4],
    size: [2.2, 0.52, 1.5],
    accent: '#6DA7C9',
    summary: 'Hosts tiny-6, City-18, E/P/B/A/F/M/X/ORTEC CVRPLIB instances with SHA-256 manifests and adversarial stress traps.',
    guarantees: [
      'Explicit provenance (URL, license, BKS, snapshot date)',
      'Reversible external-to-internal customer ID mapping',
      'Immutable Pydantic Instance objects prevent mutation mid-run',
    ],
    linkTo: '/research',
    linkLabel: 'Inspect Datasets',
    flows: ['all', 'live_sse', 'oracle_math', 'research_pipeline'],
  },
  {
    id: 'distances_contract',
    layerId: 'data',
    name: 'TSPLIB Distance Engine',
    shortName: 'distances.py',
    role: 'Exact Metric Equivalence (ADR-005)',
    files: ['solver/distances.py', 'solver/schemas.py', 'web/src/contracts/types.ts'],
    position: [0.0, -0.5],
    size: [2.2, 0.52, 1.5],
    accent: '#7EC8E3',
    summary: 'Enforces TSPLIB EUC_2D floor(hypot + 0.5) rounding (never Python banker round) and symmetric EXPLICIT matrix validation.',
    guarantees: [
      'Zero drift against published CVRPLIB Best-Known Solutions',
      '1e-9 epsilon visibility denominator clamp without mutating cost matrix',
      'Mirrored Python Pydantic schemas & TypeScript contracts',
    ],
    linkTo: '/present?chapter=6',
    linkLabel: 'See Metric Chapter',
    flows: ['all', 'live_sse', 'oracle_math', 'research_pipeline'],
  },
  {
    id: 'calibration_split',
    layerId: 'data',
    name: 'Disjoint Calibration Split',
    shortName: 'calibrate.py',
    role: 'Held-Out Tuning Manifest',
    files: ['experiments/calibrate.py', 'artifacts/benchmarks/calibration_manifest.json'],
    position: [3.2, 0.4],
    size: [2.2, 0.52, 1.5],
    accent: '#94B2CB',
    summary: 'Tunes hyper-parameters strictly on 3 tuning instances (P-n16-k8, clustered-24, radial-20), keeping 8 benchmark instances cleanly held out.',
    guarantees: [
      'Selected MMAS Hybrid profile: beta=3.5, rho=0.15, ls_top_k=4',
      'SHA-256 calibration artifact consumed directly by benchmark runner',
      'Tuning instances explicitly separated from evaluation claims',
    ],
    linkTo: '/research',
    linkLabel: 'View Manifest',
    flows: ['all', 'research_pipeline'],
  },
  {
    id: 'aco_kernel',
    layerId: 'solver',
    name: 'AS / ACS / MMAS Kernel',
    shortName: 'solver/aco.py',
    role: 'Pure Python Swarm Engine',
    files: ['solver/aco.py', 'solver/baselines.py', 'solver/runner.py'],
    position: [-3.3, -0.35],
    size: [2.1, 0.62, 1.5],
    accent: '#B6DFC3',
    summary: 'Strictly separates canonical AS, ACS (alpha=1, q0, xi), and bounded CVRP MMAS with stagnation resets and log-space transition probabilities.',
    guarantees: [
      'Hard capacity mask F_i zeroes infeasible candidates before normalization',
      'Deterministic PCG64 RNG streams with recorded candidate draws',
      'Authoritative MMAS bounds [tau_min, tau_max] & reset telemetry',
    ],
    linkTo: '/lab',
    linkLabel: 'Run in Lab',
    flows: ['all', 'live_sse', 'research_pipeline'],
  },
  {
    id: 'local_search',
    layerId: 'solver',
    name: 'Exact-Delta Local Search',
    shortName: 'local_search.py',
    role: '2-opt · Relocate · Swap · 2-opt*',
    files: ['solver/local_search.py'],
    position: [-1.0, 0.55],
    size: [2.05, 0.62, 1.5],
    accent: '#9AE6B4',
    summary: 'Applies intra-route 2-opt and cross-route relocate, swap, and Potvin-Rousseau 2-opt* tail exchanges with O(1) prefix-demand checks.',
    guarantees: [
      'Pre-computed native list views remove Python scalar indexing overhead',
      'Elite ls_top_k throttling polishes only top colony constructions',
      'Every move verifies delta alignment against full route cost',
    ],
    linkTo: '/present?chapter=12',
    linkLabel: 'Inspect Operators',
    flows: ['all', 'live_sse', 'research_pipeline'],
  },
  {
    id: 'validator',
    layerId: 'solver',
    name: 'Zero-Trust Validator',
    shortName: 'validator.py',
    role: 'Independent Feasibility Gate',
    files: ['solver/validator.py'],
    position: [1.3, -0.45],
    size: [2.05, 0.62, 1.5],
    accent: '#38E8B0',
    summary: 'Solver-independent auditor that checks customer partition uniqueness, depot closure, route demand <= Q, fleet cap K, and recomputed objective.',
    guarantees: [
      'Rejects invalid solutions from pheromone updates and API exports',
      'Distinguishes deadline cancellation from solution infeasibility',
      'Shared single validator across baselines, ACO, and exact solvers',
    ],
    linkTo: '/present?chapter=18',
    linkLabel: 'View Axioms',
    flows: ['all', 'live_sse', 'oracle_math', 'research_pipeline'],
  },
  {
    id: 'exact_oracle',
    layerId: 'solver',
    name: 'Exact DP & HiGHS MILP',
    shortName: 'solver/exact.py',
    role: 'Small-Instance Ground Truth',
    files: ['solver/exact.py'],
    position: [3.4, 0.45],
    size: [2.0, 0.62, 1.45],
    accent: '#F59E0B',
    summary: 'Cross-verifies Held-Karp subset partitioning DP against SciPy HiGHS 3-index arc MILP to certify tiny optima (e.g. tiny-6 L*=59).',
    guarantees: [
      'Proves fixed-fleet packing infeasibility via integer certificate',
      'Never used silently on larger benchmark runs',
      'Zero duality gap on all covered tiny verification fixtures',
    ],
    linkTo: '/present?chapter=9',
    linkLabel: 'Open Oracle Ch. 9',
    flows: ['all', 'oracle_math'],
  },
  {
    id: 'fastapi_worker',
    layerId: 'service',
    name: 'FastAPI + Worker Pool',
    shortName: 'api/worker.py',
    role: 'Isolated Process Execution',
    files: ['api/main.py', 'api/worker.py', 'api/storage.py'],
    position: [-2.5, 0.15],
    size: [2.5, 0.58, 1.55],
    accent: '#6DA7C9',
    summary: 'Executes live CVRP runs inside bounded ProcessPoolExecutor workers with cooperative cancel flags, SQLite retention, and SSE streaming.',
    guarantees: [
      'Non-blocking async event loop during CPU-bound optimization',
      'Bounded queue, payload limits, and sanitized exports',
      'Real-time SSE sequence resumption and offline static parity',
    ],
    linkTo: '/lab',
    linkLabel: 'Test Live API',
    flows: ['all', 'live_sse'],
  },
  {
    id: 'benchmark_engine',
    layerId: 'service',
    name: 'Multi-Seed Statistics Suite',
    shortName: 'experiments/',
    role: '2,759 Executed Runs · Holm Tests',
    files: ['experiments/run_standard.py', 'experiments/run_sensitivity_and_ablations.py', 'experiments/analyze.py', 'experiments/generate_report.py'],
    position: [2.4, -0.1],
    size: [2.75, 0.58, 1.55],
    accent: '#94B2CB',
    summary: 'Separates fixed-iteration and sequential equal-wall-clock regimes across 2,759 runs, computing 51 paired Wilcoxon-Holm tests.',
    guarantees: [
      'Generates all SVG/PNG figures, summary.json & docs/report.md automatically',
      'Paired rank-biserial effect sizes without fabricated gains',
      'Retains all cancelled timeouts and stress outcomes transparently',
    ],
    linkTo: '/research',
    linkLabel: 'Explore Benchmarks',
    flows: ['all', 'research_pipeline'],
  },
  {
    id: 'replay_machine',
    layerId: 'web',
    name: 'Deterministic Replay Machine',
    shortName: 'replayMachine.ts',
    role: 'Event-Driven State Reconstruction',
    files: ['web/src/engine/replayMachine.ts', 'web/src/services/apiClient.ts'],
    position: [-2.9, 0.2],
    size: [2.35, 0.56, 1.5],
    accent: '#B6DFC3',
    summary: 'Pure TypeScript state machine reconstructing routes, tau matrix checkpoints, entropy H_norm, and MMAS bounds from TraceEvent streams.',
    guarantees: [
      'Matches Python MMAS checkpoint matrices down to zero numerical error',
      'Decouples visual playback speed from true solver compute ms',
      'Marks downsampled historical streams honestly without guessing missing matrices',
    ],
    linkTo: '/lab',
    linkLabel: 'Step Trace Events',
    flows: ['all', 'live_sse', 'oracle_math'],
  },
  {
    id: 'city_webgl',
    layerId: 'web',
    name: '3D Miniature City & Fleet',
    shortName: 'CityScene3D.tsx',
    role: 'React Three Fiber + Drei',
    files: ['web/src/three/CityScene3D.tsx', 'web/src/three/CityEnvironment.tsx', 'web/src/three/ExternalModels.tsx'],
    position: [0.1, -0.3],
    size: [2.45, 0.56, 1.5],
    accent: '#7EDBB2',
    summary: 'Procedural city massing, GLB depot & delivery vehicles, elevated graph arcs, layer separation, and follow-truck tracking cameras.',
    guarantees: [
      'Accessible 2D SVG route map fallback (zero WebGL dependency)',
      'Zero GPU draw calls when paused or off-screen',
      'Every rendered vehicle route uses authoritative solver tour indices',
    ],
    linkTo: '/#act-01',
    linkLabel: 'View Observatory',
    flows: ['all', 'live_sse'],
  },
  {
    id: 'web_pages',
    layerId: 'web',
    name: '5-Route Editorial Application',
    shortName: 'web/src/pages/',
    role: 'Overview · Lab · Research · Present · Docs',
    files: ['web/src/pages/HomePage.tsx', 'web/src/pages/LabPage.tsx', 'web/src/pages/ResearchPage.tsx', 'web/src/pages/PresentPage.tsx', 'web/src/pages/DocsPage.tsx'],
    position: [3.1, 0.2],
    size: [2.3, 0.56, 1.5],
    accent: '#B6DFC3',
    summary: 'Unifies GSAP ScrollTrigger narrative, interactive Live Lab, KaTeX formulas, 18-chapter defense deck, and this 3D Architecture Explorer.',
    guarantees: [
      'Lazy code-splitting keeps 3D chunks deferred off initial route paint',
      'Full keyboard & Command Palette (Ctrl+K) + Reduced Motion support',
      'Tested across 6 responsive desktop/tablet/mobile viewports',
    ],
    linkTo: '/present?chapter=1',
    linkLabel: 'Open Presenter',
    flows: ['all', 'live_sse', 'research_pipeline'],
  },
  {
    id: 'verification_suite',
    layerId: 'verification',
    name: '49 Pytests & Chromium QA',
    shortName: 'tests/ + audits',
    role: 'Contract · API · E2E Browser Gates',
    files: ['tests/contracts/', 'tests/api/', 'tests/solver/', 'tests/web/e2e_browser_qa.py', 'tests/web/scene_interaction_qa.py'],
    position: [-2.1, -0.1],
    size: [2.6, 0.54, 1.45],
    accent: '#F59E0B',
    summary: 'Independent test suite asserting probabilities sum to 1, TSPLIB rounding, HiGHS parity, SSE cancel/reconnect, and real browser interaction.',
    guarantees: [
      '49/49 pytest suites + 14 browser QA + 10 3D scene checks passing',
      'SHA-256 preserved independent audit at memory/independent_audit/',
      'Recomputes all 87 standard summary rows directly from raw JSONL',
    ],
    linkTo: '/research',
    linkLabel: 'Audit Evidence',
    flows: ['all', 'oracle_math', 'research_pipeline'],
  },
  {
    id: 'defense_deliverables',
    layerId: 'verification',
    name: 'Reports, 10-Page PDF & Deck',
    shortName: 'docs/ + output/pdf/',
    role: 'Publication & Defense Artifacts',
    files: ['docs/theory.md', 'docs/report.md', 'docs/presentation.md', 'output/pdf/PHEROMONE_Project_Report.pdf'],
    position: [2.1, 0.1],
    size: [2.6, 0.54, 1.45],
    accent: '#FBBF24',
    summary: 'Compiles verifiable Markdown reports, 18-chapter speaker defense, and the verified 10-page graphical PDF publication directly from artifacts.',
    guarantees: [
      'Zero manually transcribed numbers in reports or charts',
      'Self-contained worked tiny-6 AS trace verified down to RNG draw values',
      'Honest scope framing avoiding unsubstantiated industrial SOTA claims',
    ],
    linkTo: '/present?chapter=14',
    linkLabel: 'Jump to Ch. 14',
    flows: ['all', 'oracle_math', 'research_pipeline'],
  },
];

export const ARCH_EDGES: ArchEdgeSpec[] = [
  { id: 'e1', from: 'cvrplib_data', to: 'distances_contract', protocol: 'Instance JSON + EXPLICIT/EUC_2D', flows: ['all', 'live_sse', 'oracle_math', 'research_pipeline'], color: '#6DA7C9' },
  { id: 'e2', from: 'cvrplib_data', to: 'aco_kernel', protocol: 'Immutable Normalized Instance', flows: ['all', 'live_sse', 'research_pipeline'], color: '#B6DFC3' },
  { id: 'e3', from: 'distances_contract', to: 'aco_kernel', protocol: 'c[i,j], eta[i,j]', flows: ['all', 'live_sse', 'research_pipeline'], color: '#B6DFC3' },
  { id: 'e4', from: 'distances_contract', to: 'validator', protocol: 'Authoritative Cost Matrix', flows: ['all', 'live_sse', 'oracle_math', 'research_pipeline'], color: '#38E8B0' },
  { id: 'e5', from: 'distances_contract', to: 'exact_oracle', protocol: 'DP & MILP Matrix', flows: ['all', 'oracle_math'], color: '#F59E0B' },
  { id: 'e6', from: 'calibration_split', to: 'benchmark_engine', protocol: 'Calibrated MMAS+2-opt* Config', flows: ['all', 'research_pipeline'], color: '#94B2CB' },
  { id: 'e7', from: 'aco_kernel', to: 'local_search', protocol: 'Feasible Ant Constructions', flows: ['all', 'live_sse', 'research_pipeline'], color: '#9AE6B4' },
  { id: 'e8', from: 'local_search', to: 'aco_kernel', protocol: 'Polished Top-K Tours -> tau', flows: ['all', 'live_sse', 'research_pipeline'], color: '#9AE6B4' },
  { id: 'e9', from: 'aco_kernel', to: 'validator', protocol: 'Candidate Solutions', flows: ['all', 'live_sse', 'oracle_math', 'research_pipeline'], color: '#38E8B0' },
  { id: 'e10', from: 'exact_oracle', to: 'validator', protocol: 'Optimal / Infeasible Certs', flows: ['all', 'oracle_math'], color: '#F59E0B' },
  { id: 'e11', from: 'validator', to: 'fastapi_worker', protocol: 'Validated RunResult + TraceEvents', flows: ['all', 'live_sse'], color: '#6DA7C9' },
  { id: 'e12', from: 'validator', to: 'benchmark_engine', protocol: 'Validated Raw JSONL Logs', flows: ['all', 'research_pipeline'], color: '#94B2CB' },
  { id: 'e13', from: 'fastapi_worker', to: 'replay_machine', protocol: 'REST + SSE Event Stream', flows: ['all', 'live_sse'], color: '#B6DFC3' },
  { id: 'e14', from: 'replay_machine', to: 'city_webgl', protocol: 'Routes, Tau Edges & Snapshot', flows: ['all', 'live_sse'], color: '#7EDBB2' },
  { id: 'e15', from: 'city_webgl', to: 'web_pages', protocol: 'Interactive Canvas + 2D SVG', flows: ['all', 'live_sse'], color: '#B6DFC3' },
  { id: 'e16', from: 'benchmark_engine', to: 'web_pages', protocol: 'summary.json + 12 Figures', flows: ['all', 'research_pipeline'], color: '#94B2CB' },
  { id: 'e17', from: 'validator', to: 'verification_suite', protocol: 'Zero-Trust Unit/Property Invariants', flows: ['all', 'oracle_math'], color: '#F59E0B' },
  { id: 'e18', from: 'exact_oracle', to: 'verification_suite', protocol: 'DP == HiGHS MILP Assertion', flows: ['all', 'oracle_math'], color: '#F59E0B' },
  { id: 'e19', from: 'benchmark_engine', to: 'defense_deliverables', protocol: 'Wilcoxon-Holm & Report Gen', flows: ['all', 'research_pipeline'], color: '#FBBF24' },
  { id: 'e20', from: 'web_pages', to: 'defense_deliverables', protocol: 'Chromium QA & 10-Page PDF', flows: ['all', 'research_pipeline'], color: '#FBBF24' },
];
