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
    note: 'Volume bound ceil(sum(q_i)/Q) is necessary under unrestricted fleets, never sufficient when fixed-K bin packing traps prevent pairing remaining heavy demands.',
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
    title: 'Canonical AS vs. Canonical ACS',
    subtitle: 'Strict mathematical separation avoiding silent hybrid mixing (ADR-004).',
    tex: [
      String.raw`\text{AS: }\;\tau_{ij} \leftarrow (1-\rho)\tau_{ij} + \sum_{a \in \mathcal{F}} \frac{C}{L_a}\mathbf{1}_{\{\{i,j\}\in E_a\}}`,
      String.raw`\text{ACS: }\;\tau_{ij} \leftarrow (1-\xi)\tau_{ij} + \xi\tau_0\;\text{(local)}, \quad \tau_{ij} \leftarrow (1-\rho)\tau_{ij} + \frac{\rho}{L_{\text{best}}}\;\text{(global)}`,
    ],
    note: 'ACS enforces alpha = 1 with pseudo-random greedy exploration parameter q_0, local xi diversity decay, and best-tour global reinforcement.',
  },
  {
    num: '04 / 04',
    title: 'Exact-Delta Local Search & Oracles',
    subtitle: 'Intra-route 2-opt, cross-route relocate/swap, and HiGHS MILP ground truth.',
    tex: [
      String.raw`\Delta_{\text{2-opt}} = c_{ac} + c_{bd} - c_{ab} - c_{cd} < 0, \qquad \text{load}(r_2) + q_u \le Q`,
    ],
    note: 'Tiny instances (n <= 12) verify global optimality via Held-Karp subset DP cross-checked against SciPy HiGHS 3-index MILP.',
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
    insight: 'Across 8 BKS-comparable fixed-iteration instances, Hybrid ACO reaches 0.00% median gap up to B-n31-k5 and 0.13% on A-n32-k5.',
  },
  {
    file: 'fig3_pareto_time_quality.svg',
    short: 'Fig 3 · Pareto',
    title: 'Fig 3 · Runtime–Quality Pareto Frontier',
    insight: 'Separates constructive sub-second feasibility (NFN/CW/AS/ACS) from deep refinement under larger budgets.',
  },
  {
    file: 'fig4_ablations.svg',
    short: 'Fig 4 · Ablations',
    title: 'Fig 4 · Ablation Study (Random vs Heuristic vs Memory vs Hybrid LS)',
    insight: 'On A-n32-k5, uniform sampling sits at 108.99% gap vs 28.64% heuristic-only vs 11.86% AS vs 0.13% full Hybrid LS.',
  },
  {
    file: 'fig5_sensitivity_heatmap.svg',
    short: 'Fig 5 · Sensitivity',
    title: 'Fig 5 · Hyperparameter Sensitivity Heatmaps (alpha, beta, rho, q0)',
    insight: 'Hyperparameters were tuned strictly on a held-out calibration subset before freezing defaults for evaluation.',
  },
  {
    file: 'fig6_scaling_and_stress.svg',
    short: 'Fig 6 · Scaling',
    title: 'Fig 6 · Scaling Probe & Equal Wall-Clock Tradeoffs',
    insight: 'Honest H2 disclosure: under tight 1.8 s deadlines at n >= 100, full LS times out before Iter 1 while AS/ACS stay 100% feasible.',
  },
];

