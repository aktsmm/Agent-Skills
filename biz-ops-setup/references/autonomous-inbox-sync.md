# Autonomous Collector Handoff and Scheduled Inbox Sync

Pattern for pairing a cloud collector (or scheduled external agent) that writes structured summaries to a synced inbox folder with a local, unattended importer that updates BizOps ledgers safely.

## Folder Contract and Idempotency

Use a shared handoff folder with three state subfolders: `pending/`, `processed/YYYY-MM/`, and `failed/`, plus a specification README and a customer-ID mapping copy.

- **Move only, never delete during import**: the collector adds files to `pending/`; the local importer moves each file to `processed/YYYY-MM/` on success/partial or appends an error reason and moves it to `failed/`. Only a separate retention cleanup job may delete `processed/YYYY-MM/` folders older than the retention window, and only after verifying every file `id` appears in the local import log.
- **Import log idempotency**: track `id | kind | imported_at | result | targets` in a local ledger (e.g., `_datasources/collector-import-log.md`). Skip an `id` only when its logged result is `ok`, `partial`, or `skipped`. Treat `failed` as re-importable if the file is returned to `pending/`.
- **Superseding revisions**: when frontmatter specifies `supersedes: <old_id>`, process the newer file and skip importing the superseded copy even if it remains in `pending/` or `failed/`.
- **Missing schema fields and open-questions queue**: if a required field like `kind` is missing, infer it only when the frontmatter and headings unambiguously match a known type, label the log row as inferred, and append an `open` item to a local questions ledger (e.g., `_datasources/collector-import-questions.md`). Prompt the user for `open` items once at the start of the next interactive chat session, apply answers, and mark them `answered`. Keep unattended runs non-blocking without silently turning guesses into facts.

## Write Boundaries and Conflict Avoidance

- **Order scheduled jobs before daily ops**: run the importer before daily report generation (for example, collector at 05:30 / 17:30, importer at 06:00 / 18:00, daily ops at 06:30) so the importer finishes committing before daily ops creates its worktree or baseline.
- **Protect derived dashboards and live-verified ledgers**: do not edit `DASHBOARD.md` directly from an unattended importer (preserve required headings and avoid baseline collisions with daily ops); route dated alerts to the upcoming-events ledger instead. Do not edit live-verified ledgers (labor, contracts, external workbooks) from collector summaries; record unverified notices in the customer inbox or change log for later verification.
- **Dirty-state guard on shared task files**: before editing `Tasks/active.md`, check `git status --porcelain` on `Tasks/`, `DASHBOARD.md`, and derived HTML views. If dirty (concurrent session or daily ops running), divert task candidates to the monthly pending inbox and log `partial`. After editing `Tasks/active.md`, run integrity checks and regenerate/test derived views in the same run.
- **Prevent reverse-sync loops**: when an imported memo originates from an external customer workspace that the collector already updated as its source of truth, do **not** reverse-sync those lines back to the external folder.
- **Immediate goal-candidate capture**: when an imported `[事実]` item matches a tracked goal axis (e.g., new opportunity/milestone, asset reuse, public talk, certification), append it to the achievements/connect ledger as a `candidate` (untallied, with missing verification items and next 1-on-1 talking point) in the same import turn; skip `[推測]`/`[要確認]`-only items and deduplicate by ID.

## Deterministic Evidence Coupling for Daily Reports

- **Scripted coverage check**: instead of asking an unattended model to guess which collector files cover the target day, run a read-only helper script that parses frontmatter `window` ranges and the import log to emit JSON (`status: ok | partial | not_arrived`, matching `files` including `_partN`, uncovered `gaps`, per-source states, dated activity lines, and `inboxWaiting`). Never fail daily ops if the script errors or returns `not_arrived`; record the state and proceed.
- **Merge and discrepancy rules**: during parallel operation with an existing local collector (e.g., workIQ), keep both sources active. Preserve source labels (`[事実]`/`[推測]`/`[要確認]`) distinct from report estimates, tag provenance per entry, merge clearly identical events with both sources cited, and list discrepancies under the report's verification/data-sources section rather than guessing a winner. Do not treat calendar invites or collector summaries as proof of attendance, hours worked, or goal completion.
- **Parallel comparison without circularity**: compare the two collectors using explicit provenance counts and discrepancies recorded in the daily report (avoid comparing a collector against a report that silently absorbed it without source labels).

## Unattended Execution Prerequisites

- Use an inline prompt that reads workspace instructions/skills rather than a local prompt-file reference when combining runtime parameters with shared procedures; convert locale-formatted placeholders (such as `{{date}}` rendering as `YYYY/M/D`) to ISO `yyyy-MM-dd` before using them in file names or logs.
- For tasks that commit directly to the canonical checkout, explicitly set folder workspace mode and disable overlapping runs; verify the checkout path and branch before writing, and commit only the exact modified pathspecs without pushing.
- IDE workspace-scoped schedulers fire only while that workspace window is open. When missed runs catch up simultaneously on launch, jobs can collide on Git baseline checks; where continuous morning execution matters, open the workspace ahead of the first scheduled job (e.g., via OS task scheduler at logon and 15 minutes before the morning import).
