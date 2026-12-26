import pytest
from fastapi.testclient import TestClient
from job_service.app import create_app


def test_service_boundary():
    client = TestClient(create_app(api_key="test-internal-key"))
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/v1/health").status_code == 401
    assert client.get("/v1/health", headers={"Authorization": "Bearer wrong"}).status_code == 401
    response = client.get("/v1/health", headers={"Authorization": "Bearer test-internal-key"})
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "api_version": "v1"}
    assert (
        client.get("/v2/health", headers={"Authorization": "Bearer test-internal-key"}).status_code
        == 404
    )
    preflight = client.options(
        "/v1/health",
        headers={"Origin": "https://outside.example", "Access-Control-Request-Method": "GET"},
    )
    assert preflight.status_code == 401
    assert "access-control-allow-origin" not in preflight.headers


def test_service_rejects_duplicate_credentials():
    client = TestClient(create_app(api_key="test-internal-key"))
    response = client.get(
        "/v1/health",
        headers=[
            ("Authorization", "Bearer test-internal-key"),
            ("Authorization", "Bearer wrong"),
        ],
    )
    assert response.status_code == 401


def test_service_requires_explicit_configuration(monkeypatch):
    monkeypatch.delenv("JOB_SERVICE_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="JOB_SERVICE_API_KEY"):
        create_app()
