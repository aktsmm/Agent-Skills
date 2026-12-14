# Harness Adapters

Honor the user's selected host or route. Otherwise choose the strongest authorized route supported by the current runtime; prefer native Rubber Duck only when actually available there.

## Shared Capability Gate

- Check current tool documentation for reviewer controls, readable inputs, and permitted model overrides. A second-opinion request authorizes only the bounded critic, never implementation delegation; if required delegation permission is missing, return a reusable packet without dispatching.
- Resolve model choices from current tool metadata, a live catalog, or the host-specific discovery source below, never remembered IDs or invalid-value probes. Host restrictions on model overrides take precedence over adapter recipes; when selection cannot be controlled, follow the disclosed fallback and required-identity gates in [model lanes](./model-lanes.md).
- Keep the critic read-only and return findings in its response. For a write-capable reviewer, fingerprint the exact artifacts before dispatch and verify them afterward as described below.
- Report the actual route and observed model identity, with unavailable identity marked `unknown`. A current-harness reviewer such as a documented `spawn_agent` or `task` route is `fallback-subagent`, not native Rubber Duck.

## GitHub Copilot CLI

Use native Rubber Duck for ordinary `standard` checkpoints: you keep producing the work and call Rubber Duck at each checkpoint defined in [loop protocol](./loop-protocol.md), then revise and re-consult until it passes. Native Rubber Duck already runs the critic on a different model family, so it fits the loop directly.

Native Rubber Duck does not expose a tier-pinned model selection. Use it for ordinary `standard` checkpoints and report `tier=uncontrolled`; use a read-only fallback route with an explicitly selected model when a quick deterministic-gate audit or a high-risk / `deep` review needs a pinned tier.

Preferred prompts:

```text
/rubber-duck What edge cases, design flaws, or verification gaps are missing?
```

```text
Rubber duck your plan before implementation.
```

### Large Markdown artifacts on Windows

Do not inline a large Markdown body into `copilot -p`, and do not use `--attachment` for `.md`. Send a short native Rubber Duck prompt naming one exact workspace-relative file, run Copilot CLI with `--available-tools=view --allow-tool=view`, and state: review only that file; do not inspect Git, `git diff`, `git status`, or other files. This avoids Windows command-line length limits while preserving the critic's read-only, artifact-scoped boundary; when the review requires supporting material, name each additional exact path instead of enabling broad tools. Reuse the same boundary for revision rounds.

### Working directory and readable paths

The Copilot CLI `view` tool reads only inside the working directory and `--add-dir` paths. Any other file returns permission denied. Repository hooks load from the working directory's repository, and a hook whose launcher is missing in that checkout errors and denies every tool call. When every `view` was denied, the critic reviewed nothing: record the round as BLOCKED (not reviewed), not as FAIL. Re-run from a working directory with no failing hooks, and add `--add-dir` for the reviewed tree.

If native Rubber Duck is unavailable or does not trigger: use a read-only custom critic agent, a separate model session, or the fallback packet from [critic packets](./critic-packets.md), and report a `Route Used` value from [output format](./output-format.md). If it returns findings about unrelated worktree changes despite a scoped packet, treat the consultation as scope-drifted (see Scope Drift Recovery in critic packets). Never present fallback output as built-in Rubber Duck output.

## VS Code Agent Host (Copilot CLI harness)

You (the main conversation) are the **producer** and keep owning the plan, code, and tests. The **critic** is a read-only subagent started with the `task` tool, using a read-only agent type such as `code-review`, on a different model family. Do not delegate the whole task to the subagent — only the review of your current checkpoint.

- Put the packet in a file and name its exact path in the `task` prompt; a read-only agent can read it, and a long inline packet is avoided.
- Pass `model` explicitly when supported and permitted by the current host policy. Otherwise use the allowed fallback and report unverified identity rather than assuming a different-family critic.
- **Model discovery**: read the `Found N models:` line in `%APPDATA%\Code\logs\<timestamp>\agenthost.log` (newest folder), and the `Changing model to:` line for the producer's own model. If `agenthost.log` is absent, resolve available models from the `task` tool's live `model` enum and confirm effective runtime identity from the active session's `events.jsonl` (`session.tool_baseline` / `assistant.message` for the producer; `subagent.completed` `model` and `explicitModelOverride` for the critic). Do not probe with an invalid `model` value: in this harness an unknown model name did not error and the call still ran on a default model (measured 2026-10-18), so it yields no list and no proof that the requested model was used.
- Display names in the log (for example `GPT-6.1 Sol`) are not always the identifier `task` accepts; use the lowercase hyphenated form, and treat an unverified family as unconfirmed rather than assuming it.
- Verify the critic stayed read-only the same way as in the VS Code section below.

