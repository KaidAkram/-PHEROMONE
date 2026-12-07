/* Independent read-only frontend probes. Run: node memory/independent_audit/frontend_probes.cjs
 * Writes only frontend_probes.json beside this script. No application source is changed.
 * Replay cases execute the production TypeScript, transpiled using the installed compiler.
 * Generator case mirrors the UI's current object construction and checks it using production
 * Python Instance.model_validate; it is not presented as a browser interaction.
 */
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const crypto = require('node:crypto');
const { spawnSync } = require('node:child_process');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname, '../..');
const read = (p) => fs.readFileSync(path.join(root, p), 'utf8');
const json = (p) => JSON.parse(read(p));
const sha = (p) => crypto.createHash('sha256').update(fs.readFileSync(path.join(root, p))).digest('hex');
const ts = require(path.join(root, 'web/node_modules/typescript'));
const productionCode = ts.transpileModule(read('web/src/engine/replayMachine.ts'), {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
}).outputText;
const context = { exports: {} };
vm.runInNewContext(productionCode, context);
const replay = context.exports.reconstructReplayState;

const an32 = json('artifacts/traces/an32_acs.json');
const snapshotIndex = an32.events.findIndex((e) => e.event_type === 'pheromone_snapshot');
const snapshot = an32.events[snapshotIndex];
const snapshotState = replay(an32.instance, an32.events, an32.result, snapshotIndex);
const reportedEdge = snapshot.payload.top_edges[0];
const benchmarkSnapshot = {
  evidence_kind: 'executed_production_replay',
  artifact: 'artifacts/traces/an32_acs.json',
  event_index: snapshotIndex, seq: snapshot.seq, iteration: snapshot.iteration,
  payload_matrix: snapshot.payload.matrix,
  authoritative_top_edge: reportedEdge,
  reconstructed_matrix_value_at_authoritative_edge: snapshotState.pheromoneMatrix[reportedEdge.u][reportedEdge.v],
  authoritative_edge_present_in_reconstructed_top_45: snapshotState.pheromoneEdges.some((e) => e.u === reportedEdge.u && e.v === reportedEdge.v),
  reconstructed_first_edge: snapshotState.pheromoneEdges[0],
  source_references: ['web/src/engine/replayMachine.ts:263', 'web/src/engine/replayMachine.ts:313'],
};

const tiny = json('artifacts/traces/tiny6_as_teaching.json');
const deltaIndex = tiny.events.findIndex((e) => e.event_type === 'pheromone_delta');
const afterIndex = tiny.events.findIndex((e, i) => i > deltaIndex && e.event_type === 'pheromone_snapshot');
const deltaState = replay(tiny.instance, tiny.events, tiny.result, deltaIndex);
const actualMatrix = tiny.events[afterIndex].payload.matrix;
const deltaMismatches = [];
for (let u = 0; u < actualMatrix.length; u++) {
  for (let v = u + 1; v < actualMatrix.length; v++) {
    if (Math.abs(deltaState.pheromoneMatrix[u][v] - actualMatrix[u][v]) > 1e-12) {
      deltaMismatches.push({u, v, reconstructed: deltaState.pheromoneMatrix[u][v], authoritative: actualMatrix[u][v]});
    }
  }
}
const teachingDelta = {
  evidence_kind: 'executed_production_replay',
  artifact: 'artifacts/traces/tiny6_as_teaching.json',
  delta_seq: tiny.events[deltaIndex].seq,
  subsequent_snapshot_seq: tiny.events[afterIndex].seq,
  intervening_event_types: tiny.events.slice(deltaIndex + 1, afterIndex).map((e) => e.event_type),
  mismatch_count: deltaMismatches.length,
  mismatches: deltaMismatches,
  source_references: ['web/src/engine/replayMachine.ts:244'],
};

