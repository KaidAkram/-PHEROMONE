import { useState } from 'react';
import { Link } from 'react-router-dom';
import { BookOpen, Check, Copy, FlaskConical, MonitorPlay, Terminal } from 'lucide-react';

interface DocSection {
  id: string;
  num: string;
  title: string;
  subtitle: string;
}

const DOC_SECTIONS: DocSection[] = [
  { id: 'cli', num: '01 / 04', title: 'Local Launch & CLI', subtitle: 'Run uvicorn API, Vite frontend, pytest contracts, and direct solver commands.' },
  { id: 'arch', num: '02 / 04', title: 'Solver & Validator Architecture', subtitle: 'ProcessPool isolation, exact TSPLIB distances, and zero-trust validation.' },
  { id: 'bounds', num: '03 / 04', title: 'Scope Boundaries & Honesty', subtitle: 'Static homogeneous CVRP assumptions, equal-budget limits, and ADR-003.' },
  { id: 'refs', num: '04 / 04', title: 'Primary Citations & Datasets', subtitle: 'Dorigo (1996/1997), Bullnheimer (1999), Clarke-Wright (1964), Uchoa (2017).' },
];

export function DocsPage() {
  const [activeIdx, setActiveIdx] = useState(0);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const copyText = async (id: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      window.setTimeout(() => setCopiedId((prev) => (prev === id ? null : prev)), 1800);
    } catch {
      setCopiedId(null);
    }
  };

  const launchCmds = `# 1. Start FastAPI multiprocessing solver backend
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000

# 2. Start Vite interactive 3D/2D web laboratory
cd web
npm run dev`;

  const cliCmds = `# Solve builtin tiny-6 with exact verification
python -m solver.cli solve --instance builtin:tiny-6 --algorithm hybrid_aco --seed 42

# Solve A-n32-k5 with 2-opt + relocate + swap and export trace
python -m solver.cli solve --instance builtin:A-n32-k5 --algorithm hybrid_aco \
  --ants 16 --iterations 80 --local-search 2opt_relocate_swap --seed 42 \
  --include-events --out artifacts/traces/sample_an32.json

# Run full pytest & contract verification suite (42 checks)
python -m pytest -v tests/contracts/ tests/api/ tests/solver/

# Run live Chromium Playwright E2E QA
python -u tests/web/e2e_browser_qa.py`;

  const sec = DOC_SECTIONS[activeIdx] ?? DOC_SECTIONS[0];

  return (
    <div style={{ maxWidth: '1480px', margin: '0 auto', padding: '1.75rem 1.25rem 3.75rem', display: 'flex', flexDirection: 'column', gap: '1.75rem' }}>
      {/* Header */}
      <header className="panel" style={{ padding: '1.65rem', display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem', alignItems: 'center' }}>
        <div>
          <span className="badge badge-mint"><BookOpen size={12} /> Documentation &amp; Reproduction Guide</span>
          <h1 style={{ fontSize: 'clamp(1.75rem, 3.2vw, 2.5rem)', marginTop: '0.45rem' }}>
            PHEROMONE System Architecture, CLI &amp; Citations
          </h1>
          <p style={{ color: 'var(--ivory-muted)', marginBottom: 0, maxWidth: '70ch' }}>
            Authoritative artifacts live inside <code className="font-mono">docs/</code> (<code className="font-mono">theory.md</code>, <code className="font-mono">report.md</code>, <code className="font-mono">presentation.md</code>, <code className="font-mono">ARCHITECTURE.md</code>, <code className="font-mono">AUDIT.md</code>).
          </p>
        </div>
        <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap' }}>
          <Link to="/lab" className="btn btn-primary" style={{ textDecoration: 'none' }}>
            <FlaskConical size={15} /> Open Lab
          </Link>
          <Link to="/present?chapter=1" className="btn btn-blue" style={{ textDecoration: 'none' }}>
            <MonitorPlay size={15} /> 18-Ch Deck
          </Link>
        </div>
      </header>

      {/* Split Editorial Concept Workbench (tubaozkan.com /point-of-view inspiration!) */}
      <div className="split-editorial">
        {/* Left Dimmed-to-Lit Progressive Index */}
        <aside style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
          <div className="font-mono" style={{ fontSize: '0.72rem', color: 'var(--ivory-muted)', letterSpacing: '0.06em' }}>
            DOCUMENTATION MODULES · {sec.num}
          </div>
          {DOC_SECTIONS.map((item, idx) => {
            const isActive = idx === activeIdx;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setActiveIdx(idx)}
                style={{
                  textAlign: 'left',
                  padding: '0.9rem 1rem',
                  borderRadius: 6,
                  cursor: 'pointer',
                  background: isActive ? 'rgba(20, 36, 68, 0.72)' : 'transparent',
                  border: isActive ? '1px solid rgba(56, 232, 176, 0.5)' : '1px solid rgba(148, 179, 255, 0.12)',
                  opacity: isActive ? 1 : 0.48,
                  transition: 'all 200ms var(--ease-out-expo)',
                }}
              >
                <div className="font-mono" style={{ fontSize: '0.68rem', color: isActive ? 'var(--mint)' : 'var(--blue)' }}>
                  {item.num}
                </div>
                <div style={{ fontFamily: 'var(--font-display)', fontSize: '1.08rem', fontWeight: 700, color: 'var(--ivory)', marginTop: '0.15rem' }}>
                  {item.title}
                </div>
                {isActive && (
                  <p style={{ margin: '0.35rem 0 0', fontSize: '0.82rem', color: 'var(--ivory-muted)', lineHeight: 1.45 }}>
                    {item.subtitle}
                  </p>
                )}
              </button>
            );
          })}
        </aside>

        {/* Right Detail Panel */}
        <section className="panel" style={{ padding: '1.5rem', minHeight: 380 }}>
          {sec.id === 'cli' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1.1rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem' }}>
                <h2 style={{ fontSize: '1.25rem', display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
                  <Terminal size={18} color="#38E8B0" /> Local Full-Stack Launch Commands
                </h2>
                <button
                  type="button"
                  className={`btn ${copiedId === 'launch' ? 'btn-primary' : 'btn-ghost'}`}
                  style={{ minHeight: 30, padding: '0.2rem 0.65rem', fontSize: '0.74rem' }}
                  onClick={() => copyText('launch', launchCmds)}
                >
                  {copiedId === 'launch' ? <Check size={13} /> : <Copy size={13} />}
                  {copiedId === 'launch' ? 'Copied' : 'Copy Launch'}
                </button>
              </div>
              <pre className="panel-solid font-mono" style={{ padding: '0.9rem', overflowX: 'auto', fontSize: '0.79rem', margin: 0, color: '#EDEFE9' }}>
                {launchCmds}
              </pre>

              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem', marginTop: '0.25rem' }}>
                <h3 style={{ fontSize: '1.05rem', color: 'var(--blue)' }}>Direct Solver CLI &amp; Test Suite</h3>
                <button
                  type="button"
                  className={`btn ${copiedId === 'cli' ? 'btn-primary' : 'btn-ghost'}`}
                  style={{ minHeight: 30, padding: '0.2rem 0.65rem', fontSize: '0.74rem' }}
                  onClick={() => copyText('cli', cliCmds)}
                >
                  {copiedId === 'cli' ? <Check size={13} /> : <Copy size={13} />}
                  {copiedId === 'cli' ? 'Copied' : 'Copy CLI'}
                </button>
              </div>
              <pre className="panel-solid font-mono" style={{ padding: '0.9rem', overflowX: 'auto', fontSize: '0.79rem', margin: 0, color: '#EDEFE9' }}>
                {cliCmds}
              </pre>
            </div>
          )}

          {sec.id === 'arch' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              <h2 style={{ fontSize: '1.25rem', color: 'var(--mint)' }}>Modular System Guarantees</h2>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(230px, 1fr))', gap: '0.85rem' }}>
                {[
                  ['solver/distances.py', 'TSPLIB EUC_2D floor(hypot+0.5) & EXPLICIT symmetry guard (ADR-005).'],
                  ['solver/validator.py', 'Solver-independent check of coverage, depot closure, capacity Q, K cap & exact distance.'],
                  ['solver/aco.py', 'Strict mathematical separation of AS (multi-ant) vs canonical ACS (alpha=1, q0, xi, best-only).'],
                  ['solver/exact.py', 'Subset-DP cross-checked independently against SciPy HiGHS 3-index MILP (ADR-001).'],
                  ['api/worker.py', 'Bounded ProcessPoolExecutor keeping FastAPI async event loops responsive + 25ms cancel polling.'],
                  ['web/src/engine/replayMachine.ts', 'Schema v1.0 deterministic event replayer powering offline trace parity.'],
                ].map(([mod, desc]) => (
                  <div key={mod} className="wireframe-card" style={{ padding: '0.85rem' }}>
                    <div className="font-mono" style={{ fontSize: '0.78rem', color: 'var(--blue)', fontWeight: 700 }}>{mod}</div>
                    <p style={{ margin: '0.35rem 0 0', fontSize: '0.8rem', color: 'var(--ivory-muted)' }}>{desc}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {sec.id === 'bounds' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.9rem' }}>
              <h2 style={{ fontSize: '1.25rem', color: 'var(--amber)' }}>Explicit Scope Boundaries &amp; Host Documentation</h2>
              <ul style={{ margin: 0, paddingLeft: '1.2rem', color: 'var(--ivory-muted)', fontSize: '0.88rem', lineHeight: 1.75 }}>
                <li><strong style={{ color: 'var(--ivory)' }}>Static Homogeneous CVRP Only:</strong> No time windows (VRPTW), asymmetric one-way street penalties, or stochastic dynamic arrivals.</li>
                <li><strong style={{ color: 'var(--ivory)' }}>No Metaheuristic Optimality Certificate:</strong> Proven optimality applies strictly to small DP / HiGHS fixtures (<code className="font-mono">n ≤ 12–14</code>).</li>
                <li><strong style={{ color: 'var(--ivory)' }}>Equal-Time Compute Tradeoff (H2):</strong> Full 16-ant <code className="font-mono">2opt_relocate_swap</code> yields 0.13% BKS gap on A-n32-k5, but times out before Iteration 1 at strict 1.8 s deadlines for <code className="font-mono">n ≥ 100</code> while raw AS/ACS stay 100% feasible.</li>
                <li><strong style={{ color: 'var(--ivory)' }}>Blender Absence (ADR-003):</strong> Procedural <code className="font-mono">studio/*.py</code> scripts passed dry-run validation (<code className="font-mono">UNEXECUTED_BLENDER_MISSING</code>); raster posters in <code className="font-mono">studio/renders/webgl/</code> are documented Playwright Chromium WebGL captures.</li>
              </ul>
            </div>
          )}

          {sec.id === 'refs' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.9rem' }}>
              <h2 style={{ fontSize: '1.25rem', color: 'var(--ivory)' }}>Verified Primary References</h2>
              <ul style={{ margin: 0, paddingLeft: '1.2rem', color: 'var(--ivory-muted)', fontSize: '0.88rem', lineHeight: 1.75 }}>
                <li>Dorigo, M., Maniezzo, V., &amp; Colorni, A. (1996). Ant system: optimization by a colony of cooperating agents. <em>IEEE Trans. SMC-B</em>, 26(1), 29–41.</li>
                <li>Dorigo, M., &amp; Gambardella, L. M. (1997). Ant colony system: a cooperative learning approach to the TSP. <em>IEEE Trans. Evol. Comput.</em>, 1(1), 53–66.</li>
                <li>Bullnheimer, B., Hartl, R. F., &amp; Strauss, C. (1999). An improved ant system algorithm for the VRP. <em>Annals of Operations Research</em>, 89, 319–328.</li>
                <li>Clarke, G., &amp; Wright, J. W. (1964). Scheduling of vehicles from a central depot to a number of delivery points. <em>Operations Research</em>, 12(4), 568–581.</li>
                <li>Uchoa, E. et al. (2017). New benchmark instances for the Capacitated Vehicle Routing Problem. <em>EJOR</em>, 257(3), 845–858.</li>
                <li>CVRPLIB / PyVRP VRPLIB (MIT) &amp; vidalt/HGS-CVRP (MIT) archives, SHA-256 verified in <code className="font-mono">data/manifest.json</code>.</li>
              </ul>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
