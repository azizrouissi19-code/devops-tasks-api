# Small official Python image
FROM python:3.13-slim

WORKDIR /app

# Install libraries first so Docker can cache this step
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

# Security: do not run as root
USER 1000

EXPOSE 8000

# 1 worker because tasks and metrics are kept in memory
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "1", "--threads", "4", "app:app"]
