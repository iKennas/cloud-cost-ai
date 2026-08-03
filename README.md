# cloud-cost-ai

Upload AWS Cost & Usage or GCP billing CSV exports, get a spend breakdown and **top
savings opportunities** with an offline heuristic engine. Narrative summary is a stub
unless you set `OPENAI_API_KEY`.

I wanted a finops side project that works on real export shapes without wiring up CUR to Athena on day one.

## Run

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## API

| Endpoint | Input | Output |
|----------|-------|--------|
| `POST /ingest` | CSV file | provider, totals, by-service |
| `POST /analyze` | CSV file | ingest + opportunities + narrative |
| `POST /analyze/text` | `{ csv_text }` | same, for tests/scripts |

```bash
curl -F file=@tests/fixtures/aws_sample.csv localhost:8000/analyze
```

## Heuristics (stub)

- Compute >45% of spend → rightsizing opportunity
- RDS/Cloud SQL >$100 → storage/IOPS review
- NAT gateways → consolidation
- Object storage → lifecycle policies

Swap `analyzer.narrate_opportunities` for a real LLM when you're ready.

## Layout

```
app/ingest.py    AWS + GCP CSV parsers
app/analyzer.py  savings rules + narrative stub
tests/fixtures/  sample exports
```

## Tests

```bash
pip install -r requirements.txt pytest httpx
pytest -q
```

MIT — see [LICENSE](LICENSE).
