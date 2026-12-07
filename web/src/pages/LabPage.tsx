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
import { getRouteStyle, getRouteColor } from '../contracts/types';
import { OFFLINE_CATALOG, OFFLINE_INSTANCES, OFFLINE_TRACES } from '../data/offlineData';
import {
  cancelRun,
  createRun,
  fetchInstance,
  fetchInstances,
  fetchRunResult,
  subscribeRunEvents,
} from '../services/apiClient';
import { computeNecessaryFeasibility, computeRouteDistance, reconstructReplayState } from '../engine/replayMachine';
import type { CameraMode } from '../three/CityScene3D';
import { LazyCityScene } from '../components/LazyCityScene';
import { RouteMap2D } from '../components/RouteMap2D';
import { ConvergenceChart } from '../components/ConvergenceChart';
import './LabPage.css';

function asRecord(value: unknown): Record<string, any> | null {
  return value !== null && typeof value === 'object' && !Array.isArray(value) ? value as Record<string, any> : null;
}

function importedInstance(value: unknown): Instance {
  const data = asRecord(value);
  const finite = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v);
  const fail = (detail: string): never => { throw new Error(`Invalid instance JSON: ${detail}`); };
  if (!data) return fail('expected an instance object.');
  if (data.schema_version != null && data.schema_version !== '1.0') return fail('unsupported schema version.');
  if (typeof data.id !== 'string' || !data.id.trim() || typeof data.name !== 'string' || !data.name.trim()) return fail('id and name are required.');
  if (!finite(data.capacity) || data.capacity <= 0) return fail('capacity must be a positive finite number.');
  if (!Array.isArray(data.nodes) || data.nodes.length < 1 || data.nodes.length > 251) return fail('provide a depot and at most 250 customers.');
  if (data.edge_weight_type !== 'EUC_2D' && data.edge_weight_type !== 'EXPLICIT') return fail('unsupported edge weight type.');
  if (data.objective_unit != null && !['integer_tsplib', 'float'].includes(data.objective_unit)) return fail('unsupported objective unit.');
  const ids = new Set<string>();
  const nodes = data.nodes.map((raw: unknown, index: number) => {
    const node = asRecord(raw);
    if (!node || node.index !== index || typeof node.is_depot !== 'boolean' || node.is_depot !== (index === 0)) return fail(`node ${index} must use normalized indices and depot flags.`);
    if (!(typeof node.original_id === 'string' || (finite(node.original_id) && Number.isInteger(node.original_id)))) return fail(`node ${index} has an invalid original ID.`);
    if (ids.has(String(node.original_id))) return fail('original node IDs must be unique.');
    ids.add(String(node.original_id));
    if (!finite(node.demand) || node.demand < 0 || (index === 0 && node.demand !== 0)) return fail(`node ${index} has an invalid demand.`);
    for (const axis of ['x', 'y']) {
      if (node[axis] != null && !finite(node[axis])) return fail(`node ${index} has a nonfinite coordinate.`);
      if (data.edge_weight_type === 'EUC_2D' && !finite(node[axis])) return fail(`node ${index} needs x and y coordinates.`);
    }
    return { index, original_id: node.original_id, demand: node.demand, x: node.x ?? null, y: node.y ?? null, is_depot: index === 0 };
  });
  if (!(typeof data.depot_id === 'string' || (finite(data.depot_id) && Number.isInteger(data.depot_id))) || String(data.depot_id) !== String(nodes[0].original_id)) return fail('depot_id must match node 0 original_id.');
  const fleet = data.fleet_policy == null ? { mode: 'unrestricted', max_vehicles: null } : asRecord(data.fleet_policy);
  if (!fleet || !['unrestricted', 'fixed_max', 'min_fleet_check'].includes(fleet.mode)) return fail('invalid fleet policy.');
  if (fleet.mode === 'unrestricted' ? fleet.max_vehicles != null : !Number.isInteger(fleet.max_vehicles) || fleet.max_vehicles < 1) return fail('fleet limit must match the selected fleet policy.');
  const bks = data.bks == null ? { cost: null, min_vehicles: null, comparable: false, proven_optimal: false } : asRecord(data.bks);
  if (!bks || (bks.cost != null && (!finite(bks.cost) || bks.cost < 0)) || (bks.min_vehicles != null && (!Number.isInteger(bks.min_vehicles) || bks.min_vehicles < 1)) || typeof bks.comparable !== 'boolean' || typeof bks.proven_optimal !== 'boolean') return fail('invalid BKS metadata.');
  const provenance = data.provenance == null ? {} : asRecord(data.provenance);
  if (!provenance) return fail('provenance must be an object.');
  for (const key of ['url', 'sha256', 'license', 'snapshot_date', 'fleet_policy_source']) {
    if (provenance[key] != null && typeof provenance[key] !== 'string') return fail(`invalid provenance ${key}.`);
  }
  const toInternal: Record<string, number> = Object.create(null);
  const toOriginal: Record<string, string | number> = Object.create(null);
  nodes.forEach((node) => { toInternal[String(node.original_id)] = node.index; toOriginal[node.index] = node.original_id; });
  if (data.id_map != null) {
    const map = asRecord(data.id_map);
    if (!map || !asRecord(map.to_internal) || !asRecord(map.to_original) || Object.keys(map.to_internal).length !== nodes.length || Object.keys(map.to_original).length !== nodes.length || nodes.some((node) => map.to_internal[String(node.original_id)] !== node.index || String(map.to_original[node.index]) !== String(node.original_id))) return fail('id_map must match every node reversibly.');
  }
  let matrix: number[][] | null = null;
  if (data.edge_weight_type === 'EXPLICIT') {
    const raw = data.explicit_matrix;
    if (!Array.isArray(raw) || raw.length !== nodes.length || raw.some((row: unknown) => !Array.isArray(row) || row.length !== nodes.length || row.some((entry: unknown) => !finite(entry) || entry < 0))) return fail('explicit_matrix must be a finite square nonnegative matrix.');
    matrix = raw.map((row: number[]) => [...row]);
    if (matrix!.some((row, i) => Math.abs(row[i]) > 1e-12 || row.some((entry, j) => Math.abs(entry - matrix![j][i]) > 1e-9))) return fail('explicit_matrix must be symmetric with a zero diagonal.');
  } else if (data.explicit_matrix != null) return fail('EUC_2D instances cannot contain an explicit matrix.');
  return { schema_version: '1.0', id: data.id, name: data.name, source: typeof data.source === 'string' ? data.source : 'custom', provenance, edge_weight_type: data.edge_weight_type, objective_unit: data.objective_unit ?? 'integer_tsplib', depot_id: nodes[0].original_id, nodes, id_map: { to_internal: toInternal, to_original: toOriginal }, capacity: data.capacity, fleet_policy: { mode: fleet.mode, max_vehicles: fleet.max_vehicles ?? null }, explicit_matrix: matrix, bks: { ...bks, source: typeof bks.source === 'string' ? bks.source : null } } as Instance;
}

function objectiveFingerprint(instance: Instance): string {
  return JSON.stringify({ edge_weight_type: instance.edge_weight_type, objective_unit: instance.objective_unit, capacity: instance.capacity, fleet_policy: instance.fleet_policy, nodes: instance.nodes.map(({ original_id, x, y, demand, is_depot }) => ({ original_id, x, y, demand, is_depot })), explicit_matrix: instance.explicit_matrix });
}

