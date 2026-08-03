"""Rule-based savings finder + LLM narrative stub."""

from __future__ import annotations

import os

# Heuristic thresholds for demo opportunities
IDLE_NAT_MONTHLY = 32.0
OVERSIZED_RDS_RATIO = 0.15
COMPUTE_SPEND_SHARE = 0.45


def find_opportunities(summary: dict) -> list[dict]:
    opps: list[dict] = []
    services = {s["name"].lower(): s["cost"] for s in summary.get("by_service", [])}
    total = summary.get("total_cost") or 1.0

    ec2 = _match_service(services, ["ec2", "compute engine", "amazon elastic compute"])
    rds = _match_service(services, ["rds", "cloud sql", "relational"])
    nat = _match_service(services, ["nat gateway", "cloud nat"])
    s3 = _match_service(services, ["s3", "cloud storage", "simple storage"])

    if ec2 and ec2 / total >= COMPUTE_SPEND_SHARE:
        save = round(ec2 * 0.25, 2)
        opps.append(
            {
                "id": "rightsizing-compute",
                "title": "Rightsize compute instances",
                "estimated_monthly_savings": save,
                "confidence": "medium",
                "rationale": (
                    f"Compute is {round(100 * ec2 / total)}% of spend (${ec2}). "
                    "Teams often run 1–2 sizes up 'just in case'."
                ),
                "actions": [
                    "Pull 30-day CPU/memory p95 from CloudWatch or GCP Monitoring",
                    "Drop one instance size on non-prod first",
                ],
            }
        )

    if rds and rds > 100:
        save = round(rds * OVERSIZED_RDS_RATIO, 2)
        opps.append(
            {
                "id": "rds-storage",
                "title": "Review database storage and IOPS",
                "estimated_monthly_savings": save,
                "confidence": "medium",
                "rationale": f"RDS/Cloud SQL line is ${rds} — storage autoscaling creep is common.",
                "actions": ["Audit allocated vs used storage", "Consider gp3 / custom IOPS tuning"],
            }
        )

    if nat and nat > IDLE_NAT_MONTHLY:
        save = round(nat * 0.5, 2)
        opps.append(
            {
                "id": "nat-cleanup",
                "title": "Consolidate or remove idle NAT gateways",
                "estimated_monthly_savings": save,
                "confidence": "high",
                "rationale": f"NAT spend is ${nat}; idle gateways are a classic silent tax.",
                "actions": ["Map VPCs to active NAT gateways", "Use VPC endpoints for S3/Dynamo where possible"],
            }
        )

    if s3 and s3 > 50:
        save = round(s3 * 0.2, 2)
        opps.append(
            {
                "id": "storage-lifecycle",
                "title": "Add S3/GCS lifecycle policies",
                "estimated_monthly_savings": save,
                "confidence": "low",
                "rationale": f"Object storage at ${s3} without tiering often means old logs never expire.",
                "actions": ["Inventory buckets without lifecycle rules", "Glacier/Coldline for >90d objects"],
            }
        )

    opps.sort(key=lambda o: o["estimated_monthly_savings"], reverse=True)
    return opps


def narrate_opportunities(summary: dict, opportunities: list[dict]) -> str:
    key = os.environ.get("OPENAI_API_KEY")
    if key:
        return _openai_narrate(summary, opportunities, key)
    return _stub_narrate(summary, opportunities)


def _stub_narrate(summary: dict, opportunities: list[dict]) -> str:
    if not opportunities:
        return (
            f"No obvious quick wins in this ${summary.get('total_cost', 0)} "
            f"{summary.get('provider', 'cloud')} export — dig into line items or extend heuristics."
        )
    top = opportunities[0]
    total_save = sum(o["estimated_monthly_savings"] for o in opportunities)
    lines = [
        f"Scanned {summary.get('line_items', 0)} rows — total ${summary.get('total_cost', 0)}/period.",
        f"Top opportunity: **{top['title']}** (~${top['estimated_monthly_savings']}/mo, {top['confidence']} confidence).",
        f"Combined heuristic savings: ~${round(total_save, 2)}/mo across {len(opportunities)} item(s).",
        "These are stubs — validate with real utilization metrics before cutting.",
    ]
    return "\n".join(lines)


def _openai_narrate(summary: dict, opportunities: list[dict], api_key: str) -> str:
    import httpx

    prompt = f"Summarize these cloud savings opportunities for a finops lead:\n{summary}\n{opportunities}"
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
    model = os.environ.get("CHAT_MODEL", "gpt-4o-mini")
    resp = httpx.post(
        f"{base}/chat/completions",
        headers={"Authorization": f"Bearer {api_key}"},
        json={"model": model, "messages": [{"role": "user", "content": prompt}]},
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def _match_service(services: dict[str, float], needles: list[str]) -> float:
    total = 0.0
    for name, cost in services.items():
        if any(n in name for n in needles):
            total += cost
    return round(total, 2)
