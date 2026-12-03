# Mode A「テンプレートから作る」: 手順の詳細

ユーザー自身の .pptx / .potx テンプレートの上に、マスター・レイアウト・テーマ色・日本語（East-Asian）フォントを保ったまま、一次情報に基づく資料を作る。**骨子の合意が先、スライドは後。**

`scripts/` は読み取り専用のこのスキル同梱フォルダ。build script の先頭で `sys.path.insert(0, "<このスキルの scripts フォルダ>")` して `from deck_helpers import *` する。

## 1. 書く前に事実を集める

名前・日付・数字・URL を作らない。

- 製品の仕様・プラン・価格・日付は公式ページを Web fetch ツールで開いて確認する。Microsoft 製品は Microsoft Learn と公式ロードマップを優先し、取得日を記録する。
- ユーザーの手元資料（議事録、メモ、過去の deck）が根拠なら、そのファイルを読む。
- 見つからない事実は `[要確認]` と明記する。

## 2. 骨子（outline）を出して先に合意を取る

スライドごとの outline（タイトル + 1 行の意図、使うレイアウト名、流用か新規か）をチャットに Markdown で出す。ユーザーが「進めて」と言うまで作らない。構成の作り直しが一番高くつく。

## 3. テンプレートを取得して読む

- テンプレートの場所が曖昧なら候補を出して 1 件選んでもらう。
- 原本は読むだけ。`<work>\tpl.pptx` にコピーし、`zipfile.is_zipfile()` が真か確かめる。OneDrive 上で未ダウンロードのファイルは、同期完了を待ってからコピーする。
- .potx は zip として開けて python-pptx で読めることを確かめる。読めなければ PowerPoint で .pptx として保存し直してもらう。
- 読む: `python scripts\inspect_reference.py <work>\tpl.pptx` で、テーマ色（dk2 / accent1-6）、`majorFont` / `minorFont` の latin と **ea**、各レイアウト名と placeholder の idx / type / 位置、サンプルスライドを把握する。

## 4. テンプレートの上に python-pptx で組む

- `prs = Presentation(r"<work>\tpl.pptx")`。サンプルスライドは `sldId` を `prs.slides._sldIdLst` から外し、**かつ** `prs.part.drop_rel(rId)` で関係も切る（孤児 part を残さない）。`deck_helpers.drop_slides(prs)` が同じことをする。
- スライドはテンプレート自身のレイアウト（Title / Section / Title+Content など）で追加し、Title placeholder に文字を入れてマスター書式を継承させる。使わない body placeholder は消す（`remove_empty_placeholders`）。
- 独自の図形（角丸、帯、表）は **テーマ色を `RGBColor` オブジェクトで** 指定する。hex 文字列を色に渡さない（python-pptx は `ValueError`）。
- **日本語フォント:** すべての run に Latin 書体（例: `游ゴシック`）を設定し、**かつ** `rPr` に East-Asian 書体（`a:ea`、`a:cs`）としてテンプレートの ea（例: `BIZ UDPGothic`）を書く。`a:ea` が無いと日本語が別書体で出る。`deck_helpers.set_run_fonts` が使える。
- マスターのタイトル帯に本文を被せない（本文は概ね y ≈ 1.3" 以下から）。
- ビルドは `<work>\build.py` 1 本にまとめ、毎回 `tpl.pptx` から作り直す。

## 5. 参照リンクは確認済みのものだけ

- 日本語の正規ページ（`learn.microsoft.com/ja-jp/…`、`docs.github.com/ja/…` など）を探し、URL を Web fetch で開いて本文を確かめてから使う。
- リンクは `run.hyperlink.address = url` で付ける。**URL を作らない**。見つからなければ、推測せずそう伝える。

## 6. オリジナルの図版（任意だが効果が大きい）

- 画像生成を使える環境では、文字なし・16:9・テンプレートの配色を指定してオリジナルを作り、`slide.shapes.add_picture` で入れる。
- Microsoft Learn や Tech Community の図を写さない（著作権の点でもブランドの点でも、オリジナルを作る）。

## 7. QA: レンダーして、見て、別の目で見てもらう

- COM で画像化する場合は、検証専用の別名コピーを開く（同じ path の連続 Open は古い内容を返すことがある）。`Slides.Item(N).Export(...)` で PNG にし、終わったらコピーを削除する。LibreOffice が使える環境なら PDF → 画像でもよい。
- **画像を自分で見て** から、新しいサブエージェントに全画像のパスを渡し、重なり・はみ出し・スライド外の要素・列のずれを批評させる。プロンプトは [reference-mode.md](reference-mode.md) の QA と同じでよい。LibreOffice で日本語が豆腐（□）になるのは欠陥ではない。
- 本当のレイアウト問題は build.py で直して再レンダーする。フォント・リンクが不安なら pptx の XML で確かめる。最後に `.qa/` と PDF を片付ける。

## 8. 納品・反復・汎用化

- 新しい名前で保存し（既存ファイルを上書きしない）、保存先にファイルが実在し開けることを確認してから「できた」と言う。
- **複数の顧客で使い回したい** と言われたら脱ブランド化する: 顧客名、会議名、社内チーム名、社内ファイル名、会議固有の表現（「本日」、特定の日付）を外し、汎用の言い方に置き換える。

## 9. OneDrive の特定フォルダに置く

ユーザーが保存先フォルダを指定したときだけ、そこへ新規ファイルとして置く。同名ファイルがあれば名前を変えるか確認する（上書きしない）。置けなかったときは、成功したように言わず正直に伝える。

## Output

- テンプレートの上に作った `.pptx` 1 ファイル（マスター / レイアウト / テーマ / フォントはそのまま）。
- チャットの要約: 枚数、各章の内容、残っている `[要確認]`、付けた確認済みリンク。
