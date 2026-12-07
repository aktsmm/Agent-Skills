# Splitting Criteria

Guide for deciding when to escalate complexity (Prompt → Agent → Multi-Agent) and when to split into sub-agents. Numeric thresholds (50 lines, 70%, etc.) are practical guidelines from community experience; adjust per project.

Evidence levels: ✅ official source (Anthropic, OpenAI), ⚠️ indirect evidence / best practice, 📊 community-verified (empirical).

## Part 1: Escalation Ladder

### Primitive Gate

Before escalating into agent design, confirm another primitive does not fit: one slash-invoked task → Skill (Agent Host) or Prompt (explicit Local-only); always-on guidance → Instruction; reusable packaged workflow → Skill; persona or delegation → Agent; deterministic enforcement → Hook. Continue only if an **Agent** is truly required.

### Levels

| Level  | Configuration         | When to Use                                | Escalation Triggers (Observable Signals)                                   | Evidence |
| ------ | --------------------- | ------------------------------------------ | -------------------------------------------------------------------------- | -------- |
| **L0** | Single Prompt         | Simple Q&A, single response completes task | Same request retried 3+ times, output format unstable                      | ⚠️       |
| **L1** | Prompt + Instructions | Repeated use, consistency needed           | Steps > 5, complex branching, **repeated "missed" or "overlooked" errors** | ⚠️       |
| **L2** | Single Agent          | Dynamic decisions, tool use required       | Multiple responsibilities, context > 70%, phase transitions needed         | ✅ [^1]  |
| **L3** | Multi-Agent           | Complex workflows, parallel processing     | Independent subtasks, context isolation required                           | ✅ [^2]  |

Additional signals: L1 → L2 when later instructions in long prompts are ignored or the user keeps correcting mid-task; L2 → L3 when detailed exploration pollutes the main context or phase boundaries are clear (Plan → Implement → Review).

> **Context Rot:** LLM performance degrades as context length increases even on simple tasks, which supports the "context > 70%" threshold as a safety margin. [^3]

## Part 2: Sub-agent Splitting Criteria

### Quantitative Triggers

| Metric                  | Threshold              | Action                                  | Evidence |
| ----------------------- | ---------------------- | --------------------------------------- | -------- |
| **Prompt line count**   | > 50 lines             | Consider splitting                      | ⚠️       |
| **Step count**          | > 5-7 sequential steps | Consider phase splitting                | ⚠️       |
| **Context usage**       | > 70%                  | Mandatory: use sub-agents or compaction | ⚠️ [^3]  |
| **Session duration**    | > 30 min               | Selective sub-agent use                 | ⚠️       |
| **Session duration**    | > 2 hours              | Sub-agents mandatory                    | ⚠️       |
| **Files to process**    | > 3-5 files            | File-per-subagent pattern               | 📊 [^4]  |
| **Tool calls expected** | > 15-20 calls          | Consider task splitting                 | ✅ [^2]  |
| **Subtask count**       | Dynamic/unknown        | Orchestrator-Workers pattern            | ✅ [^1]  |

### Qualitative Triggers

| Signal                     | Recommended Action                      |
| -------------------------- | --------------------------------------- |
| **Responsibility overlap** | Split by SRP                            |
| **Context pollution**      | Isolate in sub-agent                    |
| **Parallelizable**         | Parallelization or Orchestrator-Workers |
| **Phase transitions**      | Use Handoffs                            |
| **Quality loop needed**    | Evaluator-Optimizer                     |
| **Dynamic task count**     | Orchestrator-Workers                    |
| **Input branching**        | Routing                                 |

### Complexity Scaling ✅ [^2]

| Query Complexity  | Sub-agent Count | Tool Calls per Agent       |
| ----------------- | --------------- | -------------------------- |
| Simple fact check | 1               | 3-10                       |
| Direct comparison | 2-4             | 10-15 each                 |
| Complex research  | 10+             | Clear responsibility split |

## Part 3: Quick Split Check

```markdown
- [ ] Does this need an agent at all?
- [ ] Prompt > 50 lines of instructions?
- [ ] More than 5-7 sequential steps?
- [ ] Multiple independent responsibilities? (SRP violation)
- [ ] Expected context usage > 70%?
- [ ] Quality loop ("until good enough") needed?
```

If the first item is **NO**, use a simpler primitive. Otherwise any YES = consider splitting; 2+ YES = splitting recommended; 3+ YES = splitting mandatory. Pattern choice: [workflow-patterns/overview.md](workflow-patterns/overview.md).

## Part 4: When NOT to Split

Sub-agents have overhead ✅ [^1] 📊 [^4]. In one test, sub-agents reduced main session tokens by 70% but increased total tokens by 2.4x and execution time by 6.6x. [^4]

| Scenario                    | Reason                                    | Alternative                  |
| --------------------------- | ----------------------------------------- | ---------------------------- |
| Single file, short task     | Overhead > benefit                        | Direct processing            |
| Simple Q&A                  | Overkill                                  | L0 prompt                    |
| Need follow-up conversation | Sub-agents are stateless                  | Keep in main context         |
| Context accumulation needed | Previous details lost in sub-agent return | Single agent with compaction |
| Task < 5 min expected       | Setup overhead dominates                  | Direct processing            |

Split is worth it for multi-file work over ~30 min, Plan/Implement/Review phase separation, log analysis (1000+ lines, return only conclusions), and dynamic subtask discovery.

## Part 5: Customizing Thresholds

Override defaults in a workspace `.instructions.md` scoped to agent-design work (keep the always-loaded `.github/copilot-instructions.md` thin), as a table of metric / default / project override.

## References

[^1]: [Building Effective Agents - Anthropic](https://www.anthropic.com/engineering/building-effective-agents)

[^2]: [How We Built Our Multi-Agent Research System - Anthropic](https://www.anthropic.com/engineering/multi-agent-research-system)

[^3]: [Context Rot - Chroma Research](https://research.trychroma.com/context-rot)

[^4]: [GitHub Copilot Chat サブエージェント検証 - Zenn](https://zenn.dev/openjny/articles/2619050ec7f167) — Overhead measurements

Related: [agent-guide.md](agent-guide.md), [workflow-patterns/overview.md](workflow-patterns/overview.md), [context-engineering.md](context-engineering.md)
