import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  BarChart3,
  CheckCircle2,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ChevronUp,
  FileText,
  FlaskConical,
  MonitorPlay,
} from 'lucide-react';
import { BUNDLED_BENCHMARK_SUMMARY, getOfflineInstance, getOfflineTrace } from '../data/offlineData';
import { fetchLiveBenchmarks } from '../services/apiClient';
import { MathFormula } from '../components/MathFormula';
import { ConvergenceChart } from '../components/ConvergenceChart';
import { RouteMap2D } from '../components/RouteMap2D';
import '../styles/research.css';

interface TheoryModule {
  num: string;
  title: string;
  subtitle: string;
  tex: string[];
  note: string;
}

const THEORY_MODULES: TheoryModule[] = [
  {
    num: '01 / 04',
    title: 'CVRP Formulation & Lower Bound',
    subtitle: 'Single-depot homogeneous set partitioning with strict capacity constraints.',
    tex: [
      String.raw`\min \sum_{r=1}^{m} \sum_{t=0}^{s_r} c_{v_{r,t},\,v_{r,t+1}} \quad \text{s.t.} \quad \sum_{i \in S_r} q_i \le Q,\; \bigsqcup_{r=1}^m S_r = V \setminus \{0\}`,
    ],
    note: 'Every customer is visited once, each route returns to the depot, and each load is at most Q. For a capped fleet K, ceil(sum(q_i)/Q) ≤ K is necessary, but does not prove that demands can be packed into K vehicles.',
  },
  {
    num: '02 / 04',
    title: 'Feasible Masking F_i & Choice Kernel',
    subtitle: 'Hard capacity constraints zero out infeasible neighbors prior to normalization.',
    tex: [
      String.raw`F_i = \{j \in U : q_j \le Q_{\text{rem}}\}, \qquad p_{ij} = \frac{\tau_{ij}^{\alpha}\eta_{ij}^{\beta}}{\sum_{k \in F_i}\tau_{ik}^{\alpha}\eta_{ik}^{\beta}}\;\;(j \in F_i)`,
    ],
    note: 'Every constructive decision samples over valid unvisited stops only, using exact TSPLIB EUC_2D integer distances (floor(hypot + 0.5)) per ADR-005.',
  },
  {
    num: '03 / 04',
    title: 'AS, ACS & a CVRP MAX–MIN adaptation',
    subtitle: 'Separate construction rules and trail updates; Hybrid adds local search.',
    tex: [
      String.raw`\text{AS: }\;\tau_{ij} \leftarrow (1-\rho)\tau_{ij} + \sum_{a \in \mathcal{F}} \frac{C}{L_a}\mathbf{1}_{\{\{i,j\}\in E_a\}}`,
      String.raw`\text{ACS: }\;\tau_{ij} \leftarrow (1-\xi)\tau_{ij} + \xi\tau_0\;\text{(local)}, \quad \tau_{ij} \leftarrow (1-\rho)\tau_{ij} + \frac{\rho}{L_{\text{best}}}\;\text{(global)}`,
      String.raw`\text{MMAS: }\;\tau_{ij} \leftarrow \operatorname{clip}_{[\tau_{\min},\tau_{\max}]}\!\left((1-\rho)\tau_{ij}+\frac{C}{L_{\text{best}}}\mathbf{1}_{\{\{i,j\}\in E_{\text{best}}\}}\right)`,
    ],
    note: 'ACS fixes alpha = 1 and applies its global update only to best-tour edges; tau₀ = 1/(n·L_NFN). AS deposits from feasible ants. The CVRP MMAS adaptation uses bounded trails, effective evaporation max(ρ, 0.02), and iteration-best deposit except every third iteration, when it uses best-so-far. Capacity masking changes branching; the complete adaptation is documented in docs/theory.md.',
  },
  {
    num: '04 / 04',
    title: 'Exact-Delta Local Search & Oracles',
    subtitle: '2-opt, relocate, swap and inter-route 2-opt*, checked against independent oracles.',
    tex: [
      String.raw`\Delta_{\text{2-opt}} = c_{ac} + c_{bd} - c_{ab} - c_{cd} < 0, \qquad \text{load}(r_2) + q_u \le Q`,
    ],
    note: '2-opt* exchanges route tails while preserving both capacities. Moves use exact distance deltas and independent validation. Subset DP and SciPy HiGHS MILP certify tiny fixtures; no such certificate is claimed for heuristic benchmark solutions.',
  },
];

