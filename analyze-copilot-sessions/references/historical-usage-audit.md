# Historical Usage Audit

## Plan And Preserve

- Fix an inclusive start and exclusive end in the requested timezone before scanning; test midnight boundaries after UTC conversion.
- Inventory source schemas, file counts, sizes, and date coverage first. Inspect keys, not conversation values, in tool output; classify task text locally and emit only derived categories.
- Select candidates by metadata before reading bodies. A capped session index, file modification date, or missing usage row cannot prove inactivity.
- Separate discovery, parsing, and reporting. Persist aggregate counters, processed-file identities, exclusions, errors, and coverage after each bounded batch and on controlled interruption; resume without counting completed batches twice.
- Budget source lanes independently. Recover a failed lane from its checkpoint or a narrower indexed subset, not by restarting every store. Report unavailable counters as unmeasured, never as a successful scan.

## Source Contracts

| Source | Countable unit | Constraints |
| --- | --- | --- |
| SDK `events.jsonl` | Typed event or structured model-usage record | Stream lines; inspect `session.usage_record.data.usage` when present. Do not equate assistant messages or tool events with model calls. |
| Local session-store SQLite | Indexed session, turn, or usage row | Open read-only with query-only enabled. Compare per-day coverage against source events; the index may omit dates with substantial activity. |
| App session SQLite | Session configuration and stored status | Join canonical project metadata where available; session totals may span the reporting window and a running flag may be stale. |
| VS Code chat snapshot/journal | Reconstructed user request | Decode snapshots and deltas before counting; lines and response updates are not requests. |
| Legacy debug log | Observed LLM request/response | Keep debug and frontend request metrics separate unless a verified identity join proves equivalence. |
| Scheduler history | Dispatch attempt and recorded turn outcome | A successful dispatch is not completed inference or a delivered business result. |
| Agentic Workflow history | Workflow run | Definition, dispatch, successful job, observed inference, and billed usage are distinct evidence levels. |

These are observed storage shapes, not a version-independent API. Unknown shapes require a schema check, not a guessed fallback.

## Reconstruct And Reconcile

- For observed VS Code journals, `kind=0` contains a snapshot in `v`; `kind=1` replaces the value at `k`; `kind=2` modifies an array at `k`, replacing its tail from optional index `i` with `v`. Without `i`, append; absent `v` can truncate. Verify against the stored schema and synthetic append, replacement, truncation, and ignored-response-delta cases before aggregating.
- Keep only needed request metadata and locally derived categories. Record missing timestamps and unknown patches as coverage gaps; do not silently produce complete-looking totals.
- Deduplicate SDK events by event ID and usage by a verified accounting/call identity; retain source-session attribution across forks. Measure missing and duplicate identities rather than assuming every store shares one ID.
- SDK history, App sessions, frontend caches, debug logs, and indexed usage can represent the same operation. Keep totals separate until joins are verified; never add a ledger merely because its IDs differ.
- Resolve worktree aliases through canonical repository/project metadata rather than treating each generated checkout name as a separate task.
- Reconcile daily, model, source, and project subtotals independently against the included total. Report denominators, excluded records/dates, and units beside percentages; task keywords can be multilabel and are not time shares.

## Recurring Work And Liveness

- Separate session lifespan, request/turn elapsed time, confirmation waits, queue waits, summed job time, and summed model-call time. Parallel sums can exceed wall time; waiting alone does not demonstrate token consumption or a runaway loop.
- Repeated identical calls are candidates for investigation, not proof of waste. Require observed unchanged progress or retry evidence before diagnosing a loop.
- Enumerate enabled schedules separately from actual runs. For current activity, declare the observation window, correlate execution-bearing events or direct run state, and exclude this audit and its workers.
- Treat stale running flags, resident processes, workspace-dependent enabled tasks, and elapsed time as insufficient liveness evidence. Refresh active/queued/waiting state before the final report and timestamp the result.

## Agentic Workflow Evidence

- Discover the owned repository scope and paginate registered workflow histories for the requested period; reconcile unique run IDs with endpoint totals. State gaps for deleted workflows, repositories, and expired artifacts.
- When `gh aw logs` is requested, inspect installed command help and actually read a bounded retained sample, or report its access/retention failure. Help output and workflow YAML alone do not verify runtime inference.
- Write downloaded artifacts only to analysis scratch. Extract engine/model, request counts, tokens, cache categories, and outcome metadata locally; keep raw prompts, responses, and command arguments out of reports and remove only newly created raw scratch afterward.
- Label configured models separately from observed runtime models; do not extrapolate a few sampled runs to period-wide token usage or billing.
- Workflow elapsed time can include concurrency queues. Compare representative long runs with job timestamps before calling them continuous model execution; keep scheduled feed collection separate from AI jobs it triggers.

## Completion

Report peak days with task categories, recurring jobs and timestamped current state, model/feature breakdowns with their own denominators, and unresolved coverage. Preserve body-free aggregate evidence outside source stores; do not stop after launching collectors or claim missing counters are complete.
