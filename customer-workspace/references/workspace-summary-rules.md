# Workspace Summary Rules

> This file describes reusable rules for customer workspace summaries and handoff notes.
> Overview is in [SKILL.md](../SKILL.md).

## When to Use

- Creating a new customer workspace and leaving a starting summary
- Preparing a handoff note for another person
- Writing a workspace summary that should work as a navigation entry point

## Required Sections

- **Related File Paths**: a `関連ファイルパス` section of workspace-relative paths, each with a one-line role. Point to the actual file backing each task, meeting, or report, not generic labels like `日報` or `タスク`.
- **Source of Truth**: mark the latest authoritative file as `正本` or `確認先`; don't make readers infer which is current.
- **Workstream Portfolio**: with multiple confirmed workstreams, link `workstreams/README.md`. Each workstream README owns its status, owner, actions, and timeline; the summary is an index and priority view, not a second status ledger. Keep unconfirmed ideas in `workstreams/_candidates.md`.
- **Bring-Along vs Reference-Only**: separate files to carry into a new workspace from reference-only files when preparing a portable package.
- **Material-heavy workspaces**: follow [Customer Material Lifecycle](material-lifecycle.md); while the material set grows, link the ledger README or index rather than a deep file path.

Keep the summary short and use linked source files as the drill-down path.

```markdown
## 関連ファイルパス

- workspace-summary.md
  - 起点メモ。最初に読むファイル
- \_customer/profile.md
  - 顧客の基本情報。正本
- meeting-notes/2026-05-20_regular.md
  - 直近会議の要点と宿題
- next-actions/README.md
  - 未完了アクションの確認先
```
