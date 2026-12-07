# Motion-graphics production brief for slides (step 2)

The brief turns the storyboard into **precise build instructions** — written as if handing it to a
generative-AI builder (or to yourself in step 3). Save it as `working/<deck>/production-brief.md`.
It is also the source of the scene spec used in step 4, so be exact with sizes and timing.

## 1. Global design tokens

```yaml
canvas: 1920x1080 (HTML)  /  13.333 x 7.5 in (pptx, 16:9)
theme: light-clean     # the step-0 choice: light-clean | dark-conference | soft-warm | custom
palette:               # copy the chosen theme's token set from references/themes.md — never invent defaults
  bg: "#F7F9FC"        # example values = ライト＆クリーン
  surface: "#FFFFFF"   # cards
  text: "#1B2433"
  muted: "#5A6474"
  accent: "#0F62BE"    # primary
  accent2: "#6941C6"   # contrast / "other side"
  line: "#D5DCE6"      # thin outlines
  link: "#0969DA"      # hyperlinks only, underlined
  emph: "#1A7F37"      # keyword emphasis: bold, no underline, never = link
  dots: "#0F62BE"
  dots_alpha: 0.18
  chart: ["#0F62BE", "#6941C6", "#0E7C70", "#C2410C", "#B42318"]
card: white card, 1 pt line outline, radius 0.12   # the theme's card style
interpretation: ""     # free text / template only: the one-line 「テーマ: …」 you told the user
fonts:
  latin: "Segoe UI"     # HTML fallback: system-ui
  ea: "Meiryo"          # Japanese; HTML fallback: "Noto Sans JP"
type_scale_pt: {kicker: 14, title: 32-40, body: 18-24, hero_number: 96, footnote: 11}
motion:
  amount: 標準          # Q3: 控えめ | 標準 | 派手め — values from the table below
  default_dur_s: 0.6   # base dur written in the spec
  slow: 1.75           # deck.motion.slow, set by Q6 発表の場: 対面・慣れた聴衆 1.0 / オンライン 1.5 /
                       #   学生・初学者向け 1.75 (example value) / or the user's free-text multiplier.
                       #   played dur = base × slow: at 1.75 normal 0.6 → ≈1.05 s, small accent 0.3 → ≈0.5 s,
                       #   big emphasis 1.0 → 1.75 s (loops / delay / Morph not scaled)
  easing: ease-out (entrances), ease-in-out (paths)
  stagger_s: 0.15
background: dot wave in `dots` at `dots_alpha`, 2.4 s per sweep, auto-reverse — 片道 2.4 秒（往復 4.8 秒）   # or "none" when Q4 = 入れない
            # pptx: path "M 0 0 L 0.025 -0.02 E", dur 2.4, autorev, repeat indefinite
            # HTML: animation: wave 2.4s ease-in-out infinite alternate, travel 48px × 22px, dot diameter 0.05–0.10 in equivalent (≈7–14 px at 1920×1080)
            # band bottom ≤ footnote top − 0.15 in (footnotes at y ≥ 6.8 in → dots end by ≈ 6.65 in)
```

Style: modern conference-breakout look in the chosen theme — generous margins (0.8 in), a small
uppercase kicker above the title, one thin accent bar, rounded cards in the theme's card style.
**Footnote zone:** sources / footnotes sit at y ≥ 6.8 in (11 pt, one line); the dot-wave band ends
above it — dots `y + h` ≤ footnote top − 0.15 in, i.e. ≈ 6.65 in. Move the dots up (y) rather than
the footnote; `check_motion_pptx.py` WARNs when a dot wave overlaps linked text.
Inspired by large tech-conference sessions, but **never copy** their slides, templates, logos or imagery.

### Links and keyword emphasis

- `link` (blue + underline) is for links only. Every URL, domain (github.com/…, aka.ms/…,
  gh-cug.connpass.com), source item and SNS handle (X `@handle` → `https://x.com/<handle>`) gets a
  link; nothing else does. Write the URL in the scene block's Sources / per element.
- Keyword emphasis: `emph`, bold, no underline — the emphasis colour is never the link colour.
  Excluded from keyword emphasis: text that already has a link, text that is already bold
  (headings, kickers, labels), and text on a coloured band / fill.
- Kicker, card headings and labels use `accent` — except on a scene that has a link, where they use
  `text` or `emph`. Mark it in the scene block (e.g. `kicker: text (link on this scene)`).
  Decorative blue (accent bar, outlines, dots, a hero number away from the link line) may stay.

### Motion amount (Q3)

