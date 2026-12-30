# 🛰️ Space SRE Lab

A hands-on reliability engineering portfolio built around a simulated groundstation telemetry API. The lab demonstrates application instrumentation, container publishing, local Kubernetes operations, service-level objectives (SLOs), incident investigation, and Terraform infrastructure design.

## 60-second overview

- **Application:** FastAPI telemetry service with Prometheus metrics, health checks and controlled fault injection.
- **CI:** GitHub Actions runs Python and Prometheus tests, validates generated rules, and builds and publishes commit-SHA-tagged Docker images to GHCR through a separate build workflow.
- **Kubernetes:** Validated CPU-based autoscaling on Docker Desktop Kubernetes, with replicas scaling from **3 → 5 → 8 → 3** and zero observed pod restarts.
- **Reliability:** 24 generated recording rules, six multi-window burn-rate alerts, 129 passing Prometheus assertions, and 14 passing Python tests.
- **Notification delivery:** Local Alertmanager integration with severity-based webhook routing and automatic application-driven recovery notifications.
- **Controlled degradation:** Validated separate 2% availability and latency fault-injection experiments across 2,000 requests, with ticket-class notifications and no observed page notifications.
- **AWS:** Modular Terraform configuration models a VPC, private subnets, IAM roles, EKS cluster and managed node group. This is a **plan-only design; no AWS cluster has been deployed or operated for this lab**.

