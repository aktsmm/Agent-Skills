# アーキテクチャパターン

汎用の Bicep 全文は載せない。モジュールとパラメーターは Bicep MCP（`list_avm_metadata` / `get_az_resource_type_schema`）か各 AVM の README で最新版を確認してから書く。バージョンは [avm-modules.md](avm-modules.md)。

## パターンと AVM 入口

| パターン | 入口モジュール | 連携の要点 |
| --- | --- | --- |
| Hub-Spoke | `ptn/network/hub-networking`、`res/network/azure-firewall`、`res/network/bastion-host` | Spoke の UDR は 0.0.0.0/0 → Firewall Private IP。Private DNS Zone は Spoke VNet へリンク。診断ログは Hub の Log Analytics へ |
| Web + DB | `res/web/serverfarm`、`res/web/site`、`res/sql/server` | 接続文字列は Key Vault 参照か Managed Identity。App Insights は connection string（iKey は非推奨） |
| Container Apps / AKS | `res/app/managed-environment`、`res/app/container-app`、`res/container-service/managed-cluster` | Container Apps の secret は Key Vault 参照 + managed identity。AKS は private cluster + Entra RBAC（`aadProfile.enableAzureRbac`）を既定候補に |
| AI / ML | `ptn/ai-ml/ai-foundry`、`res/cognitive-services/account` | 現行の Microsoft Foundry は hub ではなく Foundry resource + project 構成。`includeAssociatedResources` で Key Vault / AI Search / Storage / Cosmos DB を同時作成（既存は `*Configuration.existingResourceId`、2026-10-04 に AVM README で確認） |
| データ分析 | `res/synapse/workspace`、`res/fabric/capacity` | Synapse は managed VNet と Data Lake Storage を併せて指定 |
| プロキシ / ゲートウェイ VM | `res/compute/virtual-machine` | `enableIPForwarding: true`、固定 Private IP、UDR の nextHop にその IP。初期化は cloud-init（`customData`）か CustomScriptExtension |

## 落とし穴

- モデル名・版は廃止予定が頻繁に変わる。Foundry / OpenAI の `deployments` を書く前に、モデル廃止スケジュールを確認する。
- SQL Server への RBAC 付与は管理プレーンのみ。DB データアクセスは Entra 認証の contained user を別途作成する。SQL の `administrators` に Managed Identity を入れる場合は `azureADOnlyAuthentication` の影響を確認する。
- 例にある `adminPassword` / `administratorLoginPassword` は `@secure()` パラメーターか Key Vault 参照で渡し、ハードコードしない。
- Private Link 用 DNS ゾーンは `ptn/network/private-link-private-dns-zones` で一括作成し、Hub / Spoke 両方へ VNet link する。
- Key Vault にシークレットを書くモジュールは、呼び出し元 identity への RBAC 付与（Secrets Officer 等）に `dependsOn` する。
