"""
Source interfaces. Every external data source implements one of these so it can
be swapped (mock <-> real) without touching the pipeline.

Each method returns provenance-wrapped `Field`s (or lists of candidates), never
bare numbers, so the anti-hallucination rules are enforced at the boundary.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict, List, Optional

from ..provenance import Field


class CensusSource(ABC):
    name = "census"

    @abstractmethod
    def validate_place(self, name: str, state: str) -> Optional[str]:
        """Return a census place id if the place exists, else None.

        This is the cheap, free guard that drops hallucinated/malformed city
        names before any paid call."""

    @abstractmethod
    def demographics(self, name: str, state: str) -> Dict[str, Field]:
        """Return {'population': Field, 'population_growth': Field}."""


class STRSource(ABC):
    name = "airroi"

    @abstractmethod
    def metrics(self, name: str, state: str) -> Dict[str, Field]:
        """ADR/occupancy (high+low), monthly_revenue, days_high, market_type,
        seasonality narrative. Missing data -> Field(status=MISSING)."""


class HomeSource(ABC):
    name = "rentcast"

    @abstractmethod
    def value_and_rent(self, name: str, state: str) -> Dict[str, Field]:
        """{'median_home_value': Field, 'avg_long_term_rent': Field}."""

    @abstractmethod
    def comps(self, name: str, state: str) -> Dict[str, Field]:
        """Sample of for-sale listings -> {'median_price': Field,
        'candidate_prices': Field}. Falls back to AVM (ESTIMATED) if no
        listings are available."""


class LLMSource(ABC):
    name = "llm"

    @abstractmethod
    def discover(self, limit: int) -> List[dict]:
        """Return candidate dicts: {name, state, source_url}. Names only — no
        metrics. The LLM never supplies numbers."""

    @abstractmethod
    def summarize(self, name: str, state: str) -> Dict[str, Field]:
        """Grounded narrative from fetched pages: draws, ideal_guest,
        is_growing, str_regulation, seasonality_narrative. Each Field carries a
        source URL, or is UNVERIFIED (no URL) / MISSING (couldn't verify)."""
