---
name: skill-creator-plus
description: Create or review a reusable skill (SKILL.md) that packages a workflow, and decide whether the request should be a skill instead of a prompt, instruction, agent, or hook. Use when creating a new skill, extracting a workflow from a conversation, updating an existing skill, reviewing SKILL.md quality, or fixing weak skill triggering. Triggers on "create skill", "/create-skill", "new skill", "review skill", "fix skill trigger", "SKILL.md", "スキル作成".
argument-hint: "作成するスキルの目的、または見直すスキルと確認点。任意で呼び出し例、同梱資料、対象環境"
user-invocable: true
license: Apache-2.0
metadata:
  author: yamapan
---

# Skill Creator+

Design and review reusable skills that trigger reliably and stay lean.

## Decision Flow

Start by deciding whether the user really needs a skill.

| Need                                                                                               | Use              |
| -------------------------------------------------------------------------------------------------- | ---------------- |
| Reusable multi-step workflow with bundled scripts, references, or templates                        | **Skill**        |
| Single focused slash task with parameterized input (Local harness only; deprecated for Agent Host) | **Prompt**       |
| Always-on or file-scoped guidance                                                                  | **Instruction**  |
| Persona, tool restrictions, delegation, or handoffs                                                | **Custom Agent** |
| Deterministic enforcement or lifecycle automation                                                  | **Hook**         |

If the answer is not **Skill**, stop and create the right primitive instead.

> 上表は「skill にすべきか」の即時ゲート。

→ **[references/customization-primitives.md](references/customization-primitives.md)** for the full selection guide

## When to Use

- **Create skill**, **/create-skill**, **new skill**, **review skill**, **fix skill trigger**, **SKILL.md**, **workflow**, **スキル作成**
- Creating a new skill from scratch
- Extracting a repeated workflow from a conversation, incident, or checklist
- Updating or refactoring an existing skill
- Reviewing existing SKILL.md files
- Deciding whether a customization should be a skill before authoring it

## License And Validation Gate

Classify the target before creating or changing it: **self-authored**,
**third-party**, or **derivative**. A self-authored target uses independent
content; copying this Skill's prose, code, templates, or notices makes it a
derivative and requires preserved upstream evidence.

For a new self-authored Skill, propose `CC BY-NC-SA 4.0` as a candidate, show
the exact display attribution, and get confirmation. Do not silently copy this
Skill's Apache-2.0 license into the target. Preserve an existing or upstream
license when updating or importing.

Use the [target license profiles](references/target-license-profiles.json) and
[validation lanes](references/validation-lanes.md). Baseline review is always
required; Python helpers and packaging are conditional.

### Gotchas

- `init_skill.py --path` takes the **existing parent directory**; the target becomes `<path>/<skill_name>`. Passing the skill directory itself nests a duplicate.
- Three artifacts are generated: `SKILL.md`, `LICENSE.txt`, `skill-license.json`.
- `quick_validate.py` compares `LICENSE.txt` **content exactly** against the rendered template and requires `metadata.author` to equal `authorAttribution.value` character for character. Never hand-edit `LICENSE.txt`; regenerate it with the tool and copy the result over.
- **A passing gate proves consistency, not correctness.** The manifest hashes whatever the template rendered, so a broken template yields a broken notice that still validates. Read the rendered `LICENSE.txt` once after scaffolding.
- Classification turns on whether the **source** is independently authored, not on the act of copying. Reusing your own material stays `self-authored`; `PROVENANCE.md` and `upstreamAttributions` are required only for `third-party` and `derivative`.
- A Skill with no `skill-license.json` is treated as legacy and skips the content comparison, so repairing a shared template does not invalidate older Skills. Skills that do have a manifest fail with `profile snapshot disagrees` after a template change: re-render `LICENSE.txt` and the profile snapshot (self-authored) or refresh only the snapshot (derivative) with the toolchain.
- When importing a Skill into another repository, regenerate `LICENSE.txt` and `skill-license.json` with **that** repository's toolchain. The manifest pins the template hash, so a copied pair fails validation there.
- Before uploading to Microsoft 365 Agent Builder (Preview, Frontier-only), desk-check against the documented limits: 8 skills per agent, zip 50 MB, `SKILL.md` under 20,000 characters, directory depth 3, 350 files, scripts only `.py .js .mjs .cjs .ts .mts .sh .bash` (no `.ps1`) with no network or installs in the sandbox. `package_skill.py` nests files under `<skill_name>/` while the documented example has `SKILL.md` at the zip root; import of either layout is untested, so do not promise it. Source: learn.microsoft.com/microsoft-365/copilot/extensibility/declarative-agent-skills

