# Skill Creation Process

## Archetype Check

Check that the skill fits one primary archetype (library/API reference, product verification, data fetching/analysis, business process automation, scaffolding/templates, code quality/review, CI/CD, runbook/debugging, infrastructure operations). If it straddles several, split it or choose another primitive before adding scope.

## Planning Reusable Contents

Collect 2-3 concrete usage examples and the phrases a user would say. For each, capture the non-obvious gotchas from past failures and decide how success is verified (real state, not exit codes). Prefer code or structured files when they reduce repeated reasoning: `scripts/` for deterministic steps and assertions, `references/` for gotchas/schemas/command maps, `assets/` for templates, `config.json` for user-specific setup, append-only logs only when earlier runs are part of the workflow contract. Describe optional external capabilities generically (not by another skill's name), with a fallback when missing.

## Initializing the Skill

Before creating a self-authored Skill, confirm the target license profile and
display attribution. `CC BY-NC-SA 4.0` is a candidate, not an implicit CLI
default. Preserve upstream license and notice evidence for third-party or
derivative work.

Run `init_skill.py` for new skills:

```bash
scripts/init_skill.py <skill-name> --path <output-directory> \
	--license-profile cc-by-nc-sa-4.0 --author-attribution "Example Author"
```

The script creates a minimal self-authored target:

- Generates `SKILL.md`, `LICENSE.txt`, and `skill-license.json`
- Requires an explicit target profile and display attribution
- Creates no Python or placeholder resource files unless requested

Use `--with-python-helper` only when the target needs a Python helper. Use
`--with-resources` only when starter reference and asset folders are useful.
The initializer does not import third-party or derivative material; preserve
its provenance and notices manually before packaging.

## Implementing

Build the planned resources, run the scripts to test them, and delete unused starter files. Write SKILL.md in imperative form.

## Packaging

```bash
scripts/package_skill.py <path/to/skill-folder>
# Optional: specify output directory
scripts/package_skill.py <path/to/skill-folder> ./dist
```

Use packaging only when producing a distributable `.skill` archive. It is not
required for a natural-language-only Skill authoring pass.

The script:

1. **Validates** - YAML format, naming, structure, description quality
2. **Packages** - Creates `.skill` file (zip with .skill extension)

## Iterate

Update from observed misses; prefer one precise gotcha or verification helper over broad reminders. Any usage log must be append-only and minimal, with no full prompts, secrets, personal or customer data, or machine-specific paths.
