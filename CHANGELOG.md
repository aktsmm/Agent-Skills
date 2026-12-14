# Changelog

## 2026-12-14

### Renamed (names swapped)

The names of two workspace skills were swapped so that each name matches its scope. `project-workspace` now means something different from before.

| Old name | New name | Scope |
| --- | --- | --- |
| `project-workspace` | `poc-workspace` | Single-topic PoC, validation, investigation, or comparison folders |
| `customer-workspace` | `project-workspace` | Ongoing customer accounts and internal projects / V-Teams (inbox, minutes, actions, workstreams) |

- If you installed the old `project-workspace`, reinstall it as `poc-workspace`; updating in place would silently give you the ongoing-operations skill.
- `project-workspace`: adds a Customer vs Internal PJ / V-Team workspace type (no customer-sharing restrictions for internal work). The old trigger words "customer workspace" and "顧客ワークスペース" still work. The `Initialize-CustomerWorkspace.ps1` and `Test-CustomerWorkspaceSetup.ps1` scripts keep their names for compatibility.
- `poc-workspace`: keeps the triggers "PoC ワークスペース" and "検証フォルダ".

## 2026-12-04

### Renamed

Names now follow `output-role`. Old folder names no longer exist.

| Old name | New name |
| --- | --- |
| `powerpoint-planning` | `deck-plan` |
| `repurpose-deck-from-reference` | `deck-brand` |
| `explainer-video-generic` | `video-explainer` |
| `context-to-video` | `video-context` |
| `release-hype-video` | `video-hype` |

- `deck-plan`: adds the trigger "スライドの骨子を考えて", an outline sign-off step and guardrails, and states what it is not for by the work involved.
- `deck-brand`: merges building on a template (Mode A) with borrowing an existing deck's look (Mode B); adds `scripts/inspect_reference.py` and `scripts/deck_helpers.py`.
- `video-explainer`, `video-context`, `video-hype`: names and display names only; the descriptions now say which work each one is not for.

### Added

- `deck-motion`: storyboard, production brief, HTML deck and an editable `.pptx` with native animations and Morph transitions (CC BY-NC-SA 4.0).

### Changed

- Skills no longer name other skills in `SKILL.md` or `references/` for the renamed deck skills; boundaries are written by the work involved.
