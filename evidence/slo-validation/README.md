# SLO Validation Evidence

## Overview

This evidence documents controlled reliability testing of the
Groundstation API using Docker, FastAPI, and Prometheus v3.5.0.

Testing was conducted in a local engineering lab, not a commercial
production environment.

## Service Level Objectives

| SLO | Objective | Error Budget | Window |
|---|---|---|---|
| Availability | 99.5% non-5xx responses | 0.5% | 30 days |
| Latency | 99% within 750 ms | 1% | 30 days |

## Live Validation Results

| Scenario | Observed Result |
|---|---|
| Healthy baseline | 30/30 HTTP 200 responses |
| Availability fault injection | HTTP 503 |
| Peak 5-minute availability burn rate | 200x |
| Latency fault injection | Approximately 1.79 seconds |
| Peak 5-minute latency burn rate | 100x |
| Availability fast-burn alert | Fired and recovered |
| Latency fast-burn alert | Fired and recovered |
| Recovered availability burn rate (5m) | 0.00x |
| Recovered latency burn rate (5m) | 0.00x |
| Original scrape target restoration | Successful |

Medium- and slow-burn alerts remained active during the observed
recovery period because their evaluation windows retained
historical failures.

## Automated Validation

- 14 passing Python application tests.
- 24 Prometheus recording rules.
- 6 multi-window, multi-burn-rate alert definitions.
- 42 passing alert behavioral assertions.
- Successful Prometheus configuration validation.
- Successful recording and alert rule test suites.
- Reproducible generated configuration verified using SHA-256.
- GitHub Actions reliability validation workflow passed.
- GitHub-hosted CI run #1: pull request opened, passed in 31 seconds.
- GitHub-hosted CI run #2: dependency upgrade, passed in 35 seconds.
- GitHub-hosted CI run #3: main branch, passed in 33 seconds.
- Validated merge commit: `c9446f5`.
- [GitHub Actions workflow history](https://github.com/MSylvan4376/space-sre-lab/actions/workflows/reliability-ci.yml)

## Evidence Files

| File | Description |
|---|---|
| [availability-burn-rate.json](availability-burn-rate.json) | 58 samples showing availability burn and recovery |
| [latency-burn-rate.json](latency-burn-rate.json) | 58 samples showing latency burn and recovery |
| [alert-states.json](alert-states.json) | Prometheus alert evaluation snapshot |

## Safety Controls

- Fault injection disabled by default.
- Explicit environment variable required to enable fault injection.
- Controlled fault selection through request headers.
- Local Docker ports bound to the loopback interface.
- Health checks, metrics scraping, and synthetic CPU load excluded
  from SLO calculations.
- Original Prometheus scrape configuration restored after testing.
- Evidence screened for common sensitive information patterns.

## Conclusion

The controlled exercise demonstrated application instrumentation,
SLI measurement, error-budget calculations, multi-window burn-rate
alerting, and short-window recovery detection.

These results validate the implemented reliability mechanisms under
controlled local conditions. They do not establish 30-day production
SLO compliance or external notification delivery.
