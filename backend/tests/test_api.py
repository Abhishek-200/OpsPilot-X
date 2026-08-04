"""Integration tests for the OpsPilot X FastAPI backend.

Uses FastAPI's TestClient (built on httpx) to exercise the real ASGI app,
routing through the actual compiler and generator code -- no mocking of
the compilation pipeline. AI-route tests only check the "no API key
configured" error path, since they'd otherwise require a live Groq key.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

VALID_SOURCE = """
project "Production"
container api { image "python:3.12" port 8000 replicas 2 }
container redis { image "redis:7" port 6379 }
network backend
volume db-data
service api
deploy api
"""

INVALID_SOURCE = """
container api { port 99999 replicas 0 }
deploy ghost
"""


def test_health_check() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_validate_valid_source() -> None:
    response = client.post("/api/validate", json={"source": VALID_SOURCE})
    assert response.status_code == 200
    body = response.json()
    assert body["valid"] is True
    assert body["diagnostics"] == []


def test_validate_invalid_source_returns_diagnostics() -> None:
    response = client.post("/api/validate", json={"source": INVALID_SOURCE})
    assert response.status_code == 200
    body = response.json()
    assert body["valid"] is False
    assert len(body["diagnostics"]) >= 1
    assert any("port" in d["message"] for d in body["diagnostics"])


def test_compile_returns_resolved_summary() -> None:
    response = client.post("/api/compile", json={"source": VALID_SOURCE})
    assert response.status_code == 200
    body = response.json()
    assert body["valid"] is True
    assert body["project_name"] == "Production"
    names = {c["name"] for c in body["containers"]}
    assert names == {"api", "redis"}
    assert body["services"] == ["api"]
    assert body["deployments"] == ["api"]


def test_compile_invalid_returns_diagnostics_not_500() -> None:
    response = client.post("/api/compile", json={"source": INVALID_SOURCE})
    assert response.status_code == 200
    body = response.json()
    assert body["valid"] is False
    assert body["containers"] == []
    assert len(body["diagnostics"]) >= 1


def test_generate_returns_all_files() -> None:
    response = client.post("/api/generate", json={"source": VALID_SOURCE})
    assert response.status_code == 200
    body = response.json()
    assert body["valid"] is True
    files = body["files"]
    assert "docker-compose.yml" in files
    assert "terraform.tf" in files
    assert "nginx.conf" in files
    assert "k8s/api-deployment.yaml" in files
    assert ".github/workflows/deploy.yml" in files


def test_download_zip_success() -> None:
    response = client.post("/api/download", json={"source": VALID_SOURCE})
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/zip"
    assert len(response.content) > 0


def test_download_zip_invalid_source_returns_422() -> None:
    response = client.post("/api/download", json={"source": INVALID_SOURCE})
    assert response.status_code == 422


def test_empty_source_rejected_by_validation() -> None:
    response = client.post("/api/validate", json={"source": ""})
    assert response.status_code == 422  # pydantic min_length=1


def test_ai_explain_error_without_api_key_returns_503(monkeypatch) -> None:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    response = client.post(
        "/api/ai/explain-error",
        json={"source": INVALID_SOURCE, "error_message": "invalid port"},
    )
    assert response.status_code == 503


def test_ai_generate_dsl_without_api_key_returns_503(monkeypatch) -> None:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    response = client.post(
        "/api/ai/generate-dsl",
        json={"description": "a web server with redis"},
    )
    assert response.status_code == 503
