import csv
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .coder import analyze

ROOT = Path(__file__).resolve().parent.parent
app = FastAPI(title="ThemeLens")


class AnalyzeRequest(BaseModel):
    question: str = ""
    responses: list[str]


@app.post("/api/analyze")
def analyze_endpoint(req: AnalyzeRequest):
    try:
        return analyze(req.responses, req.question)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/sample")
def sample():
    with open(ROOT / "data" / "sample_responses.csv", newline="") as f:
        rows = [r["response"] for r in csv.DictReader(f)]
    return {"question": "What matters most when choosing a treatment for your patients?", "responses": rows}


@app.get("/")
def index():
    return FileResponse(ROOT / "app" / "static" / "index.html")
