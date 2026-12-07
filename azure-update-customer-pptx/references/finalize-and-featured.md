# Finalize and Featured Updates

`scripts/python/digest_first/finalize_deck.py` runs after the per-update slides are built and before PDF export.

```powershell
python scripts\python\digest_first\finalize_deck.py --deck <built>.pptx --featured <featured.md|json> `
  [--profile <customer-profile.md>] --meeting YYYY-MM-DD --out <finalized>.pptx
```

## What it does

- Emphasizes the "嬉しい点" card on every detail slide (retirement slides are left as is).
- Re-posts up to `max` featured updates right after the cover; the score breakdown goes into each slide's notes ([featured.template.md](../assets/featured.template.md)).
- Inserts a divider before each section: 注目のアップデート, UPDATE Points, Weekly Topics, Appendix (hidden).
- Enlarges body text to the card margin (body up to 17pt, glossary descriptions up to 14.5pt; glossary headings keep their size so they do not wrap).
- Sets PowerPoint sections. Order is `weekly-first` by default (cover, featured, TOC, Weekly, UPDATE Points, Appendix, ending) or `points-first` through `sectionOrder` in the featured config.
- Idempotent: previously generated featured and divider slides are removed before regeneration.

## Input contract

- Detail slides carry speaker notes starting with `【原題】`, with `【分類】` (`category（status）／placement`), `【掲載日】`, `【発表元】` (URL ending in `=<id>`) and `【根拠】` on following lines. The script exits with an error when no detail slide matches.
- Slide 1 is the cover, the last slide is the ending, an optional slide starting with `目次` is the TOC, and `UPDATE Points` pages start with that text.
- Region stamp text sits bottom-right. The default prefixes follow [Region Stamp Definition](region-stamp.md); override them in the config for other wording.
- Geometry constants (stamp position, card bands) are tuned to the Digest-derived slide family. After a template change, view the enlarged slides before trusting the result.

## Classification config

`scripts/python/digest_first/classify_updates.py --work <dir> --config <classify.config.json>` reads `updates_all.json` (+ optional `carryover.json`) and writes `classify.json`. Appendix rules, retirement exceptions and priority-1 patterns come from the config ([template](../assets/classify.config.template.json)); customer values never go into the script or this reference.

## Verify

`tests/test_digest_first.py` runs both scripts on synthetic data (`python -m unittest tests.test_digest_first`). After a real run, render the divider slides, all featured slides, every UPDATE Points page and a sample of detail slides, and check overflow and wrapping by eye.
