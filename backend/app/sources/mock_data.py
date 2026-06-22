"""
Deterministic fake market data shared by all mock sources.

One source of truth per city so the mock Census/AirROI/RentCast/LLM agree with
each other. Several cities carry deliberate "quirks" to exercise the
anti-hallucination plumbing end to end:

  * airroi_missing      -> STR metrics MISSING -> verdict INCOMPLETE
  * regulation_unverified -> LLM regulation has no source URL -> UNVERIFIED
  * comps_estimated     -> no live listings -> AVM fallback, ESTIMATED not actual

Discovery also emits a couple of bogus names that the Census name-validation
step must reject (catching hallucinated/malformed city names).
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

# Each entry is the canonical truth for one city.
# Numbers are plausible-but-fake. occ in [0,1]; adr in $/night; value/list in $.
CITY_DATA: Dict[Tuple[str, str], dict] = {
    ("Gulf Shores", "AL"): dict(
        population=15800, growth=0.061, adr_high=420, adr_low=240,
        occ_high=0.74, occ_low=0.34, days_high=240, market_type="beach/seasonal",
        seasonality="Strong summer peak (Apr-Sep), soft winter.",
        median_home_value=372000, avg_long_term_rent=1850, median_list=358000,
        regulation="allowed", is_growing=True,
        draws=["Gulf beaches", "Fishing charters", "Family resorts"],
        ideal_guest="Families and beach vacationers",
    ),
    ("Sevierville", "TN"): dict(
        population=18200, growth=0.048, adr_high=310, adr_low=190,
        occ_high=0.71, occ_low=0.41, days_high=210, market_type="mountain/tourist",
        seasonality="Fall foliage + summer peaks; Smokies year-round draw.",
        median_home_value=395000, avg_long_term_rent=1700, median_list=389000,
        regulation="allowed", is_growing=True,
        draws=["Great Smoky Mountains", "Dollywood", "Cabin rentals"],
        ideal_guest="Families and outdoor tourists",
        comps_estimated=True,
    ),
    ("Branson", "MO"): dict(
        population=12600, growth=0.039, adr_high=265, adr_low=150,
        occ_high=0.68, occ_low=0.33, days_high=215, market_type="entertainment/tourist",
        seasonality="Spring-fall shows season; winter lull.",
        median_home_value=285000, avg_long_term_rent=1400, median_list=279000,
        regulation="lightly_regulated", is_growing=True,
        draws=["Live music theaters", "Table Rock Lake", "Silver Dollar City"],
        ideal_guest="Road-trip families and groups",
        regulation_unverified=True,
    ),
    ("Panama City Beach", "FL"): dict(
        population=18900, growth=0.072, adr_high=455, adr_low=210,
        occ_high=0.76, occ_low=0.30, days_high=230, market_type="beach/seasonal",
        seasonality="Spring break + summer peak; quiet winters.",
        median_home_value=410000, avg_long_term_rent=1950, median_list=399000,
        regulation="allowed", is_growing=True,
        draws=["Emerald Coast beaches", "Pier Park", "Boating"],
        ideal_guest="Beachgoers and spring-break groups",
    ),
    ("Hot Springs", "AR"): dict(
        population=38400, growth=0.028, adr_high=215, adr_low=140,
        occ_high=0.63, occ_low=0.38, days_high=200, market_type="spa/lake",
        seasonality="Warm-season lake + bathhouse tourism.",
        median_home_value=235000, avg_long_term_rent=1250, median_list=229000,
        regulation="allowed", is_growing=True,
        draws=["Hot Springs National Park", "Lake Hamilton", "Historic bathhouses"],
        ideal_guest="Couples and weekend tourists",
    ),
    ("Pigeon Forge", "TN"): dict(
        population=6400, growth=0.044, adr_high=340, adr_low=205,
        occ_high=0.73, occ_low=0.42, days_high=215, market_type="mountain/tourist",
        seasonality="Smokies tourism, fall + summer peaks.",
        median_home_value=415000, avg_long_term_rent=1650, median_list=420000,
        regulation="allowed", is_growing=True,
        draws=["Dollywood", "Smoky Mountains", "Parkway attractions"],
        ideal_guest="Families and cabin seekers",
    ),
    ("Galveston", "TX"): dict(
        population=53200, growth=0.021, adr_high=395, adr_low=220,
        occ_high=0.70, occ_low=0.36, days_high=210, market_type="beach/island",
        seasonality="Gulf-coast summer peak.",
        median_home_value=345000, avg_long_term_rent=1750, median_list=339000,
        regulation="lightly_regulated", is_growing=True,
        draws=["Beaches", "Historic Strand", "Cruise port"],
        ideal_guest="Families and cruise travelers",
    ),
    ("Broken Bow", "OK"): dict(
        population=4200, growth=0.035, adr_high=345, adr_low=210,
        occ_high=0.69, occ_low=0.40, days_high=220, market_type="cabin/lake",
        seasonality="Year-round cabin getaways, fall peak.",
        median_home_value=265000, avg_long_term_rent=1300, median_list=259000,
        regulation="allowed", is_growing=True,
        draws=["Beavers Bend State Park", "Hochatown cabins", "Broken Bow Lake"],
        ideal_guest="Couples and small groups",
    ),
    ("Scottsdale", "AZ"): dict(
        population=242000, growth=0.018, adr_high=520, adr_low=300,
        occ_high=0.72, occ_low=0.45, days_high=210, market_type="resort/desert",
        seasonality="Winter-spring high season (snowbirds).",
        median_home_value=735000, avg_long_term_rent=2650, median_list=725000,
        regulation="restrictive", is_growing=True,
        draws=["Golf resorts", "Old Town nightlife", "Spring training"],
        ideal_guest="Affluent leisure and golf travelers",
    ),
    ("Sedona", "AZ"): dict(
        population=9800, growth=0.012, adr_high=480, adr_low=320,
        occ_high=0.74, occ_low=0.52, days_high=200, market_type="resort/nature",
        seasonality="Mild year-round; spring/fall peaks.",
        median_home_value=820000, avg_long_term_rent=2400, median_list=799000,
        regulation="restrictive", is_growing=False,
        draws=["Red rock formations", "Hiking trails", "Wellness retreats"],
        ideal_guest="Couples and wellness travelers",
    ),
    ("Santa Monica", "CA"): dict(
        population=91000, growth=-0.004, adr_high=410, adr_low=300,
        occ_high=0.78, occ_low=0.60, days_high=200, market_type="urban/beach",
        seasonality="Year-round coastal demand.",
        median_home_value=1650000, avg_long_term_rent=3800, median_list=1590000,
        regulation="banned", is_growing=False,
        draws=["Beaches", "Pier", "Walkable shopping"],
        ideal_guest="Urban leisure travelers",
    ),
    ("Kissimmee", "FL"): dict(
        population=79000, growth=0.055, adr_high=295, adr_low=190,
        occ_high=0.72, occ_low=0.50, days_high=230, market_type="theme-park/resort",
        seasonality="Year-round Disney-driven demand.",
        median_home_value=395000, avg_long_term_rent=1900, median_list=385000,
        regulation="allowed", is_growing=True,
        draws=["Walt Disney World", "Resort communities", "Theme parks"],
        ideal_guest="Families visiting Orlando parks",
    ),
    ("Myrtle Beach", "SC"): dict(
        population=38500, growth=0.058, adr_high=305, adr_low=160,
        occ_high=0.71, occ_low=0.31, days_high=220, market_type="beach/seasonal",
        seasonality="Summer peak; shoulder golf season.",
        median_home_value=305000, avg_long_term_rent=1550, median_list=299000,
        regulation="lightly_regulated", is_growing=True,
        draws=["Grand Strand beaches", "Golf courses", "Boardwalk"],
        ideal_guest="Families and golf groups",
    ),
    ("Joshua Tree", "CA"): dict(
        population=7800, growth=0.066, adr_high=340, adr_low=230,
        occ_high=0.70, occ_low=0.48, days_high=200, market_type="desert/nature",
        seasonality="Cooler months peak; summer heat lull.",
        median_home_value=415000, avg_long_term_rent=1700, median_list=409000,
        regulation="restrictive", is_growing=True,
        draws=["Joshua Tree National Park", "Stargazing", "Desert design stays"],
        ideal_guest="Couples and creative travelers",
    ),
    # INCOMPLETE demo: AirROI returns nothing -> verdict can't be trusted.
    ("Detroit", "MI"): dict(
        population=633000, growth=-0.011, adr_high=None, adr_low=None,
        occ_high=None, occ_low=None, days_high=None, market_type=None,
        seasonality=None,
        median_home_value=95000, avg_long_term_rent=1100, median_list=89000,
        regulation="unknown", is_growing=False,
        draws=["Sports stadiums", "Music history", "Riverfront"],
        ideal_guest=None,
        airroi_missing=True,
    ),
    ("Chattanooga", "TN"): dict(
        population=181000, growth=0.041, adr_high=255, adr_low=165,
        occ_high=0.66, occ_low=0.44, days_high=205, market_type="urban/outdoor",
        seasonality="Spring-fall outdoor tourism.",
        median_home_value=315000, avg_long_term_rent=1500, median_list=309000,
        regulation="lightly_regulated", is_growing=True,
        draws=["Lookout Mountain", "Riverwalk", "Outdoor recreation"],
        ideal_guest="Outdoor and weekend travelers",
    ),
}

# Mock article/source URLs the discovery LLM "read".
DISCOVERY_SOURCES = [
    "https://example.com/best-airbnb-markets-2026",
    "https://example.com/emerging-str-investment-cities",
    "https://example.com/real-estate-migration-report",
]

# Discovery output: real candidates + a couple of bogus names Census must reject.
DISCOVERY_CANDIDATES: List[dict] = [
    {"name": n, "state": s, "source_url": DISCOVERY_SOURCES[i % len(DISCOVERY_SOURCES)]}
    for i, (n, s) in enumerate(CITY_DATA.keys())
] + [
    # Hallucinated / malformed names — Census validation drops these.
    {"name": "Faketon", "state": "XX", "source_url": DISCOVERY_SOURCES[0]},
    {"name": "Lake Notreal", "state": "CA", "source_url": DISCOVERY_SOURCES[1]},
]


def get_city(name: str, state: str) -> Optional[dict]:
    return CITY_DATA.get((name, state))


def is_real_place(name: str, state: str) -> bool:
    """Mock Census place check: only canonical cities are recognized."""
    return (name, state) in CITY_DATA


def regulation_source_url(name: str, state: str) -> Optional[str]:
    """Mock 'fetched page' URL backing a regulation summary, or None if
    the city is flagged regulation_unverified (no source -> UNVERIFIED)."""
    c = get_city(name, state)
    if not c or c.get("regulation_unverified"):
        return None
    slug = name.lower().replace(" ", "-")
    return f"https://example.gov/{slug}-{state.lower()}/short-term-rental-ordinance"
