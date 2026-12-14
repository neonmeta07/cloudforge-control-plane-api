# CloudForge Control Plane API

A lightweight, stateless FastAPI backend for source-code analysis, API route extraction, and deployment configuration planning.

## Features

- Lightweight health-check endpoint independent of external services.
- Python source-code analysis using Python's built-in AST parser.
- JavaScript source-code analysis using Tree-sitter.
- FastAPI and Express framework detection.
- HTTP route extraction.
- Bounded CPU computation endpoint.
- JSON payload validation and SHA-256 fingerprinting.
- Request body size protection (1 MB limit).
- Deployment configuration validation and plan generation.
- Automated API tests using pytest.

## Technology Stack

- Python 3.11+
- FastAPI
- Uvicorn
- Pydantic
- Tree-sitter
- Pytest
- HTTPX

## Project Structure

```text
cloudforge-control-plane/
â”œâ”€â”€ app.py
â”œâ”€â”€ requirements.txt
â”œâ”€â”€ .env.example
â”œâ”€â”€ .gitignore
â”œâ”€â”€ README.md
â”œâ”€â”€ cloudforge/
â”‚   â”œâ”€â”€ __init__.py
â”‚   â”œâ”€â”€ config.py
â”‚   â”œâ”€â”€ analyzers/
â”‚   â”‚   â”œâ”€â”€ __init__.py
â”‚   â”‚   â”œâ”€â”€ python_analyzer.py
â”‚   â”‚   â””â”€â”€ javascript_analyzer.py
â”‚   â”œâ”€â”€ models/
â”‚   â”‚   â”œâ”€â”€ __init__.py
â”‚   â”‚   â””â”€â”€ schemas.py
â”‚   â””â”€â”€ services/
â”‚       â”œâ”€â”€ __init__.py
â”‚       â”œâ”€â”€ analysis_service.py
â”‚       â””â”€â”€ deployment_service.py
â””â”€â”€ tests/
    â”œâ”€â”€ __init__.py
    â”œâ”€â”€ test_analysis.py
    â”œâ”€â”€ test_compute.py
    â”œâ”€â”€ test_health.py
    â”œâ”€â”€ test_payload.py
    â””â”€â”€ test_deployment.py
```

## Prerequisites

- Python 3.11 or later
- Git
- PowerShell on Windows, or a terminal on Linux/macOS

## Installation and Setup

### 1. Clone the repository

```powershell
git clone https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
cd cloudforge-control-plane
```

Replace the repository URL with the actual GitHub repository URL after publication.

### 2. Create a virtual environment

```powershell
python -m venv .venv
```

### 3. Activate the virtual environment

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks script execution, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Then activate the environment again.

Linux/macOS:

```bash
source .venv/bin/activate
```

### 4. Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 5. Configure the environment

The `.env.example` file documents the supported port configuration.

Windows PowerShell:

```powershell
$env:PORT=8000
```

Linux/macOS:

```bash
export PORT=8000
```

The default port is 8000 when `PORT` is not specified.

## Running the Application

From the project root, with the virtual environment activated:

### Windows PowerShell

```powershell
$env:PORT=8000

Write-Host ""
Write-Host "CloudForge Control Plane API is starting..."
Write-Host "Local API:  http://127.0.0.1:8000/"
Write-Host "Swagger:    http://127.0.0.1:8000/docs"
Write-Host "Health:     http://127.0.0.1:8000/health"
Write-Host ""

uvicorn app:app --host 0.0.0.0 --port $env:PORT
```

### Linux/macOS

```bash
export PORT=8000
uvicorn app:app --host 0.0.0.0 --port "$PORT"
```

The application listens on `0.0.0.0` for deployment compatibility.

### Local URLs

Once the server is running:

- API root: http://127.0.0.1:8000/
- Interactive Swagger documentation: http://127.0.0.1:8000/docs
- Alternative API documentation: http://127.0.0.1:8000/redoc
- Health check: http://127.0.0.1:8000/health

