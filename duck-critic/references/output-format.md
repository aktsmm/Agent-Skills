# Output Format

Use this format for the final reconciled review.

## Route Values

Use these route values as the SSOT for `Route Used`.

| Route                     | Use When                                                             |
| ------------------------- | -------------------------------------------------------------------- |
| `native-rubber-duck`      | GitHub Copilot CLI native Rubber Duck actually ran.                  |
| `fallback-custom-agent`   | An existing custom reviewer agent handled the critique.              |
| `fallback-subagent`       | A forked subagent or isolated reviewer context handled the critique. |
| `fallback-separate-model` | Another model session was used manually.                             |
| `manual-critic-packet`    | No tool route exists and only a reusable packet was prepared.        |

```markdown
**Route Used**
`native-rubber-duck | fallback-custom-agent | fallback-subagent | fallback-separate-model | manual-critic-packet`

**Critic Model**
`<exact model string>` — `<family>` — `different-family | same-family | self-review`

**Checkpoint**
`plan | mid-implementation | tests | retry-after-failure | hard-to-reverse-decision | post-change`

**Rounds**
`<N> round(s)` — `stopped on PASS | accepted PASS_WITH_NOTES | max-rounds fail-safe | critic unusable (BLOCKED) | 0 rounds (critic skipped)` — blocking per round: `<n1>, <n2>, ...` — discarded dispatches: `<n>`

**Verdict**
`PASS | PASS_WITH_NOTES | NEEDS_CHANGES | BLOCKED`

**Blocking Issues**

- None found.

**Non-blocking Issues**

- None found.

**Suggestions**

- None.

**Rejected/Low-signal Notes**

- None.

**Next Actions**

- Concrete action 1.
```

## Rules

- One report per checkpoint: a feature that gated its plan and then its implementation ran two loops; name the checkpoint and report each loop's own rounds and blocking counts.
- Always report rounds, why the loop stopped, and the blocking count per round (the only auditable justification for running past the 3-round fail-safe). Count only rounds that returned a blocking count; report discarded dispatches separately.
- On `0 rounds`, put `not applicable — critic skipped` in Critic Model and Checkpoint and give the one-line reason. Never invent a model string. A skipped critic is not `BLOCKED` (the loop tried and could not evaluate).
- Report the exact model string the critic actually ran on plus its family. If it ended up `same-family` or `self-review`, say so. If no model was passed, the producer's model was inherited: `same-family`. See [model lanes](./model-lanes.md).
- If the loop stopped on the max-rounds fail-safe, list the unresolved blocking findings under Blocking Issues. Blocking issues first; `None found` for empty sections; keep findings short.
- Include file paths only when the reviewer actually inspected those files. For fallback routes, say the output is Rubber Duck-equivalent, not native.

## Verdict Guide

These four values are the **producer's** verdict for the whole loop, decided during reconcile. They are not a vocabulary for the critic: a critic reports findings and a blocking count, and anything it offers as an overall grade is mapped, not copied. See [reviewer rubric](./reviewer-rubric.md) for the label discipline.

| Verdict           | Meaning                                                                            |
| ----------------- | ---------------------------------------------------------------------------------- |
| `PASS`            | No blocking or meaningful non-blocking issues found.                               |
| `PASS_WITH_NOTES` | No blockers, but at least one non-blocking issue or suggestion matters.            |
| `NEEDS_CHANGES`   | At least one blocking issue must be addressed before proceeding.                   |
| `BLOCKED`         | The critic cannot evaluate because required context, tools, or access are missing. |
