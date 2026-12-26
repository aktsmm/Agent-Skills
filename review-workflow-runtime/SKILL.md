---
name: review-workflow-runtime
description: "ワークフロー定義と参照 scripts/hooks/validators を横断し、実行時ロジック・I/O・冪等性・冗長処理・検証ゲートをレビューし、低リスク修正まで行う"
disable-model-invocation: true
argument-hint: "対象パス、all / FIX / review-only、重点観点"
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

# review workflow runtime

ワークフロー定義と、それが参照する scripts / hooks / validators / CLIs を横断して、実行時に本当に安全に動くかをレビューする。

## When to Use

- 使う: workflow 資産（agent / skill / instruction / AGENTS）が参照する scripts / hooks / validators / CLI を横断し、`dry-run -> apply -> verify`、I/O schema、冪等性、重複防止、cleanup、error handling が実装と一致しているか確認したいとき
- 使う: scripts の冗長な処理、重複関数、長すぎる分岐、不要な手順を安全に整理したいとき
- 使わない: agent / instruction / skill の構造・SSOT だけを見たいとき（このスキルの対象外）、通常のコード品質レビューだけをしたいとき

## Default Behavior

- 既定スコープは `referenced-only`: 対象 workflow 資産から明示参照された scripts / hooks / validators / CLIs だけを追う
- `all` / `徹底的` / `deep`（大文字小文字を区別しない）が指定された場合は、参照された script と同じ workflow folder / scripts folder の近接ファイルも確認する
- 既定の修正モードは `safe-auto-fix`: 低リスク修正は実施してよい
- `review-only` / `read-only` が指定された場合は変更せず、`fix` と競合した場合も read-only を優先する
- `rubberduck` / `rubber duck` は各前提を言語化し根拠で反証する手法。名前付き agent は不要で、評価サブエージェントに手法を明示して委譲する
- destructive operation、外部反映、認証・secret、履歴改変、広範囲 refactor は実行前に確認する

## Reference Sources

ワークスペースに存在する場合は、対象 script / workflow に apply される `.github/instructions/**.instructions.md`、`AGENTS.md` / `.github/copilot-instructions.md`、関連 `.agent.md` / skill を補助 SSOT として読む。存在しない場合は、このスキル単体のチェック項目で続行する。

## Context Gate

1. 対象 workflow 資産と、read / search / validation / subagent / edit に必要な capability を特定する。必須 capability が無い場合は変更せず、未確認対象と再開条件を伴う `INCOMPLETE` とする。
2. Markdown links、backtick path、code block、CLI examples、script 名から参照 script / hook / validator を抽出し、実在を確認する。存在しなければ `missing script contract` として報告する。script が見つからない workflow は workflow logic review のみ実施し、script coverage が無いことを明記する。
3. Rubber Duck 実施時は経路と実効モデルを実行記録で、path・行・件数・重複・欠落の指摘を実ファイルで照合する。別モデル必須時の同一モデル・判別不能は `INCOMPLETE`。サブエージェントを使えなければ代替レビューを行い `INCOMPLETE` とする。

## Review Checks

### 1. Workflow Logic

- trigger / mode / phase / stop condition が明確で、承認が必要な判断と自動実行を区別しているか
- preflight → apply → verify → cleanup が実行可能で、retry / resume / partial failure を扱えるか
- 検知・同期 script は、一部の取得に失敗したとき `ok` や同期日・watermark の前進にならないか、可視性や信号の種類（コメント・返信・ラベル・レビュー）で対象が黙って欠けないかを、独立した経路の件数と照合して確認したか

### 2. Script Contract

- script path は実在し、呼び出し例と `--help` / schema / README / docstring いずれかの用法に合うか
- CLI 引数・既定値・必須指定・exit code・stdout/stderr は workflow と、出力形式（JSON / Markdown / file）は後続 agent / prompt と一致するか
- dry-run / apply / verify の境界が実装または runbook にあるか

### 3. Idempotency and Safety

- 再実行で重複作成、二重投入、二重送信、二重削除が起きないか
- cleanup 対象が既にない状態を、実際の error policy で検証する。PowerShell 5.1 では native stderr が `ErrorActionPreference=Stop` により終了コード確認前に例外化し得るため、期待した「不在」と認証・取得失敗を区別するか
- 変更前に既存 state / artifact / ID を照合し、破壊的操作には明示 flag や確認を求めるか
- 単体指定でも後処理の移動・削除対象を別に追う。親フォルダー全体や短い語だけで一致した別件が含まれる例で、対象不明・承認外なら不可逆な主処理の前に止まるか
- secret、token、local absolute path、個人環境値を出力や成果物へ混ぜないか

### 4. Deterministic Offload

