# Alertmanager and SLO Reliability Validation

## Overview

This evidence documents controlled reliability experiments conducted
in the Space SRE Lab between December 26 and December 28, 2026.

Testing used a local Docker Compose environment containing:

- FastAPI Groundstation API
- Prometheus v3.5.0
- Alertmanager v0.28.1
- Python webhook notification receiver

The experiments validated severity-based notification routing,
application-driven alert activation, automatic recovery notifications,
partial degradation, and synthetic historical SLO behavior.

No AWS infrastructure was deployed.

## Service-Level Objectives

| SLO | Objective | Error budget |
|---|---|---|
| Availability | 99.5% non-5xx responses | 0.5% |
| Latency | 99% of telemetry requests within 750 ms | 1% |

Both objectives use a rolling 30-day measurement window.

## Notification Lifecycle

The synthetic notification exercise validated firing and resolved
notification delivery through all three configured webhook routes.

| Route | Firing | Resolved |
|---|---:|---:|
| Page | 1 | 1 |
| Ticket | 1 | 1 |
| Fallback | 1 | 1 |
| Total | 3 | 3 |

Matching alert fingerprints confirmed the notification lifecycle.
Synthetic resolution was explicitly initiated through the
Alertmanager API.

## Application-Driven Incidents

### Availability incident

Controlled HTTP 503 responses activated availability fast-burn,
medium-burn, and slow-burn alerts.

| Alert tier | Firing delivered | Recovery delivered |
|---|---|---|
| Fast burn | Yes | Yes |
| Medium burn | Yes | Yes |
| Slow burn | Yes | Not observed |

Fast-burn and medium-burn recovery notifications were generated
automatically as the relevant evaluation windows recovered.

### Latency incident

Controlled latency violations activated medium-burn and slow-burn
latency alerts while preserving successful HTTP responses.

| Alert tier | Firing delivered | Recovery delivered |
|---|---|---|
| Fast burn | Not activated | Not applicable |
| Medium burn | Yes | Yes |
| Slow burn | Yes | Not observed |

The latency medium-burn recovery notification was generated
automatically after the relevant evaluation windows recovered.

## Partial-Degradation Experiments

Separate Docker Compose projects and monitoring volumes were used
to isolate the availability and latency experiments.

Every 50th experiment request received an injected fault.

| Metric | Availability | Latency |
|---|---:|---:|
| Experiment requests | 500 | 1,500 |
| Injected violations | 10 | 30 |
| Injected degradation | 2% | 2% |
| Theoretical burn rate at 2% | 4x | 2x |
| Ticket notifications observed | 1 | 1 |
| Page notifications observed | 0 | 0 |
| Delivery after alert activation | 30.016s | 30.043s |

The availability experiment produced 490 successful responses
and 10 HTTP 503 responses.

The latency experiment produced 1,500 HTTP 200 responses,
including 30 injected latency violations.

Notification delivery timing is measured from alert activation,
not from the beginning of the incident.

### Captured burn-rate snapshots

| Evaluation window | Availability | Latency |
|---|---:|---:|
| 5m | 9.09x | Not captured |
| 30m | 2.14x | 2.14x |
| 1h | 2.14x | 1.72x |
| 6h | 2.14x | 1.43x |
| 3d | 2.14x | 1.43x |
| 30d | 2.14x | 1.43x |

These values are rounded measurements from the saved Prometheus
snapshots, not theoretical steady-state burn rates.

The experiments used limited monitoring history. Longer evaluation
windows therefore contained less than their nominal duration of
historical data.

The observed ticket notifications do not establish that a short
2% degradation would activate the same alerts against a fully
populated three-day healthy history.

## Full-Window Synthetic Validation

A dedicated Prometheus test suite addresses historical-window
behavior using synthetic raw counter data.

The suite includes six scenarios:

1. Seventy-two hours of healthy traffic.
2. Healthy history followed by six hours of 2% availability degradation.
3. Healthy history followed by six hours of 2% latency degradation.
4. Sustained 2% availability degradation across 72 hours.
5. Sustained 2% latency degradation across 72 hours.
6. Sustained degradation followed by six hours of healthy recovery.

