from pathlib import Path
p=Path('web/src/pages/PresentPage.tsx')
s=p.read_text(encoding='utf-8')
s=s[:s.index('// Real tiny-6 decision candidates')]
s=s.replace("useMemo, useState", "useMemo, useRef, useState")
s=s.replace("import type { QualityPreset }", "import type { CandidatesScoredPayload, QualityPreset }")
s=s.replace("import { MathFormula } from '../components/MathFormula';", "import { MathFormula } from '../components/MathFormula';\nimport '../styles/presenter.css';")
# Keep rich chapter content, while correcting independently disproved claims.
replacements={
"Frozen tiny-6 step: Customer 3 masked (q=8 > rem=7), p(2→4)=62.33%.":"A real decision, precisely replayed: customer 3 is too heavy; customer 4 is already visited.",
"Walk step-by-step through seq=7 on tiny-6: ant rests at Customer #2 with residual Q_rem = 7. Heavy neighbor #3 (q=8) is masked with exceeds_capacity so its selection probability is strictly 0.":"Inspect recorded tiny-6 seq 7: current customer 2, residual capacity 7. Customer 3 exceeds capacity and customer 4 is already visited. PCG64 draw 0.43345346966435216 chooses customer 1, whose recorded probability is 51.43%.",
"Unlike penalty-based GAs that sample invalid routes and repair later, ACO builds strictly inside the feasible manifold.":"Each next stop respects the current mask. A complete construction can still fail a fixed fleet limit; successful routes are independently validated.",
"Higher evaporation rho accelerates forgetting noisy tours; rho = 0 disables forgetting (degenerate frozen-trail baseline).":"Higher rho accelerates forgetting. In AS, rho=0 still permits deposits: memory accumulates rather than freezing.",
"Shannon edge-selection entropy quantifies diversity collapse before cost plateaus":"Global upper-triangle pheromone entropy measures trail concentration, not decision uncertainty",
"Normalized entropy H_norm monitors whether candidate choice distributions have collapsed prematurely onto one basin.":"The kernel normalizes pheromone across all undirected edges. This global statistic differs from any individual capacity-masked choice distribution.",
"Hyperparameters were tuned strictly":"Hyperparameters were explored",
"Evaporation rho sweep (0.0 -> 0.5) shows frozen-trail rho=0 degrades ACS to 27.68% gap vs 21.17% at rho=0.1.":"ACS rho=0 retains the initially uniform trail under its local rule; AS rho=0 instead accumulates deposits. These controls have different meanings.",
"Honest Negative (H2): Under 1.8s caps at n >= 100, Hybrid times out before Iteration 1.":"A deadline is a termination reason. It does not erase a feasible incumbent.",
"Pure AS/ACS hit 100% feasibility at 1.8s-4.0s while full LS hits 0.0% (no_feasible_found)":"Audit correction: all 66 saved Hybrid budget runs report valid incumbents; 60 end cancelled",
"Present our strongest scientific honesty proof: under matched 0.8s-1.5s caps on n <= 71, completed Hybrid runs win in cost though feasibility drops (26.7%/6.7%/10.0%). At 1.8s on n >= 100, full 2opt+relocate+swap over 16 ants fails to complete Iteration 1!":"Explain the audit finding: the original summary counted status=feasible, excluding valid cancelled incumbents. At 1.8 seconds M-n101 and X-n101 retain median incumbent costs 856 and 29908.5. Completed iteration counts can be zero while valid routes already exist. End-to-end timing includes additional final work.",
"Compute-Budget Phase Transition (H2 & H4)":"Anytime Quality, Termination & Feasibility (H2 & H4)",
"On tight anytime budgets for large graphs, lighter constructive AS/ACS or candidate-bounded LS outperforms full O(n^2) sweeps.":"Local search consumes budget and reduces completed iterations. Compare the quality of every valid incumbent, including cancelled runs, before claiming an equal-time winner.",
"Regime Boundary: Full LS dominates fixed-iters; unhybridized ACO stays feasible under strict caps":"Protocol boundary: fixed iterations and equal wall-clock answer different questions",
"42 verified pytest contracts, transparent boundaries, and your interactive laboratory.":"42 passing tests. Independent counterexamples. A laboratory you can inspect.",
"Summarize our engineering standard (TSPLIB exactness, independent validator audit, 42/42 passing contracts, explicit static symmetric bounds) and open /lab live for audience interaction.":"Separate evidence from guarantees: 42 tests passed in the baseline audit, while additional probes found uncovered parser and contract defects. Reproduction, honest limitations, and inspectable traces are the standard. Open the Lab to inspect a run.",
"$ python -u tests/web/e2e_browser_qa.py  # 0 console/http/overflow errors":"$ python -u tests/web/e2e_browser_qa.py  # inspect actual result; baseline full-stack gate partial",
"Everything verifiable locally — zero fabricated curves, zero hidden fallbacks":"Evidence is inspectable; passing tests are bounded checks, not universal guarantees",
"Rank effect r = 1.000 confirms every single paired seed favored Hybrid over canonical ACS on non-tied instances.":"Every paired seed favors Hybrid over ACS on these seven instances (effect 1). The historical AS/ACS effect column uses sign imbalance, not true rank-biserial correlation.",
}
for a,b in replacements.items(): s=s.replace(a,b)
s=s.replace(r'H_{\text{norm}}(\tau) = -\frac{1}{n \log n} \sum_{i=1}^{n} \sum_{j \neq i} \tilde{p}_{ij} \log \tilde{p}_{ij}, \qquad \Delta_{\text{CW}}(i,j) = c_{0i} + c_{0j} - c_{ij}',r'H_{\mathrm{norm}}=-\frac{\sum_{i<j}p_{ij}\log p_{ij}}{\log {N\choose2}},\quad p_{ij}=\frac{\tau_{ij}}{\sum_{u<v}\tau_{uv}}')
s=s.replace(r'T_{\text{iter}}(\text{Hybrid}_{16}) > 1.8\text{s} \;\;(n \ge 100) \;\implies\; P(\text{feasible}) \to 0.0\%',r'\text{termination}=\text{cancelled}\;\not\Rightarrow\;\text{incumbent infeasible}')
s+=r'''
function chapterNumber(value: string | null) {
  const num = Number(value ?? 1);
  return Number.isInteger(num) && num >= 1 && num <= CHAPTERS.length ? num : 1;
}

const BUDGET_INCUMBENTS = [
  ['B-n31-k5', 0.8, 15, 11, 672], ['A-n32-k5', 0.8, 15, 14, 796],
  ['F-n72-k4', 1.5, 10, 9, 263.5], ['M-n101-k10', 1.8, 10, 10, 856],
  ['X-n101-k25', 1.8, 10, 10, 29908.5], ['X-n200-k36', 4, 3, 3, 61657],
  ['ORTEC-n242-k12', 4, 3, 3, 135754],
] as const;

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
  const [simBeta, setSimBeta] = useState(2.5);
  const [simRho, setSimRho] = useState(0.1);
  const [simQ0, setSimQ0] = useState(0.9);
  const [simDx, setSimDx] = useState(0);
  const [simDy, setSimDy] = useState(2.5);
  const [simStepOffset, setSimStepOffset] = useState(0);
  const [decisionMode, setDecisionMode] = useState<'initial' | 'learned'>('initial');
  const [benchRegime, setBenchRegime] = useState<'fixed_iterations' | 'equal_wall_clock'>('fixed_iterations');
  const dialogRef = useRef<HTMLDivElement>(null);

  const chapter = CHAPTERS[chapterIdx];
  const trace = useMemo(() => getOfflineTrace(chapter.traceKey) ?? getOfflineTrace('city_hybrid_aco')!, [chapter.traceKey]);
  const instance = useMemo(() => getOfflineInstance(trace.instance_id)!, [trace.instance_id]);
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
    const duration = talkMode === 'short' ? chapter.durationShortSec : chapter.durationFullSec;
    const index = Math.floor(Math.min(1, chapterSec / (duration * 0.65)) * (trace.events.length - 1)) + simStepOffset;
    return Math.max(0, Math.min(trace.events.length - 1, index));
  }, [chapter, trace, chapterSec, talkMode, simStepOffset, decisionEvent]);
  const replay = useMemo(() => reconstructReplayState(instance, trace.events, trace.result, targetEventIdx), [instance, trace, targetEventIdx]);
  const goChapter = useCallback((index: number) => {
    const next = Math.max(0, Math.min(CHAPTERS.length - 1, index));
    setChapterIdx(next); setChapterSec(0); setSimStepOffset(0); setShowMatrixDrawer(false);
    setSearchParams(previous => { const nextParams = new URLSearchParams(previous); nextParams.set('chapter', String(next + 1)); return nextParams; }, { replace: true });
  }, [setSearchParams]);
  useEffect(() => {
    const normalized = chapterNumber(searchParams.get('chapter'));
    setChapterIdx(normalized - 1);
    if (searchParams.get('chapter') !== String(normalized)) {
      setSearchParams(previous => { const next = new URLSearchParams(previous); next.set('chapter', String(normalized)); return next; }, { replace: true });
    }
  }, [searchParams, setSearchParams]);
  useEffect(() => { if (reducedMotion) setPaused(true); }, [reducedMotion]);
  useEffect(() => {
    if (paused || isCaptureMode) return;
    const timer = window.setInterval(() => { setTalkSec(s => s + .25); setChapterSec(s => s + .25); }, 250);
    return () => window.clearInterval(timer);
  }, [paused, isCaptureMode]);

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
      if (target.closest('input,textarea,select,button,a,[contenteditable="true"],[role="dialog"]')) return;
      const key = event.key.toLowerCase();
      if (['PageDown', 'Enter', ']'].includes(event.key) || key === 'l') { event.preventDefault(); goChapter(chapterIdx + 1); }
      else if (['PageUp', '['].includes(event.key) || key === 'j') { event.preventDefault(); goChapter(chapterIdx - 1); }
      else if (key === ' ' || key === 'k') { event.preventDefault(); setPaused(p => !p); }
      else if (key === 'arrowright') { event.preventDefault(); setChapterSec(s => s + 2); }
      else if (key === 'arrowleft') { event.preventDefault(); setChapterSec(s => Math.max(0, s - 2)); }
      else if (key === 'r') { setChapterSec(0); setSimStepOffset(0); }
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
  }, [chapterIdx, goChapter, showHelp, showMatrixDrawer]);

  const toggleFullscreen = () => {
    if (!document.fullscreenElement) document.documentElement.requestFullscreen?.().catch(() => {});
    else document.exitFullscreen?.().catch(() => {});
  };
  const timer = (sec: number) => `${String(Math.floor(sec / 60)).padStart(2, '0')}:${String(Math.floor(sec % 60)).padStart(2, '0')}`;
  const euclid = Math.hypot(simDx, simDy);
  const floor = Math.floor(euclid);
  const pythonRound = Math.abs(euclid % 1 - .5) < 1e-10 ? (floor % 2 ? floor + 1 : floor) : Math.round(euclid);
  const rows = (BUNDLED_BENCHMARK_SUMMARY.standard_summary as Record<string, any>[]).filter(r => r.regime === 'fixed_iterations' && r.algorithm === 'hybrid_aco');
  const tests = (BUNDLED_BENCHMARK_SUMMARY.wilcoxon_tests as Record<string, any>[]).filter(r => r.algo_a === 'acs' && r.algo_b === 'hybrid_aco');
  const tau0 = teachingTrace.result.metrics.tau0 ?? 0;

  return <main className={`presenter ${isCaptureMode ? 'presenter--capture' : ''} ${hideHud ? 'presenter--hidden' : ''}`}>
    <header className="presenter-heading">
      <div className="presenter-kicker"><span>PHEROMONE / RESEARCH DEFENSE</span><span>{String(chapter.num).padStart(2,'0')} / 18 · {chapter.act}</span></div>
      <div className="presenter-heading-row"><h1>{chapter.title}</h1><button className="btn" onClick={() => setShowMatrixDrawer(true)} aria-label="Open 18-chapter matrix"><Grid size={16}/> Chapter index</button></div>
      <p className="presenter-thesis">{chapter.headline}</p>
    </header>

    <div className={`presenter-workspace ${showTheoryPanel && !hideHud && !isCaptureMode ? 'has-theory' : ''}`}>
      <section className="presenter-stage" aria-label="Recorded solver scene">
        <div className="presenter-stage-caption"><span>{chapter.sceneMode === 'macro_ants' ? 'ILLUSTRATIVE METAPHOR' : 'RECORDED SOLVER TRACE'}</span><span>{trace.instance_id} · seed {trace.config.seed}</span></div>
        <div className="presenter-model"><LazyCityScene instance={instance} routes={replay.bestRoutes.length ? replay.bestRoutes : replay.activeRoutes}
          routeDetails={replay.bestRouteDetails} pheromoneEdges={replay.pheromoneEdges} candidates={replay.candidatesSnapshot}
          quality={local2D ? '2d' : quality} cameraMode="narrative" sceneMode={chapter.sceneMode}
          narrativePose={{ position: chapter.cameraPos, target: [0,0,0] }} showRoutes={chapter.num !== 1}
          showPheromone={chapter.num >= 4 && chapter.num <= 8} showVehicles={chapter.num >= 2 && chapter.num !== 4 && chapter.num !== 5}
          reducedMotion={reducedMotion || paused || isCaptureMode} height="100%" title={`Presenter Chapter ${chapter.num}`}/></div>
        <div className="presenter-stage-footer"><span>Event {trace.events[targetEventIdx]?.seq} / iteration {replay.iteration}</span><span>Best at event <strong>{replay.bestCost ?? '—'}</strong></span></div>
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
              <label className="presenter-field">Recorded decision<select value={decisionMode} onChange={e => setDecisionMode(e.target.value as 'initial'|'learned')}><option value="initial">Initial step · seq 7</option><option value="learned">Later nonuniform trail</option></select></label>
              <p>tiny-6 · seq {decisionEvent.seq} · current #{decision.current_node} · remaining capacity {decision.remaining_capacity}</p>
              <div className="presenter-fields"><label>alpha (pheromone) = {simAlpha.toFixed(1)}<input type="range" min={0} max={3} step={.1} value={simAlpha} onChange={e => setSimAlpha(+e.target.value)}/></label><label>beta (visibility) = {simBeta.toFixed(1)}<input type="range" min={0} max={5} step={.1} value={simBeta} onChange={e => setSimBeta(+e.target.value)}/></label></div>
              <p className="presenter-qualification">{equalTrails ? 'Equal trails: alpha cancels in normalization. Select a later decision to inspect learned memory.' : 'Nonuniform recorded trails: alpha now changes their relative influence.'}</p>
              <div className="presenter-table-scroll"><table><thead><tr><th>Customer</th><th>Recorded p</th><th>What-if p</th></tr></thead><tbody>{simulatedProbs.map(c => <tr key={c.node}><th>#{c.node} · q={c.demand}</th><td>{(c.recordedProb*100).toFixed(2)}%</td><td>{c.feasible ? `${(c.prob*100).toFixed(2)}%` : <span title={c.mask_reason ?? ''}>MASKED · {c.mask_reason}</span>}</td></tr>)}</tbody></table></div>
              <p>Recorded PCG64 draw {decision.rng_draw.toPrecision(8)} → customer #{decision.chosen_node}.</p><p className="presenter-qualification">What-if values recompute the same recorded mask, tau and eta with the controls above. They do not rerun the solver or change the recorded choice.</p>
            </>}
            {chapter.sandbox === 'tsplib_metric' && <><div className="presenter-fields"><label>Delta X<input type="number" step={.5} value={simDx} onChange={e => setSimDx(Number(e.target.value)||0)}/></label><label>Delta Y<input type="number" step={.5} value={simDy} onChange={e => setSimDy(Number(e.target.value)||0)}/></label></div><dl className="presenter-values"><div><dt>Euclidean length</dt><dd>{euclid.toFixed(6)}</dd></div><div><dt>TSPLIB floor(d + 0.5)</dt><dd>{Math.floor(euclid + .5)}</dd></div><div><dt>Python ties-to-even round</dt><dd>{pythonRound}</dd></div></dl><p className="presenter-qualification">The graph cost is the integer metric. Decorative streets and playback speed do not change it.</p></>}
            {chapter.sandbox === 'pheromone_decay' && <><p className="presenter-qualification">Counterfactual single-edge calculation, using the recorded tiny-6 initial tau. A deposit of 1/59 is an illustrative one-tour contribution, not the entire AS colony update.</p><div className="presenter-fields"><label>Evaporation rho = {simRho.toFixed(2)}<input type="range" min={0} max={.8} step={.05} value={simRho} onChange={e => setSimRho(+e.target.value)}/></label><label>ACS greedy q0 = {simQ0.toFixed(2)}<input type="range" min={0} max={1} step={.05} value={simQ0} onChange={e => setSimQ0(+e.target.value)}/></label></div><dl className="presenter-values"><div><dt>Recorded initial tau</dt><dd>{tau0.toPrecision(7)}</dd></div><div><dt>After evaporation</dt><dd>{((1-simRho)*tau0).toPrecision(7)}</dd></div><div><dt>Plus one 1/59 deposit</dt><dd>{((1-simRho)*tau0+1/59).toPrecision(7)}</dd></div></dl><p>ACS chooses the greedy branch with probability {(simQ0*100).toFixed(0)}%; the roulette branch can also choose that same edge.</p></>}
            {(chapter.sandbox === 'city_overview' || chapter.sandbox === 'local_search_ablation') && <><p>Inspect the recorded event stream. Playback is illustrative; the displayed best cost belongs to the selected event.</p><div className="presenter-actions"><button className="btn" onClick={() => {setPaused(true);setSimStepOffset(v=>v-5);}}>-5 Events</button><button className="btn" onClick={() => {setPaused(true);setSimStepOffset(v=>v+5);}}>+5 Events</button></div><dl className="presenter-values"><div><dt>Event</dt><dd>{trace.events[targetEventIdx]?.seq}</dd></div><div><dt>Best at event</dt><dd>{replay.bestCost ?? '—'}</dd></div><div><dt>Final validated cost</dt><dd>{trace.result.best_solution?.cost ?? '—'}</dd></div></dl>{chapter.sandbox === 'local_search_ablation' && <p>A-n32 ablation medians: uniform 1638.5 → heuristic 1008.5 → ACS 950.0 → 2-opt 911.5 → Hybrid 785.0. These are distinct configurations, not a sequential improvement trace.</p>}</>}
            {(chapter.sandbox === 'benchmark_wilcoxon' || chapter.sandbox === 'equal_wall_clock') && <>
              <div className="presenter-tabs"><button aria-pressed={benchRegime==='fixed_iterations'} onClick={()=>setBenchRegime('fixed_iterations')}>Fixed Iters</button><button aria-pressed={benchRegime==='equal_wall_clock'} onClick={()=>setBenchRegime('equal_wall_clock')}>Equal Clock</button></div>
              {benchRegime==='fixed_iterations' ? <><p>Hybrid fixed-iteration medians · saved benchmark summary.</p><div className="presenter-table-scroll"><table><thead><tr><th>Instance</th><th>Median</th><th>BKS gap</th></tr></thead><tbody>{rows.map(r=><tr key={r.instance_id}><th>{r.instance_id}</th><td>{Number(r.median_cost).toFixed(1)}</td><td>{r.median_gap_pct == null ? '—' : `${Number(r.median_gap_pct).toFixed(2)}%`}</td></tr>)}</tbody></table></div><p>{tests.filter(t=>t.significant_holm_0_05).length}/{tests.length} Hybrid-versus-ACS comparisons significant after Holm; two saturated instances tie.</p></> : <><p><strong>Audit correction.</strong> All 66 saved Hybrid budget records report valid incumbents. 60 terminate cancelled. This table includes those incumbents; it is a reanalysis, not a new experiment.</p><div className="presenter-table-scroll"><table><thead><tr><th>Instance / cap</th><th>Valid</th><th>Cancelled</th><th>Median</th></tr></thead><tbody>{BUDGET_INCUMBENTS.map(([id,cap,n,costatus,median])=><tr key={id}><th>{id}<small>{cap}s cap</small></th><td>{n}/{n}</td><td>{costatus}</td><td>{median}</td></tr>)}</tbody></table></div><p className="presenter-qualification">Historical raw records omit full routes. Their validation flags are preserved; fresh independent seed-0 trials validated returned incumbents. Hard end-to-end cap compliance is not established.</p></>}
            </>}
          </>}
        </div>
      </aside>}
    </div>

    {showNotes && !hideHud && !isCaptureMode && <section className="presenter-notes"><span>SPEAKER CUE · {chapter.title}</span><p>{chapter.speakerNotes}</p><span>{timer(chapterSec)} / {talkMode==='full'?chapter.durationFullSec:chapter.durationShortSec}s</span></section>}
    {!hideHud && !isCaptureMode && <footer className="presenter-controls">
      <div className="presenter-actions"><button className="btn presenter-icon" disabled={!chapterIdx} onClick={()=>goChapter(chapterIdx-1)} aria-label="Previous chapter"><ChevronLeft size={19}/></button><button className="btn btn-primary" onClick={()=>setPaused(v=>!v)} aria-label={paused?'Play':'Pause'}>{paused?<Play size={16}/>:<Pause size={16}/>}</button><button className="btn presenter-icon" disabled={chapterIdx===17} onClick={()=>goChapter(chapterIdx+1)} aria-label="Next chapter"><ChevronRight size={19}/></button><button className="btn presenter-icon" onClick={()=>{setChapterSec(0);setSimStepOffset(0);}} aria-label="Replay chapter"><RotateCcw size={16}/></button><span className="presenter-timer"><Clock size={15}/>{timer(talkSec)}</span></div>
      <div className="presenter-chapter-strip">{CHAPTERS.map((c,i)=><button key={c.num} onClick={()=>goChapter(i)} aria-label={`Jump to chapter ${c.num}`} aria-current={i===chapterIdx?'step':undefined}>{String(c.num).padStart(2,'0')}</button>)}</div>
      <div className="presenter-actions"><div className="presenter-spatial" aria-label="Presenter Spatial 2D/3D Toggle"><button aria-pressed={local2D} onClick={()=>setLocal2D(true)}>2D</button><button aria-pressed={!local2D} onClick={()=>setLocal2D(false)}>3D</button></div><button className="btn" onClick={()=>setTalkMode(m=>m==='full'?'short':'full')}>{talkMode==='full'?'22m':'6m'}</button><button className="btn" aria-pressed={showTheoryPanel} onClick={()=>setShowTheoryPanel(v=>!v)}>Theory</button><button className="btn" aria-pressed={showNotes} onClick={()=>setShowNotes(v=>!v)}>Notes</button><button className="btn presenter-icon" aria-label="Hide presenter HUD (H)" onClick={()=>setHideHud(true)}><EyeOff size={16}/></button><button className="btn presenter-icon" aria-label="Toggle fullscreen (F)" onClick={toggleFullscreen}><Maximize2 size={16}/></button><button className="btn presenter-icon" aria-label="Keyboard shortcuts (?)" onClick={()=>setShowHelp(true)}><HelpCircle size={16}/></button><Link className="btn btn-blue" to="/lab">Lab</Link></div>
    </footer>}
    {hideHud && <button className="btn presenter-show-hud" onClick={()=>setHideHud(false)} aria-label="Show presenter HUD"><Eye size={16}/> Show HUD (H)</button>}

    {(showHelp || showMatrixDrawer) && <div className="presenter-modal-backdrop" onClick={()=>{setShowHelp(false);setShowMatrixDrawer(false);}}><div ref={dialogRef} role="dialog" aria-modal="true" aria-label={showHelp?'Presenter keyboard controls':'18-Chapter Navigation Matrix'} className={`presenter-dialog ${showMatrixDrawer?'presenter-dialog--matrix':''}`} onClick={e=>e.stopPropagation()}><div className="presenter-dialog-heading"><div><span>PHEROMONE / DEFENSE</span><h2>{showHelp?'Presenter keyboard controls':'18 chapters. One argument.'}</h2></div><button className="btn presenter-icon" aria-label="Close dialog" onClick={()=>{setShowHelp(false);setShowMatrixDrawer(false);}}><X size={20}/></button></div>{showMatrixDrawer?<div className="presenter-matrix">{CHAPTERS.map((c,i)=><button key={c.num} onClick={()=>goChapter(i)} aria-current={i===chapterIdx?'step':undefined}><span>{String(c.num).padStart(2,'0')} / {c.act}</span><strong>{c.title}</strong><small>{c.durationFullSec}s · {c.sandbox.replaceAll('_',' ')}</small></button>)}</div>:<><dl className="presenter-shortcuts"><div><dt>PageDown / Enter / ] / L</dt><dd>Next chapter</dd></div><div><dt>PageUp / [ / J</dt><dd>Previous chapter</dd></div><div><dt>1–9 / 0</dt><dd>Chapters 1–10</dd></div><div><dt>M / T / V</dt><dd>Chapter matrix / theory / 2D–3D</dd></div><div><dt>Space / K · ← / →</dt><dd>Play/pause · scrub 2 seconds</dd></div><div><dt>R / N / H / F</dt><dd>Replay / notes / HUD / fullscreen</dd></div><div><dt>Escape / Tab</dt><dd>Close dialog / cycle controls</dd></div></dl><button className="btn btn-primary" onClick={()=>setShowHelp(false)}>Close</button></>}</div></div>}
  </main>;
}
'''
p.write_text(s,encoding='utf-8')
