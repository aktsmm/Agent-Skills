# Upstream and changes

This skill and its bundled project are derived from the `hype-video` skill and `marketing/hype-video` project in the public repository `jamesmontemagno/tiny-clips-marketing` (MIT License, Copyright (c) 2026 James Montemagno), taken at commit `bfb2564` (2026-10-15). The bundled copy keeps the upstream rendering engine (paused CSS animations driven by `__seek`, frame-by-frame capture, locally synthesized soundtrack) so the skill keeps working if the upstream repository is removed. `LICENSE.txt` carries both copyright notices; keep it when redistributing.

## Changes from upstream

- Product-specific template removed: the Studio 2.0 scenes, recorded Studio footage, mock app UI, platform logos, the Tiny Clips icon and all product copy. Brand, platforms, CTA, title, pillars and spotlights now come from `src/content.js`; the monogram icon is generated from `brand.name`.
- Scene layout generalized to title, pillars, two spotlights, what's new and outro, on the same 24-bar grid so the soundtrack arrangement is unchanged. The unused legacy styles were dropped (stylesheet about 60 KB to 22 KB).
- `src/creative.js` ships at the template defaults; upstream's file held the last campaign's values. The `campaign` choice now sets the title kicker; upstream's equivalent code had no effect in its final cut.
- `npm run review` also checks every one-line text for wrapping and frame overflow, requires exact item counts, and samples two frames per scene.
- The preview and render server serves only the project folder, so no external artwork folder is required; output files are named `hype-video.mp4`.
- Workflow additions in `SKILL.md`: preflight, one-form creative brief with a delegate-the-choice option, changelog selection before the brief, machine-checked output spec, post length counter, and stop rules.

## Not included

Upstream's 31 MB rendered MP4, its second campaign snapshot and its product artwork. Re-fetch upstream if those are needed.
