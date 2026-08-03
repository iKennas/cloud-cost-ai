"""Parse AWS Cost and Usage Report and GCP billing export CSVs."""

from __future__ import annotations

import csv
import io
from collections import defaultdict


def detect_provider(fieldnames: list[str]) -> str:
    lower = {f.lower() for f in fieldnames}
    if "lineitem/productcode" in lower or "product/productname" in lower:
        return "aws"
    if "service.description" in lower or "service.description" in fieldnames:
        return "gcp"
    if any("service" in f.lower() and "description" in f.lower() for f in fieldnames):
        return "gcp"
    return "unknown"


def _parse_amount(raw: str) -> float:
    if not raw:
        return 0.0
    cleaned = raw.replace("$", "").replace(",", "").strip()
    try:
        return float(cleaned)
    except ValueError:
        return 0.0


def parse_csv(text: str) -> dict:
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("empty CSV")

    provider = detect_provider(list(reader.fieldnames))
    rows = list(reader)

    if provider == "aws":
        return _parse_aws(rows)
    if provider == "gcp":
        return _parse_gcp(rows)
    raise ValueError(f"unsupported billing CSV format (fields: {reader.fieldnames[:5]})")


def _parse_aws(rows: list[dict]) -> dict:
    by_service: dict[str, float] = defaultdict(float)
    by_region: dict[str, float] = defaultdict(float)
    total = 0.0

    for row in rows:
        cost = _parse_amount(
            row.get("lineItem/UnblendedCost")
            or row.get("LineItem/UnblendedCost")
            or row.get("Cost")
            or "0"
        )
        service = (
            row.get("product/ProductName")
            or row.get("ProductName")
            or row.get("lineItem/ProductCode")
            or "Unknown"
        )
        region = row.get("product/region") or row.get("Region") or "global"
        by_service[service] += cost
        by_region[region] += cost
        total += cost

    return {
        "provider": "aws",
        "total_cost": round(total, 2),
        "by_service": _top_n(by_service),
        "by_region": _top_n(by_region),
        "line_items": len(rows),
    }


def _parse_gcp(rows: list[dict]) -> dict:
    by_service: dict[str, float] = defaultdict(float)
    by_project: dict[str, float] = defaultdict(float)
    total = 0.0

    for row in rows:
        cost = _parse_amount(row.get("cost") or row.get("Cost") or "0")
        service = row.get("service.description") or row.get("Service") or "Unknown"
        project = row.get("project.name") or row.get("Project") or "default"
        by_service[service] += cost
        by_project[project] += cost
        total += cost

    return {
        "provider": "gcp",
        "total_cost": round(total, 2),
        "by_service": _top_n(by_service),
        "by_project": _top_n(by_project),
        "line_items": len(rows),
    }


def _top_n(mapping: dict[str, float], n: int = 10) -> list[dict]:
    items = sorted(mapping.items(), key=lambda kv: kv[1], reverse=True)[:n]
    return [{"name": k, "cost": round(v, 2)} for k, v in items if v > 0]
