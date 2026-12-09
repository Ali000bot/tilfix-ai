from contextlib import asynccontextmanager
import json
from pathlib import Path
from typing import Literal

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.corrector import Corrector
from src.ranker import LABELS, MODELS

ROOT = Path(__file__).resolve().parents[1]


@asynccontextmanager
async def lifespan(app):
    app.state.corrector = Corrector.load(ROOT / "models/tilfix.json.gz")
    app.state.metrics = json.loads((ROOT / "results/summary.json").read_text(encoding="utf-8"))
    morphology_metrics = ROOT / "results/loan_morphology_comparison.json"
    if morphology_metrics.is_file():
        app.state.metrics["loan_morphology"] = json.loads(morphology_metrics.read_text(encoding="utf-8"))
    yield


app = FastAPI(title="TilFix AI", version="1.0", lifespan=lifespan)


class CorrectionRequest(BaseModel):
    text: str = Field(max_length=3500)
    model: Literal["baseline", "frequency", "character", "context", "no_trigram",
                   "no_character", "no_language_morphology"] = "context"


@app.get("/api/health")
def health():
    return {"status": "ok", "models": MODELS, "labels": LABELS}


@app.get("/api/metrics")
def metrics():
    return app.state.metrics


@app.post("/api/correct")
def correct(payload: CorrectionRequest):
    return app.state.corrector.correct(payload.text, payload.model)


if (ROOT / "frontend/dist").is_dir():
    app.mount("/", StaticFiles(directory=ROOT / "frontend/dist", html=True), name="frontend")
