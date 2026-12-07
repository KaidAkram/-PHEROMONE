from pathlib import Path
p=Path('web/src/pages/HomePage.tsx')
s=p.read_text(encoding='utf-8')
s=s.replace('Eye, Box, Check', 'Eye, Box, Check, ZoomIn, ZoomOut, Scan, Rotate3d, Tags, Crosshair')
s=s.replace("useState<CameraMode>('narrative')", "useState<CameraMode>('orbit')",1)
s=s.replace("  const [stageNotice, setStageNotice] = useState('');", """  const [stageNotice, setStageNotice] = useState('');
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
  };""")
s=s.replace("quality === '2d' ? ' is-flat' : ''", "!heroIs3D ? ' is-flat' : ''")
s=s.replace('                    cameraMode={cameraMode}\n', '''                    cameraMode={cameraMode}
                    cameraZoom={heroZoom}
                    cameraResetKey={heroResetKey}
                    autoRotate={heroAutoRotate}
                    focusNode={heroFocus.node}
                    focusRouteIdx={heroFocus.route}
                    focusKey={heroFocusKey}
                    onBackgroundClick={clearHeroSelection}
                    onRendererChange={setHeroRenderer}
                    truckSpeed={heroPace}
''',1)
s=s.replace('showDemandLabels={selectedHeroNode != null}', 'showDemandLabels={heroLabels || selectedHeroNode != null}',1)
s=s.replace('narrativePose={{ position: [20, 22, 25], target: [0, 0, 0] }}', 'narrativePose={{ position: [23, 24, 27], target: [0, 0, 0] }}',1)
s=s.replace("{quality !== '2d' && <><button", "{heroIs3D && <><button",1)
s=s.replace("{quality !== '2d' && <div className=\"observatory-settings\">", "{heroIs3D && <div className=\"observatory-settings\">",1)
s=s.replace("quality === '2d' ? 'Expand 2D", "!heroIs3D ? 'Expand 2D",1)
s=s.replace("key === 'city' && quality === '2d'", "key === 'city' && !heroIs3D",1)
s=s.replace("{mode === 'narrative' ? 'Perspective' : mode === 'orbit' ? 'Drag to orbit' : 'Plan view'}", "{mode === 'narrative' ? 'Story view' : mode === 'orbit' ? 'Explore 3D' : 'Plan view'}",1)
anchor='''                  <label className="route-lift-control" htmlFor="route-lift">'''
idx=s.index(anchor)
s=s[:idx]+'''                  <div className="scene-zoom-tools" role="group" aria-label="City camera tools">
                    <button type="button" aria-label="Zoom out city" title="Zoom out" disabled={heroZoom <= .56} onClick={() => setHeroZoom(z => Math.max(.55, z - .15))}><ZoomOut size={16} /></button>
                    <button type="button" aria-label="Zoom in city" title="Zoom in" disabled={heroZoom >= 1.79} onClick={() => setHeroZoom(z => Math.min(1.8, z + .15))}><ZoomIn size={16} /></button>
                    <button type="button" aria-label="Reset city view" title="Reset city view" onClick={resetHeroScene}><Scan size={16} /></button>
                    <button type="button" aria-label="Auto rotate city" title="Slow camera rotation" aria-pressed={heroAutoRotate} disabled={reducedMotion} onClick={() => { setCameraMode('orbit'); setFollowHeroRoute(null); setHeroAutoRotate(v => !v); }}><Rotate3d size={16} /></button>
                    <button type="button" aria-label="Toggle customer labels" title="Customer labels" aria-pressed={heroLabels} onClick={() => setHeroLabels(v => !v)}><Tags size={16} /></button>
                  </div>
''' +s[idx:]
anchor='''                <div className="observatory-route-list" role="group" aria-label="Inspect recorded vehicle routes">'''
idx=s.index(anchor)
s=s[:idx]+'''                <div className="scene-inspection-bar">
                  <label htmlFor="hero-customer">Inspect customer<select id="hero-customer" aria-label="Inspect a city customer" value={selectedHeroNode ?? ''} onChange={event => { setSelectedHeroNode(event.target.value === '' ? null : Number(event.target.value)); setSelectedHeroRoute(null); setFollowHeroRoute(null); }}>
                    <option value="">Pick a marker or choose here</option>
                    {cityInst.nodes.map(node => <option key={node.index} value={node.index}>{node.is_depot ? 'Central depot' : `Customer ${node.index} · demand ${node.demand}`}</option>)}
                  </select></label>
                  {heroIs3D && <label htmlFor="hero-pace">Fleet pace<select id="hero-pace" aria-label="Illustrative fleet pace" value={heroPace} onChange={event => setHeroPace(Number(event.target.value))}><option value={.5}>0.5×</option><option value={1}>1×</option><option value={2}>2×</option></select></label>}
                  {heroIs3D && <button type="button" className="scene-focus-button" disabled={selectedHeroNode == null && selectedHeroRoute == null} onClick={focusHeroSelection}><Crosshair size={15} />Focus selected</button>}
                </div>
''' +s[idx:]
s=s.replace("{quality !== '2d' && <button type=\"button\" className=\"btn\" aria-pressed={followHeroRoute", "{heroIs3D && <button type=\"button\" className=\"btn\" aria-pressed={followHeroRoute",1)
anchor='''                  <button className="inspector-close"'''
idx=s.index(anchor)
s=s[:idx]+'''                  <div className="scene-capacity-reading"><label htmlFor="hero-load">{selectedHeroRouteObj ? 'Vehicle load' : 'Customer demand'}<span>{selectedHeroRouteObj?.load ?? selectedHeroNodeObj?.demand ?? 0} / {cityInst.capacity}</span></label><progress id="hero-load" max={cityInst.capacity} value={selectedHeroRouteObj?.load ?? selectedHeroNodeObj?.demand ?? 0} /></div>
                  {selectedHeroRouteObj && <div className="scene-stop-sequence" aria-label="Route stop sequence">{[0, ...selectedHeroRouteObj.stops, 0].map((stop, index) => <button type="button" key={`${index}-${stop}`} aria-label={`Inspect stop ${stop} at route position ${index + 1}`} onClick={() => { setSelectedHeroNode(stop); setSelectedHeroRoute(null); setFollowHeroRoute(null); if (heroIs3D) { setCameraMode('orbit'); setHeroFocus({node: stop, route: null}); setHeroFocusKey(k => k + 1); } }}>{stop === 0 ? 'Depot' : stop}</button>)}</div>}
''' +s[idx:]
s=s.replace('showDemandLabels={heroLabels || selectedHeroNode != null}', 'showDemandLabels={heroLabels || selectedHeroNode != null}',1)
s=s.replace("<span>Recorded experiment</span></div>", "<span>Recorded experiment · select to inspect</span></div>",1)
s=s.replace("<span>{heroStageMode === 'city' ? `Seed ${heroActiveTrace.config.seed} · saved solver output`", "<span>{heroStageMode === 'city' ? `${heroIs3D ? 'Drag to orbit · scroll to zoom · ' : ''}Seed ${heroActiveTrace.config.seed} · saved solver output`",1)
s=s.replace('Eye, Box, Check, ZoomIn, ZoomOut, Scan, Rotate3d, Tags, Crosshair', 'Eye, Box, Check, ZoomIn, ZoomOut, Scan, Rotate3d, Tags, Crosshair')
p.write_text(s,encoding='utf-8')
