# QA for the motion pptx (step 5)

Run steps 1 and 2 (3 when a validator is available). None of them plays the animations, so the XML check is what proves they exist.

```bash
# 1. Structure + animation/Morph XML per slide (reloads in python-pptx, parses every slide)
python <skill>/scripts/check_motion_pptx.py working/<deck>/deck.pptx
#    → per slide: transition (morph/other/none), effect count, looping count, shared !! names,
#      missing spid targets, Japanese runs without a:ea.  Exit 1 on any FAIL.

# 2. Layout render (LibreOffice draws the final state of every slide; no motion, no Morph)
soffice --headless --convert-to pdf --outdir working/<deck>/render working/<deck>/deck.pptx
pdftoppm -r 60 -png working/<deck>/render/deck.pdf working/<deck>/render/s
#    → view the PNGs: overflow, wrapping of Japanese words, contrast, overlaps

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
