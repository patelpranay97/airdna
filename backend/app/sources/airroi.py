"""
AirROI STR source (paid, ~$0.01/call).

We deliberately do NOT use AirDNA (enterprise-only).

Phase 2: MockAirROI only.
Phase 3: complete RealAirROI against live responses. The auth/endpoint shape is
captured from the user's working curl; the response->Field mapping is left as a
TODO to be filled in while looking at a real payload (mapping from memory would
violate the anti-hallucination rules).
"""

from __future__ import annotations

from typing import Dict

from ..provenance import Field, missing, ok
from . import mock_data
from .base import STRSource


class MockAirROI(STRSource):
    def metrics(self, name: str, state: str) -> Dict[str, Field]:
        c = mock_data.get_city(name, state)
        if not c or c.get("airroi_missing") or c.get("adr_high") is None:
            # Demonstrates null-handling: no STR data -> all MISSING, never guessed.
            return {
                "adr_high": missing("AirROI returned no comps for this market"),
                "adr_low": missing(),
                "occ_high": missing(),
                "occ_low": missing(),
                "monthly_revenue": missing(),
                "days_high": missing(),
                "market_type": missing(),
                "seasonality": missing(),
            }
        src = "AirROI (mock)"
        annual_rev = (
            c["adr_high"] * c["occ_high"] * c["days_high"]
            + c["adr_low"] * c["occ_low"] * (365 - c["days_high"])
        )
        return {
            "adr_high": ok(c["adr_high"], src),
            "adr_low": ok(c["adr_low"], src),
            "occ_high": ok(c["occ_high"], src),
            "occ_low": ok(c["occ_low"], src),
            "monthly_revenue": ok(round(annual_rev / 12, 2), src),
            "days_high": ok(c["days_high"], src),
            "market_type": ok(c["market_type"], src),
            "seasonality": ok(c["seasonality"], src),
        }


class RealAirROI(STRSource):
    """Phase 3. Auth confirmed via:
        GET https://api.airroi.com/listings?id=...
        headers: x-api-key: <AIRROI_API_KEY>, Content-Type: application/json
    """

    BASE_URL = "https://api.airroi.com"

    def __init__(self, api_key: str):
        self.api_key = api_key

    def _headers(self) -> dict:
        return {"x-api-key": self.api_key, "Content-Type": "application/json"}

    def metrics(self, name: str, state: str) -> Dict[str, Field]:
        # TODO(phase3): call the market/metrics endpoint, then map real response
        # fields to adr_high/low, occ_high/low, monthly_revenue, days_high,
        # market_type, seasonality. Verify field names against a live payload
        # before trusting them. Anything absent -> Field(status=MISSING).
        raise NotImplementedError("RealAirROI mapping is completed in Phase 3")
