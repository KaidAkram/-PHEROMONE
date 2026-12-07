import type {
  CandidatesScoredPayload,
  EdgePheromone,
  Instance,
  IterationStats,
  PheromoneDeltaEdge,
  RouteDetail,
  RunResult,
  TraceEvent,
} from '../contracts/types';

export interface ReplayState {
  eventIndex: number;
  totalEvents: number;
  currentSeq: number;
  currentEvent: TraceEvent | null;
  iteration: number;
  antId: number | null;
  activeRoutes: number[][];
  completedAntRoutes: number[][];
  bestRoutes: number[][];
  bestRouteDetails: RouteDetail[];
  bestCost: number | null;
  currentNode: number;
  currentLoad: number;
  candidatesSnapshot: CandidatesScoredPayload | null;
  pheromoneEdges: EdgePheromone[];
  pheromoneMatrix: number[][] | null;
  lastPheromoneDelta: {
    iteration: number;
    updateType: string;
    rho: number | null;
    edges: PheromoneDeltaEdge[];
  } | null;
  history: IterationStats[];
  tau0: number | null;
  statusNote: string;
}

export function tsplibEuc2D(ax: number, ay: number, bx: number, by: number): number {
  return Math.floor(Math.hypot(ax - bx, ay - by) + 0.5);
}

export function computeRouteDistance(instance: Instance, stops: number[]): { distance: number; segments: number[]; load: number } {
  const nodes = instance.nodes;
  const distAt = (u: number, v: number): number => {
    if (instance.edge_weight_type === 'EXPLICIT' && instance.explicit_matrix) {
      return instance.explicit_matrix[u]?.[v] ?? 0;
    }
    const nu = nodes[u];
    const nv = nodes[v];
    if (!nu || !nv || nu.x == null || nu.y == null || nv.x == null || nv.y == null) {
      return 0;
    }
    return tsplibEuc2D(nu.x, nu.y, nv.x, nv.y);
  };

  if (stops.length === 0) {
    return { distance: 0, segments: [], load: 0 };
  }
  const full = [0, ...stops, 0];
  const segments: number[] = [];
  let distance = 0;
  let load = 0;
  for (let i = 0; i < full.length - 1; i++) {
    const d = distAt(full[i], full[i + 1]);
    segments.push(d);
    distance += d;
  }
  for (const s of stops) {
    load += nodes[s]?.demand ?? 0;
  }
  return { distance, segments, load };
}

export function computeNecessaryFeasibility(instance: Instance): {
  totalDemand: number;
  maxDemand: number;
  capacityLowerBoundK: number;
  feasibleNecessary: boolean;
  reasons: string[];
} {
  const customers = instance.nodes.filter((n) => !n.is_depot);
  const totalDemand = customers.reduce((acc, n) => acc + n.demand, 0);
  const maxDemand = customers.reduce((acc, n) => Math.max(acc, n.demand), 0);
  const lbK = instance.capacity > 0 ? Math.ceil(totalDemand / instance.capacity) : 0;
  const reasons: string[] = [];
  if (maxDemand > instance.capacity) {
    reasons.push(`Customer demand ${maxDemand} exceeds capacity Q=${instance.capacity}`);
  }
  if (
    instance.fleet_policy.mode !== 'unrestricted' &&
    instance.fleet_policy.max_vehicles != null &&
    totalDemand > instance.fleet_policy.max_vehicles * instance.capacity
  ) {
    reasons.push(
      `Total demand ${totalDemand} exceeds K*Q = ${instance.fleet_policy.max_vehicles * instance.capacity}`
    );
  }
  return {
    totalDemand,
    maxDemand,
    capacityLowerBoundK: lbK,
    feasibleNecessary: reasons.length === 0,
    reasons,
  };
}

function topEdgesFromMatrix(mat: number[][], limit = 40): EdgePheromone[] {
  const pairs: EdgePheromone[] = [];
  const n = mat.length;
  for (let u = 0; u < n; u++) {
    for (let v = u + 1; v < n; v++) {
      pairs.push({ u, v, tau: mat[u][v] });
    }
  }
  pairs.sort((a, b) => b.tau - a.tau || a.u - b.u || a.v - b.v);
  return pairs.slice(0, limit);
}

/**
 * Deterministic state reconstruction from ordered TraceEvent stream without mutating solver payloads.
 */
