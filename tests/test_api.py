from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
FIXTURES = Path(__file__).parent / "fixtures"


def test_health():
    assert client.get("/health").json()["ok"]


def test_analyze_aws_upload():
    path = FIXTURES / "aws_sample.csv"
    with path.open("rb") as f:
        r = client.post("/analyze", files={"file": ("aws.csv", f, "text/csv")})
    assert r.status_code == 200
    data = r.json()
    assert data["summary"]["provider"] == "aws"
    assert data["opportunities"]
    assert data["narrative"]


def test_analyze_text_gcp():
    text = (FIXTURES / "gcp_sample.csv").read_text()
    r = client.post("/analyze/text", json={"csv_text": text})
    assert r.status_code == 200
    assert r.json()["summary"]["provider"] == "gcp"