export function ResearchPage() {
  const [summary, setSummary] = useState<Record<string, any>>(BUNDLED_BENCHMARK_SUMMARY);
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
  const activeTheory = THEORY_MODULES[activeTheoryIdx] ?? THEORY_MODULES[0];
  const activeFigure = BENCHMARK_FIGURES[activeFigIdx] ?? BENCHMARK_FIGURES[0];

  const toggleExpand = (key: string) => {
    setExpandedKeys((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  return (
    <div style={{ maxWidth: '1480px', margin: '0 auto', padding: '1.6rem 1.25rem 3.75rem', display: 'flex', flexDirection: 'column', gap: '2rem' }}>
      {/* Hero Header */}
      <header className="panel" style={{ padding: '1.6rem', display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1.1rem', alignItems: 'center' }}>
        <div>
          <span className="badge badge-blue">Scientific Theory &amp; Experimental Evidence</span>
          <h1 style={{ fontSize: 'clamp(1.75rem, 3.2vw, 2.5rem)', marginTop: '0.45rem' }}>
            Formulation, Algorithms &amp; Reproducible CVRPLIB Benchmarks
          </h1>
          <p style={{ color: 'var(--ivory-muted)', maxWidth: '72ch', margin: '0.4rem 0 0' }}>
            Every metric below originates from executed <code className="font-mono">solver/</code> runs validated against exact TSPLIB distances and independent feasibility checks.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '0.55rem', alignItems: 'center', flexWrap: 'wrap' }}>
          <Link to="/lab" className="btn btn-primary" style={{ textDecoration: 'none' }}>
            <FlaskConical size={15} /> Test in Lab
          </Link>
          <Link to="/present?chapter=14" className="btn btn-blue" style={{ textDecoration: 'none' }}>
            <MonitorPlay size={15} /> Evidence Deck (Ch 14–17)
          </Link>
          <Link to="/docs" className="btn btn-ghost" style={{ textDecoration: 'none' }}>
            <FileText size={15} /> Docs
          </Link>
        </div>
      </header>

      {/* Run Provenance KPI Bar */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(175px, 1fr))', gap: '0.75rem' }}>
        {[
          ['Total Validated Runs', String((counts.standard_runs ?? 671) + (counts.sensitivity_ablation_runs ?? 1450) + (counts.stress_runs ?? 295) + (counts.smoke_runs ?? 67)), 'var(--mint)'],
          ['Standard Suite', String(counts.standard_runs ?? 671), 'var(--blue)'],
          ['Ablations & Sensitivity', String(counts.sensitivity_ablation_runs ?? 1450), 'var(--amber)'],
          ['Stress & Smoke Traps', String((counts.stress_runs ?? 295) + (counts.smoke_runs ?? 67)), 'var(--ivory)'],
          ['Wilcoxon Tests (Sig)', `${wilcoxonRows.filter((w) => w.algo_b === 'hybrid_aco' && w.significant_holm_0_05).length} / ${wilcoxonRows.filter((w) => w.algo_b === 'hybrid_aco').length || 9}`, 'var(--mint)'],
        ].map(([label, val, col]) => (
          <div key={label} className="wireframe-card" style={{ padding: '0.8rem 1rem' }}>
            <div className="font-mono" style={{ fontSize: '0.68rem', color: 'var(--ivory-muted)', textTransform: 'uppercase' }}>
              {label}
            </div>
            <div className="font-mono" style={{ fontSize: '1.45rem', fontWeight: 700, color: col, marginTop: '0.2rem' }}>
              {val}
            </div>
          </div>
        ))}
      </div>

      {/* SECTION 1: Asymmetric Theory Index + Live Visual Proof (tubaozkan.com /point-of-view inspiration!) */}
      <section className="split-editorial">
        <aside style={{ display: 'flex', flexDirection: 'column', gap: '0.55rem' }}>
          <div className="font-mono" style={{ fontSize: '0.72rem', color: 'var(--ivory-muted)', letterSpacing: '0.06em' }}>
            THEORY INDEX · {activeTheory.num}
          </div>
          {THEORY_MODULES.map((mod, idx) => {
            const isActive = idx === activeTheoryIdx;
            return (
              <button
                key={mod.num}
                type="button"
                onClick={() => setActiveTheoryIdx(idx)}
                style={{
                  textAlign: 'left',
                  padding: '0.85rem 1rem',
                  borderRadius: 6,
                  cursor: 'pointer',
                  background: isActive ? 'rgba(20, 36, 68, 0.72)' : 'transparent',
                  border: isActive ? '1px solid rgba(56, 232, 176, 0.5)' : '1px solid rgba(148, 179, 255, 0.12)',
                  opacity: isActive ? 1 : 0.45,
                  transition: 'all 180ms ease',
                }}
              >
                <div className="font-mono" style={{ fontSize: '0.67rem', color: isActive ? 'var(--mint)' : 'var(--blue)' }}>
                  {mod.num}
                </div>
                <div style={{ fontFamily: 'var(--font-display)', fontSize: '1.05rem', fontWeight: 700, color: 'var(--ivory)', marginTop: '0.15rem' }}>
                  {mod.title}
                </div>
                {isActive && (
                  <p style={{ margin: '0.32rem 0 0', fontSize: '0.8rem', color: 'var(--ivory-muted)' }}>
                    {mod.subtitle}
                  </p>
                )}
              </button>
            );
          })}
        </aside>

        <div className="panel" style={{ padding: '1.4rem', display: 'flex', flexDirection: 'column', gap: '1.1rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.6rem' }}>
            <h2 style={{ fontSize: '1.2rem', color: 'var(--mint)' }}>{activeTheory.title}</h2>
            <div className="seg-capsule">
              <button
                type="button"
                className={`seg-btn ${visualMode === 'tiny' ? 'active-mint' : ''}`}
                onClick={() => setVisualMode('tiny')}
              >
                Worked tiny-6 Map
              </button>
              <button
                type="button"
                className={`seg-btn ${visualMode === 'conv' ? 'active-mint' : ''}`}
                onClick={() => setVisualMode('conv')}
              >
                Hybrid Convergence
              </button>
            </div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.55rem' }}>
            {activeTheory.tex.map((t, i) => (
              <div key={i} className="panel-solid" style={{ padding: '0.55rem 0.85rem', overflowX: 'auto' }}>
                <MathFormula display tex={t} />
              </div>
            ))}
          </div>

          <p style={{ margin: 0, fontSize: '0.86rem', color: 'var(--ivory-muted)' }}>{activeTheory.note}</p>

          <div style={{ borderTop: '1px solid rgba(148,179,255,0.14)', paddingTop: '0.9rem' }}>
            {visualMode === 'tiny' ? (
              <div>
                <RouteMap2D
                  instance={tinyInst}
                  routes={tinyAs.result.best_solution?.routes.map((r) => r.stops) ?? []}
                  pheromoneEdges={tinyAs.result.final_pheromone_top_edges}
                  height={270}
                  title="tiny-6 Best Validated AS Route"
                />
                <p className="font-mono" style={{ fontSize: '0.76rem', color: 'var(--ivory-muted)', marginTop: '0.45rem', marginBottom: 0 }}>
                  AS teaching trace cost = {tinyAs.result.best_solution?.cost} · Exact DP / HiGHS MILP = 59 · Greedy NFN = 77
                </p>
              </div>
            ) : (
              <div>
                <ConvergenceChart
                  series={[
                    { label: 'City-18 Hybrid ACO', color: '#38E8B0', history: cityHybrid.result.history },
                    { label: 'E-n13-k4 Hybrid ACO', color: '#5CB8FF', history: en13Hybrid.result.history },
                  ]}
                  title="Bundled Trace Convergence Curves"
                  height={240}
                />
                <p className="font-mono" style={{ fontSize: '0.76rem', color: 'var(--ivory-muted)', marginTop: '0.45rem', marginBottom: 0 }}>
                  E-n13-k4 Hybrid ACO reached exact BKS {en13Hybrid.result.best_solution?.cost} (gap {en13Hybrid.result.metrics.gap_to_bks_pct?.toFixed(2)}%)
                </p>
              </div>
            )}
          </div>
        </div>
      </section>

      {/* SECTION 2: Interactive Figures Stage + Paired Wilcoxon Statistical Matrix (tubaozkan.com /featured style!) */}
      <section className="panel" style={{ padding: '1.5rem', display: 'flex', flexDirection: 'column', gap: '1.35rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem' }}>
          <div>
            <span className="badge badge-mint">Artifact-Bound Plots &amp; Significance Inference</span>
            <h2 style={{ fontSize: '1.3rem', marginTop: '0.35rem' }}>Generated Scientific Figures (1 / 6 – 6 / 6)</h2>
          </div>

          <div className="seg-capsule" role="tablist" aria-label="Select benchmark figure">
            {BENCHMARK_FIGURES.map((fig, idx) => (
              <button
                key={fig.file}
                type="button"
                role="tab"
                aria-selected={activeFigIdx === idx}
                className={`seg-btn ${activeFigIdx === idx ? 'active-mint' : ''}`}
                onClick={() => setActiveFigIdx(idx)}
              >
                {fig.short}
              </button>
            ))}
          </div>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(310px, 1fr))', gap: '1.25rem', alignItems: 'start' }}>
          {/* Active Large SVG Stage */}
          <div className="panel-solid" style={{ padding: '1rem' }}>
            <img
              src={`/figures/${activeFigure.file}`}
              alt={activeFigure.title}
              style={{ width: '100%', height: 'auto', display: 'block', borderRadius: 6 }}
            />
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.6rem', marginTop: '0.75rem', flexWrap: 'wrap' }}>
              <div>
                <div style={{ fontSize: '0.92rem', fontWeight: 600, color: 'var(--ivory)' }}>{activeFigure.title}</div>
                <div style={{ fontSize: '0.79rem', color: 'var(--ivory-muted)', marginTop: '0.15rem' }}>{activeFigure.insight}</div>
              </div>
              <div style={{ display: 'flex', gap: '0.35rem' }}>
                <button
                  type="button"
                  className="btn"
                  style={{ minHeight: 30, padding: '0.15rem 0.5rem' }}
                  aria-label="Previous figure"
                  onClick={() => setActiveFigIdx((i) => (i - 1 + BENCHMARK_FIGURES.length) % BENCHMARK_FIGURES.length)}
                >
                  <ChevronLeft size={15} />
                </button>
                <button
                  type="button"
                  className="btn"
                  style={{ minHeight: 30, padding: '0.15rem 0.5rem' }}
                  aria-label="Next figure"
                  onClick={() => setActiveFigIdx((i) => (i + 1) % BENCHMARK_FIGURES.length)}
                >
                  <ChevronRight size={15} />
                </button>
              </div>
            </div>
          </div>

          {/* Wilcoxon Signed-Rank Table */}
          {wilcoxonRows.length > 0 && (
            <div className="panel-solid" style={{ padding: '1rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.65rem', flexWrap: 'wrap', gap: '0.5rem' }}>
                <h3 style={{ fontSize: '1.02rem' }}>Paired Wilcoxon Tests (Holm-Bonferroni)</h3>
                <div className="seg-capsule">
                  <button
                    type="button"
                    className={`seg-btn ${wilcoxonFilter === 'hybrid' ? 'active-mint' : ''}`}
                    onClick={() => setWilcoxonFilter('hybrid')}
                  >
                    Hybrid vs ACS
                  </button>
                  <button
                    type="button"
                    className={`seg-btn ${wilcoxonFilter === 'all' ? 'active-mint' : ''}`}
                    onClick={() => setWilcoxonFilter('all')}
                  >
                    All ({wilcoxonRows.length})
                  </button>
                </div>
              </div>
              <div style={{ overflowX: 'auto', maxHeight: 370, overflowY: 'auto' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.78rem' }} className="font-mono">
                  <thead>
                    <tr style={{ borderBottom: '1px solid var(--border-subtle)', textAlign: 'left', color: 'var(--ivory-muted)' }}>
                      <th style={{ padding: '0.45rem' }}>Instance</th>
                      <th style={{ padding: '0.45rem' }}>Pair</th>
                      <th align="right" style={{ padding: '0.45rem' }}>Med A→B</th>
                      <th align="right" style={{ padding: '0.45rem' }}>p_Holm</th>
                      <th align="right" style={{ padding: '0.45rem' }}>Effect</th>
                      <th align="center" style={{ padding: '0.45rem' }}>Sig</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredWilcoxon.map((w, idx) => (
                      <tr key={idx} style={{ borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
                        <td style={{ padding: '0.42rem', fontWeight: 600 }}>{w.instance_id}</td>
                        <td style={{ padding: '0.42rem', color: 'var(--blue)' }}>{w.algo_a} vs {w.algo_b}</td>
                        <td align="right" style={{ padding: '0.42rem' }}>
                          {Number(w.median_a).toFixed(1)} → {Number(w.median_b).toFixed(1)}
                        </td>
                        <td align="right" style={{ padding: '0.42rem' }}>
                          {Number(w.p_holm) < 0.0001 ? Number(w.p_holm).toExponential(1) : Number(w.p_holm).toFixed(4)}
                        </td>
                        <td align="right" style={{ padding: '0.42rem' }}>{Number(w.rank_effect_b_beats_a).toFixed(2)}</td>
                        <td align="center" style={{ padding: '0.42rem' }}>
                          <span className={w.significant_holm_0_05 ? 'badge badge-mint' : 'badge badge-blue'}>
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

      {/* SECTION 3: Interactive Benchmark, Ablation & Stress Accordions (tubaozkan.com /experience pattern!) */}
      <section className="panel" style={{ padding: '1.5rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '1rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.55rem' }}>
            <BarChart3 size={19} color="#38E8B0" />
            <div>
              <h2 style={{ fontSize: '1.25rem' }}>Interactive Experimental Results Explorer</h2>
              <p style={{ margin: '0.15rem 0 0', fontSize: '0.8rem', color: 'var(--ivory-muted)' }}>
                Expand any benchmark instance or ablation family below (zero dense vertical walls).
              </p>
            </div>
          </div>

          <div style={{ display: 'flex', gap: '0.55rem', flexWrap: 'wrap', alignItems: 'center' }}>
            <div className="seg-capsule">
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
                  className={`seg-btn ${regimeTab === id ? 'active-mint' : ''}`}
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
                placeholder="Filter instance (e.g. A-n32)..."
                aria-label="Filter benchmark instance"
                value={instanceQuery}
                onChange={(e) => setInstanceQuery(e.target.value)}
                style={{ width: 210, minHeight: 32 }}
              />
            )}
          </div>
        </div>

        {(regimeTab === 'fixed_iterations' || regimeTab === 'equal_wall_clock') && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.55rem' }}>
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
                      padding: '0.85rem 1.05rem',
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
                      <span style={{ fontFamily: 'var(--font-display)', fontSize: '1.05rem', fontWeight: 700, color: 'var(--ivory)' }}>
                        {iid}
                      </span>
                      <span className="font-mono" style={{ fontSize: '0.76rem', color: 'var(--ivory-muted)' }}>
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
                      {isOpen ? <ChevronUp size={16} color="#A9B5C2" /> : <ChevronDown size={16} color="#A9B5C2" />}
                    </div>
                  </button>

                  {isOpen && (
                    <div style={{ padding: '0 1.05rem 0.9rem', overflowX: 'auto' }}>
                      <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.79rem' }} className="font-mono">
                        <thead>
                          <tr style={{ borderBottom: '1px solid var(--border-subtle)', color: 'var(--ivory-muted)' }}>
                            <th align="left" style={{ padding: '0.4rem' }}>Regime / Tag</th>
                            <th align="left" style={{ padding: '0.4rem' }}>Algorithm</th>
                            <th align="right" style={{ padding: '0.4rem' }}>Seeds</th>
                            <th align="right" style={{ padding: '0.4rem' }}>Median</th>
                            <th align="right" style={{ padding: '0.4rem' }}>IQR</th>
                            <th align="right" style={{ padding: '0.4rem' }}>Gap %</th>
                            <th align="right" style={{ padding: '0.4rem' }}>Feasible</th>
                            <th align="right" style={{ padding: '0.4rem' }}>Time (ms)</th>
                          </tr>
                        </thead>
                        <tbody>
                          {rows.map((r, i) => (
                            <tr key={i} style={{ borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                              <td style={{ padding: '0.38rem', color: 'var(--ivory-muted)' }}>{r.tag ?? r.regime}</td>
                              <td style={{ padding: '0.38rem', color: r.algorithm === 'hybrid_aco' ? '#38E8B0' : '#5CB8FF' }}>{r.algorithm}</td>
                              <td align="right" style={{ padding: '0.38rem' }}>{r.n_seeds ?? 1}</td>
                              <td align="right" style={{ padding: '0.38rem', color: '#EDEFE9' }}>
                                {r.median_cost != null ? Number(r.median_cost).toFixed(1) : r.cost != null ? Number(r.cost).toFixed(1) : '—'}
                              </td>
                              <td align="right" style={{ padding: '0.38rem' }}>{r.iqr_cost != null ? Number(r.iqr_cost).toFixed(1) : '—'}</td>
                              <td align="right" style={{ padding: '0.38rem' }}>
                                {r.median_gap_pct != null ? `${Number(r.median_gap_pct).toFixed(2)}%` : '—'}
                              </td>
                              <td align="right" style={{ padding: '0.38rem' }}>
                                {r.feasible_rate != null ? `${(Number(r.feasible_rate) * 100).toFixed(0)}%` : r.feasible ? '100%' : '0%'}
                              </td>
                              <td align="right" style={{ padding: '0.38rem', color: 'var(--ivory-muted)' }}>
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
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.79rem' }} className="font-mono">
              <thead>
                <tr style={{ borderBottom: '1px solid var(--border-subtle)', color: 'var(--ivory-muted)' }}>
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
                  <tr key={i} style={{ borderBottom: '1px solid rgba(237,239,233,0.06)' }}>
                    <td style={{ padding: '0.4rem' }}>{r.instance_id}</td>
                    <td style={{ padding: '0.4rem', color: 'var(--ivory-muted)' }}>{r.regime}</td>
                    <td style={{ padding: '0.4rem', color: '#FFAD5C' }}>{r.tag}</td>
                    <td align="right" style={{ padding: '0.4rem', color: '#38E8B0' }}>{r.median_cost != null ? Number(r.median_cost).toFixed(1) : '—'}</td>
                    <td align="right" style={{ padding: '0.4rem' }}>{r.iqr_cost != null ? Number(r.iqr_cost).toFixed(1) : '—'}</td>
                    <td align="right" style={{ padding: '0.4rem' }}>{r.median_gap_pct != null ? `${Number(r.median_gap_pct).toFixed(2)}%` : '—'}</td>
                    <td align="right" style={{ padding: '0.4rem' }}>{r.median_elapsed_ms != null ? Number(r.median_elapsed_ms).toFixed(1) : '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {regimeTab === 'stress' && (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(260px, 1fr))', gap: '0.65rem' }}>
            {stressRows.map((s, idx) => (
              <div key={idx} className="wireframe-card" style={{ padding: '0.7rem 0.85rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.5rem' }}>
                <div>
                  <div className="font-mono" style={{ fontSize: '0.78rem', fontWeight: 700, color: 'var(--ivory)' }}>{s.instance_id}</div>
                  <div className="font-mono" style={{ fontSize: '0.71rem', color: 'var(--blue)' }}>{s.algorithm}</div>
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
  );
}
