---
name: write-tests
description: "指定したコードの自動テストを追加・実行するときに使う。既存テストを調べ、正常系・異常系・境界値・状態遷移を計画し、1件ずつ実装して検証する。対象ファイルやパスが不明なら確認する。"
argument-hint: "テスト対象のファイルまたはパス（必須）、フレームワーク・モック対象（任意）"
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

# write tests

## 対象（必須）

- **ファイル**: （ファイルを添付 or パスを記載）
- **フレームワーク**: pytest / jest / vitest / 他（指定なければ自動検出）。モック対象（外部 API / DB など）は任意指定
- 対象ファイルまたはパスが無い場合は、広い範囲を推測せず確認して停止する

## 指示

1. **分析**: テスト対象の責務と入出力パターンを把握し、既存テストがあれば確認して重複を避ける
2. **計画**: テストケースを書く前に、ケース（正常系 / 異常系 / 境界値）・入力例・期待結果・優先度の表を示す
   - 単位を切り替える入力は、端数を含む値（例 1.001 kg → 1001 g）と単位違いで範囲外になる値で試す。切替・別フォームへの移行・下書き復元後も基準単位の値が一致し、不正値の保存を拒否することを確かめる
   - 明細を照合する処理は、総額が同じで「変更なし」「内訳だけ変更」「内訳不明」を分ける。差し替えた条件に前回の確認済み判定が残らないか、再読込後の出力まで検証する
3. **実装**: 1 ケースずつ書く。テスト名・構成は既存 repo と framework の規則を最優先する
4. **検証**:
   - 非同期処理は受付と完了を分け、今回の要求に対応する結果と期待値の両方を照合する。前回の正しい値と今回の誤った値でそれぞれ明示的に失敗し、今回の正しい値でだけ合格することを試す
   - テストを実行して全て PASS を確認し、失敗したらその場で修正する。カバレッジは可能なら確認
   - 表示文言を検証するテストが複数 locale を持つ製品では、各 locale で実行する（英語文言だけを期待する assertion は他 locale で落ちる）
   - VS Code の task 実行（`runTask`）は使わない（確認待ちを避けるため、`powershell` / `execute/runInTerminal` で非対話・単発・timeout 指定で実行する）
