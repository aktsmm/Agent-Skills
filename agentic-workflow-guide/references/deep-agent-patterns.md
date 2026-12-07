# Deep Agent Patterns

Research-style agents (recursive collection, evaluator sub-agent, citation-required output) are ordinary orchestrator-workers + evaluator-optimizer compositions; see [workflow-patterns/overview.md](workflow-patterns/overview.md). Only the non-obvious operational rules are kept here.

## Parallel Execution

Research sub-agents can be launched in parallel by placing multiple `runSubagent` (or `#tool:agent`) calls in the same tool-call block when perspectives are independent.

> **Note (Local harness tool names)**: `run_in_terminal` and `semantic_search` cannot be called in parallel. `runSubagent`, `read_file`, `grep_search`, `file_search` can. On Agent Host, issue several `task` calls in one block (or use `mode: background`) and keep a single shell call at a time.

### File Collision Avoidance

Each sub-agent writes only to its **dedicated file** (e.g. `research/YYYY-MM-DD-<slug>-part-N.md`). After all complete, the orchestrator merges: deduplicate overlapping content, renumber citation footnotes, add cross-perspective connections, write the final file, delete the `-part-N.md` files.

### Serialize When

- A later perspective depends on an earlier one
- A shared external API has rate limits (e.g. Brave Search `1 req/s` triggers 429s; each sub-agent handles retries independently)

Parallel sub-agents cannot see each other's results; cross-referencing happens only in the merge step.

## Bounds

Set hard limits before starting: recursion depth (3 levels per entry point), sources per entry point, total sources, time, and reflection cycles. After 3 consecutive failures report to the user instead of continuing. Stop early when each sub-question has 2+ independent sources and new searches add nothing.

## Output Discipline

Facts only (no inference presented as fact), a citation for every non-trivial fact, 2+ independent sources for findings, and an evaluator sub-agent pass (missing information, missing citations, unsubstantiated claims) before finalizing. Record what was not verified under Limitations.