const actualDecision = tiny.events.find((e) => e.seq === 7);
const demoCandidates = [
  {node:1,demand:5,tau:0.002165,eta:0.2,feasible:true},
  {node:3,demand:8,tau:0.002165,eta:0.142857,feasible:false},
  {node:4,demand:4,tau:0.002165,eta:0.25,feasible:true},
  {node:5,demand:3,tau:0.002165,eta:0.142857,feasible:true},
  {node:6,demand:5,tau:0.002165,eta:0.083333,feasible:true},
];
const weights = demoCandidates.map((c) => c.feasible ? c.tau * c.eta ** 2.5 : 0);
const denominator = weights.reduce((a,b) => a+b,0);

// Exact seeded clustered generation and spread semantics currently used by LabPage.
const original = json('web/src/data/instances.json').instances['synthetic-city-18'];
let seedState = (42 + 1337) >>> 0;
const nextRand = () => { seedState = (seedState * 1664525 + 1013904223) >>> 0; return seedState / 4294967296; };
const nodes = [{index:0,original_id:1,x:50,y:50,demand:0,is_depot:true}];
const centers = [[22,24],[78,25],[25,76],[76,78]];
for (let i=1; i<=16; i++) {
  let x=10+Math.round(nextRand()*80), y=10+Math.round(nextRand()*80);
  const c=centers[(i-1)%centers.length];
  x=Math.max(4,Math.min(96,Math.round(c[0]+(nextRand()-.5)*18)));
  y=Math.max(4,Math.min(96,Math.round(c[1]+(nextRand()-.5)*18)));
  nodes.push({index:i,original_id:i+1,x,y,demand:3+Math.floor(nextRand()*9),is_depot:false});
}
const to_internal={}, to_original={};
nodes.forEach(n=>{to_internal[String(n.original_id)]=n.index;to_original[String(n.index)]=n.original_id;});
const generated={...original,id:'custom-scenario-16c',name:'Custom Scenario (16 customers)',source:'custom',edge_weight_type:'EUC_2D',explicit_matrix:null,nodes,id_map:{to_internal,to_original},bks:{cost:null,min_vehicles:null,proven_optimal:false,comparable:false,source:null}};
const pyCode = [
  'import sys,json',
  'from solver.schemas import Instance,RunConfig',
  'payload=json.load(sys.stdin)',
  'out={}',
  'try:',
  ' Instance.model_validate(payload)',
  ' out["generated_schema_valid"]=True',
  'except Exception as exc:',
  ' out["generated_schema_valid"]=False',
  ' out["validation_error"]=str(exc)',
  'out["requested_hybrid_alpha"]=3',
  'out["effective_hybrid_alpha"]=RunConfig(instance_id="probe",algorithm="hybrid_aco",alpha=3,aco_variant="acs").alpha',
  'print(json.dumps(out))',
].join('\n');
const python = spawnSync('python', ['-c',pyCode],{cwd:root,input:JSON.stringify(generated),encoding:'utf8'});
if(python.status!==0) throw new Error(`Python probe failed: ${python.status}: ${python.stderr}`);
const schemaCheck=JSON.parse(python.stdout);
const sourceOnly = [
  {issue:'Active SSE callbacks can update state after Editor/import/offline controls replace workingInstance; final-result fetch also finishes after isComputing becomes false.',evidence_kind:'source_only_not_browser_reproduced',references:['web/src/pages/LabPage.tsx:224','web/src/pages/LabPage.tsx:326','web/src/pages/LabPage.tsx:340','web/src/pages/LabPage.tsx:884','web/src/pages/LabPage.tsx:1372']},
  {issue:'Completed-run stream terminal event without stream_end follows client onError path; error recovery does not save the result for Compare.',evidence_kind:'source_only_not_browser_reproduced',references:['api/main.py:stream_run_events','web/src/services/apiClient.ts:148','web/src/services/apiClient.ts:168','web/src/pages/LabPage.tsx:359']},
  {issue:'Identical generated customer counts reuse instance IDs, so Compare ID-only warning misses changed demand or geometry.',evidence_kind:'source_only_not_browser_reproduced',references:['web/src/pages/LabPage.tsx:411','web/src/pages/LabPage.tsx:1354']},
  {issue:'Malformed instance JSON receives only nodes/capacity checks before render assumes bks/fleet/IDs.',evidence_kind:'source_only_not_browser_reproduced',references:['web/src/pages/LabPage.tsx:499','web/src/pages/LabPage.tsx:1146']},
  {issue:'Chapter navigation drops mode=capture; nonnumeric or fractional chapter values are not normalized to integers.',evidence_kind:'source_only_not_browser_reproduced',references:['web/src/pages/PresentPage.tsx:600','web/src/pages/PresentPage.tsx:651']},
];
const evidence={
  generated_at_utc:new Date().toISOString(), node_version:process.version,
  methodology:'No application changes. Production replay TS transpiled and executed. Generator is a source-mirrored payload checked by production Python schema; browser behavior is not asserted here.',
  source_sha256:Object.fromEntries(['web/src/engine/replayMachine.ts','web/src/pages/LabPage.tsx','web/src/pages/PresentPage.tsx','solver/schemas.py','artifacts/traces/an32_acs.json','artifacts/traces/tiny6_as_teaching.json','web/src/data/offline_traces.json'].map(p=>[p,sha(p)])),
  benchmark_snapshot:benchmarkSnapshot,
  teaching_delta:teachingDelta,
  presenter_probability:{evidence_kind:'artifact_comparison_and_source_mirrored_calculation',source:'web/src/pages/PresentPage.tsx:588',actual_trace_sequence_7:actualDecision,source_demo_candidates:demoCandidates,default_demo_probabilities:demoCandidates.map((c,i)=>({node:c.node,prob:weights[i]/denominator})),alpha_cancels_because_all_tau_equal:new Set(demoCandidates.filter(c=>c.feasible).map(c=>c.tau)).size===1},
  generated_scenario:{evidence_kind:'source_mirrored_UI_payload_checked_with_production_Python_schema',source_references:['web/src/pages/LabPage.tsx:409','web/src/pages/LabPage.tsx:429'],prior_instance:original.id,retained_depot_id:generated.depot_id,generated_depot_original_id:generated.nodes[0].original_id,python_exit_code:python.status,...schemaCheck},
  eager_trace_import_graph:{evidence_kind:'source_static_import_graph_network_measurement_separate',entry:'web/src/main.tsx',edges:['main.tsx:14 -> App.tsx','App.tsx:7 -> pages/HomePage.tsx (static eager import)','HomePage.tsx:16 -> data/offlineData.ts (static import)','offlineData.ts:7 -> offline_traces.json (static import)','vite.config.ts:18 -> manual chunk offline-traces (chunk separation does not add dynamic loading)'],contradictory_claims:['docs/CASE_STUDY.md:106 on-demand lazy offline-traces','artifacts/verification/AUDIT.md:58 On-Demand Lazy Offline Traces']},
  source_only_findings:sourceOnly,
};
fs.writeFileSync(path.join(__dirname,'frontend_probes.json'),JSON.stringify(evidence,null,2)+'\n','utf8');
assert.notEqual(benchmarkSnapshot.reconstructed_matrix_value_at_authoritative_edge,reportedEdge.tau);
assert.equal(benchmarkSnapshot.authoritative_edge_present_in_reconstructed_top_45,false);
assert.equal(deltaMismatches.length,5);
assert.equal(schemaCheck.generated_schema_valid,false);
assert.match(schemaCheck.validation_error,/depot_id \(0\) must match node\[0\].original_id \(1\)/);
assert.equal(schemaCheck.effective_hybrid_alpha,1);
console.log(JSON.stringify({output:'memory/independent_audit/frontend_probes.json',production_replay_mismatch_cases:2,teaching_mismatched_edges:deltaMismatches.length,generated_scenario_schema_valid:schemaCheck.generated_schema_valid,hybrid_requested_alpha:3,hybrid_effective_alpha:schemaCheck.effective_hybrid_alpha},null,2));