## Core Principles

- **Discovery first**: the description is the routing surface; triggers must be explicit.
- **Integrate before add**: update, merge, or replace existing guidance before appending; drop session-specific text.
- **Right primitive and scope**: a skill is not a fallback for prompt/agent/instruction design; decide workspace vs profile before creating files.
- **Self-contained**: bundle knowledge into references/scripts; do not link to workspace files (instructions, memory, ledgers) that die when copied elsewhere, and do not name or delegate to another skill. Abstract env-specific values (paths, names) into args/config.

## Skill Structure

Keep routing and decisions in `SKILL.md`; put deterministic helpers in `scripts/`, on-demand detail in `references/`, and reusable outputs in `assets/`. References load on demand and are often never read, so any constraint that gates an irreversible action — allowlists, forbidden values, safety limits — stays inline in `SKILL.md` even when it reads like detail, with only its rationale in `references/`. See [Skill Structure](references/skill-structure.md), including excluded files.

## Creation Process

Choose primitive and scope, extract the reusable workflow and trigger phrases, plan resources, scaffold with `init_skill.py` when useful, implement, validate, and test real trigger prompts. Commands and archetype routing: [Creation Process](references/creation-process.md).

## Refactor Order

When improving an existing skill, use this order:

1. Delete unnecessary or self-evident text before shortening, only if normal/exception/stop decisions stay unchanged. Preserve evidence, nontrivial procedures, scope, required examples, metadata, approvals, unverified requirements and failure/recovery conditions; age alone does not obsolete history, and unsaved notes stay protected.
2. Merge duplicate rules
3. Move long detail to `references/`
4. Add genuinely missing guidance last

## Frontmatter and Triggering

Use the smallest viable frontmatter: `name`, `description`, and only behavior-changing optional fields. `name` must match the folder and `description` must include trigger conditions.

Count the YAML-decoded `description`, not its bytes or source lines. The Agent Skills limit is 1,024 characters. For the curated repo policy, run `python scripts/quick_validate.py --curated-description <skill-dir>` from this Skill's folder: up to 600 is recommended; 601–1,023 warns without failing; 1,024 or more fails.

Frontmatter details and silent failures: [references/common-pitfalls.md](references/common-pitfalls.md)

## SKILL.md Guidelines

Keep `SKILL.md` lean: <150 lines is good, >300 lines must split to references. Start `When to Use` with user phrases and push long examples / schemas / recipes to references. Detailed review criteria: [references/skill-review-checklist.md](references/skill-review-checklist.md)

## Key References

[primitive choice](references/customization-primitives.md), [structure](references/skill-structure.md), [creation](references/creation-process.md), [review checklist](references/skill-review-checklist.md), [bloat review](references/skill-bloat-review.md), [common pitfalls](references/common-pitfalls.md).

## Done Criteria

- [ ] Request is confirmed to be a skill, not another primitive; scope decided before file creation
- [ ] SKILL.md under 150 lines; frontmatter has name + description with trigger conditions
- [ ] Manually used skills (especially `disable-model-invocation: true`) have `argument-hint`; `user-invocable` set intentionally; optional fields only when they change behavior
- [ ] Details moved to references/ and each reachable from SKILL.md
- [ ] Self-Contained: no hard reference to other skills / workspace files; env-specific values (paths, customer names, tenant IDs) abstracted
- [ ] Review checklist passed
