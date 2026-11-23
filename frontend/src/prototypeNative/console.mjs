import {capabilities, generatedView, decisionFor} from './model.mjs';
import {createClient} from './client.mjs';
import {weightCommand, freezeCommand} from '/prototype/inputs/model.mjs';
import {validateView, changeFor} from '/prototype/workload/model.mjs';

const el = id => document.getElementById(id), client = createClient();
const pretty = value => JSON.stringify(value, null, 2);
const path = () => '/api/prototype/native-v1/runs/'+encodeURIComponent(el('run').value.trim());
const cycle = () => '/api/prototype/cycle/runs/'+encodeURIComponent(el('run').value.trim());
let scope = null, selected = null, weight = null, minimum = null, selection = null, preference = null, busy = false;
let segmentBusy = false, stopping = false;
el('run').value = new URL(location.href).searchParams.get('run') ?? '';
function controls() {
  const cap = scope?.capabilities ?? {}, view = selected ? generatedView(selected) : null;
  for (const item of document.querySelectorAll('button, input, textarea, select')) item.disabled = busy;
  const enable = (id, allowed) => { el(id).disabled = busy || !allowed; };
  enable('retry', client.hasPending()); enable('reconcile', client.hasPending());
  enable('approve-weights', cap['weights.approve'] && weight);
  enable('save-minimums', cap.minimum_configure && minimum);
  enable('freeze', cap.prepare && selection); enable('admit', cap['run.create']);
  enable('segment', cap['run.segment'] && scope?.execution.available && view &&
    !['COMPLETED', 'STOPPED', 'INPUT_INFEASIBLE', 'FAILED'].includes(view.run.state) && !client.hasPending());
  el('stop').disabled = !cap['run.stop'] || stopping || (busy && !segmentBusy);
  enable('recover', cap['run.recover']);
  enable('save-preference', preference && scope?.own_preferences.length);
  const review = cap['review.decide'] && view?.run.generated &&
    ['COMPLETED', 'STOPPED'].includes(view.run.state) && !view.run.reviews.length;
  enable('approve', review && view.feasible); enable('reject', review); enable('revise', review);
  enable('versions', cap['schedule.read']);
  for (const kind of ['json', 'csv', 'txt']) enable(kind, cap['schedule.export'] && view?.run.generated);
}
async function work(action) {
  if (busy) return;
  busy = true; controls(); el('status').textContent = 'Loading; no automatic retry or next segment.';
  try { const result = await action(); el('result').textContent = pretty(result);
    el('status').textContent = 'Request completed. Execution and acceptance classifications are shown separately.'; }
  catch (error) { el('status').textContent = error.message;
    if (error.response) el('result').textContent = pretty(error.response); }
  finally { busy = false; controls(); }
}
function resetViews() { scope = selected = weight = minimum = selection = preference = null;
  for (const id of ['context', 'result', 'schedule', 'candidate']) el(id).textContent = '';
  el('preference').value = ''; el('weight-values').value = ''; el('minimum-fields').replaceChildren();
  for (const id of ['preferences', 'weights', 'minimums', 'preparation', 'runs']) el(id).hidden = true;
}
async function loadContext() {
  scope = capabilities(await client.read('/api/prototype/native-v1/context'));
  el('context').textContent = pretty({scope: scope.scope, execution: scope.execution,
    segment_seconds: scope.segment_seconds, run_lifetime_seconds: scope.run_lifetime_seconds});
  const cap = scope.capabilities;
  for (const [id, allowed] of [['preferences', scope.own_preferences.length], ['weights', cap['weights.read']],
    ['minimums', cap.minimum_read], ['preparation', cap.prepare], ['runs', cap['run.read']]]) el(id).hidden = !allowed;
  el('faculty').replaceChildren(...scope.own_preferences.map(row => {
    const option = document.createElement('option'); option.value = String(row.faculty_code);
    option.textContent = 'Faculty '+row.faculty_code; return option;
  }));
  return scope;
}
function display(value) {
  const view = generatedView(value); selected = value;
  el('run').value = view.run.run_id;
  const url = new URL(location.href); url.searchParams.set('run', view.run.run_id); history.replaceState(null, '', url);
  el('candidate').textContent = `${view.run.state}; original fitness: ${view.fitness ?? 'unavailable'}; fully feasible: ${view.feasible}; native verified: ${view.native}; physical exit verified: ${value.physical_exit_verified}.`;
  el('schedule').textContent = pretty({assignments: view.schedule, qualification: view.run.result?.qualification ?? null,
    fitness_history: view.history, provenance: view.run.provenance, supervision: value.supervision});
  return value;
}
const refresh = async () => display(await client.read(path()));
el('login').addEventListener('submit', event => { event.preventDefault(); work(async () => {
  resetViews(); const password = el('password').value; el('password').value = '';
  await client.login(el('username').value, password); return loadContext();
}); });
el('session').addEventListener('click', () => work(async () => { resetViews(); await client.session(); return loadContext(); }));
el('retry').addEventListener('click', () => work(async () => { const result = await client.retry();
  selected = null; return {replayed_same_command: true, response: result, next: 'Reload the affected revision or run before continuing.'}; }));
