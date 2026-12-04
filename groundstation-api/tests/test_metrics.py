from fastapi.testclient import TestClient

from app.main import app, REQUEST_COUNT, REQUEST_LATENCY

client = TestClient(app, raise_server_exceptions=False)


def request_count(endpoint, status="200"):
    return REQUEST_COUNT.labels(
        method="GET",
        endpoint=endpoint,
        status=status,
    )._value.get()


def test_telemetry_success():
    before = request_count("/telemetry")

    response = client.get("/telemetry")

    assert response.status_code == 200
    assert response.json()["message"] == "Telemetry packet received"
    assert request_count("/telemetry") == before + 1


def test_unhandled_exception(monkeypatch):
    def simulated_failure(*args, **kwargs):
        raise RuntimeError("Controlled test failure")

    monkeypatch.setattr(
        "app.main.random.uniform",
        simulated_failure,
    )

    before = request_count("/telemetry", "500")

    response = client.get("/telemetry")

    assert response.status_code == 500
    assert request_count("/telemetry", "500") == before + 1


def test_excluded_endpoints():
    before = list(REQUEST_COUNT.collect()[0].samples)

    assert client.get("/healthz").status_code == 200
    assert client.get("/livez").status_code == 200
    assert client.get("/metrics").status_code == 200
    assert client.get("/load/cpu?seconds=0.1").status_code == 200

    after = list(REQUEST_COUNT.collect()[0].samples)

    assert before == after


def test_histogram_bucket():
    client.get("/telemetry")

    samples = REQUEST_LATENCY.collect()[0].samples

    assert any(
        sample.name == "http_request_duration_seconds_bucket"
        and sample.labels.get("endpoint") == "/telemetry"
        and sample.labels.get("le") == "0.75"
        for sample in samples
    )


def test_unknown_endpoint_cardinality():
    before = request_count("unmatched", "404")

    assert client.get("/unknown-one").status_code == 404
    assert client.get("/unknown-two").status_code == 404

    assert request_count("unmatched", "404") == before + 2


def test_health_and_liveness():
    assert client.get("/healthz").json() == {"status": "ok"}
    assert client.get("/livez").json() == {"status": "alive"}


def test_excluded_endpoint_histograms():
    before = list(REQUEST_LATENCY.collect()[0].samples)

    client.get("/healthz")
    client.get("/livez")
    client.get("/metrics")
    client.get("/load/cpu?seconds=0.1")

    after = list(REQUEST_LATENCY.collect()[0].samples)

    assert before == after


def histogram_value(metric_name, **labels):
    for metric in REQUEST_LATENCY.collect():
        for sample in metric.samples:
            if sample.name == metric_name and sample.labels == labels:
                return sample.value

    return 0.0


def test_slow_telemetry_request(monkeypatch):
    monkeypatch.setattr(
        "app.main.random.uniform",
        lambda *args: 0.85,
    )

    client.get("/telemetry")

    before_bucket = histogram_value(
        "http_request_duration_seconds_bucket",
        endpoint="/telemetry",
        le="0.75",
    )

    before_count = histogram_value(
        "http_request_duration_seconds_count",
        endpoint="/telemetry",
    )

    response = client.get("/telemetry")

    assert response.status_code == 200

    assert histogram_value(
        "http_request_duration_seconds_count",
        endpoint="/telemetry",
    ) == before_count + 1

    assert histogram_value(
        "http_request_duration_seconds_bucket",
        endpoint="/telemetry",
        le="0.75",
    ) == before_bucket


def test_method_not_allowed():
    before = sum(
        sample.value
        for sample in REQUEST_COUNT.collect()[0].samples
        if sample.name == "http_requests_total"
        and sample.labels.get("method") == "POST"
        and sample.labels.get("status") == "405"
    )

    response = client.post("/telemetry")

    assert response.status_code == 405

    after = sum(
        sample.value
        for sample in REQUEST_COUNT.collect()[0].samples
        if sample.name == "http_requests_total"
        and sample.labels.get("method") == "POST"
        and sample.labels.get("status") == "405"
    )

    assert after == before + 1

def test_fault_injection_disabled(monkeypatch):
    monkeypatch.setattr(
        "app.main.FAULT_INJECTION_ENABLED", False
    )

    before = request_count("/telemetry", "503")

    response = client.get(
        "/telemetry",
        headers={"X-Lab-Fault": "availability"},
    )

    assert response.status_code == 200
    assert request_count("/telemetry", "503") == before


def test_availability_fault_enabled(monkeypatch):
    monkeypatch.setattr(
        "app.main.FAULT_INJECTION_ENABLED", True
    )

    before = request_count("/telemetry", "503")

    response = client.get(
        "/telemetry",
        headers={"X-Lab-Fault": "availability"},
    )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Controlled availability failure"
    )
    assert request_count("/telemetry", "503") == before + 1


def test_latency_fault_enabled(monkeypatch):
    monkeypatch.setattr(
        "app.main.FAULT_INJECTION_ENABLED", True
    )

    before_bucket = histogram_value(
        "http_request_duration_seconds_bucket",
        endpoint="/telemetry",
        le="0.75",
    )

    before_count = histogram_value(
        "http_request_duration_seconds_count",
        endpoint="/telemetry",
    )

    response = client.get(
        "/telemetry",
        headers={"X-Lab-Fault": "latency"},
    )

    assert response.status_code == 200
    assert response.json()["latency"] >= 1.5

    assert histogram_value(
        "http_request_duration_seconds_count",
        endpoint="/telemetry",
    ) == before_count + 1

    assert histogram_value(
        "http_request_duration_seconds_bucket",
        endpoint="/telemetry",
        le="0.75",
    ) == before_bucket


def test_unknown_fault_header(monkeypatch):
    monkeypatch.setattr(
        "app.main.FAULT_INJECTION_ENABLED", True
    )

    response = client.get(
        "/telemetry",
        headers={"X-Lab-Fault": "unknown"},
    )

    assert response.status_code == 200
    assert response.json()["message"] == (
        "Telemetry packet received"
    )


def test_recovery_after_fault(monkeypatch):
    monkeypatch.setattr(
        "app.main.FAULT_INJECTION_ENABLED", True
    )

    failed = client.get(
        "/telemetry",
        headers={"X-Lab-Fault": "availability"},
    )

    before = request_count("/telemetry", "200")

    recovered = client.get("/telemetry")

    assert failed.status_code == 503
    assert recovered.status_code == 200
    assert request_count("/telemetry", "200") == before + 1
