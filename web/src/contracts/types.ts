export type EdgeWeightType = 'EUC_2D' | 'EXPLICIT';
export type ObjectiveUnit = 'integer_tsplib' | 'float';
export type FleetMode = 'unrestricted' | 'fixed_max' | 'min_fleet_check';
export type AlgorithmName =
  | 'nearest_neighbor'
  | 'clarke_wright'
  | 'as'
  | 'acs'
  | 'mmas'
  | 'hybrid_aco'
  | 'exact_dp';
export type LocalSearchMode = 'none' | '2opt' | '2opt_relocate' | '2opt_relocate_swap' | '2opt_relocate_swap_star';
export type RunStatus =
  | 'queued'
  | 'running'
  | 'feasible'
  | 'no_feasible_found'
  | 'invalid_input'
  | 'proven_infeasible'
  | 'cancelled'
  | 'error';
export type TelemetryMode = 'teaching' | 'benchmark';
export type QualityPreset = 'high' | 'balanced' | 'low' | '2d';

export type EventType =
  | 'run_started'
  | 'ant_started'
  | 'candidates_scored'
  | 'edge_selected'
  | 'route_closed'
  | 'ant_finished'
  | 'local_search_applied'
  | 'iteration_finished'
  | 'pheromone_delta'
  | 'pheromone_snapshot'
  | 'best_updated'
  | 'run_finished'
  | 'run_failed'
  | 'cancelled';

export interface Node {
  index: number;
  original_id: string | number;
  x: number | null;
  y: number | null;
  demand: number;
  is_depot: boolean;
}

export interface FleetPolicy {
  mode: FleetMode;
  max_vehicles: number | null;
}

export interface Provenance {
  url?: string | null;
  sha256?: string | null;
  license?: string | null;
  snapshot_date?: string | null;
  fleet_policy_source?: string | null;
}

export interface BKSInfo {
  cost: number | null;
  min_vehicles: number | null;
  proven_optimal: boolean;
  comparable: boolean;
  source?: string | null;
}

export interface IDMap {
  to_internal: Record<string, number>;
  to_original: Record<string, string | number>;
}

export interface Instance {
  schema_version: '1.0';
  id: string;
  name: string;
  source: string;
  provenance: Provenance;
  edge_weight_type: EdgeWeightType;
  objective_unit: ObjectiveUnit;
  depot_id: string | number;
  nodes: Node[];
  id_map: IDMap;
  capacity: number;
  fleet_policy: FleetPolicy;
  explicit_matrix: number[][] | null;
  bks: BKSInfo;
}

export interface InstanceCatalogEntry {
  id: string;
  name: string;
  source: string;
  customer_count: number;
  total_nodes: number;
  capacity: number;
  edge_weight_type: EdgeWeightType;
  fleet_policy: FleetPolicy;
  bks: BKSInfo;
  license?: string | null;
  comparable?: boolean;
}

export interface RunConfig {
  schema_version?: '1.0';
  instance_id: string;
  algorithm: AlgorithmName;
  seed: number;
  ants: number;
  iterations: number;
  time_budget_sec?: number | null;
  alpha: number;
  beta: number;
  rho: number;
  q0: number;
  xi: number;
  local_search: LocalSearchMode;
  candidate_list_size?: number | null;
  telemetry_mode: TelemetryMode;
  tau0?: number | null;
  allow_generalized_alpha?: boolean;
  aco_variant?: 'acs' | 'as' | 'mmas';
  acs_global_best_mode?: 'best_so_far' | 'iteration_best';
  ls_top_k?: number | null;
}

export interface RouteDetail {
  vehicle_index: number;
  stops: number[];
  original_stops: (string | number)[];
  load: number;
  capacity: number;
  utilization: number;
  distance: number;
  segment_distances: number[];
}

export interface Solution {
  cost: number;
  vehicle_count: number;
  routes: RouteDetail[];
}

export interface ValidationReport {
  valid: boolean;
  errors: string[];
  recomputed_cost: number | null;
  customer_coverage_ok: boolean;
  capacity_ok: boolean;
  fleet_ok: boolean;
}

