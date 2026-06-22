"""
Runtime settings derived from environment (.env).

Separate from config.py (which holds modeling assumptions). This is about HOW
the engine runs: mock vs real per source, keys, spend cap, schedule, db path.
"""

from __future__ import annotations

import os
from pathlib import Path


def _load_dotenv() -> None:
    """Minimal .env loader (no dependency). Looks at repo .env then backend/.env."""
    here = Path(__file__).resolve()
    candidates = [
        here.parents[2] / ".env",  # repo root
        here.parents[1] / ".env",  # backend/
    ]
    for path in candidates:
        if not path.exists():
            continue
        for line in path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            key, val = key.strip(), val.strip()
            # Don't clobber a value already set in the real environment.
            os.environ.setdefault(key, val)


_load_dotenv()


def _bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


MOCK_DATA = _bool("MOCK_DATA", True)


def source_is_mock(source: str) -> bool:
    """Per-source mock flag. Falls back to the master MOCK_DATA switch.

    source in {"census", "airroi", "rentcast", "llm"}
    """
    override = os.environ.get(f"MOCK_{source.upper()}")
    if override is None or override == "":
        return MOCK_DATA
    return override.strip().lower() in ("1", "true", "yes", "on")


CENSUS_API_KEY = os.environ.get("CENSUS_API_KEY", "")
AIRROI_API_KEY = os.environ.get("AIRROI_API_KEY", "")
RENTCAST_API_KEY = os.environ.get("RENTCAST_API_KEY", "")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")

MONTHLY_SPEND_CAP = float(os.environ.get("MONTHLY_SPEND_CAP", "50") or 50)
NIGHTLY_HOUR = int(os.environ.get("NIGHTLY_HOUR", "3") or 3)
NIGHTLY_MINUTE = int(os.environ.get("NIGHTLY_MINUTE", "0") or 0)

# DB lives in backend/ regardless of CWD.
_DB_NAME = os.environ.get("DB_PATH", "str_engine.sqlite")
DB_PATH = str((Path(__file__).resolve().parents[1] / _DB_NAME).resolve())

# Estimated cost per paid API call (USD), for the spend log. Modeled estimates.
CALL_COSTS = {
    "airroi": 0.01,
    "rentcast": 0.01,
    "llm": 0.02,  # discovery + per-city summary, rough
    "census": 0.0,  # free
}
