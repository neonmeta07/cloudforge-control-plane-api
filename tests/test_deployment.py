import pytest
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

def test_deployment_rejects_unsupported_framework():
    response = client.post(
        "/deployments/plan",
        json={
            "service_name": "cloudforge-api",
            "framework": "Django",
            "start_command": "python manage.py runserver",
        },
    )

    assert response.status_code == 422

def test_deployment_accepts_express():
    response = client.post(
        "/deployments/plan",
        json={
            "service_name": "cloudforge-node-api",
            "framework": "Express",
            "start_command": "node index.js",
            "port": 3000,
        },
    )

    assert response.status_code == 200
    assert response.json()["valid"] is True
    assert response.json()["framework"] == "Express"
    assert response.json()["deployment"]["port"] == 3000

def test_deployment_plan_includes_ecs_fargate_defaults():
    response = client.post(
        "/deployments/plan",
        json={
            "service_name": "cloudforge-api",
            "framework": "FastAPI",
            "start_command": "uvicorn app:app --host 0.0.0.0",
        },
    )

    assert response.status_code == 200

    plan = response.json()

    assert plan["infrastructure"]["platform"] == "AWS ECS Fargate"
    assert plan["infrastructure"]["cpu_units"] == 256
    assert plan["infrastructure"]["memory_mb"] == 512
    assert plan["infrastructure"]["desired_count"] == 1

@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("cpu_millicores", 99),
        ("cpu_millicores", 4001),
        ("memory_mb", 63),
        ("memory_mb", 8193),
    ],
)
def test_deployment_rejects_out_of_range_resources(field, value):
    response = client.post(
        "/deployments/plan",
        json={
            "service_name": "cloudforge-api",
            "framework": "FastAPI",
            "start_command": "uvicorn app:app",
            field: value,
        },
    )

    assert response.status_code == 422