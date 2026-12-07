// A derived read-only projection for the narrative. Full replay stays route-lazy.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const directory = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../src/data');
const source = JSON.parse(fs.readFileSync(path.join(directory, 'offline_traces.json'), 'utf8'));
const benchmarkSummary = JSON.parse(fs.readFileSync(path.join(directory, 'benchmark_summary.json'), 'utf8'));
const traces = {};
for (const key of ['tiny_as_teaching', 'city_nn_baseline', 'city_hybrid_aco', 'city_mmas_benchmark']) {
  const original = source.traces[key];
  if (!original) throw new Error(`Missing recorded trace ${key}`);
  // The narrative scrubs tiny-6; city comparisons use final validated results only.
  traces[key] = { ...original, events: key === 'tiny_as_teaching' ? original.events : [] };
}
fs.writeFileSync(path.join(directory, 'home_traces.json'), JSON.stringify({
  schema_version: '1.0',
  source: 'Derived from offline_traces.json and benchmark_summary.json counts. Original result fields and tiny-6 events are unchanged. Full replay and benchmark tables remain route-lazy.',
  counts: benchmarkSummary.counts ?? {},
  ablation_highlights: (benchmarkSummary.ablation_summary ?? []).filter((r) => r.instance_id === 'A-n32-k5' && r.regime === 'mechanism_ablation'),
  standard_highlights: (benchmarkSummary.standard_summary ?? []).filter((r) => r.regime === 'fixed_iterations' && ['E-n13-k4', 'B-n31-k5', 'A-n32-k5', 'F-n72-k4', 'M-n101-k10', 'X-n101-k25'].includes(r.instance_id)),
  traces,
}));
console.log('Narrative projection:', fs.statSync(path.join(directory, 'home_traces.json')).size, 'bytes');
