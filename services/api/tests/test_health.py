"""GET /health returns 200 and {"status": "ok"} (AC-0.1)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from cotraining.http import app


def test_health_returns_ok() -> None:
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_openapi_lists_health_with_its_model() -> None:
    schema = app.openapi()
    operation = schema["paths"]["/health"]["get"]
    assert operation["operationId"] == "getHealth"
    ref = operation["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]
    assert ref == "#/components/schemas/HealthResponse"
