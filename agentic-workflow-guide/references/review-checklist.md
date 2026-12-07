# Review Checklist

Review checklist for agent workflows. Mark items ✅/❌ after design and resolve ❌ before approval. Rationale: [design-principles.md](design-principles.md).

## Anti-Pattern Quick Reference

| Anti-Pattern     | Problem                                                            | Solution                                                                           |
| ---------------- | ------------------------------------------------------------------ | ---------------------------------------------------------------------------------- |
| God Agent        | All responsibilities in 1 agent                                    | Split with SRP                                                                     |
| Context Overload | Passing excessive unnecessary info                                 | Minimize with ISP                                                                  |
| Silent Failure   | Ignoring errors and continuing                                     | Stop immediately (Fail Fast)                                                       |
| Infinite Loop    | Loops without termination                                          | Set maximum iterations and a timeout                                               |
| Hallucination    | Fabricating unverified info                                        | Source verification (see Hallucination Check)                                      |
| False Negative   | Treating "no results" as "empty"                                   | Re-query with explicit params                                                      |
| Unmeasured Gate  | Promoting a detection rule to a blocking gate without measuring it | Measure precision on the real corpus first; keep low-precision signals report-only |

---

## Quick Check (5 minutes)

```markdown
- [ ] Is an agent really the right primitive for this problem?
- [ ] Is each agent focused on a single responsibility, with errors detected and stopped immediately?
- [ ] Is it divided into small steps, each verifiable? Any possibility of infinite loops?
- [ ] Are deterministic steps offloaded to scripts / IR / hooks instead of LLM loops? (Deterministic Offload)
- [ ] Are authored fields/tools checked against the destination schema/inventory, separately from runtime names and CLI success, without using `target` or all-tool grants just to silence warnings? (Harness Hygiene)
- [ ] Are sub-review / sub-agent findings (file sizes, line ranges, duplication claims, missing sections) verified against the actual code by grep / read before being acted on? (Sub-Review Verification)
- [ ] Do delegated workers distinguish `executed with 0 results` from `not run`, `blocked`, and `failed`?
- [ ] Before a new detection rule becomes a blocking gate, was its precision measured against the real corpus, and were low-precision signals demoted to a report-only lane? (Measured Gate)
- [ ] If scheduled execution references a local runtime asset, are the live binding and fallback snapshot both checked for drift?
- [ ] If current state shares a file with history, is current state parsed from explicit schema boundaries rather than whole-file keyword search?
- [ ] When an agent's inline output schema is deduplicated into a pointer, does the agent still return the same typed object (keys and types, not a prose placeholder), and does each shared schema have one named SSOT? (Contract Pointer)
```

---

## agent Check (Orchestrator-Workers)

If the orchestrator doesn't spawn workers, check these. Tool names: [agent-guide.md](agent-guide.md#what-is-agent).

