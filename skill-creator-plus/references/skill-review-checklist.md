# SKILL.md Review Checklist

Checklist for reviewing and improving SKILL.md files.

## Quick Check

```markdown
- [ ] SKILL.md is under 150 lines? (GitHub guideline: "2 pages or less")
- [ ] Frontmatter has name + description?
- [ ] Self-authored skills have confirmed license + `metadata.author`?
- [ ] Description clearly states WHEN to use (trigger conditions)?
- [ ] Manual-only skill (`disable-model-invocation: true`) has a concrete `argument-hint`?
- [ ] Detailed content moved to references/ (Progressive Disclosure)?
- [ ] Every reference users can ask for is reachable from SKILL.md (Key References row, plus trigger words in `description` / `When to Use`)? A reference with no entry link is never loaded.
- [ ] Self-contained? Knowledge is bundled, not just linked to workspace files that break when copied elsewhere? No other skill is named or used as SSOT?
- [ ] Every script, path, and CLI flag mentioned in SKILL.md exists in the skill and matches the script's argument parser?
- [ ] references/ reviewed too, not only SKILL.md? Stale facts and duplication accumulate there.
- [ ] Compression preserves decisions, not just keywords? Apply [semantic preservation checks](skill-bloat-review.md#semantic-preservation).
- [ ] No README.md or auxiliary docs in skill folder?
- [ ] The skill fits one primary archetype, or the split is intentional?
- [ ] Non-obvious gotchas are captured where they affect correctness?
- [ ] Success can be verified by scripts, assertions, artifacts, or explicit checks?
```

## Size & Structure

### Line Count Target

| Status      | Lines   | Action                   |
| ----------- | ------- | ------------------------ |
| ✅ Good     | < 150   | Maintain                 |
| ⚠️ Warning  | 150-300 | Consider splitting       |
| ❌ Too Long | > 300   | Must split to references |

### Progressive Disclosure

See [skill-structure.md](skill-structure.md#progressive-disclosure). A reference moved out of SKILL.md with no link or trigger words is never loaded: keep one Key References row plus trigger words in `description`.

## Content Quality

### Frontmatter

`name` and `description` required (description answers what it does and when to trigger it). Self-authored skills also need `license` and `metadata.author` (`<author> (<profile-url>)`).

### Body Structure

`# Title` matching the skill name, `## When to Use` (brief triggers), core workflow, and `## References` links when applicable.

### Gotchas and Verification

High-signal skill content is usually specific failure avoidance, not obvious process narration.

Check for:

- common field-name mismatches, API quirks, stale state, or misleading success responses
- verification steps that inspect real state, not just command exit codes
- scripts or assertions for fragile workflows such as UI flows, deployments, data pulls, or interactive CLIs
- setup state such as `config.json` when a missing channel, environment, or destination should trigger a user question
- bundled Office assets, especially `.pptx`, are inspected inside the ZIP package (`docProps/custom.xml`, `docProps/core.xml`, slides, notes), not only by visible slide text; remove sensitivity labels, personal emails, author names, tenant IDs, and local paths before public or reusable skill packaging

## Common Issues

- **SKILL.md too long** (>300 lines): move sections over ~50 lines to `references/{name}.md` and leave a summary + link; variants and domain schemas get their own file.
- **Vague description or missing triggers**: add file patterns (`.pdf`, `.agent.md`), task keywords, and context conditions, not only what the skill is.
- **Duplicate content** between SKILL.md and references: one place only; procedure in SKILL.md, detail in references.
- **Obvious guidance without gotchas**: replace generic advice with specific failure avoidance, e.g. a UI success banner appears before backend processing finishes; two systems expose similar identifiers so name the canonical join key; append-only history tables need an explicit active-row rule.

### Not Self-Contained (Hidden Dependencies)

**Symptoms:** Skill works in source repo but breaks when copied / synced elsewhere. Hard reference to a sibling skill, workspace file outside the skill folder, env-specific path (`<local-path>\...`), customer name, tenant ID, or `~/.copilot/skills/...` link.

**Allowed:**

- Skill names as plain strings only in catalogs, registries, or denylists. For routing boundaries, describe the out-of-scope work generically instead of naming another skill.
- Links to files **inside the skill folder** (`./scripts/`, `./references/`, `./assets/`).

**Not allowed:**

- `../other-skill/...` links
- Naming another skill in the description, "When NOT to use", or Related Skills, or delegating rules to another skill as SSOT. Inline the few rules the skill needs instead.
- Hardcoded self paths such as `.github/skills/<this-skill>/scripts/...`; use `<skill-dir>/...` or a path relative to the file
- Absolute paths (`D:\...`, `/Users/...`)
- Customer / tenant / personal identifiers without abstraction (use `<placeholder>`)
- "See instruction X in the workspace" without bundling the content here

**Fix:** Bundle the knowledge into `references/` or `scripts/`. Abstract env-specific values to placeholders or arguments. Keep registry-style references as strings, but ensure the skill itself runs without them.

## Review Output

Report: line count, frontmatter/trigger validity, primary archetype, progressive disclosure and reference links, duplicates, specific gotchas, explicit verification path, baseline validation record (helper/package commands only when relevant), then numbered action items.
