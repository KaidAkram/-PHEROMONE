import { useEffect, useMemo, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import {
  ArrowRight,
  ChevronLeft,
  ChevronRight,
  Compass,
  FlaskConical,
  Grid,
  Layers,
  MonitorPlay,
} from 'lucide-react';
import type { QualityPreset } from '../contracts/types';
import { BUNDLED_BENCHMARK_SUMMARY, getOfflineInstance, getOfflineTrace } from '../data/offlineData';
import { reconstructReplayState } from '../engine/replayMachine';
import type { CameraMode, SceneMode } from '../three/CityScene3D';
import { LazyCityScene } from '../components/LazyCityScene';
import { RouteMap2D } from '../components/RouteMap2D';
import { MathFormula } from '../components/MathFormula';
import { ConvergenceChart } from '../components/ConvergenceChart';
import { SpatialMatrixNav } from '../components/SpatialMatrixNav';

gsap.registerPlugin(ScrollTrigger);

interface HomePageProps {
  quality: QualityPreset;
  reducedMotion: boolean;
}

interface ActSpec {
  id: string;
  num: string;
  title: string;
  subtitle: string;
  cameraPos: [number, number, number];
  cameraTarget: [number, number, number];
  sceneMode: SceneMode;
}

const ACTS: ActSpec[] = [
  { id: 'act-01', num: '01', title: 'The city wakes', subtitle: 'Synthesized 18-customer urban logistics problem', cameraPos: [16, 13, 18], cameraTarget: [0, 0, 0], sceneMode: 'city' },
  { id: 'act-02', num: '02', title: 'The cost of chaos', subtitle: 'Greedy baseline crossings & capacity bottlenecks', cameraPos: [4, 21, 12], cameraTarget: [0, 0, 0], sceneMode: 'city' },
  { id: 'act-03', num: '03', title: 'Nature already found a way', subtitle: 'Biological metaphor: stigmergy & trail reinforcement', cameraPos: [0, 11, 14], cameraTarget: [0, 0, 0], sceneMode: 'macro_ants' },
  { id: 'act-04', num: '04', title: 'The mathematics of a decision', subtitle: 'Frozen tiny-6 solver step with capacity masking', cameraPos: [11, 10, 12], cameraTarget: [0, 0, 0], sceneMode: 'city' },
  { id: 'act-05', num: '05', title: 'Collective memory', subtitle: 'Independent pheromone matrix & evaporation dynamics', cameraPos: [13, 14, 13], cameraTarget: [0, 0, 0], sceneMode: 'city' },
  { id: 'act-06', num: '06', title: 'Order emerges', subtitle: 'Validated Hybrid ACO vs Nearest Feasible Neighbor', cameraPos: [14, 15, 16], cameraTarget: [0, 0, 0], sceneMode: 'city' },
  { id: 'act-07', num: '07', title: 'The evidence', subtitle: 'Multi-seed CVRPLIB & ablation measurements', cameraPos: [18, 12, 18], cameraTarget: [0, 0, 0], sceneMode: 'city' },
  { id: 'act-08', num: '08', title: 'Your turn to optimize', subtitle: 'Launch the live lab or 18-chapter talk presenter', cameraPos: [15, 13, 17], cameraTarget: [0, 0, 0], sceneMode: 'city' },
];

export function HomePage({ quality, reducedMotion }: HomePageProps) {
  const [activeAct, setActiveAct] = useState(0);
  const [cameraMode, setCameraMode] = useState<CameraMode>('narrative');
  const [heroStageMode, setHeroStageMode] = useState<'city' | 'matrix3d' | 'matrix2d'>('city');
  const [showTspVsCvrp, setShowTspVsCvrp] = useState<'cvrp' | 'tsp' | 'overload_demo'>('cvrp');
  const [pheromoneScale, setPheromoneScale] = useState<'linear' | 'log'>('linear');
  const [act04Idx, setAct04Idx] = useState(0);
  const containerRef = useRef<HTMLDivElement | null>(null);

  const cityInst = useMemo(() => getOfflineInstance('synthetic-city-18')!, []);
  const tinyInst = useMemo(() => getOfflineInstance('tiny-6')!, []);

  const cityNnTrace = useMemo(() => getOfflineTrace('city_nn_baseline')!, []);
  const cityHybridTrace = useMemo(() => getOfflineTrace('city_hybrid_aco')!, []);
  const tinyAsTrace = useMemo(() => getOfflineTrace('tiny_as_teaching')!, []);

  const tinyDecisions = useMemo(
    () =>
      tinyAsTrace.events
        .map((ev, idx) => ({ ev, idx }))
        .filter(({ ev }) => ev.event_type === 'candidates_scored'),
    [tinyAsTrace]
  );

  useEffect(() => {
    const maskedIdx = tinyDecisions.findIndex(({ ev }) => {
      const p = ev.payload as any;
      return Array.isArray(p?.candidates) && p.candidates.some((c: any) => !c.feasible && c.mask_reason === 'exceeds_capacity');
    });
    if (maskedIdx >= 0) setAct04Idx(maskedIdx);
  }, [tinyDecisions]);

  const currentDecisionMeta = tinyDecisions[Math.min(act04Idx, Math.max(0, tinyDecisions.length - 1))];
  const tinyStateAtStep = useMemo(() => {
    if (!currentDecisionMeta) return reconstructReplayState(tinyInst, tinyAsTrace.events, tinyAsTrace.result, 0);
    return reconstructReplayState(tinyInst, tinyAsTrace.events, tinyAsTrace.result, currentDecisionMeta.idx);
  }, [tinyInst, tinyAsTrace, currentDecisionMeta]);

  const firstPheromoneDelta = useMemo(() => {
    const ev = tinyAsTrace.events.find((e) => e.event_type === 'pheromone_delta');
    return ev ? (ev.payload as { update_type: string; rho: number; edges: { u: number; v: number; tau_before: number; tau_after: number; delta: number }[] }) : null;
  }, [tinyAsTrace]);

  useEffect(() => {
    if (!containerRef.current) return;
    const ctx = gsap.context(() => {
      ACTS.forEach((act, idx) => {
        const el = document.getElementById(act.id);
        if (!el) return;
        ScrollTrigger.create({
          trigger: el,
          start: 'top 55%',
          end: 'bottom 45%',
          onEnter: () => setActiveAct(idx),
          onEnterBack: () => setActiveAct(idx),
        });
        if (!reducedMotion) {
          gsap.fromTo(
            el.querySelectorAll('.act-reveal'),
            { y: 18, opacity: 0 },
            {
              y: 0,
              opacity: 1,
              duration: 0.55,
              stagger: 0.08,
              ease: 'power2.out',
              scrollTrigger: { trigger: el, start: 'top 78%', once: true },
            }
          );
        }
      });
    }, containerRef);

    return () => ctx.revert();
  }, [reducedMotion]);

  const actSpec = ACTS[activeAct] ?? ACTS[0];

  const stageProps = useMemo(() => {
    if (activeAct === 0) {
      return {
        instance: cityInst,
        routes: [],
        routeDetails: [],
        pheromoneEdges: [],
        candidates: null,
        showVehicles: false,
        showRoutes: false,
        showPheromone: false,
      };
    }
    if (activeAct === 1) {
      return {
        instance: cityInst,
        routes: cityNnTrace.result.best_solution?.routes.map((r) => r.stops) ?? [],
        routeDetails: cityNnTrace.result.best_solution?.routes ?? [],
        pheromoneEdges: [],
        candidates: null,
        showVehicles: true,
        showRoutes: true,
        showPheromone: false,
      };
    }
    if (activeAct === 3) {
      return {
        instance: tinyInst,
        routes: tinyStateAtStep.activeRoutes,
        routeDetails: [],
        pheromoneEdges: tinyStateAtStep.pheromoneEdges,
        candidates: tinyStateAtStep.candidatesSnapshot,
        showVehicles: false,
        showRoutes: true,
        showPheromone: true,
      };
    }
    if (activeAct === 4) {
      return {
        instance: cityInst,
        routes: cityHybridTrace.result.best_solution?.routes.map((r) => r.stops) ?? [],
        routeDetails: cityHybridTrace.result.best_solution?.routes ?? [],
        pheromoneEdges: cityHybridTrace.result.final_pheromone_top_edges,
        candidates: null,
        showVehicles: false,
        showRoutes: false,
        showPheromone: true,
      };
    }
    return {
      instance: cityInst,
      routes: cityHybridTrace.result.best_solution?.routes.map((r) => r.stops) ?? [],
      routeDetails: cityHybridTrace.result.best_solution?.routes ?? [],
      pheromoneEdges: cityHybridTrace.result.final_pheromone_top_edges,
      candidates: null,
      showVehicles: true,
      showRoutes: true,
      showPheromone: true,
    };
  }, [activeAct, cityInst, tinyInst, cityNnTrace, cityHybridTrace, tinyStateAtStep]);

  const nnCost = cityNnTrace.result.best_solution?.cost ?? 0;
  const hybridCost = cityHybridTrace.result.best_solution?.cost ?? 0;
  const computedDiffPct = nnCost > 0 ? ((nnCost - hybridCost) / nnCost) * 100 : 0;

  return (
    <div ref={containerRef} style={{ position: 'relative' }}>
      {/* Hero Architectural Opening (tubaozkan.com framing + Spatial Matrix & City 3D switch) */}
      <section
        id="act-01"
        style={{
          position: 'relative',
          minHeight: 'calc(92vh - 58px)',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
          padding: '1.75rem 1.25rem 2.25rem',
          maxWidth: '1480px',
          margin: '0 auto',
          gap: '1.5rem',
        }}
      >
        {/* Top corner framing bar matching architectural portfolio aesthetic */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '0.75rem' }}>
          <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', alignItems: 'center' }}>
            <span className="badge badge-mint">Act 01 · The City Wakes</span>
            <span className="badge font-mono">CVRP · TSPLIB EUC_2D</span>
          </div>
          <div className="font-mono" style={{ textAlign: 'right', fontSize: '0.76rem', color: 'var(--ivory-muted)' }}>
            <div>
              <strong style={{ color: 'var(--ivory)' }}>Emergent Routing Research</strong>
            </div>
            <div>2,483 Validated Runs · 18-Ch Deck</div>
          </div>
        </div>

        {/* Center Hero Split */}
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
            gap: '2rem',
            alignItems: 'center',
          }}
        >
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1.15rem', zIndex: 2 }}>
            <h1 style={{ fontSize: 'clamp(2.4rem, 4.9vw, 4.25rem)', lineHeight: 1.02, color: 'var(--ivory)' }}>
              Order emerges{' '}
              <span style={{ color: 'var(--mint)', display: 'inline-block' }}>from chaos.</span>
            </h1>

            <p style={{ fontSize: '1.08rem', color: 'var(--ivory-muted)', maxWidth: '54ch', margin: 0, lineHeight: 1.55 }}>
              A colony of simple artificial agents discovers coordinated multi-vehicle delivery routes through
              decentralized probabilistic search, shared trail memory, and hard capacity feasibility—owning the math from
              formal equations to validated runs.
            </p>

            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.7rem', marginTop: '0.25rem' }}>
              <Link to="/present?chapter=1" className="btn btn-primary" style={{ textDecoration: 'none' }}>
                <MonitorPlay size={16} /> 18-Chapter Guided Deck
              </Link>
              <Link to="/lab" className="btn btn-blue" style={{ textDecoration: 'none' }}>
                <FlaskConical size={16} /> Launch Interactive Lab
              </Link>
              <a href="#act-02" className="btn btn-ghost" style={{ textDecoration: 'none' }}>
                Scroll Narrative <ArrowRight size={15} />
              </a>
            </div>

            <div
              className="wireframe-card font-mono"
              style={{
                padding: '0.7rem 0.95rem',
                fontSize: '0.77rem',
                color: 'var(--ivory-muted)',
                display: 'flex',
                flexWrap: 'wrap',
                gap: '0.9rem',
              }}
            >
              <span>
                <strong style={{ color: 'var(--ivory)' }}>Hero Map:</strong>{' '}
                <code>synthetic-city-18</code> (1 depot, 18 cust, Q=40)
              </span>
              <span>
                <strong style={{ color: 'var(--ivory)' }}>Verified Gap:</strong>{' '}
                <span style={{ color: 'var(--mint)' }}>A-n32-k5: 0.13% BKS</span>
              </span>
            </div>
          </div>

          {/* Interactive 3D City OR tubaozkan.com 2D/3D Spatial Matrix Switch */}
          <div style={{ position: 'relative' }}>
            <div style={{ display: heroStageMode === 'city' ? 'block' : 'none' }}>
              <LazyCityScene
                instance={stageProps.instance}
                routes={stageProps.routes}
                routeDetails={stageProps.routeDetails}
                pheromoneEdges={stageProps.pheromoneEdges}
                candidates={stageProps.candidates}
                quality={quality}
                cameraMode={cameraMode}
                sceneMode={actSpec.sceneMode}
                narrativePose={{ position: actSpec.cameraPos, target: actSpec.cameraTarget }}
                showVehicles={stageProps.showVehicles}
                showRoutes={stageProps.showRoutes}
                showPheromone={stageProps.showPheromone}
                showDemandLabels={activeAct === 3}
                pheromoneScale={pheromoneScale}
                animateVehicles={heroStageMode === 'city'}
                reducedMotion={reducedMotion}
                height={465}
                title="PHEROMONE Hero City Miniature"
              />
            </div>
            {heroStageMode !== 'city' && (
              <SpatialMatrixNav mode={heroStageMode === 'matrix2d' ? '2d' : '3d'} />
            )}

            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                gap: '0.6rem',
                marginTop: '0.65rem',
                flexWrap: 'wrap',
              }}
            >
              {/* Signature 3-way spatial stage switcher (tubaozkan.com inspiration!) */}
              <div className="seg-capsule" role="group" aria-label="Hero Spatial Mode Switcher">
                <button
                  type="button"
                  className={`seg-btn ${heroStageMode === 'city' ? 'active-mint' : ''}`}
                  onClick={() => setHeroStageMode('city')}
                >
                  City 3D
                </button>
                <button
                  type="button"
                  className={`seg-btn ${heroStageMode === 'matrix3d' ? 'active' : ''}`}
                  onClick={() => setHeroStageMode('matrix3d')}
                >
                  <Grid size={12} /> 3D Matrix
                </button>
                <button
                  type="button"
                  className={`seg-btn ${heroStageMode === 'matrix2d' ? 'active' : ''}`}
                  onClick={() => setHeroStageMode('matrix2d')}
                >
                  2D Grid
                </button>
              </div>

              {heroStageMode === 'city' && (
                <div style={{ display: 'flex', gap: '0.35rem' }}>
                  {(['narrative', 'orbit', 'overhead'] as CameraMode[]).map((cm) => (
                    <button
                      key={cm}
                      type="button"
                      className={`btn ${cameraMode === cm ? 'btn-blue' : ''}`}
                      onClick={() => setCameraMode(cm)}
                      style={{ minHeight: 28, padding: '0.15rem 0.55rem', fontSize: '0.72rem', textTransform: 'capitalize' }}
                    >
                      {cm}
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Bottom Hero Anchor Strip */}
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            flexWrap: 'wrap',
            gap: '0.75rem',
            paddingTop: '0.75rem',
            borderTop: '1px solid rgba(148, 179, 255, 0.14)',
          }}
        >
          <div className="font-mono" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.76rem', color: 'var(--ivory-muted)' }}>
            <span className="live-square" aria-hidden="true" />
            <span>currently: tracing every ant transition probability across F_i without fabricated telemetry</span>
          </div>
          <Link to="/research" className="btn btn-ghost" style={{ minHeight: 32, padding: '0.2rem 0.8rem', fontSize: '0.76rem', textDecoration: 'none' }}>
            Empirical Benchmarks &amp; Proofs →
          </Link>
        </div>
      </section>

      {/* Sticky Act Progress Strip */}
      <div
        style={{
          position: 'sticky',
          top: 52,
          zIndex: 20,
          background: 'rgba(7,10,18,0.88)',
          backdropFilter: 'blur(10px)',
          borderTop: '1px solid rgba(148,179,255,0.16)',
          borderBottom: '1px solid rgba(148,179,255,0.16)',
        }}
      >
        <div
          style={{
            maxWidth: '1480px',
            margin: '0 auto',
            padding: '0.45rem 1.25rem',
            display: 'flex',
            alignItems: 'center',
            gap: '0.6rem',
            overflowX: 'auto',
          }}
        >
          <Compass size={15} color="#38E8B0" aria-hidden="true" />
          {ACTS.map((a, idx) => (
            <a
              key={a.id}
              href={`#${a.id}`}
              style={{
                whiteSpace: 'nowrap',
                fontSize: '0.75rem',
                padding: '0.22rem 0.58rem',
                borderRadius: 4,
                background: activeAct === idx ? 'rgba(56,232,176,0.16)' : 'transparent',
                color: activeAct === idx ? '#38E8B0' : '#A9B5C2',
                border: activeAct === idx ? '1px solid rgba(56,232,176,0.4)' : '1px solid transparent',
                textDecoration: 'none',
              }}
            >
              <span className="font-mono">{a.num}</span> {a.title}
            </a>
          ))}
        </div>
      </div>

      {/* Narrative Chapters 02 - 08 */}
      <div style={{ maxWidth: '1480px', margin: '0 auto', padding: '2.25rem 1.25rem 4rem', display: 'flex', flexDirection: 'column', gap: '3.25rem' }}>
        {/* ACT 02 */}
        <section id="act-02" className="panel" style={{ padding: '1.75rem' }}>
          <div className="act-reveal" style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem', marginBottom: '1.25rem' }}>
            <div>
              <span className="badge badge-amber">Act 02 / 08 · The Cost of Chaos</span>
              <h2 style={{ fontSize: 'clamp(1.5rem, 3vw, 2.2rem)', marginTop: '0.45rem' }}>
                Why greedy routing fails under capacity constraints
              </h2>
              <p style={{ color: 'var(--ivory-muted)', maxWidth: '68ch', margin: '0.4rem 0 0' }}>
                A Nearest Feasible Neighbor pass on <code className="font-mono">synthetic-city-18</code> produces{' '}
                <strong className="font-mono" style={{ color: 'var(--amber)' }}>cost {nnCost}</strong> across{' '}
                {cityNnTrace.result.best_solution?.vehicle_count} routes with crossing legs and straggler trips.
              </p>
            </div>
            <div style={{ display: 'flex', gap: '0.4rem', alignSelf: 'flex-start', flexWrap: 'wrap' }}>
              <button type="button" className={`btn ${showTspVsCvrp === 'cvrp' ? 'btn-primary' : ''}`} onClick={() => setShowTspVsCvrp('cvrp')}>
                Valid CVRP Baseline ({nnCost})
              </button>
              <button type="button" className={`btn ${showTspVsCvrp === 'tsp' ? 'btn-blue' : ''}`} onClick={() => setShowTspVsCvrp('tsp')}>
                Unconstrained TSP (1 route)
              </button>
              <button type="button" className={`btn ${showTspVsCvrp === 'overload_demo' ? 'btn-danger' : ''}`} onClick={() => setShowTspVsCvrp('overload_demo')}>
                Invalid Overload Teaching Example
              </button>
            </div>
          </div>

          <div className="act-reveal" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1.25rem', alignItems: 'center' }}>
            <RouteMap2D
              instance={tinyInst}
              routes={
                showTspVsCvrp === 'cvrp'
                  ? [[1, 2, 4], [6, 5], [3]]
                  : showTspVsCvrp === 'tsp'
                    ? [[1, 2, 3, 4, 5, 6]]
                    : [[1, 2, 3, 4]]
              }
              showPheromone={false}
              height={320}
              title="TSP vs CVRP vs Teaching Overload Example"
            />
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.85rem' }}>
              {showTspVsCvrp === 'cvrp' && (
                <div className="wireframe-card" style={{ padding: '1rem' }}>
                  <span className="badge badge-mint">Validated Feasible NFN on tiny-6</span>
                  <h3 style={{ marginTop: '0.5rem', fontSize: '1.1rem' }}>Cost = 77 across 3 routes (Q = 15)</h3>
                  <p style={{ color: 'var(--ivory-muted)', fontSize: '0.9rem' }}>
                    Greedy takes <code className="font-mono">0→1→2→4→0</code> (load 13/15), stranding{' '}
                    <code className="font-mono">{'{3,5,6}'}</code> whose sum 16 exceeds Q, forcing 3 routes instead of the optimal 2 routes (cost 59).
                  </p>
                </div>
              )}
              {showTspVsCvrp === 'tsp' && (
                <div className="wireframe-card" style={{ padding: '1rem' }}>
                  <span className="badge badge-blue">TSP Relaxation (Ignores Q=15)</span>
                  <h3 style={{ marginTop: '0.5rem', fontSize: '1.1rem' }}>Single cycle total demand = 29 &gt; Q</h3>
                  <p style={{ color: 'var(--ivory-muted)', fontSize: '0.9rem' }}>
                    TSP solves one tour on <span className="font-mono">(n-1)!/2</span> cycles. CVRP adds NP-hard bin packing on top of routing: every route subset must satisfy{' '}
                    <MathFormula tex="\sum_{i \in S_r} q_i \le Q" />.
                  </p>
                </div>
              )}
              {showTspVsCvrp === 'overload_demo' && (
                <div className="wireframe-card" style={{ padding: '1rem', borderColor: 'rgba(248,113,113,0.45)' }}>
                  <span className="badge badge-danger">REJECTED BY VALIDATOR · TEACHING EXAMPLE ONLY</span>
                  <h3 style={{ marginTop: '0.5rem', fontSize: '1.1rem' }}>Route [0,1,2,3,4,0] Load = 21 &gt; Q=15</h3>
                  <p style={{ color: 'var(--ivory-muted)', fontSize: '0.9rem' }}>
                    Also omits customers {'{5,6}'}. Our solver-independent validator rejects any route violating capacity, depot endpoints, or complete customer coverage and never uses it for pheromone deposit.
                  </p>
                </div>
              )}
              <div className="panel-solid" style={{ padding: '0.9rem 1rem', fontSize: '0.86rem', color: 'var(--ivory-muted)' }}>
                <strong style={{ color: 'var(--ivory)' }}>Combinatorial scale:</strong> Even for <code className="font-mono">n=31</code> customers (<code className="font-mono">A-n32-k5</code>), <code className="font-mono">31! ≈ 8.2×10^33</code> orderings make exhaustive brute force impossible.
              </div>
            </div>
          </div>
        </section>

        {/* ACT 03 */}
        <section id="act-03" className="panel" style={{ padding: '1.75rem' }}>
          <div className="act-reveal" style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '1rem' }}>
            <div>
              <span className="badge badge-amber">Act 03 / 08 · Biological Metaphor (Illustrative Animation)</span>
              <h2 style={{ fontSize: 'clamp(1.5rem, 3vw, 2.2rem)', marginTop: '0.45rem' }}>
                Nature already found a way: stigmergy &amp; positive feedback
              </h2>
            </div>
            <span className="badge">Metaphor ≠ Literal Engineering Truck Simulation</span>
          </div>
          <div className="act-reveal" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1.25rem', alignItems: 'center' }}>
            <LazyCityScene
              instance={tinyInst}
              routes={[]}
              quality={quality}
              cameraMode="narrative"
              sceneMode="macro_ants"
              narrativePose={{ position: [0, 10.5, 13], target: [0, 0, 0] }}
              reducedMotion={reducedMotion}
              height={310}
              title="Biological Macro Ant Bifurcation Metaphor"
            />
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
              <div className="wireframe-card" style={{ padding: '1rem' }}>
                <h3 style={{ fontSize: '1.05rem', color: 'var(--mint)' }}>1. Stigmergy via shared matrix <MathFormula tex="\tau_{ij}" /></h3>
                <p style={{ color: 'var(--ivory-muted)', fontSize: '0.9rem', margin: '0.35rem 0 0' }}>
                  Artificial ants do not talk directly. Instead, each ant constructs an entire multi-route CVRP solution using local desirability <MathFormula tex="\eta_{ij}" /> and reads/updates shared edge memory <MathFormula tex="\tau_{ij}" />.
                </p>
              </div>
              <div className="wireframe-card" style={{ padding: '1rem' }}>
                <h3 style={{ fontSize: '1.05rem', color: 'var(--amber)' }}>2. Reinforcement vs Evaporation</h3>
                <p style={{ color: 'var(--ivory-muted)', fontSize: '0.9rem', margin: '0.35rem 0 0' }}>
                  Shorter feasible tours deposit larger increments <MathFormula tex="C / L_a" />, while evaporation <MathFormula tex="(1-\rho)\tau_{ij}" /> fades unreinforced detours so early mediocre routes do not lock the colony in forever.
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* ACT 04 */}
        <section id="act-04" className="panel" style={{ padding: '1.75rem' }}>
          <div className="act-reveal" style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '1rem' }}>
            <div>
              <span className="badge badge-mint">Act 04 / 08 · Real Recorded Solver Decision ({tinyAsTrace.config.instance_id}, seed={tinyAsTrace.config.seed})</span>
              <h2 style={{ fontSize: 'clamp(1.5rem, 3vw, 2.2rem)', marginTop: '0.45rem' }}>
                The mathematics of a single junction
              </h2>
            </div>
            <div style={{ display: 'flex', gap: '0.45rem', alignItems: 'center' }}>
              <button
                type="button"
                className="btn"
                disabled={act04Idx <= 0}
                onClick={() => setAct04Idx((i) => Math.max(0, i - 1))}
              >
                <ChevronLeft size={16} /> Prev decision
              </button>
              <span className="font-mono" style={{ fontSize: '0.8rem', color: 'var(--ivory-muted)' }}>
                Step {act04Idx + 1} / {tinyDecisions.length}
              </span>
              <button
                type="button"
                className="btn"
                disabled={act04Idx >= tinyDecisions.length - 1}
                onClick={() => setAct04Idx((i) => Math.min(tinyDecisions.length - 1, i + 1))}
              >
                Next decision <ChevronRight size={16} />
              </button>
            </div>
          </div>

          <div className="act-reveal" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1.25rem', alignItems: 'start' }}>
            <RouteMap2D
              instance={tinyInst}
              routes={tinyStateAtStep.activeRoutes}
              pheromoneEdges={tinyStateAtStep.pheromoneEdges}
              candidates={tinyStateAtStep.candidatesSnapshot}
              height={330}
              title="Frozen tiny-6 Decision Step"
            />
            <div className="panel-solid" style={{ padding: '1rem', display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
              <div style={{ fontSize: '0.92rem' }}>
                <MathFormula
                  display
                  tex={String.raw`p_{ij} = \frac{\tau_{ij}^{\alpha}\,\eta_{ij}^{\beta}}{\sum_{k \in F_i} \tau_{ik}^{\alpha}\,\eta_{ik}^{\beta}} \quad (j \in F_i), \qquad \eta_{ij} = \frac{1}{\max(c_{ij}, \epsilon)}`}
                />
              </div>
              {tinyStateAtStep.candidatesSnapshot && (
                <>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem', fontSize: '0.8rem' }} className="font-mono">
                    <span className="badge badge-blue">At Node: {tinyStateAtStep.candidatesSnapshot.current_node}</span>
                    <span className="badge badge-amber">
                      Rem Cap: {tinyStateAtStep.candidatesSnapshot.remaining_capacity} / {tinyStateAtStep.candidatesSnapshot.capacity}
                    </span>
                    <span className="badge badge-mint">
                      RNG u = {tinyStateAtStep.candidatesSnapshot.rng_draw.toFixed(6)} → Chose #{tinyStateAtStep.candidatesSnapshot.chosen_node}
                    </span>
                  </div>

                  <div style={{ overflowX: 'auto' }}>
                    <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.78rem' }} className="font-mono">
                      <thead>
                        <tr style={{ color: 'var(--ivory-muted)', borderBottom: '1px solid var(--border-subtle)' }}>
                          <th align="left" style={{ padding: '0.35rem' }}>Cand</th>
                          <th align="right" style={{ padding: '0.35rem' }}>q_j</th>
                          <th align="right" style={{ padding: '0.35rem' }}>tau</th>
                          <th align="right" style={{ padding: '0.35rem' }}>eta</th>
                          <th align="right" style={{ padding: '0.35rem' }}>Prob / Mask</th>
                        </tr>
                      </thead>
                      <tbody>
                        {tinyStateAtStep.candidatesSnapshot.candidates.map((c) => (
                          <tr
                            key={c.node}
                            style={{
                              borderBottom: '1px solid rgba(237,239,233,0.06)',
                              background:
                                c.node === tinyStateAtStep.candidatesSnapshot?.chosen_node
                                  ? 'rgba(56,232,176,0.12)'
                                  : !c.feasible
                                    ? 'rgba(248,113,113,0.05)'
                                    : 'transparent',
                            }}
                          >
                            <td style={{ padding: '0.35rem' }}>#{c.node}</td>
                            <td align="right" style={{ padding: '0.35rem' }}>{c.demand}</td>
                            <td align="right" style={{ padding: '0.35rem' }}>{c.tau.toFixed(5)}</td>
                            <td align="right" style={{ padding: '0.35rem' }}>{c.eta.toFixed(4)}</td>
                            <td align="right" style={{ padding: '0.35rem' }}>
                              {c.feasible ? (
                                <span style={{ color: c.node === tinyStateAtStep.candidatesSnapshot?.chosen_node ? '#38E8B0' : '#EDEFE9' }}>
                                  {(c.prob * 100).toFixed(2)}%
                                </span>
                              ) : (
                                <span style={{ color: '#F87171' }}>0% ({c.mask_reason})</span>
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </>
              )}
            </div>
          </div>
        </section>

        {/* ACT 05 */}
        <section id="act-05" className="panel" style={{ padding: '1.75rem' }}>
          <div className="act-reveal" style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '1rem' }}>
            <div>
              <span className="badge badge-mint">Act 05 / 08 · Collective Memory (Independent Pheromone Layer)</span>
              <h2 style={{ fontSize: 'clamp(1.5rem, 3vw, 2.2rem)', marginTop: '0.45rem' }}>
                Evaporation fades noise; reinforcement shapes structure
              </h2>
            </div>
            <div className="seg-capsule">
              <button type="button" className={`seg-btn ${pheromoneScale === 'linear' ? 'active-mint' : ''}`} onClick={() => setPheromoneScale('linear')}>
                Linear Scale
              </button>
              <button type="button" className={`seg-btn ${pheromoneScale === 'log' ? 'active-mint' : ''}`} onClick={() => setPheromoneScale('log')}>
                Log Scale
              </button>
            </div>
          </div>

          <div className="act-reveal" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1.25rem' }}>
            <RouteMap2D
              instance={cityInst}
              routes={[]}
              pheromoneEdges={cityHybridTrace.result.final_pheromone_top_edges}
              showRoutes={false}
              showPheromone={true}
              pheromoneScale={pheromoneScale}
              height={320}
              title="Pheromone Matrix Layer Without Route Overlay"
            />
            <div className="panel-solid" style={{ padding: '1rem' }}>
              <div style={{ fontSize: '0.85rem', color: 'var(--ivory-muted)', marginBottom: '0.6rem' }}>
                Exact Iteration 1 AS Pheromone Update on <code className="font-mono">tiny-6</code> (<code className="font-mono">rho = {firstPheromoneDelta?.rho ?? 0.1}</code>):
              </div>
              <div style={{ maxHeight: 250, overflowY: 'auto' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.78rem' }} className="font-mono">
                  <thead>
                    <tr style={{ borderBottom: '1px solid var(--border-subtle)', color: 'var(--ivory-muted)' }}>
                      <th align="left" style={{ padding: '0.3rem' }}>Undirected Edge</th>
                      <th align="right" style={{ padding: '0.3rem' }}>tau_before</th>
                      <th align="right" style={{ padding: '0.3rem' }}>tau_after</th>
                      <th align="right" style={{ padding: '0.3rem' }}>Delta</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(firstPheromoneDelta?.edges ?? []).slice(0, 10).map((e) => (
                      <tr key={`${e.u}-${e.v}`} style={{ borderBottom: '1px solid rgba(237,239,233,0.06)' }}>
                        <td style={{ padding: '0.3rem' }}>({e.u}, {e.v})</td>
                        <td align="right" style={{ padding: '0.3rem' }}>{e.tau_before.toFixed(6)}</td>
                        <td align="right" style={{ padding: '0.3rem', color: '#38E8B0' }}>{e.tau_after.toFixed(6)}</td>
                        <td align="right" style={{ padding: '0.3rem', color: e.delta >= 0 ? '#38E8B0' : '#FFAD5C' }}>
                          {e.delta >= 0 ? `+${e.delta.toFixed(6)}` : e.delta.toFixed(6)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </section>

        {/* ACT 06 */}
        <section id="act-06" className="panel" style={{ padding: '1.75rem' }}>
          <div className="act-reveal" style={{ marginBottom: '1.1rem' }}>
            <span className="badge badge-blue">Act 06 / 08 · Validated Baseline vs Hybrid ACO Comparison</span>
            <h2 style={{ fontSize: 'clamp(1.5rem, 3vw, 2.2rem)', marginTop: '0.45rem' }}>
              Order emerges: identical instance, identical TSPLIB distance metric
            </h2>
          </div>

          <div className="act-reveal" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(290px, 1fr))', gap: '1.25rem' }}>
            <div className="wireframe-card" style={{ padding: '1rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                <span className="badge badge-amber">Nearest Feasible Neighbor</span>
                <span className="font-mono" style={{ fontSize: '0.85rem', color: 'var(--amber)' }}>
                  Cost {nnCost} · {cityNnTrace.result.best_solution?.vehicle_count} routes
                </span>
              </div>
              <RouteMap2D
                instance={cityInst}
                routes={cityNnTrace.result.best_solution?.routes.map((r) => r.stops) ?? []}
                showPheromone={false}
                height={280}
                title="City-18 Baseline Solution"
              />
              <div className="font-mono" style={{ fontSize: '0.72rem', color: 'var(--ivory-muted)', marginTop: '0.45rem' }}>
                Run ID: {cityNnTrace.result.run_id} · Valid: {String(cityNnTrace.result.validation.valid)}
              </div>
            </div>

            <div className="wireframe-card" style={{ padding: '1rem', borderColor: 'rgba(56,232,176,0.4)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                <span className="badge badge-mint">Hybrid ACO + Local Search (seed 42)</span>
                <span className="font-mono" style={{ fontSize: '0.85rem', color: 'var(--mint)' }}>
                  Cost {hybridCost} · {cityHybridTrace.result.best_solution?.vehicle_count} routes ({computedDiffPct >= 0 ? `-${computedDiffPct.toFixed(2)}%` : `+${Math.abs(computedDiffPct).toFixed(2)}%`})
                </span>
              </div>
              <RouteMap2D
                instance={cityInst}
                routes={cityHybridTrace.result.best_solution?.routes.map((r) => r.stops) ?? []}
                pheromoneEdges={cityHybridTrace.result.final_pheromone_top_edges}
                showPheromone={true}
                height={280}
                title="City-18 Hybrid ACO Solution"
              />
              <div className="font-mono" style={{ fontSize: '0.72rem', color: 'var(--ivory-muted)', marginTop: '0.45rem' }}>
                Run ID: {cityHybridTrace.result.run_id} · Valid: {String(cityHybridTrace.result.validation.valid)}
              </div>
            </div>
          </div>
        </section>

        {/* ACT 07 */}
        <section id="act-07" className="panel" style={{ padding: '1.75rem' }}>
          <div className="act-reveal" style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '1rem' }}>
            <div>
              <span className="badge badge-blue">Act 07 / 08 · The Evidence</span>
              <h2 style={{ fontSize: 'clamp(1.5rem, 3vw, 2.2rem)', marginTop: '0.45rem' }}>
                Reproducible benchmarks from validated solver artifacts
              </h2>
            </div>
            <Link to="/research" className="btn btn-blue" style={{ textDecoration: 'none', alignSelf: 'center' }}>
              Full Research Benchmarks <ArrowRight size={15} />
            </Link>
          </div>
          <div className="act-reveal" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1.25rem' }}>
            <ConvergenceChart
              series={[
                { label: 'Hybrid ACO (City-18)', color: '#38E8B0', history: cityHybridTrace.result.history },
              ]}
              bksCost={null}
              title="City-18 Hybrid ACO Convergence & Normalized Entropy"
            />
            <div className="wireframe-card" style={{ padding: '1.1rem', display: 'flex', flexDirection: 'column', gap: '0.75rem', justifyContent: 'space-between' }}>
              <div>
                <div className="badge badge-mint">Status: {String(BUNDLED_BENCHMARK_SUMMARY.status ?? 'complete')}</div>
                <p style={{ color: 'var(--ivory-muted)', fontSize: '0.88rem', marginTop: '0.65rem' }}>
                  2,483 executed runs spanning fixed-iteration benchmarks, matched wall-clock comparisons, Holm-Bonferroni Wilcoxon significance tests, and adversarial packing traps.
                </p>
              </div>
              <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap' }}>
                <Link to="/research" className="btn btn-primary" style={{ textDecoration: 'none' }}>
                  Inspect Plots &amp; Tables
                </Link>
                <Link to="/docs" className="btn btn-ghost" style={{ textDecoration: 'none' }}>
                  Read Theory &amp; Report
                </Link>
              </div>
            </div>
          </div>
        </section>

        {/* ACT 08 */}
        <section id="act-08" className="panel" style={{ padding: '2.25rem', textAlign: 'center' }}>
          <span className="badge badge-mint">Act 08 / 08 · Your Turn to Optimize</span>
          <h2 style={{ fontSize: 'clamp(1.75rem, 3.6vw, 2.6rem)', marginTop: '0.55rem' }}>
            Experiment directly with the colony
          </h2>
          <p style={{ color: 'var(--ivory-muted)', maxWidth: '60ch', margin: '0.75rem auto 1.35rem' }}>
            Edit customer coordinates and demands, inspect pheromone evaporation step by step, run the 18-chapter interactive theory presenter, and export validated JSON/CSV solutions.
          </p>
          <div style={{ display: 'flex', justifyContent: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
            <Link to="/lab" className="btn btn-primary" style={{ textDecoration: 'none' }}>
              <FlaskConical size={16} /> Open Optimization Lab
            </Link>
            <Link to="/present?chapter=1" className="btn btn-blue" style={{ textDecoration: 'none' }}>
              <MonitorPlay size={16} /> Start 18-Chapter Deck
            </Link>
            <Link to="/research" className="btn btn-ghost" style={{ textDecoration: 'none' }}>
              <Layers size={16} /> Research Evidence
            </Link>
          </div>
          <p style={{ fontSize: '0.75rem', color: 'var(--slate-muted)', marginTop: '1.5rem' }}>
            Original PHEROMONE implementation (MIT datasets via PyVRP/VRPLIB &amp; vidalt/HGS-CVRP; narrative inspiration: CertifiedCodeBoy/Robotics-project · UI craft inspiration: tubaozkan.com).
          </p>
        </section>
      </div>
    </div>
  );
}