const BENCHMARK_FIGURES = [
  {
    file: 'fig1_convergence_iqr.svg',
    short: 'Fig 1 · Convergence',
    title: 'Fig 1 · Convergence Curves (Median & IQR across Paired Seeds)',
    insight: 'Hybrid ACO descends steeply in early iterations while pure AS/ACS stabilize at higher plateaus.',
  },
  {
    file: 'fig2_bks_gap_boxplot.svg',
    short: 'Fig 2 · BKS Gaps',
    title: 'Fig 2 · Best-Known Solution (BKS) Gap Distribution',
    insight: 'Compare distributions, not a single lucky seed. The current calibrated Hybrid reaches a zero median gap on A-n32-k5; per-instance seeds and IQR appear in the explorer below. BKS matches are not new optimality proofs.',
  },
  {
    file: 'fig3_pareto_time_quality.svg',
    short: 'Fig 3 · Pareto',
    title: 'Fig 3 · Recorded Runtime–Quality Observations',
    insight: 'Recorded costs and times span instances and execution regimes. This scatter does not compute a Pareto frontier; fixed-iteration timings include concurrent worker contention.',
  },
  {
    file: 'fig4_ablations.svg',
    short: 'Fig 4 · Ablations',
    title: 'Fig 4 · Ablation Study (Random vs Heuristic vs Memory vs Hybrid LS)',
    insight: 'Component ablations isolate heuristic sampling, memory and local search. On A-n32-k5 the ACS Hybrid without 2-opt* has median 785; the 2-opt* variant has median 784 over 10 seeds. These ablations use their own configurations, separate from the calibrated MMAS profile.',
  },
  {
    file: 'fig5_sensitivity_heatmap.svg',
    short: 'Fig 5 · Sensitivity',
    title: 'Fig 5 · Hyperparameter Sensitivity Heatmaps (alpha, beta, rho, q0)',
    insight: 'The legacy AS/ACS sensitivity grid and the later seven-profile calibration are separate experiments. The current selected MMAS profile, tuning instances and held-out evaluation split are recorded in the calibration manifest below.',
  },
  {
    file: 'fig6_scaling_and_stress.svg',
    short: 'Fig 6 · Scaling',
    title: 'Fig 6 · Recorded Size–Runtime Observations',
    insight: 'Budgets change with instance size, so this is not an asymptotic scaling experiment. Use the equal-time explorer for budgeted quality; inspect status and valid-incumbent availability separately.',
  },
];

