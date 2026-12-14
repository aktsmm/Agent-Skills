# Changelog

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
