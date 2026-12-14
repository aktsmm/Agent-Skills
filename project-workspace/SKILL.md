---
name: project-workspace
description: "Set up dedicated project workspaces and coordinate meeting notes, actions, and workstreams for ongoing customer accounts and internal projects or V-Teams (formerly named customer-workspace). Use for プロジェクトワークスペース, 顧客ワークスペースの作成, customer workspace, 顧客案件・社内 PJ の棚卸し・引き継ぎ, 議事録と宿題・案件台帳の一括反映, 会議前の準備メモ, or record maintenance without a matching workspace-local workflow. Not for general questions, single-topic PoC/validation workspaces, or single updates already covered by a local workflow."
argument-hint: "顧客名または社内 PJ / V-Team 名と作成先、または既存ワークスペースで行う作業（議事録・案件整理・引き継ぎ）"
user-invocable: true
license: CC BY-NC-SA 4.0
metadata:
  author: yamapan (https://github.com/aktsmm)
---

# Project Workspace

For routine intake, minutes, questions, or single-workstream updates, follow the workspace's established workflow when one applies; do not process the same input twice. Use this procedure for setup, cross-record coordination, and handoffs, or to maintain records when no local workflow covers the request.

## Workspace Type

Decide the type before writing; ask if the request does not say.

| Type | Use when | Difference |
| ---- | -------- | ---------- |
| Customer | A customer account or customer-facing engagement | Apply the sharing boundary: keep internal notes, local paths, and commercial terms out of customer-shareable content. |
| Internal PJ / V-Team | An internal project, V-Team, or community with no customer recipient | No customer-sharing restriction; the sharing boundary is the team. `_customer/profile.md` holds the project or team context, and `-CustomerName` takes the project name (the scripts keep their `Customer` names for compatibility). |

Rules below say "customer" for the customer type; for an internal type, read them as the project or team and skip customer-sharing constraints.

## Choose a Mode First

Resolve the customer workspace from the request or active workspace; if ambiguous, confirm the target before writing. Generic workspace files alone do not identify a customer workspace.
Protect existing managed assets such as `.github/copilot-instructions.md`, `.github/skills/`, legacy prompt files, `workspace-summary.md`, `_customer/profile.md`, `_inbox/`, and `workstreams/`.
An aggregate operations workspace may contain a lightweight `Customers/{id}/` profile, task list, inbox, and meetings. Do not initialize a full customer workspace over those records; ask for a separate target if dedicated customer management is needed.

| Mode             | Use when                                      | First action                                                           |
| ---------------- | --------------------------------------------- | ---------------------------------------------------------------------- |
| Setup            | New setup requested, target clear, and no managed structure exists | Create the scaffold and capture routing facts.              |
| Operate          | A managed workspace receives new information  | Update the canonical record for the input.                             |
| Review / Handoff | Status, ownership, or continuity is requested | Read current indexes first and report sources, owner, and next action. |

- Do not rerun the initializer or use `-Force` in an existing workspace unless overwriting generated assets is explicitly requested.
- Existing records are authoritative. Add only explicitly requested missing assets; never replace live notes, tasks, or workstream records with templates.
- When a parent folder hosts an umbrella workspace alongside sibling project workspaces: require positive project ownership before auto-saving (format markers identify format, not destination, and editor-context updates must verify the open file resolves inside the owning workspace); compress and remove any retired unpacked `.github/` or `AGENTS.md` under `_archive/` so nested instruction discovery does not load stale rules; preserve `/**/` before nested script paths when scoping `applyTo` globs; and before deleting a local `.github/skills/<name>` copy as redundant, verify an equivalent skill exists in user/global skill directories and no project-only validator or asset is lost.

---

## Setup a New Workspace

```powershell
# Basic
.\scripts\Initialize-CustomerWorkspace.ps1 -CustomerName "Contoso Inc"

# Full options
.\scripts\Initialize-CustomerWorkspace.ps1 `
  -CustomerName "Contoso Inc" `
  -ContractType "Ongoing support" `
  -ContractPeriod "2025/04 - 2028/03" `
  -KeyContacts "John Doe (Infra Lead)"
```

If PowerShell is unavailable, create the same folders, copy each complete `assets/workspace-skills/<name>/` into `.github/skills/<name>/` including bundled resources, and render `assets/copilot-instructions.md` and the required templates with the supplied routing facts. Do not create prompt files.

Automatic selection does not authorize setup. Run the initializer only for a requested setup with a clear target. It stops by default when managed assets exist; use `-Force` only for an explicitly approved replacement of generated skills and templates. Setup creates four workspace-local operating skills with their resources and routing instructions, and no prompt files.

## Setup Intake

Capture only routing facts: workspace scope, sharing boundary, own-team aliases, key roles, meeting cadence, and primary inputs. Leave detailed technical inventory to later inbox and meeting records.

## Canonical Records

| Need                               | Canonical record                    |
| ---------------------------------- | ----------------------------------- |
| Navigation and handoff             | `README.md`, `workspace-summary.md` |
| Raw updates and open questions     | `_inbox/`, `_questions/`            |
| Customer context                   | `_customer/profile.md`              |
| Meetings and follow-up             | `meeting-notes/`, `next-actions/`   |
| Ongoing scope and detailed history | `workstreams/`, `pj_{topic}/`       |
| Deliverables and reusable learning | `research-reports/`, `_knowledge/`  |

`Initialize-CustomerWorkspace.ps1` creates the managed scaffold and its templates. Create workstream folders, meeting notes, next actions, project threads, and material folders only when the operating workflow requires them.
Leave cross-customer activity reports and global task indexes in the owning operations workspace; link to them when needed instead of copying them into a customer record.

## Research Reports and Knowledge Ledger

Use `research-reports/` for generated Markdown deliverables; keep the workspace root for entry files and controls. Use `_knowledge/` only for compact, reusable learnings when the user explicitly requests extraction or generalization. Apply [Knowledge Ledger Rules](references/knowledge-ledger-rules.md) before writing either.

## Optional Material Folders

Separate immutable originals, internal edits and shareable copies; use `_received/`, `_working/` and `_provided/` unless the user specifies another destination. Import accessible originals before relying on summaries. Renaming is not anonymization; restricted source content must stay out of recipient files, including hidden slides and notes. Apply [Customer Material Lifecycle](references/material-lifecycle.md) before moving or renaming files.

---

## Operate an Existing Workspace

| Input or request                          | Action                                                                                           |
| ----------------------------------------- | ------------------------------------------------------------------------------------------------ |
| Short chat, email, or unstructured update | Preserve it in `_inbox/` and classify it.                                                        |
| Meeting memo or Teams AI record           | Create or update one meeting note and extract questions/actions in the same operation.           |
| Clear update for one confirmed workstream | Update its README with the source link and state change.                                         |
| New, ambiguous, or multi-workstream input | Record it in `workstreams/_candidates.md` and ask for confirmation.                              |
| Time-bounded follow-up                    | Track it in `next-actions/`; use `ongoing/` only when no next-meeting date is known.             |
| Pre-meeting preparation                   | Build one prep memo in the next-actions `research/` folder per [Meeting Prep Rules](references/meeting-prep-rules.md). |
| Status review or handoff                  | Read `workspace-summary.md`, the portfolio, active actions, and open questions before reporting. |

Keep source records authoritative: summaries and workstreams link to meeting notes and inbox entries instead of duplicating them.

## Track Work

- A workstream README owns its current status, owner, actions, and timeline; the portfolio is its index. Create a workstream only after its name and scope are confirmed.
- When a customer follow-up continues an existing question or delivered answer, keep the original exchange visible and append the follow-up chronologically in the owning deliverable or thread. If later evidence resolves an existing `要確認`, append the resolution and evidence to that owning entry instead of creating a parallel source record. For month-bound `_questions` ledgers, append to the current month and reference the original entry instead of rewriting the prior month.
- Put customer-agreed homework, self-initiated proposals, and supplementary research in separate `next-actions/` folders. Task headers link back to their meeting source, while customer-shareable meeting tables exclude local task paths.
- Use only `candidate`, `not-started`, `in-progress`, `blocked`, `done`, or `dropped`. Before assigning `not-started` or `done`, inspect task-linked external work locations; workspace absence does not prove a deliverable is missing. When external progress and artifacts confirm completion, update the canonical action record and indexes in the same operation. Do not copy external artifacts unless the material lifecycle requires it. A `blocked` record names the current owner and its transition condition.
- When the customer record also lives in a linked external case folder, reflect each progress, decision, schedule or answered requirement there in the same turn without being asked, following that folder's own rules (raw item to the month's inbox, answered items checked off in the month's questions, current state and next dates in the summary). Never copy internal figures (hours, contracts, amounts) there, check off only items the customer actually answered, and note unverified provenance. However, if the update was imported from an autonomous collector or external agent that already updated that external workspace as its source of truth, do not reverse-sync it back (prevents write loops and duplicates); preserve source provenance labels and link instead of copying files.
- When work is delegated to another session or tool, record the request (what, sent time, `未受領`) on the owning board. On receipt, import the result per [Customer Material Lifecycle](references/material-lifecycle.md) before summarizing it.
- Create `pj_{topic}/` only when the topic spans multiple meetings and meets the detailed project-thread split conditions.

## Meeting Notes Quality Gate

Before calling meeting notes done (details: [Meeting Minutes Rules](references/meeting-minutes-rules.md) and the bundled convert workflow):

- Mark uncertain names, times, product names, prices, and support boundaries `要確認`; record the transcript range and keep uncorroborated AI follow-ups provisional (no confirmed owners, deadlines, or deliverables).
- Omit credentials and token-bearing image URLs from saved source text. After saving, ask for a Teams meeting/recap/recording URL if absent; record supplied links without asking again, and distinguish link capture from full-content verification.
- Extract open questions and follow-up work into `_questions/{YYYY-MM}.md` and `next-actions/` in the same operation.
- Keep local paths, internal links, internal speculation, and commercial terms out of customer-shareable content; keep one working note (`*_internal.md` only for clearly internal meetings, on request, or when sensitive content cannot be safely separated, not merely for unverified details).
- Where sharing is allowed, highlights contain only confirmed items and use one `双方 (両者で調整)` bucket. Keep requested WorkIQ context source-linked and separate from decisions.

---

## Done Criteria

- Setup: the managed scaffold exists and routing facts are captured.
- Operate: the canonical record, related question/action ledger, and relevant index reflect the input without duplicate source content.
- Review / Handoff: the report identifies authoritative sources, current owner, next action, and unresolved questions.

## Key References

[Inbox](references/inbox-rules.md) · [Meeting Minutes](references/meeting-minutes-rules.md) · [Workspace Summary](references/workspace-summary-rules.md) · [Workstream Portfolio](references/workstream-portfolio-rules.md) · [Knowledge Ledger](references/knowledge-ledger-rules.md) · [Material Lifecycle](references/material-lifecycle.md) · [Meeting Prep](references/meeting-prep-rules.md) · [Project Thread](references/project-threads.md)

## Assets

`assets/` contains scaffold sources, not live customer records; generated workspace skills, instructions, and templates may evolve independently (back-port only when explicitly requested). It holds `_templates/`, four self-contained operating skills in `workspace-skills/`, and `copilot-instructions.md` (routing rules). `scripts/Test-CustomerWorkspaceSetup.ps1` runs isolated scaffold, resource, and existing-record protection checks; `scripts/Test-ReceivedMaterialPlacement.ps1` is a read-only root audit for unclassified received-material candidates.
