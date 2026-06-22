"""Census source (free). Population + growth, and the place-name validator."""

from __future__ import annotations

import logging
import time
from typing import Dict, Optional, Tuple

import httpx

from ..provenance import Field, missing, ok
from . import mock_data
from .base import CensusSource

log = logging.getLogger("str_engine.census")

# State/territory abbreviation -> Census FIPS code.
STATE_FIPS = {
    "AL": "01", "AK": "02", "AZ": "04", "AR": "05", "CA": "06", "CO": "08",
    "CT": "09", "DE": "10", "DC": "11", "FL": "12", "GA": "13", "HI": "15",
    "ID": "16", "IL": "17", "IN": "18", "IA": "19", "KS": "20", "KY": "21",
    "LA": "22", "ME": "23", "MD": "24", "MA": "25", "MI": "26", "MN": "27",
    "MS": "28", "MO": "29", "MT": "30", "NE": "31", "NV": "32", "NH": "33",
    "NJ": "34", "NM": "35", "NY": "36", "NC": "37", "ND": "38", "OH": "39",
    "OK": "40", "OR": "41", "PA": "42", "RI": "44", "SC": "45", "SD": "46",
    "TN": "47", "TX": "48", "UT": "49", "VT": "50", "VA": "51", "WA": "53",
    "WV": "54", "WI": "55", "WY": "56", "PR": "72",
}

# Trailing place-type words to strip when normalizing Census NAME / input names.
_PLACE_TYPES = (
    " city", " town", " village", " borough", " cdp", " municipality",
    " comunidad", " zona urbana", " (balance)",
)


class MockCensus(CensusSource):
    def validate_place(self, name: str, state: str) -> Optional[str]:
        if mock_data.is_real_place(name, state):
            # Fake but stable place id.
            return f"mock-{state}-{abs(hash((name, state))) % 100000:05d}"
        return None

    def demographics(self, name: str, state: str) -> Dict[str, Field]:
        c = mock_data.get_city(name, state)
        if not c:
            return {"population": missing(), "population_growth": missing()}
        src = "US Census ACS (mock)"
        return {
            "population": ok(c["population"], src),
            "population_growth": ok(c["growth"], src),
        }


def _normalize(name: str) -> str:
    """Normalize a place name for matching: lowercase, drop the trailing
    place-type word. 'Gulf Shores city' -> 'gulf shores'. Mid-name words like
    the 'City' in 'Panama City Beach' are preserved (only the last token goes)."""
    n = name.strip().lower()
    for suf in _PLACE_TYPES:
        if n.endswith(suf):
            return n[: -len(suf)].strip()
    return n


