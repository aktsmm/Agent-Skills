---
name: refine-product-100
description: "プロダクトを反復改善するときに使う。前回の結果から改善軸を選び、修正・検証・記録する。初見で説明なしに使えるか、対価を払う理由があるかの検証にも対応。plan / review / dry-run は変更しない。配布は明示依頼か事前承認のある Issue 解消時に限り、品質確認後に公開状態の検証と該当 Issue のクローズまで進める。"
disable-model-invocation: true
argument-hint: "対象、任意の重点観点（初見の操作・支払意思など）とモード（fix / quick / plan / review / dry-run / release など）"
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
<!-- updated: 2026-09-15 -->

# refine product 100

前回サマリーから今回最も効く改善軸を選び、code / docs / slide / runbook / prompt / data / AI assetを具体改善・検証・記録する。

## Non-Negotiables

- 実行可能 mode では、各回で必ず 1 つ以上の具体改善を行う。レビューだけで終わらない。安全に編集できない場合でも `Guard now` として test / docs / checklist / static guard などの成果物を残す。
- 実行可能 mode では、`.git/info/refine-product-state.md` を必ず compact rewrite する。`.git/` が無い場合だけ `Local State: skipped` とし、理由を書く。
- 100% を目指し、検証なし完了、同根放置、`Fix now` の残件逃げをしない。分類は `Safety + Classification` を SSOT とし、残せるのは成果物付き `Guard now` または確認待ち `Block` だけ。
- 実機確認が必要でも、機械的代替（test / static guard / manifest consistency / dry-run payload / checklist）を最低 1 つ追加してから止まる。
- 止まる前に次を確認する: 今回の具体改善 / 前回との差分 / 同根 sweep / test or guard / docs sync / cleanup / artifact hygiene / 別軸 review / terminal cleanup / prompt or instruction 側の再発要因。

## Inputs / Modes

- Target: `current workspace` / `all` / `src` / file / folder / product name
- Focus: `feature` / `non-functional` / `UIUX` / `security` / `docs` / `cleanup` / `all`
- Mode: 空欄 / `fix` / `improve` / `quick` / `plan` / `review` / `dry-run` / `verbose` / `release` / `deploy` / `publish`（空欄は default）

| Mode | 動作 |
| --- | --- |
| default / `fix` / `improve` | 前回サマリーから今回の主改善軸を自律選定し、修正・Sweep・検証・state 更新まで行う |
| `quick` | P0/P1 と検証を最優先。P0/P1 の `Fix now` は残さず、関連する最小 Sweep / Guard / Docs / Cleanup は行う |
| `plan` / `review` / `dry-run` | No-Edit。計画または指摘だけ出し、修正・state file 作成/更新はしない |
| `verbose` / `full` / `詳細` | 通常の mode に詳細出力を足す modifier。Coverage Matrix 全表や詳細な Findings は明示時だけ出す |
| `release` / `deploy` / `publish` | default の品質 gate 後、明示された配布対象だけ Release Addendum へ進む |

No-Edit の指定は、この skill 全体の修正・Guard 成果物追加・state 更新・release・cleanup 要求より優先する。`Fix now` も未修正の指摘として報告し、ファイル・state・永続メモを変更しない。

### Release Intent

- `release` / `deploy` / `publish` または同義の明示依頼だけを full release intent とする。単語が文脈に出ただけ、`release-prep`、`準備だけ`、`publishしない` は実行承認にしない。
- repo、単一配布物、manifest上の package/version、公開先が一意なら、品質 gate 後に commit / tag / push / publish / GitHub Release / verification まで再確認なしで進める。
- 本人が「release と Issue クローズは毎回言わなくてもやる」と指示済みなら、open な Issue を解消する修正を含む run は、上の条件を満たす限り mode 指定がなくても release まで進め、最後に「release しますか」と聞いて止めない。Issue を解消しない run には広げない。
- 配布対象、version、公開先、権限が不明、または破壊的履歴操作が必要なら `Block` として確認する。
- `Fix now` がある状態では配布せず、各配布工程を個別に `done / skipped / blocked` で報告する。

## Safety + Classification

安全とは「小さい変更」ではなく、依頼範囲内・可逆・ローカル検証可能・外部公開なし・secret/本番/個人データなし・影響範囲と正しさを説明できること。

| 分類 | 条件 | 必須対応 |
| --- | --- | --- |
| `Fix now` | 依頼範囲内、正しさを説明可能、ローカル検証可能、非破壊的 | 修正・再検証まで実行。残件送り不可 |
| `Guard now` | 本修正は不可だが test / static guard / docs / checklist でリスク低減可能 | 最低 1 つの成果物を追加し、残理由を書く |
| `Block` | 破壊的、外部公開、本番データ、仕様判断、権限不足 | 不足入力、試した代替、次の確認を明記 |

