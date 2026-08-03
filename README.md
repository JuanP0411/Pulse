# Pulse

Public internet uptime and latency monitor — React + FastAPI + Postgres + Redis — deployed on Azure AKS with Terraform and Kustomize.

No accounts. Seeded public endpoints are checked on a schedule by workers; suggest new URLs anonymously (rate-limited).

```
Browser → Ingress → web (React) / api (FastAPI)
                         ↓
                   Postgres + Redis
CronJob → enqueue → Redis → worker pods → HTTP probes → Postgres
```

## Layout

```
apps/api/          FastAPI app + worker entrypoint (shared image)
apps/web/          Vite React dashboard
infra/terraform/   Azure RG, VNet, ACR, AKS
k8s/base/          Manifests (Postgres, Redis, api, worker+HPA, web, CronJobs, Ingress)
k8s/overlays/dev/  Image registry overrides for ACR
scripts/           Build/push and deploy helpers
docker-compose.yml Local full stack (optional)
```

## Prerequisites

- Azure CLI (`az`), logged in (`az login`)
- Terraform >= 1.5
- Docker
- kubectl
- Node 22+ (frontend local only)
- Python 3.12+ (API local only)

## 1. Provision Azure (Terraform)

```powershell
cd infra/terraform
copy terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars — set a globally unique acr_name (alphanumeric only)
terraform init
terraform apply
```

Wire kubectl:

```powershell
terraform output -raw get_credentials_command | Invoke-Expression
# or run the printed: az aks get-credentials --resource-group ... --name ...
```

Note the ACR login server:

```powershell
terraform output -raw acr_login_server
```

## 2. Build and push images

```powershell
cd ../..
.\scripts\build-push.ps1 -AcrLoginServer "<acr>.azurecr.io"
```

Edit [`k8s/overlays/dev/kustomization.yaml`](k8s/overlays/dev/kustomization.yaml) and replace `YOUR_ACR.azurecr.io` with your ACR login server on both images.

## 3. Deploy to AKS

Install ingress-nginx and apply Pulse:

```powershell
.\scripts\deploy.ps1
```

Watch for an external address:

```powershell
kubectl -n pulse get ingress -w
kubectl -n pulse get pods
```

Open `http://<INGRESS_ADDRESS>/`.

CronJob `enqueue-checks` runs every 2 minutes. Trigger one early:

```powershell
kubectl -n pulse create job --from=cronjob/enqueue-checks enqueue-now
```

## Local stack (Docker Compose)

```powershell
docker compose up --build
```

- UI: http://localhost:8080  
- API: http://localhost:8000/docs  
- Enqueue: `curl -X POST http://localhost:8000/api/admin/enqueue`

## Kubernetes tinkering playbook

These are the knobs this app is built around:

| Move | Command / tip |
|------|----------------|
| Scale workers | `kubectl -n pulse scale deploy/worker --replicas=5` |
| Watch HPA | `kubectl -n pulse get hpa worker -w` |
| Force enqueue | `kubectl -n pulse create job --from=cronjob/enqueue-checks manual-enqueue` |
| Queue depth | `kubectl -n pulse exec deploy/api -- python -c "from app.queue import queue_depth; print(queue_depth())"` |
| Break readiness | Edit api Deployment probes or kill Redis and watch `/readyz` fail / pods unready |
| Postgres shell | `kubectl -n pulse exec -it sts/postgres -- psql -U pulse -d pulse` |
| Drain a node | `kubectl drain <node> --ignore-daemonsets --delete-emptydir-data` then uncordon |
| Logs | `kubectl -n pulse logs -l app=worker -f` |
| Rollout | `kubectl -n pulse rollout restart deploy/api deploy/worker deploy/web` |

Change check frequency by editing the CronJob schedule in [`k8s/base/cronjobs.yaml`](k8s/base/cronjobs.yaml). Change worker concurrency via ConfigMap `WORKER_CONCURRENCY`.

## API surface

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/targets` | List monitored endpoints |
| GET | `/api/targets/{id}/checks` | Check history |
| GET | `/api/summary` | Up/down + latency percentiles |
| POST | `/api/targets` | Suggest a URL (rate-limited) |
| POST | `/api/admin/enqueue` | Enqueue all active targets |
| POST | `/api/admin/prune` | Delete checks older than `PRUNE_DAYS` |
| GET | `/healthz` / `/readyz` | Liveness / readiness |

## Secrets

[`k8s/base/secret.yaml`](k8s/base/secret.yaml) ships with learning defaults. Change `POSTGRES_PASSWORD`, `REDIS_PASSWORD`, and matching `DATABASE_URL` / `REDIS_URL` before any shared or long-lived cluster.

## Cost note

AKS with 2× `Standard_B2s` plus ACR Basic incurs Azure charges. Tear down when done:

```powershell
cd infra/terraform
terraform destroy
```

## Next steps (optional)

- cert-manager + TLS on the Ingress
- Custom DNS / Azure Front Door
- GitOps (Flux/Argo) instead of manual `kubectl apply`
- Azure Database for PostgreSQL / Azure Cache for Redis if you want PaaS instead of in-cluster state
