"""
RentCast home source (free tier -> pay-as-you-go).

Provides median home value + avg long-term rent, and a comps sample for a
realistic median purchase price + spread. If live listings can't be obtained,
falls back to an AVM estimate labeled ESTIMATED (not actual).
"""

from __future__ import annotations

from typing import Dict

from ..provenance import Field, estimated, missing, ok
from . import mock_data
from .base import HomeSource


class MockRentCast(HomeSource):
    def value_and_rent(self, name: str, state: str) -> Dict[str, Field]:
        c = mock_data.get_city(name, state)
        if not c:
            return {"median_home_value": missing(), "avg_long_term_rent": missing()}
        src = "RentCast (mock)"
        return {
            "median_home_value": ok(c["median_home_value"], src),
            "avg_long_term_rent": ok(c["avg_long_term_rent"], src),
        }

    def comps(self, name: str, state: str) -> Dict[str, Field]:
        c = mock_data.get_city(name, state)
        if not c:
            return {"median_price": missing(), "candidate_prices": missing()}

        median = c["median_list"]
        # A spread of candidate buy prices around the median.
        spread = [
            round(median * m) for m in (0.85, 0.92, 1.0, 1.08, 1.15)
        ]

        if c.get("comps_estimated"):
            # No live listings -> AVM fallback. Labeled ESTIMATED, not actual.
            return {
                "median_price": estimated(
                    median, "RentCast AVM (mock)",
                    note="no live listings; AVM value estimate used",
                ),
                "candidate_prices": estimated(
                    spread, "RentCast AVM (mock)",
                    note="modeled spread around AVM",
                ),
            }
        return {
            "median_price": ok(
                median, "RentCast listings (mock)",
                note="median of sampled for-sale listings",
            ),
            "candidate_prices": ok(
                spread, "RentCast listings (mock)",
                note="sampled for-sale listing prices",
            ),
        }


class RealRentCast(HomeSource):
    """Phase 3 — wire RentCast /listings and /avm endpoints here."""

    BASE_URL = "https://api.rentcast.io/v1"

    def __init__(self, api_key: str):
        self.api_key = api_key

    def value_and_rent(self, name: str, state: str) -> Dict[str, Field]:
        raise NotImplementedError("RealRentCast is wired in Phase 3")

    def comps(self, name: str, state: str) -> Dict[str, Field]:
        raise NotImplementedError("RealRentCast is wired in Phase 3")
