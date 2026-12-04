from fastapi import FastAPI, Request, Response, HTTPException
from prometheus_client import (
    Counter,
    Histogram,
    generate_latest,
    CONTENT_TYPE_LATEST,
)
import time
import random
import os

app = FastAPI(title="Groundstation API")
# Fault injection is disabled by default.
FAULT_INJECTION_ENABLED = (
    os.getenv("ENABLE_FAULT_INJECTION", "false").lower()
    == "true"
)

# Prometheus metrics
REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)

REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "Request latency",
    ["endpoint"],
    buckets=(
        0.005, 0.01, 0.025, 0.05,
        0.075, 0.1, 0.25, 0.5,
        0.75, 1.0, 2.5, 5.0, 7.5, 10.0,
    ),
)

EXCLUDED_ENDPOINTS = {
    "/healthz",
    "/livez",
    "/metrics",
    "/load/cpu",
}


@app.middleware("http")
async def record_request_metrics(request: Request, call_next):
    start = time.perf_counter()
    status_code = 500

    try:
        response = await call_next(request)
        status_code = response.status_code
        return response

    finally:
        route = request.scope.get("route")
        endpoint = getattr(route, "path", "unmatched")

        if endpoint not in EXCLUDED_ENDPOINTS:
            duration = time.perf_counter() - start

            REQUEST_COUNT.labels(
                method=request.method,
                endpoint=endpoint,
                status=str(status_code),
            ).inc()

            REQUEST_LATENCY.labels(
                endpoint=endpoint,
            ).observe(duration)


@app.get("/healthz")
def health():
    return {"status": "ok"}


@app.get("/livez")
def live():
    return {"status": "alive"}


@app.get("/metrics")
def metrics():
    return Response(
        generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )


@app.get("/telemetry")
def telemetry(request: Request):
    start = time.perf_counter()

    # Controlled fault injection for local testing.
    if FAULT_INJECTION_ENABLED:
        fault = request.headers.get("X-Lab-Fault", "")

        if fault == "availability":
            raise HTTPException(
                status_code=503,
                detail="Controlled availability failure",
            )


        if fault == "latency":
            time.sleep(1.5)

    # Normal simulated telemetry processing.
    simulated_latency = random.uniform(0.05, 0.6)
    time.sleep(simulated_latency)

    latency = time.perf_counter() - start

    return {
        "latency": latency,
        "message": "Telemetry packet received",
    }

@app.get("/load/cpu")
def cpu_load(seconds: float = 1.0):
    """Generate bounded CPU pressure for reliability testing."""
    seconds = max(0.1, min(seconds, 10.0))
    start = time.perf_counter()
    iterations = 0

    while time.perf_counter() - start < seconds:
        _ = sum(i * i for i in range(10_000))
        iterations += 1

    duration = time.perf_counter() - start

    return {
        "status": "completed",
        "duration_seconds": duration,
        "iterations": iterations,
    }