function importedReplay(raw: Record<string, any>, instance: Instance): { result: RunResult | null; events: TraceEvent[] } {
  if (raw.result == null) return { result: null, events: [] };
  const result = asRecord(raw.result);
  const fail = (): never => { throw new Error('Invalid replay JSON: result, configuration, routes, or event payload does not match this instance.'); };
  const number = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v);
  const node = (v: unknown): v is number => number(v) && Number.isInteger(v) && v >= 0 && v < instance.nodes.length;
  const route = (v: unknown): v is number[] => Array.isArray(v) && v.length > 0 && v.every((stop) => node(stop) && stop > 0);
  const routes = (v: unknown): v is number[][] => Array.isArray(v) && v.every(route);
  const matrix = (v: unknown): boolean => Array.isArray(v) && v.length === instance.nodes.length && v.every((row) => Array.isArray(row) && row.length === instance.nodes.length && row.every((entry) => number(entry) && entry >= 0));
  const edges = (v: unknown): boolean => Array.isArray(v) && v.every((edge) => asRecord(edge) && node(edge.u) && node(edge.v) && number(edge.tau) && edge.tau >= 0);
  const cfg = asRecord(result?.config);
  const validation = asRecord(result?.validation);
  const metrics = asRecord(result?.metrics);
  if (!result || result.schema_version !== '1.0' || typeof result.run_id !== 'string' || result.instance_id !== instance.id || !['feasible', 'no_feasible_found', 'invalid_input', 'proven_infeasible', 'cancelled', 'error'].includes(result.status) || !cfg || cfg.instance_id !== instance.id || !['as', 'acs', 'mmas', 'hybrid_aco', 'nearest_neighbor', 'clarke_wright', 'exact_dp'].includes(cfg.algorithm) || !Number.isInteger(cfg.seed) || cfg.seed < 0 || !validation || typeof validation.valid !== 'boolean' || !Array.isArray(validation.errors) || validation.errors.some((error: unknown) => typeof error !== 'string') || !metrics || !Array.isArray(result.history) || !edges(result.final_pheromone_top_edges) || (result.final_pheromone_matrix != null && !matrix(result.final_pheromone_matrix))) return fail();
  for (const key of ['ants', 'iterations', 'alpha', 'beta', 'rho', 'q0', 'xi']) if (!number(cfg[key]) || cfg[key] < 0) return fail();
  if (!Number.isInteger(cfg.ants) || cfg.ants < 1 || cfg.ants > 200 || !Number.isInteger(cfg.iterations) || cfg.iterations < 1 || cfg.iterations > 1000 || ['rho', 'q0', 'xi'].some((key) => cfg[key] > 1) || (cfg.time_budget_sec != null && (!number(cfg.time_budget_sec) || cfg.time_budget_sec < .1 || cfg.time_budget_sec > 120)) || (cfg.candidate_list_size != null && (!Number.isInteger(cfg.candidate_list_size) || cfg.candidate_list_size < 1))) return fail();
  if (!['none', '2opt', '2opt_relocate', '2opt_relocate_swap', '2opt_relocate_swap_star'].includes(cfg.local_search) || !['teaching', 'benchmark'].includes(cfg.telemetry_mode)) return fail();
  if (cfg.algorithm === 'hybrid_aco' && cfg.local_search === 'none') return fail();
  for (const key of ['tau0', 'deposit_constant', 'epsilon', 'tau_min', 'tau_max']) if (cfg[key] != null && (!number(cfg[key]) || cfg[key] <= 0)) return fail();
  for (const key of ['evaluations', 'elapsed_ms', 'feasible_constructions', 'failed_constructions']) if (!number(metrics[key]) || metrics[key] < 0) return fail();
  for (const key of ['tau0', 'gap_to_bks_pct', 'time_to_first_feasible_ms', 'time_to_best_ms']) if (metrics[key] != null && !number(metrics[key])) return fail();
  if (result.history.some((h: any) => !asRecord(h) || !Number.isInteger(h.iteration) || h.iteration < 1 || ['failed_ants', 'unique_edges', 'normalized_entropy', 'elapsed_ms'].some((key) => !number(h[key])) || ['best_cost', 'iter_best_cost', 'iter_mean_cost'].some((key) => h[key] != null && !number(h[key])))) return fail();
  if (result.best_solution != null) {
    const sol = asRecord(result.best_solution);
    if (!sol || !number(sol.cost) || !Array.isArray(sol.routes) || sol.vehicle_count !== sol.routes.length) return fail();
    const visited: number[] = [];
    let cost = 0;
    for (const rd of sol.routes) {
      if (!asRecord(rd) || !route(rd.stops) || !Array.isArray(rd.original_stops) || !Array.isArray(rd.segment_distances) || rd.segment_distances.some((entry: unknown) => !number(entry)) || !number(rd.load) || !number(rd.capacity) || !number(rd.utilization) || !number(rd.distance)) return fail();
      const computed = computeRouteDistance(instance, rd.stops);
      if (computed.load > instance.capacity + 1e-9 || Math.abs(computed.distance - rd.distance) > 1e-6 || Math.abs(computed.load - rd.load) > 1e-9 || rd.capacity !== instance.capacity || rd.original_stops.length !== rd.stops.length || rd.original_stops.some((id: unknown, index: number) => String(id) !== String(instance.nodes[rd.stops[index]].original_id)) || rd.segment_distances.length !== computed.segments.length || rd.segment_distances.some((distance: number, index: number) => Math.abs(distance - computed.segments[index]) > 1e-6)) return fail();
      cost += computed.distance;
      visited.push(...rd.stops);
    }
    if (visited.length !== instance.nodes.length - 1 || new Set(visited).size !== visited.length || Math.abs(cost - sol.cost) > 1e-6 || (instance.fleet_policy.max_vehicles != null && sol.routes.length > instance.fleet_policy.max_vehicles)) return fail();
  } else if (result.status === 'feasible' || validation.valid) return fail();
  const events = raw.events ?? [];
  if (!Array.isArray(events) || events.length > 100000) return fail();
  let previousSeq = 0;
  const eventTypes = ['run_started', 'ant_started', 'candidates_scored', 'edge_selected', 'route_closed', 'ant_finished', 'local_search_applied', 'iteration_finished', 'pheromone_delta', 'pheromone_snapshot', 'best_updated', 'run_finished', 'run_failed', 'cancelled'];
  const finitePayload = (value: unknown): boolean => {
    if (typeof value === 'number') return Number.isFinite(value);
    if (Array.isArray(value)) return value.every(finitePayload);
    if (value !== null && typeof value === 'object') return Object.values(value).every(finitePayload);
    return true;
  };
  for (const event of events) {
    if (!asRecord(event) || event.schema_version !== '1.0' || event.run_id !== result.run_id || !Number.isInteger(event.seq) || event.seq <= previousSeq || event.seed !== cfg.seed || !number(event.iteration) || !number(event.monotonic_ts_ms) || !eventTypes.includes(event.event_type) || !asRecord(event.payload) || !finitePayload(event.payload)) return fail();
    previousSeq = event.seq;
    const p = event.payload;
    if (p.routes != null && !routes(p.routes)) return fail();
    if (p.stops != null && !route(p.stops)) return fail();
    if (event.event_type === 'candidates_scored' && (!node(p.current_node) || !node(p.chosen_node) || !number(p.current_load) || !number(p.remaining_capacity) || !Array.isArray(p.candidates) || p.candidates.some((c: any) => !asRecord(c) || !node(c.node) || typeof c.feasible !== 'boolean' || ['demand', 'tau', 'eta', 'score', 'prob'].some((key) => !number(c[key]))))) return fail();
    if (event.event_type === 'edge_selected' && (!node(p.from_node) || !node(p.to_node) || !number(p.tau_after))) return fail();
    if (event.event_type === 'pheromone_delta' && (!Array.isArray(p.edges) || p.edges.some((edge: any) => !asRecord(edge) || !node(edge.u) || !node(edge.v) || !number(edge.tau_after)))) return fail();
    if (event.event_type === 'pheromone_snapshot' && ((p.matrix != null && !matrix(p.matrix)) || (p.top_edges != null && !edges(p.top_edges)))) return fail();
  }
  return { result: result as RunResult, events: events as TraceEvent[] };
}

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
  const [acoVariant, setAcoVariant] = useState<'acs' | 'as' | 'mmas'>('acs');
  const [seed, setSeed] = useState<number>(42);
  const [ants, setAnts] = useState<number>(12);
  const [iterations, setIterations] = useState<number>(30);
  const [alpha, setAlpha] = useState<number>(1.0);
  const [beta, setBeta] = useState<number>(2.5);
  const [rho, setRho] = useState<number>(0.1);
  const [q0, setQ0] = useState<number>(0.9);
  const [xi, setXi] = useState<number>(0.1);
  const [localSearch, setLocalSearch] = useState<LocalSearchMode>('2opt_relocate_swap_star');
  const [lsTopK, setLsTopK] = useState<string>('4');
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
  const [selectedRouteIdx, setSelectedRouteIdx] = useState<number | null>(null);
  const [followRouteIdx, setFollowRouteIdx] = useState<number | null>(null);
  const [stageTheme, setStageTheme] = useState<'light' | 'dark'>('light');
  const [inspectorTab, setInspectorTab] = useState<'routes' | 'customer' | 'pheromone' | 'compare' | 'editor'>('routes');
  const [mobileSection, setMobileSection] = useState<'scene' | 'controls' | 'inspector'>('scene');
  const [editModeAdd, setEditModeAdd] = useState(false);
  const [fpsSample, setFpsSample] = useState<number | null>(null);
  const [local2DMode, setLocal2DMode] = useState(false);

  const sseCleanupRef = useRef<(() => void) | null>(null);
  const runEpochRef = useRef(0);
  const computingRef = useRef(false);
  const cancelPendingRef = useRef(false);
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
      runEpochRef.current += 1;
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
    if (computingRef.current) return;
    const selectionEpoch = ++runEpochRef.current;
    setSelectedInstanceId(iid);
    let inst = instanceMap[iid];
    if (!inst && apiOnline) {
      try {
        inst = await fetchInstance(iid);
        if (selectionEpoch !== runEpochRef.current || computingRef.current) return;
        setInstanceMap((m) => ({ ...m, [iid]: inst }));
      } catch (err: any) {
        if (selectionEpoch !== runEpochRef.current || computingRef.current) return;
        setSelectedInstanceId(workingInstance.id);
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
    if (computingRef.current) return;
    runEpochRef.current += 1;
    sseCleanupRef.current?.();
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
    setAcoVariant(bundle.config.aco_variant ?? 'acs');
    setSeed(bundle.config.seed);
    setAnts(bundle.config.ants);
    setIterations(bundle.config.iterations);
    setAlpha(bundle.config.alpha);
    setBeta(bundle.config.beta);
    setRho(bundle.config.rho);
    setQ0(bundle.config.q0);
    setXi(bundle.config.xi);
    setLocalSearch(bundle.config.local_search === 'none' ? '2opt_relocate_swap' : bundle.config.local_search);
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
    if (computingRef.current) return;
    if (!apiOnline) {
      setRunError('Backend API is offline. Select an embedded verified trace below or start `uvicorn api.main:app --port 8000`.');
      return;
    }
    setRunError(null);
    sseCleanupRef.current?.();
    const launchEpoch = ++runEpochRef.current;
    const isCurrentRun = () => runEpochRef.current === launchEpoch;
    computingRef.current = true;

    const targetInst = buildImmutableRunInstance();
    setWorkingInstance(targetInst);
    setInstanceMap((m) => ({ ...m, [targetInst.id]: targetInst }));
    setSelectedInstanceId(targetInst.id);

    const nCust = targetInst.nodes.length - 1;
    const lockAlpha = algorithm === 'acs' || (algorithm === 'hybrid_aco' && acoVariant === 'acs');
    const effectiveAlpha = lockAlpha ? 1.0 : alpha;
    const clNum = candidateListSize.trim() ? Number(candidateListSize) : null;
    const topKNum = lsTopK.trim() ? Number(lsTopK) : null;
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
      local_search: algorithm === 'hybrid_aco' ? (localSearch === 'none' ? '2opt_relocate_swap_star' : localSearch) : 'none',
      candidate_list_size: clNum && clNum >= 1 ? clNum : null,
      telemetry_mode: telemetry,
      aco_variant: acoVariant,
      ls_top_k: algorithm === 'hybrid_aco' && topKNum && topKNum >= 1 ? topKNum : null,
    };

    try {
      setIsComputing(true);
      setIsPlaying(false);
      setActiveRunId(null);
      cancelPendingRef.current = false;
      setActiveResult(null);
      setEventsInstanceId(targetInst.id);
      setEvents([]);
      setEventIdx(-1);

      const isCatalogKnown = catalog.some((c) => c.id === targetInst.id) && targetInst.source !== 'custom';
      const created = await createRun(
        isCatalogKnown ? { instance_id: targetInst.id, config: cfg } : { instance: targetInst, config: cfg }
      );
      if (!isCurrentRun()) return;
      setActiveRunId(created.run_id);
      if (cancelPendingRef.current) {
        cancelPendingRef.current = false;
        cancelRun(created.run_id).catch(() => {});
      }

      const streamed: TraceEvent[] = [];
      let flushTimer: number | null = null;
      let reconnectTimer: number | null = null;
      const flushEvents = () => {
        flushTimer = null;
        if (!isCurrentRun()) return;
        setEvents(streamed.slice());
        setEventIdx(streamed.length - 1);
      };

      const completeResult = (finalRes: RunResult) => {
        if (!isCurrentRun()) return;
        setActiveResult(finalRes);
        setSavedRuns((prev) => [{ id: finalRes.run_id, label: `${targetInst.id} · ${cfg.algorithm} (seed ${cfg.seed})`, instance: targetInst, config: cfg, result: finalRes, events: streamed.slice() }, ...prev.filter((r) => r.id !== finalRes.run_id)]);
        computingRef.current = false;
        setIsComputing(false);
        setRunError(null);
      };
      const callbacks = {
        onEvent: (ev: TraceEvent) => {
          if (!isCurrentRun() || (streamed.length > 0 && ev.seq <= streamed[streamed.length - 1].seq)) return;
          streamed.push(ev);
          if (flushTimer === null) {
            flushTimer = window.setTimeout(flushEvents, 90);
          }
        },
        onTerminal: async () => {
          if (!isCurrentRun()) return;
          if (flushTimer !== null) {
            window.clearTimeout(flushTimer);
            flushTimer = null;
          }
          setEvents(streamed.slice());
          setEventIdx(Math.max(0, streamed.length - 1));
          try {
            const finalRes = await fetchRunResult(created.run_id);
            completeResult(finalRes);
          } catch (e: any) {
            if (!isCurrentRun()) return;
            computingRef.current = false;
            setIsComputing(false);
            setRunError(e?.message ?? 'Failed to fetch final validated result');
          }
        },
        onError: async (msg: string) => {
          if (!isCurrentRun()) return;
          if (flushTimer !== null) {
            window.clearTimeout(flushTimer);
            flushTimer = null;
          }
          setEvents(streamed.slice());
          setEventIdx(Math.max(0, streamed.length - 1));
          try {
            const finalRes = await fetchRunResult(created.run_id);
            completeResult(finalRes);
          } catch {
            if (!isCurrentRun()) return;
            setRunError(`${msg} Reconnecting to the same run; editing stays locked until it finishes.`);
            reconnectTimer = window.setTimeout(() => {
              reconnectTimer = null;
              if (isCurrentRun()) closeSse = subscribeRunEvents(created.run_id, streamed[streamed.length - 1]?.seq ?? 0, callbacks);
            }, 1000);
          }
        },
      };
      let closeSse = subscribeRunEvents(created.run_id, 0, callbacks);
      sseCleanupRef.current = () => {
        if (flushTimer !== null) {
          window.clearTimeout(flushTimer);
          flushTimer = null;
        }
        if (reconnectTimer !== null) window.clearTimeout(reconnectTimer);
        closeSse();
      };
    } catch (err: any) {
      if (!isCurrentRun()) return;
      computingRef.current = false;
      setIsComputing(false);
      setRunError(err?.message ?? 'Failed to launch solve run');
    }
  };

  const handleCancelRun = async () => {
    if (!apiOnline) return;
    if (!activeRunId) {
      cancelPendingRef.current = true;
      return;
    }
    try {
      await cancelRun(activeRunId);
    } catch (err: any) {
      setRunError(err?.message ?? 'Cancel request failed');
    }
  };

  // Custom Scenario Editor Helpers (create new immutable custom instance)
  const mutateCustomNodes = (mutator: (nodes: Instance['nodes']) => Instance['nodes']) => {
    if (computingRef.current) return;
    runEpochRef.current += 1;
    const updatedNodes = mutator(workingInstance.nodes).map((n, idx) => ({
      ...n,
      index: idx,
    }));
    if (updatedNodes.some((node) => node.x == null || node.y == null)) {
      setRunError('This explicit matrix has no editable geometry. Generate a scenario or import a complete instance to change it.');
      return;
    }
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
      depot_id: updatedNodes[0].original_id,
      edge_weight_type: 'EUC_2D',
      objective_unit: 'integer_tsplib',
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
      run_id: activeResult?.run_id ?? null,
      config: activeResult?.config ?? null,
      result: activeResult,
      events,
      detail_downsampled: activeResult?.config.telemetry_mode === 'benchmark' || events.some((event) => event.payload.detail_downsampled === true),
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

  const handleExportResult = () => {
    if (!activeResult) return;
    const url = URL.createObjectURL(new Blob([JSON.stringify(activeResult, null, 2)], { type: 'application/json' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = `${workingInstance.id}_${activeResult.config.algorithm}_result.json`;
    link.click();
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
    if (computingRef.current) return;
    const importEpoch = ++runEpochRef.current;
    try {
      if (file.size > 64 * 1024 * 1024) throw new Error('Import limit is 64 MiB. Use a downsampled trace bundle.');
      const text = await file.text();
      if (importEpoch !== runEpochRef.current || computingRef.current) return;
      const parsed = asRecord(JSON.parse(text));
      if (!parsed) throw new Error('Invalid JSON: expected an instance or replay bundle.');
      const inst = importedInstance(parsed.instance ?? parsed);
      const replay = importedReplay(parsed, inst);
      sseCleanupRef.current?.();
      setWorkingInstance(inst);
      setInstanceMap((previous) => ({ ...previous, [inst.id]: inst }));
      setCapacityOverride(inst.capacity);
      setFleetMode(inst.fleet_policy?.mode ?? 'unrestricted');
      setSelectedInstanceId(inst.id);
      setMaxVehicles(inst.fleet_policy.max_vehicles ?? Math.max(1, Math.ceil(inst.nodes.reduce((sum, node) => sum + node.demand, 0) / inst.capacity)));
      setActiveResult(replay.result);
      setEventsInstanceId(inst.id);
      setEvents(replay.events);
      setEventIdx(replay.events.length - 1);
      setSelectedNode(null);
      setIsPlaying(false);
      if (replay.result) {
        const config = replay.result.config;
        setAlgorithm(config.algorithm);
        setAcoVariant(config.aco_variant ?? 'acs');
        setSeed(config.seed);
        setAnts(config.ants);
        setIterations(config.iterations);
        setAlpha(config.alpha);
        setBeta(config.beta);
        setRho(config.rho);
        setQ0(config.q0);
        setXi(config.xi);
        setLocalSearch(config.local_search === 'none' ? '2opt_relocate_swap_star' : config.local_search);
        setLsTopK(config.ls_top_k != null ? String(config.ls_top_k) : '');
        setSavedRuns((previous) => [{ id: replay.result!.run_id, label: `${inst.id} · imported ${replay.result!.config.algorithm}`, instance: inst, config: replay.result!.config, result: replay.result!, events: replay.events }, ...previous.filter((run) => run.id !== replay.result!.run_id)]);
      }
      setRunError(null);
    } catch (err: any) {
      setRunError(err?.message ?? 'Failed to import instance JSON');
    }
  };

  const isAcoAlgo = algorithm === 'as' || algorithm === 'acs' || algorithm === 'mmas' || algorithm === 'hybrid_aco';
  const showQ0Xi = algorithm === 'acs' || (algorithm === 'hybrid_aco' && acoVariant === 'acs');
  const lockAlphaField = showQ0Xi;
  const selectedNodeInfo = selectedNode != null ? workingInstance.nodes[selectedNode] : null;
  const assignedRouteIdx =
    selectedNode != null && selectedNode > 0
      ? replayState.bestRoutes.findIndex((r) => r.includes(selectedNode))
      : -1;

  const compareLeft = savedRuns.find((r) => r.id === compareLeftId) ?? savedRuns[0];
  const compareRight = savedRuns.find((r) => r.id === compareRightId) ?? savedRuns[1] ?? savedRuns[0];
  const comparableRuns = compareLeft && compareRight && objectiveFingerprint(compareLeft.instance) === objectiveFingerprint(compareRight.instance);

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

  const bksGapStr =
    replayState.bestCost != null && workingInstance.bks.comparable && workingInstance.bks.cost != null && workingInstance.bks.cost > 0
      ? `${((100 * (replayState.bestCost - workingInstance.bks.cost)) / workingInstance.bks.cost).toFixed(2)}%`
      : null;

  return (
    <div className="lab-workbench-outer">
      <div className="lab-workbench">
        <header className="lab-page-heading">
          <div>
            <span className="lab-eyebrow">ROUTE OPTIMIZATION / SWARM LABORATORY</span>
            <h1>Routing laboratory</h1>
            <p>Configure scenarios, inspect real-time swarm decisions, and validate fleet routes interactively.</p>
          </div>
          <div className="lab-header-actions">
            <button type="button" className="btn btn-light-outline" onClick={handleExportJson} disabled={isComputing} title="Download instance, config, result, and replay events">
              <Download size={14} /> JSON
            </button>
            <button type="button" className="btn btn-light-outline" onClick={handleExportResult} disabled={isComputing || !activeResult} title="RunResult JSON for solver.cli validate --solution">
              Result JSON
            </button>
            <button type="button" className="btn btn-light-outline" onClick={handleExportCsv}>
              <Download size={14} /> CSV
            </button>
          </div>
        </header>

        {/* Truck&Co 4-Card KPI Strip */}
        <div className="lab-kpi-strip">
          <div className="lab-kpi-card">
            <span className="lab-kpi-label">Validated Cost</span>
            <div className="lab-kpi-row">
              <span className="lab-kpi-value">{replayState.bestCost ?? '—'}</span>
              <span className="lab-kpi-pill lab-kpi-pill--lime">
                {replayState.bestCost != null ? 'Validated incumbent' : 'Pending'}
              </span>
            </div>
          </div>
          <div className="lab-kpi-card">
            <span className="lab-kpi-label">Active Routes</span>
            <div className="lab-kpi-row">
              <span className="lab-kpi-value">{replayState.bestRoutes.length} veh</span>
              <span className="lab-kpi-pill lab-kpi-pill--violet">
                K_min = {feasibility.capacityLowerBoundK} · {feasibility.feasibleNecessary ? 'PASS' : 'FAIL'}
              </span>
            </div>
          </div>
          <div className="lab-kpi-card">
            <span className="lab-kpi-label">BKS Gap / Status</span>
            <div className="lab-kpi-row">
              <span className="lab-kpi-value">{bksGapStr ?? (replayState.bestCost != null ? 'Valid' : '—')}</span>
              <span className="lab-kpi-pill lab-kpi-pill--dark">
                {activeResult?.config.algorithm ?? algorithm}
              </span>
            </div>
          </div>
          <div className="lab-kpi-card">
            <span className="lab-kpi-label">Pheromone Entropy H_norm</span>
            <div className="lab-kpi-row">
              <span className="lab-kpi-value">
                {replayState.history.length > 0 ? replayState.history[replayState.history.length - 1].normalized_entropy.toFixed(3) : '—'}
              </span>
              <span className="lab-kpi-pill lab-kpi-pill--lime">seed {activeResult?.config.seed ?? seed}</span>
            </div>
          </div>
        </div>

        {/* Mobile Section Tabs */}
        <div className="show-mobile-flex" style={{ gap: '0.4rem', marginBottom: '0.75rem' }}>
          {(['scene', 'controls', 'inspector'] as const).map((tab) => (
            <button
              key={tab}
              type="button"
              className={`btn ${mobileSection === tab ? 'btn-violet' : 'btn-light-outline'}`}
              style={{ flex: 1, textTransform: 'capitalize' }}
              onClick={() => setMobileSection(tab)}
            >
              {tab}
            </button>
          ))}
        </div>

        {/* Status Banner */}
        <div className="lab-status-bar">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem', flexWrap: 'wrap' }}>
            <span className={`badge ${apiOnline ? 'badge-mint' : 'badge-amber'}`}>
              <Activity size={12} /> {apiOnline ? 'Live Multiprocessing Worker Ready' : 'Offline Deterministic Trace Replay'}
            </span>
            <span className="font-mono" style={{ fontSize: '0.78rem', color: '#52576A' }}>
              {replayState.statusNote}
            </span>
          </div>
          <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
            {fpsSample != null && <span className="badge badge-violet font-mono">{fpsSample} FPS</span>}
            <span className="font-mono" style={{ fontSize: '0.75rem', color: '#52576A' }}>
              {isComputing ? 'Live solve active' : events.length ? `${events.length} events` : 'Scenario ready'}
            </span>
          </div>
        </div>

        {runError && (
          <div
            role="alert"
            className="lab-card-white"
            style={{
              padding: '0.75rem 1rem',
              marginBottom: '0.9rem',
              borderColor: '#EF4444',
              background: '#FEF2F2',
              color: '#991B1B',
              fontSize: '0.84rem',
            }}
          >
            {runError}
          </div>
        )}

        {/* Main 3-Column Split Workspace */}
        <div className="lab-grid">
          {/* LEFT RAIL: LoadSwift Dark Controls */}
          <aside
            className={`lab-controls ${mobileSection === 'controls' ? '' : 'lab-hide-mobile'}`}
            style={{ display: 'flex', flexDirection: 'column', alignSelf: 'start' }}
          >
            <h2>01 / Configure</h2>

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
              <div className="badge badge-danger" style={{ borderRadius: 10, whiteSpace: 'normal', textTransform: 'none' }}>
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
                <option value="hybrid_aco">Hybrid ACO (+ Local Search)</option>
                <option value="mmas">MAX-MIN Ant System (MMAS)</option>
                <option value="acs">Canonical Ant Colony System (ACS)</option>
                <option value="as">Canonical Ant System (AS)</option>
                <option value="clarke_wright">Clarke-Wright Savings (Baseline)</option>
                <option value="nearest_neighbor">Nearest Feasible Neighbor (Baseline)</option>
                <option value="exact_dp" disabled={workingInstance.nodes.length - 1 > 12}>
                  Exact DP Oracle {workingInstance.nodes.length - 1 > 12 ? '(n<=12 only)' : ''}
                </option>
              </select>
            </label>

            {algorithm === 'hybrid_aco' && (
              <div style={{ display: 'flex', gap: '0.4rem', alignItems: 'center', justifyContent: 'space-between' }}>
                <label className="field-label" style={{ flex: 1 }}>
                  Colony Backbone
                  <select
                    className="field-select"
                    value={acoVariant}
                    disabled={isComputing}
                    onChange={(e) => setAcoVariant(e.target.value as 'acs' | 'as' | 'mmas')}
                  >
                    <option value="mmas">MMAS (Bounded Trails)</option>
                    <option value="acs">ACS (Greedy + xi Decay)</option>
                    <option value="as">AS (Canonical Roulette)</option>
                  </select>
                </label>
                <button
                  type="button"
                  className="btn"
                  style={{ minHeight: 36, marginTop: 14, padding: '0.2rem 0.65rem', fontSize: '0.72rem', background: '#B6DFC3', color: '#000000', borderColor: '#B6DFC3' }}
                  disabled={isComputing}
                  title="Apply held-out calibrated optimum: MMAS + beta=3.5 + rho=0.15 + 2-opt* (k=4)"
                  onClick={() => {
                    setAcoVariant('mmas');
                    setAlpha(1.0);
                    setBeta(3.5);
                    setRho(0.15);
                    setLocalSearch('2opt_relocate_swap_star');
                    setLsTopK('4');
                  }}
                >
                  Apply Tuned
                </button>
              </div>
            )}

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
                  <label className="field-label" title={lockAlphaField ? 'Fixed to 1.0 in canonical ACS' : 'Pheromone exponent'}>
                    alpha {lockAlphaField ? '(locked)' : ''}
                    <input
                      type="number"
                      step={0.1}
                      min={0}
                      max={5}
                      className="field-input font-mono"
                      value={lockAlphaField ? 1.0 : alpha}
                      disabled={isComputing || lockAlphaField}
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
                  <div style={{ fontSize: '0.73rem', color: '#C2C6D4' }}>
                    q0 &amp; xi are inactive in {algorithm === 'mmas' || (algorithm === 'hybrid_aco' && acoVariant === 'mmas') ? 'Canonical MMAS (dynamic [tau_min, tau_max] bounds & best-only updates)' : 'Canonical AS (pure probabilistic roulette & global iteration update)'}.
                  </div>
                )}

                {algorithm === 'hybrid_aco' && (
                  <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0,1fr) 74px', gap: '0.45rem' }}>
                    <label className="field-label">
                      Local Search Neighborhood
                      <select
                        className="field-select"
                        value={localSearch}
                        disabled={isComputing}
                        onChange={(e) => setLocalSearch(e.target.value as LocalSearchMode)}
                      >
                        <option value="2opt_relocate_swap_star">2-opt + Relocate + Swap + 2-opt*</option>
                        <option value="2opt_relocate_swap">2-opt + Relocate + Swap</option>
                        <option value="2opt_relocate">2-opt + Relocate</option>
                        <option value="2opt">Intra-route 2-opt only</option>
                      </select>
                    </label>
                    <label className="field-label" title="Polish top-K elite ants with cross-route local search (blank = all ants)">
                      Elite K
                      <input
                        type="number"
                        min={1}
                        max={32}
                        placeholder="All"
                        className="field-input font-mono"
                        value={lsTopK}
                        disabled={isComputing}
                        onChange={(e) => setLsTopK(e.target.value)}
                      />
                    </label>
                  </div>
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
              <div style={{ fontSize: '0.78rem', color: '#C2C6D4', padding: '0.6rem', background: '#14151E', borderRadius: 10 }}>
                Deterministic algorithm selected: ACO parameters are hidden.
              </div>
            )}

            <div style={{ display: 'flex', gap: '0.5rem', marginTop: '0.2rem' }}>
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

            <hr style={{ border: 'none', borderTop: '1px solid rgba(255,255,255,0.12)', margin: '0.2rem 0' }} />

            <label className="field-label">
              Load Embedded Verified Trace (Works Offline)
              <select
                className="field-select"
                value={offlineTraceKey}
                disabled={isComputing}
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

          {/* CENTER COLUMN: Daylight Map / 3D Viewport, Vehicle Carousel, Timeline & Convergence */}
          <section
            className={`lab-stage ${mobileSection === 'scene' ? '' : 'lab-hide-mobile'}`}
            style={{ display: 'flex', flexDirection: 'column', gap: '0.9rem', minWidth: 0 }}
            aria-label="Scenario viewport and replay"
          >
            {/* Layer & Stage Bar */}
            <div className="lab-card-white" style={{ padding: '0.65rem 0.9rem', display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem', alignItems: 'center' }}>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.35rem' }}>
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
                    className={`lab-layer-pill ${(val as boolean) ? 'is-on' : ''}`}
                    onClick={() => (setter as (v: boolean) => void)(!(val as boolean))}
                  >
                    {label as string}
                  </button>
                ))}
              </div>
              <div style={{ display: 'flex', gap: '0.45rem', alignItems: 'center', flexWrap: 'wrap' }}>
                <div className="seg-capsule seg-capsule--light" aria-label="Lab Stage Theme">
                  <button
                    type="button"
                    className={`seg-btn ${stageTheme === 'light' ? 'active' : ''}`}
                    onClick={() => setStageTheme('light')}
                    style={{ minHeight: 24, padding: '0.1rem 0.55rem', fontSize: '0.7rem' }}
                  >
                    Light
                  </button>
                  <button
                    type="button"
                    className={`seg-btn ${stageTheme === 'dark' ? 'active' : ''}`}
                    onClick={() => setStageTheme('dark')}
                    style={{ minHeight: 24, padding: '0.1rem 0.55rem', fontSize: '0.7rem' }}
                  >
                    Dark
                  </button>
                </div>
                <div className="seg-capsule seg-capsule--light" aria-label="Lab 2D or 3D Toggle">
                  <button
                    type="button"
                    className={`seg-btn ${local2DMode || quality === '2d' ? 'active-mint' : ''}`}
                    onClick={() => setLocal2DMode(true)}
                    style={{ minHeight: 24, padding: '0.1rem 0.55rem', fontSize: '0.7rem' }}
                  >
                    2D
                  </button>
                  <button
                    type="button"
                    className={`seg-btn ${!local2DMode && quality !== '2d' ? 'active' : ''}`}
                    onClick={() => setLocal2DMode(false)}
                    style={{ minHeight: 24, padding: '0.1rem 0.55rem', fontSize: '0.7rem' }}
                  >
                    3D
                  </button>
                </div>
                <div style={{ display: 'flex', gap: '0.3rem' }}>
                  {(['orbit', 'overhead', 'narrative'] as CameraMode[]).map((cm) => (
                    <button
                      key={cm}
                      type="button"
                      className={`lab-layer-pill ${cameraMode === cm && followRouteIdx == null ? 'is-on' : ''}`}
                      style={{ textTransform: 'capitalize' }}
                      onClick={() => { setFollowRouteIdx(null); setCameraMode(cm); }}
                    >
                      {cm}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            <div style={{ position: 'relative' }}>
              {inspectorTab === 'editor' && (
                <div className="lab-card-white" style={{ padding: '0.9rem', position: 'relative', zIndex: 2 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem', flexWrap: 'wrap', gap: '0.4rem' }}>
                    <span className="badge badge-violet">Scenario Editor · Click map to place customer</span>
                    <button
                      type="button"
                      className={`btn ${editModeAdd ? 'btn-primary' : 'btn-light-outline'}`}
                      disabled={isComputing || workingInstance.edge_weight_type === 'EXPLICIT'}
                      style={{ minHeight: 30, padding: '0.2rem 0.75rem', fontSize: '0.76rem' }}
                      onClick={() => setEditModeAdd((v) => !v)}
                    >
                      <Plus size={13} /> {editModeAdd ? 'Click Map to Place...' : 'Arm Add Customer'}
                    </button>
                  </div>
                  <RouteMap2D
                    theme="light"
                    instance={workingInstance}
                    routes={replayState.bestRoutes}
                    pheromoneEdges={replayState.pheromoneEdges}
                    selectedNode={selectedNode}
                    highlightRouteIdx={selectedRouteIdx}
                    onSelectNode={(idx) => setSelectedNode(idx)}
                    editable={editModeAdd && !isComputing}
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

              <div
                style={
                  inspectorTab === 'editor'
                    ? { position: 'absolute', inset: 0, visibility: 'hidden', pointerEvents: 'none', zIndex: 0 }
                    : { position: 'relative', zIndex: 1 }
                }
              >
                <LazyCityScene
                  instance={workingInstance}
                  routes={replayState.bestRoutes.length > 0 ? replayState.bestRoutes : replayState.activeRoutes}
                  routeDetails={replayState.bestRouteDetails}
                  pheromoneEdges={replayState.pheromoneEdges}
                  candidates={replayState.candidatesSnapshot}
                  selectedNode={selectedNode}
                  selectedRouteIdx={selectedRouteIdx}
                  followRouteIdx={followRouteIdx}
                  onSelectNode={(idx) => {
                    setSelectedNode(idx);
                    setInspectorTab('customer');
                  }}
                  onSelectRoute={(rIdx) => {
                    setSelectedRouteIdx(rIdx);
                    if (rIdx == null) setFollowRouteIdx(null);
                  }}
                  quality={local2DMode ? '2d' : quality}
                  cameraMode={cameraMode}
                  theme={stageTheme}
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
                  height={435}
                  title="PHEROMONE Lab Interactive Stage"
                />
              </div>
            </div>

            {/* Truck&Co Horizontal Vehicle Fleet Strip */}
            {replayState.bestRouteDetails.length > 0 && (
              <div className="lab-fleet-strip" aria-label="Vehicle fleet summary">
                {replayState.bestRouteDetails.map((rd, idx) => {
                  const pct = Math.round(rd.utilization * 100);
                  const isSel = selectedRouteIdx === idx;
                  const isFol = followRouteIdx === idx;
                  return (
                    <div
                      key={`fleet-${idx}`}
                      className={`lab-fleet-card ${isSel ? 'is-selected' : ''}`}
                      style={{ display: 'flex', flexDirection: 'column', gap: 4 }}
                    >
                      <button
                        type="button"
                        onClick={() => setSelectedRouteIdx((prev) => (prev === idx ? null : idx))}
                        style={{ background: 'transparent', border: 'none', padding: 0, textAlign: 'left', cursor: 'pointer', width: '100%' }}
                      >
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 }}>
                          <span style={{ fontWeight: 700, fontSize: 13, color: '#000000' }}>RTE-0{idx + 1}</span>
                          <span
                            className="lab-kpi-pill"
                            style={{
                              background: pct >= 90 ? '#B6DFC3' : '#E8EEF3',
                              color: pct >= 90 ? '#000000' : '#496C87',
                            }}
                          >
                            {pct}%
                          </span>
                        </div>
                        <div className="font-mono" style={{ fontSize: 11.5, color: '#52576A', marginBottom: 6 }}>
                          dist {rd.distance} · {rd.load}/{rd.capacity}
                        </div>
                        <div style={{ height: 5, background: '#ECEEF5', borderRadius: 999, overflow: 'hidden' }}>
                          <div style={{ width: `${Math.min(100, pct)}%`, height: '100%', background: isSel ? '#496C87' : '#000000', borderRadius: 999 }} />
                        </div>
                      </button>
                      {!local2DMode && quality !== '2d' && showVehicles && (
                        <button
                          type="button"
                          onClick={() => {
                            setSelectedRouteIdx(idx);
                            setFollowRouteIdx((cur) => (cur === idx ? null : idx));
                          }}
                          className="font-mono"
                          style={{
                            marginTop: 4,
                            border: '1px solid #DCDFE9',
                            borderRadius: 999,
                            padding: '2px 8px',
                            fontSize: 10.5,
                            fontWeight: 700,
                            cursor: 'pointer',
                            background: isFol ? '#B6DFC3' : '#F2F4F3',
                            color: '#000000',
                          }}
                        >
                          {isFol ? 'Following 3D ✓' : 'Chase in 3D'}
                        </button>
                      )}
                    </div>
                  );
                })}
              </div>
            )}

            {/* Replay Transport & Route Gantt Timeline */}
            <div className="lab-card-white" style={{ padding: '0.85rem 1rem', display: 'flex', flexDirection: 'column', gap: '0.65rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.45rem' }}>
                <div style={{ display: 'flex', gap: '0.35rem', flexWrap: 'wrap' }}>
                  <button
                    type="button"
                    className="btn btn-light-outline"
                    style={{ minHeight: 34, padding: '0.2rem 0.75rem', fontSize: '0.78rem' }}
                    onClick={() => {
                      setIsPlaying(false);
                      setEventIdx(0);
                    }}
                  >
                    <RotateCcw size={13} /> Reset
                  </button>
                  <button
                    type="button"
                    className="btn btn-light-outline"
                    style={{ minHeight: 34, padding: '0.2rem 0.75rem', fontSize: '0.78rem' }}
                    disabled={eventIdx <= 0}
                    onClick={() => {
                      setIsPlaying(false);
                      setEventIdx((i) => Math.max(0, i - 1));
                    }}
                  >
                    <SkipBack size={13} /> Prev
                  </button>
                  <button
                    type="button"
                    className="btn btn-primary"
                    style={{ minHeight: 34, padding: '0.2rem 0.9rem', fontSize: '0.78rem' }}
                    disabled={events.length === 0}
                    onClick={() => {
                      if (eventIdx >= events.length - 1) setEventIdx(0);
                      setIsPlaying((p) => !p);
                    }}
                  >
                    {isPlaying ? <Pause size={13} /> : <Play size={13} />}
                    {isPlaying ? 'Pause Replay' : 'Play Replay'}
                  </button>
                  <button
                    type="button"
                    className="btn btn-light-outline"
                    style={{ minHeight: 34, padding: '0.2rem 0.75rem', fontSize: '0.78rem' }}
                    disabled={eventIdx >= events.length - 1}
                    onClick={() => {
                      setIsPlaying(false);
                      setEventIdx((i) => Math.min(events.length - 1, i + 1));
                    }}
                  >
                    Next Event <SkipForward size={13} />
                  </button>
                  <button
                    type="button"
                    className="btn btn-light-outline"
                    style={{ minHeight: 34, padding: '0.2rem 0.75rem', fontSize: '0.78rem' }}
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
                    className="btn btn-violet"
                    style={{ minHeight: 34, padding: '0.2rem 0.8rem', fontSize: '0.78rem' }}
                    disabled={eventIdx >= events.length - 1}
                    onClick={() => {
                      setIsPlaying(false);
                      nextIterationJump();
                    }}
                  >
                    Next Iter
                  </button>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.76rem' }} className="font-mono">
                  <label style={{ color: '#52576A' }}>
                    Speed{' '}
                    <select
                      aria-label="Replay speed"
                      style={{
                        border: '1px solid #DCDFE9',
                        background: '#F2F4F3',
                        color: '#000000',
                        borderRadius: 999,
                        padding: '0.15rem 1.4rem 0.15rem 0.55rem',
                      }}
                      value={playbackSpeed}
                      onChange={(e) => setPlaybackSpeed(Number(e.target.value))}
                    >
                      <option value={0.5}>0.5x</option>
                      <option value={1}>1x</option>
                      <option value={2}>2x</option>
                      <option value={5}>5x</option>
                    </select>
                  </label>
                  <span style={{ color: '#496C87', fontWeight: 700 }}>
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
                style={{ width: '100%' }}
              />

              {replayState.bestRouteDetails.length > 0 && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.35rem', marginTop: '0.15rem' }}>
                  {replayState.bestRouteDetails.slice(0, 4).map((rd, idx) => {
                    const pct = Math.min(100, Math.round(rd.utilization * 100));
                    return (
                      <div key={`gantt-${idx}`} className="lab-gantt-row">
                        <span style={{ color: '#000000', fontWeight: 700 }}>RTE-0{idx + 1}</span>
                        <div className="lab-gantt-track">
                          <div
                            className="lab-gantt-fill"
                            style={{
                              width: `${pct}%`,
                              background: idx % 2 === 0 ? 'linear-gradient(90deg, #496C87, #94B2CB)' : 'linear-gradient(90deg, #000000, #496C87)',
                            }}
                          />
                        </div>
                        <span style={{ color: '#52576A', textAlign: 'right' }}>{pct}%</span>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>

            <ConvergenceChart
              theme="light"
              series={
                activeResult
                  ? [
                      {
                        label: `${activeResult.config.algorithm} (seed ${activeResult.config.seed})`,
                        color: '#496C87',
                        history: replayState.history,
                      },
                    ]
                  : []
              }
              bksCost={workingInstance.bks.comparable ? workingInstance.bks.cost : null}
              height={185}
            />
          </section>

          {/* RIGHT COLUMN: Truck&Co White Route Inspector */}
          <aside
            className={`lab-inspector ${mobileSection === 'inspector' ? '' : 'lab-hide-mobile'}`}
            style={{ display: 'flex', flexDirection: 'column', gap: '0.85rem', alignSelf: 'start', minWidth: 0 }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontWeight: 700, fontSize: '0.95rem' }}>Route Inspector</span>
              {selectedRouteIdx != null && (
                <button
                  type="button"
                  className="lab-layer-pill"
                  onClick={() => setSelectedRouteIdx(null)}
                >
                  Show All
                </button>
              )}
            </div>

            <div className="seg-capsule seg-capsule--light" style={{ flexWrap: 'wrap', gap: '2px', borderRadius: 999 }}>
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
                  className={`seg-btn ${inspectorTab === id ? 'active' : ''}`}
                  style={{ minHeight: 28, padding: '0.18rem 0.48rem', fontSize: '0.71rem' }}
                  onClick={() => setInspectorTab(id)}
                >
                  {lbl}
                </button>
              ))}
            </div>

            {inspectorTab === 'routes' && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.55rem', maxHeight: 480, overflowY: 'auto' }}>
                {replayState.bestRouteDetails.length === 0 ? (
                  <div style={{ color: '#52576A', fontSize: '0.84rem' }}>No closed routes at current playback event.</div>
                ) : (
                  replayState.bestRouteDetails.map((rd, idx) => {
                    const st = getRouteStyle(idx);
                    const pct = Math.round(rd.utilization * 100);
                    const routeCol = getRouteColor(idx, true);
                    return (
                      <div
                        key={idx}
                        className="panel-solid"
                        style={{
                          padding: '0.7rem 0.85rem',
                          borderLeft: `4px solid ${routeCol}`,
                          background: selectedRouteIdx === idx ? '#E8EEF3' : '#F8F9FD',
                        }}
                      >
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', fontWeight: 700 }}>
                          <span style={{ color: routeCol }}>
                            {st.badgeCode} ({st.patternLabel})
                          </span>
                          <span className="font-mono" style={{ color: '#000000' }}>
                            dist {rd.distance} · {rd.load}/{rd.capacity} ({pct}%)
                          </span>
                        </div>
                        <div className="font-mono" style={{ fontSize: '0.74rem', color: '#52576A', marginTop: '0.32rem', wordBreak: 'break-word' }}>
                          0 → {rd.stops.join(' → ')} → 0
                        </div>
                        <div style={{ marginTop: '0.4rem', height: 5, background: '#E4E6EF', borderRadius: 999, overflow: 'hidden' }}>
                          <div style={{ width: `${Math.min(100, rd.utilization * 100)}%`, height: '100%', background: routeCol }} />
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
                    <div style={{ fontSize: '0.75rem', fontWeight: 700, marginBottom: '0.35rem', color: '#496C87' }}>
                      Active Decision Scores (at #{replayState.candidatesSnapshot.current_node}, rem cap {replayState.candidatesSnapshot.remaining_capacity})
                    </div>
                    <table style={{ width: '100%', fontSize: '0.72rem', borderCollapse: 'collapse' }} className="font-mono">
                      <thead>
                        <tr style={{ color: '#52576A' }}>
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
                            <td align="right" style={{ color: c.feasible ? '#35654D' : '#EF4444', fontWeight: 700 }}>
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
                  <span style={{ fontSize: '0.76rem', color: '#52576A' }}>
                    tau0 = {replayState.tau0?.toExponential(3) ?? '—'}
                  </span>
                  <div className="seg-capsule seg-capsule--light">
                    <button type="button" className={`seg-btn ${pheromoneScale === 'linear' ? 'active' : ''}`} style={{ minHeight: 24, padding: '0.1rem 0.5rem', fontSize: '0.7rem' }} onClick={() => setPheromoneScale('linear')}>Linear</button>
                    <button type="button" className={`seg-btn ${pheromoneScale === 'log' ? 'active' : ''}`} style={{ minHeight: 24, padding: '0.1rem 0.5rem', fontSize: '0.7rem' }} onClick={() => setPheromoneScale('log')}>Log</button>
                  </div>
                </div>
                <div className="panel-solid" style={{ padding: '0.6rem', maxHeight: 360, overflowY: 'auto' }}>
                  <table style={{ width: '100%', fontSize: '0.74rem', borderCollapse: 'collapse' }} className="font-mono">
                    <thead>
                      <tr style={{ color: '#52576A', borderBottom: '1px solid #E4E6EF' }}>
                        <th align="left" style={{ padding: '0.25rem' }}>Top Edge</th>
                        <th align="right" style={{ padding: '0.25rem' }}>tau</th>
                      </tr>
                    </thead>
                    <tbody>
                      {replayState.pheromoneEdges.slice(0, 20).map((e) => (
                        <tr key={`${e.u}-${e.v}`}>
                          <td style={{ padding: '0.25rem' }}>({e.u}, {e.v})</td>
                          <td align="right" style={{ padding: '0.25rem', color: '#496C87', fontWeight: 700 }}>{e.tau.toFixed(6)}</td>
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
                      <div style={{ color: '#496C87', fontWeight: 700 }}>B: {compareRight.result.config.algorithm} → Cost {compareRight.result.best_solution?.cost ?? '—'} ({compareRight.result.best_solution?.vehicle_count ?? 0} veh)</div>
                      {!comparableRuns && (
                        <div role="status" style={{ color: '#B45309', marginTop: '0.5rem' }}>Different problem definitions. Costs are shown separately; a shared quality comparison is unavailable.</div>
                      )}
                    </div>
                    {comparableRuns && (
                      <ConvergenceChart
                        theme="light"
                        series={[
                          { label: `A: ${compareLeft.config.algorithm}`, color: '#000000', history: compareLeft.result.history, dashed: true },
                          { label: `B: ${compareRight.config.algorithm}`, color: '#496C87', history: compareRight.result.history },
                        ]}
                        showEntropy={false}
                        height={175}
                        title="Side-by-Side Convergence"
                      />
                    )}
                  </>
                )}
              </div>
            )}

            {inspectorTab === 'editor' && (
              <fieldset className="lab-editor-fields" disabled={isComputing} style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
                <legend className="lab-editor-legend">Scenario editor {isComputing ? '· locked during solve' : ''}</legend>
                <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap' }}>
                  <button type="button" className="btn btn-light-outline" style={{ flex: 1, fontSize: '0.75rem' }} onClick={() => generateSeededScenario('uniform', 14)}>
                    Gen Uniform (14)
                  </button>
                  <button type="button" className="btn btn-primary" style={{ flex: 1, fontSize: '0.75rem' }} onClick={() => generateSeededScenario('clustered', 16)}>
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
                <button type="button" className="btn btn-light-outline" onClick={() => importInputRef.current?.click()}>
                  <Upload size={14} /> Import Instance JSON
                </button>

                <div style={{ maxHeight: 280, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '0.35rem' }}>
                  {workingInstance.nodes.map((n) => (
                    <div
                      key={n.index}
                      className="panel-solid"
                      style={{ padding: '0.4rem 0.55rem', display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '0.4rem', fontSize: '0.76rem' }}
                    >
                      <span className="font-mono" style={{ color: n.is_depot ? '#496C87' : '#000000', fontWeight: 600 }}>
                        {n.is_depot ? 'Depot' : `#${n.index}`} ({n.x},{n.y})
                      </span>
                      {!n.is_depot && (
                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                          <label style={{ fontSize: '0.7rem', color: '#52576A' }}>
                            q=
                            <input
                              type="number"
                              min={0}
                              className="field-input font-mono"
                              style={{ width: 52, minHeight: 26, padding: '0.1rem 0.3rem', display: 'inline-block', marginLeft: 3 }}
                              value={n.demand}
                              disabled={workingInstance.edge_weight_type === 'EXPLICIT'}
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
                            disabled={workingInstance.edge_weight_type === 'EXPLICIT'}
                            style={{ minHeight: 26, padding: '0.1rem 0.4rem', background: '#FEE2E2', color: '#991B1B', borderColor: '#FCA5A5' }}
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
              </fieldset>
            )}

            {/* Compact Dark Validator Card at bottom of Inspector */}
            <div style={{ background: '#000000', color: '#FFFFFF', borderRadius: 14, padding: '0.85rem', fontSize: '0.74rem', display: 'flex', flexDirection: 'column', gap: '0.4rem' }} className="font-mono">
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ color: '#C2C6D4' }}>CAPACITY CHECK</span>
                <span style={{ color: feasibility.feasibleNecessary ? '#B6DFC3' : '#EF4444', fontWeight: 700 }}>
                  K_min={feasibility.capacityLowerBoundK} · {feasibility.feasibleNecessary ? 'PASS' : 'FAIL'}
                </span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ color: '#C2C6D4' }}>ACTIVE SOLVER</span>
                <span style={{ color: '#FFFFFF' }}>{activeResult?.config.algorithm ?? algorithm} (seed {activeResult?.config.seed ?? seed})</span>
              </div>
            </div>
          </aside>
        </div>
      </div>
    </div>
  );
}

