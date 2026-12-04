# Incident 002: Availability and Latency SLO Burn-Rate Validation

## Overview

This controlled reliability exercise tested how the Groundstation API
and Prometheus monitoring system respond to injected availability
and latency failures.

The objective was to validate application instrumentation, service
level indicators, error-budget calculations, multi-window burn-rate
alerting, and recovery detection.

No commercial production systems or external customers were affected.
All testing was conducted in the local Space SRE Lab environment.

## Environment

- Application: `groundstation-api`
- Application framework: FastAPI
- Runtime: Docker Desktop
- Container image: `groundstation-api:sre-fault-test`
- Container Python version: 3.12.16
- Monitoring: Prometheus v3.5.0
- Scrape interval: 15 seconds
- Rule evaluation interval: 30 seconds
- Fault injection: Explicitly enabled for controlled testing
- Network exposure: Local loopback interface

## Service Level Objectives

| SLO | Objective | Error budget | Window |
| --- | --- | --- | --- |
| Availability | 99.5% non-5xx responses | 0.5% | 30 days |
| Latency | 99% of telemetry requests within 750ms | 1% | 30 days |

Health checks, metrics scraping, and synthetic CPU load endpoints
are excluded from SLO calculations.

## Pre-Incident Baseline

Before introducing faults, healthy telemetry traffic was generated
and the Prometheus recording rules were evaluated.

| Metric | Observed state |
| --- | --- |
| Successful baseline requests | 30/30 |
| Prometheus scrape target | UP |
| Availability error ratio (5m) | 0 |
| Availability burn rate (5m) | 0x |
| Latency error ratio (5m) | 0 |
| Latency burn rate (5m) | 0x |

Fault injection was also tested with the feature disabled.
Requests containing fault-selection headers continued to return
HTTP 200 responses without the injected failures.

## Failure Injection

Fault injection was enabled through the
`ENABLE_FAULT_INJECTION` environment variable.

Two controlled failure scenarios were exercised independently.

### Availability failure

Requests containing the following header triggered HTTP 503 responses:

`X-Lab-Fault: availability`

The application returned a controlled service-unavailable response,
which was recorded by the Prometheus HTTP request counter.

### Latency failure

Requests containing the following header introduced an additional
1.5 seconds of processing delay:

`X-Lab-Fault: latency`

An observed request completed in approximately 1.79 seconds while
returning HTTP 200.

This exceeded the configured 750ms latency objective without
requiring an HTTP availability failure.

## Detection and Alert Response

Prometheus evaluated 24 generated recording rules across six
measurement windows and six multi-window burn-rate alert definitions.

| Metric | Observed peak |
| --- | --- |
| Availability error ratio (5m) | 100% |
| Availability burn rate (5m) | 200x |
| Availability burn rate (1h) | Approximately 133.33x |
| Latency error ratio (5m) | 100% |
| Latency burn rate (5m) | 100x |
| Latency burn rate (1h) | 40x |

The observed burn rates were consistent with the configured
error budgets:

- Availability: 1.0 / 0.005 = 200x
- Latency: 1.0 / 0.01 = 100x

### Alerting strategy

| Alert tier | Threshold | Long window | Short window |
| --- | --- | --- | --- |
| Fast burn | 14.4x | 1h | 5m |
| Medium burn | 6x | 6h | 30m |
| Slow burn | 1x | 3d | 6h |

Both evaluation windows must exceed the corresponding threshold
before an alert fires.

The availability and latency alert families entered the firing
state during their respective failure exercises.

All six alert rules reported healthy rule evaluation.

## Recovery

After fault-generating traffic stopped, normal telemetry requests
were resumed.

The application returned successful responses without the
injected availability or latency failures.

| Metric | Peak | Recovered state |
| --- | --- | --- |
| Availability error ratio (5m) | 100% | 0% |
| Availability burn rate (5m) | 200x | 0x |
| Latency error ratio (5m) | 100% | 0% |
| Latency burn rate (5m) | 100x | 0x |
| Availability fast-burn alert | Firing | Inactive |
| Latency fast-burn alert | Firing | Inactive |

Medium- and slow-burn alerts remained active during the observed
recovery period because their longer evaluation windows retained
historical failures.

The original Prometheus scrape configuration was restored and
validated successfully.

## Timeline

1. Validated application instrumentation and fault injection tests.
2. Built and inspected the local application container image.
3. Confirmed fault injection was disabled by default.
4. Enabled fault injection in an isolated local container.
5. Verified HTTP 503 and delayed HTTP 200 responses.
6. Confirmed Prometheus counters and histogram observations.
7. Configured Prometheus to scrape the test container.
8. Established a healthy traffic baseline.
9. Injected availability failures and observed burn-rate alerts.
10. Injected latency failures and observed burn-rate alerts.
11. Resumed healthy traffic and observed short-window recovery.
12. Captured Prometheus evidence.
13. Restored the original scrape target.
14. Validated configuration generation and automated rule tests.

## Findings

### What worked

- Application middleware recorded actual HTTP response status codes.
- Request duration histograms identified slow telemetry requests.
- Availability and latency failures were measured independently.
- Fault injection remained disabled by default.
- Prometheus recording rules calculated expected burn rates.
- Multi-window alerts detected both failure scenarios.
- Fast-burn alerts returned to inactive after short-window recovery.
- Generated configuration was reproducible using SHA-256 verification.
- All 14 application tests passed.
- All 42 generated alert behavioral assertions passed.
- Prometheus recording-rule and alert-rule test suites passed.

### Operational observations

A successful HTTP response does not necessarily indicate that a
service is meeting its latency objective.

Availability and latency therefore require separate indicators
and error budgets.

Long-window alerts can remain active after immediate service
recovery because they retain historical reliability violations.

The observed burn rates represent error-budget consumption rates,
not proof that the complete 30-day error budget was exhausted.

Periods without eligible traffic are treated as insufficient
measurement data rather than proof of perfect reliability.

## Safety Controls

- Fault injection disabled by default.
- Explicit environment variable required to enable fault injection.
- Controlled fault selection through request headers.
- Test container ports bound to the local loopback interface.
- Operational and synthetic load endpoints excluded from SLOs.
- Original monitoring configuration restored after testing.
- Captured evidence screened for common sensitive information patterns.

## Evidence

Measured results and captured Prometheus data are available in:

- [SLO Validation Evidence](../../evidence/slo-validation/README.md)
- [Availability Burn Rate](../../evidence/slo-validation/availability-burn-rate.json)
- [Latency Burn Rate](../../evidence/slo-validation/latency-burn-rate.json)
- [Alert States](../../evidence/slo-validation/alert-states.json)

Related operational documentation:

- [SLO Definitions](../../slo/README.md)
- [Incident Response](../incident-response.md)
- [Groundstation Outage](../groundstation-outage.md)
- [High Latency](../high-latency-groundstation.md)

## Follow-Up Actions

- [x] Verify the reliability workflow on GitHub-hosted CI (completed: three successful runs, including main at `c9446f5`).
- Validate external alert notification delivery.
- Validate reliability behavior in a deployed Kubernetes environment.
- Collect sustained measurements before claiming 30-day SLO compliance.

## Outcome

The exercise validated application instrumentation, SLI measurement,
error-budget calculations, multi-window burn-rate alerting, and
short-window recovery detection under controlled local conditions.

The system detected both availability and latency degradation and
demonstrated recovery through measurable Prometheus signals.

This exercise establishes functional reliability validation in a
controlled engineering lab. It does not establish commercial
production reliability, sustained 30-day SLO compliance, or external
alert notification delivery.
