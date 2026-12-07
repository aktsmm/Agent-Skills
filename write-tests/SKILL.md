---
name: write-tests
description: "コードを分析し、テストを段階的に生成・実行"
argument-hint: "テスト対象のファイル / パス、フレームワーク（任意）"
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

対象コードを分析し、テストを段階的に生成・実行する。

## 対象（必須）

- **ファイル**: （ファイルを添付 or パスを記載）
- **フレームワーク**: pytest / jest / vitest / 他（指定なければ自動検出）。モック対象（外部 API / DB など）は任意指定
- 対象ファイルまたはパスが無い場合は、広い範囲を推測せず確認して停止する

## 指示

1. **分析**: テスト対象の責務と入出力パターンを把握し、既存テストがあれば確認して重複を避ける
2. **計画**: テストケースを書く前に、ケース（正常系 / 異常系 / 境界値）・入力例・期待結果・優先度の表を示す
3. **実装**: 1 ケースずつ書く。テスト名・構成は既存 repo と framework の規則を最優先する
4. **検証**:
   - テストを実行して全て PASS を確認し、失敗したらその場で修正する。カバレッジは可能なら確認
   - 表示文言を検証するテストが複数 locale を持つ製品では、各 locale で実行する（英語文言だけを期待する assertion は他 locale で落ちる）
   - VS Code の task 実行（`runTask`）は使わない（確認待ちを避けるため、`powershell` / `execute/runInTerminal` で非対話・単発・timeout 指定で実行する）
