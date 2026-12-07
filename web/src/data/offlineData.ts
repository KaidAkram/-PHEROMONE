import type {
  Instance,
  InstanceCatalogEntry,
  OfflineTraceBundle,
} from '../contracts/types';
import instancesRaw from './instances.json';
import tracesRaw from './offline_traces.json';
import benchmarkRaw from './benchmark_summary.json';

interface InstancesJsonShape {
  schema_version: string;
  generated_at: string;
  catalog: InstanceCatalogEntry[];
  instances: Record<string, Instance>;
}

interface OfflineTracesJsonShape {
  schema_version: string;
  generated_at: string;
  source: string;
  traces: Record<string, OfflineTraceBundle>;
}

const instancesData = instancesRaw as unknown as InstancesJsonShape;
const tracesData = tracesRaw as unknown as OfflineTracesJsonShape;

export const OFFLINE_CATALOG: InstanceCatalogEntry[] = instancesData.catalog ?? [];
export const OFFLINE_INSTANCES: Record<string, Instance> = instancesData.instances ?? {};
export const OFFLINE_TRACES: Record<string, OfflineTraceBundle> = tracesData.traces ?? {};
export const BUNDLED_BENCHMARK_SUMMARY: Record<string, any> = benchmarkRaw as Record<string, any>;

export function getOfflineInstance(id: string): Instance | null {
  return OFFLINE_INSTANCES[id] ?? null;
}

export function getOfflineTrace(key: string): OfflineTraceBundle | null {
  return OFFLINE_TRACES[key] ?? null;
}
