# DevOps Project — Final Report

**Name:** ____________  **Date:** ____________

## 1. Goal
A small Tasks REST API taken through the whole DevOps cycle: code, test, scan, containerize, deploy and observe. The service is kept small (one file, under 150 lines) so the effort goes into the pipeline and operations.

## 2. Architecture
```
Developer -> GitHub (issue, branch, pull request) -> GitHub Actions
   test + SAST -> build image -> deploy to kind -> smoke test + DAST -> push to GHCR

Client -> Tasks API (Flask + Gunicorn) --metrics--> Prometheus --> Grafana
                     |--traces--> Jaeger
                     |--JSON logs--> standard output
```

## 3. Tools and why
| Need | Tool | Reason |
|---|---|---|
| API | Python, Flask, Gunicorn | short and readable code |
| Tests | pytest | simple |
| CI/CD | GitHub Actions | built into GitHub |
| Container | Docker, Docker Compose | same environment everywhere |
| Orchestration | Kubernetes (kind) | runs a cluster locally and in CI |
| Metrics, dashboard | Prometheus, Grafana | common standard |
| Tracing | OpenTelemetry, Jaeger | open standard with a visual view |
| Security | Bandit, OWASP ZAP | free SAST and DAST tools |

## 4. Observability
- **Metrics:** `/metrics` exposes `http_requests_total` (by method, path, status) and `http_request_duration_seconds` (response time). The Grafana dashboard shows request rate, average response time, status codes and total requests.
- **Logs:** one JSON object per request with time, level, method, path, status, duration, `request_id` and `trace_id`. Errors 4xx are WARNING; unhandled errors are ERROR.
- **Tracing:** OpenTelemetry creates a span for each request and sends it to Jaeger. The `trace_id` in a log line finds the same request in Jaeger.

## 5. Security
- **SAST (Bandit):** 0 issues.
- **DAST (OWASP ZAP API scan):** 117 checks passed, 0 failures, 4 warnings. The warnings are optional browser headers (Content-Security-Policy, Permissions-Policy, Cross-Origin-Embedder-Policy) and a content type on the empty delete response. They matter for web pages more than for a JSON API.
- **Hardening:** container runs as a non-root user, input is validated, error messages hide internal details, resource limits are set in Kubernetes.
- **Limit:** the API has no authentication. A real service would need it.

## 6. Kubernetes
A Deployment (readiness and liveness probes on `/health`, CPU and memory limits, non-root) and a ClusterIP Service, accessed with `kubectl port-forward`. It uses one replica because tasks are stored in memory; two copies would hold different data. A database would be needed to scale.

## 7. Lessons learned
- Metric labels must use the route (`/tasks/<int:task_id>`), not the real URL, or every id creates a new series.
- In-memory state forces one Gunicorn worker and one replica.
- Port conflicts are common: port 3000 was already used on my machine, so Grafana runs on 3001.
- Running the security scan in the pipeline checks every change automatically.
- _(Add one or two lessons of your own here.)_
