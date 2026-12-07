---
name: deck-motion
description: "Make moving slides: storyboard, a motion-graphics production brief (Markdown), an HTML deck with arrow-key motion transitions, and optionally an editable .pptx with native PowerPoint animations and Morph transitions, in a look the user picks first (light, dark, soft, free text, or a template's colours). Use for 動くスライド, 動く HTML スライド, アニメーション付きのスライド, 変形（Morph）で, モーショングラフィックスのパワポ, HTML スライドを pptx に. Not for MP4 video, static decks on a template or an existing deck's look, outline-only planning, or workshop decks."
argument-hint: "スライドの骨子（話の流れ）、読者、枚数、一次情報 URL。任意: 仕上がり（HTML まで / PowerPoint まで）、見た目の希望（ライト / ダーク / ソフト / 参考サイト / テンプレート .pptx）、動きの量、既存の HTML スライド"
user-invocable: true
license: CC BY-NC-SA 4.0
metadata:
  display-name: 動くスライド（アニメーション・変形付き）
  author: yamapan (https://github.com/aktsmm)
  source: https://github.com/aktsmm/Agent-Skills/tree/master/deck-motion
---

# deck-motion: 動くスライド（アニメーション・変形付き）

かっこいいカンファレンス風のモーショングラフィックスを HTML で作り、希望があればその動きを保ったまま
**編集できる PowerPoint**（標準アニメーション＋変形トランジション）に落とし込む。HTML だけで完成させることもできる（step 0 の Q0）。

## When to Use

- 「動くスライドを作って」「アニメーション付きのスライドにして」
- 「動く HTML スライドを作って」「ブラウザで発表する動くスライドを」（HTML まで、.pptx なし）
- 「変形（Morph）でつながるスライドにして」「モーショングラフィックスのパワポを作って」
- 「この HTML スライドを pptx に」「このアニメーションを保ったまま PowerPoint にできる？」
- 「明るいスライドで動きのある資料を」「ベージュ系のやわらかい動くスライドで」（見た目は step 0 で必ず確認する）
- A talk outline (e.g. ①〜④) plus "cool conference-style design, with motion"

## When NOT to Use

- MP4 / 動画ファイルとして書き出す動画づくり — this skill delivers HTML (and .pptx when chosen) only
- テンプレートや既存資料の体裁に合わせて作る静的な資料（アニメーションなし）
- 構成・アウトラインだけを考えたいとき（スライドはまだ作らない）
- ワークショップ・研修の進行用資料（ワーク、タイムテーブル、配布物中心）

## Workflow

Work in `working/<deck>/` (scratch) and publish finished files to `output/`. Keep the user's outline order and wording; do not invent claims.

0. **Finish, look and motion hearing (every time)** — before anything else, ask the seven questions below
   (Q0–Q6) in **one** confirmation, in table order (Q6 sits right after Q3 because it sets the speed;
   use the host's question tool when it has one, otherwise one message). Never skip it and never pick a look silently — not even for 「おまかせで」.

   | # | Topic | Question | Options |
   |---|---|---|---|
   | Q0 | 仕上がり | どこまで作りますか？ | HTML まで（動く HTML スライドで完成。ブラウザで発表・共有）/ PowerPoint まで（HTML で確認後、編集できる .pptx に変換。アニメーション・変形付き） |
   | Q1 | テイスト | スライドのテイストを選んでください。当てはまらなければ自由な言葉でも構いません（例:「〇〇のチャートみたいなテイスト」） | ライト＆クリーン（白に近い背景＋青）/ ダーク・カンファレンス（濃紺）/ ソフト・ウォーム（ベージュ系）/ テンプレートに合わせる（手持ちの .pptx/.potx の配色） |
   | Q2 | 参考イメージ | 参考にしたい雰囲気・資料・サイトがあれば自由に（空欄可） | open text, optional |
   | Q3 | 動きの量 | 動きの量はどのくらいにしますか？（パーツが出てくる速さは、次の「発表の場」で決めます） | 控えめ（1 枚 2 つまで。フェード中心）/ 標準（3 つまで。ワイプやズームも）/ 派手め（4 つまで。動きの道筋や大きめの変形も） |
   | Q6 | 発表の場 | どんな場で発表しますか？パーツが出てくる速さを合わせます。ほかの倍率は自由に書けます（例:「1.25 倍」） | 対面・慣れた聴衆（既定の速さ、slow 1.0）/ オンライン（Teams の画面共有など、1.5 倍の長さ、slow 1.5）/ 学生・初学者向け（オンラインを含む、1.75 倍の長さ、slow 1.75） |
   | Q4 | 背景の波 | 背景にドットの波（ゆっくりループ）を入れますか？ | 入れる / 入れない |
   | Q5 | 見本 | 最初に表紙 1 枚だけの見本で色味を確認しますか？ | 見本を出す / 出さない |

   Turn the answers into tokens with [references/themes.md](references/themes.md) (preset, free text,
   or template), run `scripts/check_theme_contrast.py` on the result and fix every FAIL, then state the
   theme in one line (「テーマ: …」). Q0 sets the route: HTML まで → steps 1–3, then 5H and 6H (no .pptx);
   PowerPoint まで → steps 1–6. Q3 → the motion-amount table in the production brief; Q6 →
   `deck.motion.slow` (1.0 / 1.5 / 1.75, or the number the user wrote) in the brief, the scene spec and the
   HTML; Q4 = 入れない → no `dots` shape and no background loop. If the user leaves Q1 to you, pick the preset that fits the
   audience and say which and why in that line.
0b. **Sample (only when Q5 = 見本を出す)** — build `working/<deck>/theme-sample.html` as described in
   [references/html-slides.md](references/html-slides.md), publish it to `output/`, show it, and
   **wait for the user's OK on the colours before step 1.** With 「出さない」, the colours are confirmed at step 3.
1. **Storyboard** — follow [references/storyboard.md](references/storyboard.md). One idea per scene,
   moving elements per the Q3 amount (標準 ≤ 3), every motion has a meaning, persistent objects named,
   non-native effects flagged with a substitute. Show a short summary (not the raw file).
2. **Production brief (Markdown)** — follow [references/production-brief.md](references/production-brief.md):
   the chosen theme's tokens, the motion amount, per-scene layout/sequence/timing, `!!` Morph names, the
   HTML↔PowerPoint mapping column, icons, sources. Written so a generative-AI builder could execute it.
3. **HTML slides** — follow [references/html-slides.md](references/html-slides.md): one self-contained
   `deck.html` in the chosen theme; ←/→ keys and ◀ ▶ buttons advance with motion. Publish to `output/`,
   show it, and **wait for the user's OK before going on** (both routes). After the OK: PowerPoint まで →
   step 4; HTML まで → skip steps 4–6 (no scene spec, no `scene_to_pptx.py`, no `check_motion_pptx.py`)
   and go to 5H.
4. **Convert to .pptx** — write the scene spec ([references/scene-spec.md](references/scene-spec.md))
   from the brief (`deck.theme` = the chosen preset or token set; the script stops without it), then run:
   ```bash
   python <skill-dir>/scripts/scene_to_pptx.py working/<deck>/scenes.json working/<deck>/deck.pptx \
     --report working/<deck>/substitutions.json
   ```
   - Every scene → editable text boxes and shapes (python-pptx), Japanese font in `a:ea`.
   - Native animations in `p:timing`: fade, float-in（フロートイン）, fly-in, zoom, wipe, motion path;
     the background dot wave (when chosen) loops (`repeatCount="indefinite"`, auto-reverse).
   - Morph transition (`mc:AlternateContent` + `p159:morph`, fade fallback); objects that should glide
     between slides share the same `!!name`.
   - Count-up, blur, typewriter → nearest native effect. **List every substitution to the user.**
5. **QA** — follow [references/qa.md](references/qa.md): `scripts/check_motion_pptx.py` (reload,
   well-formed XML, transition + effect counts per slide, `!!` pairs, `a:ea`, text-contrast and link-hygiene WARNs),
   LibreOffice render to PNG for layout and readability in the chosen theme, then the link audit (qa.md §4 —
   show the user the list of links and of link-looking text without a link). LibreOffice does not play
   animations or Morph — the XML check is the proof; ask the user to confirm in PowerPoint Slide Show.
6. **Deliver** — copy `deck.pptx`, `deck.html`, `storyboard.md`, `production-brief.md` to `output/`
   under new names (never overwrite an existing file), check each file exists, then confirm with the output format below.

**HTML まで (Q0) — steps 5H and 6H replace steps 4–6:**

5H. **QA (HTML only)** — ← / → keys and ◀ ▶ buttons move forward and back through every slide; each
   slide's motion plays (entrances, Morph-like glides, the dot-wave loop when chosen); contrast checked
   with code against the chosen theme (`scripts/check_theme_contrast.py`, plus any colour used in
   `deck.html` outside the tokens); a screenshot of each slide (headless browser) for overflow,
   Japanese line breaks and readability; finally the link audit (qa.md §4) — show the user both lists.
6H. **Deliver (HTML only)** — copy `deck.html`, `storyboard.md`, `production-brief.md` to `output/`
   under new names, check each file exists, then confirm with the HTML-only output format below. Say that
   a PowerPoint can still be made later from the same brief if asked.

## Theme

- **Colours come only from step 0** — token sets and mapping procedures are in
  [references/themes.md](references/themes.md). There is no default look.
- Layout language for every theme: small uppercase kicker, thin accent bar, rounded cards in the
  theme's card style, dot-wave background when chosen.
- **Dots stay off the footnote:** the dot-wave band ends above the footnote / source line — band bottom
  ≤ footnote top − 0.15 in (footnotes sit at y ≥ 6.8 in on the 7.5 in canvas, so the band ends by ≈ 6.65 in).
  `check_motion_pptx.py` WARNs when a dot wave overlaps linked text.
- Inspired by modern tech-conference sessions — **never copy** Microsoft or third-party slides,
  templates, illustrations or logos.
- **Links and emphasis (colour):** `link` (blue + underline) is for links only, never for emphasis.
  Keyword emphasis = `emph` (a green) in bold, no underline, never the link colour. Kickers, card headings
  and labels stay `accent`, but on a slide that has a link they use `text` or `emph`. Decorative blue
  (bar, outlines, dots, a hero number away from the link line) may stay. Details: themes.md.
- Contrast: body text ≥ 4.5:1 against bg and surface, large titles ≥ 3:1 — checked with code.
- Fonts: Segoe UI (latin) + Meiryo (`a:ea`); title 32–40 pt, body ≥ 18 pt, footnote 11 pt. A template's
  fonts replace these when the user chose テンプレートに合わせる.
- Motion: by the Q3 amount (table in the production brief); 標準 = entrances base 0.5–0.8 s ×
  `deck.motion.slow` from Q6 (e.g. 0.6 s × 1.75 ≈ 1.05 s), 0.15 s stagger, background wave 2.4 s per
  sweep, auto-reverse (片道 2.4 秒・往復 4.8 秒; not × `slow`), Morph 1.5–2 s.
- Speed comes from Q6 (対面 1.0 / オンライン 1.5 / 学生・初学者 1.75, or the user's multiplier), with no
  separate confirmation; change only `slow` — HTML and .pptx both use base `dur` × `slow`.

## Icons and sources

- Official product icons only from the user's own icon catalog (a .pptx of approved product icons whose
  location the user gives; ask if unknown). Read it, extract the picture as-is, pass it as an `image` shape.
- If an icon is not in the catalog, say "<product> のアイコンはカタログにありません" — do not draw a
  line-art substitute or use a look-alike.
- Every cited source appears on the slide with its URL as a real hyperlink (`link` in the spec).
- Every URL, domain (github.com/…, aka.ms/…), source item and SNS handle (X `@handle` →
  `https://x.com/<handle>`) gets a link; nothing else does. In the pptx spec that is a `link` on the
  run; in HTML an `<a href>`.

## Output format (chat)

```
✅ 動くスライドを作成しました（N 枚）
テーマ: ライト＆クリーン（白に近い背景＋青アクセント）／動き: 標準／発表の場: 学生・初学者向け（1.75 倍）／背景の波: あり
- PowerPoint: output/<deck>.pptx — 文字・図形は編集可、アニメーション M 個、変形（Morph）K 箇所、背景ループ（波ありの場合）
- HTML 版: output/<deck>.html（← → で遷移）
- ストーリーボード / 制作指示書: output/storyboard.md, output/production-brief.md
置き換えた動き:
- スライド 3「×100」: 数値カウントアップ → ズーム
- スライド 4「VS」: ブラー → フェード
アイコン: <使用したもの> / カタログに無いもの: <あれば>
確認のお願い: PowerPoint のスライドショーで動きと変形を確認してください。
```

HTML まで (Q0):

```
✅ 動く HTML スライドを作成しました（N 枚）
テーマ: ライト＆クリーン（白に近い背景＋青アクセント）／動き: 標準／発表の場: 学生・初学者向け（1.75 倍）／背景の波: あり
- HTML: output/<deck>.html（← → キー・◀ ▶ ボタンで遷移）
- ストーリーボード / 制作指示書: output/storyboard.md, output/production-brief.md
アイコン: <使用したもの> / カタログに無いもの: <あれば>
確認のお願い: ブラウザで開いて、← → で動きを確認してください。
PowerPoint（.pptx）が必要になったら、同じ制作指示書から後で作れます。
```

## Guardrails

- Always run step 0 (Q0–Q6 in one confirmation) before the storyboard, even for 「おまかせで」; never fall
  back to a default look or reuse a previous deck's theme without asking.
- With Q5 = 見本を出す, do not start the storyboard before the user's OK on the sample.
- Do not skip the user's OK on the HTML (step 3) — on both routes, before converting or delivering.
- When Q0 = HTML まで, never convert to .pptx (no scene spec, `scene_to_pptx.py`, `check_motion_pptx.py`)
  unless the user asks for a PowerPoint later; then run steps 4–6 from the same brief.
- Compute contrast with code (`check_theme_contrast.py`, plus `check_motion_pptx.py` for .pptx); fix every
  contrast WARN on body text before delivery, or tell the user which text stays below 4.5:1 and why.
- Free-text or template themes take inspiration only — never copy third-party/Microsoft templates,
  logos, illustrations or exact brand palettes.
- Never claim an effect was preserved when it was substituted; list all substitutions.
- Do not invent facts, numbers or quotes for the talk; mark opinion as opinion; cite with URLs.
- Do not copy Microsoft or third-party slide assets; icons only from the user's catalog.
- Run the link audit (qa.md §4) before delivery on both routes and show the user both lists; fix every
  missing link and every non-link text in the link colour.
- Write deliverables only under `working/` and publish to `output/`; never overwrite the user's files.
- If `check_motion_pptx.py` reports FAIL, fix the spec and rebuild — do not deliver a failing deck.

## Bundled files

| File | Purpose |
|---|---|
| `scripts/scene_to_pptx.py` | Scene spec (JSON/YAML) → editable pptx with native animations + Morph |
| `scripts/deck_theme.py` | Theme presets and contrast maths shared by the scripts |
| `scripts/check_motion_pptx.py` | Static QA of animation/transition XML + text contrast per slide + link / dot-wave WARNs |
| `scripts/check_theme_contrast.py` | Step 0 contrast check of a preset or token set (incl. `link` ≠ `emph`) |
| `examples/sample-agent-security.json` | Tested 4-slide sample (エージェント時代のデータセキュリティ), dark-conference |
| `examples/sample-agent-security-light.json` | The same 4 slides in light-clean |
| `references/themes.md` | Step 0 presets, free-text and template mapping, contrast rule |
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
