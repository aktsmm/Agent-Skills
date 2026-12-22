// Copyright (c) yamapan (https://github.com/aktsmm)
// SPDX-License-Identifier: CC-BY-NC-SA-4.0
'use strict';

// Only trusted local adapters. Probes must be read-only. Each send performs
// one action with internal retries disabled, then observe reads durable state.
async function recover({ guard, observe, routes, budget, waitMs = 2000 }) {
  const maxWrites = budget?.maxWrites ?? 2;
  if (![1, 2].includes(maxWrites) || !Array.isArray(routes) || !routes.length || !budget ||
      !Number.isInteger(budget.used) || budget.used < 0 || budget.used > maxWrites ||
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
  const canSend = value => value === (budget.used ? 'rejected' : 'absent');
  if (!canSend(status)) return result(false, status === 'blocked' ? 'blocked' : 'unresolved');
  const end = performance.now() + waitMs;
  for (const route of routes) {
    if (budget.used >= maxWrites) return result(false, 'exhausted');
    if (!await safe()) return result(false, 'blocked');
    if (log.some(e => e.route === route.name)) return result(false, 'duplicate_route');
    const entry = { route: route.name, sent: false };
    log.push(entry);
    if (waitMs && performance.now() >= end) return result(false, 'not_ready');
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
    if (!canSend(status)) return result(false, 'unresolved');
    if (waitMs && performance.now() >= end) return result(false, 'not_ready');
    budget.used++;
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

// Pass a locator already scoped to the intended item. The caller supplies
// an authoritative attachment observation and an operation-wide budget.
async function attachFile({ input, path, guard, observe, budget, alternative }) {
  const fs = require('node:fs/promises');
  if (!require('node:path').isAbsolute(path)) throw new Error('absolute path required');
  const stat = await fs.lstat(path);
  if (!stat.isFile()) throw new Error('regular file required');
  const routes = [{
    name: 'file_input',
    async probe() {
      const count = await input.count();
      if (!count) return 'unsupported';
      if (count !== 1 || !await input.isEnabled()) return 'blocked';
      return await input.evaluate(e => e.tagName === 'INPUT' && e.type === 'file' &&
        e.files.length === 0) ? 'ready' : 'blocked';
    },
    async send() {
      const now = await fs.lstat(path);
      if (!now.isFile() || now.ino !== stat.ino || now.size !== stat.size ||
          now.mtimeMs !== stat.mtimeMs || !await guard()) throw new Error('changed');
      await input.setInputFiles(path, { timeout: 5000 });
    }
  }];
  if (alternative) routes.push(alternative);
  return recover({ guard, observe, budget, routes });
}
module.exports.attachFile = attachFile;
