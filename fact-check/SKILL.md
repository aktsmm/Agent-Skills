---
name: fact-check
description: "ファイル、選択範囲、貼り付けた本文、URL 一覧に含まれる主張・数値・引用・参照先を 3 フェーズで検証する汎用ファクトチェック。"
argument-hint: "検証対象（ファイルパス / 選択範囲 / 貼り付け本文 / URL 一覧）"
disable-model-invocation: true
user-invocable: true
license: CC BY-NC-SA 4.0
metadata:
  author: yamapan (https://github.com/aktsmm)
---
<!-- syncToGlobal: true -->
<!-- author: aktsmm -->
<!-- repository: https://github.com/aktsmm/Agent-Customization -->
<!-- license: CC BY-NC-SA 4.0 -->
<!-- copyright: Copyright (c) 2025 aktsmm -->

# Fact Check

ファイル、選択範囲、貼り付けた本文、URL 一覧に含まれる事実主張を検証するための汎用 prompt です。

## 使う場面

- 技術記事、設計メモ、レポート、README、Issue、設定メモなどの事実確認（URL、引用、数値、製品名、バージョン、対応状況、コマンド例）
- 使わない: 文体だけの調整、主観的な感想・意見のレビュー

## 基本方針

- 記憶だけで正しいと断定しない。まずワークスペース内の実ファイルと既知の一次情報で確認し、外部確認が必要な主張だけ公式ソースを取りに行く
- 根拠が弱い主張は `Unverified`、根拠と矛盾する主張は `Contradicted`
- デフォルトは read-only。修正案は出しても自動編集はしない

## 3 フェーズ

### Phase 1: 主張の抽出

日付・状態（GA / Preview / retirement）、数値・価格・件数・ベンチマーク、引用・出典付き断定、製品名・ブランド名・ロール名・機能名、URL・画像参照・ファイル参照・パス・コマンド例を抽出する。

### Phase 2: 検証

主張ごとに最も近い根拠で検証する。

- ワークスペース内: ファイル内容、設定、画像参照、コード
- URL: ステータス確認と本文照合。パス・ファイル名は `Test-Path` / `Get-ChildItem`。コマンド例は `Get-Command`、`--version`、安全な read-only 実行
- Microsoft / Azure / Microsoft 365: 公式 Docs と公式コードサンプル。GitHub 関連: GitHub Docs、リポジトリ metadata、README、Releases。一般 Web: 公式ドキュメント・公式ブログ・公式リリースノート

製品名・ブランド名・ポータル名・ロール名は現行の正式名称かを確認する。rename や `classic` / `new` が見えたら overview / what-is / product page を追加で確認する。発表直後の Preview 機能で将来計画・対象拡大・内部仕組みの不在を判定するときは、公式 Docs 概要だけで「予定なし」と断定せず、リリース告知や公式発表ブログまで追加確認し、現行仕様（Docs）と将来計画（公式ブログ）を分けて判定する。

### Phase 3: 判定と報告

各主張を `Verified`（十分な根拠で確認）/ `Unverified`（根拠不足・確認不能）/ `Contradicted`（根拠と矛盾）に分類し、重要度の高い問題から報告する。

## 優先順位

公式ドキュメント・仕様書 > 公式ブログ・製品ページ・リリースノート > ワークスペース内の実ファイル・コード > 信頼できる二次情報。

## 実行ルール

- 重要な日付、バージョン、価格、可用性、制限は最新情報で確認する。URL、画像参照、ファイル参照は実在確認まで行う
- 根拠が 1 件しかない場合は、その弱さを明示する
- 挙動が画面・ハーネス・版・プランで変わる機能は、出典ごとに対象の表面を記録する。出典が食い違うときは「ない」と断定せず条件付きで併記し、利用者の実画面を一次証拠として確認を依頼する。まとめ記事や他の AI が引いた公式の引用文は、原典を取得して逐語検索し、見つからなければ撤回して GA・preview などの状態を断定しない。
- 外部情報が見つからない場合は、見つからないこと自体を結果に残す。不明な点を推測で埋めない

## 出力形式

`## Fact Check Result` の下に `Findings`（`[High|Medium|Low] 対象箇所: 問題点。根拠`。なければ理由を 1 行）、`Verified`（確認できた重要項目のみ。網羅列挙しない）、`Unverified`（不足している根拠）、`Contradicted`（正しい情報 / 根拠）、`Sources`（URL またはファイル）。

## 完了条件

- [ ] 主要な事実主張・数値・固有名詞・参照先を抽出し、3 分類した
- [ ] 重要な指摘に根拠を添えた。最新情報が論点なら外部確認を行った
- [ ] 確認できなかった内容を断定していない