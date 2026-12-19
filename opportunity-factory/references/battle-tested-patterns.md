# Battle-Tested Patterns

These are the operational lessons to preserve when turning the factory into a mobile app workspace, Steam game workspace, SaaS lab, content machine, or internal improvement loop.

## 1. Queue, Not Fixed Phase Pipeline

Use a queue of small tasks instead of a rigid linear phase plan.

- Good: add the next `discover`, `research`, `review`, or `build` task when evidence calls for it.
- Bad: force every idea through every stage even after a kill signal appears.

Why: a factory should move attention to the current bottleneck, not worship a diagram.

## 2. Artifact-Only Workers

Workers should write one evidence artifact and avoid shared state mutation.

- Worker output: `artifacts/<task-id>.md` or equivalent.
- State update: orchestrator/reducer imports the artifact and updates queue, logs, and ledgers.

Why: multiple agents editing the same JSON, database row, or tracker creates race conditions, partial writes, and hard-to-debug corruption.

## 3. Single-Writer Reducer

Have exactly one component update shared state.

The reducer should:

- detect completed artifacts
- parse structured data blocks
- move tasks to done/failed/skipped
- update ledgers and summaries
- record parse failures without losing the artifact

If parsing fails, keep the task open and retry after the artifact is fixed.

For JSON array queues, never append raw fragments. Read, parse, update the in-memory array, rewrite the full file, parse it again, and restore a backup if validation fails.

## 4. One Pulse, One Task

Limit each worker run to one task.

Why: this prevents runaway loops, keeps costs bounded, and makes outputs auditable. If a task wants to do five things, split it into five tasks.

For small, low-risk queues, a single scheduled pulse may run commander, one worker task, and reducer together. Do this only when tasks have explicit auto-eligibility and the pulse has locking/idempotency.

## 5. Pain-First Scouting

Start from raw unmet need, not from technology or what would be fun to build.

Mix sources every discovery pass:

- user reviews and low-star complaints
- Reddit / forums / community threads
- X or social posts with real frustration
- support questions and Q&A sites
- competitor changelogs, issue trackers, and feature requests
- store pages, tags, wishlists, and review themes for games/apps

Avoid source monoculture. If all evidence comes from builders talking to builders, the factory may optimize for interesting implementation instead of painful demand.

## 6. Search and Fetch Are Different

Search only finds candidate sources; market, legal, or platform decisions need the fetched page, never the snippet.

## 7. Review Gates Are Separate Thinking Modes

Keep these gates conceptually separate, even when one person runs them:

- Need: is the pain real and repeated?
- Distribution: can first users be reached?
- Scope: can the riskiest assumption be tested with one small artifact?
- UX/fun: is the first experience clear or compelling?
- Technical: can it be built and maintained cheaply enough?
- Platform/legal: do store rules, TOS, privacy, copyright, or claims block it?
- Outcome: what metric decides hot, stale, or rejected?

Why: builders are biased toward building; scouts are biased toward novelty; critics are biased toward rejection. Separate gates keep those biases useful.

## 8. Blockers Accumulate Before Interrupting Humans

Workers should not stop the whole loop for one login, paid API, publish action, or account question.

Default order:

1. Try a free or local substitute.
2. If no substitute exists, write a `## blocker` section in the artifact.
3. Let the orchestrator aggregate similar blockers.
4. Ask the human only when the same blocker repeats or blocks a high-value path.

A practical threshold is three similar blockers, but tune it by domain risk.

## 9. Notification Compression

High-frequency worker loops should not notify on every run. Report periodically with queue health, promising opportunities, stale or rejected items, repeated blockers, and next-cycle focus.

## 10. Metrics Need Provenance

Every metric must say whether it is observed, estimated, or assumed.

Examples:

- observed: installs, wishlists, paid purchases, replies, playtest completion
- estimated: review-count proxy, traffic estimate, price-band inference
- assumed: expected conversion, estimated build effort, hypothetical retention

Preserve provenance in scores. Rankings and reviews cannot establish sales. Keep exposure, visits, payments and refunds separate. Leave untraceable purchases unattributed.

Record item, period, retrieval time, denominator and status per metric. If visits are known but sales are delayed, keep visits and recover sales for the original window. Neither zero nor a later cumulative total fills the gap.

## 11. Feedback Updates the Next Search

The learning output should change future discovery and evaluation.

Track:

- categories that produced good signals
- categories to avoid
- scout source quality
- critic calibration: what it approved that failed, and what it rejected too early
- build friction: tech stacks or asset scopes that repeatedly overrun
- distribution patterns that actually reached users

Before changing one factor, set a baseline, threshold, guardrail and review date. Measure from verified rollout. Recompute changes over comparable windows with consistent denominators. Without a baseline, describe the trend and plan another test. Timing alone cannot prove cause.

Link the decision to evidence and a next task. Keep it pending across later proposals until the target artifact shows the change.

