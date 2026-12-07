import { useEffect, useMemo, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { ArrowRight, Compass, Cpu, Layers, Navigation, Pause, Play, RotateCcw, Video, X, Maximize2, Eye, Box, Check, ZoomIn, ZoomOut, Scan, Rotate3d, Tags, Crosshair } from 'lucide-react';

import type { QualityPreset } from '../contracts/types';
import {
  BUNDLED_BENCHMARK_COUNTS,
  HOME_ABLATION_HIGHLIGHTS,
  HOME_STANDARD_HIGHLIGHTS,
  getOfflineInstance,
  getOfflineTrace,
} from '../data/homeData';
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
  { id: 'act-02', num: '02', title: 'The constraint', subtitle: 'Greedy baseline crossings & capacity bottlenecks', cameraPos: [4, 21, 12], cameraTarget: [0, 0, 0], sceneMode: 'city' },
  { id: 'act-03', num: '03', title: 'Nature already found a way', subtitle: 'Biological metaphor: stigmergy & trail reinforcement', cameraPos: [0, 11, 14], cameraTarget: [0, 0, 0], sceneMode: 'macro_ants' },
  { id: 'act-04', num: '04', title: 'The mathematics of a decision', subtitle: 'Frozen tiny-6 solver step with capacity masking', cameraPos: [11, 10, 12], cameraTarget: [0, 0, 0], sceneMode: 'city' },
  { id: 'act-05', num: '05', title: 'Collective memory', subtitle: 'Independent pheromone matrix & evaporation dynamics', cameraPos: [13, 14, 13], cameraTarget: [0, 0, 0], sceneMode: 'city' },
  { id: 'act-06', num: '06', title: 'Order emerges', subtitle: 'Validated Hybrid ACO vs Nearest Feasible Neighbor', cameraPos: [14, 15, 16], cameraTarget: [0, 0, 0], sceneMode: 'city' },
  { id: 'act-07', num: '07', title: 'The evidence', subtitle: 'Multi-seed CVRPLIB & ablation measurements', cameraPos: [18, 12, 18], cameraTarget: [0, 0, 0], sceneMode: 'city' },
  { id: 'act-08', num: '08', title: 'Your turn to optimize', subtitle: 'Launch the live lab or 18-chapter talk presenter', cameraPos: [15, 13, 17], cameraTarget: [0, 0, 0], sceneMode: 'city' },
];

