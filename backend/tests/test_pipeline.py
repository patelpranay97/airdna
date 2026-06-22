"""
Pipeline + anti-hallucination integration tests (all on mock data).

These assert the guard rails actually fire end to end:
  * hallucinated/malformed city names are dropped at Census validation
  * a market with no STR data yields verdict INCOMPLETE, never a guessed PASS/FAIL
  * a PASS/FAIL still computes; verdict matches the deal math
  * unverified LLM fields lower confidence
  * AVM-fallback comps are labeled ESTIMATED, not actual
"""

import os
import tempfile

import pytest

from app import db, settings


@pytest.fixture()
def temp_db(monkeypatch):
    fd, path = tempfile.mkstemp(suffix=".sqlite")
    os.close(fd)
    monkeypatch.setattr(settings, "DB_PATH", path)
    db.init_db()
    yield path
    os.remove(path)


PERMISSIVE = {
    "prefilter": {
        "min_population": 1000,
        "require_positive_growth": False,
        "candidates_per_run": 30,
    }
}


def _run(temp_db):
    from app.pipeline import run_pipeline

    return run_pipeline(trigger="test", overrides=PERMISSIVE)


def test_fake_cities_dropped_by_census(temp_db):
    _run(temp_db)
    seen = {(c["name"], c["state"]) for c in db.list_cities_seen()}
    # Bogus discovery names must never make it into cities_seen.
    assert ("Faketon", "XX") not in seen
    assert ("Lake Notreal", "CA") not in seen
    # Real ones do.
    assert ("Gulf Shores", "AL") in seen


def test_summary_counts(temp_db):
    summary = _run(temp_db)
    # 16 real + 2 bogus discovered; 2 dropped at validation.
    assert summary["candidates"] == 18
    assert summary["tested"] == 16
    assert summary["passed"] >= 1


def test_detroit_is_incomplete_not_guessed(temp_db):
    _run(temp_db)
    r = db.get_result("Detroit", "MI")
    assert r is not None
    assert r["verdict"] == "INCOMPLETE"
    assert r["confidence_flag"] == "flagged"
    assert r["data"]["deal"] is None  # no deal math on incomplete data
    # STR fields are MISSING, not filled in.
    assert r["data"]["fields"]["adr_high"]["status"] == "missing"


def test_verdict_matches_math(temp_db):
    _run(temp_db)
    for r in db.list_results():
        deal = r["data"]["deal"]
        if r["verdict"] in ("PASS", "FAIL"):
            assert deal is not None
            expect = "PASS" if deal["passes_one_pct"] else "FAIL"
            assert r["verdict"] == expect


def test_unverified_regulation_lowers_confidence(temp_db):
    _run(temp_db)
    branson = db.get_result("Branson", "MO")
    assert branson["data"]["fields"]["str_regulation"]["status"] == "unverified"
    # Lower than a fully-verified peer.
    gulf = db.get_result("Gulf Shores", "AL")
    assert branson["confidence"] < gulf["confidence"]


def test_estimated_comps_labeled(temp_db):
    _run(temp_db)
    sev = db.get_result("Sevierville", "TN")
    assert sev["data"]["fields"]["median_price"]["status"] == "estimated"


def test_pass_headline_and_max_price(temp_db):
    _run(temp_db)
    passes = [r for r in db.list_results() if r["verdict"] == "PASS"]
    assert passes
    for r in passes:
        # A PASS means the deal hits 1% at the local median -> max_price >= median.
        assert r["max_price"] >= r["median_price"] - 1.0
        assert "hit 1%" in r["headline"]


def test_mock_run_is_free(temp_db):
    summary = _run(temp_db)
    assert summary["est_cost"] == 0.0
    assert summary["paused"] is False
