# DevOps Project: Final Report

**Student:** Mohamed Aziz Rouissi, final-year software engineering student, ENICarthage
**Date:** 19 December 2026
**Repository:** https://github.com/azizrouissi19-code/devops-tasks-api

## 1. Goal and scope

The goal was to take one small backend service through the whole DevOps cycle: plan, code, test, scan, containerize, deploy, observe and document. The service is a **Tasks REST API** (a to-do list) written in Python with Flask. It is a single file of 96 lines, below the 150-line limit, so the effort goes into the automation and operations around it rather than into business logic.

Work was split into 6 GitHub issues, one per task. Each task has its own branch and its own pull request, stacked in order: API, Docker, monitoring, Kubernetes, documentation, CI/CD.

## 2. Architecture

```
Developer -> GitHub (issue, branch, pull request) -> GitHub Actions
   test + SAST -> build image -> deploy to kind -> smoke test + DAST -> push to GHCR

Client -> Tasks API (Flask + Gunicorn) --metrics--> Prometheus --> Grafana
                    |--traces--> Jaeger
                    |--JSON logs--> standard output
```

| Endpoint | Purpose |
|---|---|
| `GET /health` | liveness and readiness check |
| `GET /metrics` | Prometheus metrics |
| `GET /tasks`, `POST /tasks` | list and create tasks |
| `GET`, `PUT`, `DELETE /tasks/{id}` | read, complete, delete one task |

Tasks are kept in memory. This keeps the code short, but it forces one Gunicorn worker and one Kubernetes replica (see section 6).

## 3. Tools and why

| Need | Tool | Reason |
|---|---|---|
| API | Python, Flask, Gunicorn | short, readable code |
| Tests | pytest (4 tests) | simple and fast |
| CI/CD | GitHub Actions | built into GitHub |
| Container | Docker, Docker Compose | same environment everywhere |
| Orchestration | Kubernetes with kind | runs a real cluster locally and inside CI |
| Metrics and dashboard | Prometheus, Grafana | common standard |
| Tracing | OpenTelemetry, Jaeger | open standard with a visual view |
| SAST | Bandit | free Python static scanner |
| DAST | OWASP ZAP | free runtime scanner that reads an OpenAPI file |
| Image registry | GitHub Container Registry | no extra account needed |

## 4. CI/CD pipeline

The pipeline in `.github/workflows/ci-cd.yml` has three jobs:

1. **test**: install dependencies, run the unit tests, run Bandit (SAST). The scan report is uploaded as an artifact.
2. **deploy**: build the Docker image, create a temporary kind cluster, load the image, apply the manifests in `k8s/`, wait for the rollout, run a smoke test (`/health` and a `POST /tasks`), then run an OWASP ZAP API scan (DAST). The ZAP report is uploaded as an artifact.
3. **publish** (only on `main`): build the image again and push it to `ghcr.io` with two tags, `latest` and the commit SHA.

Each job needs the previous one, so an image is only published when tests, SAST, deployment and DAST have all passed.

## 5. Observability

- **Metrics:** `/metrics` exposes `http_requests_total` (labels: method, path, status) and `http_request_duration_seconds` (response time histogram). Prometheus scrapes it every 5 seconds. The Grafana dashboard has four panels: requests per second, average response time, responses by status code and total requests. See `docs/evidence/grafana-dashboard.png`.
- **Logs:** each request writes one JSON line with time, level, message, `request_id`, `trace_id`, method, path, status and duration. Client errors (4xx) are logged as WARNING and unhandled exceptions as ERROR. Samples are in `docs/evidence/sample-logs.txt`.
- **Tracing:** OpenTelemetry creates a span for every request and sends it to Jaeger over OTLP. The `trace_id` printed in the logs is the same id shown in Jaeger, so one log line leads to its trace. See `docs/evidence/jaeger-traces.png`.

## 6. Security

- **SAST (Bandit):** 0 issues found in the 96 lines of code (`docs/evidence/sast-bandit.txt`).
- **DAST (OWASP ZAP API scan):** 117 checks passed, 0 failed, 4 warnings (`docs/evidence/dast-zap.html`). The warnings are optional browser headers (Content-Security-Policy, Permissions-Policy, Cross-Origin-Embedder-Policy) and a missing content type on the empty DELETE response. They matter more for web pages than for a JSON API.
- **Hardening:** the container runs as a non-root user, input is validated and bad input returns 400, error messages hide internal details, security headers are added to every response, and Kubernetes sets CPU and memory limits and blocks privilege escalation.
- **Known limit:** the API has no authentication. A real service would need it.

## 7. Kubernetes

The manifests in `k8s/` define a Deployment and a ClusterIP Service. The Deployment has a readiness probe and a liveness probe on `/health`, resource requests and limits, and a non-root security context. The service is reached locally with `kubectl port-forward`.

It uses **one replica** because tasks live in memory: two replicas would each hold different data. To scale, the data would move to a database such as PostgreSQL.

## 8. Lessons learned

- Metric labels must use the route pattern (`/tasks/<int:task_id>`) and not the real URL, otherwise every task id creates a new time series.
- In-memory state forces one worker and one replica. Good for a demo, but it is the first thing to replace in production.
- Putting `trace_id` in every log line is cheap and makes logs and traces work together.
- A scan only helps if it runs on every change. Running Bandit and ZAP in the pipeline means a regression is caught before merge.
- Stacked pull requests keep each change small and reviewable, but they must be merged in order.
- Local tooling breaks in ordinary ways: port 3000 was already used on my machine, so Grafana runs on 3001, and Docker Desktop once refused to start because of stale socket files left in `AppData`.

## 9. Possible improvements

Add authentication, store tasks in a database so the service can scale, add alert rules in Prometheus, and deploy to a managed cloud cluster for the cloud bonus.
