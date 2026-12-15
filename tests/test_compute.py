import hashlib

from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def test_compute_calculates_sha256_digest():
    response = client.get("/compute?n=10")

    assert response.status_code == 200

    data = response.json()

    expected_digest = b"CloudForge CPU workload"

    for _ in range(10):
        expected_digest = hashlib.sha256(expected_digest).digest()

    assert data["n"] == 10
    assert data["operation"] == "iterative_sha256"
    assert data["result"] == expected_digest.hex()
    assert len(data["result"]) == 64
    assert data["computation_time_ms"] >= 0


def test_compute_rejects_excessive_input():
    response = client.get("/compute?n=999999999")

    assert response.status_code == 422


def test_compute_rejects_zero():
    response = client.get("/compute?n=0")

    assert response.status_code == 422


def test_compute_rejects_negative_input():
    response = client.get("/compute?n=-1")

    assert response.status_code == 422