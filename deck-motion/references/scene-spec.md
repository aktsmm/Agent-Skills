# Scene spec format (input to `scripts/scene_to_pptx.py`)

JSON or YAML. Units are inches on a 13.333 x 7.5 canvas. Example: `examples/sample-agent-security.json`.

```json
{
  "deck": {
    "width": 13.333, "height": 7.5,
    "theme": {"preset": "light-clean"},   // REQUIRED — the step-0 choice; see "Theme" below
    "fonts": {"latin": "Segoe UI", "ea": "Meiryo"},
    "motion": {"slow": 1.75}              // entrance speed multiplier from Q6 — see "Speed" below
  },
  "slides": [
    {
      "transition": "morph",            // "morph" | "fade" | {"type":"morph","dur":2} | null
      "bg": "0B1020",                    // optional override
      "notes": "speaker notes",
      "shapes": [ { ...shape... } ]
    }
  ]
}
```

## Theme (required — there is no default look)

`deck.theme` must be present, or the script stops with an error asking for a theme.

| form | example |
|---|---|
| preset only | `{"preset": "light-clean"}` — also `dark-conference`, `soft-warm` |
| preset + overrides | `{"preset": "soft-warm", "accent": "8C3B1A"}` — explicit keys win |
| explicit set (free text / template) | `{"bg": "...", "surface": "...", "text": "...", "muted": "...", "accent": "...", "accent2": "...", "line": "...", "link": "...", "emph": "...", "dots": "...", "dots_alpha": 0.18, "chart": [...]}` |