```markdown
- [ ] Is delegation exposed and permitted in this harness? (Local: `agent` / `agent/runSubagent`; Copilot: native `task`; Claude Code: discover current tool)
- [ ] Are tool entries and body references valid in the destination harness? Unsupported VS Code IDs are not proof of missing tools; Copilot `agents:` is not a child allowlist. (`#tool:agent` is a Local example, not portable syntax)
- [ ] Are instructions MANDATORY ("MUST use") not permissive ("can use"), and is the orchestrator told NOT to do worker tasks itself?
- [ ] Does each agent call have a complete prompt (output format, constraints/scope, reasonable return size of 1-2k tokens)?
- [ ] ❌ Assuming parallel sub-agent execution without checking the harness (see [deep-agent-patterns.md](deep-agent-patterns.md#parallel-execution))
- [ ] ❌ Local `agents:` without the `agent` tool, or relying on that unsupported list to restrict Copilot children
- [ ] ❌ Nested sub-agent calls without `chat.subagents.allowInvocationsFromSubagents` (VS Code Local: off by default, max depth 5)
```

---

## Hallucination Check

```markdown
- [ ] Does every claim have a verifiable source; are all URLs real and accessible; are dates, numbers, and statistics from official sources?
- [ ] Is a mechanical `PASS` claimed only at the granularity the gate actually inspected, naming the gate that produced it?
- [ ] Is "probably" / "likely" / "possibly" used as fact? Are knowledge gaps filled with assumptions, non-existent docs, or fake URLs/paths?
- [ ] Correct behavior: return status=not_found when information is unavailable, state "not explicitly documented" for uncertain info, ESCALATE to the user when verification is impossible
```

---

## Detailed Check

### Frontmatter Hygiene

Missing-field checks alone are insufficient.

```markdown
- [ ] Are required fields checked by file type and harness, without requiring optional `applyTo` (which has no default pattern)?
- [ ] Are unsupported properties verified against current docs/schema, not inferred from absence in a summary table? Is there a mechanical scan for both missing and unsupported keys?
- [ ] If repo-local authoring rules conflict with the platform support matrix, is that drift called out before bulk edits?
- [ ] Does diagnostic evidence include unknown-tool Hints, or explicitly leave that UI check unverified when only errors/warnings were retrieved?
- [ ] Do immutable-definition smoke cases preserve approval, no-rerun and read-only transitions, with the exact output schema and same-file post-write read-back verified where applicable?
- [ ] For `.prompt.md`, is `tools:` omitted unless the prompt deliberately needs an allowlisted tool set, and does a prompt referencing an agent avoid overriding that agent's tools accidentally?
- [ ] Before narrowing or moving an instruction's `applyTo`, was the whole instruction read, and was each rule checked against the files that would stop loading it?
```

### Deterministic Offload

Detect agent steps that should be deterministic code; agent-only loops cost tokens, latency, and hallucination risk.

```markdown
- [ ] Does an agent's responsibility include extract / count / validate / diff / format / parse / lint?
      → Offload to a script (regex / parser / JSON schema validator), keep the agent for judgment only
- [ ] Does an agent procedure drive a UI or manual route for work that an existing script / CLI already performs, or contradict the SSOT instruction's script route?
      → Make the script the primary path, keep the UI steps as reference only, and align the agent's tools and permissions with it
- [ ] Are LLM generation and deterministic transformation packed into the same agent, or is LLM output consumed directly without an IR + script gate?
      → Insert an IR boundary and validator (see workflow-patterns/ir-architecture.md)
- [ ] Is an LLM called inside a loop whose body is effectively a pure function?
      → Replace the loop body with deterministic code
- [ ] Does the workflow say "verify visually" or "check consistency" where a script could compare values?
      → Replace with a script gate that fails fast on mismatch
- [ ] Are rules that can be enforced by hook / pre-commit / CI delegated to an agent at runtime?
      → Move enforcement to a hook (see hooks-guide.md)
- [ ] Does a deterministic state change rebuild or duplicate an existing scheduler / service / config without inspecting ownership and current settings?
      → Read current state, mutate only the required field through a direct API/CLI, then read back authoritative live state
```

### SSOT and Fail-Fast

```markdown
- [ ] Is the same information defined in only one place? Are central rules (AGENTS.md, shared config) propagated to each worker `.agent.md`, and are all referencing files updated together when one changes?
- [ ] When a current schedule or config changes, are executable policy, prerequisites, tests, and current docs synchronized without rewriting historical evidence or stable analytics keys?
- [ ] Do relative links, `#anchor`s, and prose pointers (`section N` / `セクション N` / `§N`) resolve to an existing file **and an existing heading in it**?
- [ ] Does each `SSOT is X` chain terminate at a file that holds the definition, instead of forwarding back to the caller? Do cross-file references use the standard format ([design-principles.md](design-principles.md#ssot-implementation-patterns))?
- [ ] When an entry delegates its rubric, is the fix applied to the binding rubric rather than to the entry's own fallback checklist?
- [ ] Are structural faults (missing artifacts, unmapped inputs, renamed bindings) detected before work starts?
- [ ] If `0 new items` is a valid outcome, is that state shown separately from the latest published artifact date so normal no-op runs do not look stale?
- [ ] Is a retry safe? For Issue/PR-driven automation, does retry logic reuse existing queue artifacts, and are stale blocker labels / request Issues cleaned up or safely resumed under explicit conditions when no open PR remains?
```

### Scale & Safety

```markdown
- [ ] Human confirmation before high-risk operations; maximum iteration count and timeout set; recovery procedures defined
- [ ] For asynchronous or eventually consistent operations, does the workflow distinguish **request accepted** from **operation completed**?
- [ ] If completion is blocked by platform retention, locks, quotas, or pending background operations, is the state reported as `blocked` / `waiting` with the next check condition instead of `done`?
- [ ] Are temporary terminals, tasks, dev servers, watchers, browsers, emulators, and local APIs stopped after verification (or the reason and stop procedure reported)? Are scratch files, temporary tasks, generated logs removed or explicitly kept with rationale?
- [ ] Sensitive information handled appropriately, minimum permissions, audit logs collectable
```

### Related File Simplicity

```markdown
- [ ] Is information duplicated across multiple files; is there orphaned documentation no longer referenced?
- [ ] Are scripts single-task, free of duplicate functions, tested and working?
- [ ] Is there copy-pasted prompt text that should be templated?
- [ ] Is the total number of files reasonable (<15 for most workflows)?
```

---

## Always-Loaded Entry Smells

- **Instruction elevation**: strong imperative wording in an always-loaded entry promotes the catalog, reference list, workflow map, or rule inventory below it into the conversation's priority layer.
- **Entry budget**: always-loaded entries hold only conversation boundaries and minimal guardrails; move catalogs, detailed procedures, and broad reference lists to docs, README, or task-specific assets.
- **Runtime boundary**: review assets improve design quality; default conversational behavior is controlled by always-loaded entries.
- **Casual input safety**: greetings, short Q&A, and numeric-only replies are not force-routed into task intake unless the task context is explicit.

---

## SSOT & View/Master Duplication

- The same table/logic should appear in one file only; definitions referenced from other files carry an SSOT marker as a relative link. ❌ Same task table in both DASHBOARD.md and active.md; ❌ rules duplicated in 3+ files; ❌ "Copy this section" instructions.
- Dashboard/view files contain links only; master files are designated SSOT; archive files have clear completion criteria.

## API/Tool Query Check

Prevent false assumptions from incomplete results.

- ❌ "No meetings found" → "Calendar is empty": re-query with specific date/criteria.
- ❌ Week-range query without day-by-day verification: query each day individually for multi-day ranges.
- ❌ Outputting without confirming the user's preferred format.
