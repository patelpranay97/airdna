"""
Hermetic unit tests for RealCensus name/state logic (no network).

The network paths are exercised by `python -m app.verify_census` against the
live API; here we lock down the pure logic that decides matches.
"""

from app.sources.census import STATE_FIPS, RealCensus, _normalize


def test_normalize_strips_trailing_type_word():
    assert _normalize("Gulf Shores city") == "gulf shores"
    assert _normalize("Hot Springs town") == "hot springs"
    assert _normalize("Some Place CDP") == "some place"
    assert _normalize("Juneau city and borough") == "juneau city and"  # only last token


def test_normalize_preserves_midname_city():
    # The 'City' in the middle must survive; only a trailing type word is removed.
    assert _normalize("Panama City Beach city") == "panama city beach"
    assert _normalize("Panama City") == "panama"  # trailing 'city' is a type word


def test_state_fips_coverage():
    # 50 states + DC at minimum.
    assert len(STATE_FIPS) >= 51
    assert STATE_FIPS["AL"] == "01"
    assert STATE_FIPS["CA"] == "06"
    assert STATE_FIPS["OK"] == "40"


def test_unknown_state_rejected_without_network():
    c = RealCensus(api_key="dummy")
    # 'XX' is not a real state -> rejected before any HTTP call.
    assert c.validate_place("Faketon", "XX") is None


def test_missing_key_raises_on_fetch():
    import pytest

    c = RealCensus(api_key="")
    with pytest.raises(RuntimeError):
        c._fetch_places("01", 2023)
