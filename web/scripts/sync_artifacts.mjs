import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const webRoot = path.resolve(__dirname, '..');
const repoRoot = path.resolve(webRoot, '..');
const artifactsDir = path.join(repoRoot, 'artifacts');
const dataOutDir = path.join(webRoot, 'src', 'data');

fs.mkdirSync(dataOutDir, { recursive: true });

// 1. Sync benchmark summary if artifacts/benchmarks/summary.json exists
const benchSummarySrc = path.join(artifactsDir, 'benchmarks', 'summary.json');
const benchSummaryDest = path.join(dataOutDir, 'benchmark_summary.json');
if (fs.existsSync(benchSummarySrc)) {
  const raw = fs.readFileSync(benchSummarySrc, 'utf-8');
  JSON.parse(raw); // validate JSON
  fs.writeFileSync(benchSummaryDest, raw, 'utf-8');
  console.log(`[sync_artifacts] Synced ${benchSummarySrc} -> ${benchSummaryDest}`);
} else {
  console.log('[sync_artifacts] artifacts/benchmarks/summary.json not present yet; keeping existing benchmark_summary.json');
}

// 2. Sync optional experiment traces if artifacts/traces/*.json exist
const tracesSrcDir = path.join(artifactsDir, 'traces');
const syncedTracesIndex = {};
if (fs.existsSync(tracesSrcDir)) {
  const files = fs.readdirSync(tracesSrcDir).filter((f) => f.endsWith('.json')).sort();
  for (const file of files) {
    const full = path.join(tracesSrcDir, file);
    try {
      const parsed = JSON.parse(fs.readFileSync(full, 'utf-8'));
      const key = file.replace(/\.json$/i, '');
      syncedTracesIndex[key] = parsed;
      console.log(`[sync_artifacts] Loaded trace artifact: ${file}`);
    } catch (err) {
      console.warn(`[sync_artifacts] Skipped invalid trace ${file}: ${err.message}`);
    }
  }
}

// 3. Sync rendered benchmark figures -> web/public/figures/
const figuresSrcDir = path.join(artifactsDir, 'benchmarks', 'figures');
const figuresDestDir = path.join(webRoot, 'public', 'figures');
if (fs.existsSync(figuresSrcDir)) {
  fs.mkdirSync(figuresDestDir, { recursive: true });
  const figureFiles = fs.readdirSync(figuresSrcDir).filter((f) => /\.(svg|png)$/i.test(f)).sort();
  for (const file of figureFiles) {
    fs.copyFileSync(path.join(figuresSrcDir, file), path.join(figuresDestDir, file));
  }
  console.log(`[sync_artifacts] Copied ${figureFiles.length} figure(s) -> ${figuresDestDir}`);
}

if (Object.keys(syncedTracesIndex).length > 0) {
  const indexDest = path.join(dataOutDir, 'synced_traces.json');
  fs.writeFileSync(
    indexDest,
    JSON.stringify({ schema_version: '1.0', synced_at: new Date().toISOString(), traces: syncedTracesIndex }),
    'utf-8'
  );
  console.log(`[sync_artifacts] Wrote ${Object.keys(syncedTracesIndex).length} synced trace(s) -> ${indexDest}`);
}
