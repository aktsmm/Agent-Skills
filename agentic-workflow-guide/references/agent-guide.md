# Agent (Sub-agent) Guide

Practical guide for using subagent tools in VS Code Copilot and Claude Code.

> **Platform Note (2026/10 verified)**:
>
> - **VS Code Copilot (Local harness)**: Put the `agent` tool set in `tools:` (individual tool id: `agent/runSubagent`) and reference it as `#tool:agent` in the body
> - **VS Code Agent Host (Copilot CLI harness)**: Subagents are launched with the `task` tool (`agent_type`, `mode: sync|background`); VS Code tool ids such as `agent/runSubagent` in `tools:` are not guaranteed to apply, so verify delegation in the destination harness
> - **Claude Code**: Use `Task` in `tools:`
> - Do not write the old flat name `tools: ["runSubagent"]` in new docs

## What is agent?

The `agent` tool launches an independent agent with a **clean context window**. It is for **context management**, NOT for speed optimization: keep the main session clean, isolate detailed exploration from synthesis, process large data without polluting main context.

| Aspect        | Description                                                                                |
| ------------- | ------------------------------------------------------------------------------------------ |
| **Execution** | Harness-dependent: Local calls may be synchronous; Copilot `task` supports sync/background |
| **Follow-up** | Harness-dependent: Copilot exposes `read_agent` / `write_agent` for supported resumable agents |
| **Return**    | Only the final summary returns to the main agent                                           |
| **Parallel**  | Multiple sub-agents can run in parallel (2026/01+), with overhead (Pitfall 2)              |
| **Nesting**   | Off by default (see [Pitfall 3](#pitfall-3-nested-sub-agent-calls-off-by-default))         |

## When to Use

Thresholds and when not to split: [splitting-criteria.md](splitting-criteria.md) ([Part 4](splitting-criteria.md#part-4-when-not-to-split)).

When a workflow matches those thresholds, write delegation as a requirement, not permission. Prefer "MUST use agent for these files/logs/URLs" over "may use sub-agents if needed". If the orchestrator intentionally does not delegate, record the reason: small scope, enough context already loaded, tool unavailable, or overhead greater than benefit.

## How to Invoke

The examples use Local's `agent` / `agentName` contract, not Copilot's native `task` parameters. In Copilot, discover the current tool inventory and adapt the body and result capture as well as YAML: `agents:` is unsupported and does not enforce a child allowlist. Missing `runSubagent` alone is not evidence that delegation is unavailable. See [harness-specific fields](agent-template.md#for-agentmd-files).

```yaml
# VS Code Copilot
tools: ["agent", "web/fetch", "read"]
# Claude Code
tools: ["Task", "WebSearch", "Read"]
```

Most reliable: reference `#tool:agent` directly in the body (e.g. "Use #tool:agent for each URL").

The sub-agent prompt must include: the agent name (if named), a clear task, expected output, constraints/scope, and return format. "Analyze this file" fails because the sub-agent does not know what to return; "Research everything about X" is unbounded.

## Common Pitfalls

### Pitfall 1: Orchestrator Does the Work Itself

Symptoms: no `#tool:agent` calls in execution, main context fills up, the agent says "I'll review each file" but spawns nothing. Fix with explicit imperative instructions:

```markdown
## MANDATORY: You MUST use #tool:agent

Do NOT read file contents directly.
Do NOT review code in main context.
For EACH file → agent with specific prompt.
```

### Pitfall 2: Parallel Execution Overhead

Parallel sub-agents add VS Code processing overhead. In one test (8 URLs): direct = 33,000 total tokens / 5 sec / main context 33,000; parallel sub-agents = ~80,000 total tokens / 33 sec / main context 10,000 (another run: 40,000 tokens / 71 sec). Use them when context isolation is the primary goal, tasks are truly independent, and the main session must stay clean; batch related files to reduce overhead.

### Pitfall 3: Nested Sub-agent Calls (Off by Default)

A sub-agent that tries to call another sub-agent silently does the work itself. Local subagents cannot invoke further subagents by default. Nesting requires `chat.subagents.allowInvocationsFromSubagents: true` (max depth 5) and `agent` in the subagent's `tools`. A self-referential agent (listing itself in `agents`) also needs this setting. Keep the hierarchy flat unless recursion is intentional; if enabled, include a stopping condition.

### Pitfall 4: Named Custom Agent Not Invoked (Local)

The orchestrator names a worker but a generic subagent runs instead, or the call fails. Causes: agent names are case-sensitive (use the exact `name`); the worker has `disable-model-invocation: true`; the coordinator's `agents` list does not include it. Check Chat view > right-click > Diagnostics that the worker loaded without errors.

### Pitfall 5: Custom Agent as Sub-agent (Local)

Custom agents can run as subagents without any extra setting (the old `chat.customAgentInSubagent.enabled` setting is no longer needed), via `#tool:agent` with `agentName: <exact name>`.

- `user-invocable: false` hides the worker from the agents dropdown only; it stays callable as a subagent
- `disable-model-invocation: true` blocks subagent invocation, but explicitly listing the agent in a coordinator's `agents` overrides it
- `agents: [...]` on the coordinator restricts allowed workers (`['*']` or omitted = all, `[]` = none); include `agent` in its `tools`
- `infer:` is deprecated; use `user-invocable` / `disable-model-invocation`
- Local model order: explicit call `model` > custom worker's `model` > conditional Auto (`chat.subagents.defaultToAuto`) > main model. Auto defaults off and falls back to the main model if unavailable. Explicit/agent-configured choices are checked against the main model's cost tier; Auto routing is not subject to that fixed ceiling. BYOK subagents keep that model unless another is specified. Do not infer Copilot precedence from this Local order.
- Local subagents do not inherit main conversation history; ask-question and todo tools are unavailable. See [current subagent behavior](https://code.visualstudio.com/docs/agents/run/subagents#_select-the-model-for-a-subagent).

### Pitfall 6: Confusing Generic and Custom Worker Tools (Local)

A generic Local subagent inherits the parent's instructions and selected tools. A named custom worker can override tools; the parent's list is not a universal worker ceiling. The [official example](https://code.visualstudio.com/docs/agents/run/subagents#_delegate-implementation-to-a-worker) pairs an agent-only coordinator with an editing worker:

```yaml
# coordinator.agent.md — Local
tools: ['agent']
agents: ['Writer']
# writer.agent.md — Local
user-invocable: false
tools: ['edit', 'read', 'search']
```

Omitting the coordinator's `tools` remains valid when inheriting tools enabled in the picker is intentional; it does not guarantee all tools exist. Choose generic inheritance or a named worker explicitly and verify its effective capabilities. Copilot uses native `task`, not Local's `agents` allowlist; check its runtime rather than importing this contract.

## Inline Sub-agent Pattern (One-off Tasks)

For one-off delegation, embed the sub-agent's role (Role / Goals / Done Criteria + the concrete task) directly in the `prompt` instead of creating an `.agent.md`. A named custom agent is reusable and carries its own tools/model but needs the exact name and a discoverable file; an inline definition is self-contained but inherits the parent's tools and makes prompts longer.

## Checklist

- [ ] tools includes "agent" (required when `agents:` is set); instructions say USE sub-agents, not "can use"
- [ ] Sub-agent prompt specifies task, expected output format, constraints, and return structure
- [ ] Parallel only for truly independent tasks; named workers checked (exact name, coordinator `agents` list, `disable-model-invocation`)
- [ ] Verified sub-agents are actually called (not skipped), return summaries are appropriately sized, and main context stays clean

## tools 形式の注意点

ツール名・エイリアス・形式は [agent-template.md の Recommended tools style](agent-template.md#recommended-tools-style-for-agentmd) を SSOT とする。

- `agent` tool set を入れ忘れると `agents:` を書いても委譲されない
- 旧フラット名（`runSubagent`, `readFile`, `fetch` 等）ではなく tool set（`read`）か `<set>/<tool>`（`read/readFile`, `web/fetch`）で書く
- 公式例に合わせ flow 形式（`tools: ["agent", "read", "search"]`）で書く
- 複雑な 450 行のプロンプトより、シンプルな 70 行のプロンプトの方が効果的

## References

[Use subagents in VS Code](https://code.visualstudio.com/docs/agents/run/subagents), [Custom Agents in VS Code](https://code.visualstudio.com/docs/agent-customization/custom-agents), [Chat in IDE - GitHub Docs](https://docs.github.com/en/copilot/how-tos/copilot-in-your-ide/chat-with-copilot/chat-in-ide#using-subagents), [handoffs-guide.md](handoffs-guide.md) (human-in-the-loop alternative), [splitting-criteria.md](splitting-criteria.md)
