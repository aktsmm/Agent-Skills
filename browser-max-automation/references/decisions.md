## Decision Patterns

| Situation                                     | Action                                                                                                                                                  |
| --------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Flow or selectors are still unknown | Explore interactively with an available browser tool on an owned tab |
| A stable multi-step flow recurs a second time | Reuse or parameterize a saved script when repetition outweighs maintenance; for known bulk work, validate one item and script the rest on the first run |
| Snapshot returns a ref                        | Use normal click/type                                                                                                                                   |
| Element is visible but has no ref             | Confirm visually, then use evaluate or the relevant UI fallback                                                                                         |
| Element is not visible                        | Wait for a bounded readiness condition; preserve dirty forms and do not force interaction                                                               |
| Read-only tabular extraction                  | Keep navigation evidence, then return compact JSON from DOM evaluation                                                                                  |

For a profile or tenant mismatch, stop before using another identity. See [account and profile boundaries](instructions/profile-boundaries.md) for approved session handling.

### unsaved editor / draft タブを壊さない

Keep dirty editor tabs in place; use a separate clean work tab instead of navigating or reloading them. Never auto-accept Leave or discard changes.
CDP reporting `No dialog is showing` does not rule out a browser-chrome prompt. Native automation may invoke **Cancel/Stay only** when the owned browser process, selected-tab address, exact leave-site warning and enabled button uniquely match; otherwise stop. Never handle credential, permission or arbitrary dialogs this way.
After dismissal, verify the same target responds; preserved form values are not proof of saved settings. See [unsaved-form safety](instructions/unsaved-form-tabs.md) and [native recovery](instructions/cdp-recovery-and-context.md).

iframe、force click、file chooser、hidden input、evaluate+fetchは [UI Fallbacks](instructions/ui-fallbacks.md) を参照する。`force: true` は要素の実在と可視性を確認した後の最終手段とする。