The tests validate historical dilution, ticket-class alert activation,
page suppression, and recovery at specified evaluation checkpoints.

All 79 full-window assertions passed locally.

The captured regression run completed successfully in approximately
327 seconds using Prometheus v3.5.0 on linux/arm64.

These are synthetic time-series tests, not multi-day live experiments.

See the [full-window test suite](../../observability/prometheus/tests/full-window-slo.test.yml).

## Automated Regression Results

| Validation suite | Passing tests or assertions |
|---|---:|
| Python application tests | 14 |
| Prometheus recording rule assertions | 8 |
| Prometheus alert rule assertions | 42 |
| Full-window SLO assertions | 79 |
| Total | 143 |

Additional local validation included:

- Prometheus configuration checks.
- Alertmanager configuration checks.
- Page, ticket, and fallback routing tests.
- Generated-rule drift detection.
- Docker Compose configuration validation.
- GitHub Actions workflow linting.
- Implementation file integrity checks.

The expanded GitHub Actions workflow requires separate hosted
execution verification.

See the [reliability workflow](../../.github/workflows/reliability-ci.yml).

## Evidence Files

| File | Description |
|---|---|
| [notification-lifecycle.jsonl](notification-lifecycle.jsonl) | Six synthetic firing and resolved notifications |
| [availability-notifications.jsonl](availability-notifications.jsonl) | Five application-driven availability notifications |
| [latency-notifications.jsonl](latency-notifications.jsonl) | Three application-driven latency notifications |
| [partial-availability-notifications.jsonl](partial-availability-notifications.jsonl) | Availability ticket notification |
| [partial-latency-notifications.jsonl](partial-latency-notifications.jsonl) | Latency ticket notification |
| [partial-availability-burn-rates.json](partial-availability-burn-rates.json) | Captured availability experiment burn rates |
| [partial-latency-burn-rates.json](partial-latency-burn-rates.json) | Captured latency experiment burn rates |
| [partial-availability-requests.txt](partial-availability-requests.txt) | 500 request-level experiment records |
| [partial-latency-requests.txt](partial-latency-requests.txt) | 1,500 request-level experiment records |
| [full-window-regression-tests.txt](full-window-regression-tests.txt) | Curated successful regression output |
| [ci-validation-summary.txt](ci-validation-summary.txt) | Local CI validation summary |

## Evidence Integrity and Publication

The published notification files contain 16 distinct captured events:
10 firing notifications and six resolved notifications.

Publication copies were curated from original local evidence.

The following transformations were applied:

- Unrelated historical notification events and receiver startup
  messages were excluded.
- Temporary Docker container hostnames were replaced with
  descriptive Prometheus and Alertmanager hostnames.
- Original notification timestamps, fingerprints, alert labels,
  annotations, statuses, and query expressions were preserved.
- The regression excerpt excludes the incomplete terminal command,
  build-user identifier, and unrelated session shutdown messages.
- Request records and burn-rate snapshots were copied without
  changing their measurement values.

A pattern-based sensitive-information scan returned zero findings
across the 11 evidence files.

The original evidence was retained separately.

The Git commit recorded in the regression output identifies the
base commit at test time. The feature implementation was present
as local working-tree changes during validation.

## Limitations

- All live experiments were conducted in a local engineering lab.
- Page and ticket routes represent simulated notification urgency.
- No external paging or ticketing service was integrated.
- Sustained 30-day SLO compliance was not demonstrated.
- Full-window validation uses synthetic counter histories.
- Slow-burn recovery was not observed in the live experiments.
- Exactly-once notification delivery was not established.
- The local webhook receiver does not provide durable event storage.
- Pattern-based screening does not guarantee the absence of secrets.

## Conclusion

The experiments demonstrate end-to-end local SLO alerting,
severity-based notification routing, automatic recovery
notifications, and controlled partial-degradation behavior.

Synthetic historical testing complements the live experiments
by validating alert behavior against longer measurement windows.

For deployment instructions and monitoring configuration details,
see the [observability documentation](../../observability/README.md).
