# Context Engineering

Goal: the smallest set of high-signal tokens that gets the outcome. Recall degrades as context grows (context rot), so treat context as a finite resource.

## Techniques

- **Compaction** (at ~70-80% full): keep the system prompt, key decisions, unresolved issues, current goals/constraints, and the few most recent files; drop verbose tool outputs, completed work, and dead ends. Tune the compaction prompt for recall first, then precision.
- **Structured notes**: persist progress outside the window (`NOTES.md` / `state.json` / a host memory tool) for multi-hour tasks that must survive context resets.
- **Just-in-time retrieval**: keep lightweight references (paths, queries, links) and load the matching range only when needed. Pre-load only small, high-relevance, frequently used material (entry instructions, project structure).
- **Split / Compact / Referenceize** when workflow assets grow, in this order: separate responsibilities or heavy examples; rewrite repeated guidance into one rule; move deep recipes and long tables to on-demand files. Trim always-loaded files before adding orchestration.

### Sub-agent isolation

Use it when the work is a deep exploration, parallel analysis, or read-only output likely to return about 100 lines or more (broad searches, long logs, multi-page research).

- Ordinary sub-agent delegation for a one-off investigation; a forked Skill for a repeated high-volume workflow when the host supports it. On unsupported hosts fall back to ordinary delegation; run inline only when isolation is unavailable and source output has been constrained.
- Context isolation separates conversation history. It is not a security boundary for file, network, or tool permissions; configure those separately.
- Return decision, key evidence, and next action (not the explored volume). Persist raw output only when later audit is needed, and return its relative path instead of its contents.

### Narrow checks and serialization

For narrow checks, constrain the target, fields, count, and range before each command or tool call, then filter, limit, or summarize at the source; run these directly instead of delegating.

Project tool results to primitive fields before JSON serialization and check the serialized byte size. Windows PowerShell `Get-Content` strings can retain provider properties such as `PSDrive` and `PSProvider`; nested `ConvertTo-Json` can expand these into a huge object graph. For report text, use `[IO.File]::ReadAllText()` and explicitly selected scalar fields instead of serializing provider objects or increasing `-Depth`.

## Customization Files and Entry Files

For `.instructions.md`, `.prompt.md`, `.agent.md`, and `SKILL.md`: keep the routing surface and decision points in the main file; move recipes, variants, and long examples to references; treat append-only growth as a smell.

For always-loaded entry files such as `.github/copilot-instructions.md`:

- Keep only repo-wide routing and a few global guardrails. Move domain workflows, review rules, upload procedures, and long failure playbooks into dedicated `.github/instructions/**/*.instructions.md`.
- Do not turn the entry file into a Markdown-linked index of rules, skills, or docs; linked references make even a short body act like a heavy context surface.
- Mixing persona, routing, workflow details, and domain prohibitions is context-hoarding. If casual chat behaves normally again after removing or renaming the entry file, the entry file is over-scoped.

### Diagnosis order for unstable workspace behavior

1. Is the always-loaded entry file doing too many jobs?
2. Is the same rule duplicated across entry file, domain instructions, and prompt / agent assets?
3. Has the entry file become a Markdown-linked index that keeps pulling deeper material in?
4. Only then check whether `AGENTS.md` and agent definitions disagree about entry points or role boundaries (over-scoped always-loaded instructions usually cause broader symptoms first).

## Instruction File Optimization

Project instructions can persist. Copilot matches `applyTo` against files it works with; Local can also load by `description`. Omitting `applyTo` does not guarantee on-demand loading. For different tasks on the same path, keep safeguards and a conditional read instruction in the parent; put details in plain Markdown outside automatic loading. Distinguish discovery, included text and explicit reads on the target host. Local loads prompt files only when invoked.

Keep AI-unknowable content (user-specific IDs, paths, env names, team policies, workflow intent and delegation rules); remove what the AI already knows (command syntax, error-handling recipes, step-by-step tutorials, general best-practice checklists).

### Loading Locations (VS Code Copilot)

| Scope     | Path                                                                                                |
| --------- | --------------------------------------------------------------------------------------------------- |
| User      | Agent Host: `~/.copilot/{copilot-instructions.md,instructions,skills,agents}`                       |
| User      | Local harness only: VS Code profile user data `prompts/` folder                                     |
| Workspace | `.github/copilot-instructions.md`, `AGENTS.md`                                                      |
| Workspace | `.github/instructions/**/*.instructions.md`                                                         |
| Workspace | `.github/prompts/*.prompt.md` (Local harness only; Agent Host does not load prompt files)           |
| Workspace | `.github/agents/*.agent.md`                                                                         |

Nested `AGENTS.md` discovery differs: Copilot follows applicable file paths; Codex builds a root-to-working-directory chain; Local requires `chat.useAgentsMdFile` and experimental `chat.useNestedAgentsMdFiles`. Markdown links do not guarantee inclusion (`chat.includeReferencedInstructions` defaults off in Local). Attach or explicitly read required evidence and verify References/tool activity or Agent Debug Logs. See [instruction activation](https://code.visualstudio.com/docs/agents/reference/custom-instructions-reference#_discovery-and-activation).

### Checklist

- [ ] No duplicate content across user and workspace scopes (it wastes context); no conflicting instructions across files; stale IDs, paths, or settings removed
- [ ] All `.prompt.md` (Local harness) and `SKILL.md` files have a `description`
- [ ] Long-lived attached addenda are pruned by lifecycle state: delete only items whose outcome is verified; an implemented-but-unverified item keeps its requirements as proof obligations; keep modal verbs and scope limits exact; point to the previous full text in version control instead of adding a history file; have a different reviewer compare old and new text.
- [ ] A host memory store that lists every file in each session holds only cross-run knowledge. Per-run notes go to that run's report, because the listing grows and is paid on every request.
- [ ] Workspace entry files still read like a short routing layer, not a full operating manual
