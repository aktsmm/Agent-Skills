# Scene spec format (input to `scripts/scene_to_pptx.py`)

JSON or YAML. Units are inches on a 13.333 x 7.5 canvas. Example: `examples/sample-agent-security.json`.

```json
{
  "deck": {
    "width": 13.333, "height": 7.5,
    "theme": {"preset": "light-clean"},   // REQUIRED — the step-0 choice; see "Theme" below
    "fonts": {"latin": "Segoe UI", "ea": "Meiryo"},
    "motion": {"slow": 1.75}              // entrance speed multiplier — see "Speed" below
  },
  "slides": [
    {
      "transition": "morph",            // "morph" | "fade" | {"type":"morph","dur":2} | null
      "bg": "F7F9FC",                    // optional override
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
| explicit set (free text / template) | `{"bg": "...", "surface": "...", "text": "...", "muted": "...", "accent": "...", "accent2": "...", "line": "...", "link": "...", "dots": "...", "dots_alpha": 0.18, "chart": [...]}` |

Missing keys are filled from the preset (values in `references/themes.md`); without a preset `bg`,
`text` and `accent` are required. The script reads `bg` (slide background), `text` (default run
colour), `dots` + `dots_alpha` (default dot-wave colour/opacity, else `accent`) and `link` (written
into the pptx theme's hyperlink colour). Shape colours are still written per shape as hex, taken from
the same token set. Examples: `examples/sample-agent-security.json` (dark-conference) and
`examples/sample-agent-security-light.json` (light-clean).

## Speed (`deck.motion.slow`)

One multiplier for how fast parts appear. The script multiplies every entrance / emphasis `dur` (and
the 0.5 s default when `dur` is omitted) by `slow`. **Recommended: `1.75`** — put it in every spec (the
examples carry it). If `motion` is absent, `slow` = 1.0 so older specs play as before.

- Looping effects are excluded: an animation with `repeat` set (the `!!bg-dots` path) keeps its `dur`
  as written, which is absolute (2.4 s with the default wave).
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
| `cols rows waves color alpha` | `dots` only: background dot wave, built as ONE group (omit the shape when the user chose no wave) |
| `anim` | one animation object or a list |

Every run gets `a:latin` and `a:ea` (Japanese font). A run with `link` gets a real hyperlink — use it for every source URL.

## Animation

| key | values |
|---|---|
| `effect` | `fade`, `float` (フロートイン), `fly`, `zoom`, `wipe`, `path`; substitutes: `countup`→zoom, `blur`→fade, `typewriter`→wipe, `glow`→fade |
| `trigger` | `click` (new click group), `with` (with previous), `after` (after previous). If the first effect of a slide is not `click`, it starts automatically after the transition |
| `order` | sort key across the slide |
| `dur`, `delay` | seconds. `dur` is the base value: entrances / emphasis play at `dur` × `deck.motion.slow`; a looping effect (`repeat` set) plays at `dur` as written; `delay` is never scaled |
| `dir` | `fly`: l/r/t/b (from), `wipe`: l/r/t/b |
| `path` | `path` only: relative motion path, e.g. `"M 0 0 L 0.025 -0.02 E"` with `"dur": 2.4` (fractions of slide size; the bg-dots wave) |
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
- Hyperlink colour follows the theme's hyperlink colour in some viewers — the script sets it to `theme.link`.
