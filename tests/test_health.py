from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def test_health_returns_200():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_root_returns_service_information():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["service"] == "CloudForge Control Plane API"
