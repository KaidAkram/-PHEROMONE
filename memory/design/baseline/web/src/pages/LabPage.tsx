import { useEffect, useMemo, useRef, useState } from 'react';
import {
  Activity,
  Download,
  Pause,
  Play,
  Plus,
  RotateCcw,
  SkipBack,
  SkipForward,
  Square,
  Trash2,
  Upload,
} from 'lucide-react';
import type {
  AlgorithmName,
  FleetMode,
  Instance,
  InstanceCatalogEntry,
  LocalSearchMode,
  QualityPreset,
  RunConfig,
  RunResult,
  TraceEvent,
} from '../contracts/types';
import { getRouteStyle } from '../contracts/types';
import { OFFLINE_CATALOG, OFFLINE_INSTANCES, OFFLINE_TRACES } from '../data/offlineData';
import {
  cancelRun,
  createRun,
  fetchInstance,
  fetchInstances,
  fetchRunResult,
  subscribeRunEvents,
} from '../services/apiClient';
import { computeNecessaryFeasibility, reconstructReplayState } from '../engine/replayMachine';
import type { CameraMode } from '../three/CityScene3D';
import { LazyCityScene } from '../components/LazyCityScene';
import { RouteMap2D } from '../components/RouteMap2D';
import { ConvergenceChart } from '../components/ConvergenceChart';

interface LabPageProps {
  apiOnline: boolean | null;
  quality: QualityPreset;
  reducedMotion: boolean;
}

interface SavedRunRecord {
  id: string;
  label: string;
  instance: Instance;
  config: RunConfig;
  result: RunResult;
  events: TraceEvent[];
}