姉妹拡張・他リポとの合意待ちを理由に `Block` へ送る前に、相手側の現行実装を読む。必要な契約が相手側に既にあれば同じ契約で実装し、完了後に issue で連絡する。相手側の変更が要る場合だけ `Block`。

Retry は同一原因 3 回まで。超えたら、試した代替と失敗理由を添えて `Block` に再分類する。

既存の test / lint / build 失敗は、依頼範囲との関係で分類する。依頼範囲内なら `Fix now`、無関係なら `Guard now` として証跡を残し、対象範囲の修正を続ける。原因不明で安全に進めない場合だけ `Block` にする。

## State Intake / Local State / Run Ledger

- 永続先は `.git/info/refine-product-state.md` だけ。Run Ledger / Handoff はチャット出力とし、`.github/` や代替logを作らない。
- 前回状態は、ユーザー指定state → local state → 直近Run Ledger/Handoffの順に読む。最新の実測を優先し、完了済み操作を旧Blockやtodoだけで再実行しない。
- Executableではlocal stateを確定時点ごとにcompact rewriteする。No-Editまたは`.git/`なしでは作らず、`Local State: skipped`と理由を記録する。直前にviewしたstateを削除してcreateすると、Test-PathがFalseでも「既に存在」と返ることがある。1回だけ再試行し、shell書き込みへ迂回しない。
- 構成は `Current Snapshot / Last Run Detail / Open Items / Recent Runs / Do Not Repeat / Next Focus Candidates / Guard or Block` に限定する。
- 上限は Last Run 25行、Recent Runs 5件、Open/Do Not Repeat/Guard各10件、Next Focus 3件、全体160行または16KB。超過前に古いrunを1行へ圧縮する。
- 未解決項目は圧縮前に `OPEN|GUARD|BLOCK-YYYYMMDD-NN` でupsertし、閉じたIDを再利用しない。
- raw log、全文Findings、terminal出力、diff、長文Handoff、secret、個人データ、絶対path、未検証推測を書かない。
- 前回項目を `Closed / Still Open / Reclassified / New` に動かし、本文を転載せず進展だけをstateとLedgerへ残す。

## Autonomous Improvement Planning

1. 前回サマリーから `closed / still open / next hypothesis / do-not-repeat` を拾う。
2. 今回は前回と違う主改善軸を 1 つ選ぶ。同じ軸は、新 evidence、未解決 P0/P1、または前回修正の検証不足がある場合だけ。
3. Coverage Matrix は候補地図。すべての小観点を機械的に埋めず、高レバレッジな軸を選ぶ。
4. 実行可能 mode では、主改善軸から少なくとも 1 つの concrete improvement（bug fix、validation、test、docs 同期、cleanup、guard 等）を完了させる。
5. 「改善余地なし」と言う前に、別 persona で 1 回だけ見直す。それでも安全に編集できない場合だけ `Block` にし、追加した `Guard now` 成果物を明記する。

## Coverage Matrix

各軸を `Covered / N/A / Open` に分類する。`N/A` は対象外理由を書き、`Open` は `Fix now / Guard now / Block` に分類する。軸は候補地図であり、軸に無い問題は最も近い軸に置いて直す。

軸: 目的・適合 / 機能・状態 / 入力・データ / 出力・読まれる面 / UI/UX・アクセシビリティ / 非機能・運用 / セキュリティ・安全 / 連携・契約 / 検証・品質 gate / Docs・学習導線 / AI・自動化資産 / Cleanup・成果物衛生。

追加探索では `ユーザー / 運用者 / 保守者 / 監査者 / 次のAI` の誰がどこで困るかを1回問い、通知やCLI出力は利用者が読む場所で評価する。

初めて使う人の操作や料金を払う理由を問われたら、[初回操作と支払意思の検証](references/first-use-and-price.md) を使う。自動操作、手助けなしでの達成、購入意向、実購入を分けて報告する。

Priority: P0 = 主要機能破壊・データ損失・情報露出 / P1 = 導線混乱・テスト不在・README 不一致 / P2 = 品質改善。

## Fix Cycle

