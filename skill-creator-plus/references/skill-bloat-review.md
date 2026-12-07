# Skill Bloat Review

Checklist for deciding whether a SKILL is growing by useful depth or by append-only accumulation.

## Review Order

Use this order every time:

1. Delete
2. Merge
3. Move to references
4. Add only what is still missing

## Triage Buckets

### Delete Candidates

- Stale guidance tied to old tool names or workflows
- Repeated best practices already stated elsewhere in the same SKILL
- Session-specific notes that are not reusable
- Long examples that do not change behavior
- Text a capable model already knows: standard API/library tutorials, install steps, textbook best practice. Keep fast-changing product or platform specs until verified stale

### Merge Candidates

- Two sections expressing the same rule with different wording
- Separate tables that should be one decision table
- Repeated warnings that belong under one principle
- Multiple mini-checklists that can become one review gate

### Move Candidates

- Sections longer than roughly 40-50 lines
- Large examples, schemas, command catalogs, or recipes
- Long external link lists
- Markdown-linked catalogs inside always-loaded entry files such as `copilot-instructions.md` or `AGENTS.md`
- Variant-specific guidance that not every invocation needs
- Repo-global instruction files that started absorbing domain-specific workflow detail

### Add Candidates

Only after the above: missing trigger guidance, a decision point users repeatedly get wrong, or a reference that cuts main-file token cost.

## Bloat Signals

- New sections are appended without rewriting old ones
- The same concept appears in three or more places
- Main SKILL reads like a knowledge dump instead of an operating guide
- References exist, but detail still stays inline in SKILL.md
- Line count grows while the core workflow becomes harder to find
- A workspace entry file such as `copilot-instructions.md` starts acting like a full operations manual
- Persona rules, routing rules, and domain workflow rules are mixed in one always-loaded file
- An always-loaded entry file becomes a Markdown-linked directory of rules, agents, or docs
- A wide table reference looks huge because a formatter pads cells to align columns. Measure with runs of spaces collapsed before deciding to split: one case dropped from 58k to 19k characters with identical content. Compact the padding (verify equality ignoring whitespace) and exclude that file from the formatter, otherwise the next save re-expands it

## Hard Line Limits

Some skills ship a validator that hard-enforces the SKILL.md line count (for example, a `scripts/validate_*.py` with a ~150-line cap). When adding several new sections would blow past the cap:

- Do not silently delete existing sections to make room
- Compress the added block into a single summary table with `references/<detail>.md` pointers, instead of expanding each new subsection inline
- Run the validator before choosing between subsection expansion and table form; discover the ceiling first, not after writing 200 lines
- Keep row ordering aligned with the load order the reader will follow (approval → autonomy → fallback → blocker gate → persistence, etc.)
- Reserve a small buffer (5–10 lines) for future rows so the next reflection does not require another restructure

## SSOT Externalization

When a section that lists hard rules, invariant items, or blocking gates keeps growing, expanding it inline pushes SKILL.md over the cap and creates duplication risk. Prefer externalization:

- Move the authoritative list to a `references/*.md` file (typically the same file that defines the domain, e.g. `references/review-gates.md` for blocking gates, `references/defaults.md` for hard rules)
- Leave one short paragraph in SKILL.md that names the concept and points to the reference. Two or three sentences is enough
- Never duplicate the list in both places; other references consume the SSOT via a see-also link, not a copy
- When the SSOT changes, only one file needs updating; consumers stay valid automatically
- This trades SKILL.md surface visibility for durability. Only externalize items the reader can safely follow a link for. Keep 5–7 core row concepts inline as the operating table

Example: a skill with a 150-line cap keeps its hard rule list, blocking gate list, and default catalog each as SSOT in one references file, with a 3-line pointer in SKILL.md.

## Keep vs Move

| Keep in SKILL.md                  | Move to references/     |
| --------------------------------- | ----------------------- |
| What the skill is for             | Deep recipes            |
| Trigger conditions                | Large tables            |
| Core workflow                     | Implementation variants |
| Misuse-prevention decision points | Long examples           |
| Minimal review gates              | Link collections        |

Moving detail out does not mean skipping the entry. For every reference that carries a capability users can ask for, keep its trigger words (`description` / `When to Use`) and one Key References row in `SKILL.md`; without them the reference is never loaded. The entry cost is one line, so entry size is not a reason to defer that link. The Entry File Note below covers always-loaded files, which still take only a one-line pointer.

## Entry File Note

For always-loaded entry files such as `copilot-instructions.md` and `AGENTS.md`, a Markdown-linked index is bloat even when the line count looks fine; prefer a one-line pointer to `instructions/`, `README`, or `docs`.

## Semantic Preservation

- Compare scope, permissions, requirements, prohibitions, exceptions, and verification or stop conditions before and after edits. State applicability within rules; later steps must not silently override routing or constraints.
- Compare decisions for applicable normal, exception, and stop cases. Separate authorized behavior changes from compression; retained keywords alone do not prove equivalence.
- Treat character and line counts as cost indicators, not proof of quality. Review short assets too; preserve explicit validator limits without deleting non-obvious requirements just to meet them.

## Bulk Review

When trimming many skills at once:

- Split owned files so delegates never overlap; each prompt states the keep criteria (safety gates, environment-specific gotchas, verification/recovery conditions, executed scripts) and forbids git writes.
- Pre-audit saving estimates are provisional; decide delete/keep only after reading each full file.
- After deleting or renaming a reference file, search the skill for its name and fix or drop the entry link. Scan added lines for other skills' names, secrets and absolute paths.
