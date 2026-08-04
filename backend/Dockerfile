# syntax=docker/dockerfile:1
FROM python:3.12-slim AS base

WORKDIR /srv

# Install backend dependencies first for better layer caching.
COPY backend/requirements.txt /srv/backend/requirements.txt
RUN pip install --no-cache-dir -r /srv/backend/requirements.txt

# Install the opspilot compiler package (shared with the CLI) in editable
# mode so backend and CLI always run the exact same compiler code.
COPY pyproject.toml /srv/pyproject.toml
COPY opspilot /srv/opspilot
RUN pip install --no-cache-dir -e /srv

# Copy the backend application code.
COPY backend/app /srv/backend/app

WORKDIR /srv/backend
ENV PYTHONUNBUFFERED=1
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=3)" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