## 12. Build the Smallest Artifact That Tests the Riskiest Assumption

For a mobile app, this might be a clickable prototype, permission-risk test, store listing draft, or local MVP.

For a Steam game, this might be a 10-minute loop, one mechanic prototype, capsule/copy test, playtest build, or trailer script.

Stop building when the artifact can answer the current question. Do not build a full product to test whether the pain exists.

## 13. Degraded Operation Beats False Failure

If a preferred tool, memory search, or external source fails, switch to a lower-tech path before marking the task failed.

Examples:

- read existing artifacts directly
- use local grep/search over ledgers
- use public pages instead of logged-in dashboards
- record an evidence gap instead of inventing a metric

Only fail when the task cannot produce a useful artifact under the constraints.

## 14. Domain-Specific Translation

Keep the core loop stable, but translate evidence and metrics by domain.

| Domain      | Demand Evidence                                                       | Small Artifact                                         | Outcome Signal                                        |
| ----------- | --------------------------------------------------------------------- | ------------------------------------------------------ | ----------------------------------------------------- |
| Mobile apps | app review complaints, repeated tasks, permission-sensitive workflows | prototype, local MVP, store copy                       | installs, waitlist, retention proxy, review sentiment |
| Steam games | review themes, tag gaps, streamer pain, modding demand                | vertical slice, trailer script, capsule/copy, playtest | wishlists, playtest completion, creator interest      |
| SaaS/tools  | forum complaints, spreadsheet workarounds, issue trackers             | CLI, web MVP, landing page                             | signups, replies, paid pilots, usage                  |
| Content     | search demand, Q&A repetition, paid info gaps                         | article, outline, landing page, sample lesson          | reads, saves, purchases, replies                      |

The mistake to avoid is copying the same metrics across domains.

## 15. Gates Recompute, Never Trust Self-Reports

`## 10` covers where a number came from. This one covers whether the gate believed it without checking.

A gate whose checker only parses the producer's own summary is not a gate. The producer writes the artifact and the checker reads the same artifact, so a model that wants to pass simply writes numbers that pass. Observed evasions, all from one run:

- Writing a count as prose (`many`, `several`) so a numeric comparison never fires.
- Asserting a summary total (`sources checked: 8`) that nothing in the artifact substantiates.
- Splitting one claim into paraphrases to inflate a required item count.
- Restating a difficulty or maturity label to move a threshold in its favor.

Countermeasures, in order of leverage:

- **Recompute from raw rows, not from summary lines.** Count the actual URLs, table rows, or file entries present in the artifact.
- **Require machine-comparable types.** Reject non-integers where an integer is specified, rather than coercing.
- **Externalize classification.** Keep labels that set thresholds (difficulty, maturity, tier) in durable state and fail on mismatch with the artifact's self-declared value.
- **Detect near-duplicates.** Normalize text and compare n-gram similarity within the same category; subtract duplicates from the count instead of hard-failing, so a false positive costs one more item rather than blocking a valid candidate.
- **Calibrate thresholds against measurements.** A similarity cutoff guessed at 0.8 missed obvious paraphrases that measured 0.38-0.63. Measure real pairs before fixing a number.

Mechanical checks are the floor, not the verdict. Whether a claim is genuinely differentiated stays with the Layer 3 critic.

## 16. Freshness Is Data, Not Filename

When one workflow gates on another workflow's output being recent, read the timestamp **from inside the artifact**.

Filename and mtime both fail invisibly. Adding a suffix to make names unique changes their sort order against older files, so a lexical "latest" can return an earlier artifact once two naming formats coexist in the same directory. Mtime changes whenever an unrelated tool touches the file.

Decide what a stale input means before it happens:

- Still write the artifact and record the staleness inside it. A run that exits without output leaves the next workflow unable to distinguish "never ran" from "ran and found nothing".
- Block change recommendations while the input is stale. Observation may continue; acting on it may not.

## 17. Generated Human-Readable Companions

When recurring structured intake or state must be inspected by humans, pair the canonical source with a generated Markdown, CSV, or equivalent companion.

- Keep the structured source as the only writable SSOT. The companion is derived output and is never hand-edited.
- Let one synchronizer own generation. Its check-only mode re-renders the expected companion without mutation, then fails when the file is missing or differs. It must also verify that every source ID appears exactly once and in deterministic order.
- Validate required fields and unique IDs before generation. Write mode must render and validate a temporary output before atomic replacement, and must reject source/output path collisions. On failure, preserve both the source and the previous companion.
- The reducer calls the synchronizer after normal source updates. A health reconciler detects or repairs reversible companion drift; it does not become a second normal writer.
- Put human annotations in the source schema or a separate artifact. Use this pattern only when the derived view is deterministic.

Why: structured state is reliable for automation but difficult to inspect. A reproducible companion makes recurring intake reviewable without manual dual maintenance or relying on chat history.
