# Hooks Guide

Hooks are deterministic lifecycle automation (VS Code Preview). The examples below retain the **legacy Local** format, not a new Copilot schema. Use the [current Copilot workflow](https://code.visualstudio.com/docs/agent-customization/hooks) for new hooks. Harness selection, not model selection or a shared `.github/hooks` location, determines events, payloads, and decisions.

Choose a Hook only if all hold: the behavior must happen at a specific lifecycle event, guidance alone is insufficient, and a shell command can evaluate or enforce the rule safely. Otherwise use prompt / instruction / skill / agent.

## Locations (Local harness)

| Path                                                   | Scope                                                                    |
| ------------------------------------------------------ | ------------------------------------------------------------------------ |
| `.github/hooks/*.json`                                 | Workspace (subject to Workspace Trust)                                   |
| `.claude/settings.json`, `.claude/settings.local.json` | Workspace, Claude format (needs `chat.useClaudeHooks`; matchers ignored) |
| `~/.copilot/hooks/*.json`                              | User                                                                     |
| `~/.claude/settings.json`                              | User, Claude format (needs `chat.useClaudeHooks`)                        |
| `hooks:` in `.agent.md` frontmatter                    | Agent-scoped; Local and Copilot support it (see below)                    |

`chat.useHooks` (default on) controls Local hook execution; `chat.hookFilesLocations` adds or disables locations. These settings do not configure Agent Host harnesses. Prefer workspace hooks for team policy; keep personal automation outside the repo.

## Lifecycle Events (Local)

| Event              | Trigger                                                                      |
| ------------------ | ---------------------------------------------------------------------------- |
| `SessionStart`     | First prompt of a new session                                                |
| `UserPromptSubmit` | User submits a prompt                                                        |
| `PreToolUse`       | Before tool invocation                                                       |
| `PostToolUse`      | After successful tool invocation                                             |
| `PreCompact`       | Before context compaction                                                    |
| `SubagentStart`    | Subagent starts                                                              |
| `SubagentStop`     | Subagent is about to stop                                                    |
| `Stop`             | Current agent execution is about to stop (not necessarily the whole session) |

## Minimal Shape (Local)

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "type": "command",
        "command": "./scripts/validate-tool.sh",
        "timeout": 15
      }
    ]
  }
}
```

Native format uses PascalCase event names and `command`, OS overrides (`windows`, `linux`, `osx`), and `timeout`. The hook receives JSON on stdin and may write JSON to stdout to add context or block/ask; see the [Local hooks reference](https://code.visualstudio.com/docs/agents/reference/hooks-reference) for the full schema and exit codes.

### Agent-scoped hooks (Local example)

```yaml
---
name: Strict Formatter
hooks:
  PostToolUse:
    - type: command
      command: "./scripts/format-changed-files.sh"
---
```

In Local, these add to user/workspace hooks, require `chat.useHooks` and workspace trust, and a subagent's `Stop` fires as `SubagentStop`. Copilot also supports agent-scoped hooks; VS Code preserves their scope during conversion, including plugin-provided agents. Do not move them to repo/plugin-wide hooks as a migration shortcut. Use them for safeguards too noisy as always-on policy (stricter destructive-command blocking, write-freeze during audits); keep them narrow, visible, and easy to disable.

### Copilot migration gate

Check the [Copilot contract](https://docs.github.com/en/copilot/reference/hooks-reference) and [migration procedure](https://code.visualstudio.com/docs/agent-customization/migrate-customizations#_migrate-hooks):

- `preToolUse` supplies `toolName`/`toolArgs`; the `PreToolUse` alias supplies snake_case fields and can use Claude-style tool names. Neither guarantees old Local arguments. Local ignores matcher values; verify destination matching.
- Copilot command hooks use `timeoutSec`, with `command`, platform `bash`/`powershell`, or shell-free `exec`/`args`. Resolve script paths, `cwd`, and `env` dependencies on the runtime host; do not assume editor variables or copy secret values.
- Local `chat.useHooks`/`chat.hookFilesLocations` do not disable/configure Copilot. Preserve disabled state in destination sources and check duplicate user/repo/plugin hooks before enabling.
- Copilot command `preToolUse` errors deny the call, but timeouts fall through to normal permissions, including policy hooks. Other events/HTTP hooks differ; test failures, not only success. `ask` needs an interactive approval flow.
- Verify the scoped event and intended denial in a trusted destination session before relying on it; editor schema validation is not execution proof.

## Rules and Anti-patterns

- Keep hooks small and auditable; prefer explicit block/ask rules over opaque automation; no hardcoded secrets or environment-specific values.
- Do not run slow hooks that stall ordinary work, build large workflow logic inside hooks, or create a hook before naming its lifecycle event.
- Telemetry hooks (skill/workflow name, manual vs automatic trigger, outcome) use local append-only logs or counters and never record prompt text, secrets, personal or customer data, or raw tool payloads.
