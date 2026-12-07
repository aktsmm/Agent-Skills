# ヒアリングチェックリスト

Bicep を書く前に確認する項目。生成 AI が既に知っている一般論は省き、構成を変える判断点だけを残す。

## 必須（未確定なら実装に進まない）

- Azure サブスクリプション ID / Microsoft Entra テナント（`az account show` で固定してから着手）
- 環境名（dev / staging / prod）、リージョン、デプロイ方式（Bicep / Azure CLI）、スコープ（ResourceGroup / Subscription）
- 命名規則・必須タグ（既存規約があればそれを優先）
- 接続パターン: パブリック / 閉域（Private Endpoint）/ ハイブリッド（VPN / ExpressRoute）
- 新規 VNet か既存 VNet 接続か（CIDR 重複、Hub-Spoke、Peering）
- 既存の Azure Policy / 管理グループ制約（Public IP 禁止、タグ必須、NSG 自動付与など）
- コスト許容と、削除・cleanup 方針

## SKU・サービス選択で外しやすい点

- VPN Gateway: 非 AZ の VpnGw1-5 は新規作成不可。AZ SKU（VpnGw1AZ 以上）を選ぶ。Active-Active / P2S の要否を確認する。
- ExpressRoute Gateway: ErGw1AZ-3AZ / ErGwScale / 非 AZ（Standard / HighPerf / UltraPerf）から選ぶ。
- Redis: Azure Cache for Redis は 2028-09-30 廃止、2026-04-01 以降は新規顧客が作成不可。新規は Azure Managed Redis。
- Private Endpoint が要るサービス（Storage / SQL / Key Vault / ACR / Cosmos DB 等）と Private DNS Zone の置き場所（Hub 集約か Spoke ごとか）を先に決める。
- 認証方式: Managed Identity（User-Assigned 推奨）/ Key Vault RBAC モード / Microsoft Entra 認証。
- DR・バックアップ: 対象、DR リージョン、Geo / ゾーン冗長の要否。Recovery Services vault / Backup Vault を作るなら削除時の運用手順（保護停止、backup data 削除、soft delete retention）も確認する。
- 監視: Log Analytics の保持日数、アラート要件。

## 使い方

1. 上記を埋める（不明点はユーザーに確認し、推測で決めない）
2. MCP ツールで最新スキーマを取得（[SKILL.md](../SKILL.md) の Required: MCP Tools）
3. Bicep 実装に進む
