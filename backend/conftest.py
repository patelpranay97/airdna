import os
import sys

# Make the `app` package importable when running pytest from backend/.
sys.path.insert(0, os.path.dirname(__file__))

import pytest


@pytest.fixture(autouse=True)
def _force_mock_sources(monkeypatch):
    """Tests must be hermetic: never hit a real API regardless of .env.

    .env may set MOCK_CENSUS=false (Phase 3); strip per-source overrides and
    force the master mock switch so every source resolves to mock in tests."""
    from app import settings

    for src in ("CENSUS", "AIRROI", "RENTCAST", "LLM"):
        monkeypatch.delenv(f"MOCK_{src}", raising=False)
    monkeypatch.setattr(settings, "MOCK_DATA", True)
