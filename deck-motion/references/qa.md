# QA for the motion pptx (step 5)

Run all three steps (step 3 only when a validator is available). None of them plays the animations, so the XML check is what proves they exist.
Review in the **chosen theme**: a layout that reads well on dark can fail on light (thin grey text,
faint outlines, a strong dot wave behind text), and the reverse.

```bash
# 1. Structure + animation/Morph XML per slide (reloads in python-pptx, parses every slide)
python <skill>/scripts/check_motion_pptx.py working/<deck>/deck.pptx
#    → per slide: transition (morph/other/none), effect count, looping count, shared !! names,
#      missing spid targets, Japanese runs without a:ea, min_contrast.  Exit 1 on any FAIL.
#    → WARN lines = text below 4.5:1 (below 3:1 for ≥ 28 pt) against its shape fill, the card under it,
#      or the slide bg (links: the theme hyperlink colour). WARN does not fail the run, but fix it.

# 2. Layout render (LibreOffice draws the final state of every slide; no motion, no Morph)
soffice --headless --convert-to pdf --outdir working/<deck>/render working/<deck>/deck.pptx
pdftoppm -r 60 -png working/<deck>/render/deck.pdf working/<deck>/render/s
#    → view the PNGs in the chosen theme: overflow, wrapping of Japanese words, readability of muted
#      text and links, card outlines visible on a light bg, dot wave not competing with text

# 3. Optional OOXML schema check, if your environment ships a validator (otherwise skip)
```

On a machine with PowerPoint, the user should do the final check of motion and Morph
in Slide Show mode — say so in the delivery message.

## Common fixes

| Symptom | Fix |
|---|---|
| Morph slide "shares no !! name" | give the persistent object the same `!!name` on both slides |
| Japanese word breaks mid-word in a shape | widen the shape, reduce size, or split with `paragraphs` |
| Text overflows card | shorten text (move detail to notes) before shrinking font below 16 pt |
| Effect targets missing spid | shape was renamed/removed after timing was built — rebuild from spec |
| Contrast WARN | use the theme token for that role (text / muted / accent) instead of a hard-coded hex; on a custom palette darken (light bg) or lighten (dark bg) the colour and re-run `check_theme_contrast.py` |
| Colours from another theme left in the spec | every hex in the spec should be one of the chosen theme's tokens — search the spec for the old values |
| `ERROR: deck.theme is missing` | step 0 was skipped — ask the user, then set `deck.theme` |
