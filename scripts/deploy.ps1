param(
  [string]$Overlay = "overlays/dev"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.11.3/deploy/static/provider/cloud/deploy.yaml

Write-Host "Waiting for ingress-nginx controller..."
kubectl -n ingress-nginx wait --for=condition=available deploy/ingress-nginx-controller --timeout=300s

kubectl apply -k "$Root/k8s/$Overlay"

Write-Host ""
Write-Host "Pods:"
kubectl -n pulse get pods
Write-Host ""
Write-Host "Ingress:"
kubectl -n pulse get ingress
Write-Host ""
Write-Host "When ADDRESS is set, open http://<ADDRESS>/"