export interface IterationStats {
  iteration: number;
  best_cost: number | null;
  iter_best_cost: number | null;
  iter_mean_cost: number | null;
  failed_ants: number;
  unique_edges: number;
  normalized_entropy: number;
  elapsed_ms: number;
}

export interface RunMetrics {
  tau0: number | null;
  deposit_constant: number | null;
  effective_alpha: number | null;
  evaluations: number;
  feasible_constructions: number;
  failed_constructions: number;
  elapsed_ms: number;
  time_to_first_feasible_ms: number | null;
  time_to_best_ms: number | null;
  improvement_over_baseline_pct: number | null;
  baseline_name: string | null;
  baseline_cost: number | null;
  gap_to_bks_pct: number | null;
  reproducibility_level: string;
}

export interface EdgePheromone {
  u: number;
  v: number;
  tau: number;
}

export interface RunResult {
  schema_version: '1.0';
  run_id: string;
  status: RunStatus;
  instance_id: string;
  config: RunConfig;
  validation: ValidationReport;
  best_solution: Solution | null;
  metrics: RunMetrics;
  history: IterationStats[];
  final_pheromone_top_edges: EdgePheromone[];
  final_pheromone_matrix: number[][] | null;
  error_message: string | null;
}

export interface CandidateScoreRecord {
  node: number;
  demand: number;
  feasible: boolean;
  mask_reason: string | null;
  tau: number;
  eta: number;
  score: number;
  prob: number;
}

export interface CandidatesScoredPayload {
  vehicle_index: number;
  current_node: number;
  current_load: number;
  capacity: number;
  remaining_capacity: number;
  candidate_list_used: boolean;
  candidates: CandidateScoreRecord[];
  q0_used: boolean;
  q_draw: number | null;
  rng_draw: number;
  chosen_node: number;
  used_uniform_fallback: boolean;
}

export interface PheromoneDeltaEdge {
  u: number;
  v: number;
  tau_before: number;
  tau_after: number;
  delta: number;
}

export interface TraceEvent {
  schema_version: '1.0';
  run_id: string;
  seq: number;
  seed: number;
  iteration: number;
  ant_id: number | null;
  event_type: EventType;
  monotonic_ts_ms: number;
  payload: Record<string, unknown>;
}

export interface OfflineTraceBundle {
  trace_key: string;
  title: string;
  instance_id: string;
  config: RunConfig;
  result: RunResult;
  events: TraceEvent[];
}

export interface RouteStyleSpec {
  color: string;
  dashArray: string;
  patternLabel: string;
  badgeCode: string;
}

export const ROUTE_PALETTE: RouteStyleSpec[] = [
  { color: '#8AB1D3', dashArray: 'none', patternLabel: 'Solid', badgeCode: 'R1' },
  { color: '#B6DFC3', dashArray: '10 5', patternLabel: 'Dashed', badgeCode: 'R2' },
  { color: '#FFFFFF', dashArray: '3 4', patternLabel: 'Dotted', badgeCode: 'R3' },
  { color: '#D8B37A', dashArray: '12 4 3 4', patternLabel: 'Dash-Dot', badgeCode: 'R4' },
  { color: '#38BDF8', dashArray: '6 3', patternLabel: 'Short-Dash', badgeCode: 'R5' },
  { color: '#FB923C', dashArray: '14 4 3 4 3 4', patternLabel: 'Long-Dot', badgeCode: 'R6' },
  { color: '#A3E635', dashArray: '4 2 1 2', patternLabel: 'Micro', badgeCode: 'R7' },
  { color: '#F472B6', dashArray: '16 6', patternLabel: 'Wide-Dash', badgeCode: 'R8' },
];

export function getRouteStyle(index: number): RouteStyleSpec {
  const base = ROUTE_PALETTE[index % ROUTE_PALETTE.length];
  return { ...base, badgeCode: `R${index + 1}` };
}

/** Same route identity and line pattern, with sufficient contrast on paper views. */
export function getRouteColor(index: number, lightTheme = false): string {
  const style = getRouteStyle(index);
  if (!lightTheme) return style.color;
  const paperColors = ['#365F80', '#35654D', '#293D4C', '#86602E', '#176A91', '#9B481D', '#476A18', '#943F6C'];
  return paperColors[index % paperColors.length];
}