class RealCensus(CensusSource):
    """Live US Census ACS 5-year place data.

    * validate_place: confirms the place exists (real, free name validation).
    * demographics: total population (B01003_001E) from the newest vintage, plus
      a CAGR growth estimate vs an older vintage.

    The Census API requires an API key (free). Pass it via CENSUS_API_KEY.

    Response shape (verified against the live API): a JSON array whose first row
    is the header, e.g. ["NAME","B01003_001E","state","place"], followed by data
    rows like ["Gulf Shores city, Alabama","15014","01","31960"].
    """

    BASE = "https://api.census.gov/data"
    POP_VAR = "B01003_001E"
    NEW_VINTAGE = 2023
    OLD_VINTAGE = 2018  # 5-year span for CAGR
    TIMEOUT = 30.0
    RETRIES = 5  # Census bounces bursts to a 302 (missing_key.html); retry+backoff
    BACKOFF = 0.7  # seconds, multiplied by attempt number

    def __init__(self, api_key: str = ""):
        self.api_key = api_key
        # cache: (state_fips, vintage) -> {normalized_name: (place_fips, population)}
        self._cache: Dict[Tuple[str, int], Dict[str, Tuple[str, int]]] = {}

    def _fetch_places(self, state_fips: str, vintage: int) -> Dict[str, Tuple[str, int]]:
        key = (state_fips, vintage)
        if key in self._cache:
            return self._cache[key]
        if not self.api_key:
            raise RuntimeError(
                "CENSUS_API_KEY is required (Census API rejects keyless requests)"
            )
        url = f"{self.BASE}/{vintage}/acs/acs5"
        params = {
            "get": f"NAME,{self.POP_VAR}",
            "for": "place:*",
            "in": f"state:{state_fips}",
            "key": self.api_key,
        }
        # Do NOT follow redirects: a burst-induced 302 -> missing_key.html is a
        # transient rate-limit signal, not a real auth failure. Retry instead.
        rows = None
        last_err = ""
        for attempt in range(1, self.RETRIES + 1):
            resp = httpx.get(url, params=params, timeout=self.TIMEOUT,
                             follow_redirects=False)
            if resp.status_code == 200:
                try:
                    rows = resp.json()
                    break
                except ValueError as exc:
                    last_err = f"non-JSON 200 body: {exc}"
            elif resp.status_code in (301, 302, 429, 500, 502, 503):
                last_err = f"transient status {resp.status_code}"
            else:
                resp.raise_for_status()
                last_err = f"status {resp.status_code}"
            time.sleep(self.BACKOFF * attempt)
        if rows is None:
            raise RuntimeError(
                f"Census fetch failed after {self.RETRIES} attempts ({last_err})"
            )
        header, data = rows[0], rows[1:]
        i_name, i_pop = header.index("NAME"), header.index(self.POP_VAR)
        i_place = header.index("place")
        out: Dict[str, Tuple[str, int]] = {}
        for row in data:
            full_name = row[i_name]  # "Gulf Shores city, Alabama"
            short = full_name.split(",")[0]
            norm = _normalize(short)
            try:
                pop = int(row[i_pop])
            except (TypeError, ValueError):
                continue
            out[norm] = (row[i_place], pop)
        self._cache[key] = out
        return out

    def validate_place(self, name: str, state: str) -> Optional[str]:
        fips = STATE_FIPS.get(state.upper())
        if not fips:
            return None  # unknown state abbr -> not a real place (drops fakes)
        try:
            places = self._fetch_places(fips, self.NEW_VINTAGE)
        except Exception as exc:  # noqa: BLE001
            log.warning("census validate_place failed for %s, %s: %s", name, state, exc)
            return None
        hit = places.get(_normalize(name))
        return hit[0] if hit else None

    def demographics(self, name: str, state: str) -> Dict[str, Field]:
        fips = STATE_FIPS.get(state.upper())
        if not fips:
            return {"population": missing("unknown state"),
                    "population_growth": missing("unknown state")}
        src = f"US Census ACS5 {self.NEW_VINTAGE}"
        try:
            new = self._fetch_places(fips, self.NEW_VINTAGE)
        except Exception as exc:  # noqa: BLE001
            log.warning("census demographics failed for %s, %s: %s", name, state, exc)
            return {"population": missing("census fetch error"),
                    "population_growth": missing("census fetch error")}

        norm = _normalize(name)
        hit = new.get(norm)
        if not hit:
            return {"population": missing("place not found"),
                    "population_growth": missing("place not found")}
        place_fips, pop_new = hit
        pop_field = ok(pop_new, src)

        # Growth via CAGR vs the older vintage; missing if old data unavailable.
        try:
            old = self._fetch_places(fips, self.OLD_VINTAGE)
            old_hit = old.get(norm)
            if old_hit and old_hit[1] > 0:
                years = self.NEW_VINTAGE - self.OLD_VINTAGE
                cagr = (pop_new / old_hit[1]) ** (1 / years) - 1
                growth_field = ok(
                    round(cagr, 4),
                    f"US Census ACS5 {self.OLD_VINTAGE}->{self.NEW_VINTAGE}",
                    note=f"CAGR over {years}y ({old_hit[1]}→{pop_new})",
                )
            else:
                growth_field = missing("no comparable older-vintage population")
        except Exception as exc:  # noqa: BLE001
            log.warning("census growth failed for %s, %s: %s", name, state, exc)
            growth_field = missing("older-vintage fetch error")

        return {"population": pop_field, "population_growth": growth_field}