1. Context/Health: entry point、instruction、前回state、検証手段を読み、baseline failureと今回由来を分ける。不安定なテストは、変更前と変更後で同じ実行を複数回測り、落ちるテストの偏りで切り分ける（毎回違うテストが落ちるなら時間依存を疑い、最終ツリーでの完全通過を証跡にする）。着手前に `git fetch` し、既定branchとの `merge-base` と ahead/behind を確認する。共通祖先が無い・大きく behind なら手元checkoutは古い系統とみなし、そこから push/release しない。ローカル専用の未反映commitは破棄せず、最新のremote先端のworktreeへcherry-pickしてPR化する（force push禁止）。同じ作業ツリーに前回 run 由来の未commit差分が残っていれば、新しい軸へ進む前にその差分を旧挙動と既存規約に照合する。上限や拒否条件の追加、実装に合わせて書き換えられたtest期待、規約から外れた配置は回帰の兆候として先に直す。複数面にまたがる大きい未commit差分は、release 前に面ごと（並行・回復／UI・tool 入口／通知・観測）に独立の read-only review を通す。作者自身の全テスト通過は、配線漏れ・後始末漏れ・競合を証明しない。
2. Review: Coverageを分類し、Openを `Fix now / Guard now / Block` に分ける。
3. Implement/Sweep: 既存パターンに合わせて最小修正し、同根gapを検索してまとめて直す。新たに外部 API 呼び出しを足したら、ループ・バッチでの呼び出し回数を自己レビューし、共有できる結果は共有する（rate limit）。原因が「実行環境が返す値の前提」（URI scheme 等）なら、使い捨て環境で実値を実測し、実値でtestを書き、姉妹リポも同じ前提で走査する（他リポの編集は対象を確認してから）。
4. Test/Verify: 回帰testやguardを追加し、diagnostics → lint → typecheck → test → buildをartifact/state/exit codeまで確認する。
5. Docs/Cleanup: README、help、CHANGELOG、用語を同期し、一時資材、dead code、terminalを片付ける。
6. Close: `Fix now`を0にし、残件は条件を満たす `Guard now / Block` へ再分類する。

未解決項目が残る場合は、安全条件を再評価し、`Guard now` / `Block` に再分類してから current run を閉じる。再分類できない `Fix now` が残る場合は未完了として明記し、完了宣言しない。ただし自分で実装・接続・検証できる `Fix now`（部品は作ったが入口に未接続、など）は未完了報告で止まらず同じ run で入口への接続と実経路の確認まで続ける。止まってよいのは `Block` 条件だけで、単体テストが通っただけの未接続部品は完了にしない。

Subagent は、大規模 repo / 複数観点 Sweep / 長いログ解析で read-only 調査に限定して使う。使わない場合は理由を最終報告に残す。

## Meta Improvement Scope

prompt / instruction / skill / hook / reusable script 自体に再発要因がある場合のみ扱う。主タスクの修正と検証後、同じスコープで安全な最小変更だけ反映する。別系統の大整理、public/private sync、他資産への波及編集は明示依頼がない限り Next Steps に積む。

## Release Addendum

`release` mode かつ配布対象が明示されたソフトウェア配布物だけに適用する。ドキュメント等は skip。

1. versionの公開済み有無を確認し、既存ならpatch以上を上げ、metadata、lockfile、表示、CHANGELOG、release notesを同期する。bump・commit・push の前に、公開と同じ認証・権限で公開できることを確認する（既公開版への publish が返す `already exists` は権限確認の前に返るため認証の証明にならない。レジストリ固有の検証コマンドか、公開権限を持つと確認済みの ID を使う）。
2. typecheck、lint、test、audit後にbuild/packし、artifactの存在・サイズ・時刻とtarball内容を確認する。stash/checkout/一括編集のあとは `git ls-files --eol -m` で改行を確認し、最終のbuild/packの前に作業コピーの改行規約を戻す。
3. 明示release intentがある場合だけ commit → push → publish → GitHub Releaseへ進む。draft作成にenvironment承認ゲートがある場合も、明示release intentでのみ承認し、公開前にdraft資産のSHA256SUMS・APIのdigest・updater feedを照合する。
4. registry/APIと掲載ページでversion、tag、Release、添付を確認し、送信成功と公開反映を区別する。stale表示だけで再publishしない。
5. 公開確認後、release で解消した Issue へ、release / Marketplace 等へのリンク・確認済み・未確認を分けた結果をコメントし、`gh issue close --reason completed` で閉じる。コミットの `Closes #N` による自動クローズが先に起きた場合は、コメントのみ追加し、state と comment 数を読み戻す。部分公開・未照合では閉じない。
6. 各工程を個別報告し、認証・審査・権限不足は `Block` にする。必須gate達成後はstate同期とcleanupだけ行い、新しい監査を足さない。

