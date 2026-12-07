import type {
  Instance,
  InstanceCatalogEntry,
  RunConfig,
  RunResult,
  TraceEvent,
} from '../contracts/types';

export const API_BASE =
  (typeof window !== 'undefined'
    ? (window as unknown as { __PHEROMONE_API_BASE__?: string }).__PHEROMONE_API_BASE__
    : undefined) ??
  (import.meta as unknown as { env?: Record<string, string> }).env?.VITE_API_BASE_URL ??
  'http://127.0.0.1:8000';

export interface HealthResponse {
  status: string;
  schema_version: string;
  solver_version: string;
  queue_depth: number;
  active_workers: number;
  max_workers: number;
  benchmarks_available: boolean;
}

export async function checkApiHealth(timeoutMs = 1200): Promise<HealthResponse | null> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(`${API_BASE}/health`, { signal: controller.signal });
    if (!res.ok) return null;
    return (await res.json()) as HealthResponse;
  } catch {
    return null;
  } finally {
    window.clearTimeout(timer);
  }
}

async function parseError(res: Response): Promise<never> {
  let msg = `HTTP ${res.status}`;
  try {
    const body = await res.json();
    if (body?.error?.message) {
      msg = `${body.error.code ?? 'API_ERROR'}: ${body.error.message}`;
    }
  } catch {
    // keep status fallback
  }
  throw new Error(msg);
}

export async function fetchInstances(): Promise<InstanceCatalogEntry[]> {
  const res = await fetch(`${API_BASE}/instances`);
  if (!res.ok) await parseError(res);
  const data = await res.json();
  return data.instances as InstanceCatalogEntry[];
}

export async function fetchInstance(instanceId: string): Promise<Instance> {
  const res = await fetch(`${API_BASE}/instances/${encodeURIComponent(instanceId)}`);
  if (!res.ok) await parseError(res);
  return (await res.json()) as Instance;
}

export async function createRun(payload: {
  instance_id?: string;
  instance?: Instance;
  config: RunConfig;
}): Promise<{ run_id: string; status: string; stream_url: string }> {
  const res = await fetch(`${API_BASE}/runs`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) await parseError(res);
  return (await res.json()) as { run_id: string; status: string; stream_url: string };
}

export async function cancelRun(runId: string): Promise<{ run_id: string; cancelled: boolean; status: string }> {
  const res = await fetch(`${API_BASE}/runs/${encodeURIComponent(runId)}/cancel`, {
    method: 'POST',
  });
  if (!res.ok) await parseError(res);
  return (await res.json()) as { run_id: string; cancelled: boolean; status: string };
}

export async function fetchRunResult(runId: string): Promise<RunResult> {
  for (let attempt = 0; attempt < 6; attempt++) {
    const res = await fetch(`${API_BASE}/runs/${encodeURIComponent(runId)}/result`);
    if (res.ok) {
      return (await res.json()) as RunResult;
    }
    if (res.status === 409 && attempt < 5) {
      await new Promise((r) => window.setTimeout(r, 120));
      continue;
    }
    await parseError(res);
  }
  throw new Error('Failed to fetch run result');
}

export async function exportRunBundle(runId: string): Promise<Record<string, unknown>> {
  const res = await fetch(`${API_BASE}/runs/${encodeURIComponent(runId)}/export?format=json`);
  if (!res.ok) await parseError(res);
  return (await res.json()) as Record<string, unknown>;
}

export async function fetchLiveBenchmarks(): Promise<Record<string, unknown> | null> {
  try {
    const res = await fetch(`${API_BASE}/benchmarks`);
    if (!res.ok) return null;
    return (await res.json()) as Record<string, unknown>;
  } catch {
    return null;
  }
}

export function subscribeRunEvents(
  runId: string,
  afterSeq: number,
  callbacks: {
    onEvent: (ev: TraceEvent) => void;
    onTerminal: (ev: TraceEvent | null) => void;
    onError: (err: string) => void;
  }
): () => void {
  const url = `${API_BASE}/runs/${encodeURIComponent(runId)}/events?after_seq=${afterSeq}`;
  const es = new EventSource(url);
  let closed = false;

  const eventTypes = [
    'run_started',
    'ant_started',
    'candidates_scored',
    'edge_selected',
    'route_closed',
    'ant_finished',
    'local_search_applied',
    'iteration_finished',
    'pheromone_delta',
    'pheromone_snapshot',
    'best_updated',
    'run_finished',
    'run_failed',
    'cancelled',
  ];

  let lastTerminalEvent: TraceEvent | null = null;

  const handleParsed = (raw: string, isTerminal: boolean) => {
    try {
      const ev = JSON.parse(raw) as TraceEvent;
      if (isTerminal) {
        lastTerminalEvent = ev;
      }
      callbacks.onEvent(ev);
    } catch {
      // ignore non-JSON heartbeat
    }
  };

  for (const t of eventTypes) {
    const isTerm = t === 'run_finished' || t === 'run_failed' || t === 'cancelled';
    es.addEventListener(t, (msg) => {
      handleParsed((msg as MessageEvent).data, isTerm);
    });
  }

  es.onmessage = (msg) => handleParsed(msg.data, false);
  es.addEventListener('stream_end', () => {
    if (!closed) {
      closed = true;
      es.close();
      callbacks.onTerminal(lastTerminalEvent);
    }
  });
  es.onerror = () => {
    if (!closed) {
      closed = true;
      es.close();
      callbacks.onError('SSE stream interrupted; attempt result fetch or offline fallback.');
    }
  };

  return () => {
    if (!closed) {
      closed = true;
      es.close();
    }
  };
}
