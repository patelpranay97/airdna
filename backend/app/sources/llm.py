"""
LLM source (Anthropic, paid).

Two jobs ONLY, per the anti-hallucination rules:
  1. discover() — find candidate CITY NAMES from the web (no metrics).
  2. summarize() — grounded narrative (draws, ideal guest, is-growing,
     STR regulation, seasonality) built ONLY from fetched page text, returning
     the source URL(s). No URL -> UNVERIFIED. Can't verify -> MISSING.

The LLM never produces a number that feeds the formula or verdict.
"""

from __future__ import annotations

from typing import Dict, List

from ..provenance import Field, missing, ok, unverified
from . import mock_data
from .base import LLMSource


class MockLLM(LLMSource):
    def discover(self, limit: int) -> List[dict]:
        # Returns names only (+ where it read them). Includes a couple of bogus
        # names so the Census validation step has something to reject.
        return list(mock_data.DISCOVERY_CANDIDATES)[: limit + 2]

    def summarize(self, name: str, state: str) -> Dict[str, Field]:
        c = mock_data.get_city(name, state)
        if not c:
            return {
                "str_regulation": missing(),
                "draws": missing(),
                "ideal_guest": missing(),
                "is_growing": missing(),
                "seasonality_narrative": missing(),
            }

        reg_url = mock_data.regulation_source_url(name, state)
        if reg_url:
            regulation = ok(c["regulation"], reg_url,
                            note="summarized from fetched ordinance page")
        else:
            # No source page found -> never asserted as fact.
            regulation = unverified(
                c.get("regulation"),
                note="no ordinance page found; treat as unverified",
            )

        general_url = (
            f"https://example.com/{name.lower().replace(' ', '-')}-{state.lower()}"
            "-travel-guide"
        )

        draws = (
            ok(c["draws"], general_url) if c.get("draws") else missing()
        )
        ideal_guest = (
            ok(c["ideal_guest"], general_url) if c.get("ideal_guest") else missing()
        )
        is_growing = (
            ok(c["is_growing"], general_url) if c.get("is_growing") is not None
            else missing()
        )
        seasonality_narrative = (
            ok(c["seasonality"], general_url) if c.get("seasonality") else missing()
        )

        return {
            "str_regulation": regulation,
            "draws": draws,
            "ideal_guest": ideal_guest,
            "is_growing": is_growing,
            "seasonality_narrative": seasonality_narrative,
        }


class RealLLM(LLMSource):
    """Phase 3 — Anthropic API + web search/fetch.

    Discovery: web search for "best Airbnb markets" / migration reports, read
    pages, return deduped candidate names. Summarize: fetch specific pages, pass
    their TEXT to the model, instruct it to return null when unsupported, and
    require source URLs. Model id: claude-* (latest available).
    """

    def __init__(self, api_key: str):
        self.api_key = api_key

    def discover(self, limit: int) -> List[dict]:
        raise NotImplementedError("RealLLM is wired in Phase 3")

    def summarize(self, name: str, state: str) -> Dict[str, Field]:
        raise NotImplementedError("RealLLM is wired in Phase 3")
