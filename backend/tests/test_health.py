from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "nurturecare"}


def test_openapi_exposes_health_routes() -> None:
    response = client.get("/openapi.json")
    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/api/v1/health" in paths
    assert "/api/v1/health/ready" in paths


def test_readiness_failure_is_503_without_secret_logging(caplog) -> None:
    from app.db.session import get_db
    class Unavailable:
        def execute(self, statement):
            raise RuntimeError("sensitive-connection-details")
    app.dependency_overrides[get_db] = lambda: Unavailable()
    try:
        response = client.get("/api/v1/health/ready")
        assert response.status_code == 503
        assert response.json() == {"status": "not_ready", "database": "unavailable"}
        assert "sensitive-connection-details" not in caplog.text
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_frontend_cors_preflight() -> None:
    response = client.options("/api/v1/health", headers={
        "Origin": "http://127.0.0.1:8443",
        "Access-Control-Request-Method": "GET",
        "Access-Control-Request-Headers": "content-type",
    })
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:8443"
