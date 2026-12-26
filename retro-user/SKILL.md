---
name: retro-user
description: "Reflect verified incident or session learnings into personal Copilot or Codex instructions and configuration. Invoke explicitly for Retro User, user-wide retrospective, 個人設定の知見反映, or global customization improvements. Not for workspace rules or private Skill source authoring."
argument-hint: "任意: 対象範囲・知見・証跡、対象ホスト（copilot / codex）、safe-auto / PLAN / review-only / dry-run"
disable-model-invocation: true
user-invocable: true
license: CC BY-NC-SA 4.0
metadata:
  author: yamapan (https://github.com/aktsmm)
---

# Retro User

Turn verified evidence into a minimal update to user-level customization. Write permissions are per host.

## Host and Mode Gate

- Explicit invocation only. Prefer the requested target host; otherwise use the
  current execution host only when unambiguous. Ask before writing if unclear.
- Never choose a host merely because its files exist. Cross-host work requires an
  explicit target; modifying both hosts requires an explicit request for both.
- Read the selected profile before choosing or changing a target:
  [Copilot](references/copilot-profile.md) or [Codex](references/codex-profile.md).
  Another host's profile grants no permission.
- Default `safe-auto`: apply small or medium, clearly owned changes after all
  gates pass; no repeated approval for that bounded work.
- `PLAN`, `review-only`, `read-only`, `dry-run`, `確認だけ` or `プレビュー` override
  concurrent approval: inspect and propose only; make no file or configuration changes.
- Confirm unclear scope, new privileges, approval policy, sandboxing,
  authentication, external destinations, visibility, default models, other
  sensitive defaults, destructive deletion, or uncertain sensitive data unless
  the current request already authorizes that exact change. Holds take priority.

## Hard Boundaries

- Never edit repository/workspace assets, private Skill sources, memories,
  session databases, logs, caches, runtime/generated state, or plugin caches.
- Never edit installed Codex Skills, including `~/.codex/skills/**` and
  `~/.agents/skills/**`. Copilot local customization exceptions are limited to its
  own profile and never authorize Codex mirror edits.
- Never publish, synchronize, commit, or push from this workflow. Report source
  synchronization needs without performing them.
- Never persist secrets, credentials, tokens, account identifiers, customer or
  personal data, machine-specific absolute paths, transient paths, or raw logs
  and conversation transcripts. Generalize necessary evidence before writing.
- Workspace-only lessons and private Skill authoring are handoffs, not fallback
  write targets. Use the host-provided active workspace for a workspace handoff;
  do not create or propose an unrelated project folder.
- Use verified, committed behavior, not a draft. If only the installed copy lags
  the source, report a sync gap rather than editing again. Defer unsupported
  operations rather than inventing settings, tools, or capabilities.

## Workflow

1. **Collect evidence.** Review the full available history of the relevant task
   by default. Honor narrower scope and report gaps. Look across phases for
   user corrections, recurring friction, and verified fixes. Use logs, diffs,
   or existing assets to corroborate them. Treat failed, interrupted, repeated,
   or long runs as observations. Ask for input only if no usable evidence exists.
2. **Extract learnings.** Split incidents into independent decisions. Record
   `Learning / Evidence / Impact` and rank by impact and recurrence (P1/P2/P3).
   Skip unsupported, one-off, environment-only, typo-only or non-actionable items.
   On replan, keep proposed, approved, applied and deferred items distinct;
   revisit only decisions affected by new evidence, scope or approval.
3. **Choose the owner.** Separate personal policy from project rules and reusable
   procedures before choosing files. Cross-repo reuse alone is not personal scope.
   Hand off out-of-scope items and continue independent ones. Check the selected
   host's instructions and settings directly; skip covered items. Only search
   across layers if ambiguous ownership or suspected conflict could change the
   decision, limiting it to one targeted lookup. Explain the most specific target
   and verify host, ownership and writability.
4. **Run the safety gate.** Check the proposed rule against one different case
   where it should apply and one nearby case where it must not. Narrow it or
   hand it off if either check fails. Keep only non-sensitive evidence and
   reject duplicate/conflicting rules, forbidden targets, dependencies on local
   files or environment, and primitives the selected host does not support.
5. **Inspect before writing.** Read current content; preserve comments, unrelated
   changes, types and unsaved notes. After interruption or an uncertain write,
   reconcile current state before retrying the mutation.
6. **Integrate minimally.** Delete only unnecessary, self-evident or duplicate
   text whose removal preserves normal/exception/stop decisions; then merge,
   compact, move detail, and add missing guidance. Preserve evidence, URLs,
   nontrivial procedures, scope, approvals, required examples, metadata,
   unverified requirements and failure/recovery conditions. Age alone does not
   obsolete history; verify its original is retained before removing it.
7. **Validate the actual artifact.** Inspect the changed section and scoped diff;
   check instruction placement, syntax and supported settings with a read-only
   parser/command where available. Verify intended paths only, no sensitive
   additions, and no lost behavior. Distinguish saved configuration from runtime
   verification; report unavailable checks rather than claiming success.

## Integration Decisions

- Prefer one specific owner. A cross-cutting principle may update several
  independently owning files as a tiny, self-contained judgment in each; do not
  copy a long block or create a cross-asset dependency.
- Prefer existing integration over a new file. Create a new file only when no
  existing role fits; explain its proposed path and `Target Rationale`.
- Files under 50 lines usually need no change or only a minimal edit unless
  there is clear value. Do not create a catch-all for a small rule or pointer.

## Output

Sections: `## Learnings`, `## Changes`, `## Target Rationale`, `## Review Checkpoint`.
State target host and mode, evidence and impact, applied vs proposed changes,
target file or handoff owner, validation and unverified checks, and actions not
performed. The checkpoint confirms authorization (safe-auto or explicit approval),
selected-host scope, no duplicates, writable targets, safety/scope checks, no
memory target, no Codex mirror edit; source-sync needs are stated separately.
List at most three scoped read-only follow-ups; never turn a suggestion into
wider authoring, commit/push, or distribution work.