## Prompt-only Handoff

`handoffs:` frontmatter や custom agent 前提の記述は追加せず、チャット文脈で再開できる context-based handoff を出力する。`Run Ledger` は常に最大 10 行で出す。`Handoff Packet` と `Handoff Options` は、`Block`、ユーザー判断待ち、重要な `Guard now`、途中停止・partial fix・環境変化など非自明な再開経路がある場合だけ出し、通常の `AI can continue now` だけなら省略する。

Handoff option は `Plan first` / `Rerun refine` / `AI can continue now` / `User decision` を基本にする。

Coverage output は通常 delta-based: `Covered / N/A / Open` の総数、全 `Open` 軸、前回 state からの分類変化（`Covered -> Open` の退行を含む）だけ。Full Coverage Matrix は `verbose` / `full` / `詳細` 明示時だけ。

## Output Contract

出力は次の順序にする。空の任意セクションは省略し、長い作業ログや前回出力の再掲はしない。

| Mode | 必須セクション |
| --- | --- |
| No-Edit | `Plan or Findings` / `Gate` / `Coverage Matrix Summary` / `Safe-to-Fix 判定` / `Recommendation` / `Run Ledger` |
| Executable | `Done` / `Improvement Focus` / `Sweep` / `Check` / `Findings` / `Safe-to-Fix 判定` / `Coverage Sweep` / `100% Pass 判定` / `Next Steps` / `Run Ledger` |
| release | Executable に `Release Status` を追加し、version、artifact、commit、tag、push、publish、GitHub Release、公開確認を個別に `done / skipped / blocked` で示す |

- No-Edit は未編集であること、全 `Open` 軸、分類変化、未修正の `Fix now / Guard now / Block` を明記する。
- Executable は実行した変更と検証コマンド、同根 sweep、`Fix now = 0`、残る `Guard now / Block` の代替と次確認を示す。
- `Documentation / Cleanup` と `Meta Improvements` は該当時だけ出す。

### Run Ledger

常に次の compact form を最大 10 行で出す。No-Edit では `Local State: skipped (no-edit mode)`、`Concrete Improvement` は次回 target、`Closed This Run` は `none` とする。

```text
Run Type: baseline|continuation|rerun|release-prep
Prior State Used: local state|user state file|previous Handoff Packet|previous Run Ledger|none
Local State: used|updated|skipped ({path or reason})
Primary Axis This Run: {前回と重複しない主改善軸}
Concrete Improvement: {完了した改善、またはNo-Editで次回改善する最小対象}
Closed This Run: {閉じた項目と検証結果、またはnone}
Still Open: {No-EditのFix now、またはGuard now / Block / Next Steps}
Reclassified: {分類変更と理由、またはnone}
New Axis Covered: {今回追加で見た別軸}
Next Run Focus: {次に見る1〜3項目}
```

### Handoff（該当時のみ）

`Block`、ユーザー判断待ち、重要な `Guard now`、または非自明な再開経路がある場合だけ次を出す。

```text
Goal: {次に達成すること}
Current State: {未編集のFindings、または完了済み変更・検証・成果物}
Open Items: {Fix now / Guard now / Block / Next Steps。ExecutableではFix now不可}
Prior State Used: {使用したstate}
Recommended Path: {Plan first / Rerun refine / AI can continue now / User decision}
Resume Prompt: {次ターンでそのまま使える依頼文}
Do Not: {触らない範囲 / 未確認前提 / 公開・削除禁止}
```

複数経路の選択が必要な場合だけ、`Handoff Options / Next Action Suggestions` を `候補 / 目的 / いつ選ぶか / 依頼文` の表で追加する。

## Final Self-Check

- 前回状態を `Closed / Still Open / Reclassified / New` に動かし、主改善軸と具体改善を示した。
- Coverage と gap を分類した。Executable は `Fix now = 0` まで再検証し、No-Edit は未修正と明記した。
- `Guard now / Block` に試行・代替・次確認があり、Run Ledger（最大10行）と state（`.git/info/refine-product-state.md` のみ、上限遵守）を更新または省略理由を記載した。
- Handoff は必要条件を満たす場合だけ出し、前回本文を転載していない。
- 一時資材、dev server、task terminalを片付けた（残す場合は理由）。

## Run Boundary

- No-Edit mode（plan / review / dry-run）指定。
- `Fix now` が 0 件で、`Guard now` / `Block` の代替と次確認が記録済み。
- 同一原因の再試行が 3 回超過。
- 安全上ユーザー確認が必要で、非破壊の Guard now を試した。
