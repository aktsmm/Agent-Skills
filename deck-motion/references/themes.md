# Themes (step 0)

The look is chosen with the user every time in step 0; there is no default theme. This file holds the
three preset token sets and how to build the same token set from a free-text description or from the
user's own template. The chosen tokens go into the production brief (§1) and the scene spec
(`deck.theme`). Preset values are mirrored in `scripts/deck_theme.py` — change both together.

## Token set (same keys for every theme)

| token | used for |
|---|---|
| `bg` | slide background |
| `surface` | cards, panels |
| `text` | titles and body |
| `muted` | subtitles, footnotes, page counter, ◀ ▶ buttons |
| `accent` | kicker, accent bar, key numbers, card heading 1, primary outline |
| `accent2` | contrast / "other side", card heading 2 |
| `line` | thin outlines and dividers |
| `link` | hyperlinks (also written into the pptx theme's hyperlink colour) |
| `dots` + `dots_alpha` | background dot wave colour and opacity |
| `chart` | 4–6 colours for bars, lines, pie slices, in this order |
| card style | how a card is drawn (fill / outline / radius) |

## Contrast rule (compute with code)

- `text`, `muted`, `accent`, `accent2`, `link` against `bg` and against `surface`: ≥ 4.5:1
  (this also covers large titles and hero numbers, which only need 3:1)
- `chart` colours against `surface`: ≥ 3:1

```bash
python <skill-dir>/scripts/check_theme_contrast.py light-clean                  # a preset
python <skill-dir>/scripts/check_theme_contrast.py working/<deck>/theme.json    # free-text / template palette
```

When a pair fails, darken (light theme) or lighten (dark theme) only that colour, re-run, and tell the
user in one line which colour was adjusted.

## Preset 1 — ライト＆クリーン (`light-clean`)

白に近い背景＋青アクセント。顧客向け・社内説明向け。

```yaml
preset: light-clean
bg: "#F7F9FC"        # near-white
surface: "#FFFFFF"
text: "#1B2433"
muted: "#5A6474"
accent: "#0F62BE"    # blue
accent2: "#6941C6"   # violet
line: "#D5DCE6"
link: "#0F62BE"
dots: "#0F62BE"
dots_alpha: 0.18
chart: ["#0F62BE", "#6941C6", "#0E7C70", "#C2410C", "#B42318"]
card: white card, 1 pt `line` outline, radius 0.12; heading in accent / accent2
```

## Preset 2 — ダーク・カンファレンス (`dark-conference`)

濃紺のカンファレンス風。

```yaml
preset: dark-conference
bg: "#0B1020"        # deep navy, not pure black
surface: "#141B2E"
text: "#FFFFFF"
muted: "#9AA4B2"
accent: "#4CC2FF"    # cyan
accent2: "#A78BFA"   # violet
line: "#2A3550"
link: "#4CC2FF"
dots: "#4CC2FF"
dots_alpha: 0.36
chart: ["#4CC2FF", "#A78BFA", "#34D399", "#FBBF24", "#F472B6"]
card: surface fill, 1.25 pt outline in accent (card 2: accent2), radius 0.12
```

## Preset 3 — ソフト・ウォーム (`soft-warm`)

ベージュ系。勉強会向けのやわらかい印象。

```yaml
preset: soft-warm
bg: "#F6F0E6"        # beige
surface: "#FFFBF5"   # warm white
text: "#3A2E27"      # dark brown, softer than black
muted: "#6B5D52"
accent: "#A14A23"    # terracotta
accent2: "#3F6B4E"   # sage green
line: "#E3D5C3"
link: "#A14A23"
dots: "#C08457"
dots_alpha: 0.22
chart: ["#A14A23", "#3F6B4E", "#B7791F", "#6D5BA3", "#2F6F80"]
card: warm-white card, 1 pt `line` outline, radius 0.16; heading in accent / accent2
```

On light themes keep the dot wave faint (`dots_alpha` 0.15–0.22) so it stays a texture. For a tinted
fill behind a label, mix the accent about 10 % into white and keep `text` on it.

## Free-text description → tokens

For answers like 「〇〇のチャートみたいなテイスト」「このサイトっぽく」「落ち着いた紺とオレンジ」:

1. Start from the nearest preset; light or dark background decides most of the rest.
2. Translate the words into the token set: background lightness, one accent hue, one contrast hue,
   card style (flat / outlined / soft shadow), chart palette (accent first). If they pointed at a page
   or file, look at it only for colour and mood.
3. Run `check_theme_contrast.py` on the palette and adjust until it passes.
4. Tell the user the interpretation in one line, e.g.
   「テーマ: 白背景＋ネイビー×オレンジのアクセント、フラットなカード」.
5. Inspiration only: never copy a third-party or Microsoft template, slide, logo, illustration, chart
   image or exact brand palette.

## Template (.pptx / .potx) → tokens

For 「テンプレートに合わせる」, ask for the file if none was attached, then read the first theme part:

```python
import re, zipfile
z = zipfile.ZipFile("template.pptx")          # .potx has the same layout
name = sorted(n for n in z.namelist() if re.fullmatch(r"ppt/theme/theme\d+\.xml", n))[0]
xml = z.read(name).decode()
# a:clrScheme -> dk1 lt1 dk2 lt2 accent1..accent6 hlink folHlink (srgbClr val, or sysClr lastClr)
# a:majorFont / a:minorFont -> a:latin typeface, a:ea typeface (may be empty)
```

| template | token |
|---|---|
| `lt1` (or the master background when it is dark) | `bg` |
| `lt2`, else `lt1` mixed 3 % toward `dk1` | `surface` |
| `dk1` | `text` |
| `dk2`, else `dk1` mixed 40 % toward `bg` | `muted` |
| `accent1` / `accent2` | `accent` / `accent2` |
| a faint grey from `lt2` or `dk2` toward `bg` | `line` |
| `hlink` | `link` |
| `accent1` (alpha 0.18 light / 0.36 dark) | `dots` |
| `accent1`–`accent6` | `chart` |
| major / minor latin font | title / body latin font (`font_latin` per shape) |
| `ea` typeface if set, else Meiryo | `fonts.ea` |

Run `check_theme_contrast.py`; if an accent fails as text, adjust only that use and say so. Take
colours and fonts only — not the template's layouts, pictures or logos. This is a colour mapping for a
moving deck; a static deck built on a template is out of scope.
