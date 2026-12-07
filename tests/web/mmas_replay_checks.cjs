// Run with a freshly generated teaching bundle; no browser or server required.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname, '../..');
const ts = require(path.join(root, 'web/node_modules/typescript'));
const source = fs.readFileSync(path.join(root, 'web/src/engine/replayMachine.ts'), 'utf8');
const moduleShim = { exports: {} };
new Function('module', 'exports', ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
}).outputText)(moduleShim, moduleShim.exports);
const { reconstructReplayState } = moduleShim.exports;
const bundle = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
let maximumError = 0;
let checkpointCount = 0;
let restartCount = 0;
function compare(actual, expected) {
  assert.ok(actual, 'Expected an authoritative full teaching matrix');
  expected.forEach((row, u) => row.forEach((value, v) => {
    const error = Math.abs(actual[u][v] - value);
    maximumError = Math.max(maximumError, error);
    assert.ok(error < 1e-12, `Trail mismatch at ${u},${v}: ${error}`);
  }));
}
bundle.events.forEach((event, index) => {
  if (event.event_type === 'candidates_scored') {
    const state = reconstructReplayState(bundle.instance, bundle.events, bundle.result, index);
    event.payload.candidates.forEach(candidate => {
      const error = Math.abs(state.pheromoneMatrix[event.payload.current_node][candidate.node] - candidate.tau);
      maximumError = Math.max(maximumError, error);
      assert.ok(error < 1e-12, `Candidate trail mismatch at seq=${event.seq}`);
    });
  }
  if (event.event_type !== 'pheromone_snapshot' || !event.payload.matrix) return;
  // The state BEFORE the snapshot must already match the solver's checkpoint.
  const state = reconstructReplayState(bundle.instance, bundle.events, bundle.result, index - 1);
  compare(state.pheromoneMatrix, event.payload.matrix);
  checkpointCount++;
});
restartCount = bundle.events.filter(e => e.event_type === 'pheromone_delta' && e.payload.reset_tau != null).length;
assert.ok(checkpointCount > 0);
assert.ok(restartCount > 0, 'Fixture must exercise a stagnation reset');
compare(reconstructReplayState(bundle.instance, bundle.events, bundle.result, bundle.events.length - 1).pheromoneMatrix,
  bundle.result.final_pheromone_matrix);

// Schema 1.0 historical bundles lack the new additive metadata. Keep their
// snapshots readable, but never claim an exact intervening MMAS reconstruction.
const legacyEvents = JSON.parse(JSON.stringify(bundle.events));
legacyEvents.forEach(event => { delete event.payload.pheromone_update_contract; });
const deltaIndex = legacyEvents.findIndex(e => e.event_type === 'pheromone_delta');
assert.equal(reconstructReplayState(bundle.instance, legacyEvents, bundle.result, deltaIndex).pheromoneMatrix, null);
const snapshotIndex = legacyEvents.findIndex(e => e.event_type === 'pheromone_snapshot');
compare(reconstructReplayState(bundle.instance, legacyEvents, bundle.result, snapshotIndex).pheromoneMatrix,
  legacyEvents[snapshotIndex].payload.matrix);
console.log(JSON.stringify({ status: 'passed', checkpointCount, restartCount, maximumError, legacyCompatibility: true }, null, 2));
