import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {generatedView, decisionFor, capabilities} from '../src/prototypeNative/model.mjs';
import {createClient} from '../src/prototypeNative/client.mjs';
const hex = 'a'.repeat(64);
const candidate = () => ({contract: 'prototype-frozen-native-adapter-v1', release: hex,
  production_admission: 'BLOCKED', institutional_promotion: false, seven_day: 'NO_GO',
  transport: 'OFFLINE_IN_PROCESS_TRANSPORT_NOT_NATIVE', native_result_verified: false, physical_exit_verified: false,
  run: {run_id: 'fictional-run', generated: true, state: 'COMPLETED', reviews: [], native_verified: false,
    evaluation_fingerprint: hex, latest_candidate_fingerprint: hex,
    result: {execution_mode: 'OFFLINE_IN_PROCESS_TRANSPORT_NOT_NATIVE', native_supervision_verified: false,
      original_result: {best_fitness: 0, schedule: [], history: [{generation: 0, best_fitness: 0}]},
      qualification: {fully_feasible_under_captured_policy: true}}}});
test('exact zero and genuine history representation remain visible', () => {
  const view = generatedView(candidate()); assert.equal(view.fitness, 0); assert.equal(view.history[0].best_fitness, 0);
  assert.equal(view.native, false); assert.equal(view.feasible, true);
});
for (const key of ['native_result_verified', 'physical_exit_verified']) test('in-process data cannot manufacture '+key, () => {
  const value = candidate(); value[key] = true;
  assert.throws(() => generatedView(value));
});
test('legacy cycle contract is not silently reinterpreted', () => {
  const value = candidate(); value.contract = 'fictional-prototype-cycle-v1'; assert.throws(() => generatedView(value));
});
test('review binds exact candidate and preserves zero feasibility separation', () => {
  const value = candidate(), body = decisionFor(value, 'APPROVE', ' Fictional review ', 'nonce');
  assert.equal(body.candidate_fingerprint, hex); assert.equal(body.expected_review, 0);
  value.run.result.qualification.fully_feasible_under_captured_policy = false;
  assert.throws(() => decisionFor(value, 'APPROVE', 'Review', 'nonce'));
  assert.equal(decisionFor(value, 'REQUEST_REVISION', 'Minimum deficit', 'nonce').decision, 'REQUEST_REVISION');
});
for (const state of ['BETWEEN_SEGMENTS', 'FAILED', 'INPUT_INFEASIBLE']) test('cannot review '+state, () => {
  const value = candidate(); value.run.state = state; assert.throws(() => decisionFor(value, 'APPROVE', 'Review', 'nonce'));
});
test('missing history, nonfinite fitness and repeated review fail closed', () => {
  const value = candidate(); delete value.run.result.original_result.history; assert.throws(() => generatedView(value));
  const bad = candidate(); bad.run.result.original_result.best_fitness = NaN; assert.throws(() => generatedView(bad));
  const reviewed = candidate(); reviewed.run.reviews.push({}); assert.throws(() => decisionFor(reviewed, 'REJECT', 'Review', 'nonce'));
});
test('server context exposes no inferred client role', () => {
  const context = {contract: 'fictional-native-console-v1', production_admission: 'BLOCKED', institutional_promotion: false,
    continuous_optimization: 'DISABLED', active_institutional_restore: false, seven_day: 'NO_GO',
    capabilities: {'review.decide': false}, own_preferences: [], execution: {available: false, mode: 'WINDOWS_JOB_NATIVE_PROCESS'}};
  assert.equal(capabilities(context).capabilities['review.decide'], false);
  context.production_admission = 'OPEN'; assert.throws(() => capabilities(context));
});
const ok = value => ({ok: true, json: async () => value});
test('uncertain command retries exact nonce and exact body', async () => {
  const calls = []; let first = true;
  const client = createClient(async (path, options) => {
    calls.push([path, options.body]); if (first) { first = false; throw new Error('connection lost'); } return ok({replayed: true});
  }, () => 'stable-nonce');
  await assert.rejects(client.mutate('/segment', 'POST', id => ({request_id: id})), /connection lost/);
  assert.equal(client.hasPending(), true);
  await assert.rejects(client.mutate('/segment', 'POST', () => ({})), /pending/);
  assert.equal((await client.retry()).replayed, true); assert.deepEqual(calls[0], calls[1]);
});
test('minimum CAS does not auto-retry a write without nonce', async () => {
  const client = createClient(async () => { throw new Error('connection lost'); });
  await assert.rejects(client.mutate('/minimum', 'PUT', () => ({expected_revision: 0}), false));
  await assert.rejects(client.retry(), /No safely retryable/);
  client.acknowledgeReload(); assert.equal(client.hasPending(), false);
});
test('definitive rejection clears pending command without creating a new one', async () => {
  const client = createClient(async () => ({ok: false, json: async () => ({detail: {code: 'FORBIDDEN'}})}));
  await assert.rejects(client.mutate('/segment', 'POST', () => ({})), /FORBIDDEN/);
  assert.equal(client.hasPending(), false);
});
test('selection changes reject stale reads even when transport ignores AbortSignal', async () => {
  let resolve;
  const client = createClient(() => new Promise(r => { resolve = r; }));
  const read = client.read('/old-run'); client.invalidate(); resolve(ok(candidate()));
  await assert.rejects(read, /Stale response/);
});
test('cooperative Stop remains independent of an in-flight segment request', async () => {
  let finish;
  const calls = [];
  const client = createClient(async (path, options) => {
    calls.push([path, options.body]);
    if (path === '/segment') return new Promise(resolve => { finish = resolve; });
    return ok({stop_requested: true, termination_verified: false});
  }, () => 'fictional-control-nonce');
  const segment = client.mutate('/segment', 'POST', id => ({request_id: id}));
  const stopped = await client.cooperativeStop('/run/stop');
  assert.equal(stopped.termination_verified, false); assert.equal(client.hasPending(), true);
  finish(ok({sequence: 1})); await segment; assert.equal(calls.length, 2);
});
test('uncertain Stop retries its own nonce without overwriting segment recovery', async () => {
  const calls = []; let failed = false;
  const client = createClient(async (path, options) => { calls.push(options.body);
    if (!failed) { failed = true; throw new Error('lost Stop acknowledgement'); } return ok({stop_requested: true});
  }, () => 'fictional-stop-nonce');
  await assert.rejects(client.cooperativeStop('/run/stop'));
  await assert.rejects(client.cooperativeStop('/another/stop'), /previous Stop/);
  await client.cooperativeStop('/run/stop'); assert.equal(calls[0], calls[1]);
});
test('actual workflow responses use the same frontend contract when supplied',
  {skip: !process.env.CONSOLE_WORKFLOW_EVIDENCE}, () => {
  const evidence = JSON.parse(fs.readFileSync(process.env.CONSOLE_WORKFLOW_EVIDENCE, 'utf8'));
  assert.equal(evidence.records.length, 2);
  for (const record of evidence.records) { assert.equal(generatedView(record).fitness, 450); }
  assert.equal(evidence.timetable.version, 1);
});
test('static console wires bounded APIs with safe DOM and no fake start', () => {
  const source = fs.readFileSync(new URL('../src/prototypeNative/console.mjs', import.meta.url), 'utf8');
  for (const path of ['/api/prototype/inputs/preferences/', '/api/prototype/inputs/weights/approve',
    '/api/prototype/inputs/prepare', '/api/prototype/cycle/admissions', '/segment', '/stop', '/decision', '/recover', '/export/']) assert.ok(source.includes(path));
  assert.ok(!/innerHTML|localStorage|sessionStorage|setInterval/.test(source));
  assert.ok(source.includes('NOT_PROVEN_BY_STOP_REQUEST')); assert.ok(source.includes('textContent'));
});