Stop the server with `Ctrl + C`.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | API information |
| GET | `/health` | Lightweight health check |
| GET | `/compute` | Bounded sum-of-squares computation |
| POST | `/payload` | Validate and fingerprint JSON payload |
| POST | `/analyze/python` | Analyze Python source code |
| POST | `/analyze/javascript` | Analyze JavaScript source code |
| POST | `/deployments/plan` | Generate a deployment configuration plan |

### 1. Health Check

```http
GET /health
```

Example response:

```json
{
  "status": "healthy",
  "service": "CloudForge Control Plane API",
  "version": "1.0.0"
}
```

This endpoint does not require a database or external service.

### 2. Compute

```http
GET /compute?n=20000
```

Calculates the sum of squares up to the specified value.

The accepted range is 1â€“100000.

### 3. Payload Processing

```http
POST /payload
Content-Type: application/json
```

Example request:

```json
{
  "project": "CloudForge",
  "environment": "development"
}
```

The endpoint validates and processes the JSON object, calculates its SHA-256 fingerprint, and returns metadata.

Payloads are not stored. Request bodies are limited to 1 MB.

### 4. Python Analysis

```http
POST /analyze/python
Content-Type: application/json
```

Example request:

```json
{
  "source": "from fastapi import FastAPI\napp = FastAPI()\n@app.get('/health')\ndef health(): return {'status': 'ok'}"
}
```

Uses Python AST parsing to inspect source code without executing it.

### 5. JavaScript Analysis

```http
POST /analyze/javascript
Content-Type: application/json
```

Example request:

```json
{
  "source": "const express = require('express'); const app = express(); app.get('/health', (req, res) => res.json({status: 'ok'}));"
}
```

Uses Tree-sitter to inspect JavaScript source code without executing it.

### 6. Deployment Plan

```http
POST /deployments/plan
Content-Type: application/json
```

Example request:

```json
{
  "service_name": "sample-api",
  "framework": "fastapi",
  "port": 8000,
  "start_command": "uvicorn app:app --host 0.0.0.0 --port 8000",
  "cpu_millicores": 250,
  "memory_mb": 512,
  "environment_variables": ["PORT", "APP_ENV"]
}
```

Returns a validated deployment configuration plan. It does not create actual cloud resources.

## Running Tests

Run the complete test suite from the project root:

```powershell
python -m pytest -v
```

The tests cover:

- Health and root endpoints
- Compute endpoint limits and calculations
- Payload processing
- Python and JavaScript analysis
- Framework and route detection
- Deployment plan validation

## Deployment Compatibility

The application is designed as a stateless HTTP backend.

- Exposes a root-level `app.py` with `app = FastAPI()`.
- Uses the `PORT` environment variable, defaulting to 8000.
- Binds to `0.0.0.0`.
- Provides a lightweight `/health` endpoint.
- Does not require a database to start.
- Does not persist uploaded payloads.
- Does not execute submitted source code.
- Does not require a custom Docker Compose stack.

## Security and Scope

- Source code is analyzed statically, not executed.
- Request bodies are limited to 1 MB.
- Source-code inputs are length-limited.
- Compute workloads are bounded.
- Deployment settings are validated before generating a plan.
- Environment variable names are validated; their secret values are not included in deployment plans.
- No cloud infrastructure is provisioned by this API.

## Troubleshooting

**Port already in use**

Choose another port:

```powershell
$env:PORT=8001
uvicorn app:app --host 0.0.0.0 --port $env:PORT
```

**Virtual environment activation fails**

Run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Then activate `.venv` again.

**Module not found**

Make sure the virtual environment is activated and install dependencies:

```powershell
pip install -r requirements.txt
```

**Tests fail**

Run:

```powershell
python -m pytest -v
```

Check the error output and verify that all dependencies are installed.

---

**CloudForge Control Plane API**
A stateless backend for source analysis and deployment configuration planning.