| | 控えめ | 標準 | 派手め |
|---|---|---|---|
| moving elements per scene | ≤ 2 | ≤ 3 | ≤ 4 (each still has a meaning) |
| entrance duration — base `dur` in the spec | 0.4–0.5 s | 0.5–0.8 s | 0.6–1.0 s |
| entrance duration — played, `slow` 1.0 (Q6 対面) | 0.4–0.5 s | 0.5–0.8 s | 0.6–1.0 s |
| entrance duration — played, `slow` 1.5 (Q6 オンライン) | 0.6–0.75 s | 0.75–1.2 s | 0.9–1.5 s |
| entrance duration — played, `slow` 1.75 (Q6 学生・初学者) | 0.7–0.9 s | 0.9–1.4 s | 1.05–1.75 s |
| stagger | 0.1 s | 0.15 s | 0.2 s |
| effects | fade, float only | + wipe, zoom, fly | + motion paths, zoom on key numbers |
| Morph duration | 1.0–1.5 s | 1.5–2 s | 2–2.5 s, larger moves of `!!` objects |
| background loop — per sweep (片道), auto-reverse so 往復 = ×2 (if Q4 = 入れる; absolute, not × `slow`) | 3.6 s | 2.4 s（往復 4.8 s） | 1.8 s |

## 2. Per-scene block (repeat for every scene)

```markdown
### Scene 03 — エージェント自体の数が膨大に
- Message: エージェントの増加 = 攻撃面と権限管理の課題
- Layout: kicker (0.8,0.55) / title (0.8,1.15, w11.5) / hero number left (0.8,2.2) / bullets right (6.2,2.4) /
  source (0.8,6.8) / !!bg-dots (-0.3,5.0, h1.6 — ends ≈6.6, clear of the source line)
- Persistent (morph): !!bg-dots, !!accent-bar (w 0.8 → 2.2), !!kicker, !!title
- Sequence:
  1. after transition: hero "×100" — HTML: count-up 0→100 (0.8 s) | pptx: zoom (substitute)
  2. click: bullet 1 wipe from left (0.5 s)
  3. after previous: bullet 2 wipe from left (0.5 s)
- Icons: Azure AI Foundry (from icon catalog) — or "MISSING: <name>" if not in catalog
- Sources: https://... (shown as clickable footnote, `link`, underlined) → kicker in `text` on this scene
- Emphasis: 「アタックサーフェス」 in bullet 1 (`emph`, bold)
- Speaker note: ...
```

## 3. HTML ↔ PowerPoint mapping (write the pptx column in the brief)

| HTML/CSS idea | Native PowerPoint | Notes |
|---|---|---|
| opacity 0→1 | fade (`effect: fade`) | exact |
| translateY + fade | float-in (`float`) | exact feel |
| slide in from edge | fly-in (`fly`, dir l/r/t/b) | |
| scale 0→1 | zoom (`zoom`) | |
| clip-path reveal | wipe (`wipe`, dir) | |
| keyframe move / loop | motion path (`path` + `repeat: indefinite`, `autorev`) | background wave |
| element persists & moves between scenes | Morph transition + `!!name` | same name on both slides |
| number count-up | **substitute** → zoom on final value | tell the user |
| blur in/out between scenes | **substitute** → fade / Morph | tell the user |
| typewriter | **substitute** → wipe from left | tell the user |
| particles, WebGL, video bg | not converted | keep a still frame; tell the user |

## 4. Icons and assets

- Official product icons come only from the user's own icon catalog (a .pptx of approved product icons whose
  location the user gives; ask if unknown).
  Extract the picture as-is. If an icon is not in the catalog, write `MISSING: <product>` in the brief
  and tell the user — never redraw it as a line drawing or pick a look-alike.
- Do not reuse Microsoft or third-party slide assets (backgrounds, illustrations, templates).

## 5. Brief checklist

- [ ] Tokens block copied from the chosen theme (themes.md) and contrast-checked; Japanese font set
- [ ] Motion amount, `slow` (Q6) and background (dots / none) match the step-0 answers
- [ ] Dot band ends ≥ 0.15 in above every footnote / source line
- [ ] Every scene has coordinates, sequence with triggers (click / with / after) and durations
- [ ] Every persistent object has a `!!` name and appears on adjacent scenes
- [ ] Every substitute is listed in the mapping column
- [ ] Every source has a URL; every icon is from the catalog or marked MISSING
- [ ] Every URL / domain / @handle is a link; no non-link text in `link`; emphasis only in `emph`
      (not on links, bold text or coloured bands); headings/labels on link scenes in `text` / `emph`
