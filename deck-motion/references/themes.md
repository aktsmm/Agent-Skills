# Themes (step 0)

The look is **chosen by the user every time** in step 0 — there is no default theme. This file holds
the token sets for the three fixed presets, and how to turn a free-text description or the user's
own template into the same token set. The chosen tokens go into the production brief (§1) and into
the scene spec (`deck.theme`). Preset values are mirrored in `scripts/deck_theme.py` - change both together.

## Token set (same keys for every theme)

| token | used for |
|---|---|
| `bg` | slide background |
| `surface` | cards, panels |
| `text` | titles and body |
| `muted` | subtitles, footnotes, page counter, ◀ ▶ buttons |
| `accent` | kicker, accent bar, key numbers, card heading 1, primary outline — as **text** (kicker / headings / labels) only on slides **without** a link; on a slide with a link those switch to `text` or `emph`. Decorative uses (bar, outlines, dots, a hero number away from the link line) may stay |
| `accent2` | contrast / "other side", card heading 2 |
| `line` | thin outlines and dividers |
| `link` | **hyperlinks only**, always underlined (also written into the pptx theme's hyperlink colour). Never for non-link text |
| `emph` | keyword emphasis: bold, **no underline**, green family, always ≠ `link` |
| `dots` + `dots_alpha` | background dot wave colour and opacity |
| `chart` | 4–6 colours for bars, lines, pie slices, in this order |
| card style | how a card is drawn (fill / outline / radius) |

## Contrast rule (compute with code — never eyeball)

- `text`, `muted`, `accent`, `accent2`, `link`, `emph` vs `bg` **and** vs `surface`: **≥ 4.5:1**
- `link` ≠ `emph` (FAIL); `link` = `accent` gives a WARN (accent is also used as text) — keep the
  three distinct where possible
- Large titles / hero numbers (≥ 28 pt): ≥ 3:1 (the 4.5 rule above already covers them)
- `chart` colours vs `surface`: ≥ 3:1 (graphics)

```bash
python <skill-dir>/scripts/check_theme_contrast.py light-clean        # a preset
python <skill-dir>/scripts/check_theme_contrast.py working/<deck>/theme.json   # free-text / template palette
```

If a pair fails, darken (light theme) or lighten (dark theme) that colour until it passes, re-run,
and tell the user in one line which colour was adjusted.

## Preset 1 — ライト＆クリーン (`light-clean`)

白に近い背景＋青アクセント。顧客向け・社内説明向け。

```yaml
preset: light-clean
bg: "#F7F9FC"        # near-white, not pure white
surface: "#FFFFFF"   # cards
text: "#1B2433"
muted: "#5A6474"
accent: "#0F62BE"    # blue
accent2: "#6941C6"   # violet
line: "#D5DCE6"      # thin grey outline
link: "#0969DA"      # blue + underline = links only
emph: "#1A7F37"      # green, bold, no underline = keyword emphasis
dots: "#0F62BE"
dots_alpha: 0.18
chart: ["#0F62BE", "#6941C6", "#0E7C70", "#C2410C", "#B42318"]
card: white card, 1 pt `line` outline, radius 0.12; heading in accent / accent2 (text / emph on a slide with a link)
```

| pair | ratio |
|---|---|
| text on bg / surface | 14.78 / 15.59 |
| muted on bg / surface | 5.67 / 5.98 |
| accent on bg / surface | 5.67 / 5.98 |
| accent2 on bg / surface | 6.28 / 6.62 |
| link on bg / surface | 4.92 / 5.19 |
| emph on bg / surface | 4.82 / 5.08 |
| chart on surface | 5.98, 6.62, 5.08, 5.18, 6.57 |

## Preset 2 — ダーク・カンファレンス (`dark-conference`)

濃紺のカンファレンス風（これまでの見た目）。

```yaml
preset: dark-conference
bg: "#0B1020"        # deep navy, not pure black
surface: "#141B2E"
text: "#FFFFFF"
muted: "#9AA4B2"
accent: "#4CC2FF"    # cyan
accent2: "#A78BFA"   # violet
line: "#2A3550"
link: "#7AA2FF"      # periwinkle blue (≠ cyan accent) + underline = links only
emph: "#56D364"      # green, bold, no underline = keyword emphasis
dots: "#4CC2FF"
dots_alpha: 0.36
chart: ["#4CC2FF", "#A78BFA", "#34D399", "#FBBF24", "#F472B6"]
card: surface fill, 1.25 pt outline in accent (card 2: accent2), radius 0.12; headings as light-clean
```

| pair | ratio |
|---|---|
| text on bg / surface | 18.93 / 17.13 |
| muted on bg / surface | 7.51 / 6.79 |
| accent on bg / surface | 9.44 / 8.54 |
| accent2 on bg / surface | 6.96 / 6.29 |
| link on bg / surface | 7.61 / 6.88 |
| emph on bg / surface | 9.82 / 8.89 |
| chart on surface | 8.54, 6.29, 8.91, 10.26, 6.47 |

## Preset 3 — ソフト・ウォーム (`soft-warm`)

ベージュ系。勉強会向けのやわらかい印象。

```yaml
preset: soft-warm
bg: "#F6F0E6"        # beige
surface: "#FFFBF5"   # warm white cards
text: "#3A2E27"      # dark brown, softer than black
muted: "#6B5D52"
accent: "#A14A23"    # terracotta
accent2: "#3F6B4E"   # sage green
line: "#E3D5C3"
link: "#1F5FA8"      # blue (≠ terracotta accent) + underline = links only
emph: "#287233"      # green, bold, no underline = keyword emphasis
dots: "#C08457"
dots_alpha: 0.22
chart: ["#A14A23", "#3F6B4E", "#B7791F", "#6D5BA3", "#2F6F80"]
card: warm-white card, 1 pt `line` outline, radius 0.16; heading in accent / accent2 (text / emph on a slide with a link)
```

| pair | ratio |
|---|---|
| text on bg / surface | 11.58 / 12.73 |
| muted on bg / surface | 5.59 / 6.15 |
| accent on bg / surface | 5.26 / 5.79 |
| accent2 on bg / surface | 5.41 / 5.95 |
| link on bg / surface | 5.68 / 6.25 |
| emph on bg / surface | 5.23 / 5.75 |
| chart on surface | 5.79, 5.95, 3.53, 5.54, 5.50 |

Light themes use a lighter dot wave (`dots_alpha` 0.15–0.22) so it stays a texture, not a pattern
that competes with the text. Tinted fills (e.g. a circle behind a label) on light themes: mix the
accent ~10 % into white (`#E6EFFA` for light-clean accent, `#EFEAFA` for accent2) and keep `text` on it.

## Links and emphasis (every theme)

- 青（リンク色、例 0969DA）＋下線は、リンク専用にする。本文の強調やキーワード強調には使わない。
- キーワード強調は、リンク色と別の色（例：緑 1A7F37）の太字だけにし、下線は付けない。
- 青い文字を見出しやラベルに使うなら、リンクと並べない。並ぶ場合は黒か緑にする。 — kicker / card
  headings / labels stay in `accent` on slides without a link; on a slide that has a link they use
  `text` or `emph`. Decorative blue (accent bar, outlines, dots, a big hero number away from the link
  line) may stay.

## Free-text description → tokens

When the user answers with a description (「〇〇のチャートみたいなテイスト」「このサイトっぽく」
「落ち着いた紺とオレンジ」):

1. Pick the nearest preset as the base (light or dark background first — that decides everything else).
2. Translate the words into the token set: background lightness, one accent hue, one contrast hue,
   card style (flat / outlined / soft shadow), chart palette (4–6 colours, the accent first),
   `link` (a blue that reads as a link, underlined; ≠ `accent` where possible), `emph` (a green ≠ `link`),
   `dots` (usually the accent) and `dots_alpha`: 0.18 when the `bg` relative luminance is > 0.5 (light;
   0.15–0.22 is fine), else 0.36 (dark). If `dots_alpha` is left out, `scene_to_pptx.py` applies this
   same bg-aware fallback (0.18 / 0.36).
   If they pointed at a page or file, look at it only for colour and mood.
3. Run `check_theme_contrast.py` on the palette and adjust until it passes.
4. Tell the user the interpretation in **one line**, e.g.
   「テーマ: 白背景＋ネイビー×オレンジのアクセント、フラットなカード（『〇〇のチャート』の落ち着いた雰囲気を参考）」
5. **Inspiration only:** never copy a third-party or Microsoft template, slide, logo, illustration,
   chart image or exact brand palette. Take the mood; choose your own values.

## Template (.pptx / .potx) → tokens

When the user chose 「テンプレートに合わせる」, ask for the file if it was not attached, then read its first theme part:

```python
import re, zipfile
z = zipfile.ZipFile("template.pptx")          # .potx is the same zip layout
theme = z.read(sorted(n for n in z.namelist() if re.fullmatch(r"ppt/theme/theme\d+\.xml", n))[0]).decode()
# a:clrScheme → dk1 lt1 dk2 lt2 accent1..accent6 hlink folHlink (srgbClr val, or sysClr lastClr)
# a:majorFont / a:minorFont → a:latin typeface, a:ea typeface (may be empty)
```

| template | token |
|---|---|
| `lt1` (or the master background if it is dark) | `bg` |
| `lt2`, else `lt1` mixed 3 % toward `dk1` | `surface` |
| `dk1` | `text` |
| `dk2`, else `dk1` mixed 40 % toward `bg` | `muted` |
| `accent1` / `accent2` | `accent` / `accent2` |
| `lt2` or `dk2` mixed toward `bg` (a faint grey) | `line` |
| `hlink` | `link` (if `hlink` equals `accent1`, keep it but headings on slides with a link go to `text` / `emph`) |
| the first green-ish `accent1`–`accent6` that passes 4.5:1 and ≠ `hlink`, else `1A7F37` (light bg) / `56D364` (dark bg) | `emph` |
| `accent1` | `dots` (`dots_alpha` 0.18 when `bg` relative luminance > 0.5, else 0.36 — the same rule `scene_to_pptx.py` applies if `dots_alpha` is left out) |
| `accent1`–`accent6` | `chart` |
| `majorFont` latin / `minorFont` latin | title / body latin font (`font_latin` per shape) |
| `ea` typeface if set, else Meiryo | `fonts.ea` |

Then run `check_theme_contrast.py`; if an accent fails as text, darken/lighten only that use and say
so. Take only colours and fonts from the template — not its layouts, pictures or logos.