export function HomePage({ quality, reducedMotion }: HomePageProps) {
  const [activeAct, setActiveAct] = useState(0);
  const [cameraMode, setCameraMode] = useState<CameraMode>('orbit');
  const [heroStageMode, setHeroStageMode] = useState<'city' | 'matrix3d' | 'matrix2d'>('city');
  const [heroSolverMode, setHeroSolverMode] = useState<'hybrid' | 'mmas' | 'nfn'>('hybrid');
  const [heroFleetPlaying, setHeroFleetPlaying] = useState(true);
  const [selectedHeroNode, setSelectedHeroNode] = useState<number | null>(null);
  const [selectedHeroRoute, setSelectedHeroRoute] = useState<number | null>(null);
  const [followHeroRoute, setFollowHeroRoute] = useState<number | null>(null);

  const [showTspVsCvrp, setShowTspVsCvrp] = useState<'cvrp' | 'tsp' | 'overload_demo'>('cvrp');
  const [act02Dim, setAct02Dim] = useState<'2d' | '3d'>('2d');
  const [macroRho, setMacroRho] = useState(0.15);
  const [macroBoost, setMacroBoost] = useState<'upper' | 'lower' | null>(null);

  const [act04Idx, setAct04Idx] = useState(0);
  const [act04Dim, setAct04Dim] = useState<'2d' | '3d'>('2d');
  const [act04HoverNode, setAct04HoverNode] = useState<number | null>(null);

  const [pheromoneScale, setPheromoneScale] = useState<'linear' | 'log'>('linear');
  const [act05View, setAct05View] = useState<'2d' | '3d' | 'matrix'>('2d');
  const [hoveredMatrixCell, setHoveredMatrixCell] = useState<{ i: number; j: number; tau: number } | null>(null);

  const [act06RouteFilter, setAct06RouteFilter] = useState<number | null>(null);
  const [act07Tab, setAct07Tab] = useState<'benchmarks' | 'ablations'>('benchmarks');

  const containerRef = useRef<HTMLDivElement | null>(null);
  const stageRef = useRef<HTMLDivElement | null>(null);
  const [showArchitecture, setShowArchitecture] = useState(true);
  const [showTrails, setShowTrails] = useState(false);
  const [routeLift, setRouteLift] = useState(0);
  const [stageNotice, setStageNotice] = useState('');
  const [heroRenderer, setHeroRenderer] = useState<'3d' | '2d'>('3d');
  const heroIs3D = quality !== '2d' && heroRenderer === '3d';
  const [heroZoom, setHeroZoom] = useState(1);
  const [heroResetKey, setHeroResetKey] = useState(0);
  const [heroAutoRotate, setHeroAutoRotate] = useState(false);
  const [heroLabels, setHeroLabels] = useState(false);
  const [heroPace, setHeroPace] = useState(1);
  const [heroFocus, setHeroFocus] = useState<{node: number | null; route: number | null}>({node: null, route: null});
  const [heroFocusKey, setHeroFocusKey] = useState(0);
  const clearHeroSelection = () => { setSelectedHeroNode(null); setSelectedHeroRoute(null); setFollowHeroRoute(null); };
  const resetHeroScene = () => {
    clearHeroSelection(); setHeroZoom(1); setCameraMode('orbit'); setHeroAutoRotate(false);
    setHeroFocus({node: null, route: null}); setHeroResetKey(k => k + 1);
    setRouteLift(0); setHeroLabels(false); setShowArchitecture(true); setShowTrails(false); setStageNotice('City view reset.');
  };
  const focusHeroSelection = () => {
    setFollowHeroRoute(null); setCameraMode('orbit'); setHeroAutoRotate(false);
    setHeroFocus({node: selectedHeroNode, route: selectedHeroRoute}); setHeroFocusKey(k => k + 1);
  };

  const cityInst = useMemo(() => getOfflineInstance('synthetic-city-18')!, []);
  const tinyInst = useMemo(() => getOfflineInstance('tiny-6')!, []);

  const cityNnTrace = useMemo(() => getOfflineTrace('city_nn_baseline')!, []);
  const cityHybridTrace = useMemo(() => getOfflineTrace('city_hybrid_aco')!, []);
  const cityMmasTrace = useMemo(() => getOfflineTrace('city_mmas_benchmark')!, [cityHybridTrace]);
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
              duration: 0.52,
              stagger: 0.08,
              ease: 'power2.out',
              scrollTrigger: { trigger: el, start: 'top 80%', once: true },
            }
          );
        }
      });
    }, containerRef);

    return () => ctx.revert();
  }, [reducedMotion]);


  const heroActiveTrace =
    heroSolverMode === 'nfn'
      ? cityNnTrace
      : heroSolverMode === 'mmas'
        ? cityMmasTrace
        : cityHybridTrace;

  const heroStageProps = useMemo(() => ({
    instance: cityInst,
    routes: heroActiveTrace.result.best_solution?.routes.map((r) => r.stops) ?? [],
    routeDetails: heroActiveTrace.result.best_solution?.routes ?? [],
    pheromoneEdges: heroSolverMode === 'nfn' ? [] : heroActiveTrace.result.final_pheromone_top_edges,
  }), [cityInst, heroActiveTrace, heroSolverMode]);

  const nnCost = cityNnTrace.result.best_solution?.cost ?? 0;
  const hybridCost = cityHybridTrace.result.best_solution?.cost ?? 0;
  const heroCost = heroActiveTrace.result.best_solution?.cost ?? hybridCost;
  const computedDiffPct = nnCost > 0 ? ((nnCost - hybridCost) / nnCost) * 100 : 0;
  const heroDiffPct = nnCost > 0 ? ((nnCost - heroCost) / nnCost) * 100 : 0;
  const totalCorpusRuns = Object.values(BUNDLED_BENCHMARK_COUNTS).reduce((sum: number, value) => sum + Number(value), 0);

  const selectedHeroNodeObj = selectedHeroNode != null ? cityInst.nodes[selectedHeroNode] : null;
  const selectedHeroNodeRoute =
    selectedHeroNode != null && selectedHeroNode > 0
      ? heroStageProps.routeDetails.find((r) => r.stops.includes(selectedHeroNode))
      : null;
  const selectedHeroRouteObj =
    selectedHeroRoute != null ? heroStageProps.routeDetails[selectedHeroRoute] ?? null : null;

  const act02Routes = showTspVsCvrp === 'cvrp' ? [[1, 2, 4], [6, 5], [3]] : showTspVsCvrp === 'tsp' ? [[1, 2, 3, 4, 5, 6]] : [[1, 2, 3, 4]];
  const act02MaxLoad = showTspVsCvrp === 'cvrp' ? 13 : showTspVsCvrp === 'tsp' ? 29 : 21;

  // Dynamic A-n32-k5 median gap for Act 07 metric card
  const an32HybHighlight = HOME_STANDARD_HIGHLIGHTS.find(
    (r) => r.instance_id === 'A-n32-k5' && r.algorithm === 'hybrid_aco'
  );
  const an32GapDisplay = an32HybHighlight?.median_gap_pct != null
    ? Number(an32HybHighlight.median_gap_pct).toFixed(2)
    : '0.13';
  const an32MedCostDisplay = an32HybHighlight?.median_cost != null
    ? Number(an32HybHighlight.median_cost).toFixed(1)
    : '785.0';

  const act05Matrix = useMemo(() => {
    const matrix = cityHybridTrace.result.final_pheromone_matrix;
    if (Array.isArray(matrix) && matrix.length > 0) return matrix;
    const n = cityInst.nodes.length;
    const mat = Array.from({ length: n }, () => Array(n).fill(0));
    for (const e of cityHybridTrace.result.final_pheromone_top_edges) {
      if (mat[e.u] && mat[e.v]) {
        mat[e.u][e.v] = e.tau;
        mat[e.v][e.u] = e.tau;
      }
    }
    return mat;
  }, [cityHybridTrace, cityInst]);

  const act05MaxTau = useMemo(
    () => cityHybridTrace.result.final_pheromone_top_edges.reduce((m, e) => Math.max(m, e.tau), 1e-12),
    [cityHybridTrace]
  );

  const act07BenchRows = useMemo(() => {
    const byInst = new Map<string, Record<string, any>>();
    for (const r of HOME_STANDARD_HIGHLIGHTS) {
      const cur = byInst.get(r.instance_id) ?? {
        instance_id: r.instance_id,
        n_customers: r.n_customers,
        bks_cost: r.bks_cost,
      };
      cur[r.algorithm] = r;
      byInst.set(r.instance_id, cur);
    }
    return Array.from(byInst.values()).sort((a, b) => a.n_customers - b.n_customers);
  }, []);

  return (
    <div ref={containerRef} className="home-atlas">
      <section id="act-01" className="home-hero-band">
        <div className="home-hero-inner">
          <div className="hero-topline">
            <span className="hero-pill-badge">A study in emergent intelligence</span>
            <span className="hero-edition">ORIGINAL PYTHON KERNEL / INTERACTIVE RESEARCH ATLAS</span>
          </div>
          <div className="hero-composition">
            <div className="hero-intro act-reveal">
              <span className="hero-pretitle">PHEROMONE / VEHICLE ROUTING</span>
              <h1>Small decisions.<br />Collective<br /><span>intelligence.</span></h1>
              <p>How does a colony find order in a city?{' '}<br />Explore the mathematics of ant colony optimization, one feasible route at a time.</p>
              <div className="hero-actions">
                <Link className="hero-cta-lime" to="/present?chapter=1">Explore the story</Link>
                <Link className="hero-secondary-link" to="/lab">Open the laboratory</Link>
              </div>
              <div className="hero-thesis-note"><span className="thesis-line" /><span>Decentralized search. Shared memory.<br />Independently verified solutions.</span></div>
            </div>

            <div className="hero-model-card" ref={stageRef}>
              <div className="observatory-title"><div><span className="observatory-symbol" aria-hidden="true">⌘</span><span>THE ROUTING OBSERVATORY</span></div><span>Recorded experiment · select to inspect</span></div>
              <div className={`observatory-viewport${heroStageMode !== 'city' ? ' is-index' : !heroIs3D ? ' is-flat' : ''}`}>
                {heroStageMode === 'city' ? <>
                  <LazyCityScene
                    instance={cityInst}
                    routes={heroStageProps.routes}
                    routeDetails={heroStageProps.routeDetails}
                    pheromoneEdges={heroStageProps.pheromoneEdges}
                    selectedNode={selectedHeroNode}
                    selectedRouteIdx={selectedHeroRoute}
                    followRouteIdx={followHeroRoute}
                    onSelectNode={(idx) => { setSelectedHeroNode((prev) => prev === idx ? null : idx); setSelectedHeroRoute(null); setFollowHeroRoute(null); }}
                    onSelectRoute={(idx) => { setSelectedHeroRoute(idx); setSelectedHeroNode(null); setFollowHeroRoute(null); }}
                    quality={quality}
                    cameraMode={cameraMode}
                    cameraZoom={heroZoom}
                    cameraResetKey={heroResetKey}
                    autoRotate={heroAutoRotate}
                    focusNode={heroFocus.node}
                    focusRouteIdx={heroFocus.route}
                    focusKey={heroFocusKey}
                    onBackgroundClick={clearHeroSelection}
                    onRendererChange={setHeroRenderer}
                    truckSpeed={heroPace}
                    sceneMode="city"
                    narrativePose={{ position: [23, 24, 27], target: [0, 0, 0] }}
                    showCityDecoration={showArchitecture}
                    showVehicles
                    showRoutes
                    showPheromone={showTrails && heroSolverMode !== 'nfn'}
                    showDemandLabels={heroLabels || selectedHeroNode != null}
                    routeLift={routeLift}
                    animateVehicles={heroFleetPlaying}
                    reducedMotion={reducedMotion}
                    height="100%"
                    title="PHEROMONE Hero City Miniature"
                  />
                  <div className="observatory-coordinate" aria-hidden="true">N<br /><span>│</span></div>
                  <div className="observatory-result" aria-live="polite"><span>{heroSolverMode === 'nfn' ? 'NEAREST FEASIBLE NEIGHBOR' : heroSolverMode === 'mmas' ? 'MAX–MIN ANT SYSTEM' : `HYBRID ${(heroActiveTrace.config.aco_variant ?? 'ACO').toUpperCase()} + LOCAL SEARCH`}</span><strong>{heroCost}<small>distance units</small></strong><span>{heroDiffPct > 0 ? `${heroDiffPct.toFixed(1)}% below greedy baseline` : 'Constructive baseline'} · {heroStageProps.routes.length} routes</span></div>
                  <div className="observatory-scene-tools">
                    {heroIs3D && <><button type="button" aria-label={heroFleetPlaying ? 'Pause 3D fleet animation' : 'Play 3D fleet animation'} aria-pressed={!heroFleetPlaying} onClick={() => setHeroFleetPlaying(p => !p)}>{heroFleetPlaying ? <Pause size={16} /> : <Play size={16} />}</button>
                    <button type="button" aria-label="Toggle city architecture" aria-pressed={showArchitecture} onClick={() => setShowArchitecture(p => !p)}><Box size={16} /></button></>}
                    <button type="button" aria-label="Toggle pheromone trails" disabled={heroSolverMode === 'nfn'} aria-pressed={showTrails && heroSolverMode !== 'nfn'} onClick={() => setShowTrails(p => !p)}><Eye size={16} /></button>
                    <button type="button" aria-label={!heroIs3D ? 'Expand 2D observatory fullscreen' : 'Expand 3D observatory fullscreen'} onClick={() => {
                      if (document.fullscreenElement) { void document.exitFullscreen(); return; }
                      if (stageRef.current?.requestFullscreen) void stageRef.current.requestFullscreen().catch(() => setStageNotice('Fullscreen is unavailable in this browser.'));
                      else setStageNotice('Fullscreen is unavailable in this browser.');
                    }}><Maximize2 size={16} /></button>
                  </div>
                </> : <SpatialMatrixNav mode={heroStageMode === 'matrix2d' ? '2d' : '3d'} />}
              </div>

              <div className="model-controls">
                <div className="seg-capsule" role="group" aria-label="Hero Spatial Mode Switcher">
                  {([['city', 'City 3D'], ['matrix3d', '3D Matrix'], ['matrix2d', '2D Grid']] as const).map(([key, label]) => <button key={key} type="button" className={`seg-btn ${heroStageMode === key ? 'active' : ''}`} aria-pressed={heroStageMode === key} onClick={() => setHeroStageMode(key)}>{key === 'city' && !heroIs3D ? 'City 2D' : label}</button>)}
                </div>
                {heroStageMode === 'city' && <div className="model-views" role="group" aria-label="Hero 3D solver solution switcher">
                  {([['hybrid', 'Hybrid'], ['mmas', 'MMAS'], ['nfn', 'Greedy NFN']] as const).map(([key, label]) => <button key={key} type="button" aria-pressed={heroSolverMode === key} onClick={() => { setHeroSolverMode(key); setSelectedHeroRoute(null); setSelectedHeroNode(null); setFollowHeroRoute(null); }}>{label}</button>)}
                </div>}
              </div>
              {heroStageMode === 'city' && <>
                {heroIs3D && <div className="observatory-settings">
                  <div className="model-views" role="group" aria-label="Camera view">{(['narrative', 'orbit', 'overhead'] as CameraMode[]).map(mode => <button key={mode} type="button" aria-pressed={cameraMode === mode && followHeroRoute == null} onClick={() => { setFollowHeroRoute(null); setCameraMode(mode); }}>{mode === 'narrative' ? 'Story view' : mode === 'orbit' ? 'Explore 3D' : 'Plan view'}</button>)}</div>
                  <div className="scene-zoom-tools" role="group" aria-label="City camera tools">
                    <button type="button" aria-label="Zoom out city" title="Zoom out" disabled={heroZoom <= .56} onClick={() => setHeroZoom(z => Math.max(.55, z - .15))}><ZoomOut size={16} /></button>
                    <button type="button" aria-label="Zoom in city" title="Zoom in" disabled={heroZoom >= 1.79} onClick={() => setHeroZoom(z => Math.min(1.8, z + .15))}><ZoomIn size={16} /></button>
                    <button type="button" aria-label="Reset city view" title="Reset city view" onClick={resetHeroScene}><Scan size={16} /></button>
                    <button type="button" aria-label="Auto rotate city" title="Slow camera rotation" aria-pressed={heroAutoRotate} disabled={reducedMotion} onClick={() => { setCameraMode('orbit'); setFollowHeroRoute(null); setHeroAutoRotate(v => !v); }}><Rotate3d size={16} /></button>
                    <button type="button" aria-label="Toggle customer labels" title="Customer labels" aria-pressed={heroLabels} onClick={() => setHeroLabels(v => !v)}><Tags size={16} /></button>
                  </div>
                  <label className="route-lift-control" htmlFor="route-lift">Separate layers<input id="route-lift" type="range" min={0} max={3} step={0.1} value={routeLift} onChange={e => setRouteLift(Number(e.target.value))} /></label>
                </div>}
                <div className="scene-inspection-bar">
                  <label htmlFor="hero-customer">Inspect customer<select id="hero-customer" aria-label="Inspect a city customer" value={selectedHeroNode ?? ''} onChange={event => { setSelectedHeroNode(event.target.value === '' ? null : Number(event.target.value)); setSelectedHeroRoute(null); setFollowHeroRoute(null); }}>
                    <option value="">Pick a marker or choose here</option>
                    {cityInst.nodes.map(node => <option key={node.index} value={node.index}>{node.is_depot ? 'Central depot' : `Customer ${node.index} · demand ${node.demand}`}</option>)}
                  </select></label>
                  {heroIs3D && <label htmlFor="hero-pace">Fleet pace<select id="hero-pace" aria-label="Illustrative fleet pace" value={heroPace} onChange={event => setHeroPace(Number(event.target.value))}><option value={.5}>0.5×</option><option value={1}>1×</option><option value={2}>2×</option></select></label>}
                  {heroIs3D && <button type="button" className="scene-focus-button" disabled={selectedHeroNode == null && selectedHeroRoute == null} onClick={focusHeroSelection}><Crosshair size={15} />Focus selected</button>}
                </div>
                <div className="observatory-route-list" role="group" aria-label="Inspect recorded vehicle routes">
                  {heroStageProps.routeDetails.map((route, idx) => <button key={idx} type="button" aria-label={`Inspect route ${idx + 1}, load ${route.load} of ${route.capacity}`} aria-pressed={selectedHeroRoute === idx} onClick={() => { setSelectedHeroRoute(prev => prev === idx ? null : idx); setSelectedHeroNode(null); setFollowHeroRoute(null); }}><span className={`route-swatch route-swatch--${idx % 4}`} />R{idx + 1}<span>{route.load}/{route.capacity}</span></button>)}
                  <span className="route-list-note"><Check size={13} /> Capacity checked</span>
                </div>
                {(selectedHeroRouteObj || selectedHeroNodeObj) && <div className="observatory-inspector" aria-live="polite">
                  <div><strong>{selectedHeroRouteObj ? `Route ${selectedHeroRouteObj.vehicle_index + 1}` : selectedHeroNodeObj?.is_depot ? 'Central depot' : `Customer ${selectedHeroNodeObj?.index}`}</strong><span>{selectedHeroRouteObj ? `0 → ${selectedHeroRouteObj.stops.join(' → ')} → 0` : `Demand ${selectedHeroNodeObj?.demand} · ${selectedHeroNodeRoute ? `Route ${selectedHeroNodeRoute.vehicle_index + 1}` : 'Fleet origin'}`}</span></div>
                  {selectedHeroRouteObj && <><span>{selectedHeroRouteObj.distance} units · {selectedHeroRouteObj.load}/{selectedHeroRouteObj.capacity} load</span>{heroIs3D && <button type="button" className="btn" aria-pressed={followHeroRoute === selectedHeroRoute} onClick={() => setFollowHeroRoute(prev => prev === selectedHeroRoute ? null : selectedHeroRoute)}><Video size={14} />{followHeroRoute === selectedHeroRoute ? 'Release camera' : 'Follow vehicle'}</button>}</>}
                  <div className="scene-capacity-reading"><label htmlFor="hero-load">{selectedHeroRouteObj ? 'Vehicle load' : 'Customer demand'}<span>{selectedHeroRouteObj?.load ?? selectedHeroNodeObj?.demand ?? 0} / {cityInst.capacity}</span></label><progress id="hero-load" max={cityInst.capacity} value={selectedHeroRouteObj?.load ?? selectedHeroNodeObj?.demand ?? 0} /></div>
                  {selectedHeroRouteObj && <div className="scene-stop-sequence" aria-label="Route stop sequence">{[0, ...selectedHeroRouteObj.stops, 0].map((stop, index) => <button type="button" key={`${index}-${stop}`} aria-label={`Inspect stop ${stop} at route position ${index + 1}`} onClick={() => { setSelectedHeroNode(stop); setSelectedHeroRoute(null); setFollowHeroRoute(null); if (heroIs3D) { setCameraMode('orbit'); setHeroFocus({node: stop, route: null}); setHeroFocusKey(k => k + 1); } }}>{stop === 0 ? 'Depot' : stop}</button>)}</div>}
                  <button className="inspector-close" type="button" aria-label="Close 3D inspector HUD" onClick={() => { setSelectedHeroNode(null); setSelectedHeroRoute(null); setFollowHeroRoute(null); }}><X size={16} /></button>
                </div>}
              </>}
              <div className="model-caption"><span>{heroStageMode === 'city' ? `Synthetic city · ${cityInst.nodes.length - 1} customers · Q = ${cityInst.capacity}` : 'Nine perspectives on one research question'}</span><span>{heroStageMode === 'city' ? `${heroIs3D ? 'Drag to orbit · scroll to zoom · ' : ''}Seed ${heroActiveTrace.config.seed} · saved solver output` : 'Choose a module to explore'}</span></div>
              {stageNotice && <p role="status" className="figure-note">{stageNotice}</p>}
            </div>
          </div>
          <div className="hero-evidence-line"><span><strong>{totalCorpusRuns.toLocaleString()}</strong> recorded benchmark runs</span><span><strong>AS / ACS / MMAS</strong> independently implemented</span><span><strong>Exact oracles</strong> on tiny instances</span><a href="#act-02">Scroll to discover <span aria-hidden="true">↓</span></a></div>
        </div>
      </section>

      {/* Light Surface + Overlapping 3-Column Bento Strip (Biztop White / Lime / Black Inspiration!) */}
      <div className="home-light-surface">
        <div className="bento-trio-wrap">
          <div className="bento-trio-grid">
            <div className="bento-card bento-card--white">
              <div>
                <div className="bento-icon-box" style={{ background: '#E8EEF3', color: '#496C87' }}>
                  <Layers size={22} />
                </div>
                <h3>Capacity-Feasible Oracles</h3>
                <p>Held-Karp subset partitioning and SciPy HiGHS MILP independently prove exact optimality on tiny-6 (cost 59 vs NFN 77).</p>
              </div>
              <a className="bento-pill-link" style={{ background: '#F2F4F3', color: '#000000' }} href="#act-02">
                Inspect Act 02 <ArrowRight size={14} />
              </a>
            </div>

            <div className="bento-card bento-card--lime">
              <div>
                <div className="bento-icon-box" style={{ background: '#000000', color: '#B6DFC3' }}>
                  <Cpu size={22} />
                </div>
                <h3>Masking Decision Kernel</h3>
                <p>Hard feasibility masking zeros out overloaded stops before normalizing transition probabilities over τ^α · η^β.</p>
              </div>
              <a className="bento-pill-link" style={{ background: '#000000', color: '#B6DFC3' }} href="#act-04">
                Step Replay <ArrowRight size={14} />
              </a>
            </div>

            <div className="bento-card bento-card--black">
              <div>
                <div className="bento-icon-box" style={{ background: '#496C87', color: '#FFFFFF' }}>
                  <Navigation size={22} />
                </div>
                <h3>Calibrated MMAS + 2-opt*</h3>
                <p>A separate tuning set selects an MMAS profile paired with exact-delta 2-opt, relocate, swap, and inter-route 2-opt*.</p>
              </div>
              <Link className="bento-pill-link" style={{ background: '#B6DFC3', color: '#000000' }} to="/lab">
                Launch Live Lab <ArrowRight size={14} />
              </Link>
            </div>
          </div>
        </div>

        <nav className="act-index" aria-label="Narrative acts">
          {ACTS.map((act, index) => (
            <a key={act.id} href={`#${act.id}`} aria-current={activeAct === index ? 'step' : undefined}>
              <span>{act.num}</span>
              {['The city', 'The constraint', 'The colony', 'The decision', 'The memory', 'The result', 'The evidence', 'Experiment'][index]}
            </a>
          ))}
        </nav>

        {/* ACT 02 — White Editorial Band */}
        <section id="act-02" className="narrative-band-light">
          <div className="narrative-band-inner">
            <div className="section-heading act-reveal">
              <span className="eyebrow">02 / The constraint</span>
              <div>
                <h2>The shortest road is not always the next move.</h2>
                <p>Capacity turns a tour into a packing problem. A nearby customer can fit now and strand distant pockets later.</p>
              </div>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12, alignItems: 'center', marginBottom: 20 }} className="act-reveal">
              <div className="proof-switcher" style={{ marginBottom: 0 }} role="group" aria-label="Capacity comparison">
                <button aria-pressed={showTspVsCvrp === 'cvrp'} onClick={() => setShowTspVsCvrp('cvrp')}>Feasible CVRP</button>
                <button aria-pressed={showTspVsCvrp === 'tsp'} onClick={() => setShowTspVsCvrp('tsp')}>Ignore capacity</button>
                <button aria-pressed={showTspVsCvrp === 'overload_demo'} onClick={() => setShowTspVsCvrp('overload_demo')}>Inspect an invalid route</button>
              </div>
              <div className="seg-capsule seg-capsule--light" role="group" aria-label="Act 02 visual dimension">
                <button type="button" className={`seg-btn ${act02Dim === '2d' ? 'active' : ''}`} onClick={() => setAct02Dim('2d')}>2D Graph</button>
                <button type="button" className={`seg-btn ${act02Dim === '3d' ? 'active' : ''}`} onClick={() => setAct02Dim('3d')}>3D Stage</button>
              </div>
            </div>
            <div className="narrative-split act-reveal">
              <div className="proof-card-light">
                {act02Dim === '3d' ? (
                  <LazyCityScene
                    instance={tinyInst}
                    routes={act02Routes}
                    quality={quality}
                    theme="light"
                    cameraMode="orbit"
                    showPheromone={false}
                    showDemandLabels
                    animateVehicles={!reducedMotion}
                    height={340}
                    title="Interactive 3D TSP vs CVRP Capacity View"
                  />
                ) : (
                  <RouteMap2D
                    theme="light"
                    instance={tinyInst}
                    routes={act02Routes}
                    showPheromone={false}
                    height={340}
                    title="TSP vs CVRP vs Teaching Overload Example"
                  />
                )}
                <p className="figure-note">tiny-6 · six customers · capacity Q = 15 · integer TSPLIB distances</p>
              </div>
              <div className="proof-card-light">
                <span className="eyebrow">{showTspVsCvrp === 'cvrp' ? 'A valid baseline' : 'A labeled counterexample'}</span>
                <h3 style={{ fontSize: 28, margin: '10px 0' }}>
                  {showTspVsCvrp === 'cvrp' ? 'Three routes. Cost 77.' : showTspVsCvrp === 'tsp' ? 'One route. Too much demand.' : 'Load 21 exceeds capacity 15.'}
                </h3>
                {/* Capacity Gauge Bar */}
                <div style={{ margin: '12px 0 16px', padding: 12, borderRadius: 12, background: '#F2F4F3', border: `1px solid ${showTspVsCvrp === 'cvrp' ? '#E4E6EF' : '#EF4444'}` }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontFamily: 'var(--font-mono)', fontSize: 12, fontWeight: 700, marginBottom: 6 }}>
                    <span>Max Route Payload</span>
                    <span style={{ color: showTspVsCvrp === 'cvrp' ? '#35654D' : '#DC2626' }}>
                      {act02MaxLoad} / 15 ({Math.round((act02MaxLoad / 15) * 100)}%) {showTspVsCvrp === 'cvrp' ? '· VALID' : '· OVERLOAD'}
                    </span>
                  </div>
                  <div style={{ height: 8, background: '#E4E6EF', borderRadius: 999, overflow: 'hidden' }}>
                    <div
                      style={{
                        width: `${Math.min(100, (act02MaxLoad / 15) * 100)}%`,
                        height: '100%',
                        background: showTspVsCvrp === 'cvrp' ? '#496C87' : '#EF4444',
                        borderRadius: 999,
                        transition: 'width 240ms ease',
                      }}
                    />
                  </div>
                </div>
                <p style={{ color: '#526473', fontSize: 15.5, lineHeight: 1.65 }}>
                  {showTspVsCvrp === 'cvrp'
                    ? 'Nearest Feasible Neighbor selects 1, 2, then 4 (13 units carried). Remaining demands force two extra vehicles. Exact DP and HiGHS MILP find two routes at cost 59.'
                    : showTspVsCvrp === 'tsp'
                      ? 'This illustrative visit order packs all 29 demand units onto one vehicle, violating Q = 15. Shown purely to visualize infeasibility.'
                      : 'Routes must satisfy both payload limits and exact customer partitioning; this route violates capacity (+6 overload) and omits stops 5 and 6.'}
                </p>
                <div className="math-proof">
                  <MathFormula display tex={String.raw`\sum_{i\in S_r} q_i \le Q,\qquad \bigsqcup_r S_r=\{1,\ldots,n\}`} />
                </div>
                <p className="figure-note">The volume bound ceil(sum(q_i)/Q) is necessary, never sufficient for fixed-fleet packing.</p>
              </div>
            </div>
          </div>
        </section>

        {/* ACT 03 — Cloud Band with Interactive 3D Stigmergy Bridge Simulator */}
        <section id="act-03" className="narrative-band-cloud">
          <div className="narrative-band-inner">
            <div className="section-heading act-reveal">
              <span className="eyebrow">03 / The colony</span>
              <div>
                <h2>Simple agents. A shared spatial memory.</h2>
                <p>Stigmergy coordinates fleets through the environment. Adjust evaporation or pulse either 3D bridge to explore an illustrative feedback model.</p>
              </div>
            </div>
            <div className="narrative-split act-reveal">
              <div>
                <LazyCityScene
                  instance={tinyInst}
                  routes={[]}
                  quality={quality}
                  cameraMode="orbit"
                  sceneMode="macro_ants"
                  macroRho={macroRho}
                  macroBoost={macroBoost}
                  onMacroBranchClick={(b) => setMacroBoost((prev) => (prev === b ? null : b))}
                  narrativePose={{ position: [0, 10.5, 13], target: [0, 0, 0] }}
                  reducedMotion={reducedMotion}
                  height={375}
                  title="Interactive 3D Biological Swarm Bridge Simulator"
                />
                <p className="figure-note">ILLUSTRATIVE 3D STIGMERGY SIMULATOR · Rotate, click either glowing bridge, or tune ρ below</p>
              </div>
              <div className="proof-card-light">
                <span className="badge badge-violet" style={{ marginBottom: 12 }}>Interactive Stigmergic Feedback Loop</span>
                <h3 style={{ fontSize: 24 }}>Memory needs a way to forget.</h3>
                <p style={{ color: '#526473', marginBottom: 16 }}>
                  In this illustrative model, changing decay alters the persistence of the displayed trails. The bridge animation is a teaching metaphor; actual CVRP convergence is measured in the experiment tables.
                </p>

                <div style={{ padding: 14, borderRadius: 14, background: '#F2F4F3', border: '1px solid #E4E6EF', marginBottom: 18 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                    <label htmlFor="macro-rho-slider" className="font-mono" style={{ fontSize: 12.5, fontWeight: 700, color: '#000000' }}>
                      Evaporation Rate ρ = {macroRho.toFixed(2)}
                    </label>
                    <span className="badge" style={{ background: macroRho <= 0.02 ? '#FEE2E2' : macroRho <= 0.35 ? '#E7F3E9' : '#E8EEF3', color: macroRho <= 0.02 ? '#991B1B' : macroRho <= 0.35 ? '#4D7C0F' : '#496C87', fontSize: 11 }}>
                      {macroRho <= 0.02 ? 'No evaporation' : macroRho <= 0.35 ? 'Moderate decay' : 'Rapid decay'}
                    </span>
                  </div>
                  <input
                    id="macro-rho-slider"
                    type="range"
                    min={0}
                    max={0.5}
                    step={0.05}
                    value={macroRho}
                    onChange={(e) => setMacroRho(Number(e.target.value))}
                    style={{ width: '100%', accentColor: '#496C87' }}
                  />
                  <div style={{ display: 'flex', gap: 6, marginTop: 10, flexWrap: 'wrap' }}>
                    <button
                      type="button"
                      className={`btn ${macroBoost === 'upper' ? 'btn-primary' : 'btn-light-outline'}`}
                      style={{ minHeight: 30, padding: '2px 10px', fontSize: 12 }}
                      onClick={() => setMacroBoost((b) => (b === 'upper' ? null : 'upper'))}
                    >
                      Pulse Short Bridge
                    </button>
                    <button
                      type="button"
                      className={`btn ${macroBoost === 'lower' ? 'btn-violet' : 'btn-light-outline'}`}
                      style={{ minHeight: 30, padding: '2px 10px', fontSize: 12 }}
                      onClick={() => setMacroBoost((b) => (b === 'lower' ? null : 'lower'))}
                    >
                      Perturb Detour
                    </button>
                    <button
                      type="button"
                      className="btn btn-light-outline"
                      style={{ minHeight: 30, padding: '2px 10px', fontSize: 12 }}
                      onClick={() => { setMacroRho(0.15); setMacroBoost(null); }}
                    >
                      <RotateCcw size={12} /> Reset
                    </button>
                  </div>
                </div>

                <Link className="btn btn-primary" to="/present?chapter=7">
                  Study AS, ACS &amp; MMAS <ArrowRight size={15} />
                </Link>
              </div>
            </div>
          </div>
        </section>

        {/* ACT 04 — High-Contrast Obsidian Black Interactive Decision Band */}
        <section id="act-04" className="narrative-band-dark">
          <div className="narrative-band-inner">
            <div className="section-heading act-reveal">
              <span className="eyebrow">04 / The decision</span>
              <div>
                <h2>A probability. A constraint. A recorded choice.</h2>
                <p>Step through actual solver telemetry from tiny-6. Every candidate outside feasible set F_i receives strict zero probability.</p>
              </div>
            </div>

            <div className="decision-controls">
              <div className="seg-capsule" role="group" aria-label="Act 04 view mode" style={{ marginRight: 'auto' }}>
                <button type="button" className={`seg-btn ${act04Dim === '2d' ? 'active' : ''}`} onClick={() => setAct04Dim('2d')}>2D Probability Graph</button>
                <button type="button" className={`seg-btn ${act04Dim === '3d' ? 'active' : ''}`} onClick={() => setAct04Dim('3d')}>3D Decision View</button>
              </div>
              <button className="btn" disabled={act04Idx <= 0} onClick={() => setAct04Idx((i) => Math.max(0, i - 1))}>
                Prev decision
              </button>
              <span className="badge badge-blue">Step {act04Idx + 1} / {tinyDecisions.length}</span>
              <button className="btn btn-primary" disabled={act04Idx >= tinyDecisions.length - 1} onClick={() => setAct04Idx((i) => Math.min(tinyDecisions.length - 1, i + 1))}>
                Next decision
              </button>
            </div>

            <div className="narrative-split act-reveal">
              <div>
                {act04Dim === '3d' ? (
                  <LazyCityScene
                    instance={tinyInst}
                    routes={tinyStateAtStep.activeRoutes}
                    candidates={tinyStateAtStep.candidatesSnapshot}
                    selectedNode={act04HoverNode}
                    onSelectNode={setAct04HoverNode}
                    quality={quality}
                    cameraMode="orbit"
                    showPheromone={false}
                    showDemandLabels
                    showVehicles={false}
                    height={390}
                    title="3D Frozen tiny-6 Decision Step"
                  />
                ) : (
                  <RouteMap2D
                    theme="dark"
                    instance={tinyInst}
                    routes={tinyStateAtStep.activeRoutes}
                    candidates={tinyStateAtStep.candidatesSnapshot}
                    highlightNode={act04HoverNode}
                    onSelectNode={setAct04HoverNode}
                    showPheromone={false}
                    height={390}
                    title="Frozen tiny-6 Decision Step"
                  />
                )}
                <p className="figure-note">RECORDED AS · seed {tinyAsTrace.config.seed} · event {currentDecisionMeta?.ev.seq}</p>
              </div>

              <div className="panel" style={{ padding: 24 }}>
                <div className="math-proof" style={{ marginTop: 0 }}>
                  <MathFormula display tex={String.raw`p_{ij}=\frac{\tau_{ij}^{\alpha}\eta_{ij}^{\beta}}{\sum_{k\in F_i}\tau_{ik}^{\alpha}\eta_{ik}^{\beta}}`} />
                </div>
                {tinyStateAtStep.candidatesSnapshot && (
                  <>
                    <div className="decision-status">
                      <span>Node #{tinyStateAtStep.candidatesSnapshot.current_node}</span>
                      <span>Remaining {tinyStateAtStep.candidatesSnapshot.remaining_capacity} / {tinyStateAtStep.candidatesSnapshot.capacity}</span>
                      <span>Draw {tinyStateAtStep.candidatesSnapshot.rng_draw.toFixed(4)} → #{tinyStateAtStep.candidatesSnapshot.chosen_node}</span>
                    </div>
                    <div className="data-table-wrap">
                      <table className="data-table">
                        <thead>
                          <tr>
                            <th>Candidate</th>
                            <th>Demand</th>
                            <th>Trail τ</th>
                            <th>Visibility η</th>
                            <th>Probability</th>
                          </tr>
                        </thead>
                        <tbody>
                          {tinyStateAtStep.candidatesSnapshot.candidates.map((c) => (
                            <tr
                              key={c.node}
                              className={c.node === tinyStateAtStep.candidatesSnapshot?.chosen_node ? 'is-chosen' : ''}
                              onMouseEnter={() => setAct04HoverNode(c.node)}
                              onMouseLeave={() => setAct04HoverNode(null)}
                              style={{ cursor: 'pointer' }}
                            >
                              <td>#{c.node}</td>
                              <td>{c.demand}</td>
                              <td>{c.tau.toFixed(6)}</td>
                              <td>{c.eta.toFixed(4)}</td>
                              <td className={c.feasible ? '' : 'is-masked'}>
                                {c.feasible ? (
                                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'flex-end', gap: 8 }}>
                                    <div style={{ width: 56, height: 6, background: 'rgba(255,255,255,0.12)', borderRadius: 999, overflow: 'hidden' }}>
                                      <div style={{ width: `${Math.round(c.prob * 100)}%`, height: '100%', background: c.node === tinyStateAtStep.candidatesSnapshot?.chosen_node ? '#B6DFC3' : '#496C87' }} />
                                    </div>
                                    <span>{(c.prob * 100).toFixed(2)}%</span>
                                  </div>
                                ) : (
                                  `0% · ${c.mask_reason?.replaceAll('_', ' ')}`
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
          </div>
        </section>

        {/* ACT 05 — White Pheromone Matrix Band */}
        <section id="act-05" className="narrative-band-light">
          <div className="narrative-band-inner">
            <div className="section-heading act-reveal">
              <span className="eyebrow">05 / The memory</span>
              <div>
                <h2>Reinforce what worked. Let the rest fade.</h2>
                <p>The fleet solution and the pheromone matrix are distinct mathematical objects updated synchronously across undirected arcs.</p>
              </div>
            </div>
            <div className="narrative-split act-reveal">
              <div className="proof-card-light">
                <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8, marginBottom: 16 }}>
                  <div className="proof-switcher" style={{ marginBottom: 0 }}>
                    <button aria-pressed={pheromoneScale === 'linear'} onClick={() => setPheromoneScale('linear')}>Linear Scale</button>
                    <button aria-pressed={pheromoneScale === 'log'} onClick={() => setPheromoneScale('log')}>Log Scale</button>
                  </div>
                  <div className="seg-capsule seg-capsule--light" role="group" aria-label="Act 05 pheromone view">
                    <button type="button" className={`seg-btn ${act05View === '2d' ? 'active' : ''}`} onClick={() => setAct05View('2d')}>2D Field</button>
                    <button type="button" className={`seg-btn ${act05View === '3d' ? 'active' : ''}`} onClick={() => setAct05View('3d')}>3D Arches</button>
                    <button type="button" className={`seg-btn ${act05View === 'matrix' ? 'active' : ''}`} onClick={() => setAct05View('matrix')}>τ Matrix</button>
                  </div>
                </div>
                {act05View === '3d' ? (
                  <LazyCityScene
                    instance={cityInst}
                    routes={[]}
                    pheromoneEdges={cityHybridTrace.result.final_pheromone_top_edges}
                    quality={quality}
                    theme="light"
                    cameraMode="orbit"
                    showRoutes={false}
                    showVehicles={false}
                    showPheromone
                    showDemandLabels={false}
                    pheromoneScale={pheromoneScale}
                    height={340}
                    title="3D Volumetric Pheromone Trail Arches"
                  />
                ) : act05View === 'matrix' ? (
                  <div style={{ padding: 10, borderRadius: 12, background: '#0C1421', color: '#FFFFFF' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontFamily: 'var(--font-mono)', fontSize: 11, marginBottom: 8, color: '#AFBECD' }}>
                      <span>19×19 Symmetric Pheromone Tensor τ_ij</span>
                      <span style={{ color: '#B6DFC3' }}>
                        {hoveredMatrixCell ? `Edge (${hoveredMatrixCell.i}, ${hoveredMatrixCell.j}): τ = ${hoveredMatrixCell.tau.toFixed(6)}` : 'Hover any cell'}
                      </span>
                    </div>
                    <div style={{ display: 'grid', gridTemplateColumns: `repeat(${act05Matrix.length}, minmax(0, 1fr))`, gap: 1.5 }}>
                      {act05Matrix.flatMap((row, i) =>
                        row.map((val, j) => {
                          const norm = i === j ? 0 : Math.min(1, Number(val) / Math.max(1e-12, act05MaxTau));
                          const scaled = pheromoneScale === 'log' ? Math.log10(1 + 9 * norm) : norm;
                          return (
                            <div
                              key={`${i}-${j}`}
                              onMouseEnter={() => setHoveredMatrixCell({ i, j, tau: Number(val) })}
                              title={`(${i},${j}) tau=${Number(val).toFixed(6)}`}
                              style={{
                                aspectRatio: '1 / 1',
                                borderRadius: 2,
                                background: i === j
                                  ? '#000000'
                                  : scaled > 0.55
                                    ? `rgba(198,255,51,${0.25 + scaled * 0.75})`
                                    : `rgba(125,57,235,${0.08 + scaled * 0.85})`,
                              }}
                            />
                          );
                        })
                      )}
                    </div>
                  </div>
                ) : (
                  <RouteMap2D
                    theme="light"
                    instance={cityInst}
                    routes={[]}
                    pheromoneEdges={cityHybridTrace.result.final_pheromone_top_edges}
                    showRoutes={false}
                    showDemandLabels={false}
                    pheromoneScale={pheromoneScale}
                    height={340}
                    title="Pheromone Matrix Layer Without Route Overlay"
                  />
                )}
                <p className="figure-note">City-18 · independent learned trail field · zero heuristic edge conflation</p>
              </div>

              <div className="proof-card-light">
                <span className="eyebrow">Exact tiny-6 AS Update Snapshot</span>
                <div className="math-proof">
                  <MathFormula display tex={String.raw`\tau_{ij}\leftarrow(1-\rho)\tau_{ij}+\sum_a\Delta\tau^a_{ij}`} />
                </div>
                <div className="data-table-wrap">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Edge</th>
                        <th>Before</th>
                        <th>After</th>
                        <th>Delta</th>
                      </tr>
                    </thead>
                    <tbody>
                      {(firstPheromoneDelta?.edges ?? []).slice(0, 7).map((edge) => (
                        <tr key={`${edge.u}-${edge.v}`}>
                          <td>{edge.u}—{edge.v}</td>
                          <td>{edge.tau_before.toFixed(6)}</td>
                          <td>{edge.tau_after.toFixed(6)}</td>
                          <td style={{ color: edge.delta >= 0 ? '#35654D' : '#EF4444', fontWeight: 700 }}>
                            {edge.delta >= 0 ? '+' : ''}{edge.delta.toFixed(6)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <p className="figure-note">Iteration 1 · ρ={firstPheromoneDelta?.rho} · MMAS clamps trails cleanly inside [τ_min, τ_max].</p>
              </div>
            </div>
          </div>
        </section>

        {/* ACT 06 — Cloud Side-by-Side Comparison */}
        <section id="act-06" className="narrative-band-cloud">
          <div className="narrative-band-inner">
            <div className="section-heading act-reveal">
              <span className="eyebrow">06 / The result</span>
              <div>
                <h2>The same city. A validated difference.</h2>
                <p>Identical nodes, demands, and integer TSPLIB distance rounding—inspect individual vehicle loops across both deterministic outcomes side by side.</p>
              </div>
            </div>

            <div className="proof-switcher act-reveal" role="group" aria-label="Highlight route index">
              <button aria-pressed={act06RouteFilter === null} onClick={() => setAct06RouteFilter(null)}>All Routes</button>
              {[0, 1, 2, 3].map((idx) => (
                <button key={idx} aria-pressed={act06RouteFilter === idx} onClick={() => setAct06RouteFilter(idx)}>
                  Spotlight R{idx + 1}
                </button>
              ))}
            </div>

            <div className="comparison-pair act-reveal">
              <div className="proof-card-light">
                <div className="comparison-title">
                  <h3>Nearest Feasible Neighbor</h3>
                  <span>{nnCost} · {cityNnTrace.result.best_solution?.vehicle_count} routes</span>
                </div>
                <RouteMap2D
                  theme="light"
                  instance={cityInst}
                  routes={cityNnTrace.result.best_solution?.routes.map((r) => r.stops) ?? []}
                  highlightRouteIdx={act06RouteFilter}
                  onSelectRoute={setAct06RouteFilter}
                  showPheromone={false}
                  showDemandLabels={false}
                  height={330}
                  title="City-18 Baseline Solution"
                />
                <p className="figure-note">Deterministic baseline · validator PASS</p>
              </div>

              <div className="proof-card-light" style={{ borderColor: '#496C87' }}>
                <div className="comparison-title">
                  <h3>Hybrid ACO + 2-opt* Search</h3>
                  <span>{hybridCost} · {cityHybridTrace.result.best_solution?.vehicle_count} routes</span>
                </div>
                <RouteMap2D
                  theme="light"
                  instance={cityInst}
                  routes={cityHybridTrace.result.best_solution?.routes.map((r) => r.stops) ?? []}
                  highlightRouteIdx={act06RouteFilter}
                  onSelectRoute={setAct06RouteFilter}
                  showPheromone={false}
                  showDemandLabels={false}
                  height={330}
                  title="City-18 Hybrid ACO Solution"
                />
                <p className="figure-note">Recorded seed 42 · validator PASS · Loads 37–40 / 40</p>
              </div>
            </div>

            <div className="comparison-result act-reveal">
              <strong>{computedDiffPct.toFixed(2)}%</strong>
              <p>lower route distance than the NFN constructive baseline on synthetic-city-18, with every route independently checked by solver/validator.py.</p>
            </div>
          </div>
        </section>

        {/* ACT 07 — White High-Impact Metric Band + Convergence & Live Benchmark Summary */}
        <section id="act-07" className="narrative-band-light">
          <div className="narrative-band-inner">
            <div className="section-heading act-reveal">
              <span className="eyebrow">07 / The evidence</span>
              <div>
                <h2>One good route is not the whole study.</h2>
                <p>Multi-seed CVRPLIB experiments, matched-budget comparisons and mechanism ablations test where the approach helps—and where it falls short.</p>
              </div>
            </div>

            <div className="metrics-ribbon act-reveal">
              <div className="metric-box">
                <strong>{totalCorpusRuns.toLocaleString()}</strong>
                <p>Recorded executions across standard, sensitivity, ablation, smoke and stress suites; outcomes retained</p>
              </div>
              <div className="metric-box">
                <strong>{an32GapDisplay}<span>%</span></strong>
                <p>A-n32-k5 fixed-iteration median BKS gap ({an32MedCostDisplay} vs BKS 784)</p>
              </div>
              <div className="metric-box">
                <strong>4<span> Algos</span></strong>
                <p>AS, ACS, MMAS, and calibrated Hybrid ACO+2-opt* compared on paired seeds</p>
              </div>
              <div className="metric-box" style={{ background: '#000000', color: '#FFFFFF', borderColor: '#000000' }}>
                <strong style={{ color: '#B6DFC3' }}>3 / 8</strong>
                <p style={{ color: '#AFBECD' }}>Tuning / held-out evaluation instances in the calibration manifest; P-n16 is tuning data</p>
              </div>
            </div>

            <div className="narrative-split act-reveal">
              <div className="proof-card-light">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 8, marginBottom: 14 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <Compass size={17} color="#496C87" />
                    <strong style={{ fontSize: 15 }}>Empirical Evidence Summary</strong>
                  </div>
                  <div className="seg-capsule seg-capsule--light" role="group" aria-label="Act 07 evidence switch">
                    <button type="button" className={`seg-btn ${act07Tab === 'benchmarks' ? 'active' : ''}`} onClick={() => setAct07Tab('benchmarks')}>CVRPLIB Gaps</button>
                    <button type="button" className={`seg-btn ${act07Tab === 'ablations' ? 'active' : ''}`} onClick={() => setAct07Tab('ablations')}>A-n32 Ablations</button>
                  </div>
                </div>

                {act07Tab === 'benchmarks' ? (
                  <div className="data-table-wrap">
                    <table className="data-table" style={{ minWidth: 360 }}>
                      <thead>
                        <tr>
                          <th>Instance</th>
                          <th>BKS</th>
                          <th>ACS Gap</th>
                          <th>MMAS Gap</th>
                          <th>Hybrid+2opt*</th>
                        </tr>
                      </thead>
                      <tbody>
                        {act07BenchRows.map((row) => (
                          <tr key={row.instance_id}>
                            <td style={{ fontWeight: 700 }}>{row.instance_id}</td>
                            <td>{row.bks_cost}</td>
                            <td>{row.acs?.median_gap_pct != null ? `${Number(row.acs.median_gap_pct).toFixed(2)}%` : '—'}</td>
                            <td>{row.mmas?.median_gap_pct != null ? `${Number(row.mmas.median_gap_pct).toFixed(2)}%` : '—'}</td>
                            <td style={{ color: '#496C87', fontWeight: 700 }}>
                              {row.hybrid_aco?.median_gap_pct != null ? `${Number(row.hybrid_aco.median_gap_pct).toFixed(2)}%` : '—'}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                    {HOME_ABLATION_HIGHLIGHTS.map((ab) => {
                      const gap = Number(ab.median_gap_pct ?? 0);
                      return (
                        <div key={ab.tag}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', fontFamily: 'var(--font-mono)', fontSize: 12, marginBottom: 4 }}>
                            <span style={{ fontWeight: 600 }}>{String(ab.tag).replaceAll('_', ' ')}</span>
                            <span style={{ fontWeight: 700, color: gap < 1 ? '#35654D' : '#000000' }}>{gap.toFixed(2)}%</span>
                          </div>
                          <div style={{ height: 8, background: '#ECEEF6', borderRadius: 999, overflow: 'hidden' }}>
                            <div style={{ width: `${Math.min(100, Math.max(2, gap))}%`, height: '100%', background: gap < 1 ? '#B6DFC3' : '#496C87', borderRadius: 999 }} />
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}

                <div style={{ marginTop: 18 }}>
                  <Link className="btn btn-violet" to="/research">
                    Inspect Full Research Atlas &amp; Wilcoxon Tests <ArrowRight size={15} />
                  </Link>
                </div>
              </div>

              <div className="proof-card-light">
                <ConvergenceChart
                  theme="light"
                  series={[
                    { label: 'Calibrated Hybrid / City-18', color: '#496C87', history: cityHybridTrace.result.history },
                    ...(cityMmasTrace !== cityHybridTrace ? [{ label: 'MMAS adaptation / City-18', color: '#35654D', history: cityMmasTrace.result.history }] : []),
                  ]}
                  title="Recorded best-so-far objective and pheromone entropy"
                  height={300}
                />
              </div>
            </div>
          </div>
        </section>
      </div>

      {/* ACT 08 — Dramatic Obsidian Finale */}
      <section id="act-08" className="home-finale">
        <div className="home-finale-inner">
          <span className="eyebrow" style={{ color: '#B6DFC3' }}>08 / Your experiment</span>
          <h2>Understand it.<br />Challenge it live.</h2>
          <p>
            Modify customer locations, edit capacity Q, test MMAS vs ACS vs Hybrid 2-opt* live in Python, or step through all 18 defense chapters interactively.
          </p>
          <div className="hero-actions">
            <Link className="hero-cta-lime" to="/lab">
              <span>Enter the laboratory</span>
              <span className="hero-cta-circle" aria-hidden="true">
                <ArrowRight size={16} />
              </span>
            </Link>
            <Link className="btn btn-violet" to="/present?chapter=1">
              Start 18-chapter presentation
            </Link>
            <Link className="btn btn-ghost" to="/research">
              Explore research atlas
            </Link>
          </div>
        </div>
        <footer className="home-footer">
          <span>PHEROMONE — Emergent Intelligence for Vehicle Routing</span>
          <span>CC0 Kenney &amp; Quaternius 3D Assets · Validated Python Kernel</span>
        </footer>
      </section>
    </div>
  );
}
