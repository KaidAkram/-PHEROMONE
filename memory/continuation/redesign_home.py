from pathlib import Path

path = Path('web/src/pages/HomePage.tsx')
s = path.read_text(encoding='utf-8')
s = s.replace('Navigation, Pause, Play, RotateCcw, Video, X', 'Navigation, Pause, Play, RotateCcw, Video, X, Maximize2, Eye, Box, Check')
s = s.replace("  const containerRef = useRef<HTMLDivElement | null>(null);", """  const containerRef = useRef<HTMLDivElement | null>(null);
  const stageRef = useRef<HTMLDivElement | null>(null);
  const [showArchitecture, setShowArchitecture] = useState(true);
  const [showTrails, setShowTrails] = useState(false);
  const [routeLift, setRouteLift] = useState(0);
  const [stageNotice, setStageNotice] = useState('');""")
s = s.replace("getOfflineTrace('city_mmas_benchmark') ?? cityHybridTrace", "getOfflineTrace('city_mmas_benchmark')!")
s = s.replace('  const actSpec = ACTS[activeAct] ?? ACTS[0];\n', '')
start = s.index('  const heroStageProps = useMemo(() => {')
end = s.index('  const nnCost =', start)
s = s[:start] + """  const heroStageProps = useMemo(() => ({
    instance: cityInst,
    routes: heroActiveTrace.result.best_solution?.routes.map((r) => r.stops) ?? [],
    routeDetails: heroActiveTrace.result.best_solution?.routes ?? [],
    pheromoneEdges: heroSolverMode === 'nfn' ? [] : heroActiveTrace.result.final_pheromone_top_edges,
  }), [cityInst, heroActiveTrace, heroSolverMode]);

""" + s[end:]
s = s.replace('const computedDiffPct = nnCost > 0 ? ((nnCost - heroCost) / nnCost) * 100 : 0;', 'const computedDiffPct = nnCost > 0 ? ((nnCost - hybridCost) / nnCost) * 100 : 0;\n  const heroDiffPct = nnCost > 0 ? ((nnCost - heroCost) / nnCost) * 100 : 0;')
start = s.index('      {/* Dark Obsidian')
end = s.index('      {/* Light Surface', start)
hero = '''      <section id="act-01" className="home-hero-band">
        <div className="home-hero-inner">
          <div className="hero-topline">
            <span className="hero-pill-badge">A study in emergent intelligence</span>
            <span className="hero-edition">ORIGINAL PYTHON KERNEL / INTERACTIVE RESEARCH ATLAS</span>
          </div>
          <div className="hero-composition">
            <div className="hero-intro act-reveal">
              <span className="hero-pretitle">PHEROMONE / VEHICLE ROUTING</span>
              <h1>Small decisions.<br />Collective<br /><span>intelligence.</span></h1>
              <p>How does a colony find order in a city?<br />Explore the mathematics of ant colony optimization, one feasible route at a time.</p>
              <div className="hero-actions">
                <Link className="hero-cta-lime" to="/present?chapter=1">Explore the story</Link>
                <Link className="hero-secondary-link" to="/lab">Open the laboratory</Link>
              </div>
              <div className="hero-thesis-note"><span className="thesis-line" /><span>Decentralized search. Shared memory.<br />Independently verified solutions.</span></div>
            </div>

            <div className="hero-model-card" ref={stageRef}>
              <div className="observatory-title"><div><span className="observatory-symbol" aria-hidden="true">⌘</span><span>THE ROUTING OBSERVATORY</span></div><span>Recorded experiment</span></div>
              <div className="observatory-viewport">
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
                    sceneMode="city"
                    narrativePose={{ position: [20, 22, 25], target: [0, 0, 0] }}
                    showCityDecoration={showArchitecture}
                    showVehicles
                    showRoutes
                    showPheromone={showTrails && heroSolverMode !== 'nfn'}
                    showDemandLabels={selectedHeroNode != null}
                    routeLift={routeLift}
                    animateVehicles={heroFleetPlaying}
                    reducedMotion={reducedMotion}
                    height="100%"
                    title="PHEROMONE Hero City Miniature"
                  />
                  <div className="observatory-coordinate" aria-hidden="true">N<br /><span>│</span></div>
                  <div className="observatory-result" aria-live="polite"><span>{heroSolverMode === 'nfn' ? 'NEAREST FEASIBLE NEIGHBOR' : heroSolverMode === 'mmas' ? 'MAX–MIN ANT SYSTEM' : 'HYBRID MMAS + LOCAL SEARCH'}</span><strong>{heroCost}<small>distance units</small></strong><span>{heroDiffPct > 0 ? `${heroDiffPct.toFixed(1)}% below greedy baseline` : 'Constructive baseline'} · {heroStageProps.routes.length} routes</span></div>
                  <div className="observatory-scene-tools">
                    <button type="button" aria-label={heroFleetPlaying ? 'Pause 3D fleet animation' : 'Play 3D fleet animation'} aria-pressed={!heroFleetPlaying} onClick={() => setHeroFleetPlaying(p => !p)}>{heroFleetPlaying ? <Pause size={16} /> : <Play size={16} />}</button>
                    <button type="button" aria-label="Toggle city architecture" aria-pressed={showArchitecture} onClick={() => setShowArchitecture(p => !p)}><Box size={16} /></button>
                    <button type="button" aria-label="Toggle pheromone trails" disabled={heroSolverMode === 'nfn'} aria-pressed={showTrails && heroSolverMode !== 'nfn'} onClick={() => setShowTrails(p => !p)}><Eye size={16} /></button>
                    <button type="button" aria-label="Expand 3D observatory fullscreen" onClick={() => {
                      if (document.fullscreenElement) { void document.exitFullscreen(); return; }
                      if (stageRef.current?.requestFullscreen) void stageRef.current.requestFullscreen().catch(() => setStageNotice('Fullscreen is unavailable in this browser.'));
                      else setStageNotice('Fullscreen is unavailable in this browser.');
                    }}><Maximize2 size={16} /></button>
                  </div>
                </> : <SpatialMatrixNav mode={heroStageMode === 'matrix2d' ? '2d' : '3d'} />}
              </div>

              <div className="model-controls">
                <div className="seg-capsule" role="group" aria-label="Hero Spatial Mode Switcher">
                  {([['city', 'City 3D'], ['matrix3d', '3D Matrix'], ['matrix2d', '2D Grid']] as const).map(([key, label]) => <button key={key} type="button" className={`seg-btn ${heroStageMode === key ? 'active' : ''}`} aria-pressed={heroStageMode === key} onClick={() => setHeroStageMode(key)}>{label}</button>)}
                </div>
                {heroStageMode === 'city' && <div className="model-views" role="group" aria-label="Hero 3D solver solution switcher">
                  {([['hybrid', 'Hybrid'], ['mmas', 'MMAS'], ['nfn', 'Greedy NFN']] as const).map(([key, label]) => <button key={key} type="button" aria-pressed={heroSolverMode === key} onClick={() => { setHeroSolverMode(key); setSelectedHeroRoute(null); setSelectedHeroNode(null); setFollowHeroRoute(null); }}>{label}</button>)}
                </div>}
              </div>
              {heroStageMode === 'city' && <>
                <div className="observatory-settings">
                  <div className="model-views" role="group" aria-label="Camera view">{(['narrative', 'orbit', 'overhead'] as CameraMode[]).map(mode => <button key={mode} type="button" aria-pressed={cameraMode === mode && followHeroRoute == null} onClick={() => { setFollowHeroRoute(null); setCameraMode(mode); }}>{mode === 'narrative' ? 'Perspective' : mode === 'orbit' ? 'Drag to orbit' : 'Plan view'}</button>)}</div>
                  <label className="route-lift-control" htmlFor="route-lift">Separate layers<input id="route-lift" type="range" min={0} max={3} step={0.1} value={routeLift} onChange={e => setRouteLift(Number(e.target.value))} /></label>
                </div>
                <div className="observatory-route-list" role="group" aria-label="Inspect recorded vehicle routes">
                  {heroStageProps.routeDetails.map((route, idx) => <button key={idx} type="button" aria-label={`Inspect route ${idx + 1}, load ${route.load} of ${route.capacity}`} aria-pressed={selectedHeroRoute === idx} onClick={() => { setSelectedHeroRoute(prev => prev === idx ? null : idx); setSelectedHeroNode(null); setFollowHeroRoute(null); }}><span className={`route-swatch route-swatch--${idx % 4}`} />R{idx + 1}<span>{route.load}/{route.capacity}</span></button>)}
                  <span className="route-list-note"><Check size={13} /> Capacity checked</span>
                </div>
                {(selectedHeroRouteObj || selectedHeroNodeObj) && <div className="observatory-inspector" aria-live="polite">
                  <div><strong>{selectedHeroRouteObj ? `Route ${selectedHeroRouteObj.vehicle_index + 1}` : selectedHeroNodeObj?.is_depot ? 'Central depot' : `Customer ${selectedHeroNodeObj?.index}`}</strong><span>{selectedHeroRouteObj ? `0 → ${selectedHeroRouteObj.stops.join(' → ')} → 0` : `Demand ${selectedHeroNodeObj?.demand} · ${selectedHeroNodeRoute ? `Route ${selectedHeroNodeRoute.vehicle_index + 1}` : 'Fleet origin'}`}</span></div>
                  {selectedHeroRouteObj && <><span>{selectedHeroRouteObj.distance} units · {selectedHeroRouteObj.load}/{selectedHeroRouteObj.capacity} load</span><button type="button" className="btn" aria-pressed={followHeroRoute === selectedHeroRoute} onClick={() => setFollowHeroRoute(prev => prev === selectedHeroRoute ? null : selectedHeroRoute)}><Video size={14} />{followHeroRoute === selectedHeroRoute ? 'Release camera' : 'Follow vehicle'}</button></>}
                  <button className="inspector-close" type="button" aria-label="Close 3D inspector HUD" onClick={() => { setSelectedHeroNode(null); setSelectedHeroRoute(null); setFollowHeroRoute(null); }}><X size={16} /></button>
                </div>}
              </>}
              <div className="model-caption"><span>{heroStageMode === 'city' ? `Synthetic city · ${cityInst.nodes.length - 1} customers · Q = ${cityInst.capacity}` : 'Nine perspectives on one research question'}</span><span>{heroStageMode === 'city' ? `Seed ${heroActiveTrace.config.seed} · saved solver output` : 'Choose a module to explore'}</span></div>
              {stageNotice && <p role="status" className="figure-note">{stageNotice}</p>}
            </div>
          </div>
          <div className="hero-evidence-line"><span><strong>{totalCorpusRuns.toLocaleString()}</strong> recorded benchmark runs</span><span><strong>AS / ACS / MMAS</strong> independently implemented</span><span><strong>Exact oracles</strong> on tiny instances</span><a href="#act-02">Scroll to discover <span aria-hidden="true">↓</span></a></div>
        </div>
      </section>

'''
s = s[:start] + hero + s[end:]
s = s.replace('Small decisions.', 'Small decisions.')
s = s.replace('Validated experimental runs recorded across standard, ablation, and stress suites', 'Recorded executions across standard, sensitivity, ablation, smoke and stress suites; outcomes retained')
s = s.replace('{totalCorpusRuns.toLocaleString()}<span>+</span>', '{totalCorpusRuns.toLocaleString()}')
s = s.replace('A-n32-k5 held-out median BKS gap', 'A-n32-k5 fixed-iteration median BKS gap')
s = s.replace('<strong style={{ color: \'#C6FF33\' }}>100%</strong>\n                <p style={{ color: \'#C2C6D4\' }}>Held-out calibration excess 0.0% on disjoint tuning set before evaluation</p>', '<strong style={{ color: \'#C6FF33\' }}>3 / 8</strong>\n                <p style={{ color: \'#C2C6D4\' }}>Tuning / held-out evaluation instances in the calibration manifest; P-n16 is tuning data</p>')
s = s.replace('Held-out tuning calibration, multi-seed CVRPLIB sweeps, Holm–Bonferroni Wilcoxon tests, and mechanism ablations back every claim.', 'Multi-seed CVRPLIB experiments, matched-budget comparisons and mechanism ablations test where the approach helps—and where it falls short.')
s = s.replace('Disjoint held-out tuning selects MMAS trail bounds', 'A separate tuning set selects an MMAS profile')
s = s.replace('Drag the evaporation rate ρ or click either 3D bridge below to observe swarm equilibrium.', 'Adjust evaporation or pulse either 3D bridge to explore an illustrative feedback model.')
s = s.replace('Evaporation prevents suboptimal lock-in.', 'Memory needs a way to forget.')
s = s.replace('When evaporation is disabled (<code className="font-mono">ρ = 0.00</code>), early traffic traps trails asymmetrically. Healthy decay (<code className="font-mono">ρ ≈ 0.15</code>) fades longer detours so shorter routes dominate.', 'In this illustrative model, changing decay alters the persistence of the displayed trails. The bridge animation is a teaching metaphor; actual CVRP convergence is measured in the experiment tables.')
path.write_text(s, encoding='utf-8')
