from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def test_python_fastapi_analysis():
    source = """
from fastapi import FastAPI
app = FastAPI()

@app.get("/")
def home():
    return {"status": "ok"}
"""

    response = client.post(
        "/analyze/python",
        json={"source": source}
    )

    assert response.status_code == 200
    assert response.json()["fastapi_detected"] is True
    assert response.json()["deployment_ready"] is True
    assert response.json()["routes"][0]["path"] == "/"


def test_javascript_express_analysis():
    source = """
const express = require("express");
const app = express();

app.get("/", (req, res) => {
    res.send("OK");
});
"""

    response = client.post(
        "/analyze/javascript",
        json={"source": source}
    )

    assert response.status_code == 200
    assert response.json()["express_detected"] is True
    assert response.json()["deployment_ready"] is True


def test_python_syntax_error_is_reported():
    response = client.post(
        "/analyze/python",
        json={"source": "def broken("}
    )

    assert response.status_code == 200
    assert response.json()["valid_syntax"] is False


def test_python_analyzer_supports_qualified_fastapi_import():
    source = """
import fastapi

app = fastapi.FastAPI()

@app.get("/")
def home():
    return {"status": "ok"}
"""

    response = client.post(
        "/analyze/python",
        json={"source": source}
    )

    assert response.status_code == 200
    assert response.json()["fastapi_detected"] is True
    assert response.json()["deployment_ready"] is True


def test_python_analyzer_detects_api_router():
    source = """
from fastapi import FastAPI, APIRouter

app = FastAPI()
router = APIRouter()

@router.get("/users")
def get_users():
    return []
"""

    response = client.post(
        "/analyze/python",
        json={"source": source}
    )

    assert response.status_code == 200
    assert response.json()["fastapi_detected"] is True
    assert response.json()["router_instances"][0]["name"] == "router"
    assert any(
        route["path"] == "/users"
        for route in response.json()["routes"]
    )


def test_python_analyzer_ignores_unrelated_get_methods():
    source = """
from fastapi import FastAPI

app = FastAPI()

class Example:
    def get(self, path):
        pass

example = Example()
example.get("/")
"""

    response = client.post(
        "/analyze/python",
        json={"source": source}
    )

    assert response.status_code == 200
    assert response.json()["routes"] == []
    assert response.json()["deployment_ready"] is False


def test_javascript_analyzer_supports_es_module_import():
    source = """
import express from "express";

const app = express();

app.get("/", (req, res) => {
    res.send("OK");
});
"""

    response = client.post(
        "/analyze/javascript",
        json={"source": source}
    )

    assert response.status_code == 200
    assert response.json()["express_detected"] is True
    assert response.json()["deployment_ready"] is True
    assert response.json()["routes"][0]["path"] == "/"


def test_javascript_analyzer_detects_express_router():
    source = """
const express = require("express");
const app = express();
const router = express.Router();

router.get("/users", (req, res) => {
    res.send("Users");
});

app.use("/api", router);
"""

    response = client.post(
        "/analyze/javascript",
        json={"source": source}
    )

    assert response.status_code == 200
    assert response.json()["express_detected"] is True
    assert response.json()["router_instances"][0]["name"] == "router"
    assert any(
        route["path"] == "/users"
        for route in response.json()["routes"]
    )


def test_javascript_analyzer_rejects_unrelated_package():
    source = """
const express = require("not-express");
const app = express();

app.get("/", (req, res) => {
    res.send("OK");
});
"""

    response = client.post(
        "/analyze/javascript",
        json={"source": source}
    )

    assert response.status_code == 200
    assert response.json()["express_detected"] is False
    assert response.json()["deployment_ready"] is False
