# HTML motion slides (step 3)

One self-contained `deck.html` (inline CSS/JS, no CDN, no external fonts or images other than
catalog icons embedded as data URIs). Build it from the production brief.

## Required behaviour

- 16:9 stage (1920x1080) scaled to the window; background, cards and text from the theme chosen in
  step 0 (CSS custom properties `--bg --surface --text --muted --accent --accent2 --line --link --dots`).
- **Navigation:** ← / → keys, PageUp/PageDown, Space, and on-screen ◀ ▶ buttons (bottom right).
  Buttons and the `3 / 8` page counter use the theme's `muted` colour (it passes 4.5:1 on every
  preset, so they stay visible on light backgrounds), switching to `accent` on hover/focus.
- **Each advance plays motion:** outgoing scene fades/moves out, incoming scene's elements enter in
  the brief's order (CSS transitions with `transition-delay` for stagger). Persistent objects
  (`data-morph="title"`) animate position/size between scenes, mimicking Morph — use FLIP
  (measure before/after, animate transform).
- Background dot wave (only when chosen in step 0): canvas or SVG in `--dots` at `dots_alpha`, dot
  diameter 0.05–0.10 in equivalent (≈7–14 px on the 1920 stage), 2.4 s loop — e.g.
  `animation: wave 2.4s ease-in-out infinite alternate` with
  `@keyframes wave { to { transform: translate(48px,-22px) } }` (= the pptx path
  `M 0 0 L 0.025 -0.02 E`, dur 2.4, auto-reverse) — paused when `prefers-reduced-motion`.
- Motion timing from the brief's motion amount (控えめ / 標準 / 派手め). **CSS entrance durations =
  base `dur` × `slow`** (`deck.motion.slow`, recommended 1.75) — the same numbers the scene spec passes
  to the pptx, so HTML and PowerPoint play at the same speed (e.g. base 0.6 s →
  `transition-duration: 1.05s`). The background loop is not multiplied.
- In-scene steps (the brief's "click" triggers) are consumed by → before moving to the next scene.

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

One 16:9 slide, `working/<deck>/theme-sample.html`, self-contained like `deck.html`: kicker + accent
bar + the deck's real title, one card (surface + card style) with an `accent` heading and one body
line, a small bar chart (4–5 bars in the `chart` palette, axis labels in `muted`), a footnote link in
`link`, and the dot wave if chosen. Play the entrance once at the chosen motion amount. Publish it to
`output/`, show it, and ask 「この色味で進めてよいですか？変えたい点があれば教えてください」. Adjust the
tokens and re-show on any change request; wait for the OK before the storyboard.

## Show and get OK

Publish `deck.html` to `output/` and render it for the user (open/preview). Ask them to click through
and confirm the motion and wording. Apply changes in the HTML and brief, then convert only after the
user says OK.

## Sources and icons

- Footnote every sourced fact with a clickable `<a href="https://...">` URL.
- Icons only from the user's icon catalog; if one is missing, leave a labelled placeholder box
  `MISSING: <product>` and tell the user — no hand-drawn substitutes.