export function reconstructReplayState(
  instance: Instance,
  events: TraceEvent[],
  result: RunResult | null,
  targetIndex: number
): ReplayState {
  const total = events.length;
  const clampedIdx = total === 0 ? -1 : Math.max(-1, Math.min(targetIndex, total - 1));
  const nNodes = instance.nodes.length;

  let iteration = 0;
  let antId: number | null = null;
  let currentNode = 0;
  let currentLoad = 0;
  let activePartial: number[] = [];
  let completedAntRoutes: number[][] = [];
  let bestRoutes: number[][] = [];
  let bestCost: number | null = null;
  let candidatesSnapshot: CandidatesScoredPayload | null = null;
  // A sparse benchmark snapshot is authoritative; a full matrix must never be
  // invented from its initial trail strength or from a display fallback.
  let tau0: number | null = null;
  let pheromoneMatrix: number[][] | null = null;
  let pheromoneEdges: EdgePheromone[] = [];
  let acoMode: 'as' | 'acs' | 'mmas' | null = null;
  let localDecay: number | null = null;
  const configuredBounds = result?.config as (RunResult['config'] & { tau_min?: number | null; tau_max?: number | null }) | undefined;
  const trailBounds = { tau_min: configuredBounds?.tau_min, tau_max: configuredBounds?.tau_max };
  let boundedGlobalContract = false;
  const boundTrail = (value: number): number => {
    let next = Math.max(1e-300, value);
    if (Number.isFinite(trailBounds?.tau_min)) next = Math.max(next, trailBounds!.tau_min!);
    if (Number.isFinite(trailBounds?.tau_max)) next = Math.min(next, trailBounds!.tau_max!);
    return next;
  };
  let lastPheromoneDelta: ReplayState['lastPheromoneDelta'] = null;
  const history: IterationStats[] = [];
  let statusNote = 'Ready';

  for (let i = 0; i <= clampedIdx; i++) {
    const ev = events[i];
    const p = ev.payload as Record<string, any>;
    iteration = ev.iteration;
    antId = ev.ant_id;

    switch (ev.event_type) {
      case 'run_started': {
        acoMode = p.aco_mode === 'as' || p.aco_mode === 'acs' || p.aco_mode === 'mmas' ? p.aco_mode : null;
        boundedGlobalContract = p.pheromone_update_contract === 'bounded_global_v1';
        if (acoMode === 'mmas' && boundedGlobalContract) {
          trailBounds.tau_min = p.tau_min;
          trailBounds.tau_max = p.tau_max;
        }
        localDecay = typeof p.xi === 'number' && Number.isFinite(p.xi) ? p.xi : null;
        if (typeof p.tau0 === 'number' && Number.isFinite(p.tau0) && p.tau0 > 0) {
          tau0 = p.tau0;
          if (nNodes <= 41 && p.detail_downsampled === false && (acoMode !== 'mmas' || boundedGlobalContract)) {
            pheromoneMatrix = Array.from({ length: nNodes }, (_, r) =>
              Array.from({ length: nNodes }, (_, c) => r === c ? 0 : p.tau0)
            );
          }
        }
        statusNote = `Started ${String(p.algorithm ?? '').toUpperCase()}`;
        break;
      }
      case 'ant_started': {
        activePartial = [];
        completedAntRoutes = [];
        currentNode = 0;
        currentLoad = 0;
        statusNote = `Iter ${ev.iteration} · Ant ${ev.ant_id ?? 0} departing depot`;
        break;
      }
      case 'candidates_scored': {
        candidatesSnapshot = p as CandidatesScoredPayload;
        currentNode = candidatesSnapshot.current_node;
        currentLoad = candidatesSnapshot.current_load;
        statusNote = `Iter ${ev.iteration} · Scored ${candidatesSnapshot.candidates.filter((c) => c.feasible).length} feasible candidates from node ${currentNode}`;
        break;
      }
      case 'edge_selected': {
        const toNode = Number(p.to_node);
        const fromNode = Number(p.from_node);
        if (Number.isFinite(toNode) && toNode > 0) {
          activePartial = [...activePartial, toNode];
          currentLoad += instance.nodes[toNode]?.demand ?? 0;
        }
        currentNode = toNode;
        if (pheromoneMatrix && typeof p.tau_after === 'number') {
          pheromoneMatrix[fromNode][toNode] = p.tau_after;
          pheromoneMatrix[toNode][fromNode] = p.tau_after;
        }
        statusNote = `Iter ${ev.iteration} · Selected edge ${fromNode} → ${toNode}`;
        break;
      }
      case 'route_closed': {
        const stops = Array.isArray(p.stops) ? (p.stops as number[]).slice() : activePartial.slice();
        // The kernel applies ACS local decay on the depot return immediately
        // before this event. It has no separate edge_selected return event.
        const lastStop = stops[stops.length - 1];
        if (acoMode === 'acs' && pheromoneMatrix && localDecay != null && tau0 != null && lastStop > 0 && lastStop < nNodes) {
          const updated = boundTrail((1 - localDecay) * pheromoneMatrix[lastStop][0] + localDecay * tau0);
          pheromoneMatrix[lastStop][0] = updated;
          pheromoneMatrix[0][lastStop] = updated;
        }
        if (stops.length > 0) {
          completedAntRoutes = [...completedAntRoutes, stops];
        }
        activePartial = [];
        currentNode = 0;
        currentLoad = 0;
        statusNote = `Iter ${ev.iteration} · Closed route #${Number(p.vehicle_index ?? 0) + 1}`;
        break;
      }
      case 'local_search_applied': {
        if (Array.isArray(p.routes)) {
          completedAntRoutes = (p.routes as number[][]).map((r) => [...r]);
        }
        statusNote = `Iter ${ev.iteration} · Local search improved cost ${p.before_cost} → ${p.after_cost}`;
        break;
      }
      case 'ant_finished': {
        if (p.feasible && Array.isArray(p.routes)) {
          completedAntRoutes = (p.routes as number[][]).map((r) => [...r]);
          activePartial = [];
          statusNote = `Iter ${ev.iteration} · Ant ${ev.ant_id ?? 0} cost ${p.cost}`;
        } else {
          statusNote = `Iter ${ev.iteration} · Ant ${ev.ant_id ?? 0} failed (${String(p.reason ?? '')})`;
        }
        break;
      }
      case 'best_updated': {
        if (Array.isArray(p.routes)) {
          bestRoutes = (p.routes as number[][]).map((r) => [...r]);
        }
        if (typeof p.cost === 'number') {
          bestCost = p.cost;
        }
        statusNote = `Iter ${ev.iteration} · New best validated cost: ${bestCost}`;
        break;
      }
      case 'pheromone_delta': {
        const edges = Array.isArray(p.edges) ? (p.edges as PheromoneDeltaEdge[]) : [];
        const updateType = String(p.update_type ?? '');
        const mmasUpdate = updateType.startsWith('mmas_');
        if (mmasUpdate && p.pheromone_update_contract === 'bounded_global_v1') {
          boundedGlobalContract = true;
          trailBounds.tau_min = p.tau_min;
          trailBounds.tau_max = p.tau_max;
        }
        lastPheromoneDelta = {
          iteration: ev.iteration,
          updateType: String(p.update_type ?? ''),
          rho: typeof p.rho === 'number' ? p.rho : null,
          edges,
        };
        if (pheromoneMatrix) {
          // Older MMAS bundles omit global bounds and possibly saved-best
          // deposits. Only a full snapshot is authoritative for those bundles.
          if (mmasUpdate && !boundedGlobalContract) {
            pheromoneMatrix = null;
            pheromoneEdges = [];
          } else if (typeof p.reset_tau === 'number' && Number.isFinite(p.reset_tau)) {
            pheromoneMatrix = pheromoneMatrix.map((row, u) =>
              row.map((_, v) => u === v ? 0 : boundTrail(p.reset_tau))
            );
          } else {
            // Global evaporation affects edges absent from the deposit list;
            // authoritative tau_after values then replace the deposited edges.
            if ((updateType.startsWith('as_') || mmasUpdate) && typeof p.rho === 'number') {
              pheromoneMatrix = pheromoneMatrix.map((row, u) =>
                row.map((value, v) => u === v ? 0 : boundTrail((1 - p.rho) * value))
              );
            }
            for (const ed of edges) {
              if (ed.u >= 0 && ed.v >= 0 && ed.u < nNodes && ed.v < nNodes) {
                pheromoneMatrix[ed.u][ed.v] = ed.tau_after;
                pheromoneMatrix[ed.v][ed.u] = ed.tau_after;
              }
            }
          }
        }
        statusNote = `Iter ${ev.iteration} · Pheromone update (${String(p.update_type ?? '')})`;
        break;
      }
      case 'pheromone_snapshot': {
        if (Array.isArray(p.matrix)) {
          pheromoneMatrix = (p.matrix as number[][]).map((row) => [...row]);
        } else {
          // Summary telemetry omits intermediate updates, so a previous full
          // matrix is no longer an exact reconstruction at this checkpoint.
          pheromoneMatrix = null;
        }
        if (Array.isArray(p.top_edges)) {
          pheromoneEdges = (p.top_edges as EdgePheromone[]).map((e) => ({ ...e }));
        }
        break;
      }
      case 'iteration_finished': {
        history.push({
          iteration: Number(p.iteration ?? ev.iteration),
          best_cost: typeof p.best_cost === 'number' ? p.best_cost : null,
          iter_best_cost: typeof p.iter_best_cost === 'number' ? p.iter_best_cost : null,
          iter_mean_cost: typeof p.iter_mean_cost === 'number' ? p.iter_mean_cost : null,
          failed_ants: Number(p.failed_ants ?? 0),
          unique_edges: Number(p.unique_edges ?? 0),
          normalized_entropy: Number(p.normalized_entropy ?? 1),
          elapsed_ms: Number(p.elapsed_ms ?? ev.monotonic_ts_ms),
        });
        break;
      }
      case 'run_finished': {
        if (result?.best_solution) {
          bestRoutes = result.best_solution.routes.map((r) => [...r.stops]);
          bestCost = result.best_solution.cost;
        }
        if (result?.final_pheromone_matrix) {
          pheromoneMatrix = result.final_pheromone_matrix.map((row) => [...row]);
        }
        if (result?.final_pheromone_top_edges?.length) {
          pheromoneEdges = result.final_pheromone_top_edges.map((e) => ({ ...e }));
        }
        statusNote = `Run finished · Validated cost ${bestCost ?? '—'}`;
        break;
      }
      case 'cancelled':
      case 'run_failed': {
        statusNote = `Terminal: ${ev.event_type}`;
        break;
      }
    }
  }

  if (clampedIdx === -1 && result?.best_solution && events.length === 0 && result.instance_id === instance.id) {
    bestRoutes = result.best_solution.routes.map((r) => [...r.stops]);
    bestCost = result.best_solution.cost;
  }

  // Only reveal final-result state at the end of replay. This also supports
  // terminal snapshots whose event detail was deliberately downsampled.
  if (result?.instance_id === instance.id && clampedIdx >= total - 1) {
    tau0 = result.metrics.tau0;
    if (result.best_solution) {
      bestRoutes = result.best_solution.routes.map((route) => [...route.stops]);
      bestCost = result.best_solution.cost;
    }
    if (result.final_pheromone_matrix) {
      pheromoneMatrix = result.final_pheromone_matrix.map((row) => [...row]);
    } else if (result.final_pheromone_top_edges.length) {
      pheromoneMatrix = null;
      pheromoneEdges = result.final_pheromone_top_edges.map((edge) => ({ ...edge }));
    }
  }

  if (pheromoneMatrix) {
    pheromoneEdges = topEdgesFromMatrix(pheromoneMatrix, 45);
  }

  const bestRouteDetails: RouteDetail[] = bestRoutes.map((stops, idx) => {
    const info = computeRouteDistance(instance, stops);
    return {
      vehicle_index: idx,
      stops,
      original_stops: stops.map((s) => instance.nodes[s]?.original_id ?? s),
      load: info.load,
      capacity: instance.capacity,
      utilization: instance.capacity > 0 ? info.load / instance.capacity : 0,
      distance: info.distance,
      segment_distances: info.segments,
    };
  });

  const activeRoutes = activePartial.length > 0 ? [...completedAntRoutes, activePartial] : completedAntRoutes;

  return {
    eventIndex: clampedIdx,
    totalEvents: total,
    currentSeq: clampedIdx >= 0 ? events[clampedIdx].seq : 0,
    currentEvent: clampedIdx >= 0 ? events[clampedIdx] : null,
    iteration,
    antId,
    activeRoutes,
    completedAntRoutes,
    bestRoutes,
    bestRouteDetails,
    bestCost,
    currentNode,
    currentLoad,
    candidatesSnapshot,
    pheromoneEdges,
    pheromoneMatrix,
    lastPheromoneDelta,
    history: history.length > 0 ? history : clampedIdx >= total - 1 && result ? result.history : history,
    tau0,
    statusNote,
  };
}
