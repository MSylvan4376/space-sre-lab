# SLIs & SLOs (Space SRE Lab)

This document defines the canonical reliability objectives
for the groundstation-api service.

## Availability SLO

- SLI: Proportion of eligible requests without a 5xx response.
- Objective: 99.5%.
- Measurement window: Rolling 30 days.
- Error budget: 0.5%.

## Latency SLO

- SLI: Proportion of /telemetry requests completed within 750ms.
- Objective: 99%.
- Measurement window: Rolling 30 days.
- Error budget: 1%.

## Measurement Scope

- Exclude health checks, metrics scraping, and synthetic CPU load endpoints.
- Record actual HTTP response status codes and request durations.
- Treat periods without eligible traffic as insufficient data.

## Alerting Strategy

Use multi-window, multi-burn-rate alerting.

| Severity | Burn Rate | Long Window | Short Window |
|----------|-----------|-------------|--------------|
| Page     | 14.4x     | 1h          | 5m           |
| Page     | 6x        | 6h          | 30m          |
| Ticket   | 1x        | 3d          | 6h           |

Both windows must exceed the corresponding burn-rate
threshold before an alert fires.

## Operational Principles

- Alerts should reflect service reliability and user impact.
- Paging alerts must have documented response runbooks.
- SLO definitions and Prometheus rules must remain consistent.
- Alerting rules must be validated through automated tests.

## Implementation and Validation

The availability and latency SLOs are implemented and validated
through controlled local reliability testing.

- 24 generated Prometheus recording rules across six time windows.
- 6 multi-window, multi-burn-rate alert definitions.
- 42 passing alert behavioral assertions.
- 14 passing application instrumentation and fault injection tests.
- Controlled HTTP 503 and latency fault injection.
- Observed availability burn rate of 200x.
- Observed latency burn rate of 100x.
- Both 5-minute burn rates recovered to 0.00x.
- Fast-burn alerts fired and returned to inactive.
- Automated configuration generation and drift detection.
- GitHub Actions reliability validation workflow passed.

See [SLO Validation Evidence](../evidence/slo-validation/README.md)
for measured results and captured Prometheus data.

## Environment

These are implemented reliability objectives for a controlled
engineering lab, not commercial production commitments.

Local testing validates the reliability mechanisms but does not
establish sustained 30-day SLO compliance.

GitHub-hosted CI passed on the pull request and on main.
Post-merge validation completed in 33 seconds at commit c9446f5.
External alert notification delivery remains unverified.
