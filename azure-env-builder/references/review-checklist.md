# レビューチェックリスト

## 一般

- [ ] 環境名とリソース命名が命名規約に従っている
- [ ] `env/<environment>/README.md` に目的・スコープ・手順が記載されている
- [ ] 認証情報・シークレットがハードコードされていない
- [ ] タグ (環境/プロジェクト/コストセンター) が設定されている

## Azure CLI 方式

- [ ] `deploy.ps1` に対象リソースグループ / サブスクリプションが明示されている
- [ ] `-WhatIf` / dry-run の結果が確認済み
- [ ] ログ / 出力が `env/<environment>/logs/` に保存されている

## Bicep 方式

- [ ] `az bicep build` でエラーなくビルドできる
- [ ] `az bicep lint` で警告がない (または理由が明記)
- [ ] パラメータファイルにデフォルトが設定され、必須項目が明確
- [ ] `what-if` の結果が確認済みで、意図しないリソース削除がない
- [ ] 公式サンプル (MCP) を参考にしている

## ネットワーク

- [ ] Private Endpoint が必要なリソースに設定され、Private DNS Zone の VNet link が正しい

## データサービス

- [ ] Redis: TLS 1.2 以上、Microsoft Entra 認証が有効（新規は Azure Managed Redis。Azure Cache for Redis は 2028-09-30 廃止）
- [ ] バックアップ / リテンション設定が要件を満たす

## 監視・可観測性

- [ ] Diagnostic Settings とアラートルールが主要リソースに設定されている

## セキュリティ

- [ ] Managed Identity（User-Assigned 推奨）+ Key Vault 参照でシークレット管理、RBAC は最小権限

## DR・バックアップ

- [ ] Recovery Services vault / Backup Vault を作る場合、soft delete retention と削除時の運用手順（保護停止、backup data 削除、container unregister、soft-deleted instance の purge 待ち）を README または運用メモに記載している

## ドキュメント

- [ ] 手順の再現性が確認できる（次のアクションまたは改善点も記載）
