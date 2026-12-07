# HTML motion slides (step 3)

One self-contained `deck.html` (inline CSS/JS, no CDN, no external fonts or images other than
catalog icons embedded as data URIs). Build it from the production brief.

## Required behaviour

- 16:9 stage (1920x1080) scaled to the window; background, cards and text from the theme chosen in
  step 0 (CSS custom properties `--bg --surface --text --muted --accent --accent2 --line --link --emph --dots`).
- **Navigation:** ← / → keys, PageUp/PageDown, Space, and on-screen ◀ ▶ buttons (bottom right).
  Buttons and the `3 / 8` page counter use the theme's `muted` colour (it passes 4.5:1 on every
  preset, so they stay visible on light backgrounds), switching to `accent` on hover/focus.
- **Each advance plays motion:** outgoing scene fades/moves out, incoming scene's elements enter in
  the brief's order (CSS transitions with `transition-delay` for stagger). Persistent objects
  (`data-morph="title"`) animate position/size between scenes, mimicking Morph — use FLIP
  (measure before/after, animate transform).
- Background dot wave (only when chosen in step 0): canvas or SVG in `--dots` at `dots_alpha`,
  dot diameter 0.05–0.10 in equivalent (≈7–14 px on the 1920 stage), 2.4 s per sweep, auto-reverse
  — 片道 2.4 秒（往復 4.8 秒） — e.g.
  `animation: wave 2.4s ease-in-out infinite alternate` with `@keyframes wave { to { transform: translate(48px,-22px) } }`
  (= the pptx path `M 0 0 L 0.025 -0.02 E`, dur 2.4, auto-reverse) — paused when `prefers-reduced-motion`.
  The band ends above the footnote / source line: band bottom ≤ footnote top − 0.15 in equivalent
  (footnotes at y ≥ 6.8 in → ≥ 979 px on the 1080 stage, so the dots end by ≈ 958 px).
- Motion timing from the brief's motion amount (控えめ / 標準 / 派手め). **CSS entrance durations =
  base `dur` × `slow`** (`deck.motion.slow`, set by Q6 発表の場: 1.0 対面 / 1.5 オンライン / 1.75 学生・初学者,
  or the user's own multiplier) — the same numbers the scene spec passes to the pptx, so HTML and
  PowerPoint play at the same speed (e.g. base 0.6 s × 1.75 → `transition-duration: 1.05s`).
  The background loop is not multiplied.
- In-scene steps (the brief's "click" triggers) are consumed by → before moving to the next scene.

## Links and emphasis

```css
a   { color: var(--link); text-decoration: underline; }               /* links only */
.em { color: var(--emph); font-weight: 700; text-decoration: none; }  /* keyword emphasis */
```

- Never colour non-link text with `--link` (no `color: var(--link)` outside `a`).
- Keyword emphasis = `<span class="em">…</span>` only — never on text that is already a link, already
  bold, or on a coloured band / fill.
- On a scene that has an `<a>`, headings, kickers and labels use `--text` or `--emph`, not `--accent`
  (decorative blue — bar, outlines, dots, a hero number away from the link line — may stay).
- Every URL, domain (github.com/…, aka.ms/…, gh-cug.connpass.com), source item and SNS handle is an
  `<a href>` (X `@handle` → `https://x.com/<handle>`); nothing else is a link. Check with the link
  audit in `qa.md`.

## Structure

```html
<section class="scene" data-scene="3">
  <div class="kicker" data-morph="kicker">WHAT CHANGED 03</div>
  <h1 data-morph="title">③ エージェント自体の数が膨大に</h1>
  <div class="hero" data-anim="countup" data-to="100" data-order="1" data-trigger="after">×100</div>
  <p data-anim="wipe-l" data-order="2" data-trigger="click">▶ アタックサーフェスが拡大</p>
</section>
```

Keep `data-anim / data-order / data-trigger / data-morph` aligned with the scene spec: step 4
reads the same values, so the HTML and the pptx tell the same story.

## Theme sample (step 0b — only when the user chose 「見本を出す」)

One 16:9 slide, `working/<deck>/theme-sample.html`, self-contained like `deck.html`:
kicker + accent bar + the deck's real title, one card (surface + card style) with a heading and
one body line holding one keyword in `.em` (`emph`), a small bar chart (4–5 bars in the `chart` palette, axis labels in
`muted`), a footnote link in `link` (underlined), and the dot wave if chosen. Because the sample has a
link, the kicker and card heading use `text` / `emph` (see "Links and emphasis"). Play the entrance once at the chosen
motion amount. Publish to `output/<deck>-theme-sample.html`, show it, and ask
「この色味で進めてよいですか？変えたい点があれば教えてください」. Wait for OK before the storyboard.

## Show and get OK

Publish `deck.html` to `output/` and render it for the user (open/preview). Ask them to click through
and confirm the motion and wording. Apply changes in the HTML and brief, then convert only after the
user says OK.

## Sources and icons

- Footnote every sourced fact with a clickable `<a href="https://...">` URL.
- Icons only from the user's icon catalog; if one is missing, leave a labelled placeholder box
  `MISSING: <product>` and tell the user — no hand-drawn substitutes.
