import { Suspense, lazy, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Box,
  Compass,
  Eye,
  GitBranch,
  Layers,
  Pause,
  Play,
  RotateCcw,
} from 'lucide-react';
import type { QualityPreset } from '../contracts/types';
import {
  ARCH_EDGES,
  ARCH_LAYERS,
  ARCH_MODULES,
  type ArchFlowMode,
} from '../data/architectureGraph';
import type { ArchCameraPreset } from '../three/ArchitectureScene3D';
import { WebGLErrorBoundary, detectWebGLSupport } from './WebGLErrorBoundary';
import '../styles/architecture.css';

const ArchitectureScene3D = lazy(() => import('../three/ArchitectureScene3D'));

const FLOW_OPTIONS: { id: ArchFlowMode; label: string }[] = [
  { id: 'all', label: 'All Systems' },
  { id: 'live_sse', label: 'Live SSE Pipeline' },
  { id: 'oracle_math', label: 'Exact Oracle & Contracts' },
  { id: 'research_pipeline', label: 'Calibration & Evidence' },
];

export interface Architecture3DExplorerProps {
  quality: QualityPreset;
  reducedMotion: boolean;
}

export function Architecture3DExplorer({ quality, reducedMotion }: Architecture3DExplorerProps) {
  const [selectedId, setSelectedId] = useState<string>('aco_kernel');
  const [hoveredId, setHoveredId] = useState<string | null>(null);
  const [flowMode, setFlowMode] = useState<ArchFlowMode>('all');
  const [explode, setExplode] = useState<number>(1.05);
  const [cameraPreset, setCameraPreset] = useState<ArchCameraPreset>('isometric');
  const [cameraTrigger, setCameraTrigger] = useState<number>(0);
  const [focusSelected, setFocusSelected] = useState<boolean>(false);
  const [autoRotate, setAutoRotate] = useState<boolean>(!reducedMotion);
  const [packetsPlaying, setPacketsPlaying] = useState<boolean>(!reducedMotion);
  const [showLabels, setShowLabels] = useState<boolean>(true);
  const [viewMode, setViewMode] = useState<'3d' | '2d'>(quality === '2d' ? '2d' : '3d');
  const webglOk = useMemo(() => detectWebGLSupport(), []);

  useEffect(() => {
    if (quality === '2d') setViewMode('2d');
  }, [quality]);

  useEffect(() => {
    if (reducedMotion) {
      setAutoRotate(false);
      setPacketsPlaying(false);
    }
  }, [reducedMotion]);

  const effective2D = viewMode === '2d' || quality === '2d' || !webglOk;

  const selectedMod = useMemo(
    () => ARCH_MODULES.find((m) => m.id === selectedId) ?? ARCH_MODULES[0],
    [selectedId]
  );
  const selectedLayer = useMemo(
    () => ARCH_LAYERS.find((l) => l.id === selectedMod.layerId) ?? ARCH_LAYERS[0],
    [selectedMod]
  );

  const upstream = useMemo(
    () =>
      ARCH_EDGES.filter((e) => e.to === selectedMod.id).map((e) => ({
        edge: e,
        mod: ARCH_MODULES.find((m) => m.id === e.from)!,
      })),
    [selectedMod.id]
  );

  const downstream = useMemo(
    () =>
      ARCH_EDGES.filter((e) => e.from === selectedMod.id).map((e) => ({
        edge: e,
        mod: ARCH_MODULES.find((m) => m.id === e.to)!,
      })),
    [selectedMod.id]
  );

  const selectModule = (id: string, focusCam = true) => {
    setSelectedId(id);
    setFocusSelected(focusCam);
    setCameraTrigger((n) => n + 1);
  };

  const triggerPreset = (preset: ArchCameraPreset) => {
    setFocusSelected(false);
    setCameraPreset(preset);
    setCameraTrigger((n) => n + 1);
  };

  const resetCamera = () => {
    setFocusSelected(false);
    setCameraPreset('isometric');
    setExplode(1.05);
    setCameraTrigger((n) => n + 1);
  };

  return (
    <section
      id="architecture-3d"
      className="arch-studio"
      aria-label="Interactive 3D System Architecture"
    >
      <div className="arch-studio-head">
        <div className="arch-head-title">
          <div className="arch-eyebrow">INTERACTIVE 3D SYSTEM ARCHITECTURE · 5 TIERS · 14 MODULES</div>
          <h2>Inspect the full codebase stack in 3D space.</h2>
          <p>
            Spin, explode vertical layers, highlight end-to-end data conduits, and click any module monolith to trace real contracts between <code className="font-mono">data/</code>, <code className="font-mono">solver/</code>, <code className="font-mono">api/</code>, <code className="font-mono">experiments/</code>, and <code className="font-mono">web/</code>.
          </p>
        </div>
        <div className="arch-btn-group">
          <button
            type="button"
            className="arch-pill-btn"
            aria-pressed={!effective2D}
            onClick={() => setViewMode('3d')}
            disabled={!webglOk || quality === '2d'}
          >
            <Box size={13} /> 3D Stack
          </button>
          <button
            type="button"
            className="arch-pill-btn"
            aria-pressed={effective2D}
            onClick={() => setViewMode('2d')}
          >
            <GitBranch size={13} /> 2D Blueprint
          </button>
        </div>
      </div>

      <div className="arch-controls-bar">
        <div className="arch-btn-group" role="group" aria-label="Architecture pipeline filter">
          {FLOW_OPTIONS.map((f) => (
            <button
              key={f.id}
              type="button"
              className="arch-pill-btn"
              aria-pressed={flowMode === f.id}
              onClick={() => setFlowMode(f.id)}
            >
              {f.label}
            </button>
          ))}
        </div>

        <div className="arch-btn-group">
          {!effective2D && (
            <>
              <button
                type="button"
                className="arch-pill-btn"
                aria-pressed={!focusSelected && cameraPreset === 'isometric'}
                onClick={() => triggerPreset('isometric')}
              >
                <Compass size={13} /> Isometric
              </button>
              <button
                type="button"
                className="arch-pill-btn"
                aria-pressed={!focusSelected && cameraPreset === 'front'}
                onClick={() => triggerPreset('front')}
              >
                Front Stack
              </button>
              <button
                type="button"
                className="arch-pill-btn"
                aria-pressed={!focusSelected && cameraPreset === 'top'}
                onClick={() => triggerPreset('top')}
              >
                Top Blueprint
              </button>
              <button
                type="button"
                className="arch-pill-btn"
                aria-pressed={autoRotate}
                onClick={() => setAutoRotate((v) => !v)}
              >
                Auto-Orbit
              </button>
              <button
                type="button"
                className="arch-pill-btn"
                aria-pressed={packetsPlaying}
                onClick={() => setPacketsPlaying((v) => !v)}
              >
                {packetsPlaying ? <Pause size={13} /> : <Play size={13} />}
                {packetsPlaying ? 'Pause Pulses' : 'Play Pulses'}
              </button>
              <button
                type="button"
                className="arch-pill-btn"
                aria-pressed={showLabels}
                onClick={() => setShowLabels((v) => !v)}
              >
                <Eye size={13} /> Labels
              </button>
              <label className="arch-range-label">
                <Layers size={13} /> Explode {explode.toFixed(2)}×
                <input
                  type="range"
                  min={0.7}
                  max={1.75}
                  step={0.05}
                  value={explode}
                  aria-label="Vertical layer separation"
                  onChange={(e) => setExplode(Number(e.target.value))}
                />
              </label>
              <button type="button" className="arch-pill-btn" onClick={resetCamera}>
                <RotateCcw size={13} /> Reset
              </button>
            </>
          )}
        </div>
      </div>

      <div className="arch-workspace">
        <div className="arch-viewport">
          <div className="arch-stage-overlay-top">
            <span className="arch-stage-chip">
              {effective2D ? '2D ACCESSIBLE ARCHITECTURE BLUEPRINT' : 'WEBGL 3D ARCHITECTURE · DRAG TO ORBIT · CLICK MODULE'}
            </span>
            <span className="arch-stage-chip" style={{ color: '#e2edf2' }}>
              Active: {selectedMod.shortName}
            </span>
          </div>

          {effective2D ? (
            <div className="arch-2d-blueprint">
              <svg
                viewBox="0 0 880 460"
                width="100%"
                height="100%"
                role="img"
                aria-label="Layered 2D architecture diagram of PHEROMONE"
                style={{ maxWidth: 880, maxHeight: 460 }}
              >
                {[...ARCH_LAYERS].reverse().map((layer, lIdx) => {
                  const y = 26 + lIdx * 84;
                  const mods = ARCH_MODULES.filter((m) => m.layerId === layer.id);
                  return (
                    <g key={layer.id}>
                      <rect
                        x={16}
                        y={y}
                        width={848}
                        height={72}
                        rx={6}
                        fill="#101b29"
                        stroke={selectedMod.layerId === layer.id ? layer.accent : 'rgba(175,197,215,0.22)'}
                        strokeWidth={selectedMod.layerId === layer.id ? 2 : 1}
                      />
                      <text x={28} y={y + 20} fill={layer.accent} fontSize={11} fontFamily="JetBrains Mono, monospace" fontWeight={700}>
                        {layer.shortLabel}
                      </text>
                      {mods.map((mod, mIdx) => {
                        const cellW = 190;
                        const gap = 14;
                        const mx = 220 + mIdx * (cellW + gap);
                        const active = mod.id === selectedMod.id;
                        const inFlow = flowMode === 'all' || mod.flows.includes(flowMode);
                        return (
                          <g
                            key={mod.id}
                            style={{ cursor: 'pointer', opacity: inFlow || active ? 1 : 0.35 }}
                            onClick={() => selectModule(mod.id, false)}
                          >
                            <rect
                              x={mx}
                              y={y + 12}
                              width={cellW}
                              height={48}
                              rx={4}
                              fill={active ? '#223d50' : '#162434'}
                              stroke={active ? '#b6dfc3' : mod.accent}
                              strokeWidth={active ? 2 : 1}
                            />
                            <text x={mx + 10} y={y + 33} fill="#ffffff" fontSize={11.5} fontFamily="Space Grotesk, sans-serif" fontWeight={600}>
                              {mod.name}
                            </text>
                            <text x={mx + 10} y={y + 49} fill="#a9d9c6" fontSize={10} fontFamily="JetBrains Mono, monospace">
                              {mod.shortName}
                            </text>
                          </g>
                        );
                      })}
                    </g>
                  );
                })}
              </svg>
            </div>
          ) : (
            <WebGLErrorBoundary
              fallback={() => (
                <div style={{ padding: 24, color: '#b6dfc3' }}>
                  WebGL renderer unavailable — switch to 2D Blueprint above.
                </div>
              )}
            >
              <Suspense
                fallback={
                  <div style={{ height: '100%', display: 'grid', placeItems: 'center', color: '#aebdcb', fontFamily: 'JetBrains Mono, monospace', fontSize: 13 }}>
                    Loading 3D Architecture Scene...
                  </div>
                }
              >
                <ArchitectureScene3D
                  selectedId={selectedId}
                  hoveredId={hoveredId}
                  onSelect={(id) => selectModule(id, true)}
                  onHover={setHoveredId}
                  flowMode={flowMode}
                  explode={explode}
                  cameraPreset={cameraPreset}
                  cameraTrigger={cameraTrigger}
                  autoRotate={autoRotate}
                  packetsPlaying={packetsPlaying}
                  showLabels={showLabels}
                  reducedMotion={reducedMotion}
                  focusSelected={focusSelected}
                />
              </Suspense>
            </WebGLErrorBoundary>
          )}

          <div className="arch-stage-legend">
            <div className="arch-tier-pills">
              {ARCH_LAYERS.map((l) => (
                <span
                  key={l.id}
                  className="arch-tier-pill"
                  style={{ borderColor: selectedLayer.id === l.id ? l.accent : undefined, color: selectedLayer.id === l.id ? l.accent : undefined }}
                >
                  T{l.tier} {l.shortLabel.replace(/^L\d\s+/, '')}
                </span>
              ))}
            </div>
          </div>
        </div>

        <aside className="arch-inspector" aria-label="Selected module blueprint">
          <div>
            <div className="arch-inspector-kicker">{selectedLayer.name}</div>
            <h3>{selectedMod.name}</h3>
            <div className="arch-inspector-role">{selectedMod.role}</div>
          </div>

          <p className="arch-inspector-desc">{selectedMod.summary}</p>

          <div className="arch-files-box">
            <span className="arch-neighbor-title">Source Files &amp; Ownership</span>
            {selectedMod.files.map((f) => (
              <code key={f} className="font-mono">{f}</code>
            ))}
          </div>

          <div>
            <div className="arch-neighbor-title" style={{ marginBottom: 6 }}>Engineering Guarantees</div>
            <ul className="arch-guarantees">
              {selectedMod.guarantees.map((g) => (
                <li key={g}>{g}</li>
              ))}
            </ul>
          </div>

          <div className="arch-neighbors">
            <div className="arch-neighbor-col">
              <div className="arch-neighbor-title">Upstream ({upstream.length})</div>
              {upstream.length === 0 ? (
                <span style={{ fontSize: 11.5, color: '#7e93a6' }}>Root input tier</span>
              ) : (
                upstream.map(({ edge, mod }) => (
                  <button
                    key={edge.id}
                    type="button"
                    className="arch-jump-chip"
                    onClick={() => selectModule(mod.id, !effective2D)}
                    title={edge.protocol}
                  >
                    ← {mod.shortName}
                  </button>
                ))
              )}
            </div>

            <div className="arch-neighbor-col">
              <div className="arch-neighbor-title">Downstream ({downstream.length})</div>
              {downstream.length === 0 ? (
                <span style={{ fontSize: 11.5, color: '#7e93a6' }}>Terminal verification / output</span>
              ) : (
                downstream.map(({ edge, mod }) => (
                  <button
                    key={edge.id}
                    type="button"
                    className="arch-jump-chip"
                    onClick={() => selectModule(mod.id, !effective2D)}
                    title={edge.protocol}
                  >
                    {mod.shortName} →
                  </button>
                ))
              )}
            </div>
          </div>

          <div style={{ marginTop: 'auto', paddingTop: 6 }}>
            <Link to={selectedMod.linkTo} className="btn btn-primary" style={{ textDecoration: 'none', width: '100%', justifyContent: 'center' }}>
              {selectedMod.linkLabel} <ArrowRight size={15} />
            </Link>
          </div>
        </aside>
      </div>

      <div className="arch-selector-strip" role="group" aria-label="Architecture module index">
        {ARCH_MODULES.map((m) => (
          <button
            key={m.id}
            type="button"
            className="arch-pill-btn"
            aria-pressed={m.id === selectedMod.id}
            onClick={() => selectModule(m.id, !effective2D)}
          >
            {m.shortName}
          </button>
        ))}
      </div>
    </section>
  );
}
