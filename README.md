# STR Discovery Engine

Autonomous short-term-rental market discovery. It finds candidate cities from the
web on a nightly schedule, tests each against a **1% cash-flow rule** using real
market data, and posts ranked results to a dashboard you review. You do not give
it cities — it finds them itself.

**Status: Phase 2 complete.** The entire pipeline + dashboard run end-to-end on
**mock data** with zero API keys and zero cost. Real APIs are wired in Phase 3.

---

## Anti-hallucination design (the whole point)

A tool that autonomously says "this city PASSES" must never rest a verdict on a
made-up number. Six rules are enforced in code:

1. **Numbers come from APIs, never the LLM.** Every value that feeds the formula
   or verdict (ADR, occupancy, revenue, price, rent, tax, population, growth)
   originates from a named source. See `app/sources/`. The LLM never supplies a
   number.
2. **The LLM only discovers + summarizes grounded content**, and must return the
   source URL(s) it used. No URL → the field is stored `unverified`, never asserted.
3. **"Unknown" is a valid answer.** Missing data → `Field(status=MISSING)`; the
   city is flagged incomplete. Nothing is guessed to fill a gap.
4. **City names are validated against Census** before any paid call — hallucinated
   or malformed names are dropped (`MockCensus.validate_place`, the `Faketon`/
   `Lake Notreal` test cases).
5. **Every stored field carries provenance** — source API name, source URL, or
   "modeled assumption" — surfaced on the dashboard (`app/provenance.py`).
6. **Each city gets a data-confidence score.** A PASS resting on weak/unverified
   data is **flagged**, not presented clean. A verdict missing a verdict-critical
   field (ADR / occupancy / median price) becomes **INCOMPLETE**, not PASS/FAIL.

## Architecture

```
backend/                       FastAPI + APScheduler + SQLite (raw sqlite3)
  app/
    deal_math.py               Phase 1: pure deal math + iterative 1% max-price solver
    config.py                  Modeled assumptions: deal model, market model, weights
    settings.py                Runtime env (.env): MOCK flags, keys, spend cap, schedule
    provenance.py              Field(value, source, status) + confidence scoring
    db.py                      SQLite: cities_seen, results, runs, spend_log, settings
    spend.py                   Estimated spend log + hard monthly cap
    scoring.py                 Weighted 0-100 scoring (normalized per metric)
    pipeline.py                discover→validate→prefilter→gather→comps→formula→score→store
    scheduler.py               Nightly APScheduler job
    main.py                    REST API
    seed.py                    Seeds the dashboard with a populated ranked list
    sources/
      base.py                  Source interfaces (swappable)
      factory.py               Picks mock vs real per source from settings
      mock_data.py             One source of truth for all mock sources
      census.py airroi.py rentcast.py llm.py   Mock impls + Phase-3 real stubs
  tests/                       26 tests (deal math + pipeline guard rails)
frontend/                      React + Vite + Tailwind dashboard
.env.example                   Copy to .env
```

Every data source is a swappable module behind a clean interface. `MOCK_DATA=true`
(default) runs everything on fake data; per-source flags (`MOCK_AIRROI=false`,
etc.) let Phase 3 flip on one real source at a time.

## The 1% test

For each surviving city the engine models a representative whole-home deal using
the city's STR averages (income) plus a modeled expense stack, then finds the
**maximum purchase price that still hits the 1% rule** by iterating — the mortgage
is recomputed at every candidate price (it scales with price), *not* the naive
`monthly_net / 0.01`. A city "works" if that max price is at or above the local
median listing price:

> "In {city}, buy under ${max_price} to hit 1% — local median is ${median}."

---

## Setup & run

### Backend

```bash
cd backend
python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt

# Seed the dashboard with a populated ranked list (mock, free, instant)
./.venv/bin/python -m app.seed

# Run the API + nightly scheduler
./.venv/bin/python -m uvicorn app.main:app --reload --port 8000
```

API is at http://localhost:8000 (e.g. `GET /api/results`, `POST /api/run`).

### Frontend

```bash
cd frontend
npm install
npm run dev          # http://localhost:5173 (proxies /api -> :8000)
```

Open the dashboard, click **Run discovery now**, click a city to expand its full
detail — every field with its provenance, the comps, the source links, and the
exact deal math behind the verdict.

### Tests

```bash
cd backend
./.venv/bin/python -m pytest -q          # 26 passed
./.venv/bin/python solver_demo.py        # Phase-1 check case + solver
```

## Configuration (`.env`)

| Var | Meaning |
|---|---|
| `MOCK_DATA` | `true` (default) = everything mock, zero keys/cost |
| `MOCK_CENSUS` / `MOCK_AIRROI` / `MOCK_RENTCAST` / `MOCK_LLM` | per-source override for Phase 3 |
| `CENSUS_API_KEY` / `AIRROI_API_KEY` / `RENTCAST_API_KEY` / `ANTHROPIC_API_KEY` | keys (only when a source is real) |
| `MONTHLY_SPEND_CAP` | hard USD cap; paid calls pause when hit (default 50) |
| `NIGHTLY_HOUR` / `NIGHTLY_MINUTE` | when the nightly job runs (default 03:00) |
| `DB_PATH` | SQLite filename (default `str_engine.sqlite`) |

`.env` is gitignored. Copy `.env.example` to `.env` to start.

### Nightly job
APScheduler runs the pipeline daily at `NIGHTLY_HOUR:NIGHTLY_MINUTE` while the
API process is up. On mock data it's free; on real data it respects the spend cap.

## Cost & safety

- Default budget target: **< $50/mo**, enforced by a hard monthly cap.
- Spend is estimated per call, logged to `spend_log`, shown as a running monthly
  total on the dashboard, and **pauses paid calls** when the cap is hit (the run
  continues in degraded mode, marking fields MISSING rather than guessing).
- AirROI is used for STR metrics (~$0.01/call). **AirDNA is deliberately not used**
  (enterprise-only).

## Phase status

- **Phase 1 — deal math** ✅ pure formula + iterative max-price solver + tests.
- **Phase 2 — pipeline on mock data** ✅ full pipeline, dashboard, scheduler, seed,
  provenance/confidence/null-handling, spend cap.
- **Phase 3 — real APIs** ⏳ wire Census (free) first, then RentCast, AirROI,
  Anthropic one at a time. Real-source stubs (`Real*` classes) mark exactly where.
  The AirROI key is already in `.env`; field mappings get verified against live
  payloads (not guessed) when that source is switched on.
