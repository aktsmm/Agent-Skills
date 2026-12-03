---
name: deck-motion
description: "Make moving slides: storyboard, a motion-graphics production brief (Markdown), an HTML deck with arrow-key motion transitions, and an editable .pptx with native PowerPoint animations and Morph transitions. Use for 動くスライド, アニメーション付きのスライド, 変形（Morph）で, モーショングラフィックスのパワポ, HTML スライドを pptx に, or keeping an HTML deck's motion in PowerPoint. Not for MP4 video, static decks on a template or an existing deck's look, outline-only planning, or workshop decks."
argument-hint: "スライドの骨子（話の流れ）、読者、枚数、デザインの雰囲気、参照する一次情報 URL。任意: 既存の HTML スライド"
user-invocable: true
license: CC BY-NC-SA 4.0
metadata:
  display-name: 動くスライド（アニメーション・変形付き）
  author: yamapan (https://github.com/aktsmm)
  source: https://github.com/aktsmm/Agent-Skills/tree/master/deck-motion
---

# deck-motion: 動くスライド（アニメーション・変形付き）

かっこいいカンファレンス風のモーショングラフィックスを HTML で作り、その動きを保ったまま
**編集できる PowerPoint**（標準アニメーション＋変形トランジション）に落とし込む。

## When to Use

- 「動くスライドを作って」「アニメーション付きのスライドにして」
- 「変形（Morph）でつながるスライドにして」「モーショングラフィックスのパワポを作って」
- 「この HTML スライドを pptx に」「このアニメーションを保ったまま PowerPoint にできる？」
- A talk outline (e.g. ①〜④) plus "cool conference-style design, with motion"

## When NOT to Use

- MP4 / 動画ファイルとして書き出す動画づくり — this skill delivers HTML + .pptx only
- テンプレートや既存資料の体裁に合わせて作る静的な資料（アニメーションなし）
- 構成・アウトラインだけを考えたいとき（スライドはまだ作らない）
- ワークショップ・研修の進行用資料（ワーク、タイムテーブル、配布物中心）

## Workflow

Work in `working/<deck>/` (scratch) and publish finished files to `output/`. Keep the user's outline order and wording; do not invent claims.

1. **Storyboard** — follow [references/storyboard.md](references/storyboard.md). One idea per scene,
   ≤ 3 moving elements, every motion has a meaning, persistent objects named, non-native effects
   flagged with a substitute. Show a short summary (not the raw file).
2. **Production brief (Markdown)** — follow [references/production-brief.md](references/production-brief.md):
   design tokens, per-scene layout/sequence/timing, `!!` Morph names, the HTML↔PowerPoint mapping
   column, icons, sources. Written so a generative-AI builder could execute it.
3. **HTML slides** — follow [references/html-slides.md](references/html-slides.md): one self-contained
   `deck.html`; ←/→ keys and ◀ ▶ buttons advance with motion. Publish to `output/`, show it, and
   **wait for the user's OK before step 4.**
4. **Convert to .pptx** — write the scene spec ([references/scene-spec.md](references/scene-spec.md))
   from the brief, then run:
   ```bash
   python <skill-dir>/scripts/scene_to_pptx.py working/<deck>/scenes.json working/<deck>/deck.pptx \
     --report working/<deck>/substitutions.json
   ```
   - Every scene → editable text boxes and shapes (python-pptx), Japanese font in `a:ea`.
   - Native animations in `p:timing`: fade, float-in（フロートイン）, fly-in, zoom, wipe, motion path;
     the background dot wave loops (`repeatCount="indefinite"`, auto-reverse).
   - Morph transition (`mc:AlternateContent` + `p159:morph`, fade fallback); objects that should glide
     between slides share the same `!!name`.
   - Count-up, blur, typewriter → nearest native effect. **List every substitution to the user.**
5. **QA** — follow [references/qa.md](references/qa.md): `scripts/check_motion_pptx.py` (reload,
   well-formed XML, transition + effect counts per slide, `!!` pairs, `a:ea`), LibreOffice render to
   PNG for layout. LibreOffice does not play animations or Morph — the XML check is the proof; ask the
   user to confirm in PowerPoint Slide Show.
6. **Deliver** — copy `deck.pptx`, `deck.html`, `storyboard.md`, `production-brief.md` to `output/`
   under new names (never overwrite an existing file), check each file exists, then confirm with the output format below.

## Design defaults

- Dark, modern conference-breakout look: deep navy background, white type, one cyan accent and one
  violet contrast colour, small uppercase kicker, thin accent bar, rounded outlined cards, dot-wave
  background. Inspired by large tech-conference breakout sessions — **never copy** Microsoft or
  third-party slides, templates, illustrations or logos.
- Fonts: Segoe UI (latin) + Meiryo (`a:ea`); title 32–40 pt, body ≥ 18 pt, footnote 11 pt.
- Motion: 0.5–0.8 s entrances, 0.15 s stagger, slow 4 s background loop, Morph 1.5–2 s.

## Icons and sources

- Official product icons only from the user's own icon catalog (a .pptx of approved product icons whose
  location the user gives; ask if unknown). Read it, extract the picture as-is, pass it as an `image` shape.
- If an icon is not in the catalog, say "<product> のアイコンはカタログにありません" — do not draw a
  line-art substitute or use a look-alike.
- Every cited source appears on the slide with its URL as a real hyperlink (`link` in the spec).

## Output format (chat)

```
✅ 動くスライドを作成しました（N 枚）
- PowerPoint: output/<deck>.pptx — 文字・図形は編集可、アニメーション M 個、変形（Morph）K 箇所、背景ループ
- HTML 版: output/<deck>.html（← → で遷移）
- ストーリーボード / 制作指示書: output/storyboard.md, output/production-brief.md
置き換えた動き:
- スライド 3「×100」: 数値カウントアップ → ズーム
- スライド 4「VS」: ブラー → フェード
アイコン: <使用したもの> / カタログに無いもの: <あれば>
確認のお願い: PowerPoint のスライドショーで動きと変形を確認してください。
```

## Guardrails

- Do not skip the user's OK on the HTML (step 3) before converting.
- Never claim an effect was preserved when it was substituted; list all substitutions.
- Do not invent facts, numbers or quotes for the talk; mark opinion as opinion; cite with URLs.
- Do not copy Microsoft or third-party slide assets; icons only from the user's catalog.
- Write deliverables only under `working/` and publish to `output/`; never overwrite the user's files.
- If `check_motion_pptx.py` reports FAIL, fix the spec and rebuild — do not deliver a failing deck.

## Bundled files

| File | Purpose |
|---|---|
| `scripts/scene_to_pptx.py` | Scene spec (JSON/YAML) → editable pptx with native animations + Morph |
| `scripts/check_motion_pptx.py` | Static QA of animation/transition XML per slide |
| `examples/sample-agent-security.json` | Tested 4-slide sample (エージェント時代のデータセキュリティ) |
| `references/storyboard.md` | Step 1 guide |
| `references/production-brief.md` | Step 2 template + HTML↔PowerPoint mapping |
| `references/html-slides.md` | Step 3 HTML requirements |
| `references/scene-spec.md` | Step 4 input format and limits |
| `references/qa.md` | Step 5 checks and fixes |

## Limitations

- Morph needs PowerPoint 2019 / Microsoft 365 (older versions show a fade).
- Particles, WebGL, video backgrounds and true blur cannot be converted; a still frame or the nearest
  native effect is used and reported.
- Motion paths are linear segments; complex easing curves are approximated.
