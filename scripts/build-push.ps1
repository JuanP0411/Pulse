param(
  [Parameter(Mandatory = $true)]
  [string]$AcrLoginServer,
  [string]$ImageTag = "latest"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$AcrName = $AcrLoginServer.Split(".")[0]

az acr login --name $AcrName

docker build -t "${AcrLoginServer}/pulse-api:${ImageTag}" "$Root/apps/api"
docker build -t "${AcrLoginServer}/pulse-web:${ImageTag}" "$Root/apps/web"

docker push "${AcrLoginServer}/pulse-api:${ImageTag}"
docker push "${AcrLoginServer}/pulse-web:${ImageTag}"

Write-Host "Pushed:"
Write-Host "  ${AcrLoginServer}/pulse-api:${ImageTag}"
Write-Host "  ${AcrLoginServer}/pulse-web:${ImageTag}"
Write-Host ""
Write-Host "Update k8s/overlays/dev/kustomization.yaml images.newName, then:"
Write-Host "  kubectl apply -k k8s/overlays/dev"
