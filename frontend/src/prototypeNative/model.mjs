const fingerprint = value => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value);
export function capabilities(value) {
  if (value?.contract !== 'fictional-native-console-v1' || value.production_admission !== 'BLOCKED' ||
      value.institutional_promotion !== false || value.continuous_optimization !== 'DISABLED' ||
      value.active_institutional_restore !== false || value.seven_day !== 'NO_GO' ||
      !value.capabilities || !Object.values(value.capabilities).every(v => typeof v === 'boolean') ||
      !Array.isArray(value.own_preferences) || typeof value.execution?.available !== 'boolean' ||
      !['OFFLINE_IN_PROCESS_TRANSPORT_NOT_NATIVE', 'WINDOWS_JOB_NATIVE_PROCESS'].includes(value.execution.mode)) {
    throw new Error('Unverified console context.');
  }
  return value;
}
export function generatedView(envelope) {
  if (envelope?.contract !== 'prototype-frozen-native-adapter-v1' || !fingerprint(envelope.release) ||
      envelope.production_admission !== 'BLOCKED' || envelope.institutional_promotion !== false ||
      envelope.seven_day !== 'NO_GO' || !['OFFLINE_IN_PROCESS_TRANSPORT_NOT_NATIVE', 'WINDOWS_JOB_NATIVE_PROCESS'].includes(envelope.transport) ||
      typeof envelope.native_result_verified !== 'boolean' || typeof envelope.physical_exit_verified !== 'boolean') {
    throw new Error('Unverified versioned run.');
  }
  const run = envelope.run;
  if (envelope.transport === 'OFFLINE_IN_PROCESS_TRANSPORT_NOT_NATIVE' && envelope.physical_exit_verified) {
    throw new Error('An in-process result has no physical worker exit.');
  }
  if (!run || typeof run.run_id !== 'string' || typeof run.generated !== 'boolean' || !Array.isArray(run.reviews) ||
      !fingerprint(run.evaluation_fingerprint)) throw new Error('Invalid run metadata.');
  if (envelope.native_result_verified && (envelope.transport !== 'WINDOWS_JOB_NATIVE_PROCESS' ||
      !envelope.physical_exit_verified || !run.native_verified)) throw new Error('Missing native exit proof.');
  if (run.generated !== Boolean(run.result)) throw new Error('Inconsistent generated result.');
  if (!run.generated) return {run, fitness: null, feasible: false, history: [], schedule: [], native: false};
  const result = run.result, original = result.original_result;
  if (result.execution_mode !== envelope.transport || !original ||
      !Number.isFinite(original.best_fitness) || !Array.isArray(original.schedule) ||
      !Array.isArray(original.history) || typeof result.qualification?.fully_feasible_under_captured_policy !== 'boolean' ||
      !fingerprint(run.latest_candidate_fingerprint)) throw new Error('Invalid generated candidate.');
  if (Boolean(result.native_supervision_verified) !== envelope.native_result_verified ||
      Boolean(run.native_verified) !== envelope.native_result_verified) throw new Error('Inconsistent native verification.');
  return {run, fitness: original.best_fitness, feasible: result.qualification.fully_feasible_under_captured_policy,
    history: original.history, schedule: original.schedule, native: envelope.native_result_verified};
}
export function decisionFor(envelope, decision, explanation, id) {
  const view = generatedView(envelope);
  if (!view.run.generated || !['COMPLETED', 'STOPPED'].includes(view.run.state) || view.run.reviews.length ||
      !['APPROVE', 'REJECT', 'REQUEST_REVISION'].includes(decision) ||
      (decision === 'APPROVE' && !view.feasible) || typeof explanation !== 'string' || !explanation.trim()) {
    throw new Error('Review requires an unreviewed terminal candidate; approval also requires feasibility.');
  }
  return {request_id: id, expected_review: 0, candidate_fingerprint: view.run.latest_candidate_fingerprint,
    decision, explanation: explanation.trim()};
}
