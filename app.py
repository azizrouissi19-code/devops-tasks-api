"""A small Tasks REST API with metrics, structured logs and tracing."""
import json
import logging
import os
import time
import uuid

from flask import Flask, Response, g, jsonify, request
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

app = Flask(__name__)
tasks = {}  # in-memory "database": {id: task}
next_id = 1

# ---------- Tracing ----------
provider = TracerProvider(resource=Resource.create({"service.name": "tasks-api"}))
if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):  # send traces to Jaeger if configured
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
trace.set_tracer_provider(provider)
FlaskInstrumentor().instrument_app(app)

# ---------- Metrics ----------
REQUESTS = Counter("http_requests_total", "Total requests", ["method", "path", "status"])
LATENCY = Histogram("http_request_duration_seconds", "Response time", ["path"])

# ---------- Logs (one JSON object per line) ----------
logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("tasks-api")


def log_json(level, message, **fields):
    context = trace.get_current_span().get_span_context()
    entry = {
        "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "level": logging.getLevelName(level),
        "message": message,
        "request_id": g.get("request_id"),
        "trace_id": format(context.trace_id, "032x"),
    }
    log.log(level, json.dumps({**entry, **fields}))


@app.before_request
def start_timer():
    g.start = time.perf_counter()
    g.request_id = str(uuid.uuid4())


@app.after_request
def record_request(response):
    duration = time.perf_counter() - g.start
    path = request.url_rule.rule if request.url_rule else "unknown"
    REQUESTS.labels(request.method, path, response.status_code).inc()
    LATENCY.labels(path).observe(duration)
    log_json(logging.INFO if response.status_code < 400 else logging.WARNING, "request",
             method=request.method, path=request.path, status=response.status_code,
             duration_ms=round(duration * 1000, 2))
    response.headers["X-Request-ID"] = g.request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"
    response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    return response


@app.errorhandler(Exception)
def handle_error(error):
    code = getattr(error, "code", 500)
    if code == 500:
        log_json(logging.ERROR, "unhandled error", error=repr(error))
    return jsonify(error=getattr(error, "name", "Internal Server Error")), code


# ---------- Routes ----------
@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), content_type=CONTENT_TYPE_LATEST)


@app.get("/tasks")
def list_tasks():
    return jsonify(list(tasks.values()))


@app.post("/tasks")
def create_task():
    global next_id
    data = request.get_json(silent=True)
    title = data.get("title") if isinstance(data, dict) else None
    if not isinstance(title, str) or not title.strip():
        return jsonify(error="title is required"), 400
    task = {"id": next_id, "title": title.strip(), "done": False}
    tasks[next_id] = task
    next_id += 1
    return jsonify(task), 201


@app.get("/tasks/<int:task_id>")
def get_task(task_id):
    if task_id not in tasks:
        return jsonify(error="task not found"), 404
    return jsonify(tasks[task_id])


@app.put("/tasks/<int:task_id>")
def complete_task(task_id):
    if task_id not in tasks:
        return jsonify(error="task not found"), 404
    tasks[task_id]["done"] = True
    return jsonify(tasks[task_id])


@app.delete("/tasks/<int:task_id>")
def delete_task(task_id):
    if tasks.pop(task_id, None) is None:
        return jsonify(error="task not found"), 404
    return "", 204
