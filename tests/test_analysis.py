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


def test_python_analyzer_supports_aliased_fastapi_import():
    source = """
from fastapi import FastAPI as API

app = API()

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


def test_python_analyzer_detects_multiple_http_methods():
    source = """
from fastapi import FastAPI

app = FastAPI()

@app.get("/users")
def get_users():
    return []

@app.post("/users")
def create_user():
    return {"created": True}
"""

    response = client.post(
        "/analyze/python",
        json={"source": source}
    )

    assert response.status_code == 200
    assert len(response.json()["routes"]) == 2
    assert {route["method"] for route in response.json()["routes"]} == {
        "GET", "POST"
    }


def test_python_analyzer_detects_api_route_decorator():
    source = """
from fastapi import FastAPI

app = FastAPI()

@app.api_route("/items", methods=["GET", "POST"])
def items():
    return []
"""

    response = client.post(
        "/analyze/python",
        json={"source": source}
    )

    assert response.status_code == 200
    assert any(
        route["path"] == "/items"
        for route in response.json()["routes"]
    )


def test_python_analyzer_detects_add_api_route():
    source = """
from fastapi import FastAPI

app = FastAPI()

def get_items():
    return []

app.add_api_route("/items", get_items, methods=["GET"])
"""

    response = client.post(
        "/analyze/python",
        json={"source": source}
    )

    assert response.status_code == 200
    assert any(
        route["path"] == "/items"
        for route in response.json()["routes"]
    )


def test_python_analyzer_detects_included_router_prefix():
    source = """
from fastapi import FastAPI, APIRouter

app = FastAPI()
router = APIRouter()

@router.get("/users")
def get_users():
    return []

app.include_router(router, prefix="/api")
"""

    response = client.post(
        "/analyze/python",
        json={"source": source}
    )

    assert response.status_code == 200
    assert any(
        route["path"] == "/api/users"
        for route in response.json()["routes"]
    )

def test_javascript_analyzer_supports_aliased_commonjs_import():
    source = """
const expressLib = require("express");
const app = expressLib();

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


def test_javascript_analyzer_supports_named_router_import():
    source = """
import express, { Router } from "express";

const app = express();
const router = Router();

router.get("/users", (req, res) => {
    res.send("Users");
});
"""

    response = client.post(
        "/analyze/javascript",
        json={"source": source}
    )

    assert response.status_code == 200
    assert response.json()["express_detected"] is True
    assert len(response.json()["router_instances"]) == 1
    assert any(
        route["path"] == "/users"
        for route in response.json()["routes"]
    )


def test_javascript_analyzer_resolves_router_mount_prefix():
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
    assert any(
        route["path"] == "/api/users"
        for route in response.json()["routes"]
    )


def test_javascript_analyzer_detects_chained_route_methods():
    source = """
const express = require("express");
const app = express();

app.route("/users")
    .get((req, res) => res.send("Users"))
    .post((req, res) => res.send("Created"));
"""

    response = client.post(
        "/analyze/javascript",
        json={"source": source}
    )

    assert response.status_code == 200
    assert {"GET", "POST"}.issubset({
        route["method"] for route in response.json()["routes"]
    })


def test_javascript_analyzer_reports_syntax_errors():
    response = client.post(
        "/analyze/javascript",
        json={"source": "function broken( {"}
    )

    assert response.status_code == 200
    assert response.json()["valid_syntax"] is False
    assert len(response.json()["syntax_errors"]) > 0

def test_python_router_without_app_is_not_deployment_ready():
    source = """
from fastapi import APIRouter

router = APIRouter()

@router.get("/users")
def get_users():
    return []
"""

    response = client.post(
        "/analyze/python",
        json={"source": source},
    )

    assert response.status_code == 200

    result = response.json()

    assert result["fastapi_detected"] is True
    assert result["deployment_ready"] is False
    assert any(
        "No FastAPI application instance" in issue
        for issue in result["issues"]
    )
def test_javascript_unmounted_router_is_not_deployment_ready():
    source = """
const express = require("express");
const app = express();
const router = express.Router();

router.get("/users", (req, res) => res.send([]));
"""

    response = client.post(
        "/analyze/javascript",
        json={"source": source},
    )

    assert response.status_code == 200

    result = response.json()

    assert result["express_detected"] is True
    assert result["deployment_ready"] is False