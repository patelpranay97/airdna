"""
FastAPI app: serves the dashboard's data + the "Run discovery now" trigger +
the settings panel, and starts the nightly scheduler.
"""

from __future__ import annotations

import dataclasses
from contextlib import asynccontextmanager
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from . import db, settings, spend
from .config import DealModelConfig, MarketModelConfig, PREFILTER, SCORING_WEIGHTS
from .pipeline import run_pipeline
from .scheduler import next_run_time, start_scheduler
from .sources.factory import source_modes


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    start_scheduler()
    yield


app = FastAPI(title="STR Discovery Engine", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # local-only tool
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------------------------------- #
@app.get("/api/health")
def health() -> Dict[str, Any]:
    return {
        "ok": True,
        "mock_data": settings.MOCK_DATA,
        "source_modes": source_modes(),
        "next_nightly_run": next_run_time(),
    }


@app.get("/api/results")
def results():
    rows = db.list_results()
    out = []
    for r in rows:
        out.append({
            "city_name": r["city_name"], "state": r["state"],
            "tested_at": r["tested_at"], "verdict": r["verdict"],
            "score": r["score"], "confidence": r["confidence"],
            "confidence_flag": r["confidence_flag"], "max_price": r["max_price"],
            "median_price": r["median_price"], "headline": r["headline"],
            "market_type": _field_value(r, "market_type"),
            "regulation": _field_value(r, "str_regulation"),
        })
    return out


def _field_value(row, key):
    f = row.get("data", {}).get("fields", {}).get(key)
    return f.get("value") if f else None


@app.get("/api/results/{state}/{city}")
def result_detail(state: str, city: str):
    r = db.get_result(city, state)
    if not r:
        raise HTTPException(status_code=404, detail="city not tested yet")
    return r


@app.post("/api/run")
def run_now():
    """Trigger a discovery run on-demand. Mock runs are near-instant."""
    summary = run_pipeline(trigger="manual")
    return summary


@app.get("/api/runs")
def runs():
    return db.list_runs()


@app.get("/api/spend")
def spend_summary():
    return spend.summary()


# ---- settings ------------------------------------------------------------- #
def _effective_settings() -> Dict[str, Any]:
    prefilter = {**PREFILTER, **(db.get_setting("prefilter") or {})}
    weights = {**SCORING_WEIGHTS, **(db.get_setting("scoring_weights") or {})}
    deal = {**dataclasses.asdict(DealModelConfig()), **(db.get_setting("deal_model") or {})}
    market = {**dataclasses.asdict(MarketModelConfig()),
              **(db.get_setting("market_model") or {})}
    return {"prefilter": prefilter, "scoring_weights": weights,
            "deal_model": deal, "market_model": market}


@app.get("/api/settings")
def get_settings():
    return _effective_settings()


class SettingsUpdate(BaseModel):
    prefilter: Optional[Dict[str, Any]] = None
    scoring_weights: Optional[Dict[str, float]] = None
    deal_model: Optional[Dict[str, Any]] = None
    market_model: Optional[Dict[str, Any]] = None


@app.put("/api/settings")
def update_settings(update: SettingsUpdate):
    for key in ("prefilter", "scoring_weights", "deal_model", "market_model"):
        val = getattr(update, key)
        if val is not None:
            db.set_setting(key, val)
    return _effective_settings()
