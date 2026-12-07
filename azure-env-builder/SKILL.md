---
name: azure-env-builder
description: "[Alpha] Experimental Azure environment builder for infrastructure and deployment design. Use when building Azure infrastructure, generating Bicep with AVM modules, deploying apps to App Service/AKS/Container Apps, designing Hub-Spoke/AKS/AI Foundry architectures, or creating low-cost Azure operations demos."
argument-hint: "構築したい Azure 構成、アプリ、制約条件"
user-invocable: true
license: CC BY-NC-SA 4.0
metadata:
  author: yamapan (https://github.com/aktsmm)
---

# Azure Environment Builder

Enterprise Azure environment builder skill.

## When to Use

- **Azure**, **Bicep**, **infrastructure**, **deploy app**
- Building enterprise Azure environments
- Deploying apps to App Service, AKS, or Container Apps
- Designing Hub-Spoke, AKS, or AI Foundry architectures
- Creating low-cost Azure operations demos with alerts, logs, portal steps, and minimal always-on resources

## When NOT to Use

- 使い捨ての検証 lab を作って機能・制約・route 挙動を試し、cleanup まで回したいとき（対象外）
- 本番障害を read-only で切り分けたいとき（対象外）

## Workflow

1. **Interview** - Gather requirements + select architecture pattern
2. **MCP Tools** - Fetch latest AVM/schema info
3. **Scaffold** - Generate environment folder via `scripts/scaffold_environment.ps1`
4. **Implement** - Write Bicep with AVM modules (VM init via cloud-init / CustomScriptExtension); review with [review-checklist.md](references/review-checklist.md)
5. **CI/CD** - Generate pipeline templates ([cicd-templates/](references/cicd-templates/README.md))
6. **Deploy** - `what-if` first; show the result (no unintended deletes, SKU/cost as expected) and get the user's go-ahead on the confirmed subscription before executing

## Required: MCP Tools

**Run before generating Bicep code:**

```
mcp_bicep_experim_get_bicep_best_practices
mcp_bicep_experim_list_avm_metadata
mcp_bicep_experim_get_az_resource_type_schema(azResourceType, apiVersion)
microsoft_docs_search(query: "Private Endpoint Bicep")
```

## Interview Checklist

→ **[references/hearing-checklist.md](references/hearing-checklist.md)** (subscription/tenant, environment, region, deploy type, connectivity, SKU gotchas)

## Architecture Patterns

→ **[references/architecture-patterns.md](references/architecture-patterns.md)** (Hub-Spoke, Web + DB, Container Apps / AKS, AI Foundry, data analytics, proxy VM)

## Commands

```powershell
# Scaffold environment folder
pwsh scripts/scaffold_environment.ps1 -Environment <env> -Location <region> -DeploymentMode <CLI|Bicep|Both>

# Validate / preview
az deployment group what-if --resource-group <rg> --template-file main.bicep
```

## Key References

| File                                                                  | Purpose                                 |
| --------------------------------------------------------------------- | --------------------------------------- |
| [hearing-checklist.md](references/hearing-checklist.md)               | Interview items and SKU gotchas         |
| [architecture-patterns.md](references/architecture-patterns.md)       | Architecture patterns                   |
| [avm-modules.md](references/avm-modules.md)                           | AVM module catalog (versions snapshot)  |
| [service-config-templates.md](references/service-config-templates.md) | Service config linking, role IDs        |
| [app-deploy-patterns.md](references/app-deploy-patterns.md)           | App deploy (Azure-specific points)      |
| [low-cost-ops-demo.md](references/low-cost-ops-demo.md)               | Low-cost operations demos               |
| [environment-template.md](references/environment-template.md)         | Environment README template             |
| [review-checklist.md](references/review-checklist.md)                 | Review checklist                        |
| [cicd-templates/](references/cicd-templates/README.md)                | CI/CD templates                         |

## Done Criteria

- [ ] Interview checklist completed
- [ ] MCP tools fetched latest info
- [ ] Bicep files generated
- [ ] `az deployment group what-if` succeeded
- [ ] Verify live app/data-path readiness; a successful resource deployment or `Running` state alone is insufficient
