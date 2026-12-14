from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def test_compute_calculates_sum_of_squares():
    response = client.get("/compute?n=10")

    assert response.status_code == 200
    assert response.json()["result"] == 385


def test_compute_rejects_excessive_input():
    response = client.get("/compute?n=999999999")

    assert response.status_code == 422


def test_compute_rejects_zero():
    response = client.get("/compute?n=0")

    assert response.status_code == 422