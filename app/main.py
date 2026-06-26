"""FastAPI portal for JEE institute & branch recommendations.

Endpoints
  GET  /              -> the candidate-facing web portal
  GET  /api/meta      -> dropdown data (states, interests, dataset stats)
  POST /api/recommend -> ranked recommendations for a candidate
  GET  /health        -> liveness probe
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, model_validator

from .data_loader import load_options, CATEGORY_KEYWORDS
from .recommender import Candidate, recommend
from .states import INDIAN_STATES

BASE = Path(__file__).resolve().parent.parent
STATIC = BASE / "static"

app = FastAPI(
    title="JEE Institute & Branch Recommender",
    description="Open-source pipeline suggesting IIT/NIT/IIIT/GFTI options from "
                "JEE 2025 cutoffs, tailored to a candidate's rank and interests.",
    version="1.0.0",
)

INTERESTS = [
    {"key": "coding", "label": "Coding / Software / AI"},
    {"key": "circuit", "label": "Electronics / Hardware"},
    {"key": "core", "label": "Core engineering (Mech/Civil/Chem...)"},
    {"key": "research", "label": "Research / Science (dual degrees)"},
    {"key": "mba", "label": "Management / MBA path"},
    {"key": "interdisciplinary", "label": "Interdisciplinary / emerging fields"},
    {"key": "undecided", "label": "Undecided / open to suggestions"},
]


class RecommendRequest(BaseModel):
    advanced_rank: int | None = Field(
        None, ge=1, description="JEE Advanced (CRL) rank — for IIT options")
    mains_rank: int | None = Field(
        None, ge=1, description="JEE Mains (CRL) rank — for NIT/IIIT/GFTI options")
    gender: str = Field("Male", description="Male | Female | Other")
    home_state: str | None = Field(None, description="Candidate's home state")
    interests: list[str] = Field(default_factory=list)
    limit: int = Field(60, ge=1, le=300)

    @model_validator(mode="after")
    def at_least_one_rank(self):
        if self.advanced_rank is None and self.mains_rank is None:
            raise ValueError("Provide at least one of advanced_rank or mains_rank.")
        return self


@app.get("/health")
def health():
    return {"status": "ok", "records": len(load_options())}


@app.get("/api/meta")
def meta():
    opts = load_options()
    by_type: dict[str, set] = {}
    for o in opts:
        by_type.setdefault(o.institute_type, set()).add(o.institute)
    return {
        "states": INDIAN_STATES,
        "interests": INTERESTS,
        "genders": ["Male", "Female", "Other"],
        "stats": {
            "total_rows": len(opts),
            "institutes": sum(len(v) for v in by_type.values()),
            "by_type": {k: len(v) for k, v in sorted(by_type.items())},
            "note": "2025 data contains OPEN (general) category seats only.",
        },
        "categories": list(CATEGORY_KEYWORDS.keys()),
    }


@app.post("/api/recommend")
def api_recommend(req: RecommendRequest):
    cand = Candidate(
        advanced_rank=req.advanced_rank,
        mains_rank=req.mains_rank,
        gender=req.gender,
        home_state=req.home_state,
        interests=[i for i in req.interests if i],
    )
    return JSONResponse(recommend(cand, limit=req.limit))


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


# static assets (css/js live inline in index.html, but keep this for extensibility)
if STATIC.exists():
    app.mount("/static", StaticFiles(directory=STATIC), name="static")
