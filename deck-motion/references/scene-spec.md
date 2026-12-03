# Scene spec format (input to `scripts/scene_to_pptx.py`)

JSON or YAML. Units are inches on a 13.333 x 7.5 canvas. Example: `examples/sample-agent-security.json`.

```json
{
  "deck": {
    "width": 13.333, "height": 7.5,
    "theme": {"bg": "0B1020", "text": "FFFFFF", "accent": "4CC2FF"},
    "fonts": {"latin": "Segoe UI", "ea": "Meiryo"}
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
| `cols rows waves color alpha` | `dots` only: background dot wave, built as ONE group |
| `anim` | one animation object or a list |

Every run gets `a:latin` and `a:ea` (Japanese font). A run with `link` gets a real hyperlink — use it for every source URL.

## Animation

| key | values |
|---|---|
| `effect` | `fade`, `float` (フロートイン), `fly`, `zoom`, `wipe`, `path`; substitutes: `countup`→zoom, `blur`→fade, `typewriter`→wipe, `glow`→fade |
| `trigger` | `click` (new click group), `with` (with previous), `after` (after previous). If the first effect of a slide is not `click`, it starts automatically after the transition |
| `order` | sort key across the slide |
| `dur`, `delay` | seconds |
| `dir` | `fly`: l/r/t/b (from), `wipe`: l/r/t/b |
| `path` | `path` only: relative motion path, e.g. `"M 0 0 L 0.02 -0.015 E"` (fractions of slide size) |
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
- Hyperlink colour follows the theme's hyperlink colour in some viewers.
