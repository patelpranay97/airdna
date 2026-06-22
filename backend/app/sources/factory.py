"""
Source factory. Picks mock vs real per source based on settings, so the
pipeline never knows or cares which it's talking to.
"""

from __future__ import annotations

from .. import settings
from .airroi import MockAirROI, RealAirROI
from .base import CensusSource, HomeSource, LLMSource, STRSource
from .census import MockCensus, RealCensus
from .llm import MockLLM, RealLLM
from .rentcast import MockRentCast, RealRentCast


def get_census() -> CensusSource:
    if settings.source_is_mock("census"):
        return MockCensus()
    return RealCensus(settings.CENSUS_API_KEY)


def get_str() -> STRSource:
    if settings.source_is_mock("airroi"):
        return MockAirROI()
    return RealAirROI(settings.AIRROI_API_KEY)


def get_home() -> HomeSource:
    if settings.source_is_mock("rentcast"):
        return MockRentCast()
    return RealRentCast(settings.RENTCAST_API_KEY)


def get_llm() -> LLMSource:
    if settings.source_is_mock("llm"):
        return MockLLM()
    return RealLLM(settings.ANTHROPIC_API_KEY)


def source_modes() -> dict:
    return {
        "census": "mock" if settings.source_is_mock("census") else "real",
        "airroi": "mock" if settings.source_is_mock("airroi") else "real",
        "rentcast": "mock" if settings.source_is_mock("rentcast") else "real",
        "llm": "mock" if settings.source_is_mock("llm") else "real",
    }
