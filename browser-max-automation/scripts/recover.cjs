// Copyright (c) yamapan (https://github.com/aktsmm)
// SPDX-License-Identifier: CC-BY-NC-SA-4.0
'use strict';

// Only trusted local adapters. Probes must be read-only. Each send performs
// one action with internal retries disabled, then observe reads durable state.
async function recover({ guard, observe, routes, budget, waitMs = 2000 }) {
  if (!Array.isArray(routes) || !routes.length || !budget ||
      !Number.isInteger(budget.used) || budget.used < 0 || budget.used > 2 ||
      budget.closed || !Number.isInteger(waitMs) || waitMs < 0 || waitMs > 30000)
    throw new Error('invalid or closed operation');
  budget.closed = true; // includes concurrent calls and unexpected exceptions
  const log = [];
  const result = (ok, reason) => ({ ok, reason, attempts: budget.used, log });
  const safe = async () => (await guard()) === true;
  const state = async () => {
    if (!await safe()) return 'blocked';
    const status = await observe();
    return await safe() ? status : 'blocked';
  };
  let status = await state();
  if (status === 'applied') return result(true, 'already_applied');
  if (status !== 'absent') return result(false, 'unresolved');
  for (const route of routes) {
    if (budget.used >= 2) return result(false, 'exhausted');
    if (!await safe()) return result(false, 'blocked');
    if (log.some(e => e.route === route.name)) return result(false, 'duplicate_route');
    budget.used++;
    const entry = { route: route.name, sent: false };
    log.push(entry);
    const end = performance.now() + waitMs;
    let ready;
    for (;;) {
      ready = await route.probe();
      if (!await safe()) return result(false, 'blocked');
      if (ready !== 'pending') break;
      if (performance.now() >= end) return result(false, 'not_ready');
      await new Promise(resolve => setTimeout(resolve, 50));
    }
    if (ready === 'unsupported') {
      entry.reason = 'unsupported';
      continue;
    }
    if (ready !== 'ready') return result(false, 'blocked');
    status = await state();
    if (status === 'applied') return result(true, 'already_applied');
    if (status !== 'absent' && !(status === 'rejected' && log.length === 2 &&
        log[0].reason === 'rejected')) return result(false, 'unresolved');
    entry.sent = true;
    try {
      await route.send();
    } catch {
      // A thrown or timed-out dispatch may already have changed the target.
      entry.uncertain = true;
    }
    status = await state();
    if (status === 'applied') return result(true, 'verified');
    // A missing result is not proof of rejection. Never replay a dispatch
    // without a definitive non-application receipt and no in-flight work.
    if (status !== 'rejected' || entry.uncertain) return result(false, 'unresolved');
    entry.reason = 'rejected';
  }
  return result(false, 'no_safe_route');
}
module.exports = { recover };
