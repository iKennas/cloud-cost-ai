from pathlib import Path

from app.analyzer import find_opportunities, narrate_opportunities
from app.ingest import parse_csv

FIXTURES = Path(__file__).parent / "fixtures"


def test_parse_aws_csv():
    text = (FIXTURES / "aws_sample.csv").read_text()
    summary = parse_csv(text)
    assert summary["provider"] == "aws"
    assert summary["total_cost"] > 900
    assert len(summary["by_service"]) >= 3


def test_parse_gcp_csv():
    text = (FIXTURES / "gcp_sample.csv").read_text()
    summary = parse_csv(text)
    assert summary["provider"] == "gcp"
    assert summary["total_cost"] > 600


def test_finds_compute_opportunity():
    text = (FIXTURES / "aws_sample.csv").read_text()
    summary = parse_csv(text)
    opps = find_opportunities(summary)
    assert opps
    assert opps[0]["estimated_monthly_savings"] > 0


def test_narrative_stub():
    text = (FIXTURES / "gcp_sample.csv").read_text()
    summary = parse_csv(text)
    opps = find_opportunities(summary)
    narrative = narrate_opportunities(summary, opps)
    assert "Scanned" in narrative or "opportunity" in narrative.lower()
