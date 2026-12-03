# Project contract

The video is an HTML/CSS composition in `assets/video-project/`. Every animation is paused and driven by `window.__seek(t)`, so a frame depends only on its timestamp. The renderer steps `t`, screenshots each frame in headless Chromium and pipes the frames to ffmpeg; the soundtrack is synthesized in Node. Work on a copy of the project in the user's workspace, never in the skill folder.

## Timeline (128 BPM, 1 bar = 1.875 s, 24 bars = 45 s)

| Bars | Scene | Content fields |
| --- | --- | --- |
| 0-2 | title | `hero.*`, `brand.name` |
| 2-8 | pillars | `pillars.*` (3 items) |
| 8-13 | spotlight A | `spotlights[0]` (3 items) |
| 13-17 | spotlight B | `spotlights[1]` (3 items) |
| 17-21 | what's new | `whatsNew.*` (3 to 6 tiles) |
| 21-24 | outro | `brand.*` |

Scene cuts must stay on bars. The soundtrack arranges its drops at bars 2, 17 and 21 and its section starts at 2, 6, 8, 11, 13, 17, 21; moving a scene boundary off those bars desynchronizes picture and music. `player.js` derives the flash drops from the second scene, `#whats-new` and `.s-outro`.

## content.js

The header comment of `src/content.js` is the field reference. Hard limits enforced by `npm run review`:

- `pillars.items`: exactly 3. `spotlights`: exactly 2, each with exactly 3 items. `whatsNew.tiles`: 3 to 6. `brand.platforms`: 1 to 3.
- One-line text (`title`, `kicker`, `headline`, `url`, `note`, `footnote`, `subline`) must not wrap or reach the frame edge; large headlines shrink automatically to 1780 px, so a very long headline becomes small rather than failing.
- Tile `title`: one line (about 22 characters). Tile `blurb`: two lines at most (about 44 characters). Pillar and spotlight `detail`: two lines at most.
- Tile `accent`: `blue violet pink orange green cyan red`. Vary them.

Tile visuals:

| Visual | Use it for | Example |
| --- | --- | --- |
| `compare` | smaller, faster, shorter | `{ type: 'compare', from: 'PNG', to: 'WebP', ratio: 0.42 }` |
| `toggle` | a new option next to the old one | `{ type: 'toggle', from: 'H.264', to: 'H.265', caption: 'HEVC' }` |
| `emoji` | stickers, reactions, playful | `{ type: 'emoji', emoji: ['😎', '🎉', '👀'] }` |
| `slider` | an adjustable amount | `{ type: 'slider', from: 100, to: 50, unit: '%', size: [1920, 1080] }` |
| `keys` | a keyboard shortcut (up to 5) | `{ type: 'keys', keys: ['⌃', '⌥', '⌘', '1'] }` |
| `stat` | one number or word | `{ type: 'stat', value: '60 fps', caption: 'GPU pipeline' }` |
| `list` | menus, recents, history | `{ type: 'list' }` |
| `panel` | library, inspector, details | `{ type: 'panel', tags: ['demo', 'bug', 'ui'] }` |

## Copy rules

- Claim only what the changelog says. A number in a visual (`ratio`, `stat`, `slider`) needs a source; `compare` bars read as a real size difference.
- Shortcuts must match the product's current documented defaults.
- Plain words, no exclamation marks; the motion carries the energy.
- Prefer features shipped on every platform named in `brand.platforms`; name a single platform in the tile blurb when a feature is platform-specific.
- The template text is a fictional sample. Any remaining `Sample App`, `example.com` or sample feature text means the content is incomplete.
- Text in the video is English by default. For another language, run `review` and look at every sheet for wrapping and glyph fit.

## Changing more than the content

- Scene markup: `src/index.html`; each scene is `<section class="scene" data-bar data-bars>` and elements are timed with `data-at` in beats (`"1.5"`) or seconds (`"0.3s"`).
- New tile visual: add a builder to `VISUALS` in `src/player.js`, its `.v-*` styles in `src/styles.css`, and a line in the `content.js` header and the table above.
- Artwork or footage (not in the template): put files under `assets/`, reference them from `index.html` (the preview server serves only the project folder; the renderer waits for images to decode). Use only material without personal data, conversations or private project text; remove private regions from the file itself, not with CSS, and never commit an unredacted original.
- Music: `scripts/audio.mjs`; style and energy come from `src/creative.js`. `npm run preview` regenerates the soundtrack first.
- Other cuts: `npm run draft` (30 fps), `node scripts/render.mjs --no-audio`, `--from` and `--to` in seconds, `--still 5,12.5,43`.
- After a release ships, copy the whole project to a new campaign folder to keep it; start the next release from a fresh copy of the template.
