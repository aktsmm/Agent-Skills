# Agent & Prompt Template

Standard structure and specification for `.agent.md` and `.prompt.md` files.

> Custom agents were formerly "custom chat modes": rename `.chatmode.md` to `.agent.md`. In `.prompt.md`, `mode:` is deprecated; use `agent:`.

## File Format Rules

### フェンスラッパー禁止

`.agent.md` / `.prompt.md` / `.instructions.md` は素の YAML フロントマター (`---`) で始める（`.instructions.md` はフロントマター省略可）。` ````prompt ` や ` ````chatagent ` のコードフェンスで囲むと VS Code がフロントマターを認識せず、ピッカーに `description` が出ない。`---` より前に余分な文字があっても同様。

## YAML Front Matter

### For `.agent.md` files

Identify the intended harness before selecting fields or model syntax. Shared `.github/agents` storage does not imply shared semantics.

```yaml
---
name: <agent-name> # Optional: defaults to the file name
description: <description> # Required for Copilot
model: <verified-model-identifier> # Optional: string or prioritized array
tools: [...] # Optional: allowlist using this harness's inventory
user-invocable: true
disable-model-invocation: false
target: github-copilot # Editor interpretation only; does not switch the session harness
---
```

| Setting | Local (`target: vscode`) | Copilot / Agent Host (`target: github-copilot`) |
| --- | --- | --- |
| `model` | Verified display name, including vendor where needed | Runtime model ID; exact provider-qualified ID for BYOK |
| `agents` | Allowed subagents; omit / `['*']` = all, `[]` = none | Unsupported; not an enforced allowlist |
| `handoffs`, `argument-hint` | Supported | Unsupported |
| Delegation | `agent` tool set / `agent/runSubagent` | Native `task`; verify exposed tools |

Use model completions for the intended harness, not a scheduler's display name or metadata ID alone. Keep provider/profile identity; do not construct an ID from a friendly name. An ordered `model` array selects the first available entry only when fallback is authorized. Within the chosen family/tier, prefer the newest verified generation.

Check parent defaults, scheduler overrides and child dispatch separately: omitted child `model` is not proof of parent inheritance, and Local cost-tier rules are not a universal Agent Host constraint. Observe effective model and native parent/child linkage before claiming a switch worked; saved YAML and a clean diff prove only configuration. Do not add a no-op paid probe where the first authorized bounded call can supply that evidence.

For Local only, `handoffs` uses objects with `label`, `agent`, `prompt`, `send` and optional `model` ([handoffs-guide.md](handoffs-guide.md)). A Local `agents` list requires the `agent` tool and can explicitly allow an agent with `disable-model-invocation: true`. Do not set `target: vscode` merely to hide a Copilot warning or remove an allowlist without assessing the lost restriction.