el('reconcile').addEventListener('click', () => work(async () => {
  // Operator confirms inspection, rather than silently reissuing an uncertain write.
  client.acknowledgeReload(); selected = weight = minimum = selection = preference = null;
  return {pending_cleared: true, next: 'Reload current revisions and run status.'};
}));
el('run').addEventListener('input', () => { client.invalidate(); selected = null; el('schedule').textContent = ''; el('candidate').textContent = ''; controls(); });
el('faculty').addEventListener('change', () => { client.invalidate(); preference = null; el('preference').value = ''; controls(); });
el('load-preference').addEventListener('click', () => work(async () => {
  const code = Number(el('faculty').value), row = scope.own_preferences.find(r => r.faculty_code === code);
  const value = await client.read('/api/prototype/inputs/preferences/'+code); preference = value;
  const template = {...(value.preference.body ?? row.template)}; delete template.faculty_code;
  el('preference').value = pretty(template); return value;
}));
el('save-preference').addEventListener('click', () => work(() => client.mutate('/api/prototype/inputs/preferences/'+el('faculty').value,
  'PUT', id => ({request_id: id, expected_revision: preference.preference.revision, preference: JSON.parse(el('preference').value)}))));
el('timetable').addEventListener('click', () => work(() => client.read('/api/prototype/cycle/timetable/'+el('faculty').value)));
el('load-weights').addEventListener('click', () => work(async () => { weight = await client.read('/api/prototype/inputs/weights');
  el('weight-values').value = pretty(weight.configurable_penalties); return weight; }));
el('approve-weights').addEventListener('click', () => work(() => client.mutate('/api/prototype/inputs/weights/approve', 'POST',
  id => weightCommand(weight, el('weight-values').value, id))));
el('load-minimums').addEventListener('click', () => work(async () => {
  minimum = validateView(await client.read('/api/prototype/workload')); el('minimum-fields').replaceChildren();
  for (const row of minimum.faculty) {
    const label = document.createElement('label'), input = document.createElement('input');
    label.textContent = `Faculty ${row.faculty_code}: eligible upper bound ${row.eligible_units}; soft target ${row.soft_target_teaching_units}. Minimum `;
    input.type = 'number'; input.min = '0'; input.max = String(row.maximum_teaching_units); input.step = '1';
    input.dataset.code = String(row.faculty_code); input.value = row.minimum_teaching_units ?? '';
    label.append(input); el('minimum-fields').append(label);
  } return minimum;
}));
el('save-minimums').addEventListener('click', () => work(() => client.mutate('/api/prototype/workload', 'PUT',
  () => changeFor(minimum, new Map([...el('minimum-fields').querySelectorAll('input')].map(input => [Number(input.dataset.code), input.value]))), false)));
el('selection').addEventListener('click', () => work(async () => { selection = await client.read('/api/prototype/inputs/selection'); return selection; }));
el('freeze').addEventListener('click', () => work(async () => {
  const frozen = await client.mutate('/api/prototype/inputs/prepare', 'POST', id => freezeCommand(selection, id));
  el('prepared').value = frozen.preparation_id; return frozen;
}));
el('admit').addEventListener('click', () => work(async () => {
  selected = null;
  const admitted = await client.mutate('/api/prototype/cycle/admissions', 'POST', id => ({request_id: id, preparation_id: el('prepared').value.trim()}));
  el('run').value = admitted.run_id; return refresh();
}));
el('list').addEventListener('click', () => work(() => client.read('/api/prototype/cycle/runs')));
el('inspect').addEventListener('click', () => work(refresh));
el('segment').addEventListener('click', async () => {
  segmentBusy = true;
  try { await work(async () => display(await client.mutate(path()+'/segment', 'POST', id => ({request_id: id})))); }
  finally { segmentBusy = false; controls(); }
});
el('stop').addEventListener('click', async () => {
  if (stopping) return; stopping = true; controls();
  try { const response = await client.cooperativeStop(cycle()+'/stop');
    el('result').textContent = pretty({response, worker_termination: 'NOT_PROVEN_BY_STOP_REQUEST'});
    el('status').textContent = 'Cooperative Stop requested. Refresh durable status to verify the outcome.';
  } catch (error) { el('status').textContent = error.message+' Click Stop again to retry the same uncertain Stop command.'; }
  finally { stopping = false; controls(); }
});
el('recover').addEventListener('click', () => work(async () => { const value = await client.mutate(path()+'/recover', 'POST', () => ({}));
  await refresh(); return value; }));
for (const [id, decision] of [['approve', 'APPROVE'], ['reject', 'REJECT'], ['revise', 'REQUEST_REVISION']]) {
  el(id).addEventListener('click', () => work(async () => {
    await client.mutate(cycle()+'/decision', 'POST', nonce => decisionFor(selected, decision, el('explanation').value, nonce)); return refresh();
  }));
}
el('compare').addEventListener('click', () => work(() => client.read('/api/prototype/cycle/compare/'+encodeURIComponent(el('run').value)+'/'+encodeURIComponent(el('other').value))));
el('versions').addEventListener('click', () => work(() => client.read('/api/prototype/cycle/versions')));
for (const kind of ['json', 'csv', 'txt']) el(kind).addEventListener('click', () => work(async () => {
  const response = await fetch(path()+'/export/'+kind, {credentials: 'same-origin', cache: 'no-store'});
  if (!response.ok) throw new Error('Export rejected; no download created.');
  const url = URL.createObjectURL(await response.blob());
  try { const link = document.createElement('a'); link.href = url; link.download = 'fictional-native-protocol.'+kind; link.click(); }
  finally { URL.revokeObjectURL(url); }
  return {downloaded: kind, institutional_publication: false};
}));
controls();
