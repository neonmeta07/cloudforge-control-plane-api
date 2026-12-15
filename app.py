
import hashlib
import json
import time

import uvicorn
from fastapi import FastAPI, HTTPException, Query

from cloudforge.config import (
    MAX_COMPUTE_N,
    MAX_PAYLOAD_BYTES,
    PORT,
    SERVICE_NAME,
    VERSION,
)
from cloudforge.models.schemas import (
    CodeAnalysisRequest,
    DeploymentPlanRequest,
    PayloadRequest,
)
from cloudforge.services.analysis_service import (
    AnalysisError,
    analyze_source,
)
from cloudforge.services.deployment_service import create_deployment_plan


class RequestSizeLimitMiddleware:
    """Reject HTTP request bodies larger than the configured limit."""

    def __init__(self, app, max_bytes: int):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))
        content_length = headers.get(b"content-length")

        # Reject oversized requests before reading their body.
        if content_length:
            try:
                declared_size = int(content_length)
            except ValueError:
                declared_size = None

            if declared_size is not None and declared_size > self.max_bytes:
                await self.send_too_large(send)
                return

        received_bytes = 0
        response_started = False

        async def limited_receive():
            nonlocal received_bytes

            message = await receive()

            if message["type"] == "http.request":
                received_bytes += len(message.get("body", b""))

                if received_bytes > self.max_bytes:
                    raise ValueError("Request body exceeds the size limit.")

            return message

        async def tracked_send(message):
            nonlocal response_started

            if message["type"] == "http.response.start":
                response_started = True

            await send(message)

        try:
            await self.app(scope, limited_receive, tracked_send)
        except ValueError as exc:
            if (
                str(exc) == "Request body exceeds the size limit."
                and not response_started
            ):
                await self.send_too_large(send)
                return

            raise

    async def send_too_large(self, send):
        body = json.dumps({
            "detail": f"Request body exceeds the {self.max_bytes}-byte limit."
        }).encode("utf-8")

        await send({
            "type": "http.response.start",
            "status": 413,
            "headers": [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(body)).encode("ascii")),
            ],
        })

        await send({
            "type": "http.response.body",
            "body": body,
        })


app = FastAPI(
    title=SERVICE_NAME,
    description=(
        "A stateless control-plane API for source-code analysis "
        "and deployment configuration planning."
    ),
    version=VERSION,
)

app.add_middleware(
    RequestSizeLimitMiddleware,
    max_bytes=MAX_PAYLOAD_BYTES + 1024,
    )


@app.get("/", tags=["General"])
async def root():
    return {
        "service": SERVICE_NAME,
        "version": VERSION,
        "status": "operational",
        "documentation": "/docs",
        "health": "/health",
    }


@app.get("/health", tags=["Health"])
async def health():
    return {
        "status": "healthy",
        "service": SERVICE_NAME,
        "version": VERSION,
    }


@app.get("/compute", tags=["Utilities"])
def compute(n: int = Query(default=20_000, ge=1, le=MAX_COMPUTE_N)):
    """Run a bounded iterative SHA-256 workload for CPU testing."""

    start_time = time.perf_counter()

    digest = b"CloudForge CPU workload"

    for _ in range(n):
        digest = hashlib.sha256(digest).digest()

    elapsed_ms = (time.perf_counter() - start_time) * 1000

    return {
        "n": n,
        "operation": "iterative_sha256",
        "result": digest.hex(),
        "computation_time_ms": round(elapsed_ms, 4),
    }


@app.post("/payload", tags=["Payload"])
async def process_payload(request: PayloadRequest):
    """Validate and process a JSON payload without storing it."""

    serialized = json.dumps(
        request.payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")

    payload_size = len(serialized)

    if payload_size > MAX_PAYLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Payload exceeds the {MAX_PAYLOAD_BYTES}-byte limit.",
        )

    return {
        "status": "processed",
        "payload_size_bytes": payload_size,
        "sha256": hashlib.sha256(serialized).hexdigest(),
        "top_level_keys": sorted(request.payload.keys()),
        "top_level_item_count": len(request.payload),
        "stored": False,
    }


@app.post("/analyze/python", tags=["Code Analysis"])
async def analyze_python_endpoint(request: CodeAnalysisRequest):
    try:
        return analyze_source("python", request.source)
    except AnalysisError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/analyze/javascript", tags=["Code Analysis"])
async def analyze_javascript_endpoint(request: CodeAnalysisRequest):
    try:
        return analyze_source("javascript", request.source)
    except AnalysisError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/deployments/plan", tags=["Deployment"])
async def deployment_plan(request: DeploymentPlanRequest):
    return create_deployment_plan(request)


if __name__ == "__main__":
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=PORT,
        reload=False,
    )
