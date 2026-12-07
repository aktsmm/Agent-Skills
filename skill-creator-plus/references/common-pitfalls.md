# Common Pitfalls

These issues often cause silent failures or poor skill routing.

## Discovery and Triggering

### Weak Description

A description that says what the skill is but not when to trigger it. Bad/good examples: [skill-review-checklist.md](skill-review-checklist.md#issue-2-vague-description).

### Missing User Phrases

Add phrases users actually say: file names, verbs, and common shorthand.

- `SKILL.md`
- `create skill`
- `review skill`
- domain-specific phrases

### Method-First Names

Skill names that foreground an implementation detail (tool, input format, intermediate artifact) make slash commands harder to find and reuse. Lead with the user-visible task or outcome; keep techniques in `description` and `## When to Use`.

Example: name a security review skill after the outcome (e.g. `review-code-security`), not the technique — mention AST, structure maps, call graphs, Source/Sink in description only.

## YAML and Frontmatter

### Unquoted Colons

Descriptions containing colons can break YAML if left unquoted.

```yaml
description: "Use when: reviewing skills"
```

### Name Mismatch

`name` must match the folder name exactly. A mismatch breaks discovery.

### Boilerplate Optional Fields

Do not add `argument-hint`, `user-invocable`, or `disable-model-invocation` unless they change behavior.

Invocation fields on a skill:

- `disable-model-invocation: true` makes it slash/manual-only (the model never loads it on its own). `user-invocable: false` makes it model-only background knowledge hidden from the `/` menu. Choose one deliberately; both default to normal behavior and may be omitted.
- `argument-hint` is the input hint shown when the skill is typed as `/name`. A manual-only skill is chosen by reading that hint, so give it a concrete one (inputs, optional flags); a model-triggered skill benefits less.

Keep local validators aligned with the current Agent Skills fields. Validate
field types, UTF-8 input, and folder/name equality. Require author metadata only
for locally authored license profiles; imported third-party skills can have a
different metadata contract.

### Host-Specific Frontmatter

Use `context: fork` to request a dedicated subagent on supporting hosts; no extra skill-side setup is needed. Do not add routine or "first-run" execution probes: a new session does not establish an unverified environment. If fork fails, troubleshoot host support and VS Code's `github.copilot.chat.skillTool.enabled` ([host prerequisite](https://code.visualstudio.com/docs/agent-customization/agent-skills#_run-a-skill-in-a-forked-context)). Do not silently switch to inline when isolation is required; report the limitation. YAML validity alone does not prove runtime isolation.

Validate each file type against its intended harness, not a global frontmatter ban. `argument-hint` is valid in `SKILL.md` even though Copilot custom agents do not support it. Absence from a summary table alone is not evidence that a field is unsupported; see the [skill format](https://code.visualstudio.com/docs/agent-customization/agent-skills#_skillmd-file-format).

### Accidental Prompt Tool Restrictions

In VS Code prompt files (Local harness only; Agent Host does not load them), `tools:` is not harmless metadata. It overrides the default agent's enabled tools for that prompt run and can appear in the tools picker as a current-session-only configuration.

Use `tools:` in `*.prompt.md` only when the prompt must deliberately narrow capabilities. If the prompt should inherit the user's normal Agent tools, omit `tools:` entirely.

Prefer custom agents for stable role/tool boundaries. Use prompt-level `tools:` only for narrow slash commands where losing unrelated built-in, extension, or MCP tools is intentional.

## Structure Problems

### Monolithic SKILL.md

See [skill-review-checklist.md](skill-review-checklist.md#issue-1-skillmd-too-long).

### Wrong Primitive

If the content spends most of its space describing prompts, instructions, agents, or hooks, you may be designing the wrong asset.

→ Re-check [customization-primitives.md](customization-primitives.md)

### Deep or Brittle Links

Use relative links and keep referenced files shallow and predictable.

Good:

```markdown
<!-- From inside references/ -->

[Creation process](creation-process.md)

<!-- From SKILL.md -->

[Creation process](references/creation-process.md)
```

These are fenced code examples, not links from this page. Link validation should ignore fenced code blocks.

Avoid absolute paths or workspace-specific locations.

### Brittle Evaluation Assets

Eval files, graders, or review prompts can silently rot when they depend on one recorded session.

Avoid:

- temporary workspace paths
- machine-specific absolute paths
- long exact-string output assertions that encode one specific run

Prefer:

- headings or schema checks
- tool-usage checks
- stable identifiers such as file basenames or declared section names

### Dirty Skill Packages

Tests can leave `__pycache__`, `.pyc`, `.pyo`, `.DS_Store`, or `Thumbs.db` inside
a skill folder. Exclude them in the packager itself and inspect archive entries;
manual pre-package cleanup is not a reliable distribution contract.

### Drifted Script Names

A scaffolded helper (`scripts/helper.py`) is often documented later under a different name such as `scripts/validate_*.py`. The SKILL.md command then points to a file that does not exist while bundled tests still pass. Rename the file and its test import, or fix the docs, and check every mentioned path and flag against the bundled scripts.

### Formatter-Broken Nesting

Prettier un-nests bullets and code blocks indented 2 spaces under a numbered list item, splitting one numbered workflow into separate lists on save. Indent content under numbered items by 3 spaces.

### Protected Office Assets

A bundled `.pptx` / `.docx` / `.xlsx` template installed into a synced folder (OneDrive) can be encrypted in place by organization information protection. It then starts with the OLE header `D0 CF 11 E0`, python-pptx and similar libraries raise a generic "package not found", and the packaged copy in the skill repo is still fine. Ship such assets under a neutral extension (for example `template.pptx.dat`, same ZIP bytes, marked binary in `.gitattributes`), and make the loader check the OLE header before writing any output so it stops with a clear message instead of leaving partial files. Never strip or bypass the protection.

## Review Smells

- The description cannot be understood without reading the whole body.
- The skill includes README-like marketing content.
- The workflow has no validation step.
- The skill cannot explain why it is a skill instead of a prompt or agent.
- Example triggers are missing from both description and `## When to Use`.
- Eval assets only pass for one captured session and break after simple renames.
