
# Observability Layer

The Space SRE Lab includes a locally validated monitoring stack for
application instrumentation, service-level objectives (SLOs),
multi-window burn-rate alerting and severity-based notification routing.

## Implementation status

| Component | Status |
|---|---|
| FastAPI Prometheus instrumentation | Validated locally |
| Prometheus recording and alert rules | Validated locally |
| Alertmanager notification routing | Validated locally |
| Webhook firing and recovery notifications | Validated locally |
| Docker Compose monitoring stack | Validated locally |
| Partial-degradation experiments | Validated locally |
| Full-window synthetic SLO tests | Validated locally |
| Grafana dashboards | Configuration assets |
| Loki and Vector | Example configurations |
| External paging and ticketing services | Not integrated |
| Kubernetes-wide monitoring | Not validated |

## Local monitoring architecture

```mermaid
flowchart LR
    A[Groundstation API] -->|HTTP metrics| B[Prometheus]
    B -->|Evaluated alerts| C[Alertmanager]
    C -->|Page| D[Local webhook receiver]
    C -->|Ticket| D
    C -->|Fallback| D
    D --> E[Structured JSON logs]
```

The four-service Docker Compose stack is independent of the
Docker Desktop Kubernetes autoscaling exercise and the plan-only
AWS Terraform infrastructure.

## Start the local monitoring stack

Prerequisites:

- Docker Engine or Docker Desktop
- Docker Compose v2 or later
- Available local ports 8080, 9090 and 9093

Run from the repository root:

```bash
docker compose config --quiet
docker compose up -d --build
docker compose ps
```

The Compose environment explicitly enables controlled fault injection.
It is intended for isolated local reliability testing, not production use.

| Service | Local endpoint |
|---|---|
| Groundstation API | http://127.0.0.1:8080 |
| Prometheus | http://127.0.0.1:9090 |
| Alertmanager | http://127.0.0.1:9093 |
| Webhook receiver | Internal Docker network only |

Prometheus and Alertmanager use digest-pinned container images.
The application and webhook receiver are built locally.

## Verify service readiness

```bash
curl -fsS http://127.0.0.1:8080/healthz
curl -fsS http://127.0.0.1:9090/-/ready
curl -fsS http://127.0.0.1:9093/-/ready

docker compose ps
```

The webhook receiver includes a container health check.

## Service-level objectives

| SLO | Objective | Error budget |
|---|---|---|
| Availability | 99.5% non-5xx responses | 0.5% |
| Latency | 99% of telemetry requests within 750 ms | 1% |

Both objectives use a rolling 30-day measurement window.

Prometheus evaluates 24 generated recording rules and six
multi-window burn-rate alerts.

| Severity | Burn rate | Long window | Short window |
|---|---:|---|---|
| Page | 14.4x | 1h | 5m |
| Page | 6x | 6h | 30m |
| Ticket | 1x | 3d | 6h |

Both windows must exceed the applicable threshold for an alert
to enter the firing state.

See [SLO definitions](../slo/README.md).

## Alertmanager notification routing

| Severity | Receiver | Webhook path | Group wait |
|---|---|---|---|
| Page | page-webhook | /page | 10s |
| Ticket | ticket-webhook | /ticket | 30s |
| Fallback | default-webhook | /default | 30s |

All receivers enable resolved notifications.

The local Python webhook receiver validates incoming notification
payloads and writes structured JSON events to container logs.
It runs as a non-root user and supports graceful shutdown.

Inspect notifications with:

```bash
docker compose logs --no-log-prefix webhook-receiver
```

Page and ticket classifications represent simulated notification
urgency. They do not create external pages or support tickets.

## Controlled fault injection

Generate a healthy telemetry request:

```bash
curl -i http://127.0.0.1:8080/telemetry
```

Inject an availability failure:

```bash
curl -i \
  -H 'X-Lab-Fault: availability' \
  http://127.0.0.1:8080/telemetry
```

Inject a latency violation:

```bash
curl -i \
  -H 'X-Lab-Fault: latency' \
  http://127.0.0.1:8080/telemetry
```

Individual requests demonstrate fault-injection behavior.
Alert activation depends on traffic history, error ratios and
both evaluation windows.

## Automated reliability validation

The reliability workflow includes two independent jobs:

- `reliability-validation`: application tests, generated-rule drift
  detection, Prometheus configuration and behavioral tests,
  Alertmanager configuration and routing tests, and Compose validation.
- `full-window-validation`: synthetic historical SLO tests with a
  dedicated 10-minute timeout.

| Test suite | Tests or assertions |
|---|---:|
| Python application tests | 14 |
| Prometheus recording rule assertions | 8 |
| Prometheus alert rule assertions | 42 |
| Full-window SLO assertions | 79 |
| Total | 143 |

All 129 Prometheus assertions and 14 application tests have passed
in local validation.

The full-window suite uses synthetic counter histories covering
72-hour and 78-hour scenarios, including historical dilution,
sustained degradation and recovery.

See the [reliability workflow](../.github/workflows/reliability-ci.yml).

## Stop the monitoring stack

```bash
docker compose stop
```

This stops the services while retaining their containers and
persistent monitoring volumes.

Avoid `docker compose down -v` unless intentionally deleting
historical monitoring data.

## Known limitations

- The monitoring stack is validated locally, not in commercial
  production or on AWS EKS.
- Prometheus retains seven days of data in the Compose environment.
  Sustained 30-day SLO compliance has not been demonstrated.
- Full-window tests use synthetic time-series data.
- The webhook receiver is a local testing utility without external
  notification integrations, authentication or durable event storage.
- Grafana, Loki and Vector are not part of the validated Compose stack.
- Clickable runbook URLs and dedicated reachability and missing-metric
  alerts remain planned improvements.
- Container image security scanning and additional application
  container hardening remain future work.
- The expanded reliability workflow has passed local validation;
  GitHub-hosted execution remains to be verified.
