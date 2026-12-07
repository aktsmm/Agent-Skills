# Prompt and Frontmatter Constraints

Keep prompts minimal and high-signal: objective with Do/Don't, input, output format, 1-3 examples, measurable validation criteria, and an explicit escape hatch ("Not found") so the model does not invent answers.

> **Deprecation**: Prompt files are not loaded by Agent Host sessions (e.g. Copilot) and work only with the Local agent. For new reusable slash workflows, use a skill (skills also appear as slash commands; VS Code offers prompt → skill migration).

## Frontmatter Constraints

Validate frontmatter for the file type and intended harness. These common authoring fields are not an exhaustive cross-client schema; absence from a table is not proof of non-support.

- Review missing required fields and unsupported properties separately. Missing-field-only checks miss real validation failures.
- If repo-local authoring rules disagree with the current platform support matrix, treat that as contract drift and fix the rule before bulk-editing prompts. Verify with the local validator or current product docs.
- The opening `---` must be the very first bytes in the file. Stray characters or BOM-like garbage before it can prevent the prompt from being discovered in the slash prompt picker.
- Always include `description` in prompts: VS Code treats it as optional, but it is what the picker shows.

| File type          | Common fields                                                     | Notes                                                       |
| ------------------ | ----------------------------------------------------------------- | ----------------------------------------------------------- |
| `.prompt.md`       | `agent`, `argument-hint`, `description`, `model`, `name`, `tools` | `author`, `copyright`, `license` etc. are **NOT** supported |
| `.instructions.md` | `name`, `description`, `applyTo` | Check feature-specific fields separately; see activation below |
| `SKILL.md` | `name`, `description`, `argument-hint`, `user-invocable`, `disable-model-invocation`; optional format/host fields: `license`, `metadata`, `compatibility`, `allowed-tools`, `context` | `disable-model-invocation: true` = manual-only (give it a hint); `user-invocable: false` = model-only. `context: fork` requires host support and VS Code's `github.copilot.chat.skillTool.enabled` ([skill reference](https://code.visualstudio.com/docs/agent-customization/agent-skills#_skillmd-file-format)) |

For `.instructions.md`, `applyTo` is an optional string with no default pattern, not a required field. Local can load by `description`; omitting both leaves manual attachment, and description does not add a condition to `applyTo`. Claude `.claude/rules` uses a `paths` array; omitted `paths` means general guidance. Feature-specific `excludeAgent` is not a VS Code harness selector. Check the [instruction reference](https://code.visualstudio.com/docs/agents/reference/custom-instructions-reference#_file-syntax) and its linked GitHub support matrix before adding or rejecting fields.

### `agent` / `model` rules for `.prompt.md`

- `agent` is optional. If omitted, VS Code uses the current agent (or `agent` when `tools` is set). Values: `ask`, `agent`, `plan`, or a custom agent name. Use `agent: ask` / `plan` only when the prompt should avoid autonomous edit/execute behavior.
- `agent: agent` for execution prompts that edit files, run tests, or continue autonomously even when invoked from another chat mode. `agent: <custom-agent-name>` when the prompt depends on that agent's persona, tool restrictions, handoffs, or subagent policy. Omit to respect the user's current mode.
- Omit `model` unless you verified the exact model display name in the current environment and intentionally pin it; stale `model:` values create portability friction.
- Do not use `mode:` in new prompt files (deprecated).

### `agent` and `tools` are restrictive

| Field   | Effect when present                                    | Effect when absent                              |
| ------- | ------------------------------------------------------ | ----------------------------------------------- |
| `agent` | Routes execution through that built-in or custom agent | Current agent (`agent` if `tools` is set)       |
| `tools` | **Only** listed tools are available during execution   | All tools the selected/current agent can access |

Use them only to _restrict_, not to _describe_. Common mistake: listing the tools you expect to use (`tools: [edit/editFiles, execute/runInTerminal]`) on a general prompt silently blocks web search, doc retrieval, and other tools. Security-sensitive prompts that must not touch files or run commands should allowlist `tools`.

Prompt-level `tools:` can surface as a current-chat-session-only tools configuration in the picker; if a global Agent tool set appears to shrink after a slash prompt, check that prompt's frontmatter first. Priority in the Local agent: prompt file tools > referenced custom agent tools > the selected agent's default tools. If a prompt always needs a narrower tool set than the agent, the agent boundary may be wrong.

### Custom metadata (author, copyright, repository, license)

Use HTML comments after the frontmatter; the validator ignores them but they are preserved:

```markdown
<!-- author: yourname -->
<!-- license: CC BY-NC-SA 4.0 -->
```
