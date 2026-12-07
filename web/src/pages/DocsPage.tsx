import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { BookOpen, Box, Check, Copy, FlaskConical, MonitorPlay, Terminal } from 'lucide-react';
import type { QualityPreset } from '../contracts/types';
import { Architecture3DExplorer } from '../components/Architecture3DExplorer';
import '../styles/research.css';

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

export interface DocsPageProps {
  quality?: QualityPreset;
  reducedMotion?: boolean;
}

export function DocsPage({ quality = 'balanced', reducedMotion = false }: DocsPageProps) {
  const [searchParams] = useSearchParams();
  const [activeIdx, setActiveIdx] = useState(() => {
    const mod = searchParams.get('module');
    const idx = DOC_SECTIONS.findIndex((s) => s.id === mod);
    return idx >= 0 ? idx : 0;
  });
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [copyError, setCopyError] = useState(false);

  useEffect(() => {
    const mod = searchParams.get('module');
    if (mod) {
      const idx = DOC_SECTIONS.findIndex((s) => s.id === mod);
      if (idx >= 0) setActiveIdx(idx);
    }
  }, [searchParams]);

  const copyText = async (id: string, text: string) => {
    try {
      setCopyError(false);
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      window.setTimeout(() => setCopiedId((prev) => (prev === id ? null : prev)), 1800);
    } catch {
      setCopiedId(null);
      setCopyError(true);
    }
  };

  const launchCmds = `# From the project root: install Python dependencies once
python -m pip install -e ".[dev]" fastapi uvicorn httpx matplotlib playwright

# Terminal 1: Python solver API
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000

# Terminal 2: frontend (npm.cmd works in Windows PowerShell)
cd web
npm.cmd install
npm.cmd run dev`;

  const cliCmds = `# From the project root. Each solver command is one line.
# Exact tiny-instance certificate
python -m solver.cli solve --instance builtin:tiny-6 --algorithm exact_dp

# CVRP MMAS adaptation without local search
python -m solver.cli solve --instance builtin:A-n32-k5 --algorithm mmas --ants 16 --iterations 60 --seed 42

# Hybrid ACS with 2-opt, relocate and swap; export recorded events
python -m solver.cli solve --instance builtin:A-n32-k5 --algorithm hybrid_aco --aco-variant acs --ants 16 --iterations 60 --local-search 2opt_relocate_swap --seed 42 --include-events --out artifacts/traces/sample_an32.json

# Solver, API and contract verification
python -m pytest -v tests/contracts/ tests/api/ tests/solver/

# Browser QA requires Chromium installed for Playwright
python -m playwright install chromium
python -u tests/web/e2e_browser_qa.py

# Recompute figures and summaries from preserved raw experiments
python -m experiments.analyze
python -m experiments.generate_report`;

  const sec = DOC_SECTIONS[activeIdx] ?? DOC_SECTIONS[0];

  return (
    <div className="document-route docs-atlas">
      <div className="document-route-inner">
        <header
          style={{
            background: '#111E30',
            color: '#FFFFFF',
            borderRadius: 4,
            padding: 'clamp(24px, 3.5vw, 42px)',
            display: 'flex',
            justifyContent: 'space-between',
            flexWrap: 'wrap',
            gap: '1.25rem',
            alignItems: 'center',
          }}
        >
          <div>
            <span className="badge badge-mint">
              <BookOpen size={12} /> Documentation &amp; Reproduction Guide
            </span>
            <h1 style={{ fontSize: 'clamp(1.85rem, 3.2vw, 2.75rem)', marginTop: '0.65rem', color: '#FFFFFF', fontWeight: 700 }}>
              Read it. Run it.<br />Reproduce the work.
            </h1>
            <p style={{ color: '#C2C6D4', marginBottom: 0, maxWidth: '70ch', marginTop: '0.5rem' }}>
              Start the local solver, inspect the shared contracts, and follow verified artifacts under{' '}
              <code className="font-mono" style={{ color: '#A9D9C6' }}>docs/</code> and{' '}
              <code className="font-mono" style={{ color: '#A9D9C6' }}>memory/independent_audit/INDEPENDENT_AUDIT.md</code>.
            </p>
          </div>
          <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap' }}>
            <a href="#architecture-3d" className="btn btn-primary" style={{ textDecoration: 'none' }}>
              <Box size={15} /> 3D Architecture
            </a>
            <Link to="/lab" className="btn btn-violet" style={{ textDecoration: 'none' }}>
              <FlaskConical size={15} /> Open Lab
            </Link>
            <Link to="/present?chapter=1" className="btn btn-ghost" style={{ textDecoration: 'none' }}>
              <MonitorPlay size={15} /> 18-Ch Deck
            </Link>
          </div>
        </header>

        <div className="split-editorial">
          {/* LoadSwift Dark Left Navigation Rail */}
          <aside
            style={{
              background: '#111E30',
              color: '#FFFFFF',
              borderRadius: 18,
              padding: '1.1rem',
              display: 'flex',
              flexDirection: 'column',
              gap: '0.55rem',
            }}
          >
            <div className="font-mono" style={{ fontSize: '0.8rem', color: '#A9D9C6', letterSpacing: '0.08em', fontWeight: 700, paddingBottom: 10, borderBottom: '1px solid rgba(255,255,255,0.12)' }}>
              DOCUMENTATION MODULES · {sec.num}
            </div>
            {DOC_SECTIONS.map((item, idx) => {
              const isActive = idx === activeIdx;
              return (
                <button
                  key={item.id}
                  type="button"
                  aria-pressed={isActive}
                  onClick={() => setActiveIdx(idx)}
                  style={{
                    textAlign: 'left',
                    padding: '0.9rem 1rem',
                    borderRadius: 12,
                    cursor: 'pointer',
                    background: isActive ? '#223D50' : 'transparent',
                    border: isActive ? '1px solid #466D87' : '1px solid rgba(255,255,255,0.08)',
                    transition: 'all 160ms ease',
                  }}
                >
                  <div className="font-mono" style={{ fontSize: '0.8rem', color: isActive ? '#A9D9C6' : '#A8BBD0', fontWeight: 700 }}>
                    {item.num}
                  </div>
                  <div style={{ fontFamily: 'var(--font-display)', fontSize: '1.04rem', fontWeight: 700, color: '#FFFFFF', marginTop: '0.15rem' }}>
                    {item.title}
                  </div>
                  {isActive && (
                    <p style={{ margin: '0.35rem 0 0', fontSize: '0.82rem', color: 'rgba(255,255,255,0.86)', lineHeight: 1.45 }}>
                      {item.subtitle}
                    </p>
                  )}
                </button>
              );
            })}
          </aside>

          {/* Crisp White Content Panel */}
          <section className="panel-light" style={{ padding: '1.6rem', minHeight: 380 }}>
            <div className="sr-only" role="status" aria-live="polite">{copyError ? 'Clipboard unavailable. Select and copy the commands below.' : copiedId ? 'Commands copied to clipboard.' : ''}</div>
            {copyError && <p style={{ color: '#8A4B27', margin: '0 0 1rem' }}>Clipboard unavailable. Select the command text and copy it manually.</p>}
            {sec.id === 'cli' && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '1.15rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem' }}>
                  <h2 style={{ fontSize: '1.3rem', display: 'flex', alignItems: 'center', gap: '0.5rem', color: '#000000' }}>
                    <Terminal size={19} color="#466D87" /> Local Full-Stack Launch Commands
                  </h2>
                  <button
                    type="button"
                    className={`btn ${copiedId === 'launch' ? 'btn-primary' : 'btn-light-outline'}`}
                    style={{ minHeight: 32, padding: '0.2rem 0.75rem', fontSize: '0.75rem' }}
                    onClick={() => copyText('launch', launchCmds)}
                  >
                    {copiedId === 'launch' ? <Check size={13} /> : <Copy size={13} />}
                    {copiedId === 'launch' ? 'Copied' : 'Copy Launch'}
                  </button>
                </div>
                <pre className="font-mono" style={{ padding: '1rem', borderRadius: 12, background: '#111E30', color: '#FFFFFF', overflowX: 'auto', fontSize: '0.8rem', margin: 0 }}>
                  {launchCmds}
                </pre>
                <p style={{ margin: 0, color: '#52576A' }}>On macOS or Linux, use <code>npm</code> in place of <code>npm.cmd</code>. The UI serves at <code>http://localhost:5173</code>; recorded traces remain available when the Python API is offline.</p>

                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem', marginTop: '0.25rem' }}>
                  <h3 style={{ fontSize: '1.08rem', color: '#466D87' }}>Direct Solver CLI &amp; Test Suite</h3>
                  <button
                    type="button"
                    className={`btn ${copiedId === 'cli' ? 'btn-primary' : 'btn-light-outline'}`}
                    style={{ minHeight: 32, padding: '0.2rem 0.75rem', fontSize: '0.75rem' }}
                    onClick={() => copyText('cli', cliCmds)}
                  >
                    {copiedId === 'cli' ? <Check size={13} /> : <Copy size={13} />}
                    {copiedId === 'cli' ? 'Copied' : 'Copy CLI'}
                  </button>
                </div>
                <pre className="font-mono" style={{ padding: '1rem', borderRadius: 12, background: '#111E30', color: '#A9D9C6', overflowX: 'auto', fontSize: '0.8rem', margin: 0 }}>
                  {cliCmds}
                </pre>
              </div>
            )}

            {sec.id === 'arch' && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                <h2 style={{ fontSize: '1.3rem', color: '#000000' }}>Modular System Guarantees</h2>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '0.85rem' }}>
                  {[
                    ['solver/distances.py', 'TSPLIB EUC_2D floor(hypot+0.5) & EXPLICIT ordering/symmetry guard (ADR-005).'],
                    ['solver/validator.py', 'Solver-independent check of coverage, depot closure, capacity Q, K cap & exact distance.'],
                    ['solver/aco.py', 'Separate AS, canonical ACS (alpha=1, q0, xi) and bounded MMAS; Hybrid adds local search.'],
                    ['solver/exact.py', 'Subset-DP cross-checked independently against SciPy HiGHS 3-index MILP (ADR-001).'],
                    ['api/worker.py', 'Bounded ProcessPoolExecutor keeping FastAPI async event loops responsive + terminal protection.'],
                    ['web/src/engine/replayMachine.ts', 'Schema v1.0 recorded-event replay. Visual fleet playback is distinct from solver compute time.'],
                  ].map(([mod, desc]) => (
                    <div key={mod} style={{ background: '#F5F6FA', border: '1px solid #E4E6EF', borderRadius: 14, padding: '0.95rem' }}>
                      <div className="font-mono" style={{ fontSize: '0.78rem', color: '#466D87', fontWeight: 700 }}>{mod}</div>
                      <p style={{ margin: '0.38rem 0 0', fontSize: '0.84rem', color: '#52576A' }}>{desc}</p>
                    </div>
                  ))}
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem', padding: '0.85rem 1rem', background: '#EFF3F6', borderRadius: 8, border: '1px solid #D7DFE6' }}>
                  <span style={{ fontSize: '0.88rem', color: '#172331' }}>
                    Explore live data conduits across all 5 tiers and 14 codebase modules in WebGL 3D below.
                  </span>
                  <a href="#architecture-3d" className="btn btn-light-outline" style={{ textDecoration: 'none', minHeight: 34, fontSize: '0.8rem' }}>
                    <Box size={14} /> Open 3D Stage ↓
                  </a>
                </div>
              </div>
            )}

            {sec.id === 'bounds' && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.9rem' }}>
                <h2 style={{ fontSize: '1.3rem', color: '#466D87' }}>Explicit Scope Boundaries &amp; Honesty</h2>
                <ul style={{ margin: 0, paddingLeft: '1.2rem', color: '#52576A', fontSize: '0.9rem', lineHeight: 1.78 }}>
                  <li><strong style={{ color: '#000000' }}>Static Homogeneous CVRP Only:</strong> No time windows (VRPTW), asymmetric street penalties, or stochastic dynamic arrivals.</li>
                  <li><strong style={{ color: '#000000' }}>No Metaheuristic Optimality Certificate:</strong> Proven optimality applies strictly to small DP / HiGHS fixtures (<code className="font-mono">n ≤ 12–14</code>).</li>
                  <li><strong style={{ color: '#000000' }}>Equal-Time Compute Tradeoff:</strong> Fixed iterations and fixed seconds measure different budgets. The Research page uses the current benchmark summary. Historical timeout records are preserved in the independent audit; a validated incumbent remains usable when a deadline expires.</li>
                  <li><strong style={{ color: '#000000' }}>Calibration Is Not Neural Training:</strong> ACO constructs and improves routes through probabilistic search. The selected MMAS + 2-opt* profile is tuned on a disclosed subset; the resulting benchmark observations are not a state-of-the-art or generalization claim.</li>
                  <li><strong style={{ color: '#000000' }}>Recorded vs Live:</strong> Bundled traces replay saved solver events. The Lab can execute fresh solves through the Python API. Scene animation, biological metaphors, and decorative streets are illustrative.</li>
                  <li><strong style={{ color: '#000000' }}>Blender Absence (ADR-003) &amp; External 3D GLBs:</strong> Procedural <code className="font-mono">studio/*.py</code> scripts run <code className="font-mono">UNEXECUTED_BLENDER_MISSING</code>; interactive WebGL scenes bundle open-licensed CC0/CC-BY <code className="font-mono">.glb</code> assets documented in <code className="font-mono">web/public/models/ATTRIBUTION.md</code>.</li>
                </ul>
              </div>
            )}

            {sec.id === 'refs' && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.9rem' }}>
                <h2 style={{ fontSize: '1.3rem', color: '#000000' }}>Primary References</h2>
                <ul style={{ margin: 0, paddingLeft: '1.2rem', color: '#52576A', fontSize: '0.9rem', lineHeight: 1.78 }}>
                  <li>Dorigo, M., Maniezzo, V., &amp; Colorni, A. (1996). Ant system: optimization by a colony of cooperating agents. <em>IEEE Trans. SMC-B</em>, 26(1), 29–41. <a href="https://doi.org/10.1109/3477.484436" target="_blank" rel="noreferrer">Publisher record</a>.</li>
                  <li>Dorigo, M., &amp; Gambardella, L. M. (1997). Ant colony system: a cooperative learning approach to the TSP. <em>IEEE Trans. Evol. Comput.</em>, 1(1), 53–66. <a href="https://doi.org/10.1109/4235.585892" target="_blank" rel="noreferrer">Publisher record</a>.</li>
                  <li>Stützle, T., &amp; Hoos, H. H. (2000). MAX–MIN Ant System. <em>Future Generation Computer Systems</em>, 16(8), 889–914. <a href="https://doi.org/10.1016/S0167-739X(00)00043-1" target="_blank" rel="noreferrer">Publisher record</a>.</li>
                  <li>Bullnheimer, B., Hartl, R. F., &amp; Strauss, C. (1999). An improved ant system algorithm for the VRP. <em>Annals of Operations Research</em>, 89, 319–328.</li>
                  <li>Clarke, G., &amp; Wright, J. W. (1964). Scheduling of vehicles from a central depot to a number of delivery points. <em>Operations Research</em>, 12(4), 568–581.</li>
                  <li>Uchoa, E. et al. (2017). New benchmark instances for the Capacitated Vehicle Routing Problem. <em>EJOR</em>, 257(3), 845–858. <a href="https://www.sciencedirect.com/science/article/pii/S0377221716306270" target="_blank" rel="noreferrer">Publisher record</a>.</li>
                  <li>CVRPLIB / PyVRP VRPLIB (MIT) &amp; vidalt/HGS-CVRP (MIT) archives, SHA-256 verified in <code className="font-mono">data/manifest.json</code>.</li>
                </ul>
              </div>
            )}
          </section>
        </div>

        <Architecture3DExplorer quality={quality} reducedMotion={reducedMotion} />
      </div>
    </div>
  );
}
