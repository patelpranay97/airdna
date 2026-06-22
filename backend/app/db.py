"""
SQLite storage. Raw sqlite3 (no ORM) to keep dependencies light.

Tables:
  cities_seen  — every city ever discovered (so we don't re-test constantly)
  results      — one row per tested city (latest test); full detail in `data` JSON
  runs         — pipeline run history
  spend_log    — per-call estimated spend (for monthly cap + dashboard total)
  settings     — editable settings (thresholds, deal model, weights)
"""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from typing import Any, Dict, Iterator, List, Optional

from . import settings


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(settings.DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS cities_seen (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                state TEXT NOT NULL,
                census_place_id TEXT,
                first_seen TEXT NOT NULL,
                last_tested TEXT,
                discovery_source TEXT,
                UNIQUE(name, state)
            );

            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                city_name TEXT NOT NULL,
                state TEXT NOT NULL,
                tested_at TEXT NOT NULL,
                verdict TEXT NOT NULL,          -- PASS / FAIL / INCOMPLETE
                score REAL,
                confidence REAL,
                confidence_flag TEXT,           -- clean / flagged
                max_price REAL,
                median_price REAL,
                headline TEXT,
                data TEXT NOT NULL,             -- full nested JSON
                UNIQUE(city_name, state)
            );

            CREATE TABLE IF NOT EXISTS runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                started_at TEXT NOT NULL,
                finished_at TEXT,
                status TEXT NOT NULL,           -- running / done / error / paused
                trigger TEXT,                   -- nightly / manual / seed
                candidates INTEGER DEFAULT 0,
                tested INTEGER DEFAULT 0,
                passed INTEGER DEFAULT 0,
                est_cost REAL DEFAULT 0,
                log TEXT
            );

            CREATE TABLE IF NOT EXISTS spend_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id INTEGER,
                ts TEXT NOT NULL,
                source TEXT NOT NULL,
                calls INTEGER NOT NULL,
                est_cost REAL NOT NULL,
                month TEXT NOT NULL              -- YYYY-MM for cap accounting
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )


# --------------------------------------------------------------------------- #
# cities_seen
# --------------------------------------------------------------------------- #
def upsert_city_seen(name: str, state: str, now: str, discovery_source: str,
                     census_place_id: Optional[str] = None) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO cities_seen (name, state, census_place_id, first_seen, discovery_source)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(name, state) DO UPDATE SET
                census_place_id = COALESCE(excluded.census_place_id, cities_seen.census_place_id)
            """,
            (name, state, census_place_id, now, discovery_source),
        )


def mark_tested(name: str, state: str, now: str) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE cities_seen SET last_tested = ? WHERE name = ? AND state = ?",
            (now, name, state),
        )


def list_cities_seen() -> List[Dict[str, Any]]:
    with get_conn() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM cities_seen")]


# --------------------------------------------------------------------------- #
# results
# --------------------------------------------------------------------------- #
def upsert_result(row: Dict[str, Any]) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO results
                (city_name, state, tested_at, verdict, score, confidence,
                 confidence_flag, max_price, median_price, headline, data)
            VALUES
                (:city_name, :state, :tested_at, :verdict, :score, :confidence,
                 :confidence_flag, :max_price, :median_price, :headline, :data)
            ON CONFLICT(city_name, state) DO UPDATE SET
                tested_at=excluded.tested_at, verdict=excluded.verdict,
                score=excluded.score, confidence=excluded.confidence,
                confidence_flag=excluded.confidence_flag, max_price=excluded.max_price,
                median_price=excluded.median_price, headline=excluded.headline,
                data=excluded.data
            """,
            {**row, "data": json.dumps(row["data"])},
        )


def list_results() -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM results ORDER BY score DESC").fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["data"] = json.loads(d["data"])
        out.append(d)
    return out


def get_result(city_name: str, state: str) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        r = conn.execute(
            "SELECT * FROM results WHERE city_name=? AND state=?", (city_name, state)
        ).fetchone()
    if not r:
        return None
    d = dict(r)
    d["data"] = json.loads(d["data"])
    return d


# --------------------------------------------------------------------------- #
# runs
# --------------------------------------------------------------------------- #
def start_run(now: str, trigger: str) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO runs (started_at, status, trigger) VALUES (?, 'running', ?)",
            (now, trigger),
        )
        return cur.lastrowid


def finish_run(run_id: int, now: str, status: str, *, candidates: int, tested: int,
               passed: int, est_cost: float, log: str) -> None:
    with get_conn() as conn:
        conn.execute(
            """UPDATE runs SET finished_at=?, status=?, candidates=?, tested=?,
                 passed=?, est_cost=?, log=? WHERE id=?""",
            (now, status, candidates, tested, passed, est_cost, log, run_id),
        )


def list_runs(limit: int = 20) -> List[Dict[str, Any]]:
    with get_conn() as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM runs ORDER BY id DESC LIMIT ?", (limit,))]


# --------------------------------------------------------------------------- #
# spend
# --------------------------------------------------------------------------- #
def log_spend(run_id: Optional[int], now: str, source: str, calls: int,
              est_cost: float, month: str) -> None:
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO spend_log (run_id, ts, source, calls, est_cost, month)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (run_id, now, source, calls, est_cost, month),
        )


def month_spend(month: str) -> float:
    with get_conn() as conn:
        r = conn.execute(
            "SELECT COALESCE(SUM(est_cost), 0) AS s FROM spend_log WHERE month=?",
            (month,),
        ).fetchone()
    return float(r["s"])


def spend_breakdown(month: str) -> List[Dict[str, Any]]:
    with get_conn() as conn:
        return [dict(r) for r in conn.execute(
            """SELECT source, SUM(calls) AS calls, SUM(est_cost) AS est_cost
               FROM spend_log WHERE month=? GROUP BY source""", (month,))]


# --------------------------------------------------------------------------- #
# settings
# --------------------------------------------------------------------------- #
def set_setting(key: str, value: Any) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, json.dumps(value)),
        )


def get_setting(key: str, default: Any = None) -> Any:
    with get_conn() as conn:
        r = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return json.loads(r["value"]) if r else default


def all_settings() -> Dict[str, Any]:
    with get_conn() as conn:
        rows = conn.execute("SELECT key, value FROM settings").fetchall()
    return {r["key"]: json.loads(r["value"]) for r in rows}
