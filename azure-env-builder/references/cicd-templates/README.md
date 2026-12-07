# CI/CD テンプレート

Azure Bicep デプロイ用パイプライン。ブランチ戦略・環境保護の一般論は省く。

| ファイル | プラットフォーム | 備考 |
| --- | --- | --- |
| [github-actions.yml](github-actions.yml) | GitHub Actions | Lint / ARM 検証 / What-If / 環境別デプロイ / 承認ゲート / PR コメント |
| [azure-pipelines.yml](azure-pipelines.yml) | Azure DevOps | 同上（PR コメントなし） |

## 認証

同梱テンプレートは SP + シークレット（`AZURE_CREDENTIALS`、`az ad sp create-for-rbac --sdk-auth`）方式。Microsoft Learn ではこの方式を非推奨とし、OIDC（federated credential）を推奨している（[Use GitHub Actions to connect to Azure](https://learn.microsoft.com/azure/developer/github/connect-from-azure)）。新規構築では `azure/login@v2` を `client-id` / `tenant-id` / `subscription-id` 指定に、job に `permissions: id-token: write` を足して使う。SP を作る場合の Contributor はリソースグループスコープに限定し、出力（clientSecret 等）をコミットしない。

## 承認ゲート

prod は環境保護ルール（GitHub: Environments の Required reviewers、Azure DevOps: Environments の Approvals and checks）で承認者を置く。What-If の結果を承認者が確認できる構成にする。

## よくあるエラー

| エラー | 原因 | 解決策 |
| --- | --- | --- |
| `ResourceGroupNotFound` | RG が存在しない | 先に RG を作成するか Subscription スコープに変更 |
| `DeploymentQuotaExceeded` | デプロイ履歴上限 | 古いデプロイを削除 |
