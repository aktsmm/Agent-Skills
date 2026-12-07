# 設定と拡張

## 設定ファイル（`brief-report.config.json`、スキーマ 2）

`assets/config.example.json` が雛形（架空の値）。不正な設定は実行前にエラーになる。

| キー | 内容 | 制約・既定 |
| --- | --- | --- |
| `schemaVersion` | 2 固定 | |
| `customer.displayName` | 顧客名（表紙とタイトル） | 必須 |
| `environments[]` | 環境の一覧 | 1〜8 件 |
| `environments[].key` | 識別子。raw のファイル名に使う | `[a-z0-9-]+`、重複不可 |
| `environments[].label` | 表示名 | 20 文字以内 |
| `environments[].tenantId` / `subscriptionId` | GUID | 必須 |
| `collection.monthsBack` | 何か月前の月初から取得するか | 1〜11、既定 6。実際の期間は 364 日以下 |
| `paths.runDirectory` | 実行ディレクトリ。日付プレースホルダー必須 | 相対パス、`..` 不可 |
| `paths.artifactPrefix` | PPTX / PDF の接頭辞 | 既定 `Azure-Brief` |
| `report.fontName` | スライドのフォント | 既定 `Yu Gothic UI` |
| `report.reportTimeZone` | データ取得日の決定に使う IANA 名 | 既定 `Asia/Tokyo`（`tzdata` が必要） |
| `report.runRateStabilityPercent` | 前月比がこの値以内なら「横ばい」 | 0 より大きく 50 以下、既定 5 |
| `report.requireUnencryptedPdf` | 暗号化された PDF を失敗にする | 既定 true |
| `report.distribution` | `powerPoint` / `pdf` の配布区分の文言（report-manifest に出る） | 任意 |
| `report.otherHighRecommendations` | `enabled`（既定 true）と `limit`（1〜10、既定 3） | どの規則にも当たらない High 推奨を優先アクションの最終行にする |
| `report.priorityRulesFile` / `problemLabelsFile` | 規則・文言を差し替える JSON（ワークスペース相対） | 任意 |
| `report.locale` | 予約（v1 は日本語のみ） | |
| `customerSafe.forbiddenTerms` | 顧客向けに出してはいけない語 | 既定の禁止パターンに加算される |

## 環境の追加・削除

`environments[]` に追加するだけ。raw は `cost-<key>-monthly.json` と `advisor-<key>-<category>.json`。表やスライドは環境数に合わせて変わる（SKILL.md の表）。9 環境以上は上限を超えるため設定を分ける。環境の `key` を変えると過去 run の raw 名と合わなくなる。

## Advisor の規則（`assets/priority-rules.json`）

- `counters`: 件数の数え方。`category`（Cost / Security / Reliability / OpEx）、`terms`（問題文に含まれる語。すべてを含む。大文字小文字は無視）、`aggregate`。
  - `sum`: 一致するグループをすべて足す。
  - `max_group`: 一致するグループのうち最大の 1 つだけを使う（RI のように重複して返る推奨向け）。
- `actions`: 優先アクション。`scope` の `{counter}` は「N件（High M）」に置換される。`when` は表示条件で、`anyPositive`（いずれかの件数が 1 以上）と `allZero`（すべて 0）を使える。条件を満たさない行は出ない。優先度の記号（P1 など）は固定で、詰め直さない。
- `otherHighAction`: どの規則にも当たらない High 推奨をまとめる行の文言。

差し替えは `report.priorityRulesFile` で指定し、`assets/priority-rules.json` をコピーして編集する。読み込み時に未知のカウンター、未知の `when` キー、不足項目はエラーになる。

## 問題文の日本語化（`assets/advisor-problem-ja.json`）

`labels` は `[英語の語, 日本語の表示]` の組。上から順に最初に一致したものを使い、どれにも当たらなければ原文のまま表示する。顧客固有の語を足すときは `report.problemLabelsFile` で差し替える。

## テンプレートとフォント

`assets/template.pptx.dat` はマスター、レイアウト、テーマだけ（スライドなし、メタデータは中立）の PPTX。拡張子を `.dat` にしているのは、同期フォルダー（OneDrive など）が Office 形式のファイルを組織の保護で暗号化し、読めなくなるのを避けるため（中身は ZIP のまま）。レイアウトの 7 番目（空白）にすべての要素を配置する。差し替えるときは、スライドと個人情報を除いてから使う（`scripts/sanitize_template.py --source <元> --output assets/template.pptx.dat`）。色と配置は `scripts/briefkit/pptx_out.py` にある。

## 変更するときの確認

スクリプトの挙動を変える前に、合成データのテスト（`tests/`、`pytest`）を通す。実顧客のデータをテストやフィクスチャに入れない。コミット前に `scripts/scan_leaks.py --staged --terms-file <顧客語の一覧> --require-terms` を実行する（顧客語の一覧はリポジトリ外に置く）。