Missing keys are filled from the preset (values = `references/themes.md`); without a preset,
`bg`, `text` and `accent` are required. The script uses `bg` (slide background), `text` (default
run colour), `dots` + `dots_alpha` (default dot-wave colour/opacity; colour falls back to `accent`;
a theme without `dots_alpha` and without a preset gets a bg-aware opacity — 0.18 when the `bg`
relative luminance is > 0.5 (light), else 0.36 (dark)), and `link`
(written into the pptx theme's hyperlink colour; runs with `link` are underlined). `emph` is not
read by the script — copy it into emphasis runs (below). Shape colours are still written per shape as hex,
taken from the same token set — examples: `examples/sample-agent-security.json` (dark-conference)
and `examples/sample-agent-security-light.json` (light-clean).

## Speed (`deck.motion.slow`)

One multiplier for how fast parts appear. The script multiplies every entrance / emphasis `dur`
(and the 0.5 s default when `dur` is omitted) by `slow`. **Set it from Q6 (発表の場)**: 対面・慣れた聴衆
`1.0`, オンライン `1.5`, 学生・初学者向け `1.75`, or the multiplier the user wrote — put it in every spec
(the examples carry 1.75). If `motion` is absent, `slow` = 1.0 so older specs play as before.

- **Looping effects are excluded:** an animation with `repeat` set (the `!!bg-dots` path) keeps its
  `dur` as written — it is absolute (default wave: 2.4 s per sweep, auto-reverse — 片道 2.4 秒・往復 4.8 秒).
- Not scaled: `delay`, stagger, and the Morph transition `dur`.
- Example: `"dur": 0.6` with `slow` 1.75 → 1.05 s (1050 ms in `p:timing`).
- The HTML deck uses the same effective values (base `dur` × `slow`) — see `html-slides.md`.

## Shape

| key | meaning |
|---|---|
| `name` | unique on the slide. Prefix `!!` for objects Morph must pair across slides (same name on both slides) |
| `type` | `text`, `rect`, `roundrect`, `ellipse`, `chevron`, `arrow`, `hexagon`, `image`, `dots` |
| `x y w h` | position/size (in) |
| `text` / `paragraphs` | plain text, or `[{"text"|"runs":[{"text","link","color","size","bold"}], "align","size","bold","color"}]` |
| `size bold color align valign pad` | text style (`align` l/c/r, `valign` t/m/b) |
| `fill alpha line line_w radius` | shape style (hex colors without #) |
| `src` | image path (icons extracted from the catalog) |
| `cols rows waves color alpha` | `dots` only: background dot wave, built as ONE group (omit the shape when the user chose no wave). Keep it above the footnote: the drawn band reaches ≈ `y + h` (bottom dots + diameter), so `y + h` ≤ footnote top − 0.15 in (e.g. source at y 6.8 → dots y 5.0, h 1.6) |
| `anim` | one animation object or a list |

Every run gets `a:latin` and `a:ea` (Japanese font). A run with `link` gets a real hyperlink, underlined
(`"underline": false` turns that off — don't).

## Links and emphasis

- **What gets a `link`:** URL、ドメイン（github.com/…、aka.ms/…、gh-cug.connpass.com など）、出典の項目、
  SNS のハンドル（X @… → `https://x.com/<handle>`）には必ずリンクを付ける。それ以外の文字にはリンクを付けない。
  In the spec: put that text in its own run with `"link": "<url>"` and `"color": <link>`.
- **Keyword emphasis** = a run with `"color": <emph>`, `"bold": true` and no `link`. Never use the
  link colour for it, and never emphasise text that already has a link, is already bold, or sits on a
  coloured band / fill.
- **Headings next to links:** on a slide that has a `link`, kicker / card headings / labels take
  `text` or `emph` instead of `accent` (decorative accent — bar, outlines, dots, a hero number away
  from the link line — may stay).

```json
{"runs": [{"text": "▶ "}, {"text": "アタックサーフェス", "color": "1A7F37", "bold": true}, {"text": "が拡大"}]}
{"runs": [{"text": "X: "}, {"text": "@example_user", "link": "https://x.com/example_user", "color": "0969DA"}]}
```

`check_motion_pptx.py` WARNs on link-looking text without a link, non-link text in the link
colour, and blue bold labels/headings on a slide that has a link.

## Animation

| key | values |
|---|---|
| `effect` | `fade`, `float` (フロートイン), `fly`, `zoom`, `wipe`, `path`; substitutes: `countup`→zoom, `blur`→fade, `typewriter`→wipe, `glow`→fade |
| `trigger` | `click` (new click group), `with` (with previous), `after` (after previous). If the first effect of a slide is not `click`, it starts automatically after the transition |
| `order` | sort key across the slide |
| `dur`, `delay` | seconds. `dur` is the base value: entrances / emphasis play at `dur` × `deck.motion.slow`; a looping effect (`repeat` set) plays at `dur` as written; `delay` is never scaled |
| `dir` | `fly`: l/r/t/b (from), `wipe`: l/r/t/b |
| `path` | `path` only: relative motion path, e.g. `"M 0 0 L 0.025 -0.02 E"` with `"dur": 2.4` (fractions of slide size; the bg-dots wave — 2.4 s per sweep; with `autorev` 往復 4.8 s) |
| `repeat` | `"indefinite"` (loop) or a number of times |
| `autorev` | `true` → plays back and forth (smooth loop) |

## What the script writes

- `p:timing` with a main sequence (`mainSeq`), click groups, presetIDs PowerPoint recognises
  (fade 10, fly 2, zoom 53, wipe 22, float 42, custom path 0) and a `p:bldLst`.
- Morph: `mc:AlternateContent` → `mc:Choice Requires="p159"` with `<p159:morph option="byObject"/>`
  and a fade fallback for older viewers.
- Substitutions are printed and, with `--report subs.json`, saved for the user message.

## Known limits

- One looping effect sits in the main sequence as a "with" effect; it keeps looping while clicks advance.
- Morph needs PowerPoint 2019 / Microsoft 365; older versions show the fade fallback.
- LibreOffice renders layout but neither plays animations nor shows Morph.
- Hyperlink colour follows the theme's hyperlink colour in some viewers — the script sets that to `theme.link`.
