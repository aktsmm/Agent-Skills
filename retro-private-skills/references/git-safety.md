# Git Safety Procedure

Detailed Git handling for `safe-auto`. The inline gate in `SKILL.md` stays authoritative.

## Mode Rules

- Fetch once and classify dirty/ahead paths in one batched command before editing. If the original checkout is clean and current, edit it directly; isolate only when unrelated dirty or divergence exists (prefer `git worktree add --detach` over a full clone). Verify private remote/allowed commits, integrate behind/divergence before push and revalidate. In `HEAD...refs/remotes/origin/<branch>`, left is ahead/right behind. After interruption, fetch/read back before retrying; never resend reflected commits.
- If Git repeats a `HEAD.lock` / `couldn't set HEAD` rename failure twice, answer `n` and stop retrying. Preserve uncommitted work; inspect HEAD, status, diffs, rebase metadata, and lock ownership. Restore index/worktree only when HEAD is unchanged and the half-applied tree is proven to match the fetched remote, then use a verified merge path that does not detach HEAD. Never `reset --hard`, force push, or delete locks blindly.
- Verify the push would send only local private-skill repo commits. Never run public sync, release, tag, force push, or push to a public repo without explicit user instruction.
- Treat dirty primary changes as authoring/intake material. Commit by owning skill; combine its related small edits and relevant formatting in one commit. Keep unrelated skills/paths separate and untouched.
- Before any `git add` / `git commit` / `git push`, set the working directory to the private repo root explicitly (`Set-Location <private-repo>` or `git -C <private-repo>`). Do not rely on inherited cwd from a previous tool call. After `commit` / `push`, re-confirm `git status --short --branch` to detect cwd mismatches early.
- Before push, fetch and recompute the full ahead/behind range. If behind or divergent, inspect both histories and changed-path ownership; only a conflict-free normal merge in the clean execution checkout is authorized. Revalidate integrated content, including duplicate rules, contradictory MUST/prohibitions and frontmatter uniqueness. On conflicts or uncertain ownership, preserve state and stop; never resolve conflicts, rebase, autostash, force push or rewrite history automatically.
- When delegating edits to sub-agents, forbid git writes in each prompt, record HEAD before and compare after, and stage only after every delegate has finished. A delegate can still commit and sweep up staged files; if so, do not rewrite history: inspect scope and message, validate, and report the mismatch.
- Stage explicit owned pathspecs, inspect the cached scope, and run `git diff --cached --check`; check `git ls-files --eol` on touched files and normalize a mixed-ending file to the repo's eol. Confirm the verified private origin and remote tip after push; report validation not run as `NOT_RUN`, never as a successful gate.

## Resolve and Inspect

- With multiple GitHub accounts, check visibility and permissions via `gh repo view` and Git access via noninteractive fetch. On lookup failure or prompts, verify remote and identity. Scope the authorized account to this process (`GH_TOKEN` for gh, host-specific username for HTTPS Git). Never expose secrets. Restore settings on exit. Stop on ambiguity or denied access.
- Batch the Mode Rules checks once per gate. Never stage unrelated paths.
- Treat an isolated checkout of the verified private remote as the execution repo for path/clean checks. If approved dirty input is copied there, report the original copy as retained, not newly pending work; compare against the confirmed commit before suggesting another intake.
