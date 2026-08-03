from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel

from .analyzer import find_opportunities, narrate_opportunities
from .ingest import parse_csv

app = FastAPI(title="cloud-cost-ai")


class AnalyzeText(BaseModel):
    csv_text: str


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/ingest")
async def ingest(file: UploadFile = File(...)):
    raw = await file.read()
    text = raw.decode("utf-8", errors="ignore")
    try:
        summary = parse_csv(text)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    return summary


@app.post("/analyze")
async def analyze(file: UploadFile = File(...)):
    raw = await file.read()
    text = raw.decode("utf-8", errors="ignore")
    try:
        summary = parse_csv(text)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    opportunities = find_opportunities(summary)
    narrative = narrate_opportunities(summary, opportunities)
    return {
        "summary": summary,
        "opportunities": opportunities,
        "narrative": narrative,
        "mode": "stub",
    }


@app.post("/analyze/text")
def analyze_text(body: AnalyzeText):
    try:
        summary = parse_csv(body.csv_text)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    opportunities = find_opportunities(summary)
    return {
        "summary": summary,
        "opportunities": opportunities,
        "narrative": narrate_opportunities(summary, opportunities),
    }
