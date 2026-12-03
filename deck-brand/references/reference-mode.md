# Mode B「既存資料の見た目を借りる」: 手順の詳細

各 phase の代表的な手順とコマンド例。`scripts/` はこのスキル同梱のフォルダ（読み取り専用。実行・import するだけ）。

## COPY

0. 権利を確認する: ユーザー自身の資料・自社テンプレート・再利用許諾のある資料か。顧客やイベントから受け取った deck なら、使ってよいかを先に聞く。

```powershell
$src = "<reference.pptx>"
$dst = "<new-topic>.pptx"
Copy-Item -LiteralPath $src -Destination $dst
```

参照は読み取り専用扱い。再ビルド用に未加工コピー（`reference.pptx`）も別に持ち、以降の編集は全部 `$dst` に対して行う。`zipfile.is_zipfile()` が真であることを確認する（OneDrive の未同期ファイルは 0 byte のことがある）。

## INSPECT

```powershell
python scripts\inspect_reference.py <reference.pptx>
```

確認すること:

- slide size（16:9 / 4:3）
- theme colors（dk1/lt1/dk2/lt2/accent1-6）と **実際に描かれている色**（`colours actually drawn`）。テンプレは theme accent と違う色で描いていることがあるので、実際の描画色を優先し、5 色程度に絞る
- majorFont / minorFont の latin と **ea（East-Asian）**
- layouts と placeholder idx（Title / Section / Title+Content / 白紙 など）
- 各スライドの hidden と slide 固有背景、既存 sections

## RESEARCH

公式 docs / repo / changelog を Web fetch ツール（Copilot CLI `web_fetch` / VS Code `web/fetch`）で複数取得し、対象機能と最新仕様を把握。

- 製品公式 docs（概念・howto・getting-started）
- 公式 GitHub repo の README
- changelog.md（直近 2-3 リリース分）
- 価格 / 対象プランは特に注意（一次情報の表記が他より新しいことがある）

例:

```text
web_fetch https://docs.github.com/en/copilot/concepts/agents/github-copilot-app
web_fetch https://raw.githubusercontent.com/github/app/main/README.md
web_fetch https://github.com/github/app/blob/main/changelog.md
```

## PLAN

チャットに Markdown 表で出して合意を取る（SQL `todos` や `new_deck` テーブルを使える host ではそれでもよい）。参照 deck のセクション数・枚数に縛られず、新トピックに合わせて再設計する。

```markdown
| # | Section | Layout (template) | Title | 要旨 | Source |
|---|---|---|---|---|---|
| 1 | - | Title Slide | XXX 概要 | 対象読者と目的 | docs.github.com/... |
| 2 | A. Overview | Title and Content | XXX とは | ... | ... |
```

## WIPE

```python
import sys
sys.path.insert(0, r"<このスキルの scripts フォルダ>")
from deck_helpers import *
from pptx import Presentation

prs = Presentation(r"<reference.pptx>")
drop_slides(prs)   # sldId を外し drop_rel で関係も切る。表紙だけ残すなら keep_positions={1}
```

- 残したスライドや新規スライドに slide 固有の `<p:bg>` があれば `remove_own_bg(slide)`。
- `scrub_core_properties(prs)` で作成者・タイトル・コメントなどのファイル プロパティを消す。保存前に `drop_revision_parts(prs)`、保存後に `scrub_package(<新ファイル>)` で変更履歴と app.xml の旧タイトル一覧も消す（新ファイルにだけ使う）。
- 確認: 新ファイルの全 part（slides / notesSlides / docProps / comments）を zip で開き、参照元の顧客名・案件名・金額などが 0 件であることを検索で確かめる。
- マスター / レイアウトに他社名・顧客ロゴ・案件名が焼き込まれていないか、`inspect_reference.py` の出力とレンダー画像で確認する。あればユーザーに確認してから外す（自社テンプレートのロゴは残す）。
- hidden slide を残す場合は `show="0"` を維持し、ページ番号は絶対インデックスで振る。

## BUILD

`build.py` 1 本に全スライドを書く。毎回 `reference.pptx` から作り直して 1 ファイルに保存する（冪等）。`deck_helpers` の関数を使う:

- `set_title` / `remove_empty_placeholders`: title placeholder に入れてマスター書式を継承し、空の body を消す
- `add_text` / `add_card`: 角丸 + 上端カラーバー + title + body。寸法は自動でクランプされる
- `add_source_line`: 下部の `Source:` 行
- `add_slide_number`: レイアウトのページ番号 placeholder を複製
- `set_sections(prs, [("A. Overview", [1, 2, 3]), ...])`: セクション。`&` はそのまま渡す
- `no_bullets`: レイアウト由来の箇条書き記号を消す（表紙の日付・発表者など）

ルール:

- 色は必ず `RGBColor`（`rgb("1F4E79")`）。hex 文字列を直接渡さない。
- **すべての run** に `a:ea` を書く（`set_run_fonts` / `add_text` / `add_card` は自動）。placeholder に直接入れた文字も忘れない。
- 幅・高さは `clamp()` / `max(min_h, h - margin)` で負数を作らない。
- タイトル帯（マスター由来）に本文を被せない。本文は概ね y ≈ 1.3" 以下から。
- フッター・ロゴはテンプレの placeholder / master のものを使い、自作で重ねない。

## SCREENSHOTS

[screenshot-mask-pattern.md](screenshot-mask-pattern.md) を参照。説明図が欲しいだけなら、オリジナルの図を作る。第三者サイトの図版は転載しない。

## QA

サブエージェント（Copilot CLI `task` の `general-purpose` / VS Code `agent/runSubagent`）に全スライド PNG を見せて、issues を列挙させる。自分でも画像を一度見てから渡す。

```text
You are a strict visual designer. Inspect each slide image carefully.
Assume there are problems — find them all.

For each slide report: overlapping elements, text overflow, off-slide elements,
low contrast, inconsistent gaps, insufficient margins, leftover placeholder or
sample content from the reference deck, color-system drift (more than ~5 colors,
stray red/magenta), missing Source line, information density issues.

Read all N images, report ALL issues including minor ones.
Do not say "looks fine".
```

LibreOffice で描画する場合、日本語の豆腐（□）は欠陥ではなく、PDF 出力は hidden slide を飛ばすので画像番号とスライド番号がずれる。

## POLISH

QA 結果を 1 つのリストにまとめ、`build.py` を直して再ビルド → 再レンダー → 必要なら再 QA。色 system 統一、余白統一、約物（全角/半角、括弧）統一を優先する。大きく直した後は、新しいサブエージェントでもう一度 QA する。`.qa/` と PDF は最後に削除する。
