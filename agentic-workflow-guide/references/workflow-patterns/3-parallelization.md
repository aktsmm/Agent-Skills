# Pattern 3: Parallelization

**Execute independent tasks simultaneously**

> Back to [overview.md](overview.md)

Use for independent tasks (sectioning) or several independent judgments on the same input (voting).

## VS Code Copilot: Parallel Subagent Calls

With `agent/runSubagent`, an orchestrator can run multiple calls in one turn and waits for all results. Agents have separate contexts but share the file system, terminal, and COM session.

On Agent Host (Copilot CLI harness), issue several `task` calls (`agent_type`, `prompt`) in one block, or use `mode: background`; the pseudo-code below uses the Local harness `runSubagent` form.

### Safety Requirements

Before each dispatch or retry, check overall and per-role limits. Count running attempts, including unconfirmed cancellations. Reserve slots as calls start and queue excess work until slots free up.

Check each batch for conflicts:

| Condition              | Check                                         | Example                      |
| ---------------------- | --------------------------------------------- | ---------------------------- |
| **No file conflict**   | Each agent writes to different output files   | A→file1.json, B→file2.json   |
| **No COM conflict**    | At most one agent uses COM (e.g., PowerPoint) | Only Build agent opens .pptx |
| **No data dependency** | Agents don't read each other's outputs        | A doesn't need B's result    |

### Implementation Pattern

```text
# Run these calls together only if all three fit. Otherwise queue the rest.
runSubagent(agentName: "Review",          description: "Review: MCP verification",  prompt: "...")
runSubagent(agentName: "Build PPTX",      description: "Build: slide insertion",    prompt: "...")
runSubagent(agentName: "Notes Generator", description: "Notes: speaker notes",      prompt: "...")
# Then verify every output (Gate below) before the next step.
```

Document parallelization safety in the Orchestrator's step as a table of Agent / Input / Output / COM / Conflict.

### Gate Pattern (Wait for All)

After parallel execution, use a Gate to verify all agents completed:

```
Gate: All parallel agents completed
  - [ ] Agent A output exists and is valid
  - [ ] Agent B output exists and is valid
  - [ ] Agent C output exists and is valid
  → PASS: proceed to next step
  → FAIL: identify which agent failed, retry only that one
```

Wall-clock time drops from `sum(A, B, C)` toward `max(A, B, C)`; measure before claiming a speedup.

### Anti-Patterns

| ❌ Anti-Pattern                                       | ✅ Correct Approach                  |
| ----------------------------------------------------- | ------------------------------------ |
| Two agents writing to same file                       | Separate output files per agent      |
| Two agents using COM simultaneously                   | Only one COM agent in parallel group |
| Agent B reads Agent A's output                        | Sequential execution, not parallel   |
| Parallel agents using `execute/runInTerminal` at once | Stagger or isolate terminal usage    |