export function LabPage({ apiOnline, quality, reducedMotion }: LabPageProps) {
  const [catalog, setCatalog] = useState<InstanceCatalogEntry[]>(OFFLINE_CATALOG);
  const [instanceMap, setInstanceMap] = useState<Record<string, Instance>>(OFFLINE_INSTANCES);
  const [selectedInstanceId, setSelectedInstanceId] = useState<string>('synthetic-city-18');
  const [workingInstance, setWorkingInstance] = useState<Instance>(
    () => OFFLINE_INSTANCES['synthetic-city-18'] ?? Object.values(OFFLINE_INSTANCES)[0]
  );

  // Solver Configuration State
  const [algorithm, setAlgorithm] = useState<AlgorithmName>('hybrid_aco');
  const [seed, setSeed] = useState<number>(42);
  const [ants, setAnts] = useState<number>(12);
  const [iterations, setIterations] = useState<number>(30);
  const [alpha, setAlpha] = useState<number>(1.0);
  const [beta, setBeta] = useState<number>(2.5);
  const [rho, setRho] = useState<number>(0.1);
  const [q0, setQ0] = useState<number>(0.9);
  const [xi, setXi] = useState<number>(0.1);
  const [localSearch, setLocalSearch] = useState<LocalSearchMode>('2opt_relocate_swap');
  const [candidateListSize, setCandidateListSize] = useState<string>('');
  const [capacityOverride, setCapacityOverride] = useState<number>(workingInstance.capacity);
  const [fleetMode, setFleetMode] = useState<FleetMode>(workingInstance.fleet_policy.mode);
  const [maxVehicles, setMaxVehicles] = useState<number>(
    workingInstance.fleet_policy.max_vehicles ?? 5
  );

  // Run & Playback State
  const [activeRunId, setActiveRunId] = useState<string | null>(null);
  const [isComputing, setIsComputing] = useState(false);
  const [runError, setRunError] = useState<string | null>(null);
  const [activeResult, setActiveResult] = useState<RunResult | null>(
    () => OFFLINE_TRACES.city_hybrid_aco.result
  );
  const [eventsInstanceId, setEventsInstanceId] = useState<string>(
    () => OFFLINE_TRACES.city_hybrid_aco.instance_id
  );
  const [events, setEvents] = useState<TraceEvent[]>(
    () => OFFLINE_TRACES.city_hybrid_aco.events
  );
  const [eventIdx, setEventIdx] = useState<number>(
    () => Math.max(0, OFFLINE_TRACES.city_hybrid_aco.events.length - 1)
  );
  const [isPlaying, setIsPlaying] = useState(false);
  const [playbackSpeed, setPlaybackSpeed] = useState<number>(2);
  const [offlineTraceKey, setOfflineTraceKey] = useState<string>('city_hybrid_aco');
  const [savedRuns, setSavedRuns] = useState<SavedRunRecord[]>(() =>
    Object.values(OFFLINE_TRACES).map((t) => ({
      id: t.result.run_id,
      label: t.title,
      instance: OFFLINE_INSTANCES[t.instance_id] ?? OFFLINE_INSTANCES['synthetic-city-18'],
      config: t.config,
      result: t.result,
      events: t.events,
    }))
  );
  const [compareLeftId, setCompareLeftId] = useState<string>(OFFLINE_TRACES.city_nn_baseline.result.run_id);
  const [compareRightId, setCompareRightId] = useState<string>(OFFLINE_TRACES.city_hybrid_aco.result.run_id);

  // Scene Toggles & Tabs
  const [cameraMode, setCameraMode] = useState<CameraMode>('orbit');
  const [showDepotCustomers, setShowDepotCustomers] = useState(true);
  const [showVehicles, setShowVehicles] = useState(true);
  const [showRoutes, setShowRoutes] = useState(true);
  const [showPheromone, setShowPheromone] = useState(true);
  const [showDemandLabels, setShowDemandLabels] = useState(true);
  const [showRejectedCandidates, setShowRejectedCandidates] = useState(true);
  const [showCityDecoration, setShowCityDecoration] = useState(true);
  const [pheromoneScale, setPheromoneScale] = useState<'linear' | 'log'>('linear');
  const [selectedNode, setSelectedNode] = useState<number | null>(null);
  const [inspectorTab, setInspectorTab] = useState<'routes' | 'customer' | 'pheromone' | 'compare' | 'editor'>('routes');
  const [mobileSection, setMobileSection] = useState<'scene' | 'controls' | 'inspector'>('scene');
  const [editModeAdd, setEditModeAdd] = useState(false);
  const [fpsSample, setFpsSample] = useState<number | null>(null);
  const [local2DMode, setLocal2DMode] = useState(false);

  const sseCleanupRef = useRef<(() => void) | null>(null);
  const importInputRef = useRef<HTMLInputElement | null>(null);

  // Fetch live catalog when API online
  useEffect(() => {
    if (!apiOnline) return;
    fetchInstances()
      .then((list) => {
        if (list.length > 0) setCatalog(list);
      })
      .catch(() => {});
  }, [apiOnline]);

  // Cleanup SSE on unmount
  useEffect(() => {
    return () => {
      sseCleanupRef.current?.();
    };
  }, []);

  // Deterministic playback timer (never mutates solver data)
  useEffect(() => {
    if (!isPlaying || events.length === 0) return;
    const stepMs = Math.max(25, Math.round(140 / playbackSpeed));
    const timer = window.setInterval(() => {
      setEventIdx((prev) => {
        if (prev >= events.length - 1) {
          setIsPlaying(false);
          return prev;
        }
        return prev + 1;
      });
    }, stepMs);
    return () => window.clearInterval(timer);
  }, [isPlaying, playbackSpeed, events.length]);

  const handleSelectInstance = async (iid: string) => {
    setSelectedInstanceId(iid);
    let inst = instanceMap[iid];
    if (!inst && apiOnline) {
      try {
        inst = await fetchInstance(iid);
        setInstanceMap((m) => ({ ...m, [iid]: inst }));
      } catch (err: any) {
        setRunError(err?.message ?? 'Failed to fetch instance');
        return;
      }
    }
    if (inst) {
      setWorkingInstance(inst);
      setCapacityOverride(inst.capacity);
      setFleetMode(inst.fleet_policy.mode);
      setMaxVehicles(inst.fleet_policy.max_vehicles ?? Math.max(2, Math.ceil(inst.nodes.reduce((a, n) => a + n.demand, 0) / inst.capacity)));
      setSelectedNode(null);
      setRunError(null);
      if (eventsInstanceId !== inst.id || activeResult?.instance_id !== inst.id) {
        const matchingTrace = Object.values(OFFLINE_TRACES).find((t) => t.instance_id === inst.id);
        if (matchingTrace) {
          setActiveResult(matchingTrace.result);
          setEventsInstanceId(inst.id);
          setEvents(matchingTrace.events);
          setEventIdx(Math.max(0, matchingTrace.events.length - 1));
        } else {
          setActiveResult(null);
          setEventsInstanceId(inst.id);
          setEvents([]);
          setEventIdx(-1);
        }
      }
    }
  };

  const handleLoadOfflineTrace = (key: string) => {
    const bundle = OFFLINE_TRACES[key];
    if (!bundle) return;
    setOfflineTraceKey(key);
    const inst = OFFLINE_INSTANCES[bundle.instance_id];
    if (inst) {
      setSelectedInstanceId(inst.id);
      setWorkingInstance(inst);
      setCapacityOverride(inst.capacity);
      setFleetMode(inst.fleet_policy.mode);
    }
    setAlgorithm(bundle.config.algorithm);
    setActiveResult(bundle.result);
    setEventsInstanceId(bundle.instance_id);
    setEvents(bundle.events);
    setEventIdx(Math.max(0, bundle.events.length - 1));
    setIsPlaying(false);
    setRunError(null);
  };

  const replayState = useMemo(
    () => reconstructReplayState(workingInstance, events, activeResult, eventIdx),
    [workingInstance, events, activeResult, eventIdx]
  );

  const feasibility = useMemo(
    () =>
      computeNecessaryFeasibility({
        ...workingInstance,
        capacity: capacityOverride,
        fleet_policy: {
          mode: fleetMode,
          max_vehicles: fleetMode === 'unrestricted' ? null : maxVehicles,
        },
      }),
    [workingInstance, capacityOverride, fleetMode, maxVehicles]
  );

  // Effective immutable instance incorporating any user capacity/fleet edits
  const buildImmutableRunInstance = (): Instance => {
    const edited =
      workingInstance.capacity !== capacityOverride ||
      workingInstance.fleet_policy.mode !== fleetMode ||
      (fleetMode !== 'unrestricted' && workingInstance.fleet_policy.max_vehicles !== maxVehicles);
    if (!edited && workingInstance.source !== 'custom_edited') {
      return workingInstance;
    }
    const newId = workingInstance.id.startsWith('custom-')
      ? workingInstance.id
      : `custom-${workingInstance.id}-${Date.now().toString(36)}`;
    return {
      ...workingInstance,
      id: newId,
      name: `${workingInstance.name} (Edited)`,
      source: 'custom',
      capacity: capacityOverride,
      fleet_policy: {
        mode: fleetMode,
        max_vehicles: fleetMode === 'unrestricted' ? null : Math.max(1, maxVehicles),
      },
      bks: { cost: null, min_vehicles: null, proven_optimal: false, comparable: false, source: null },
    };
  };

  const handleLaunchRun = async () => {
    if (!apiOnline) {
      setRunError('Backend API is offline. Select an embedded verified trace below or start `uvicorn api.main:app --port 8000`.');
      return;
    }
    setRunError(null);
    sseCleanupRef.current?.();

    const targetInst = buildImmutableRunInstance();
    setWorkingInstance(targetInst);
    setInstanceMap((m) => ({ ...m, [targetInst.id]: targetInst }));
    setSelectedInstanceId(targetInst.id);

    const nCust = targetInst.nodes.length - 1;
    const effectiveAlpha = algorithm === 'acs' ? 1.0 : alpha;
    const clNum = candidateListSize.trim() ? Number(candidateListSize) : null;
    const telemetry = nCust <= 25 && ants <= 20 && iterations <= 60 ? 'teaching' : 'benchmark';

    const cfg: RunConfig = {
      schema_version: '1.0',
      instance_id: targetInst.id,
      algorithm,
      seed,
      ants,
      iterations,
      alpha: effectiveAlpha,
      beta,
      rho,
      q0,
      xi,
      local_search: algorithm === 'hybrid_aco' ? (localSearch === 'none' ? '2opt_relocate_swap' : localSearch) : 'none',
      candidate_list_size: clNum && clNum >= 1 ? clNum : null,
      telemetry_mode: telemetry,
      aco_variant: 'acs',
    };

    try {
      setIsComputing(true);
      setIsPlaying(false);
      setActiveResult(null);
      setEventsInstanceId(targetInst.id);
      setEvents([]);
      setEventIdx(-1);

      const isCatalogKnown = catalog.some((c) => c.id === targetInst.id) && targetInst.source !== 'custom';
      const created = await createRun(
        isCatalogKnown ? { instance_id: targetInst.id, config: cfg } : { instance: targetInst, config: cfg }
      );
      setActiveRunId(created.run_id);

      const streamed: TraceEvent[] = [];
      let flushTimer: number | null = null;
      const flushEvents = () => {
        flushTimer = null;
        setEvents(streamed.slice());
        setEventIdx(streamed.length - 1);
      };

      const closeSse = subscribeRunEvents(created.run_id, 0, {
        onEvent: (ev) => {
          streamed.push(ev);
          if (flushTimer === null) {
            flushTimer = window.setTimeout(flushEvents, 90);
          }
        },
        onTerminal: async () => {
          if (flushTimer !== null) {
            window.clearTimeout(flushTimer);
            flushTimer = null;
          }
          setEvents(streamed.slice());
          setEventIdx(Math.max(0, streamed.length - 1));
          setIsComputing(false);
          try {
            const finalRes = await fetchRunResult(created.run_id);
            setActiveResult(finalRes);
            setSavedRuns((prev) => [
              {
                id: finalRes.run_id,
                label: `${targetInst.id} · ${cfg.algorithm} (seed ${cfg.seed})`,
                instance: targetInst,
                config: cfg,
                result: finalRes,
                events: streamed.slice(),
              },
              ...prev.filter((r) => r.id !== finalRes.run_id),
            ]);
          } catch (e: any) {
            setRunError(e?.message ?? 'Failed to fetch final validated result');
          }
        },
        onError: async (msg) => {
          if (flushTimer !== null) {
            window.clearTimeout(flushTimer);
            flushTimer = null;
          }
          setEvents(streamed.slice());
          setEventIdx(Math.max(0, streamed.length - 1));
          setIsComputing(false);
          try {
            const finalRes = await fetchRunResult(created.run_id);
            setActiveResult(finalRes);
          } catch {
            setRunError(msg);
          }
        },
      });
      sseCleanupRef.current = () => {
        if (flushTimer !== null) {
          window.clearTimeout(flushTimer);
          flushTimer = null;
        }
        closeSse();
      };
    } catch (err: any) {
      setIsComputing(false);
      setRunError(err?.message ?? 'Failed to launch solve run');
    }
  };

  const handleCancelRun = async () => {
    if (!activeRunId || !apiOnline) return;
    try {
      await cancelRun(activeRunId);
    } catch (err: any) {
      setRunError(err?.message ?? 'Cancel request failed');
    }
  };

  // Custom Scenario Editor Helpers (create new immutable custom instance)
  const mutateCustomNodes = (mutator: (nodes: Instance['nodes']) => Instance['nodes']) => {
    const updatedNodes = mutator(workingInstance.nodes).map((n, idx) => ({
      ...n,
      index: idx,
    }));
    const toInternal: Record<string, number> = {};
    const toOriginal: Record<string, string | number> = {};
    updatedNodes.forEach((n) => {
      toInternal[String(n.original_id)] = n.index;
      toOriginal[String(n.index)] = n.original_id;
    });
    const customInst: Instance = {
      ...workingInstance,
      id: `custom-scenario-${updatedNodes.length - 1}c`,
      name: `Custom Scenario (${updatedNodes.length - 1} customers)`,
      source: 'custom',
      edge_weight_type: 'EUC_2D',
      explicit_matrix: null,
      nodes: updatedNodes,
      id_map: { to_internal: toInternal, to_original: toOriginal },
      bks: { cost: null, min_vehicles: null, proven_optimal: false, comparable: false, source: null },
    };
    setWorkingInstance(customInst);
    setSelectedInstanceId(customInst.id);
    setInstanceMap((m) => ({ ...m, [customInst.id]: customInst }));
    setActiveResult(null);
    setEventsInstanceId(customInst.id);
    setEvents([]);
    setEventIdx(-1);
  };

  const generateSeededScenario = (pattern: 'uniform' | 'clustered', count = 14) => {
    let s = (seed + 1337) >>> 0;
    const nextRand = () => {
      s = (s * 1664525 + 1013904223) >>> 0;
      return s / 4294967296;
    };
    const nodes: Instance['nodes'] = [
      { index: 0, original_id: 1, x: 50, y: 50, demand: 0, is_depot: true },
    ];
    const centers = [
      [22, 24],
      [78, 25],
      [25, 76],
      [76, 78],
    ];
    for (let i = 1; i <= count; i++) {
      let x = 10 + Math.round(nextRand() * 80);
      let y = 10 + Math.round(nextRand() * 80);
      if (pattern === 'clustered') {
        const c = centers[(i - 1) % centers.length];
        x = Math.max(4, Math.min(96, Math.round(c[0] + (nextRand() - 0.5) * 18)));
        y = Math.max(4, Math.min(96, Math.round(c[1] + (nextRand() - 0.5) * 18)));
      }
      nodes.push({
        index: i,
        original_id: i + 1,
        x,
        y,
        demand: 3 + Math.floor(nextRand() * 9),
        is_depot: false,
      });
    }
    mutateCustomNodes(() => nodes);
  };

  const handleExportJson = () => {
    const payload = {
      schema_version: '1.0',
      exported_at: new Date().toISOString(),
      instance: workingInstance,
      result: activeResult,
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    const algoName = activeResult?.config.algorithm ?? algorithm;
    const seedVal = activeResult?.config.seed ?? seed;
    a.download = `${workingInstance.id}_${algoName}_seed${seedVal}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleExportCsv = () => {
    const header = 'iteration,best_cost,iter_best_cost,iter_mean_cost,failed_ants,unique_edges,normalized_entropy,elapsed_ms\n';
    const rows = (activeResult?.history ?? [])
      .map(
        (h) =>
          `${h.iteration},${h.best_cost ?? ''},${h.iter_best_cost ?? ''},${h.iter_mean_cost ?? ''},${h.failed_ants},${h.unique_edges},${h.normalized_entropy},${h.elapsed_ms}`
      )
      .join('\n');
    const blob = new Blob([header + rows + '\n'], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${workingInstance.id}_${activeResult?.config.algorithm ?? algorithm}_metrics.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleImportInstanceJson = async (file: File) => {
    try {
      const text = await file.text();
      const parsed = JSON.parse(text);
      const inst = (parsed.instance ?? parsed) as Instance;
      if (!inst.nodes || !Array.isArray(inst.nodes) || !inst.capacity) {
        throw new Error('Invalid instance JSON: missing nodes or capacity');
      }
      setWorkingInstance(inst);
      setCapacityOverride(inst.capacity);
      setFleetMode(inst.fleet_policy?.mode ?? 'unrestricted');
      setSelectedInstanceId(inst.id);
      setActiveResult(null);
      setEvents([]);
      setEventIdx(-1);
      setRunError(null);
    } catch (err: any) {
      setRunError(err?.message ?? 'Failed to import instance JSON');
    }
  };

  const isAcoAlgo = algorithm === 'as' || algorithm === 'acs' || algorithm === 'hybrid_aco';
  const showQ0Xi = algorithm === 'acs' || algorithm === 'hybrid_aco';
  const selectedNodeInfo = selectedNode != null ? workingInstance.nodes[selectedNode] : null;
  const assignedRouteIdx =
    selectedNode != null && selectedNode > 0
      ? replayState.bestRoutes.findIndex((r) => r.includes(selectedNode))
      : -1;

  const compareLeft = savedRuns.find((r) => r.id === compareLeftId) ?? savedRuns[0];
  const compareRight = savedRuns.find((r) => r.id === compareRightId) ?? savedRuns[1] ?? savedRuns[0];

  const prevIterationJump = () => {
    const curIter = replayState.iteration;
    for (let i = eventIdx - 1; i >= 0; i--) {
      if (events[i].iteration < curIter) {
        setEventIdx(i);
        return;
      }
    }
    setEventIdx(0);
  };

  const nextIterationJump = () => {
    const curIter = replayState.iteration;
    const nextIdx = events.findIndex((e, i) => i > eventIdx && e.iteration > curIter);
    setEventIdx(nextIdx >= 0 ? nextIdx : Math.max(0, events.length - 1));
  };

  return (
    <div style={{ maxWidth: '1560px', margin: '0 auto', padding: '1rem 1.25rem 3rem' }}>
      {/* Mobile Section Tabs */}
      <div className="show-mobile-flex" style={{ gap: '0.4rem', marginBottom: '0.75rem' }}>
        {(['scene', 'controls', 'inspector'] as const).map((tab) => (
          <button
            key={tab}
            type="button"
            className={`btn ${mobileSection === tab ? 'btn-primary' : ''}`}
            style={{ flex: 1, textTransform: 'capitalize' }}
            onClick={() => setMobileSection(tab)}
          >
            {tab}
          </button>
        ))}
      </div>

      {/* Mode Banner */}
      <div
        className="panel"
        style={{
          padding: '0.65rem 1rem',
          marginBottom: '0.9rem',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '0.6rem',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', flexWrap: 'wrap' }}>
          <span className={`badge ${apiOnline ? 'badge-mint' : 'badge-amber'}`}>
            <Activity size={12} /> {apiOnline ? 'Live Multiprocessing Worker Ready' : 'Offline Deterministic Trace Replay'}
          </span>
          <span className="font-mono" style={{ fontSize: '0.78rem', color: 'var(--ivory-muted)' }}>
            {replayState.statusNote}
          </span>
        </div>
        <div style={{ display: 'flex', gap: '0.45rem', flexWrap: 'wrap', alignItems: 'center' }}>
          {fpsSample != null && (
            <span className="badge font-mono" title="Measured WebGL frame rate">
              {fpsSample} FPS
            </span>
          )}
          <button type="button" className="btn" onClick={handleExportJson} style={{ minHeight: 30, padding: '0.2rem 0.6rem', fontSize: '0.76rem' }}>
            <Download size={13} /> JSON
          </button>
          <button type="button" className="btn" onClick={handleExportCsv} style={{ minHeight: 30, padding: '0.2rem 0.6rem', fontSize: '0.76rem' }}>
            <Download size={13} /> CSV
          </button>
        </div>
      </div>

      {runError && (
        <div
          role="alert"
          className="panel"
          style={{
            padding: '0.75rem 1rem',
            marginBottom: '0.9rem',
            borderColor: 'rgba(248,113,113,0.55)',
            color: '#FCA5A5',
            fontSize: '0.84rem',
          }}
        >
          {runError}
        </div>
      )}

      {/* Main Split Workspace */}
      <div className="lab-grid">
        {/* LEFT COLUMN: Controls & Offline Traces */}
        <aside
          className={`panel ${mobileSection === 'controls' ? '' : 'lab-hide-mobile'}`}
          style={{ padding: '0.85rem', display: 'flex', flexDirection: 'column', gap: '0.6rem', alignSelf: 'start' }}
        >
          <h1 style={{ fontSize: '1.1rem' }}>Solver Configuration</h1>

          <label className="field-label">
            Benchmark / Synthetic Instance
            <select
              className="field-select"
              value={selectedInstanceId}
              onChange={(e) => handleSelectInstance(e.target.value)}
              disabled={isComputing}
            >
              {catalog.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.id} (n={c.customer_count}, Q={c.capacity})
                </option>
              ))}
              {!catalog.some((c) => c.id === workingInstance.id) && (
                <option value={workingInstance.id}>{workingInstance.id} (edited)</option>
              )}
            </select>
          </label>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
            <label className="field-label">
              Capacity Q
              <input
                type="number"
                min={1}
                className="field-input font-mono"
                value={capacityOverride}
                disabled={isComputing}
                onChange={(e) => setCapacityOverride(Math.max(1, Number(e.target.value) || 1))}
              />
            </label>
            <label className="field-label">
              Fleet Policy
              <select
                className="field-select"
                value={fleetMode}
                disabled={isComputing}
                onChange={(e) => setFleetMode(e.target.value as FleetMode)}
              >
                <option value="unrestricted">Unrestricted</option>
                <option value="fixed_max">Fixed Max K</option>
                <option value="min_fleet_check">Min-Fleet K</option>
              </select>
            </label>
          </div>

          {fleetMode !== 'unrestricted' && (
            <label className="field-label">
              Max Vehicles K (Lower bound = {feasibility.capacityLowerBoundK})
              <input
                type="number"
                min={1}
                className="field-input font-mono"
                value={maxVehicles}
                disabled={isComputing}
                onChange={(e) => setMaxVehicles(Math.max(1, Number(e.target.value) || 1))}
              />
            </label>
          )}

          {!feasibility.feasibleNecessary && (
            <div className="badge badge-danger" style={{ borderRadius: 6, whiteSpace: 'normal', textTransform: 'none' }}>
              Necessary feasibility check failed: {feasibility.reasons.join('; ')}
            </div>
          )}

          <label className="field-label">
            Algorithm
            <select
              className="field-select"
              value={algorithm}
              disabled={isComputing}
              onChange={(e) => setAlgorithm(e.target.value as AlgorithmName)}
            >
              <option value="hybrid_aco">Hybrid ACO (ACS + Local Search)</option>
              <option value="acs">Canonical Ant Colony System (ACS)</option>
              <option value="as">Canonical Ant System (AS)</option>
              <option value="clarke_wright">Clarke-Wright Savings (Baseline)</option>
              <option value="nearest_neighbor">Nearest Feasible Neighbor (Baseline)</option>
              <option value="exact_dp" disabled={workingInstance.nodes.length - 1 > 12}>
                Exact DP Oracle {workingInstance.nodes.length - 1 > 12 ? '(n<=12 only)' : ''}
              </option>
            </select>
          </label>

          {isAcoAlgo ? (
            <>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '0.45rem' }}>
                <label className="field-label">
                  Ants (1–100)
                  <input
                    type="number"
                    min={1}
                    max={100}
                    className="field-input font-mono"
                    value={ants}
                    disabled={isComputing}
                    onChange={(e) => setAnts(Math.min(100, Math.max(1, Number(e.target.value) || 1)))}
                  />
                </label>
                <label className="field-label">
                  Iters (1–500)
                  <input
                    type="number"
                    min={1}
                    max={500}
                    className="field-input font-mono"
                    value={iterations}
                    disabled={isComputing}
                    onChange={(e) => setIterations(Math.min(500, Math.max(1, Number(e.target.value) || 1)))}
                  />
                </label>
                <label className="field-label">
                  Seed
                  <input
                    type="number"
                    min={0}
                    className="field-input font-mono"
                    value={seed}
                    disabled={isComputing}
                    onChange={(e) => setSeed(Math.max(0, Number(e.target.value) || 0))}
                  />
                </label>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '0.45rem' }}>
                <label className="field-label" title={algorithm === 'acs' ? 'Fixed to 1.0 in canonical ACS' : 'Pheromone exponent'}>
                  alpha {algorithm === 'acs' ? '(locked)' : ''}
                  <input
                    type="number"
                    step={0.1}
                    min={0}
                    max={5}
                    className="field-input font-mono"
                    value={algorithm === 'acs' ? 1.0 : alpha}
                    disabled={isComputing || algorithm === 'acs'}
                    onChange={(e) => setAlpha(Math.max(0, Number(e.target.value) || 0))}
                  />
                </label>
                <label className="field-label">
                  beta (heuristic)
                  <input
                    type="number"
                    step={0.1}
                    min={0}
                    max={8}
                    className="field-input font-mono"
                    value={beta}
                    disabled={isComputing}
                    onChange={(e) => setBeta(Math.max(0, Number(e.target.value) || 0))}
                  />
                </label>
                <label className="field-label">
                  rho (evap)
                  <input
                    type="number"
                    step={0.05}
                    min={0}
                    max={1}
                    className="field-input font-mono"
                    value={rho}
                    disabled={isComputing}
                    onChange={(e) => setRho(Math.min(1, Math.max(0, Number(e.target.value) || 0)))}
                  />
                </label>
              </div>

              {showQ0Xi ? (
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.45rem' }}>
                  <label className="field-label">
                    q0 (ACS greedy prob)
                    <input
                      type="number"
                      step={0.05}
                      min={0}
                      max={1}
                      className="field-input font-mono"
                      value={q0}
                      disabled={isComputing}
                      onChange={(e) => setQ0(Math.min(1, Math.max(0, Number(e.target.value) || 0)))}
                    />
                  </label>
                  <label className="field-label">
                    xi (ACS local decay)
                    <input
                      type="number"
                      step={0.05}
                      min={0}
                      max={1}
                      className="field-input font-mono"
                      value={xi}
                      disabled={isComputing}
                      onChange={(e) => setXi(Math.min(1, Math.max(0, Number(e.target.value) || 0)))}
                    />
                  </label>
                </div>
              ) : (
                <div style={{ fontSize: '0.73rem', color: 'var(--slate-muted)' }}>
                  q0 &amp; xi are inactive in Canonical AS (pure probabilistic roulette &amp; global iteration update).
                </div>
              )}

              {algorithm === 'hybrid_aco' && (
                <label className="field-label">
                  Local Search Neighborhood
                  <select
                    className="field-select"
                    value={localSearch}
                    disabled={isComputing}
                    onChange={(e) => setLocalSearch(e.target.value as LocalSearchMode)}
                  >
                    <option value="2opt_relocate_swap">2-opt + Relocate + Swap</option>
                    <option value="2opt_relocate">2-opt + Relocate</option>
                    <option value="2opt">Intra-route 2-opt only</option>
                  </select>
                </label>
              )}

              <label className="field-label">
                Candidate List Size (blank = full F_i)
                <input
                  type="number"
                  min={2}
                  max={100}
                  placeholder="Full feasible set"
                  className="field-input font-mono"
                  value={candidateListSize}
                  disabled={isComputing}
                  onChange={(e) => setCandidateListSize(e.target.value)}
                />
              </label>
            </>
          ) : (
            <div style={{ fontSize: '0.78rem', color: 'var(--ivory-muted)', padding: '0.5rem', background: '#070B10', borderRadius: 6 }}>
              Deterministic algorithm selected: ACO swarm parameters (<code className="font-mono">ants, alpha, beta, rho, q0, xi</code>) are hidden.
            </div>
          )}

          {/* Action Buttons */}
          <div style={{ display: 'flex', gap: '0.5rem' }}>
            <button
              type="button"
              className="btn btn-primary"
              style={{ flex: 1 }}
              disabled={isComputing || !apiOnline}
              onClick={handleLaunchRun}
            >
              <Play size={15} /> {isComputing ? 'Solving...' : apiOnline ? 'Run Live Solve' : 'API Offline'}
            </button>
            {isComputing && (
              <button type="button" className="btn btn-danger" onClick={handleCancelRun}>
                <Square size={14} /> Cancel
              </button>
            )}
          </div>

          <hr style={{ border: 'none', borderTop: '1px solid var(--border-subtle)', margin: '0.2rem 0' }} />

          <label className="field-label">
            Load Embedded Verified Trace (Works Offline)
            <select
              className="field-select"
              value={offlineTraceKey}
              onChange={(e) => handleLoadOfflineTrace(e.target.value)}
            >
              {Object.entries(OFFLINE_TRACES).map(([k, t]) => (
                <option key={k} value={k}>
                  {t.title} (cost {t.result.best_solution?.cost})
                </option>
              ))}
            </select>
          </label>
        </aside>

        {/* CENTER COLUMN: Main Scene, Timeline Scrub & Convergence */}
        <section className={mobileSection === 'scene' ? '' : 'lab-hide-mobile'} style={{ display: 'flex', flexDirection: 'column', gap: '0.9rem', minWidth: 0 }}>
          {/* Layer Toggles & Camera Bar */}
          <div className="panel" style={{ padding: '0.6rem 0.9rem', display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem', alignItems: 'center' }}>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.4rem', fontSize: '0.74rem' }}>
              {[
                ['Nodes', showDepotCustomers, setShowDepotCustomers],
                ['Vehicles', showVehicles, setShowVehicles],
                ['Routes', showRoutes, setShowRoutes],
                ['Pheromone', showPheromone, setShowPheromone],
                ['Demands', showDemandLabels, setShowDemandLabels],
                ['Masked', showRejectedCandidates, setShowRejectedCandidates],
                ['City', showCityDecoration, setShowCityDecoration],
              ].map(([label, val, setter]) => (
                <button
                  key={label as string}
                  type="button"
                  aria-label={`Toggle ${String(label).toLowerCase()} layer`}
                  aria-pressed={val as boolean}
                  className={`btn ${(val as boolean) ? 'badge-mint' : ''}`}
                  style={{ minHeight: 28, padding: '0.15rem 0.5rem', fontSize: '0.73rem' }}
                  onClick={() => (setter as (v: boolean) => void)(!(val as boolean))}
                >
                  {label as string}
                </button>
              ))}
            </div>
            <div style={{ display: 'flex', gap: '0.45rem', alignItems: 'center', flexWrap: 'wrap' }}>
              <div className="seg-capsule" aria-label="Lab 2D or 3D Toggle">
                <button
                  type="button"
                  className={`seg-btn ${local2DMode || quality === '2d' ? 'active-mint' : ''}`}
                  onClick={() => setLocal2DMode(true)}
                  style={{ minHeight: 22, padding: '0.08rem 0.45rem', fontSize: '0.68rem' }}
                >
                  2D
                </button>
                <button
                  type="button"
                  className={`seg-btn ${!local2DMode && quality !== '2d' ? 'active' : ''}`}
                  onClick={() => setLocal2DMode(false)}
                  style={{ minHeight: 22, padding: '0.08rem 0.45rem', fontSize: '0.68rem' }}
                >
                  3D
                </button>
              </div>
              <div style={{ display: 'flex', gap: '0.3rem' }}>
                {(['orbit', 'overhead', 'narrative'] as CameraMode[]).map((cm) => (
                  <button
                    key={cm}
                    type="button"
                    className={`btn ${cameraMode === cm ? 'btn-blue' : ''}`}
                    style={{ minHeight: 28, padding: '0.15rem 0.5rem', fontSize: '0.72rem', textTransform: 'capitalize' }}
                    onClick={() => setCameraMode(cm)}
                  >
                    {cm}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Interactive 3D / 2D Viewport (keep WebGL stage mounted while Editor is active to prevent GL Context Lost churn) */}
          {inspectorTab === 'editor' && (
            <div className="panel" style={{ padding: '0.9rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem', flexWrap: 'wrap', gap: '0.4rem' }}>
                <span className="badge badge-amber">Scenario Editor Mode · Click map to add customer when armed</span>
                <button
                  type="button"
                  className={`btn ${editModeAdd ? 'btn-primary' : ''}`}
                  style={{ minHeight: 28, padding: '0.15rem 0.6rem', fontSize: '0.75rem' }}
                  onClick={() => setEditModeAdd((v) => !v)}
                >
                  <Plus size={13} /> {editModeAdd ? 'Click Map to Place...' : 'Arm Add Customer'}
                </button>
              </div>
              <RouteMap2D
                instance={workingInstance}
                routes={replayState.bestRoutes}
                pheromoneEdges={replayState.pheromoneEdges}
                selectedNode={selectedNode}
                onSelectNode={(idx) => setSelectedNode(idx)}
                editable={editModeAdd}
                onAddCustomerAt={(x, y) => {
                  mutateCustomNodes((nodes) => {
                    const maxId = nodes.reduce((m, n) => Math.max(m, Number(n.original_id) || 0), 0);
                    return [...nodes, { index: nodes.length, original_id: maxId + 1, x, y, demand: 5, is_depot: false }];
                  });
                  setEditModeAdd(false);
                }}
                height={420}
              />
            </div>
          )}
          <div style={{ display: inspectorTab === 'editor' ? 'none' : 'block' }}>
            <LazyCityScene
              instance={workingInstance}
              routes={replayState.bestRoutes.length > 0 ? replayState.bestRoutes : replayState.activeRoutes}
              routeDetails={replayState.bestRouteDetails}
              pheromoneEdges={replayState.pheromoneEdges}
              candidates={replayState.candidatesSnapshot}
              selectedNode={selectedNode}
              onSelectNode={(idx) => {
                setSelectedNode(idx);
                setInspectorTab('customer');
              }}
              quality={local2DMode ? '2d' : quality}
              cameraMode={cameraMode}
              showDepotCustomers={showDepotCustomers}
              showVehicles={showVehicles}
              showRoutes={showRoutes}
              showPheromone={showPheromone}
              showDemandLabels={showDemandLabels}
              showRejectedCandidates={showRejectedCandidates}
              showCityDecoration={showCityDecoration}
              pheromoneScale={pheromoneScale}
              truckSpeed={playbackSpeed}
              animateVehicles={inspectorTab !== 'editor'}
              reducedMotion={reducedMotion}
              onFpsSample={setFpsSample}
              height={440}
              title="PHEROMONE Lab Interactive Stage"
            />
          </div>

          {/* Deterministic Replay Transport & Scrubber */}
          <div className="panel" style={{ padding: '0.75rem 1rem', display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem' }}>
              <div style={{ display: 'flex', gap: '0.35rem', flexWrap: 'wrap' }}>
                <button
                  type="button"
                  className="btn"
                  title="Reset playback to start"
                  onClick={() => {
                    setIsPlaying(false);
                    setEventIdx(0);
                  }}
                >
                  <RotateCcw size={14} /> Reset
                </button>
                <button
                  type="button"
                  className="btn"
                  disabled={eventIdx <= 0}
                  onClick={() => {
                    setIsPlaying(false);
                    setEventIdx((i) => Math.max(0, i - 1));
                  }}
                >
                  <SkipBack size={14} /> Prev
                </button>
                <button
                  type="button"
                  className="btn btn-primary"
                  disabled={events.length === 0}
                  onClick={() => {
                    if (eventIdx >= events.length - 1) setEventIdx(0);
                    setIsPlaying((p) => !p);
                  }}
                >
                  {isPlaying ? <Pause size={14} /> : <Play size={14} />}
                  {isPlaying ? 'Pause Replay' : 'Play Replay'}
                </button>
                <button
                  type="button"
                  className="btn"
                  disabled={eventIdx >= events.length - 1}
                  onClick={() => {
                    setIsPlaying(false);
                    setEventIdx((i) => Math.min(events.length - 1, i + 1));
                  }}
                >
                  Next Event <SkipForward size={14} />
                </button>
                <button
                  type="button"
                  className="btn"
                  disabled={eventIdx <= 0}
                  onClick={() => {
                    setIsPlaying(false);
                    prevIterationJump();
                  }}
                >
                  Prev Iter
                </button>
                <button
                  type="button"
                  className="btn btn-blue"
                  disabled={eventIdx >= events.length - 1}
                  onClick={() => {
                    setIsPlaying(false);
                    nextIterationJump();
                  }}
                >
                  Next Iter
                </button>
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.78rem' }} className="font-mono">
                <label>
                  Speed{' '}
                  <select
                    aria-label="Replay speed"
                    className="field-select"
                    style={{ width: 'auto', minHeight: 28, padding: '0.1rem 0.4rem' }}
                    value={playbackSpeed}
                    onChange={(e) => setPlaybackSpeed(Number(e.target.value))}
                  >
                    <option value={0.5}>0.5x</option>
                    <option value={1}>1x</option>
                    <option value={2}>2x</option>
                    <option value={5}>5x</option>
                  </select>
                </label>
                <span style={{ color: 'var(--mint)' }}>
                  ev {Math.max(0, eventIdx + 1)}/{events.length} · it {replayState.iteration}
                </span>
              </div>
            </div>

            <input
              type="range"
              aria-label="Timeline event scrubber"
              min={0}
              max={Math.max(0, events.length - 1)}
              value={Math.max(0, eventIdx)}
              onChange={(e) => {
                setIsPlaying(false);
                setEventIdx(Number(e.target.value));
              }}
              style={{ width: '100%', accentColor: '#38E8B0' }}
            />
          </div>

          <ConvergenceChart
            series={
              activeResult
                ? [
                    {
                      label: `${activeResult.config.algorithm} (seed ${activeResult.config.seed})`,
                      color: '#38E8B0',
                      history: replayState.history,
                    },
                  ]
                : []
            }
            bksCost={workingInstance.bks.comparable ? workingInstance.bks.cost : null}
            height={190}
          />
        </section>

        {/* RIGHT COLUMN: Multi-Tab Inspector */}
        <aside
          className={`panel ${mobileSection === 'inspector' ? '' : 'lab-hide-mobile'}`}
          style={{ padding: '1rem', display: 'flex', flexDirection: 'column', gap: '0.85rem', alignSelf: 'start', minWidth: 0 }}
        >
          {/* KPI Header */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
            <div className="panel-solid" style={{ padding: '0.6rem 0.75rem' }}>
              <div style={{ fontSize: '0.7rem', color: 'var(--ivory-muted)' }}>VALIDATED COST</div>
              <div className="font-mono" style={{ fontSize: '1.25rem', fontWeight: 700, color: 'var(--mint)' }}>
                {replayState.bestCost ?? activeResult?.best_solution?.cost ?? '—'}
              </div>
              <div className="font-mono" style={{ fontSize: '0.68rem', color: 'var(--ivory-muted)' }}>
                {activeResult ? (activeResult.validation.valid ? 'Validator: PASS' : activeResult.status) : 'Not run yet'}
              </div>
            </div>
            <div className="panel-solid" style={{ padding: '0.6rem 0.75rem' }}>
              <div style={{ fontSize: '0.7rem', color: 'var(--ivory-muted)' }}>FLEET / BKS GAP</div>
              <div className="font-mono" style={{ fontSize: '1.25rem', fontWeight: 700, color: 'var(--blue)' }}>
                {replayState.bestRoutes.length || activeResult?.best_solution?.vehicle_count || 0} veh
              </div>
              <div className="font-mono" style={{ fontSize: '0.68rem', color: 'var(--ivory-muted)' }}>
                {activeResult?.metrics.gap_to_bks_pct != null
                  ? `Gap: ${activeResult.metrics.gap_to_bks_pct.toFixed(2)}%`
                  : `Evaluations: ${activeResult?.metrics.evaluations ?? 0}`}
              </div>
            </div>
          </div>

          {/* Inspector Tabs */}
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.35rem' }}>
            {(
              [
                ['routes', 'Routes'],
                ['customer', 'Nodes'],
                ['pheromone', 'Pheromone'],
                ['compare', 'Compare'],
                ['editor', 'Editor'],
              ] as const
            ).map(([id, lbl]) => (
              <button
                key={id}
                type="button"
                className={`btn ${inspectorTab === id ? 'btn-primary' : ''}`}
                style={{ minHeight: 30, padding: '0.2rem 0.55rem', fontSize: '0.74rem' }}
                onClick={() => setInspectorTab(id)}
              >
                {lbl}
              </button>
            ))}
          </div>

          {inspectorTab === 'routes' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.55rem', maxHeight: 480, overflowY: 'auto' }}>
              {replayState.bestRouteDetails.length === 0 ? (
                <div style={{ color: 'var(--ivory-muted)', fontSize: '0.84rem' }}>No closed routes at current playback event.</div>
              ) : (
                replayState.bestRouteDetails.map((rd, idx) => {
                  const st = getRouteStyle(idx);
                  return (
                    <div key={idx} className="panel-solid" style={{ padding: '0.65rem 0.75rem', borderLeft: `3px solid ${st.color}` }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', fontWeight: 600 }}>
                        <span style={{ color: st.color }}>
                          {st.badgeCode} ({st.patternLabel})
                        </span>
                        <span className="font-mono">
                          dist {rd.distance} · {rd.load}/{rd.capacity} ({Math.round(rd.utilization * 100)}%)
                        </span>
                      </div>
                      <div className="font-mono" style={{ fontSize: '0.74rem', color: 'var(--ivory-muted)', marginTop: '0.3rem', wordBreak: 'break-word' }}>
                        0 → {rd.stops.join(' → ')} → 0
                      </div>
                      <div style={{ marginTop: '0.35rem', height: 4, background: '#070B10', borderRadius: 4, overflow: 'hidden' }}>
                        <div style={{ width: `${Math.min(100, rd.utilization * 100)}%`, height: '100%', background: st.color }} />
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          )}

          {inspectorTab === 'customer' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.65rem' }}>
              <label className="field-label">
                Pick Node (Keyboard Accessible)
                <select
                  className="field-select font-mono"
                  value={selectedNode ?? ''}
                  onChange={(e) => setSelectedNode(e.target.value === '' ? null : Number(e.target.value))}
                >
                  <option value="">Select depot or customer...</option>
                  {workingInstance.nodes.map((n) => (
                    <option key={n.index} value={n.index}>
                      {n.is_depot ? `Depot #0 (orig ${n.original_id})` : `Customer #${n.index} (orig ${n.original_id}, q=${n.demand})`}
                    </option>
                  ))}
                </select>
              </label>

              {selectedNodeInfo && (
                <div className="panel-solid font-mono" style={{ padding: '0.75rem', fontSize: '0.8rem' }}>
                  <div>Node #{selectedNodeInfo.index} (orig ID {String(selectedNodeInfo.original_id)})</div>
                  <div>Demand: {selectedNodeInfo.demand} / Capacity Q: {workingInstance.capacity}</div>
                  {selectedNodeInfo.x != null && (
                    <div>Coords: ({selectedNodeInfo.x}, {selectedNodeInfo.y})</div>
                  )}
                  <div>
                    Assigned Vehicle:{' '}
                    {selectedNodeInfo.is_depot
                      ? 'Central Depot'
                      : assignedRouteIdx >= 0
                        ? `R${assignedRouteIdx + 1} (stop #${replayState.bestRoutes[assignedRouteIdx].indexOf(selectedNodeInfo.index) + 1})`
                        : 'Unassigned at current event'}
                  </div>
                </div>
              )}

              {replayState.candidatesSnapshot && (
                <div className="panel-solid" style={{ padding: '0.65rem', maxHeight: 280, overflowY: 'auto' }}>
                  <div style={{ fontSize: '0.75rem', fontWeight: 600, marginBottom: '0.35rem', color: 'var(--amber)' }}>
                    Active Decision Scores (at #{replayState.candidatesSnapshot.current_node}, rem cap {replayState.candidatesSnapshot.remaining_capacity})
                  </div>
                  <table style={{ width: '100%', fontSize: '0.72rem', borderCollapse: 'collapse' }} className="font-mono">
                    <thead>
                      <tr style={{ color: 'var(--ivory-muted)' }}>
                        <th align="left">Node</th>
                        <th align="right">q</th>
                        <th align="right">Prob / Mask</th>
                      </tr>
                    </thead>
                    <tbody>
                      {replayState.candidatesSnapshot.candidates.map((c) => (
                        <tr key={c.node}>
                          <td>#{c.node}</td>
                          <td align="right">{c.demand}</td>
                          <td align="right" style={{ color: c.feasible ? '#38E8B0' : '#F87171' }}>
                            {c.feasible ? `${(c.prob * 100).toFixed(1)}%` : c.mask_reason}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          {inspectorTab === 'pheromone' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.65rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: '0.76rem', color: 'var(--ivory-muted)' }}>
                  tau0 = {replayState.tau0?.toExponential(3) ?? '—'}
                </span>
                <div style={{ display: 'flex', gap: '0.3rem' }}>
                  <button type="button" className={`btn ${pheromoneScale === 'linear' ? 'btn-primary' : ''}`} style={{ minHeight: 26, padding: '0.1rem 0.45rem', fontSize: '0.7rem' }} onClick={() => setPheromoneScale('linear')}>Linear</button>
                  <button type="button" className={`btn ${pheromoneScale === 'log' ? 'btn-primary' : ''}`} style={{ minHeight: 26, padding: '0.1rem 0.45rem', fontSize: '0.7rem' }} onClick={() => setPheromoneScale('log')}>Log</button>
                </div>
              </div>
              <div className="panel-solid" style={{ padding: '0.6rem', maxHeight: 360, overflowY: 'auto' }}>
                <table style={{ width: '100%', fontSize: '0.74rem', borderCollapse: 'collapse' }} className="font-mono">
                  <thead>
                    <tr style={{ color: 'var(--ivory-muted)', borderBottom: '1px solid var(--border-subtle)' }}>
                      <th align="left" style={{ padding: '0.25rem' }}>Top Edge</th>
                      <th align="right" style={{ padding: '0.25rem' }}>tau</th>
                    </tr>
                  </thead>
                  <tbody>
                    {replayState.pheromoneEdges.slice(0, 20).map((e) => (
                      <tr key={`${e.u}-${e.v}`}>
                        <td style={{ padding: '0.25rem' }}>({e.u}, {e.v})</td>
                        <td align="right" style={{ padding: '0.25rem', color: '#38E8B0' }}>{e.tau.toFixed(6)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {inspectorTab === 'compare' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.65rem' }}>
              <label className="field-label">
                Run A
                <select className="field-select" value={compareLeftId} onChange={(e) => setCompareLeftId(e.target.value)}>
                  {savedRuns.map((r) => (
                    <option key={r.id} value={r.id}>{r.label} ({r.result.best_solution?.cost ?? 'fail'})</option>
                  ))}
                </select>
              </label>
              <label className="field-label">
                Run B
                <select className="field-select" value={compareRightId} onChange={(e) => setCompareRightId(e.target.value)}>
                  {savedRuns.map((r) => (
                    <option key={r.id} value={r.id}>{r.label} ({r.result.best_solution?.cost ?? 'fail'})</option>
                  ))}
                </select>
              </label>
              {compareLeft && compareRight && (
                <>
                  <div className="panel-solid font-mono" style={{ padding: '0.7rem', fontSize: '0.76rem' }}>
                    <div>A: {compareLeft.result.config.algorithm} → Cost {compareLeft.result.best_solution?.cost ?? '—'} ({compareLeft.result.best_solution?.vehicle_count ?? 0} veh)</div>
                    <div style={{ color: '#38E8B0' }}>B: {compareRight.result.config.algorithm} → Cost {compareRight.result.best_solution?.cost ?? '—'} ({compareRight.result.best_solution?.vehicle_count ?? 0} veh)</div>
                    {compareLeft.instance.id !== compareRight.instance.id && (
                      <div style={{ color: '#FFAD5C', marginTop: '0.25rem' }}>Note: Runs use different instances ({compareLeft.instance.id} vs {compareRight.instance.id}).</div>
                    )}
                  </div>
                  <ConvergenceChart
                    series={[
                      { label: `A: ${compareLeft.config.algorithm}`, color: '#FFAD5C', history: compareLeft.result.history, dashed: true },
                      { label: `B: ${compareRight.config.algorithm}`, color: '#38E8B0', history: compareRight.result.history },
                    ]}
                    showEntropy={false}
                    height={175}
                    title="Side-by-Side Convergence"
                  />
                </>
              )}
            </div>
          )}

          {inspectorTab === 'editor' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
              <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap' }}>
                <button type="button" className="btn btn-blue" style={{ flex: 1, fontSize: '0.75rem' }} onClick={() => generateSeededScenario('uniform', 14)}>
                  Gen Uniform (14)
                </button>
                <button type="button" className="btn btn-mint badge-mint" style={{ flex: 1, fontSize: '0.75rem' }} onClick={() => generateSeededScenario('clustered', 16)}>
                  Gen Clustered (16)
                </button>
              </div>
              <input
                ref={importInputRef}
                type="file"
                accept="application/json"
                style={{ display: 'none' }}
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) handleImportInstanceJson(file);
                }}
              />
              <button type="button" className="btn" onClick={() => importInputRef.current?.click()}>
                <Upload size={14} /> Import Instance JSON
              </button>

              <div style={{ maxHeight: 280, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '0.35rem' }}>
                {workingInstance.nodes.map((n) => (
                  <div
                    key={n.index}
                    className="panel-solid"
                    style={{ padding: '0.4rem 0.55rem', display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '0.4rem', fontSize: '0.76rem' }}
                  >
                    <span className="font-mono" style={{ color: n.is_depot ? '#5CB8FF' : '#EDEFE9' }}>
                      {n.is_depot ? 'Depot' : `#${n.index}`} ({n.x},{n.y})
                    </span>
                    {!n.is_depot && (
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                        <label style={{ fontSize: '0.7rem', color: 'var(--ivory-muted)' }}>
                          q=
                          <input
                            type="number"
                            min={0}
                            className="field-input font-mono"
                            style={{ width: 52, minHeight: 26, padding: '0.1rem 0.3rem', display: 'inline-block', marginLeft: 3 }}
                            value={n.demand}
                            onChange={(e) => {
                              const val = Math.max(0, Number(e.target.value) || 0);
                              mutateCustomNodes((nodes) =>
                                nodes.map((item) => (item.index === n.index ? { ...item, demand: val } : item))
                              );
                            }}
                          />
                        </label>
                        <button
                          type="button"
                          className="btn btn-danger"
                          aria-label={`Remove customer ${n.index}`}
                          style={{ minHeight: 26, padding: '0.1rem 0.4rem' }}
                          onClick={() =>
                            mutateCustomNodes((nodes) => nodes.filter((item) => item.index !== n.index))
                          }
                        >
                          <Trash2 size={12} />
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Balanced Telemetry & Validator Footer Card (eliminates right-column empty void) */}
          <div className="wireframe-card font-mono" style={{ padding: '0.75rem', fontSize: '0.72rem', display: 'flex', flexDirection: 'column', gap: '0.38rem', marginTop: '0.15rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--ivory-muted)' }}>
              <span>CAPACITY CHECK</span>
              <span style={{ color: feasibility.feasibleNecessary ? 'var(--mint)' : 'var(--danger)' }}>
                K_min={feasibility.capacityLowerBoundK} · {feasibility.feasibleNecessary ? 'PASS' : 'FAIL'}
              </span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--ivory-muted)' }}>
              <span>EDGE ENTROPY H_norm</span>
              <span style={{ color: 'var(--blue)' }}>
                {replayState.history.length > 0
                  ? replayState.history[replayState.history.length - 1].normalized_entropy.toFixed(4)
                  : '—'}
              </span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--ivory-muted)' }}>
              <span>ACTIVE SOLVER</span>
              <span style={{ color: 'var(--ivory)' }}>{activeResult?.config.algorithm ?? algorithm} (seed {activeResult?.config.seed ?? seed})</span>
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}
