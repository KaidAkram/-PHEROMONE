const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname, '../..');
const ts = require(path.join(root, 'web/node_modules/typescript'));
const replaySource = fs.readFileSync(path.join(root, 'web/src/engine/replayMachine.ts'), 'utf8');
const replayModule = { exports: {} };
new Function('module', 'exports', ts.transpileModule(replaySource, { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText)(replayModule, replayModule.exports);
const replay = replayModule.exports;
const labSource = fs.readFileSync(path.join(root, 'web/src/pages/LabPage.tsx'), 'utf8');
const labAst = ts.createSourceFile('LabPage.tsx', labSource, ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX);
const helperSource = labAst.statements.filter(statement => ts.isFunctionDeclaration(statement) && statement.name?.text !== 'LabPage').map(statement => statement.getFullText(labAst)).join('\n');
const helperModule = { exports: {} };
new Function('module', 'exports', 'computeRouteDistance', ts.transpileModule(helperSource + '\nexport { importedInstance, importedReplay, objectiveFingerprint };', { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText)(helperModule, helperModule.exports, replay.computeRouteDistance);
const helpers = helperModule.exports;
const load = relative => JSON.parse(fs.readFileSync(path.join(root, relative), 'utf8'));
const tiny = load('artifacts/traces/tiny6_as_teaching.json');
const benchmark = load('artifacts/traces/an32_acs.json');
const acs = load('memory/design/replay_acs_fixture.json');
const result = { checks: [], maximum_matrix_error: 0 };
function check(name, fn) { fn(); result.checks.push(name); }
function maxMatrixError(a, b) { let error = 0; for (let i = 0; i < a.length; i++) for (let j = 0; j < a.length; j++) error = Math.max(error, Math.abs(a[i][j] - b[i][j])); return error; }
check('empty scenario has no invented pheromone', () => {
  const state = replay.reconstructReplayState(tiny.instance, [], null, -1);
  assert.equal(state.pheromoneMatrix, null); assert.deepEqual(state.pheromoneEdges, []);
});
check('first recorded event does not reveal final solution', () => {
  const state = replay.reconstructReplayState(tiny.instance, tiny.events, tiny.result, 0);
  assert.equal(state.bestCost, null); assert.deepEqual(state.bestRoutes, []);
});
check('benchmark sparse snapshot remains authoritative', () => {
  const index = benchmark.events.findIndex(event => event.event_type === 'pheromone_snapshot');
  const state = replay.reconstructReplayState(benchmark.instance, benchmark.events, benchmark.result, index);
  assert.equal(state.pheromoneMatrix, null);
  assert.deepEqual(state.pheromoneEdges, benchmark.events[index].payload.top_edges);
});
check('AS evaporation is exact before every full snapshot', () => {
  tiny.events.forEach((event, index) => {
    if (event.event_type !== 'pheromone_delta') return;
    const next = tiny.events.slice(index + 1).find(e => e.event_type === 'pheromone_snapshot');
    const state = replay.reconstructReplayState(tiny.instance, tiny.events, tiny.result, index);
    const error = maxMatrixError(state.pheromoneMatrix, next.payload.matrix);
    result.maximum_matrix_error = Math.max(result.maximum_matrix_error, error);
    assert.ok(error < 1e-12, `AS delta seq=${event.seq} error=${error}`);
  });
});
check('ACS depot returns and online decay match every next scored trail', () => {
  acs.events.forEach((event, index) => {
    if (event.event_type !== 'candidates_scored') return;
    const state = replay.reconstructReplayState(acs.instance, acs.events, acs.result, index);
    event.payload.candidates.forEach(candidate => {
      const error = Math.abs(state.pheromoneMatrix[event.payload.current_node][candidate.node] - candidate.tau);
      result.maximum_matrix_error = Math.max(result.maximum_matrix_error, error);
      assert.ok(error < 1e-12, `ACS seq=${event.seq} edge=${candidate.node} error=${error}`);
    });
  });
});
check('replay does not mutate source event payloads', () => {
  const before = JSON.stringify(acs);
  replay.reconstructReplayState(acs.instance, acs.events, acs.result, acs.events.length - 1);
  assert.equal(JSON.stringify(acs), before);
});
check('import accepts production instance and complete replay', () => {
  const instance = helpers.importedInstance(tiny.instance);
  const imported = helpers.importedReplay(tiny, instance);
  assert.equal(imported.result.best_solution.cost, tiny.result.best_solution.cost);
  assert.equal(imported.events.length, tiny.events.length);
});
check('import rejects depot mismatch, malformed matrix, BKS and score payload', () => {
  const badDepot = structuredClone(tiny.instance); badDepot.depot_id = 'wrong';
  assert.throws(() => helpers.importedInstance(badDepot));
  const badBks = structuredClone(tiny.instance); badBks.bks = 'invalid';
  assert.throws(() => helpers.importedInstance(badBks));
  const badMatrix = structuredClone(tiny.instance); badMatrix.edge_weight_type = 'EXPLICIT'; badMatrix.explicit_matrix = [];
  assert.throws(() => helpers.importedInstance(badMatrix));
  const badEvents = structuredClone(tiny); badEvents.events.find(e => e.event_type === 'candidates_scored').payload.candidates = [{}];
  assert.throws(() => helpers.importedReplay(badEvents, tiny.instance));
});
check('comparison distinguishes edited same-ID problem', () => {
  const edited = structuredClone(tiny.instance); edited.capacity += 1;
  assert.notEqual(helpers.objectiveFingerprint(edited), helpers.objectiveFingerprint(tiny.instance));
  const renamed = structuredClone(tiny.instance); renamed.id = 'renamed'; renamed.name = 'renamed';
  assert.equal(helpers.objectiveFingerprint(renamed), helpers.objectiveFingerprint(tiny.instance));
});
result.passed = result.checks.length;
fs.writeFileSync(path.join(__dirname, 'lab_replay_checks.json'), JSON.stringify(result, null, 2) + '\n');
console.log(JSON.stringify(result, null, 2));
