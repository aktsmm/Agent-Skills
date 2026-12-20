# Design Principles

Rationale for agent-workflow design. Textbook definitions (SRP, DRY, KISS, idempotency, etc.) are assumed knowledge; each section keeps only the agent-workflow-specific rule and non-obvious gotchas. Review questions live in [review-checklist.md](review-checklist.md).

## Tier 1: Core Principles (Essential)

### 1. SSOT (Single Source of Truth)

Centralize context, configuration, and state; agents must not each keep their own copy of shared settings.

**Multi-Agent Propagation Rule:** In Orchestrator-Workers patterns, a rule written only in the central document (e.g., `AGENTS.md`) is often ignored by workers. Reference or include it in each worker `.agent.md` (output paths in particular). When adding a shared rule, update the central doc + each `.agent.md` + scripts + instructions together.

### 2. SRP (Single Responsibility Principle)

1 agent = 1 responsibility. Split an agent that handles "search + analysis + reporting" by role.

### 3. Simplicity First

Try a single prompt or agent first; add agents only when evaluation shows the simpler setup falls short (Anthropic, Building Effective Agents).

### 4. Fail Fast

Stop at the first failed check. Before an irreversible step, verify follow-up moves and cleanup separately: a single-file selector may limit only the main action. Even one fuzzy match needs proof of identity and authorization.

**Contract Binding Liveness:**

Paths, schema fields, CLI flags, IDs, and state keys referenced by policies, orchestrators, validators, and tests are executable contracts. A rename or deletion is incomplete until every live binding is updated.

- Before deleting or renaming an artifact, search policy/config, runtime code, tests, and generated-current-state definitions for references.
- Add a deterministic liveness check at the workflow entry or CI boundary; tests alone are insufficient if operators may not run them before production.
- Compare canonical path spelling against the source of truth. Git path case remains significant even on case-insensitive filesystems and can turn history/readback into a silent `not found`.
- Structural faults such as unmapped inputs, missing artifacts, and case mismatches must fail before freshness or scheduling filters. Ordinary pending work must remain allowed.

### 5. Feedback Loop

Evaluate each step against environment ground truth (tool results, tests) and re-execute if needed; avoid one-way flows. Define pass criteria and failure handling per step (Gate/Checkpoint) and do not proceed until they are met.

---

## Tier 2: Quality Principles (Recommended)

- **Transparency**: show the plan and step progress (e.g., a todo list: VS Code `todos`, Claude Code `TodoWrite`).
- **DRY**: share common processing as templates or skills rather than copy-pasting prompts into each agent ([SSOT Implementation Patterns](#ssot-implementation-patterns)).
- **ISP**: pass each agent only task-relevant information ([context-engineering.md](context-engineering.md)).
- **Reasoning before conclusions**: structure prompts so the agent analyzes and compares options before deciding, making decisions auditable.

### Idempotency

Retries must not duplicate side effects: check current state first and use unique IDs.

**Queue Hygiene for Issue/PR Automation:**

For workflows that create or resume work through Issues, labels, and PRs, retry safety depends on treating those queue artifacts as workflow state.

- Before creating new work, check whether an equivalent Issue or PR is already open.
- If a blocker label such as `needs-human-review` can become stale, only auto-clear it under explicit safe conditions, for example when no open PR remains and the rerun was manual or triggered by a fresh failure.
- If the latest evaluation says there is no actionable work, auto-close stale request Issues so the queue does not look blocked forever.

### Observability

Record key decisions (Issue comments, files, a `Time | Decision | Rationale` log) and report progress on long tasks.

**Idle State Visibility:**

If `0 new items` is a valid and healthy result, surface that state separately from `latest published artifact date`.
Otherwise, users may misread a normal no-op run as a stale deployment or failed automation.

**Elapsed Time Tracking:** For multi-step workflows, record `startedAt` / `completedAt` / `elapsedMinutes` in a status file (e.g., `manifest/status.json`) to detect regressions and bottlenecks across runs.

## Intermediate Representation (IR) Architecture

→ **[workflow-patterns/ir-architecture.md](workflow-patterns/ir-architecture.md)** (SSOT). Core principle: **Same IR → Same Output**; no creativity in the transformation phase.

## Scale Principles

- **Human-in-the-loop**: confirm before high-risk or irreversible operations (production deploy, mass deletion, external send).
- **Graceful degradation**: fallbacks or skippable steps so a partial failure does not stop everything; report what was skipped.
- **Loose coupling**: standardize agent inputs/outputs so each agent can be changed and tested independently.

## ACI Design (Agent-Computer Interface)

- Tools have distinct, non-overlapping purposes; overlapping tools make the model (and user) unsure which to use.
- Design to prevent mistakes (poka-yoke): require absolute paths, avoid formats that need accurate counting (line numbers in diffs) or heavy escaping (code inside JSON strings).
- Return summaries, not raw data; make error messages actionable.
- Match output structure to where users read it (cards/fields for chat embeds instead of dense text), and check the output in the final reading surface or a faithful dry-run payload.

---

## File Organization Principles

- Once `.github/instructions/` becomes hard to scan, group files into domain folders (e.g., `azure/`, `git/`, `code/`) and keep at most one cross-cutting file. Confirm the host actually discovers subfolders (Chat Diagnostics) before moving files.
- File names are lowercase kebab-case, descriptive, and carry the type suffix: `.instructions.md`, `.prompt.md`, `.agent.md`, `SKILL.md`. Avoid generic names such as `notes.md`, `conventions.md`, `agent1.agent.md`, `test.prompt.md`.
- Agent and prompt names are role- or action-oriented (`code-reviewer.agent.md`, `summarize-pr.prompt.md`).
- Prompt files are not loaded by Agent Host sessions; prefer skills for new reusable slash-invoked workflows (see [customization-decision.md](customization-decision.md)).

---

## References

- [Building Effective Agents - Anthropic](https://www.anthropic.com/engineering/building-effective-agents)
- [Writing tools for AI agents - Anthropic](https://www.anthropic.com/engineering/writing-tools-for-agents)

---

## SSOT Implementation Patterns

### SSOT Reference Pattern

When referencing shared definitions across multiple files, use this standard format, replacing `<file>` with a relative Markdown link to the SSOT file:

```markdown
> **SSOT**: See <file> section "Section Name" for details
```

The referenced heading MUST exist in the target file, and the target MUST hold the definition itself. A pointer to a section that only forwards elsewhere leaves the rule undefined while every checker still reports the link as valid.

Anti-pattern: the same logic (e.g., holiday check, validation rules) duplicated in 3+ files drifts over time. Define it once and reference it, e.g. a step that says `> **SSOT**: See copilot-instructions.md section "Holiday Rules"` and then only applies the rule.

### View vs Master Separation

For task/project workflows, keep display views (dashboard: today's top 3, links only) separate from data masters (`active.md`: full specs, SSOT) and archives (`completed.md`). Putting task tables in both View and Master creates dual maintenance.

### Activity Log Collection Strategy

When collecting activity logs from integrated tools (M365, Slack, etc.), use several query types (own posts, mentions, shared/edited files); a single query type leaves detection gaps.