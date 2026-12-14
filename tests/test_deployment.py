
from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def test_deployment_plan_is_generated():
    response = client.post(
        "/deployments/plan",
        json={
            "service_name": "cloudforge-api",
            "framework": "FastAPI",
            "port": 8000,
            "start_command": "uvicorn app:app --host 0.0.0.0",
            "cpu_millicores": 250,
            "memory_mb": 512,
            "environment_variables": ["PORT", "DATABASE_URL"],
        },
    )

    assert response.status_code == 200
    assert response.json()["valid"] is True
    assert response.json()["deployment"]["host"] == "0.0.0.0"


def test_deployment_rejects_whitespace_service_name():
    response = client.post(
        "/deployments/plan",
        json={
            "service_name": "   ",
            "framework": "FastAPI",
            "start_command": "uvicorn app:app",
        },
    )

    assert response.status_code == 422


def test_deployment_rejects_whitespace_start_command():
    response = client.post(
        "/deployments/plan",
        json={
            "service_name": "cloudforge-api",
            "framework": "FastAPI",
            "start_command": "   ",
        },
    )

    assert response.status_code == 422


def test_deployment_rejects_duplicate_environment_variables():
    response = client.post(
        "/deployments/plan",
        json={
            "service_name": "cloudforge-api",
            "framework": "FastAPI",
            "start_command": "uvicorn app:app",
            "environment_variables": ["PORT", "PORT"],
        },
    )

    assert response.status_code == 422


def test_deployment_rejects_invalid_port():
    response = client.post(
        "/deployments/plan",
        json={
            "service_name": "cloudforge-api",
            "framework": "FastAPI",
            "start_command": "uvicorn app:app",
            "port": 80,
        },
    )

    assert response.status_code == 422
