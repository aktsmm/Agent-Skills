---
name: deck-brand
description: "Build a PowerPoint deck in an existing look: Mode A builds on the user's own .pptx/.potx template (keeps master, layouts, theme, Japanese EA fonts); Mode B keeps a reference deck's look and replaces all content from primary sources. Outline approval first, verified links, render QA with a fresh-eyes review. Use for このテンプレで提案資料作って, ブランド/マスターを保ったまま作って, この deck の体裁で別テーマの資料を作って, 既存 PPTX を流用して別テーマで作り直す, make a deck on my template. Not for outline-only planning, workshop decks, animated or Morph slides, videos, deck translation, or a deck with no template or reference deck."
argument-hint: "<template.pptx|.potx または reference.pptx> のパス、新しいテーマ、読者、一次情報 URL / 出典。任意: モード（A テンプレート / B 既存資料）"
user-invocable: true
license: CC BY-NC-SA 4.0
metadata:
  display-name: テンプレート・既存資料の体裁で作る
  author: yamapan (https://github.com/aktsmm)
  source: https://github.com/aktsmm/Agent-Skills/tree/master/deck-brand
---

# テンプレート・既存資料の体裁で作る（deck-brand）

すでにある「見た目」の上に新しい資料を作る skill。見た目の出どころで 2 つのモードに分かれ、前後の工程（事実集め・骨子の合意・日本語フォント・リンク確認・QA・納品）は共通。

## モードの選び方

| モード | こんなとき | 出発点 | 詳細 |
|---|---|---|---|
| **A「テンプレートから作る」** | 「このテンプレで提案資料作って」「ブランド / マスターを保って」 | ユーザーの .pptx / .potx テンプレート（サンプルスライドは捨てる） | [references/template-mode.md](references/template-mode.md) |
| **B「既存資料の見た目を借りる」** | 「この deck の体裁で別テーマの資料を作って」「既存 PPTX を流用して別テーマで作り直す」 | 完成済みの参照 deck（中身は全部入れ替え、章立ても作り直す） | [references/reference-mode.md](references/reference-mode.md) |

迷ったら 1 回だけ聞く:「空のテンプレートから作りますか、それとも既存の資料の見た目を借りて中身を入れ替えますか？」

## When to Use

- 提案資料・説明資料・定例資料・顧客向け deck を、ユーザーのテンプレートで作る
- 既存の deck の体裁（レイアウト・フッター・フォント・配色）のまま、別の製品・テーマの資料に作り替える
- マスター、レイアウト、テーマ色、日本語フォント（BIZ UDPGothic、游ゴシックなど）を崩したくない
- 複数の顧客で使い回せる汎用の説明資料に仕立て直す（脱ブランド化）

## When NOT to Use

- 構成（骨子）だけを考えたいとき。このスキルはファイルまで作る
- ワークショップ・勉強会の資料を調査から一気に作るとき
- アニメーションや変形（Morph）付きのスライド、動画づくり
- deck の翻訳、テンプレートも参照 deck も無い新規の資料
- 文章だけの回答、Word / Excel / PDF の成果物
- 第三者の資料や Web の図版・スクリーンショットをそのまま写すこと（オリジナルを作る）

## 共通の流れ

```
1 事実集め → 2 素材の取得・権利確認 → 3 骨子の合意 → 4 組み立て（A / B） → 5 日本語フォント → 6 リンク確認 → 7 QA → 8 納品
```

1. **事実を集める**: 製品の仕様・プラン・価格・日付は記憶に頼らず、公式ページを Web fetch ツールで開いて本文を確認する（Microsoft 製品は Microsoft Learn と公式ロードマップを優先）。見つからない事実は `[要確認]`。名前・数字・日付・URL を作らない。
2. **素材の取得と権利確認**: テンプレート / 参照 deck のパスが曖昧なら候補を出して 1 件選んでもらう。原本は読むだけにし、作業用コピーを作る。`zipfile.is_zipfile()` で実体を確認する。Mode B は先に権利を確認する（ユーザー自身・自社のもの、再利用の許諾があるものだけ。顧客・パートナー・イベントから受け取った deck は使う前に聞く）。
3. **骨子を出して合意を取る（作る前に必ず）**: Markdown 表で `# | Section | Layout（テンプレートの実名） | Title | 要旨 | Source`。Mode B は参照の章数・枚数に縛られず、新しいテーマに合わせて章立てを作り直す。合意前にスライドを作らない。
4. **組み立てる**: 共通ルールは下の Core Rules。Mode A はサンプルスライドを抜いてレイアウトから組む。Mode B は参照の中身・ノート・プロパティを消して全スライドを作り直す。手順は各モードの reference。
5. **日本語フォント（a:ea）**: すべての run に Latin 書体とテンプレートの East-Asian 書体（`a:ea`、`a:cs`。例: BIZ UDPGothic）を書く。placeholder に直接入れた文字も忘れない。
6. **参照リンクは確認済みのものだけ**: 公式ページを開いて確かめてから `run.hyperlink.address` に入れる。URL を作らない。
7. **QA**: レンダーして画像にし、自分で見たうえで、新しいサブエージェントに全画像を渡して批評させる（重なり、はみ出し、参照の残り、色の揺れ、Source 行の欠け）。自己評価だけで終えない。
8. **納品**: 新しい名前で保存し（既存ファイルを上書きしない）、保存先に実在することを確認してから報告する。

## Core Rules

- **One file, not multiple drafts.** 元のファイルを作業用にコピーし、`build.py` 1 本で毎回そこから作り直す。`_v2` などの下書きを増やさない。
- **Lock-first.** 編集前に対象 PPTX を開いている PowerPoint を確認し、未保存の変更がないことをユーザーに確認してから閉じる。確認なしに強制終了しない。OneDrive 同期完了を待つ。
- **Layout reset (Mode B).** 参照のコンテンツスライドは原則「白紙」レイアウトに切替え、slide 固有の `<p:bg>` を除去する。やらないと旧テンプレの装飾が透ける。
- **No negative dimensions.** 幅・高さは `clamp()` / `max(min_h, h - margin)` でクランプする。負数は保存できても PowerPoint で開けなくなる。
- **COM cache bypass.** 編集正本は 1 ファイルのまま、COM Open / Export は毎回別名の検証専用コピーで行う。検証後は自分が作ったコピーだけ削除する。
- **Primary source over memory.** 仕様・対象プラン・価格は一次情報で確認する。各コンテンツスライドの下部に `Source:` 行を置く。
- **Colors are `RGBColor` objects**（hex 文字列を渡さない）。5 色程度に絞り、テンプレートの実際の描画色から選ぶ。
- **Sections.** `python-pptx` は PowerPoint セクションを持たない。`deck_helpers.set_sections()`（名前の `&` を自動でエスケープ）を使う。
- **Layout consistency before content polish.** 全スライドが収まる、セクションが正しい、ページ番号が通る、フッターが揃う、を先に確認してから中身を直す。ページ番号は hidden を含む絶対番号で振る。
- **Hide, don't delete; ask for what only the user knows.** 参照 deck の個人ネタ・前回固有のスライドを、依頼なしに削除しない。使わないものは `show="0"` で非表示にして残し、非表示・削除した枚を報告する。一次情報で埋められない回固有の内容（紹介する店・小ネタ・コメント）は、旧版の内容を残さず、作る前にユーザーへ聞く。

## Guardrails

**権利・著作権**
- ユーザーが所有する、または再利用が許されたテンプレート / deck だけを使う。権利が不明なら使う前に聞く。
- BUILD の前に、参照に残る第三者・顧客の機密（他社名、ロゴ、案件名、数字、引用、スクリーンショット、ノート、ファイルのプロパティ）を洗い出す。既定で削除し、ユーザーが確認した分だけ残す。
- 第三者の図版・画像は写さない。オリジナルの図か、ユーザー自身の素材を使う。
- 翻訳は派生物として扱う。再利用が許されるものだけを訳し、原典（タイトル・著者・URL）を明記する。

**破壊的操作**
- テンプレート / 参照 deck の原本を上書き・移動・削除しない。
- 常に新しいファイル名で保存し、既存ファイルを置き換える前に確認する。
- 削除してよいのは自分が作った作業ファイル（検証用コピー、`.qa/`、マスク前のスクリーンショット）だけ。

**品質・失敗時**
- ユーザー提供のスクリーンショットは PII をマスクしてから挿入する。マスク前の原本を成果物に入れない。
- テンプレートや参照が開けない（見つからない、0 byte、zip ではない）ときは止めて正しいファイルを聞く。記憶から作り直さない。
- 保存に失敗したら成功したように言わず、そのまま伝える。

## Done Criteria

- 元のファイルのコピーから作った 1 ファイルを正として反復できている
- 参照 deck のサンプル内容（テキスト・画像・ノート・コメント・プロパティ、マスター上の他社名・ロゴ）が残っていない（Mode B）
- 本文は一次情報の出典付き、リンクはすべて開いて確認済み
- 負の寸法、セクション XML のエスケープ、hidden の番号ずれを踏まず、COM Open が通る
- サブエージェントによる視覚 QA を 1 回以上回し、出力名が元と異なり、既存ファイルを上書きしていない
- チャットへの要約: モード、枚数、セクション一覧、使った一次情報 URL、残った `[要確認]`、QA で直した点と残した点

## References

- [references/template-mode.md](references/template-mode.md): Mode A の手順（テンプレート取得、組み立て、図版、納品、脱ブランド化）
- [references/reference-mode.md](references/reference-mode.md): Mode B の各 phase のコマンド例（COPY → … → POLISH）
- [references/pptx-and-xml-pitfalls.md](references/pptx-and-xml-pitfalls.md): 既知の COM / XML の罠
- [references/section-xml-template.md](references/section-xml-template.md): `p14:sectionLst` のひな型
- [references/screenshot-mask-pattern.md](references/screenshot-mask-pattern.md): 実機 UI の取得、PII マスク、挿入
- [scripts/inspect_reference.py](scripts/inspect_reference.py): テンプレート / 参照 deck の読み取り専用インスペクタ
- [scripts/deck_helpers.py](scripts/deck_helpers.py): drop_slides / set_title / add_card / set_run_fonts / add_source_line / add_slide_number / set_sections / scrub_* ほか
