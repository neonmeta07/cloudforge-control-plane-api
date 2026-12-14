from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def test_payload_is_processed():
    response = client.post(
        "/payload",
        json={"payload": {"project": "CloudForge"}}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "processed"
    assert response.json()["stored"] is False
    assert len(response.json()["sha256"]) == 64


def test_payload_requires_object():
    response = client.post(
        "/payload",
        json={"payload": ["invalid", "object"]}
    )

    assert response.status_code == 422