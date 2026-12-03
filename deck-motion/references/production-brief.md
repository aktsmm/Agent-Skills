# Motion-graphics production brief for slides (step 2)

The brief turns the storyboard into **precise build instructions** — written as if handing it to a
generative-AI builder (or to yourself in step 3). Save it as `working/<deck>/production-brief.md`.
It is also the source of the scene spec used in step 4, so be exact with sizes and timing.

## 1. Global design tokens

```yaml
canvas: 1920x1080 (HTML)  /  13.333 x 7.5 in (pptx, 16:9)
palette:
  bg: "#0B1020"        # deep navy, not pure black
  surface: "#141B2E"   # cards
  text: "#FFFFFF"
  muted: "#9AA4B2"
  accent: "#4CC2FF"    # primary
  accent2: "#A78BFA"   # contrast / "other side"
fonts:
  latin: "Segoe UI"     # HTML fallback: system-ui
  ea: "Meiryo"          # Japanese; HTML fallback: "Noto Sans JP"
type_scale_pt: {kicker: 14, title: 32-40, body: 18-24, hero_number: 96, footnote: 11}
motion:
  default_dur_s: 0.6
  easing: ease-out (entrances), ease-in-out (paths)
  stagger_s: 0.15
background: dot wave, accent at 30% opacity, slow loop (4 s, auto-reverse)
```

Style: dark, modern conference-breakout look — generous margins (0.8 in), a small uppercase kicker
above the title, one thin accent bar, rounded cards with a 1 pt accent outline. Inspired by large
tech-conference sessions, but **never copy** their slides, templates, logos or imagery.

## 2. Per-scene block (repeat for every scene)

```markdown
### Scene 03 — エージェント自体の数が膨大に
- Message: エージェントの増加 = 攻撃面と権限管理の課題
- Layout: kicker (0.8,0.55) / title (0.8,1.15, w11.5) / hero number left (0.8,2.2) / bullets right (6.2,2.4)
- Persistent (morph): !!bg-dots, !!accent-bar (w 0.8 → 2.2), !!kicker, !!title
- Sequence:
  1. after transition: hero "×100" — HTML: count-up 0→100 (0.8 s) | pptx: zoom (substitute)
  2. click: bullet 1 wipe from left (0.5 s)
  3. after previous: bullet 2 wipe from left (0.5 s)
- Icons: Azure AI Foundry (from icon catalog) — or "MISSING: <name>" if not in catalog
- Sources: https://... (shown as clickable footnote)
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

- [ ] Tokens block complete; Japanese font set
- [ ] Every scene has coordinates, sequence with triggers (click / with / after) and durations
- [ ] Every persistent object has a `!!` name and appears on adjacent scenes
- [ ] Every substitute is listed in the mapping column
- [ ] Every source has a URL; every icon is from the catalog or marked MISSING
