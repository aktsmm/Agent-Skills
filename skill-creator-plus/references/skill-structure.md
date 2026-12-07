# Skill Structure

Anatomy: `SKILL.md` (frontmatter + body, required) plus optional `scripts/` (deterministic or repeatedly rewritten code, run without loading into context), `references/` (on-demand documentation), and `assets/` (files used in output, not loaded). Only the frontmatter `name` and `description` are read for routing; the body loads after the skill triggers.

## Bundled Resources

- **scripts/**: when the same code is rewritten repeatedly or deterministic reliability is needed (e.g. `verify_flow.py` for state assertions after UI or CLI workflows).
- **references/**: information lives in ONE place only. For files over ~10k words, put grep search patterns in SKILL.md.
- **assets/**: templates, images, icons, boilerplate used in final output.
### Config and Local State

Use structured state only when it is part of the workflow contract.

- **Config**: `config.json` for user-specific defaults such as channels, environments, output folders, or deployment targets
- **Run logs**: append-only logs for recurring workflows that need delta-only output or previous-run awareness
- **Avoid**: secrets, personal data, machine-specific absolute paths, and session transcripts

If config is missing, the skill should ask only for the missing setup value and then continue.

## What NOT to Include

Do NOT create extraneous documentation: README.md, INSTALLATION_GUIDE.md, CHANGELOG.md, QUICK_REFERENCE.md.

## Progressive Disclosure

Skills use a three-level loading system:

| Level       | Location    | Size        | Loaded When         |
| ----------- | ----------- | ----------- | ------------------- |
| 1. Metadata | Frontmatter | ~100 words  | Always              |
| 2. Body     | SKILL.md    | < 150 lines | When skill triggers |
| 3. Details  | references/ | Unlimited   | On demand           |

Organize references by domain or variant (e.g. `references/aws.md`, `references/gcp.md`) so only the relevant file is read. Keep references one level deep from SKILL.md; for files over 100 lines, include a TOC at the top.