- extract / count / validate / diff / format / parse / lint が LLM ループに残っていないか
- LLM 判断の前後に script / schema / hook の fail-fast gate があるか。完了記録の直前にも実測と対象IDを照合し、自己申告だけの合格、別対象の証拠、初回欠測をゼロにした入力を拒否するか
- file-based IR を使う場合、materialize する理由と cleanup 方針があるか

### 5. Script Simplicity

- 処理・validation・CLI 呼び出し・変換の重複、設定値・path・output schema・判定条件の二重管理、既存 helper で済む連続処理がないか。条件の再定義と、同じ条件を別の入口で確認する必要性を区別する
- 長い分岐・copy-paste block を小さな helper へ切り出せるか
- リファクタ後も CLI contract、exit code、output schema、side effect が変わらないか

### 6. Verification

可能な範囲で read-only / deterministic な確認を実行する。

- 検証ゲートが対象なら、安全な fixture で実際の入口に不合格入力を渡し、想定の診断と後続処理前の停止を確認する。単体 validator の失敗だけで、呼び出し側も止まるとは判定しない。
- Markdown link / referenced path の存在確認
- Python: 構文確認、該当テスト、`--help`、安全な dry-run
- PowerShell: 対象バージョンで構文確認し、安全な fixture で主要分岐と .NET API を実行する。5.1 の API が 7 でも使えると仮定せず、構文 PASS だけで互換性を保証しない。実行できない runtime は `NOT_RUN` とする
- Node: package scripts、typecheck、lint、dry-run 相当
- 各検査を `PASS` / `FAIL` / `NOT_RUN` で記録し、未実行理由と代替確認を明記する。診断の取得対象 severity を確認し、error 0件を Hint 0件、CLI 成功をエディターの tool 指定名の妥当性へ昇格させない
- deterministic な検査を限定 read や目視で代替した場合、その項目を `PASS` に昇格させない
- 必須検査が `NOT_RUN`、必須ファイルが read 不可、または coverage が不足する場合は修正を止め、総合判定を `INCOMPLETE` とする
- 一時 validator、IR、log を作った場合は検証後に削除する

## Safe-Auto-Fix Policy

`fix` / `all fix` は優先度で選別しない。下の「確認してから行うもの」に当たらない指摘は Medium 以下も全件修正し、残す指摘には確認が必要な条件か維持の根拠を明記する。Low 以外を修正したときは `rubberduck` 指定がなくても、修正後 diff を別モデルの評価サブエージェントで Rubber Duck レビューし、指摘を反映してから完了とする（`review-only` では不要）。

既定の `safe-auto-fix` で自動修正してよいもの。

- 壊れた相対リンクや stale script path の修正（正しい実在 path が一意に分かる場合）
- workflow 資産側の CLI example / option 名 / output field 名の修正（script 実装が正本として確認できる場合）
- frontmatter、typo、deprecated wording、明らかな重複説明の圧縮
- 冗長な helper / validation / option handling の統合（CLI contract、output schema、side effect が変わらず、単独実行時の安全確認と結果の独立検証を保てる場合）
- 長い処理を読みやすい小関数へ切り出すリファクタ（テストまたは構文確認で検証できる場合）
- read-only validation のための一時 script 作成と作業後 cleanup
- 小さな guard / validation 追加で、外部副作用や既存 CLI contract を変えないもの

低リスク修正と同じ検査の再実行は最大 3 回で止める。解消しない場合は `NEEDS_IMPROVEMENT` として残件と再開条件を報告する。

確認してから行うもの。

- script の mutation behavior、外部 API 呼び出し、認証、削除、submit、publish、apply を変える修正
- CLI contract の破壊的変更
- 大きな refactor、ファイル移動、履歴改変
- 性能改善や抽象化を目的にした、挙動差を検証しにくい rewrite
- 一意に正しい path / schema / expected behavior が判断できない修正

## Output Format

### ✅ Good Points

- {良い点}

### ⚠️ Improvements Needed

- {優先度} [{削除|統合|分離|移動|追加|維持|修正}] {カテゴリ}: {file}:{line} -> {解決策} | Impact={runtime-affected|review-only} | Evidence={script/doc/test}

### Script Contract Matrix

| Workflow Asset | Referenced Script / Tool | Contract Status | Verification |
| --- | --- | --- | --- |
| {path} | {script} | PASS / MISMATCH / MISSING / NOT_RUN | {確認内容} |

### Fixes Applied

- {変更したファイルと理由。review-only の場合は `None`}

### Verification

- {実行した検査、exit code、未実行理由}

### Recommendation

- {総合評価 `PASS` / `NEEDS_IMPROVEMENT` / `INCOMPLETE` と次アクション}

## Completion Criteria

- 定義と参照実装の実在・contract・I/O・冗長処理、dry-run / apply / verify / cleanup の境界を照合した
- 必須の Rubber Duck は Context Gate を満たし、safe-auto-fix の範囲で修正したか review-only で停止した。検証結果と未確認リスクを報告した