## VS Code (Local harness)

Use a separate read-only `runSubagent` critic for the current checkpoint, ideally on a different model family, with the critic route, lane, and `quick` / `standard` / `deep` depth chosen first. Resolve the critic family, then tier ([model lanes](./model-lanes.md)), and pass the exact live picker string explicitly. The subagent only reviews; reconcile and revise in the main conversation.

### Resolving the critic model

`runSubagent` can inherit the producer's model when `model` is omitted. Where supported and permitted, pass the exact live model string, including any vendor suffix; otherwise disclose the permitted fallback instead of claiming different-family review.

Passing `model` selects a model; it does not override the lane policy. Before dispatch, reject and re-resolve any explicitly selected non-preferred family unless the user explicitly requested that family for an experiment.

After dispatch, apply the family/tier verification and single-retry rule in [model lanes](./model-lanes.md). Do not override it in this harness.

Read the current tool's model choices or live picker/catalog. A rejection from an actual supported selection may provide a current list, but never manufacture an invalid call to obtain it. If no authoritative list is available or selection is rejected, follow [model lanes](./model-lanes.md) and disclose the limitation instead of inventing a name. Reuse verified discovery within the session.

Subagent choice is separate from model choice. A read-only exploration subagent cannot write files, so ask that kind of critic to return its findings in its reply rather than to a review file.

### What a subagent still inherits

A `runSubagent` critic does not see the producer's conversation, but it is not a clean room: user- and workspace-level instruction files still apply to it. The visible tell is a critic answering in the language a user instruction file mandates when the packet never asked for it.

### Verify the critic stayed read-only

`read-only` is a packet instruction, not a capability the harness enforces. A write-capable critic subagent will edit files outside the review target and drop scratch files at the workspace root. Fingerprint the artifact set before dispatch and compare after, and include untracked paths: a status listing alone hides mutation of a file that was already modified. Run and complete the post-dispatch fingerprint comparison strictly before any producer revision — never in the same parallel tool batch as producer edits, or your own edits taint the audit diff.

An unexplained delta after dispatch means the round is contaminated. Identify what the critic created or changed, restore only that without clobbering pre-existing edits, and re-run against the original artifact or a write-incapable route before reconciling any finding from that round.

In a workspace shared with other live sessions, a fingerprint delta can come from them. Attribute each delta by name, content and timestamp against the critic's task: an unrelated delta is reported as unattributed and does not invalidate the round, while a delta inside the reviewed artifact set does. A read-only exploration agent can still be given an explicit `model`, which gives a read-only critic on a chosen family.

A write-incapable exploration subagent removes the risk but usually cannot reach documentation or web tools, so a fact-checking lane may still need a write-capable critic. Choose per lane, not per session.

Treat the isolation as conversation isolation only. Anything that must bind the critic belongs in the packet, and anything the producer's own instruction files push toward is a bias the critic may quietly share — which is the blind spot a different model family was chosen to avoid.

## Claude Code

Claude Code can fork a reviewer via `context: fork`, `agent`, `model`, and `effort` frontmatter. If you make a Claude-specific variant, set `model` to a different family than the producer (inheriting the producer's model makes the critic same-family; call it out as a last resort), resolving family then tier first and checking exact names in the target environment.

## Generic Agent Harnesses

Use the same packet with any reviewer that can stay read-only (separate model session at the resolved tier, read-only custom agent, forked subagent without edit/shell permissions, or a manual packet pasted elsewhere). Never report the native route where none exists, claim a model reviewed without verifying it was selected, or let the critic silently change files.

## Route Values

Route values are defined in [output format](./output-format.md). Use that file as the SSOT when reporting `Route Used`.
