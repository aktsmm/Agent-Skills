# Handoffs Guide

Guided sequential workflows with human-in-the-loop control between agents. After a chat response completes, handoff buttons let the user move to the next agent with conversation context and a pre-filled prompt (user can review/edit before submitting).

> **Spec source:** [Custom agents - Handoffs](https://code.visualstudio.com/docs/agent-customization/custom-agents#_handoffs) (verified 2026-10)

## Configuration

```yaml
---
name: Planner
description: Generate implementation plans for features
tools: ['search', 'web/fetch', 'read']
handoffs:
  - label: Start Implementation
    agent: implementer
    prompt: Implement the plan outlined above.
    send: false
    model: GPT-5 (copilot)
---
```

| Property | Required | Description                                                                       |
| -------- | -------- | --------------------------------------------------------------------------------- |
| `label`  | ✅       | Button text displayed to user                                                     |
| `agent`  | ✅       | Target agent identifier (the target's `name`; file name if `name` is omitted)     |
| `prompt` | ❌       | Pre-filled prompt for target agent                                                |
| `send`   | ❌       | Auto-submit prompt (default: `false`)                                             |
| `model`  | ❌       | Model for the handoff, qualified as `Model Name (vendor)`, e.g. `GPT-5 (copilot)` |

## Handoffs vs sub-agent

| Feature          | Handoffs               | Sub-agent                              |
| ---------------- | ---------------------- | -------------------------------------- |
| **Execution**    | User clicks button     | Automatic                              |
| **Context**      | Conversation + prompt  | Isolated (clean window)                |
| **User Control** | Human-in-the-loop      | Automatic                              |
| **Nesting**      | Sequential chain       | Off by default (setting, depth ≤ 5)    |

Use handoffs for human approval between phases (plan → implement → review). Use a sub-agent for automatic execution, context isolation, or large log/data analysis. Parallel processing is a different pattern.

## Practices

- Default to `send: false`; use `send: true` only for well-tested, predictable workflows.
- Give the prompt real context (what was done, what to focus on) and a descriptive label; "Next" / "Continue." fails.
- Each agent keeps one phase (planner plans only, implementer implements only, reviewer reviews only). Reference the previous output instead of duplicating it in long prompts.

## Troubleshooting

- **Button not appearing**: `handoffs` missing from frontmatter, target agent not discovered (wrong location or load error; check Chat view > right-click > Diagnostics), or old VS Code.
- **Wrong agent invoked**: `agent:` must match the target's `name` (or file name without extension when `name` is omitted).

## Context-Based Handoff (No agent tool)

Not all agent-to-agent communication uses sub-agents. Router → Orchestrator and same-level coordination pass decisions through **chat context** (structured JSON) without parent-child spawning.

```markdown
## Router Agent (Decision Maker)

- Makes routing decision
- Outputs RouterDecision JSON to chat context
- Does NOT use agent

## Orchestrator Agent (Executor)

- Receives RouterDecision from chat context (NOT as agent input)
- Uses agent for actual worker delegation
- Logs decision to .logs/ for traceability
```

```json
{
  "flow": "full_ir",
  "normalized_question": "...",
  "manifest": { "applied": true, "name": "..." },
  "decision_reason": "...",
  "timestamp": "ISO8601"
}
```

| Handoff Type  | Tool Used    | Parent-Child? | Use Case                       |
| ------------- | ------------ | ------------- | ------------------------------ |
| Sub-agent     | agent / Task | Yes           | Worker delegation              |
| Context-based | None (chat)  | No            | Decision passing, coordination |
