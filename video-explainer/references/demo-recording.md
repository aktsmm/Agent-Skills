# Building from demo recordings and real screenshots (pattern C)

Record the real product screen, then add callouts, highlight frames and narration.

## 1. Recording tips (for the user)

- Record in segments of about 2 minutes; some agents/uploaders cap attachments (often ~200 MB). Name them in order (`01_request.mp4`, `02_plan.mp4`, ...).
- Trim incidental waits. When elapsed time is evidence, keep real timing visible and identify other cuts or speed changes.
- If a take stalls, check what completed before retrying. Recover within the approved scope and recapture the intended path through its visible result. Keep incidental failures out of the lesson unless teaching recovery. If still blocked, mark the shot pending. Keep necessary permission decisions visible and mask credentials.
- Verify the active account and environment in each product, even in a shared browser. Close the profile panel and use demo data without personal names or customer details.
- Screenshots or recordings taken from a real environment: agree the masking scope with the owner in the brief (section 7), state the masking in the on-screen note, and keep unmasked originals out of the deliverable folder.

## 2. Read the clips

```bash
python "$S/scripts/clip_sheet.py" "$W/clips/*.mp4" --out "$W/sheets" [--warn-mb 200]
```

- Produces up to 24 timestamped frames per clip as `*_sheet.png`; open them with the agent's image viewer and note what happens when.
- Zoom into a range: `ffmpeg -ss START -to END -i clip.mp4 -vf fps=2,scale=960:-2 "$W/frames/%03d.png"`.
- `sheets/clips.json` lists duration, resolution and size.

## 3. Storyboard

- For each scene write: which clip, from which second to which second, at what speed.
- Name what viewers should notice (buttons, results, tools used) and plan a highlight frame + label for it.
- Label the mechanisms in viewer language (e.g. a knowledge-search tool -> "Searches the internal knowledge base").
- Call something a "demo" only if it is a real recording.

## 4. HTML

- Put clips in `$W/clips/` and register them in the scene's `media` (`from`, `start`, `rate`).
- In `draw`: `media(ctx, 'demo1', x, y, w, h)`, `focus()` for the area of interest, `chip()` / `bubble()` for labels. A side panel with 3-4 key points (clip 1400 px wide on the left) also works.
- Identify real recordings and distinguish screenshots or simulations where viewers might confuse them. Use a safe position clear of controls.

## 5. Replacing and fixing

- Re-recorded a part? Replace that clip, fix `src` and seconds, then re-synthesize only the changed lines (`synth` caches the rest).
- Long clips render slowly; pre-cut the part you use: `ffmpeg -ss START -to END -i in.mp4 -an -c:v libx264 -b:v 8M out.mp4` (use `libopenh264` if `libx264` is missing).

## 6. Rendering

`render.mjs mp4` converts each clip into an all-keyframe proxy (`.xvproxy/` next to it) and then renders frame by frame. Expect roughly 3x real time at Full HD when many clips are used.

## 7. Still screenshots of a real product

- **The mask scope is the owner's call; ask once in the brief.** Safe minimum: subscription/tenant IDs and personal account names or emails. Prompts, commands, tool output and resource/agent/chat names usually stay readable: in an AI-agent demo the prompt and commands are the content, and blurring every name made the screens useless. Mask more only when the audience must not see those names.
- Crop out private labels. If a selector matters, burn an opaque patch with a clearly fictional value over just the sensitive text. Leave the live setting unchanged. Script repeatable masks on the widest required view before deriving any crops or zooms. Keep raw sources outside deliverables. Inspect saved crops at full size and check cuts, mid-zoom and pullbacks for exposed edges or callouts covering labels or arrows.
- Embed real screenshots with `icons.py embed --max-png 2600`; the default 360 px cap shrinks them and zoomed text turns soft.
- Whole-environment diagrams and consoles can show other projects' names: crop to the scope the video is about.
- Files handed over by others can be mislabeled (two captures had swapped names): decide by viewing each image, not by file name, and record the mismatch.
- Use only screens whose visible state supports the narration; do not claim "all commands succeeded" over a screen showing a refused command.
- Pair narrow or smaller real captures (e.g. an opened email pane) side-by-side with a companion screen instead of stretching them full-width. When combining captures from separate runs, label separate runs and explain discrepancies or omit the comparison, and explain masked personal sender fields as the mechanism ("connected user account, masked") instead of leaving an unexplained blur.
- **Zoom motion**: Give viewers about 2–3 seconds to find the active tab or menu and outlined target. On the spoken cue, ease into that same masked image with `zoomFrame` in `engine-guide.md` (about a second). If zooming leaves a small inset, try enlarging the viewport too. Keep the same crop through a continuous explanation. Pull back when a new location needs context. Allow time to read the result and then find the next control. Compare the same step at normal speed. If the route is unclear, restore the missing action. If rushed, extend the relevant hold, counting existing silence. Drop `focus()` rectangles during motion and while zoomed because they use the original layout.