Source: [VS Code custom agent reference](https://code.visualstudio.com/docs/agents/reference/custom-agent-file-reference) (harness compatibility and model preferences); verify against the installed version.

### ⚠️ 非標準フィールド禁止（バリデーションエラーの原因）

`author`, `repository`, `license`, `copyright` 等のメタデータを YAML frontmatter に書くと **バリデーションエラー** になる。YAML の外、`---` 終端の直後に **HTMLコメント** として記述すること（`<!-- author: <name> repository: <url> license: ... -->`）。

### For `.prompt.md` files

Prompt files are deprecated for Agent Host sessions and not loaded there; frontmatter, `agent` / `tools` rules and the prompt-vs-skill choice are in [prompt-template.md](prompt-template.md). Do not add `tools:` to `.prompt.md` by default: it is an allowlist that overrides the selected or referenced agent's tools for that run.

### ⚠️ Deprecated Fields

| Field / setting                                        | Status        | Applies To            | Use Instead                                                                                    |
| ------------------------------------------------------ | ------------- | --------------------- | ---------------------------------------------------------------------------------------------- |
| `mode:`                                                | ❌ Deprecated | `.prompt.md`          | `agent:` (`ask` / `plan` read-oriented, `agent` edit/execute, custom name binds an agent, omit = current agent; `agent` if `tools` is set) |
| `infer:`                                               | ❌ Deprecated | `.agent.md`           | `user-invocable: false` (hide from picker, still callable as subagent) and/or `disable-model-invocation: true` (block subagent calls, still shown in picker) |
| `.chatmode.md`                                         | ❌ Old name   | file                  | Rename to `.agent.md`                                                                          |
| `chat.modeFilesLocations` | ❌ Deprecated | legacy settings | Prefer native agent folders; `chat.agentFilesLocations` remains supported and forwards agents to Agent Host (see [placement](vscode-agent-placement.md)) |

> ⚠️ **typo注意**: `user-invokable` は誤記で無効。ピッカー非表示には必ず `user-invocable: false` を使うこと。

> ⚠️ **サブディレクトリの罠（2026-02 実測）**: `.github/agents/` は直下のファイルだけを認識する。非表示にしたい場合はサブフォルダではなく `user-invocable: false` を使う（[placement](vscode-agent-placement.md)）。

### Manifest Validation Checklist

複数の `.agent.md` をまとめて編集したら、`user-invokable` などの誤記の混入、`user-invocable: false` の agent が意図どおり subagent 専用か、front matter 編集後も本文先頭の `## Role` など必須セクションが崩れていないかを確認する。

**Tools Pattern Reference:**

| Pattern         | Description                | Example          |
| --------------- | -------------------------- | ---------------- |
| `category/tool` | Specific tool              | `web/fetch`      |
| `category`      | Whole built-in tool set    | `search`, `edit` |
| `<server>/*`    | All tools of an MCP server | `github/*`       |

### Tools Field Behavior

Omitted = all tools available (recommended for most); `tools: []` = none; listed names = allowlist.

> **Note**: A listed tool that is unavailable at runtime is ignored (official docs), so a typo silently drops the tool instead of failing. Max 128 tools per request.

### Recommended `tools:` style for `.agent.md`

For custom agents, prefer the stable aliases unless you need a narrower tool path: `read`, `search`, `edit`, `execute` (shell), `web`, `agent` (subagent), `todo`, e.g. `tools: [agent, read, search]`.

Treat authored tool references and runtime registration names as separate inventories. A successful native tool call does not validate that name in frontmatter; use destination-harness completions/inventory, supported aliases, and configured MCP server names. Neither a familiar prefix nor success in another client proves availability.

Body から特定ツールを明示したい場合は `#tool:<name>` 参照を使う（例: `Use #tool:agent for each independent file review.`）。

> **Local worker tools**: Generic subagents inherit the parent's selected tools; named custom workers can override them. An agent-only coordinator can delegate editing to a custom worker. Choose the boundary deliberately and verify effective capabilities; do not infer a universal parent ceiling. See [Pitfall 6](agent-guide.md#pitfall-6-confusing-generic-and-custom-worker-tools-local) and the [official example](https://code.visualstudio.com/docs/agents/run/subagents#_delegate-implementation-to-a-worker).

### Local の tools フィールド

**個別ツールは `category/toolName` 形式で指定する。** 旧フラット名やカテゴリ違いは利用不可として黙って無視される。

| ツール             | ✅ 現行 ID                                         | ❌ 旧名・誤り                                                   |
| ------------------ | -------------------------------------------------- | --------------------------------------------------------------- |
| シェル実行         | `execute/runInTerminal`                            | `runInTerminal`, `runCommands`, `terminal`, `run/runInTerminal` |
| ファイル読み       | `read/readFile`                                    | `readFile`                                                      |
| ファイル編集       | `edit/editFiles`                                   | `editFiles`                                                     |
| コード検索         | `search/codebase`                                  | `codebase`                                                      |
| テキスト検索       | `search/textSearch`                                | `textSearch`                                                    |
| 診断 / 変更 / 参照 | `read/problems`, `search/changes`, `search/usages` | `problems`, `changes`, `usages`                                 |
| Web フェッチ       | `web/fetch`                                        | `fetch`                                                         |
| サブエージェント   | `agent`（tool set）/ `agent/runSubagent`           | `runSubagent`                                                   |

`githubRepo` / `githubTextSearch` はカテゴリなしの ID。Local の subagent では todo と `vscode/askQuestions` は使えない。

**Portable な書き方**: 上表は Local の例であり Copilot の許可リストではない。両 harness で使う資産は対応済みの tool set 別名を優先し、本文は内部 tool 名でなく能力で記述する。MCP は実際の構成名による `<server>/*` を使い、namespace 内の変更系操作にも役割の禁止事項を適用する。警告を消すためだけに `tools: ['*']` へ広げない。

### Cross-Platform Mapping

| Purpose         | VS Code Copilot | Claude Code                                        |
| --------------- | --------------- | -------------------------------------------------- |
| Shell execution | `execute`       | `Bash`                                             |
| Read file       | `read`          | `Read`                                             |
| Edit file       | `edit`          | `Write` / `Edit`                                   |
| Search          | `search`        | `Grep` / `Glob`                                    |
| Subagent        | `agent`         | `Agent`（旧 `Task`。v2.1.63 で改名、旧参照も動作） |
| Web             | `web/fetch`     | `WebFetch` / `WebSearch`                           |
| Todo list       | `todo`          | `TodoWrite`                                        |

VS Code は `.claude/agents` の Claude 形式ツール名を対応する VS Code ツールへマッピングする（`.claude/agents/*.md` では tools はカンマ区切り文字列）。現行 tool ID は [Tools and context reference](https://code.visualstudio.com/docs/agents/reference/tools-reference) を正とする。

**Troubleshooting** (tools or agents not recognized): VS Code は Chat view を右クリック → Diagnostics、または Agent Debug Logs。Copilot harness は [VS Code harness compatibility](https://code.visualstudio.com/docs/agents/reference/custom-agent-file-reference#_harness-compatibility)。Copilot cloud agent は別の [GitHub configuration reference](https://docs.github.com/en/copilot/reference/custom-agents-configuration) で、`target` は cloud 実行の切替ではない。

### Migration Verification

- Parse the original and revised YAML without repairing whitespace first; inspect body references as well as frontmatter. Replacing Local handoffs or memory must preserve explicit approval, no-rerun, persistence and user-controlled transition rules.
- Check unknown-tool Hints in the destination editor, not just error counts. If the diagnostic tool omits that severity, validate against the destination inventory and report the UI check as unverified. Report editor schema acceptance and standalone CLI warnings separately; `target` does not make them equivalent.
- Freeze the installed definition before a representative run. Exercise planning-only, approved execution, completed/no-rerun and read-only paths where applicable; verify the exact saved output schema and a subsequent read of the same file. An edited definition invalidates that run's evidence; rerun affected cases, not unchanged agents.

## Agent Body Structure

Minimal built-in aligned shape (single-purpose agent, tool boundaries matter more than narrative, return format matters most):

```markdown
---
description: "Use when... trigger phrases for subagent discovery"
tools: [read, search]
user-invocable: false
---

You are a specialist at {specific task}. Your job is to {clear purpose}.

## Constraints

- DO NOT {thing this agent should never do}
- ONLY {the core responsibility}

## Approach

1. {Step one}

## Output Format

{Exactly what this agent should return}
```

For explicit I/O contracts, progress reporting, or error handling, use these sections: **Role** (one sentence), **Goals**, **Done Criteria**, **Permissions** (allowed / forbidden), **I/O Contract** (required); **Non-Goals**, **Workflow**, **Progress Reporting**, **Error Handling**, **Idempotency** (recommended).

- **Define Done Criteria in exactly ONE place**; multiple definitions cause confusion.
- Non-Goals prevent orchestrators from doing work they should delegate (e.g. "do not write code directly", "do not review own output").
- Progress via the todo list tool is not available to Local subagents; return progress in the result instead.
- Orchestrators: omit `tools` unless a hard allowlist is intentional (Local generic workers inherit selected tools; named custom workers can override them). Use the subagent tool for delegation and do not perform detailed work itself.

## References

[Custom agents in VS Code](https://code.visualstudio.com/docs/agent-customization/custom-agents), [Use subagents in VS Code](https://code.visualstudio.com/docs/agents/run/subagents), [Custom Agents Configuration - GitHub Docs](https://docs.github.com/en/copilot/reference/custom-agents-configuration)