export function ResearchPage() {
  const [summary, setSummary] = useState<Record<string, any>>(BUNDLED_BENCHMARK_SUMMARY);
  const [summarySource, setSummarySource] = useState('Bundled benchmark archive');
  const [activeTheoryIdx, setActiveTheoryIdx] = useState(0);
  const [visualMode, setVisualMode] = useState<'tiny' | 'conv'>('tiny');
  const [activeFigIdx, setActiveFigIdx] = useState(0);
  const [wilcoxonFilter, setWilcoxonFilter] = useState<'hybrid' | 'all'>('hybrid');
  const [regimeTab, setRegimeTab] = useState<'fixed_iterations' | 'equal_wall_clock' | 'ablations' | 'stress'>('fixed_iterations');
  const [instanceQuery, setInstanceQuery] = useState('');
  const [expandedKeys, setExpandedKeys] = useState<Record<string, boolean>>({ 'A-n32-k5': true });

  const tinyInst = useMemo(() => getOfflineInstance('tiny-6')!, []);
  const tinyAs = useMemo(() => getOfflineTrace('tiny_as_teaching')!, []);
  const cityHybrid = useMemo(() => getOfflineTrace('city_hybrid_aco')!, []);
  const en13Hybrid = useMemo(() => getOfflineTrace('en13_hybrid_aco')!, []);

  useEffect(() => {
    let mounted = true;
    fetchLiveBenchmarks().then((live) => {
      if (mounted && live && Object.keys(live).length > 0) {
        setSummary(live);
        setSummarySource('Local API benchmark archive');
      }
    });
    return () => {
      mounted = false;
    };
  }, []);

  const aggregateRows: any[] = Array.isArray(summary.standard_summary)
    ? summary.standard_summary
    : Array.isArray(summary.smoke_runs)
      ? summary.smoke_runs
      : [];

  const ablationRows: any[] = Array.isArray(summary.ablation_summary) ? summary.ablation_summary : [];
  const stressRows: any[] = Array.isArray(summary.stress_summary) ? summary.stress_summary : [];
  const wilcoxonRows: any[] = Array.isArray(summary.wilcoxon_tests) ? summary.wilcoxon_tests : [];

  const filteredWilcoxon = useMemo(
    () =>
      wilcoxonFilter === 'hybrid'
        ? wilcoxonRows.filter((w) => w.algo_b === 'hybrid_aco')
        : wilcoxonRows,
    [wilcoxonRows, wilcoxonFilter]
  );

  // Group standard rows cleanly by instance_id for accordion explorer
  const groupedInstances = useMemo(() => {
    const q = instanceQuery.trim().toLowerCase();
    const relevant = aggregateRows.filter((r) => {
      const regMatch =
        regimeTab === 'fixed_iterations'
          ? r.regime === 'fixed_iterations' || r.regime === 'baseline'
          : r.regime === 'equal_wall_clock' || r.regime === 'scaling_probe';
      if (!regMatch) return false;
      if (!q) return true;
      return String(r.instance_id).toLowerCase().includes(q) || String(r.algorithm).toLowerCase().includes(q);
    });
    const map = new Map<string, any[]>();
    for (const r of relevant) {
      const list = map.get(r.instance_id) ?? [];
      list.push(r);
      map.set(r.instance_id, list);
    }
    return Array.from(map.entries());
  }, [aggregateRows, regimeTab, instanceQuery]);

  const counts = (summary.counts ?? {}) as Record<string, number>;
  const recordedRuns = Object.values(counts).reduce((sum, count) => sum + Number(count), 0);
  const calibration = summary.calibration_manifest as Record<string, any> | undefined;
  const currentHybridBudgetRows = aggregateRows.filter(r => r.algorithm === 'hybrid_aco' && (r.regime === 'equal_wall_clock' || r.regime === 'scaling_probe'));
  const hybridBudgetRuns = currentHybridBudgetRows.reduce((sum, row) => sum + Number(row.n_seeds ?? 0), 0);
  const hybridValidIncumbents = currentHybridBudgetRows.reduce((sum, row) => sum + Number(row.feasible_count ?? 0), 0);
  const activeTheory = THEORY_MODULES[activeTheoryIdx] ?? THEORY_MODULES[0];
  const activeFigure = BENCHMARK_FIGURES[activeFigIdx] ?? BENCHMARK_FIGURES[0];

  const toggleExpand = (key: string) => {
    setExpandedKeys((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  return (
    <div className="research-outer">
      <div className="research-atlas">
        {/* Obsidian Hero Header */}
        <header className="research-hero">
          <div>
            <span className="research-eyebrow">RESEARCH / THEORY &amp; EVIDENCE</span>
            <h1>A result you can inspect.</h1>
            <p>
              Can shared trail memory and local search improve capacity-constrained routing? Follow the formulation, compare paired-seed experiments, and inspect the limits of the evidence.
            </p>
          </div>
          <div style={{ display: 'flex', gap: '0.55rem', alignItems: 'center', flexWrap: 'wrap' }}>
            <Link to="/lab" className="btn btn-primary" style={{ textDecoration: 'none' }}>
              <FlaskConical size={15} /> Test in Lab
            </Link>
            <Link to="/present?chapter=14" className="btn btn-violet" style={{ textDecoration: 'none' }}>
              <MonitorPlay size={15} /> Evidence Deck (Ch 14–17)
            </Link>
            <Link to="/docs" className="btn btn-ghost" style={{ textDecoration: 'none' }}>
              <FileText size={15} /> Docs
            </Link>
          </div>
        </header>

        {/* Optibiz 5-Stat KPI Bar */}
        <div className="research-statbar">
          {[
            ['Recorded runs', recordedRuns.toLocaleString(), false],
            ['Standard suite', String(counts.standard_runs ?? 0), false],
            ['Ablations & sensitivity', String(counts.sensitivity_ablation_runs ?? 0), false],
            ['Stress & smoke', String((counts.stress_runs ?? 0) + (counts.smoke_runs ?? 0)), false],
            ['Hybrid comparisons significant', `${wilcoxonRows.filter((w) => w.algo_b === 'hybrid_aco' && w.significant_holm_0_05).length} / ${wilcoxonRows.filter((w) => w.algo_b === 'hybrid_aco').length}`, true],
          ].map(([label, val, hi]) => (
            <div key={String(label)} className={`research-stat ${hi ? 'research-stat--highlight' : ''}`}>
              <div className="font-mono" style={{ textTransform: 'uppercase' }}>
                {String(label)}
              </div>
              <div>{String(val)}</div>
            </div>
          ))}
        </div>

        <div className="research-provenance" role="note">
          <span>{summarySource}</span>
          <span>Generated {summary.generated_at ? new Date(summary.generated_at).toISOString().replace('T', ' ').slice(0, 19) + ' UTC' : 'date unavailable'}</span>
          <span>Saved experiments · API availability does not mean a new experiment is running</span>
        </div>

        <section className="research-study-design" aria-labelledby="study-design-title">
          <div>
            <span className="research-eyebrow">STUDY DESIGN</span>
            <h2 id="study-design-title">One question. Two budgets.</h2>
            <p>Fixed iterations reveal search behavior at a chosen iteration count. Equal wall-clock budgets compare solution quality under a time limit. Local search changes work per iteration, so these answer different questions.</p>
          </div>
          <dl>
            <div><dt>Contribution</dt><dd>An original, inspectable ACO implementation with independent validation, exact tiny-instance checks, and reproducible visual evidence.</dd></div>
            <div><dt>Scope</dt><dd>Static, symmetric, single-depot CVRP with one vehicle capacity. Graph distances do not model streets or travel times.</dd></div>
            <div><dt>Interpretation</dt><dd>Recorded comparisons establish behavior on this benchmark set. They do not establish superiority to modern industrial solvers or out-of-distribution generalization.</dd></div>
          </dl>
        </section>

        {calibration && (
          <details className="research-calibration">
            <summary>Calibration provenance <span className="font-mono">{calibration.selected_profile_id}</span></summary>
            <div>
              <p><strong>Selected configuration.</strong> {calibration.selected_config?.aco_variant?.toUpperCase()} + {calibration.selected_config?.local_search}; α = {calibration.selected_config?.alpha}, β = {calibration.selected_config?.beta}, ρ = {calibration.selected_config?.rho}, local search on the top {calibration.selected_config?.ls_top_k} ants.</p>
              <p><strong>Tuning only.</strong> {(calibration.tuning_instances ?? []).join(', ')}; seeds {(calibration.seeds ?? []).join(', ')}; {calibration.ants} ants and {calibration.iterations} iterations. P-n16-k8 appears in the overview tables but is a tuning instance, not held-out evidence.</p>
              <p><strong>Held out from this calibration.</strong> {(calibration.held_out_evaluation_instances ?? []).join(', ')}. This is a within-project evaluation split, not a claim of unseen-instance deployment performance.</p>
              <p><strong>Selection criterion.</strong> {calibration.selection_criterion}. The legacy sensitivity/ablation configurations and historical audit remain separate evidence.</p>
              <p className="font-mono research-manifest-hash">Manifest SHA-256 {calibration.manifest_sha256 ?? 'not recorded'}</p>
            </div>
          </details>
        )}

        {/* SECTION 1: LoadSwift Dark Sidebar + White Concept Card */}
        <section className="research-theory">
          <aside className="research-theory-rail">
            <div className="font-mono" style={{ fontSize: '0.78rem', letterSpacing: '0.08em', fontWeight: 700 }}>
              THEORY INDEX · {activeTheory.num}
            </div>
            {THEORY_MODULES.map((mod, idx) => {
              const isActive = idx === activeTheoryIdx;
              return (
                <button
                  key={mod.num}
                  type="button"
                  className={isActive ? 'is-active' : ''}
                  onClick={() => setActiveTheoryIdx(idx)}
                >
                  <div className="font-mono" style={{ fontSize: '0.8rem', color: isActive ? '#A9D9C6' : '#A8BBD0', fontWeight: 700 }}>
                    {mod.num}
                  </div>
                  <div style={{ fontFamily: 'var(--font-display)', fontSize: '1rem', fontWeight: 700, color: '#FFFFFF', marginTop: '0.2rem' }}>
                    {mod.title}
                  </div>
                  {isActive && (
                    <p style={{ margin: '0.35rem 0 0', fontSize: '0.82rem', color: 'rgba(255,255,255,0.85)', lineHeight: 1.45 }}>
                      {mod.subtitle}
                    </p>
                  )}
                </button>
              );
            })}
          </aside>

          <div className="research-card-white" style={{ display: 'flex', flexDirection: 'column', gap: '1.15rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.6rem' }}>
              <h2 style={{ fontSize: '1.3rem', color: '#000000', fontWeight: 700 }}>{activeTheory.title}</h2>
              <div className="seg-capsule seg-capsule--light">
                <button
                  type="button"
                  className={`seg-btn ${visualMode === 'tiny' ? 'active' : ''}`}
                  onClick={() => setVisualMode('tiny')}
                >
                  Worked tiny-6 Map
                </button>
                <button
                  type="button"
                  className={`seg-btn ${visualMode === 'conv' ? 'active' : ''}`}
                  onClick={() => setVisualMode('conv')}
                >
                  Hybrid Convergence
                </button>
              </div>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
              {activeTheory.tex.map((t, i) => (
                <div key={i} className="research-math-box">
                  <MathFormula display tex={t} />
                </div>
              ))}
            </div>

            <p style={{ margin: 0, fontSize: '0.9rem', color: '#52576A' }}>{activeTheory.note}</p>

            <div style={{ borderTop: '1px solid #E4E6EF', paddingTop: '1rem' }}>
              {visualMode === 'tiny' ? (
                <div>
                  <RouteMap2D
                    theme="light"
                    instance={tinyInst}
                    routes={tinyAs.result.best_solution?.routes.map((r) => r.stops) ?? []}
                    pheromoneEdges={tinyAs.result.final_pheromone_top_edges}
                    height={270}
                    title="tiny-6 Best Validated AS Route"
                  />
                  <p className="font-mono" style={{ fontSize: '0.82rem', color: '#52576A', marginTop: '0.5rem', marginBottom: 0 }}>
                    AS teaching trace cost = {tinyAs.result.best_solution?.cost} · Exact DP / HiGHS MILP = 59 · Greedy NFN = 77
                  </p>
                </div>
              ) : (
                <div>
                  <ConvergenceChart
                    theme="light"
                    series={[
                      { label: 'City-18 Hybrid ACO', color: '#466D87', history: cityHybrid.result.history },
                      { label: 'E-n13-k4 Hybrid ACO', color: '#65A30D', history: en13Hybrid.result.history },
                    ]}
                    title="Bundled Trace Convergence Curves"
                    height={240}
                  />
                  <p className="font-mono" style={{ fontSize: '0.82rem', color: '#52576A', marginTop: '0.5rem', marginBottom: 0 }}>
                    E-n13-k4 Hybrid ACO reached exact BKS {en13Hybrid.result.best_solution?.cost} (gap {en13Hybrid.result.metrics.gap_to_bks_pct?.toFixed(2)}%)
                  </p>
                </div>
              )}
            </div>
          </div>
        </section>

        {/* SECTION 2: Interactive Figures Stage + Paired Wilcoxon Statistical Matrix */}
        <section className="research-figures">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem' }}>
            <div>
                  <span className="badge badge-violet">Recorded experiments</span>
              <h2>Six views of the evidence.</h2>
            </div>

            <div className="seg-capsule seg-capsule--light" role="tablist" aria-label="Select benchmark figure">
              {BENCHMARK_FIGURES.map((fig, idx) => (
                <button
                  key={fig.file}
                  type="button"
                  role="tab"
                  aria-selected={activeFigIdx === idx}
                  className={`seg-btn ${activeFigIdx === idx ? 'active' : ''}`}
                  onClick={() => setActiveFigIdx(idx)}
                >
                  {fig.short}
                </button>
              ))}
            </div>
          </div>

          <div className="research-figure-grid">
            <div className="research-card-white" style={{ padding: '1.15rem' }}>
              <img
                src={`/figures/${activeFigure.file}`}
                alt={activeFigure.title}
                style={{ width: '100%', height: 'auto', display: 'block', borderRadius: 10, background: '#0C1421' }}
              />
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.6rem', marginTop: '0.85rem', flexWrap: 'wrap' }}>
                <div>
                  <div style={{ fontSize: '0.96rem', fontWeight: 700, color: '#000000' }}>{activeFigure.title}</div>
                  <div style={{ fontSize: '0.86rem', color: '#52576A', marginTop: '0.15rem' }}>{activeFigure.insight}</div>
                </div>
                <div style={{ display: 'flex', gap: '0.35rem' }}>
                  <button
                    type="button"
                    className="btn btn-light-outline"
                    style={{ minHeight: 34, padding: '0.15rem 0.65rem' }}
                    aria-label="Previous figure"
                    onClick={() => setActiveFigIdx((i) => (i - 1 + BENCHMARK_FIGURES.length) % BENCHMARK_FIGURES.length)}
                  >
                    <ChevronLeft size={16} />
                  </button>
                  <button
                    type="button"
                    className="btn btn-light-outline"
                    style={{ minHeight: 34, padding: '0.15rem 0.65rem' }}
                    aria-label="Next figure"
                    onClick={() => setActiveFigIdx((i) => (i + 1) % BENCHMARK_FIGURES.length)}
                  >
                    <ChevronRight size={16} />
                  </button>
                </div>
              </div>
            </div>

            {wilcoxonRows.length > 0 && (
              <div className="research-card-white" style={{ padding: '1.15rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.65rem', flexWrap: 'wrap', gap: '0.5rem' }}>
                  <h3 style={{ fontSize: '1.05rem', fontWeight: 700 }}>Paired Wilcoxon Tests (Holm-Bonferroni)</h3>
                  <div className="seg-capsule seg-capsule--light">
                    <button
                      type="button"
                      className={`seg-btn ${wilcoxonFilter === 'hybrid' ? 'active' : ''}`}
                      onClick={() => setWilcoxonFilter('hybrid')}
                    >
                      Hybrid comparisons
                    </button>
                    <button
                      type="button"
                      className={`seg-btn ${wilcoxonFilter === 'all' ? 'active' : ''}`}
                      onClick={() => setWilcoxonFilter('all')}
                    >
                      All ({wilcoxonRows.length})
                    </button>
                  </div>
                </div>
                <p style={{ color: '#52576A', fontSize: '0.84rem', lineHeight: 1.6 }}>
                  Paired two-sided Wilcoxon tests with Holm–Bonferroni adjustment across all {wilcoxonRows.length} comparisons shown by the archive. Signed rank-biserial correlation <code className="font-mono">r = (W+ − W−) / (W+ + W−)</code> uses nonzero paired cost differences; +1 means all non-tied differences favor B. Ties may still occur. Comparisons use validated incumbents and do not substitute missing results.
                </p>
                <div style={{ overflowX: 'auto', maxHeight: 370, overflowY: 'auto' }}>
                  <table style={{ width: '100%', borderCollapse: 'collapse' }} className="font-mono">
                    <thead>
                      <tr style={{ borderBottom: '1px solid #E4E6EF', textAlign: 'left' }}>
                        <th style={{ padding: '0.45rem' }}>Instance / regime</th>
                        <th style={{ padding: '0.45rem' }}>Pair</th>
                        <th align="right" style={{ padding: '0.45rem' }}>Med A→B</th>
                        <th align="right" style={{ padding: '0.45rem' }}>p_Holm</th>
                        <th align="right" style={{ padding: '0.45rem' }}>r_rb</th>
                        <th align="center" style={{ padding: '0.45rem' }}>Sig</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredWilcoxon.map((w, idx) => (
                        <tr key={idx} style={{ borderBottom: '1px solid #F0F1F7' }}>
                          <td style={{ padding: '0.42rem', fontWeight: 700 }}>{w.instance_id}<span className="research-table-meta">{w.regime} · n={w.n_paired_seeds}</span></td>
                          <td style={{ padding: '0.42rem', color: '#466D87', fontWeight: 600 }}>{w.algo_a} vs {w.algo_b}</td>
                          <td align="right" style={{ padding: '0.42rem' }}>
                            {Number(w.median_a).toFixed(1)} → {Number(w.median_b).toFixed(1)}
                          </td>
                          <td align="right" style={{ padding: '0.42rem' }}>
                            {Number(w.p_holm) < 0.0001 ? Number(w.p_holm).toExponential(1) : Number(w.p_holm).toFixed(4)}
                          </td>
                          <td align="right" style={{ padding: '0.42rem' }}>{Number(w.rank_effect_b_beats_a).toFixed(2)}</td>
                          <td align="center" style={{ padding: '0.42rem' }}>
                            <span className={w.significant_holm_0_05 ? 'badge badge-mint' : 'badge badge-violet'}>
                              {w.significant_holm_0_05 ? 'Yes' : 'No'}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        </section>

        {/* SECTION 3: Interactive Benchmark, Ablation & Stress Accordions */}
        <section className="research-card-white">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '1.15rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
              <BarChart3 size={20} color="#466D87" />
              <div>
                <h2 style={{ fontSize: '1.25rem', margin: 0 }}>Interactive Experimental Results Explorer</h2>
                <p style={{ margin: '0.15rem 0 0', fontSize: '0.86rem', color: '#52576A' }}>
                  Expand any benchmark instance or ablation family below.
                </p>
              </div>
            </div>

            <div style={{ display: 'flex', gap: '0.55rem', flexWrap: 'wrap', alignItems: 'center' }}>
              <div className="seg-capsule seg-capsule--light">
                {(
                  [
                    ['fixed_iterations', 'Fixed Iterations'],
                    ['equal_wall_clock', 'Equal Wall-Clock'],
                    ['ablations', 'Ablations'],
                    ['stress', 'Stress Suite'],
                  ] as const
                ).map(([id, label]) => (
                  <button
                    key={id}
                    type="button"
                    className={`seg-btn ${regimeTab === id ? 'active' : ''}`}
                    onClick={() => setRegimeTab(id)}
                  >
                    {label}
                  </button>
                ))}
              </div>

              {(regimeTab === 'fixed_iterations' || regimeTab === 'equal_wall_clock') && (
                <input
                  type="search"
                  className="field-input font-mono"
                  placeholder="Filter (e.g. A-n32)..."
                  aria-label="Filter benchmark instance"
                  value={instanceQuery}
                  onChange={(e) => setInstanceQuery(e.target.value)}
                  style={{ width: 210, minHeight: 34, background: '#F5F6FA', color: '#000000', borderColor: '#DCDFE9' }}
                />
              )}
            </div>
          </div>

          {regimeTab === 'equal_wall_clock' && (
            <p style={{ padding: '1rem', borderLeft: '3px solid #466D87', background: '#EFF3F6', borderRadius: 10, fontSize: '0.92rem', lineHeight: 1.65, color: '#333645' }}>
              <strong style={{ color: '#000000' }}>Current archive, equal-time regime.</strong> {hybridValidIncumbents}/{hybridBudgetRuns} Hybrid records report a validated incumbent. This table uses the same generated summary as the figures and statistics above. Historical cancelled-incumbent reanalysis is preserved in the independent audit; its old costs are not substituted for current runs. A deadline is a budget outcome, not an infeasibility proof.
            </p>
          )}
          {(regimeTab === 'fixed_iterations' || regimeTab === 'equal_wall_clock') && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
              {groupedInstances.map(([iid, rows]) => {
                const isOpen = !!expandedKeys[iid];
                const hybRow = rows.find((r) => r.algorithm === 'hybrid_aco');
                const bks = rows.find((r) => r.bks_cost != null)?.bks_cost;
                return (
                  <div key={iid} className="accordion-row">
                    <button
                      type="button"
                      onClick={() => toggleExpand(iid)}
                      aria-expanded={isOpen}
                      style={{
                        width: '100%',
                        padding: '0.9rem 1.1rem',
                        background: 'transparent',
                        border: 'none',
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        flexWrap: 'wrap',
                        gap: '0.6rem',
                        cursor: 'pointer',
                        textAlign: 'left',
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
                        <span style={{ fontFamily: 'var(--font-display)', fontSize: '1.08rem', fontWeight: 700, color: '#000000' }}>
                          {iid}
                        </span>
                        <span className="font-mono" style={{ fontSize: '0.84rem', color: '#52576A' }}>
                          {bks != null ? `BKS ${bks}` : 'Synthetic / Probe'} · {rows.length} solver configs
                        </span>
                      </div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                        {hybRow && (
                          <span className="badge badge-mint font-mono">
                            Hybrid: {hybRow.median_cost != null ? Number(hybRow.median_cost).toFixed(1) : 'no_feasible'}
                            {hybRow.median_gap_pct != null ? ` (${Number(hybRow.median_gap_pct).toFixed(2)}% gap)` : ''}
                          </span>
                        )}
                        {isOpen ? <ChevronUp size={16} color="#000000" /> : <ChevronDown size={16} color="#52576A" />}
                      </div>
                    </button>

                    {isOpen && (
                      <div style={{ padding: '0 1.1rem 1rem', overflowX: 'auto' }}>
                        <table style={{ width: '100%', borderCollapse: 'collapse' }} className="font-mono">
                          <thead>
                            <tr style={{ borderBottom: '1px solid #E4E6EF', color: '#52576A' }}>
                              <th align="left" style={{ padding: '0.45rem' }}>Regime / Tag</th>
                              <th align="left" style={{ padding: '0.45rem' }}>Algorithm</th>
                              <th align="right" style={{ padding: '0.45rem' }}>Seeds</th>
                              <th align="right" style={{ padding: '0.45rem' }}>Median</th>
                              <th align="right" style={{ padding: '0.45rem' }}>IQR</th>
                              <th align="right" style={{ padding: '0.45rem' }}>Gap %</th>
                              <th align="right" style={{ padding: '0.45rem' }}>Valid incumbent</th>
                              <th align="right" style={{ padding: '0.45rem' }}>Time (ms)</th>
                            </tr>
                          </thead>
                          <tbody>
                            {rows.map((r, i) => (
                              <tr key={i} style={{ borderBottom: '1px solid #F0F1F7' }}>
                                <td style={{ padding: '0.4rem', color: '#52576A' }}>{r.tag ?? r.regime}<span className="research-table-meta">{Object.entries(r.termination_counts ?? {}).map(([status, n]) => `${n} ${status}`).join(' · ')}</span></td>
                                <td style={{ padding: '0.4rem', color: r.algorithm === 'hybrid_aco' ? '#466D87' : '#000000', fontWeight: 700 }}>{r.algorithm}</td>
                                <td align="right" style={{ padding: '0.4rem' }}>{r.n_seeds ?? 1}</td>
                                <td align="right" style={{ padding: '0.4rem', fontWeight: 700 }}>
                                  {r.median_cost != null ? Number(r.median_cost).toFixed(1) : r.cost != null ? Number(r.cost).toFixed(1) : '—'}
                                </td>
                                <td align="right" style={{ padding: '0.4rem' }}>{r.iqr_cost != null ? Number(r.iqr_cost).toFixed(1) : '—'}</td>
                                <td align="right" style={{ padding: '0.4rem' }}>
                                  {r.median_gap_pct != null ? `${Number(r.median_gap_pct).toFixed(2)}%` : '—'}
                                </td>
                                <td align="right" style={{ padding: '0.4rem' }}>
                                  {r.feasible_rate != null ? `${(Number(r.feasible_rate) * 100).toFixed(0)}%` : r.feasible ? '100%' : '0%'}
                                </td>
                                <td align="right" style={{ padding: '0.4rem', color: '#52576A' }}>
                                  {r.median_elapsed_ms != null ? Number(r.median_elapsed_ms).toFixed(1) : '—'}
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}

          {regimeTab === 'ablations' && (
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse' }} className="font-mono">
                <thead>
                  <tr style={{ borderBottom: '1px solid #E4E6EF', color: '#52576A' }}>
                    <th align="left" style={{ padding: '0.45rem' }}>Instance</th>
                    <th align="left" style={{ padding: '0.45rem' }}>Regime</th>
                    <th align="left" style={{ padding: '0.45rem' }}>Variant Tag</th>
                    <th align="right" style={{ padding: '0.45rem' }}>Median Cost</th>
                    <th align="right" style={{ padding: '0.45rem' }}>IQR</th>
                    <th align="right" style={{ padding: '0.45rem' }}>Gap %</th>
                    <th align="right" style={{ padding: '0.45rem' }}>Median ms</th>
                  </tr>
                </thead>
                <tbody>
                  {ablationRows.map((r, i) => (
                    <tr key={i} style={{ borderBottom: '1px solid #F0F1F7' }}>
                      <td style={{ padding: '0.42rem' }}>{r.instance_id}</td>
                      <td style={{ padding: '0.42rem', color: '#52576A' }}>{r.regime}</td>
                      <td style={{ padding: '0.42rem', color: '#466D87', fontWeight: 700 }}>{r.tag}</td>
                      <td align="right" style={{ padding: '0.42rem', fontWeight: 700 }}>{r.median_cost != null ? Number(r.median_cost).toFixed(1) : '—'}</td>
                      <td align="right" style={{ padding: '0.42rem' }}>{r.iqr_cost != null ? Number(r.iqr_cost).toFixed(1) : '—'}</td>
                      <td align="right" style={{ padding: '0.42rem' }}>{r.median_gap_pct != null ? `${Number(r.median_gap_pct).toFixed(2)}%` : '—'}</td>
                      <td align="right" style={{ padding: '0.42rem' }}>{r.median_elapsed_ms != null ? Number(r.median_elapsed_ms).toFixed(1) : '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {regimeTab === 'stress' && (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(260px, 1fr))', gap: '0.65rem' }}>
              {stressRows.map((s, idx) => (
                <div key={idx} className="accordion-row" style={{ padding: '0.85rem 1rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.5rem' }}>
                  <div>
                    <div className="font-mono" style={{ fontSize: '0.86rem', fontWeight: 700, color: '#000000' }}>{s.instance_id}</div>
                    <div className="font-mono" style={{ fontSize: '0.82rem', color: '#466D87' }}>{s.algorithm}</div>
                  </div>
                  <span className={`badge ${s.status === 'feasible' ? 'badge-mint' : s.status === 'proven_infeasible' ? 'badge-amber' : 'badge-danger'}`}>
                    <CheckCircle2 size={11} /> {s.status}
                  </span>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}

