# Tasks API — DevOps project

A small REST API (to-do list) built with Python and Flask, with Docker, Kubernetes, CI/CD, monitoring and security scans.

## API

| Method | Path | What it does |
|---|---|---|
| GET | `/health` | Is the service alive? |
| GET | `/tasks` | List tasks |
| POST | `/tasks` | Create a task, body `{"title": "..."}` |
| GET | `/tasks/{id}` | Read one task |
| PUT | `/tasks/{id}` | Mark a task as done |
| DELETE | `/tasks/{id}` | Delete a task |
| GET | `/metrics` | Prometheus metrics |

Examples (PowerShell):

```powershell
Invoke-RestMethod -Method Post http://localhost:8000/tasks -ContentType application/json -Body '{"title":"study devops"}'
```

```powershell
Invoke-RestMethod http://localhost:8000/tasks
```

```powershell
Invoke-RestMethod -Method Put http://localhost:8000/tasks/1
```

## Run locally (without Docker)

Needs Python 3.13 or newer.

```powershell
py -m venv .venv
```

```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt
```

```powershell
.venv\Scripts\python -m flask --app app run --port 8000
```

Tests and static security scan:

```powershell
.venv\Scripts\python -m pytest -v
```

```powershell
.venv\Scripts\python -m bandit app.py
```

## Run with Docker Compose (API + monitoring)

```powershell
docker compose up -d --build
```

| Tool | Address | Use |
|---|---|---|
| API | http://localhost:8000/tasks | the service |
| Prometheus | http://localhost:9090 | metrics database |
| Grafana | http://localhost:3001/d/tasks-api | dashboard |
| Jaeger | http://localhost:16686 | traces |

Logs: `docker compose logs api`. Stop everything: `docker compose down`.

## Run in Kubernetes (kind)

Install kind once:

```powershell
winget install Kubernetes.kind
```

Then:

```powershell
kind create cluster --name demo
```

```powershell
docker build -t devops-tasks-api:latest .
```

```powershell
kind load docker-image devops-tasks-api:latest --name demo
```

```powershell
kubectl apply -f k8s/
```

```powershell
kubectl rollout status deployment/tasks-api
```

```powershell
kubectl port-forward service/tasks-api 8080:8000
```

The API is then on http://localhost:8080/tasks.

## CI/CD pipeline (`.github/workflows/ci-cd.yml`)

1. **test**: unit tests and Bandit (SAST).
2. **deploy**: build the image, deploy to a temporary kind cluster, smoke test, OWASP ZAP scan (DAST).
3. **publish** (only on `main`): push the image to GitHub Container Registry, `ghcr.io/<user>/<repo>`.

Scan reports are downloadable from each pipeline run (Artifacts). Local copies are in `docs/evidence/`.

## Files

```
app.py               the API
tests/               unit tests
Dockerfile           how to build the image
docker-compose.yml   API + Prometheus + Grafana + Jaeger
k8s/                 Kubernetes manifests
monitoring/          Prometheus and Grafana settings
openapi.yaml         API description used by the ZAP scan
```

## Report and presentation

- Final report: [docs/REPORT.md](docs/REPORT.md) and [docs/Final_Report.docx](docs/Final_Report.docx)
- Presentation: [docs/Presentation.pptx](docs/Presentation.pptx)
- Evidence (scans, metrics, logs, dashboards, traces): [docs/evidence/](docs/evidence/)

Author: Mohamed Aziz Rouissi
