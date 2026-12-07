---
name: azure-brief-report
description: "Azure の Cost Management と Advisor を読み取り専用で収集し、1〜8 環境の月次 Brief Report（Markdown / PowerPoint / PDF）を顧客向けに生成・検証する。Use when: Azure 利用状況の月次レポート、定例会議用の Brief、コスト増減の原因切り分け、Advisor 推奨の優先アクション整理。Not for: Azure Update 資料、環境の構築・変更、Advisor の是正作業。"
argument-hint: "<対象日 YYYY-MM-DD> [--workspace <dir>]"
disable-model-invocation: true
user-invocable: true
license: CC BY-NC-SA 4.0
metadata:
  author: yamapan (https://github.com/aktsmm)
---

# Azure Brief Report

顧客の Azure 環境（サブスクリプション）の実利用状況を Cost Management と Advisor から収集し、会議で使う月次 Brief を生成する。環境数は 1〜8。ワークスペースにはスクリプトを置かず、顧客ごとの設定と成果物だけを置く。

前提: Windows、PowerPoint（PDF 出力）、PowerShell 7（`pwsh` が PATH にあること）、Python 3.12 以上（`pip install -r requirements.txt`。PyMuPDF は PDF 検査に必須）、Azure CLI、対象サブスクリプションでの Cost Management / Advisor の読み取り権限。

## When to Use

- 「月次 Azure レポート」「Brief Report を作って」「Advisor と Cost のまとめ」「コストが増えた原因を調べて」
- 対象日（会議日）と、顧客の設定ファイル（`brief-report.config.json`）がある、または作成する

使わない: Azure Update 資料、環境の変更、メール送付、公開・配布の実行（検証済みの成果物を渡すところまで）。

## 厳守事項（必ず守る）

1. **読み取り専用**。認証は `--login` の対話サインイン（Windows の Web Account Manager）だけ。device code flow を使わない。ユーザー名・パスワード・トークンをコマンド引数・成果物・ログに出さない。
2. **完全性**。全環境・全 Advisor カテゴリが同じ収集日・同じ期間でそろわない場合は、完成版を作らない。欠測を 0 と推測しない。
3. **既存の収集結果を上書きしない**。再収集は `--supersede`（旧 run を `.superseded/` へ退避）で、ユーザーの確認後だけ使う。
4. **日付は 3 つを分ける**: レポート日（`--as-of`、会議日）、データ取得日（収集日。ランレートの経過日数に使う）、取得期間。
5. **顧客向け成果物に出さない**: 社内ツール名、内部 URL、認証コマンド、ローカルパス、テナント/サブスクリプション ID、リソース名。`raw/` と `summary.json` は社内専用で配布しない。
6. **配布してよいのは `verify_report.py` が PASS のものだけ**。`PARTIAL`（PDF 検査なし）と `REPLAY_PASS`（過去 run の再現）は配布不可。
7. **原因は仮説と書く**。裏付けのない断定をしない。仮説の根拠が取れていない点は caveat に明記する。
8. 生成は local の staging で行い、検証後に run ディレクトリへ一括公開する。同期フォルダー上の PPTX を COM で直接開かない。

## 手順

`$SKILL` はこのスキルのディレクトリ。各コマンドは顧客ワークスペースで実行する（`--workspace` で指定も可）。

1. **設定**: `assets/config.example.json` を `<workspace>/brief-report.config.json` にコピーして編集する（顧客名、環境のキー・名前・テナント ID・サブスクリプション ID、出力先、フォント）。設定済みなら確認だけ。項目は `references/extending.md`。
2. **サインインと権限確認**: `python $SKILL/scripts/collect_azure_usage.py --as-of <日付> --login`（サインインだけ。`--collect` なし）→ `python $SKILL/scripts/check_access.py`。権限不足の環境があれば止まる。
3. **収集**: `python $SKILL/scripts/collect_azure_usage.py --as-of <日付> --collect`。一部の環境だけ失敗したら `--environment <key>` でその環境だけ再収集する（同じ日のうちに）。収集済みの run（`manifest.json` と `raw/`）が既にあるときは 2〜3 を飛ばして 4 から始める。
4. **分析**: `python $SKILL/scripts/analyze_azure_usage.py --as-of <日付>` → `summary.json`。raw を再収集したら必ずやり直す（summary は raw のハッシュに紐づく）。
5. **変化の原因（任意）**: 前月比が大きい場合は `python $SKILL/scripts/drill_cost_change.py --environment <key> --from <日付> --to <日付> --group-by ServiceName`（読み取り専用。日次 → ResourceId → MeterSubCategory の順に `--group-by` を変える）。顧客向けの説明は run ディレクトリの `change-notes.json`（`assets/change-notes.example.json` を雛形に、レポートと同じ言語で）に書く。evidence は 1 件以上、confirmations は 1 件以上。個別のリソース名は書かない。`speakerNote` は例の文を残さず、自分の内容にするか削除する。
6. **生成**: `python $SKILL/scripts/build_report.py --as-of <日付>`。staging で生成・検証し、通れば run ディレクトリへ公開する（既存の成果物は `.superseded/<時刻>/` へ退避される。公開が中断された場合は次の実行が自動で回復する）。過去の run（取得履歴のないもの）は `--replay`。
7. **検証**: `python $SKILL/scripts/verify_report.py --as-of <日付>`（終了コード 0 = PASS）。結果は `validation/verify-brief-report.json` にも保存され、失敗したチェックは `pass: false` の項目と `note` を見る。
8. **目視**: PDF を開き、文字切れ・重なり・数値を確認する（確認項目は `references/guardrails.md` の「目視で確認すること」）。数値は `summary.json` と突き合わせる。

終了コード: `verify_report.py` は 0 = PASS、3 = PARTIAL / REPLAY_PASS、1 = FAIL、2 = 入力エラー。

## 出力

`<runDirectory>/` に `raw/`（社内専用）、`manifest.json`、`summary.json`、`monthly-report_<日付>.md`、`<prefix>-<日付>.pptx` / `.pdf`、`speaker-notes.json`、`report-manifest.json`、`validation/`。形式は `references/data-contract.md`。

## 環境数ごとのレイアウト

| 環境数 | レイアウト |
| --- | --- |
| 1 | 合計列なし、表は全幅 |
| 2 | 左右 2 表 + ランレートのカード |
| 3〜8 | 環境 2 つずつページ分割（例: セキュリティ (1/2)）、ランレートは表 |

## 失敗したら

429・認証・権限・取得期間・当月データなし・PDF 暗号化などは `references/troubleshooting.md`。判断に迷う品質ルールは `references/guardrails.md`。

## References

- [guardrails.md](references/guardrails.md): 顧客向けの禁止事項、数値と文言の書き方、配布前ゲート
- [data-contract.md](references/data-contract.md): ファイル・manifest・summary・検証結果の仕様
- [extending.md](references/extending.md): 設定項目、環境の追加、Advisor 規則・文言の編集、テンプレート
- [troubleshooting.md](references/troubleshooting.md): よくある失敗と対処
