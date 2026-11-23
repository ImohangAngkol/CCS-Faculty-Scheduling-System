/* Stable mutation retries, abortable reads, no credentials persisted. */
export function createClient(fetcher = fetch, identity = () => crypto.randomUUID()) {
  let csrf = null, epoch = 0, pending = null, stopPending = null;
  const controllers = new Set();
  function invalidate() { epoch++; for (const c of controllers) c.abort(); controllers.clear(); }
  async function request(path, method, body, signal) {
    const reply = await fetcher(path, {method, credentials: 'same-origin', cache: 'no-store', signal,
      headers: body ? {'Content-Type': 'application/json', 'X-CSRF-Token': csrf ?? ''} : {},
      body: body ? JSON.stringify(body) : undefined});
    let value;
    try { value = await reply.json(); }
    catch { throw new Error('Response unreadable; reload state before another operation.'); }
    if (!reply.ok) {
      const error = new Error(value?.detail?.code ?? 'Request rejected. Reload state and check authority.');
      error.response = value; error.definitive = true; throw error;
    }
    return value;
  }
  return {
    invalidate,
    async session() { invalidate(); const ticket = epoch; const value = await request('/api/auth/me', 'GET');
      if (ticket !== epoch) throw new Error('Stale session ignored.'); csrf = value.csrf_token; return value; },
    async login(username, password) { invalidate(); csrf = null; pending = stopPending = null; const ticket = epoch;
      const value = await request('/api/auth/login', 'POST', {username, password});
      if (ticket !== epoch) throw new Error('Stale login ignored.'); csrf = value.csrf_token; return {signed_in: true}; },
    async read(path) { const ticket = epoch, control = new AbortController(); controllers.add(control);
      try { const value = await request(path, 'GET', undefined, control.signal);
        if (ticket !== epoch) throw new Error('Stale response ignored.'); return value;
      } finally { controllers.delete(control); } },
    async mutate(path, method, makeBody, idempotent = true) {
      if (pending) throw new Error('Resolve the pending operation before issuing a new command.');
      invalidate(); const body = makeBody(identity());
      pending = {path, method, body, idempotent};
      try { const value = await request(path, method, body); pending = null; return value; }
      catch (error) { if (error.definitive) pending = null; throw error; }
    },
    async retry() {
      if (!pending?.idempotent) throw new Error('No safely retryable command. Reload state first.');
      const {path, method, body} = pending;
      try { const value = await request(path, method, body); pending = null; return value; }
      catch (error) { if (error.definitive) pending = null; throw error; }
    },
    // Separate idempotent control lane: Stop must remain usable while a
    // synchronous segment request is in flight. This never cancels HTTP as
    // a substitute for observing actual worker termination.
    async cooperativeStop(path) {
      if (stopPending && stopPending.path !== path) throw new Error('Resolve the previous Stop request first.');
      if (!stopPending) stopPending = {path, body: {request_id: identity()}};
      try { const result = await request(path, 'POST', stopPending.body); stopPending = null; return result; }
      catch (error) { if (error.definitive) stopPending = null; throw error; }
    },
    // Explicit operator reconciliation, never an automatic new nonce after a timeout.
    acknowledgeReload() { pending = null; },
    hasPending() { return pending !== null; },
  };
}
