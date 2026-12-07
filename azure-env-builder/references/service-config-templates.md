# サービス設定連携

リソース間の設定連携で外しやすい点。全文の Bicep は省き、モジュールの入出力は AVM README で確認する。

## 方針

- 接続はキーより Managed Identity + エンドポイント URL（Storage / Cosmos DB / Service Bus）を優先する。キー認証が必須な場合のみ接続文字列を Key Vault に格納し、App Service は `@Microsoft.KeyVault(VaultName=<kv>;SecretName=<name>)`、Container Apps は `secrets.secureList[].keyVaultUrl` + `identity` で参照する。
- Key Vault 参照を使う App Service には `keyVaultAccessIdentityResourceId`（User-Assigned の場合）と Key Vault Secrets User の RBAC が要る。
- Redis: Azure Cache for Redis（Basic/Standard/Premium）は新規顧客の作成が 2026-04-01 から不可、2028-09-30 廃止。新規は Azure Managed Redis（`avm/res/cache/redis-enterprise`）。下表の接続文字列形式は既存キャッシュ向け。
- Bicep で `existing` を使いキーを取るとき、パラメーター `environment` が関数 `environment()` を隠すため `az.environment().suffixes.storage` と書く。`existing` の名前はデプロイ開始時に確定した値を使う。
- Private Endpoint の DNS ゾーンは `privatelink.blob.core.windows.net` / `privatelink.database.windows.net` / `privatelink.vaultcore.azure.net` / `privatelink.azurewebsites.net` を一括管理し、Hub / Spoke に VNet link する。
- 診断設定は `categoryGroup: 'allLogs'` + `AllMetrics` を Log Analytics へ。App Insights は `workspaceResourceId` 付き（workspace-based）で作り、App Service へ `APPLICATIONINSIGHTS_CONNECTION_STRING` と `ApplicationInsightsAgent_EXTENSION_VERSION=~3` を渡す。
- Squid / NVA 経由にするときは、VM に固定 Private IP と `enableIPForwarding: true` を付け、UDR の `nextHopType: VirtualAppliance` にその IP を指定する。

## Role Definition ID

| ロール | ID |
| --- | --- |
| Storage Blob Data Contributor | `ba92f5b4-2d11-453d-a403-e96b0029c9fe` |
| Storage Blob Data Reader | `2a2b9908-6ea1-4ae2-8e65-a410df84e7d1` |
| Key Vault Secrets User | `4633458b-17de-408a-b874-0445c86b69e6` |
| Key Vault Certificates Officer | `a4417e6f-fecd-4de8-b567-7b0420556985` |
| SQL DB Contributor（管理プレーンのみ） | `9b7fa17d-e63e-47b0-bb0a-15c516ac86ec` |
| AcrPull | `7f951dda-4ed3-4680-a7ca-43fe172d538d` |
| Cognitive Services OpenAI User | `5e0bd9bd-7b93-4f28-af87-19fc36ad61bd` |

## 接続文字列早見表

| サービス | 接続方式 | 形式 |
| --- | --- | --- |
| SQL Database | Managed Identity | `Server=tcp:{fqdn},1433;Database={db};Authentication=Active Directory Managed Identity;User Id={clientId};` |
| Storage Blob / Cosmos DB / Service Bus | Managed Identity | エンドポイント URL のみ + SDK で認証 |
| Redis（既存） | 接続文字列 | `{host}:6380,password={key},ssl=True,abortConnect=False` |
| Event Hub | 接続文字列 | `Endpoint=sb://{namespace}.servicebus.windows.net/;SharedAccessKeyName={keyName};SharedAccessKey={key}` |
