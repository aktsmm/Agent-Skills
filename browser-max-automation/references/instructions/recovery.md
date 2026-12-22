# Bounded browser recovery

Use the local CommonJS helper with Node 18+ only when trusted adapters already exist. It does not attach, grant permissions, or run page-provided code. Supply an ordered shortlist for one logical action. For example, use a pinned CDP probe then an equivalent Playwright locator. Scope both to the same authorized item and release the first controller safely before any handoff.

```js
const { recover } = require('./scripts/recover.cjs');
const outcome = await recover({
  guard, observe, routes: [direct, locator], budget: { used: 0 }, waitMs: 2000
});
if (!outcome.ok) throw new Error(outcome.reason);
```

- Keep one budget across all controllers, including earlier attempts. Count dispatches in used. Unsupported read-only probes consume no writes. Bound discovery to distinct routes within the deadline. For single-dispatch work set budget.maxWrites to 1. Otherwise a second dispatch is possible only after definitive rejection, fresh confirmation of that rejection and authorization. This also applies to a nonzero initial used count. waitMs bounds discovery across routes. Zero skips pending waits. Bound the adapter calls themselves. Do not give a new budget to a failed operation, switch on exceptions or reset after a timeout. A thrown adapter error closes the budget. Report any uncertain action.
- guard returns true only for the verified target, permission, context and safe focus. Check for authentication, interruptions and cancellation throughout. Each adapter must bound its own calls and check the target again immediately before input. No hidden retries.
- observe returns applied only with durable proof. Before input, absent means an established clean starting state. After dispatch, only rejected means definitive non-application with no pending work, no refusal and no side effect. Missing confirmation, absence, conflicting evidence and timeouts are unresolved. Stop on safety or policy failures.
- Each named route provides a read-only probe returning pending while loading, unsupported for a confirmed capability gap, ready for a unique actionable target, or blocked otherwise. A route may send once. A thrown send can be reconciled as applied, never replayed. Report outcome.log without sensitive values.
- A missing locator alone is not a capability gap. For a canvas use current verified visual evidence with unique hit testing only when authorized. If a real native dialog takes over, stop page input and verify the new surface separately. Never turn a refusal into a different input channel.
