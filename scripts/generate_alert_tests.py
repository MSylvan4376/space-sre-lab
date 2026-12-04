from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]

OUTPUT = (
    ROOT
    / "observability/prometheus/tests/alert-rules.test.yml"
)

ALERT_TYPES = [
    ("Fast", 14.4, "1h", "5m", "page", "Rapid"),
    ("Medium", 6, "6h", "30m", "page", "Sustained"),
    ("Slow", 1, "3d", "6h", "ticket", "Persistent"),
]

lines = [
    "rule_files:",
    "  - ../rules/groundstation-alerts.yml",
    "",
    "evaluation_interval: 30s",
    "",
    "tests:",
]

for slo in ("availability", "latency"):
    for kind, threshold, long, short, severity, summary in ALERT_TYPES:

        alert = f"Groundstation{slo.title()}{kind}Burn"
        high = threshold * 2

        if slo == "latency":
            runbook = "runbooks/high-latency-groundstation.md"
        elif kind == "Slow":
            runbook = "runbooks/incident-response.md"
        else:
            runbook = "runbooks/groundstation-outage.md"

        description = (
            f"{slo.title()} burn rate exceeds "
            f"{threshold}x across both the "
            f"{long} and {short} windows."
        )

        lines.extend([
            f"  # {alert}",
            "  - interval: 30s",
            "    input_series:",
            f"      - series: 'groundstation:{slo}_burn_rate:{long}'",
            f"        values: '0 {high} 0 {high} 0 {threshold} {high}'",
            f"      - series: 'groundstation:{slo}_burn_rate:{short}'",
            f"        values: '0 0 {high} {high} 0 {threshold} stale'",
            "",
            "    alert_rule_test:",
        ])

        scenarios = [
            ("0m", "Healthy traffic"),
            ("30s", "Long-window violation only"),
            ("1m", "Short-window violation only"),
            ("1m30s", "Both windows violating"),
            ("2m", "Recovery"),
            ("2m30s", "Exactly at threshold"),
            ("3m", "Missing short-window data"),
        ]

        for eval_time, scenario in scenarios:
            lines.extend([
                f"      # {scenario}",
                f"      - eval_time: {eval_time}",
                f"        alertname: {alert}",
            ])

            if eval_time == "1m30s":
                lines.extend([
                    "        exp_alerts:",
                    "          - exp_labels:",
                    f"              severity: {severity}",
                    "              service: groundstation-api",
                    f"              slo: {slo}",
                    "            exp_annotations:",
                    "              summary: " + json.dumps(
                        f"{summary} {slo} error budget consumption"
                    ),
                    "              description: " + json.dumps(
                        description
                    ),
                    "              runbook: " + json.dumps(runbook),
                ])
            else:
                lines.append("        exp_alerts: []")

            lines.append("")

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text("\n".join(lines).rstrip() + "\n")

print(f"Generated: {OUTPUT.relative_to(ROOT)}")
print("Alert definitions: 6")
print("Behavioral assertions: 42")
