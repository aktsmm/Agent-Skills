---
name: "retro-private-skills"
description: "Reflect reusable learnings into a private Agent Skills repository, align affected skills' frontmatter with their workflows, keep the generated skills index README current, and commit/push in safe-auto. Use for private skill retro, private SKILL.md or frontmatter fixes, or explicit skill intake. Not for editing installed skills or live workspace or user-wide assets."
argument-hint: "任意: 対象範囲・知見・証跡、対象スキル、取り込み元（intake 時）、private repo パス、safe-auto / PLAN / review-only / dry-run"
disable-model-invocation: true
user-invocable: true
license: CC BY-NC-SA 4.0
metadata:
  author: yamapan (https://github.com/aktsmm)
---

# retro private skills

Reflect reusable learnings from a session, incident, diff, error, or prompt into the user's **private skill repository**. The default output is a focused change under the private repo's `.github/skills/<skill>/` tree. Do not convert these learnings into personal instructions, prompts, memories, agents, workspace files, or public sync output.

## When to Use

- User says: **private skill retro**, **private skill repo**, **skill repo authoring**, **private skill fix**, **retro private skills**, `/retro-private-skills`
- User provides Learnings / Evidence / Impact and wants them reflected into reusable Skill behavior
- User wants to create or update private repo `SKILL.md` / `references/*`
- A prior attempt wrote to `~/.copilot/instructions`, `copilot-instructions.md`, or local `.copilot` skills, and the user wants the private repo Skill version instead

## Inputs

Use the available session history as evidence. Error logs, diffs, summaries, or terminal history can supplement it. Ask for missing input only when there is no usable evidence for the requested retro.

## Hard Scope Gate

Allowed write targets are limited to:

- `<private-repo>/.github/skills/<skill>/SKILL.md`
- `<private-repo>/.github/skills/<skill>/references/*`
- `<private-repo>/.github/skills/<skill>/scripts/*`
- `<private-repo>/.github/skills/<skill>/assets/*`
- `<private-repo>/.github/skills/README.md`, only by regenerating it with the repo's own generator (see Apply)

Never write to these targets for this workflow unless the user explicitly asks to improve that exact asset:

- user-wide instructions, configuration, and installed Skill mirrors on any host
- workspace `.github/**`, `AGENTS.md`, or repository-specific instructions
- memories, public sync output or remote targets other than the verified private origin authorized by safe-auto

If an instruction, prompt, memory or agent owns a learning, mark that item `scope 不一致` and hand it off. `New Skill Proposal` means a proposed or created `.github/skills/<new-skill>/SKILL.md`, not an instruction file. Keep skills portable: no dependency on workspace files, memory notes, local absolute paths or environment-specific ledgers. Describe out-of-scope work generically; do not name another skill or delegate rules to it.

## Intake Pre-Step (optional)

Intake is a separate, explicit pre-step that brings existing skills into the private repo from a local Copilot skill mirror or from a workspace's `.github/skills/<skill>`. Skip it for a normal retro. When requested, follow [Private Skill Intake Workflow](references/intake-workflow.md); only the mirror pre-step may write under `<private-repo>/copilot-skills/**`, while curated authoring remains under `.github/skills/<skill>/`.

## Private Repo Resolution

Resolve the private repo root in this order:

1. Explicit private repo path from the user
2. `SYNC_PUBLIC_SKILLS_PRIVATE_REPO` from Process/User/Machine environment; if `$env:` is empty, explicitly check `[Environment]::GetEnvironmentVariable(name, 'Process'/'User'/'Machine')` before declaring it unset
3. Parent repo inferred from `SYNC_PUBLIC_SKILLS_SCRIPT`
4. Current workspace only if it contains `.github/skills/` and is clearly the private skill repo

After resolution, verify that `.github/skills/` exists. If not, stop with `private repo 未解決`.

## Mode

- Default: `safe-auto`
- `PLAN`, `review-only`, `read-only`, `dry-run`, `確認だけ`, or `プレビュー`: propose only, even alongside approval. No intake writes, edits, commits or pushes.
- In `safe-auto`, edit directly when scope is clear, the safety gate passes, and the change is small or medium
- Confirm unclear scope, new privileges/destinations/visibility/defaults, destructive deletion or uncertain sensitive data. Otherwise use safe-auto without reapproval; read-only and holds take precedence.
- In `safe-auto`, create a focused local commit and push it in the same run. There is no ahead-count threshold: several PCs share this repo, so a local commit left behind means the next machine starts from a stale tree. Invoking this skill counts as the push approval. To keep a draft local instead, use `review-only` or `dry-run`.
- Git gate: classify dirty/history, preserve unrelated work, and verify only authorized private-skill commits will be pushed. A conflict-free normal merge is allowed after scope inspection and integration validation; conflicts, rebase, force push, or history rewriting require preserving state and stopping. Refresh remote refs immediately before push. Details: [Git Safety Procedure](references/git-safety.md).
- Do not run public, internal, or EMU sync from this skill. If distribution is needed, state in the completion report that a separate distribution sync is needed and leave it to the repository's sync workflow.

## Routing Rules

1. Review the full available history of the relevant task by default, from its earliest context. Honor any narrower scope and state gaps in coverage. Look across phases for user corrections, recurring friction, and verified fixes.
2. Split each incident into independent decisions before choosing files. Record `Learning / Evidence / Impact` and rank by impact and recurrence (P1/P2/P3). On replan, distinguish proposed, approved, applied and deferred items; revisit only decisions affected by new evidence, scope or approval.
3. Keep a workflow only if it remains reusable after removing customer and project specifics. Hand off project rules and personal policies; do not turn them into generic advice.
4. Check the most specific existing owners and implementations, including directly affected skills not named. Read known sources directly. Search across layers once, limited to likely owners, only if unclear ownership or suspected conflict could change the decision. Skip covered items; if only the installed copy lags, report a distribution gap instead of editing.
5. Address all affected skills in the same retro, without unrelated cleanup. If several must enforce the same condition independently, keep one self-contained line in each (e.g. a local approval check). Identical wording is fine; no copied blocks or dependencies on other skills.
6. `scope 不一致` stops only that item. Continue independent work unless overall safety is unresolved. Name the handoff destination and why; confirm it exists or report `確認待ち` and what is missing. Never switch to a forbidden target.

## Edit Rules

- Prefer improving existing text over appending duplicate guidance.
- Authoring rules (refactor order, single-observation rule, compaction): see [Authoring Rules](references/authoring-rules.md#edit-rules).
- Keep `SKILL.md` a lean entry point, not a general tutorial; move detailed procedures, command examples, and examples to `references/*`.
- Do not store secrets, customer data, tenant-specific IDs, local absolute paths, tokens, or `/memories/**` content in the private skill repo.
- If a local absolute path is necessary as an example, replace it with a placeholder such as `<private-repo>`.

## Procedure

### 1. Resolve and Inspect

- Resolve private repo root.
- Verify `.github/skills/` exists.
- Run the Git preflight in [Git Safety Procedure](references/git-safety.md#resolve-and-inspect).
- Split and scope the learnings first, then list candidate skills and read the likely `SKILL.md` files. For large repos or thorough audits, delegate the scoped inventory to a sub-agent.
- If the private repo has its own skill authoring guide, follow its structure and review guidance for new or heavily changed skills.

### 2. Decide Target

For each learning, cover every responsible skill and combine actions as needed (e.g. update the entry and add a reference):

- **Update** an existing workflow when its behavior changes.
- **Add or update a reference** for detail too long for `SKILL.md`.
- **Create** a private skill only for a distinct reusable workflow with no existing owner.
- **Skip** non-actionable items. **Hand off** out-of-scope items without blocking independent changes.

### 3. Apply

- Edit only under `<private-repo>/.github/skills/<skill>/`.
- For each affected skill, even when only bundled files change, check its entry's `description` (what it does, when it applies and where it stops) and `argument-hint` (actual inputs, modes, and optionality) against the resulting workflow. Correct mismatches in the same diff, including a missing hint for a user-invocable skill; leave aligned fields and unrelated skills alone. In review-only or dry-run, propose corrections without edits. Do not change invocation flags just to fix wording.
- Skills index: after skill edits, if the repo ships a README generator with a check mode, run the check; when stale (including drift that predates this run), regenerate with the generator, never by hand, and commit it separately from the skill commit. Details, including new-skill frontmatter and formatter-drift handling: [Authoring Rules](references/authoring-rules.md#apply-details).
- Add `references/` only when detail would bloat `SKILL.md`, and link each new reference from the entry (one Key References row, plus trigger words in `description` / `When to Use` when users can ask for the capability). Never defer that link for entry-size reasons; detail stays in the reference.

### 4. Bloat Check

After editing, delete unnecessary, self-evident or duplicate text before shortening, only if normal/exception/stop decisions stay unchanged; compact remaining detail or move it to `references/`. Preserve evidence, nontrivial procedures, scope, required examples, metadata, approvals, unverified requirements and failure/recovery conditions; age alone does not obsolete history, and unsaved notes stay protected. Measure body characters before and after with the same newline handling; report the diff and why replacement was not enough only on a net increase. Never create a history file per run.

### 5. Validate

Before final response:

- Check changed paths are all under `<private-repo>/.github/skills/`.
- Check no forbidden target was changed.
- Re-run the README generator check; a stale skills index at completion is a failed gate, not a note for the next run.
- Parse YAML frontmatter for every affected skill entry. Check `name` against its folder and invocation flags, `license`, and `metadata.author` against repo conventions. Syntax validation does not replace the workflow fit check in Apply.
- For each affected entry, count the YAML-decoded `description`: require a non-empty string, recommend at most 600 characters, and fail above 1,023 (curated repo policy, not the Agent Skills limit of 1,024). Apply this check even when only bundled files changed.
- Check no obvious secret, customer data, tenant ID, or local absolute path was added. Scan added lines or the staged target content; do not scan unchanged diff context, which can trigger false positives on pre-existing terms.
- Commit/push intended private skill changes in safe-auto only when scope is clear, all changed paths are intended, and remote/scope checks pass. Done means the execution checkout is clean with ahead/behind `0/0`; original unrelated dirty is preserved and reported, not a completion blocker.
- List up to three read-only candidates: dirty -> Retro; pending private commits -> ahead-range review; committed public-safe gap -> separately requested sync. Honor holds/visibility; never expand operations or offer private/internal/denied content for public sync.

## Output

Use the compact report in [Authoring Rules](references/authoring-rules.md#report-template).

Stop reasons: `入力不足` / `private repo 未解決` / `scope 不一致` / `Safety Gate 失敗` / `actionable な知見なし` / `新規 skill 候補` / `review-only`.