[Latest verified reliability CI run](https://github.com/MSylvan4376/space-sre-lab/actions/runs/47291573857) · [Published container build](https://github.com/MSylvan4376/space-sre-lab/actions/runs/47287610802) · [Reliability evidence](evidence/slo-validation/README.md)

## Architecture

The two local validation exercises were conducted separately. Kubernetes autoscaling was tested on Docker Desktop Kubernetes; SLO fault injection and alert evaluation were tested with local Docker and Prometheus. The AWS design is separate from both runtime environments.

```mermaid
flowchart TD
  A[GitHub repository] --> B[GitHub Actions reliability tests]
  A --> C[GitHub Actions image build and publish]
  C --> D[GHCR commit-SHA-tagged image]

  subgraph LOCAL_K8S["Validated locally: Docker Desktop Kubernetes"]
    E[Groundstation API deployment]
    F[Metrics Server and HPA]
    F --> E
  end
  D -->|Manual deployment| E

  subgraph LOCAL_SLO["Validated separately: local Docker Compose"]
    G[Groundstation API with controlled fault injection]
    H[Prometheus recording and alert rules]
    G -->|Request metrics| H
    H -->|Firing and resolved alerts| I[Alertmanager]
    I -->|Page, ticket and fallback routes| M[Local webhook receiver]
    M --> N[Structured JSON notification evidence]
  end

  subgraph AWS_MODEL["Modeled only: AWS Terraform, not deployed"]
    J[Terraform network module]
    K[Terraform EKS module]
    J --> K
  end

  A --> J
  H -.-> L[Grafana dashboard and Loki/Vector configuration assets]
```

The local Docker Compose stack validates end-to-end SLO alerting and severity-based notification delivery through a local webhook receiver. Page and ticket routes simulate notification urgency rather than external paging or ticketing services.

The dashed connection represents supporting observability configuration, not a verified end-to-end integration. External notification services, cluster-wide monitoring integration, and automated cluster deployment remain future work.

## What this project demonstrates

| Area | Implemented or documented work |
|---|---|
| Application | FastAPI service, HTTP response counters, latency histograms, health probes and controlled fault injection |
| Containers | Dockerfile and successful GHCR publishing with commit-SHA tags |
| Kubernetes | Deployment, ClusterIP Service, readiness/liveness probes, resource requests/limits and CPU-based Horizontal Pod Autoscaler (HPA) |
| Infrastructure as Code | Terraform module design for an AWS VPC, private subnets, IAM and EKS; no live AWS deployment |
| Reliability | Availability and latency SLOs, generated Prometheus recording rules, multi-window alert evaluation and automated tests |
| Observability | Validated local Prometheus instrumentation; Grafana dashboard definitions and example Loki/Vector configurations |
| Operations | Two documented local incident exercises, response runbooks and a post-incident review template |

## Validated reliability results

### Incident 001: Kubernetes autoscaling and Metrics Server troubleshooting

During local Kubernetes testing, the HPA initially could not obtain CPU utilization metrics. Investigation identified a Metrics Server/kubelet certificate verification problem. A local-only Metrics Server workaround restored the Resource Metrics API and enabled the scaling exercise.

| Metric | Observed result |
|---|---|
| Baseline replicas | 3 |
| HPA CPU target | 60% |
| Scale-out under CPU pressure | 3 → 5 → 8 replicas |
| Automatic recovery | 8 → 3 replicas |
| Final ready replicas | 3/3 |
| Observed pod restarts | 0 |

[Full incident report, diagnosis and recovery evidence](runbooks/incidents/incident-001-cpu-saturation.md)

The certificate workaround was specific to Docker Desktop; it is not a recommended production configuration.

### Incident 002: Availability and latency fault injection

A separate controlled exercise used local Docker, FastAPI and Prometheus v3.5.0.

| Scenario | Observed result |
|---|---|
| Healthy baseline | 30/30 HTTP 200 responses |
| Availability fault | HTTP 503 |
| Peak 5-minute availability burn rate | 200x |
| Latency fault | Approximately 1.79 seconds |
| Peak 5-minute latency burn rate | 100x |
| Availability and latency fast-burn alerts | Entered firing state and recovered to inactive |
| Recovered 5-minute burn rates | 0.00x for both SLOs |

Medium- and slow-burn alerts retained historical failures during the observed recovery period because their evaluation windows were longer.

- [Full incident report](runbooks/incidents/incident-002-slo-burn-rate.md)
- [Captured Prometheus evidence and validation details](evidence/slo-validation/README.md)
- [Availability burn-rate samples](evidence/slo-validation/availability-burn-rate.json)
- [Latency burn-rate samples](evidence/slo-validation/latency-burn-rate.json)
- [Alert-state snapshot](evidence/slo-validation/alert-states.json)

These results validate reliability mechanisms under controlled local conditions, not sustained 30-day SLO compliance or commercial production performance. Local Alertmanager webhook delivery was subsequently validated, including severity-based routing and automatic application-driven recovery notifications. External paging and ticketing services were not integrated.

## Service-level objectives

| SLO | Objective | Error budget | Window |
|---|---|---|---|
| Availability | 99.5% non-5xx responses | 0.5% | Rolling 30 days |
| Latency | 99% of telemetry requests within 750 ms | 1% | Rolling 30 days |

Alerts use multi-window, multi-burn-rate evaluation:

| Severity label | Burn rate | Long window | Short window |
|---|---|---|---|
| Page | 14.4x | 1h | 5m |
| Page | 6x | 6h | 30m |
| Ticket | 1x | 3d | 6h |

Both windows must exceed their corresponding threshold before an alert enters the firing state. Severity labels route alerts through Alertmanager to local page and ticket webhook endpoints. These endpoints simulate operational urgency and do not create external pages or tickets.

Health checks, metrics scraping and synthetic CPU load endpoints are excluded from SLO calculations. Periods without eligible traffic are treated as insufficient data.

- [SLO definitions](slo/README.md)
- [Generated recording rules](observability/prometheus/rules/groundstation-slo-rules.yml)
- [Alert rules](observability/prometheus/rules/groundstation-alerts.yml)

## Automated reliability validation

The [SRE Reliability CI workflow](.github/workflows/reliability-ci.yml) checks:

- 14 Python application instrumentation and fault-injection tests.
- Reproducible generation of 24 Prometheus recording rules.
- Generated alert tests containing 42 behavioral assertions across six alert definitions.
- Eight recording-rule assertions and 79 synthetic full-window SLO assertions, for 129 Prometheus assertions in total.
- Validated local Alertmanager configuration and severity-based page, ticket, and fallback routing.
- Added a separate full-window GitHub Actions validation job alongside the main reliability-validation job.
- Generated configuration drift.
- Prometheus configuration syntax and recording/alert rule behavior.

See [verified CI run](https://github.com/MSylvan4376/space-sre-lab/actions/runs/47291573857).

The separate [image publishing workflow](.github/workflows/build-and-push-groundstation-api.yml) builds and pushes the image to GHCR. It does not automatically deploy to a cluster or enforce a release gate based on the reliability workflow.

## Container image and local Kubernetes deployment

The [deployment manifest](k8s/deployment.yaml) references this published commit SHA rather than the mutable `:latest` tag:

```text
ghcr.io/msylvan4376/groundstation-api:c9446f50fc24ddca5594f37dece7f2ba78356ef2
```

The associated [image build and push](https://github.com/MSylvan4376/space-sre-lab/actions/runs/47287610802) and [reliability CI run](https://github.com/MSylvan4376/space-sre-lab/actions/runs/47287610736) succeeded. The historical HPA exercise used an earlier SHA-tagged image; this manifest change has not been revalidated in a live cluster.

### Published container runtime verification

The published SHA-tagged image was tested locally on December 24, 2026 (Pacific time).

- GHCR image index digest: `sha256:5ee80830d1e5268c4b5b84a8280c0acb62870c6648ecf0afb69c25a3f8562501`.
- The published image supports `linux/amd64` only. Native ARM64 retrieval failed on Apple Silicon.
- Local Docker runtime validation succeeded using AMD64 emulation with `--platform linux/amd64`.
- Readiness, liveness and metrics endpoints returned HTTP 200.
- Five telemetry requests returned HTTP 200, with five recorded request counts and latency observations.
- Mean instrumented latency was 319.7 ms. All five observations were within the 750 ms histogram bucket.
- Prometheus 3.5.0 metrics validation passed with exit code 0.
- The temporary container exited with code 0, was not OOM-killed and was removed.

These results establish successful local container smoke testing, not sustained SLO compliance or Kubernetes deployment validation.

Native ARM64 publishing is not yet supported. Multi-platform publishing is a planned improvement. The Kubernetes instructions below require compatible worker nodes or supported emulation. A live Kubernetes rollout of this specific image remains unverified.

### Manual Kubernetes deployment

For local testing, use an existing Kubernetes context with kubectl, sufficient resources, registry access and a functional Metrics Server:

```bash
kubectl config current-context
# Confirm the context points to your intended local test cluster.
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/deployment.yaml -f k8s/service.yaml -f k8s/hpa.yaml
kubectl rollout status deployment/groundstation-api -n groundstation
kubectl get pods,hpa -n groundstation
kubectl port-forward svc/groundstation-api -n groundstation 8080:80
```

These are manual deployment instructions, not a fully automated end-to-end setup. Prometheus, Grafana and logging components require separate configuration.

## Observability and operational documentation

- [Local monitoring stack and notification setup](observability/README.md)
- [Alertmanager and partial-degradation validation evidence](evidence/alertmanager-validation/README.md)
- [Local Docker Compose stack](compose.yaml)

- [Local Prometheus configuration](observability/prometheus/prometheus.yml) and [Kubernetes scrape configuration example](observability/prometheus-scrape-config.yaml)
- [Grafana request, error and latency dashboard definition](observability/grafana/dashboards/groundstation-dashboard.json)
- [Loki configuration example](observability/loki/loki-config.yaml) and [Vector configuration example](observability/vector/vector-config.yaml)
- [Incident response](runbooks/incident-response.md)
- [Service outage](runbooks/groundstation-outage.md)
- [High latency](runbooks/high-latency-groundstation.md)
- [Pod CrashLoop](runbooks/pod-crashloop.md)
- [Traffic spike and HPA](runbooks/traffic-spike-hpa-runaway.md)
- [Deployment rollback runbook draft](runbooks/deployment-rollback.md)
- [Post-incident review template](postmortems/PIR-template.md)

The local Docker Compose stack includes Prometheus, Alertmanager, and a structured JSON webhook receiver. Controlled experiments validated page, ticket, and fallback routing, application-driven recovery notifications, and 2% partial degradation. Synthetic historical-window tests provide additional coverage.

The checked-in Grafana and logging assets remain configuration examples. Cluster-wide monitoring integration, external notification delivery, and rollback validation are not yet complete.

## AWS infrastructure design

See [Terraform infrastructure documentation](infra/terraform/README.md).

The Terraform network and EKS modules describe the intended AWS resources and module interfaces. The configuration has not been applied to AWS for this project. Outbound connectivity and compatible managed node AMI configuration must be resolved before a future deployment. Do not apply this configuration as-is.

## Repository structure

| Path | Purpose |
|---|---|
| [groundstation-api/](groundstation-api/) | FastAPI code, Dockerfile and application tests |
| [k8s/](k8s/) | Local Kubernetes workload manifests |
| [infra/terraform/](infra/terraform/) | Plan-only AWS VPC and EKS infrastructure design |
| [observability/](observability/) | Prometheus rules, Alertmanager, local webhook receiver, tests, dashboard and logging configuration |
| [compose.yaml](compose.yaml) | Local four-service monitoring and notification stack |
| [slo/](slo/) | SLO definitions and alert strategy |
| [runbooks/](runbooks/) | Operator guidance and validated local incident reports |
| [postmortems/](postmortems/) | Post-incident review template |
| [scripts/](scripts/) | Utility scripts and rule/test generation |
| [.github/workflows/](.github/workflows/) | Reliability testing and container publishing |
| [evidence/](evidence/) | Captured local reliability results |
| [evidence/alertmanager-validation/](evidence/alertmanager-validation/) | Curated notification, partial-degradation, and full-window validation evidence |

## Next improvements (not yet completed)

- Integrate Prometheus and Alertmanager into the Kubernetes environment and validate external notification delivery.
- Add clickable runbook URLs and reachability or missing-metric alert coverage.
- Extend live reliability experiments and error-budget policy documentation.
- Measured latency baselines and expanded dashboard evidence.
- Container hardening and image security scanning.
- Deployable AWS networking and a temporary EKS validation environment.
- Automated SHA-based deployment, verified rollback and teardown.

This is an independently developed learning lab, not a commercial production service. The documented local experiments, checked-in source and automated test history are the basis for its technical claims.
