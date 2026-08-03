#!/usr/bin/env bash
set -euo pipefail

# Install ingress-nginx on AKS (one-time), then apply Pulse manifests.
# Usage: ./scripts/deploy.sh [overlay]
# Default overlay: overlays/dev

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OVERLAY="${1:-overlays/dev}"

kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.11.3/deploy/static/provider/cloud/deploy.yaml

echo "Waiting for ingress-nginx controller..."
kubectl -n ingress-nginx wait --for=condition=available deploy/ingress-nginx-controller --timeout=300s

kubectl apply -k "${ROOT}/k8s/${OVERLAY}"

echo
echo "Pods:"
kubectl -n pulse get pods
echo
echo "Ingress:"
kubectl -n pulse get ingress
echo
echo "When ADDRESS is set, open http://<ADDRESS>/"
