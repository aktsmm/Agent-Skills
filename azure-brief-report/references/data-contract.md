# データ契約

## 実行ディレクトリ

`paths.runDirectory`（例: `meetings/{YYYY}/{MMDD}-review/brief-report`）。プレースホルダーは `{YYYY}` `{MM}` `{DD}` `{MMDD}` `{YYYYMMDD}`。ワークスペースの外には解決できない。

```
<run>/
  raw/                       社内専用。cost-<key>-monthly.json, advisor-<key>-<category>.json
  manifest.json              収集の記録（スキーマ 2）
  summary.json               raw から算出した集計（社内専用）
  change-notes.json          任意。原因の仮説（顧客向けに載る）
  monthly-report_<YYYYMMDD>.md
  <artifactPrefix>-<YYYYMMDD>.pptx / .pdf
  speaker-notes.json
  report-manifest.json       入力（manifest・raw・summary・change-notes）のハッシュと PDF の記録
  validation/verify-brief-report.json
  .superseded/<UTC 時刻>/    退避した旧ファイル（社内専用。再生成のたびに旧版が入る）
  .publish-journal.json      公開の途中経過（通常は残らない。残っていれば次の build が回復する）
```

Advisor カテゴリの対応:

| Advisor カテゴリ | raw のファイル名 | summary / 表示 |
| --- | --- | --- |
| Cost | `advisor-<key>-cost.json` | Cost |
| Security | `advisor-<key>-security.json` | Security |
| HighAvailability | `advisor-<key>-highavailability.json` | Reliability |
| OperationalExcellence | `advisor-<key>-opex.json` | OpEx |

## manifest.json（スキーマ 2）

```json
{
  "schemaVersion": 2, "asOf": "2026-12-08", "dataAsOf": "2026-12-07",
  "collectedAtUtc": "...", "collectionWindow": {"from": "2026-06-01", "toExclusive": "2026-12-08"},
  "environments": {
    "prod": {"status": "succeeded", "provenance": "recorded", "collectedAtUtc": "...",
             "categoryCollectedAtUtc": {"cost": "...", "Cost": "...", "Security": "...", "...": "..."},
             "window": {"from": "2026-06-01", "toExclusive": "2026-12-08"},
             "cost": "succeeded", "costPages": 1, "advisor": {"Cost": "succeeded", "...": "..."},
             "advisorPages": {"Cost": 1, "Security": 1, "HighAvailability": 1, "OperationalExcellence": 1}}
  }
}
```

- `status` が `failed` の環境があれば `analyze` は止まる。
- `identitySha256`: 収集時のテナントとサブスクリプションのハッシュ。設定のサブスクリプションを変えたあとに古いデータで通らないよう、検証が照合する（`environment-identity`）。
- スキーマ 1（取得履歴のない過去 run）は `provenance: legacy` として扱う。環境間の収集日・期間の同一性は「不明」と記録され、`verify_report.py --replay` だけが通せる（`REPLAY_PASS`。配布不可）。

## 日付の契約

| 名前 | 意味 | 使い道 |
| --- | --- | --- |
| reportDate | 会議日（`--as-of`） | ファイル名、表紙の作成日 |
| dataAsOf | 収集時刻をレポートのタイムゾーン（既定 Asia/Tokyo）に直した日付 | ランレートの経過日数、取得日の表示 |
| 取得期間 | `[ 収集月の月初 − monthsBack か月, 収集日 + 1日 )` | Cost の問い合わせ（364 日以下） |

- 「当月」は dataAsOf の月。当月の Cost 行が 1 件もなければ生成しない（収集し直す）。
- 行のない月は、その環境の取得期間が覆っていて問い合わせが完全に成功した場合だけ 0 として扱う。覆っていなければエラー。
- 経過日数が 3 日以下の月は、月末換算を参考値と表示する。

## 通貨

取得データの通貨から決める。環境間で単一でなければ生成しない。行のない環境は他の環境の通貨を使う。全環境が空なら停止。JPY・KRW などの小数のない通貨は 0 桁、その他は 2 桁で表示する。集計は float、表示の丸めだけ Decimal（偶数丸め）。

## summary.json（スキーマ 1）

`asOf`, `dataAsOf`, `collectedAtUtc`, `collectionWindow`, `analyzedAtUtc`, `inputs`（manifest と raw ファイルの SHA-256。raw を変えたら analyze をやり直す）, `environments.<key>`:

- `cost`: `currency`（配列）, `monthlyTotal`（`YYYY/MM` → 金額）, `serviceMonthly`（サービス → 月 → 金額）
- `advisor.<Cost|Security|Reliability|OpEx>`: `total`, `high`, `medium`, `low`, `groups[]`（`problem`, `count`, `highCount`, `sampleResources`）
- `window`, `collectedAtUtc`, `categoryCollectedAtUtc`, `provenance`: 環境ごとの取得記録

Cost の行が欠けている・数値でない・通貨がない場合は、0 とみなさずに analyze が止まる。

## change-notes.json

`title`（60 文字以内）, `evidence`（1〜5 件、各 200 文字以内）, `confirmations`（1〜4 件、各 120）, `caveat`（120）, 任意の `speakerNote`（500。コスト増減スライドの発表者ノートへ追記）。未知のキー、長すぎる文、禁止パターンはエラー。

## 検証結果（verify）

| モード | 結果 | 配布 |
| --- | --- | --- |
| full（既定） | PASS / FAIL | PASS のみ可 |
| `--allow-no-pdf` | PARTIAL / FAIL | 不可 |
| `--replay` | REPLAY_PASS / FAIL | 不可 |

チェック名: environment-status, raw-files, summary-matches-raw, report-matches-inputs, provenance, environment-identity, collected-date-consistency, category-date-consistency, window-consistency, currency-single, markdown-data-date, markdown-currency, pptx-slide-count, speaker-notes, pdf-inspected, pdf-page-count, pdf-unencrypted, pptx-hash-unchanged-on-export, pdf-paired-with-pptx, customer-safe, no-identifiers。

- `pdf-paired-with-pptx`: PDF と PPTX が、出力時に記録したファイルそのものであること（両方のハッシュを照合）。
- `summary-matches-raw` / `report-matches-inputs`: raw・manifest・summary・change-notes が、生成時から変わっていないこと。再収集や summary の書き換え後に古い成果物が通らないようにする。
- `pdf-inspected`: PyMuPDF で PDF の本文とメタデータを読めること。読めなければ配布判定できず FAIL。
- 禁止語（設定の `forbiddenTerms`）は、結果にも本文を出さず `forbiddenTerms[<番号>]` だけを記録する。
- 同じ run ディレクトリで 2 つの `build_report.py` を同時に実行しない（公開はロックしない。ハッシュ照合で食い違いは検出される）。
