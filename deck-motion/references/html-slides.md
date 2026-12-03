# HTML motion slides (step 3)

One self-contained `deck.html` (inline CSS/JS, no CDN, no external fonts or images other than
catalog icons embedded as data URIs). Build it from the production brief.

## Required behaviour

- 16:9 stage (1920x1080) scaled to the window; dark background from the tokens.
- **Navigation:** ← / → keys, PageUp/PageDown, Space, and on-screen ◀ ▶ buttons (bottom right,
  low-contrast until hover). Show `3 / 8` page counter.
- **Each advance plays motion:** outgoing scene fades/moves out, incoming scene's elements enter in
  the brief's order (CSS transitions with `transition-delay` for stagger). Persistent objects
  (`data-morph="title"`) animate position/size between scenes, mimicking Morph — use FLIP
  (measure before/after, animate transform).
- Background dot wave: canvas or SVG, slow loop, paused when `prefers-reduced-motion`.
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

## Show and get OK

Publish `deck.html` to `output/` and render it for the user (open/preview). Ask them to click through
and confirm the motion and wording. Apply changes in the HTML and brief, then convert only after the
user says OK.

## Sources and icons

- Footnote every sourced fact with a clickable `<a href="https://...">` URL.
- Icons only from the user's icon catalog; if one is missing, leave a labelled placeholder box
  `MISSING: <product>` and tell the user — no hand-drawn substitutes.
