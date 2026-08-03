#!/usr/bin/env bash
set -euo pipefail

# Usage: ./scripts/build-push.sh <acr_login_server>
# Example: ./scripts/build-push.sh pulseacr12345.azurecr.io

ACR_LOGIN_SERVER="${1:?ACR login server required, e.g. myregistry.azurecr.io}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TAG="${IMAGE_TAG:-latest}"

az acr login --name "${ACR_LOGIN_SERVER%%.*}"

docker build -t "${ACR_LOGIN_SERVER}/pulse-api:${TAG}" "${ROOT}/apps/api"
docker build -t "${ACR_LOGIN_SERVER}/pulse-web:${TAG}" "${ROOT}/apps/web"

docker push "${ACR_LOGIN_SERVER}/pulse-api:${TAG}"
docker push "${ACR_LOGIN_SERVER}/pulse-web:${TAG}"

echo "Pushed:"
echo "  ${ACR_LOGIN_SERVER}/pulse-api:${TAG}"
echo "  ${ACR_LOGIN_SERVER}/pulse-web:${TAG}"
echo
echo "Update k8s/overlays/dev/kustomization.yaml images.newName to match, then:"
echo "  kubectl apply -k k8s/overlays/dev"
