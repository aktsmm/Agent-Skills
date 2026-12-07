# Customization Decision Guide

Choose the simplest customization primitive that can solve the problem.

## Decision Matrix

| Need                                                                                                 | Best Fit    | Avoid When                                                                              |
| ---------------------------------------------------------------------------------------------------- | ----------- | --------------------------------------------------------------------------------------- |
| One focused slash task (Local agent only)                                                            | Prompt      | It must run in Agent Host sessions (use a skill), or needs bundled scripts / references |
| Always-on or file-scoped guidance                                                                    | Instruction | The behavior is really a workflow                                                       |
| Reusable workflow with bundled scripts, references, or templates; or a slash workflow for Agent Host | Skill       | The ask is only persona or tool restrictions                                            |
| Persona, tool restrictions, delegation, or handoffs                                                  | Agent       | The task can be solved without role isolation                                           |
| Deterministic blocking, validation, or auto-execution                                                | Hook        | Guidance alone is enough                                                                |

Prompts, instructions, skills, and agents are guidance; only hooks guarantee that something runs, blocks, or asks at a lifecycle event. Words like "always block", "must ask", "inject at session start" mean evaluate a Hook first.

## Escalation Ladder

1. Prompt (Local only; prompt files are deprecated for Agent Host sessions, so start at a minimal skill when the workflow must run there)
2. Prompt + instructions
3. Skill or single agent
4. Multi-agent workflow
5. Hooks for deterministic enforcement

## Scope

| Scope        | Use When                                                                                                                      |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------- |
| Workspace    | Shared with the team or tied to a repo                                                                                        |
| User profile | Personal preference across repos (Agent Host reads host folders such as `~/.copilot/agents`; Local reads the VS Code profile) |

## Overdesign Smells

- Multi-agent proposed before confirming a single agent is insufficient
- Agent created only to hold long instructions
- Skill created with no bundled assets or reusable resources (exception: replacing a prompt file so it works in Agent Host)
- Hook proposed for guidance that could stay as instructions, or before naming a lifecycle event / deterministic need
- Workspace asset proposed for a purely personal preference
- Questions asked before extracting obvious specialization from the conversation

## Prompt Tool Boundary Rule

In `.prompt.md`, `tools:` is an allowlist, not a hint. Omit it unless the slash prompt must intentionally narrow the selected agent's tools. If tool boundaries are stable and role-like, prefer a custom agent.

## Output Pattern

When designing a workflow, state the decision explicitly:

```markdown
## Primitive Decision

- Best fit: agent
- Why not prompt: needs delegation and tool boundaries
- Why not skill: persona and orchestration are the core requirement
- Scope: workspace
```
