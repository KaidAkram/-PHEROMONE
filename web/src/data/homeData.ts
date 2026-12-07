import type { Instance, OfflineTraceBundle } from '../contracts/types';
import instancesRaw from './instances.json';
import homeTracesRaw from './home_traces.json';

const instances = instancesRaw.instances as unknown as Record<string, Instance>;
const homeRawAny = homeTracesRaw as unknown as {
  counts?: Record<string, number>;
  ablation_highlights?: Record<string, any>[];
  standard_highlights?: Record<string, any>[];
  traces: Record<string, OfflineTraceBundle>;
};
const traces = homeRawAny.traces;
export const BUNDLED_BENCHMARK_COUNTS: Record<string, number> = homeRawAny.counts ?? {};
export const HOME_ABLATION_HIGHLIGHTS: Record<string, any>[] = homeRawAny.ablation_highlights ?? [];
export const HOME_STANDARD_HIGHLIGHTS: Record<string, any>[] = homeRawAny.standard_highlights ?? [];
export const getOfflineInstance = (id: string): Instance | null => instances[id] ?? null;
export const getOfflineTrace = (key: string): OfflineTraceBundle | null => traces[key] ?? null;
