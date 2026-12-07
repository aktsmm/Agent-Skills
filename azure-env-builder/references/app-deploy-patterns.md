# アプリデプロイパターン

App Service / AKS / Container Apps への配備で、Azure 固有に外しやすい点だけを残す。マニフェスト、Helm、Bicep の一般的な書き方は省く。

## App Service

- コンテナ配備: `kind: 'app,linux,container'`、`linuxFxVersion: 'DOCKER|<acr>.azurecr.io/<image>:<tag>'`、`acrUseManagedIdentityCreds: true`、`WEBSITES_PORT`。Managed Identity に AcrPull（`7f951dda-4ed3-4680-a7ca-43fe172d538d`）を付与する。
- 本番ゼロダウンタイムはスロット: `az webapp deploy --slot staging --src-path app.zip --type zip` → `az webapp deployment slot swap --slot staging --target-slot production`。
- `WEBSITE_RUN_FROM_PACKAGE=1` で読み取り専用パッケージ実行。

## AKS

- ACR 連携: `az aks update -g <rg> -n <aks> --attach-acr <acr>`（imagePullSecret 不要）
- 認証情報: `az aks get-credentials -g <rg> -n <aks>`
- AGIC の Ingress: 非推奨の annotation `kubernetes.io/ingress.class` ではなく `spec.ingressClassName: azure-application-gateway`
- Key Vault: アドオン `azure-keyvault-secrets-provider` + `SecretProviderClass`（CSI driver `secrets-store.csi.k8s.io`）。tenantId などは values に直書きせず CI から渡す
- Pod からの Azure 認証: Workload Identity
- GitOps (Flux v2) は AKS 拡張で入れる: `az k8s-extension create --cluster-type managedClusters --extension-type microsoft.flux ...`

## Container Apps

- secret は Key Vault 参照 + managed identity（`identity: 'system'` または user-assigned の resource ID）。
- Canary: `az containerapp ingress traffic set --revision-weight <rev1>=90 <rev2>=10`（複数 revision モードが前提）。
- 低コスト demo の hosting 選択は [low-cost-ops-demo.md](low-cost-ops-demo.md)。

## CI/CD

Bicep 用パイプラインは [cicd-templates/](cicd-templates/README.md)。アプリ配備ワークフローで Azure 固有に押さえる点:

- 認証は OIDC（federated credential）。`azure/login@v2` に `client-id` / `tenant-id` / `subscription-id`、job に `permissions: id-token: write`。SP + シークレット（`creds: ${{ secrets.AZURE_CREDENTIALS }}`）は非推奨（[Use GitHub Actions to connect to Azure](https://learn.microsoft.com/azure/developer/github/connect-from-azure)）
- App Service: 上記スロット配備 → swap
- AKS: `az acr build --registry <acr> --image <name>:${{ github.sha }} .` → `az aks get-credentials` → `helm upgrade --install ... --set image.tag=${{ github.sha }} --wait` → `kubectl rollout status`
- Container Apps: `az acr build ...` → `az containerapp update --image <acr>.azurecr.io/<name>:${{ github.sha }}` → `az containerapp revision list -o table`
