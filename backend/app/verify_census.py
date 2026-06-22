"""
Phase 3a — verify the REAL Census source in isolation (free, no other source touched).

Usage:
    # put CENSUS_API_KEY=... in .env, then:
    python -m app.verify_census

Checks:
  * known-real cities validate + return a live population and growth
  * a bogus name / bad state is rejected (returns None) — the hallucination guard
  * prints provenance so you can see every value is sourced from the Census API
"""

from __future__ import annotations

from . import settings
from .sources.census import RealCensus

REAL = [
    ("Gulf Shores", "AL"),
    ("Broken Bow", "OK"),
    ("Pigeon Forge", "TN"),
    ("Panama City Beach", "FL"),  # mid-name "City" must survive normalization
    ("Scottsdale", "AZ"),
    ("Detroit", "MI"),
]
FAKE = [
    ("Faketon", "XX"),       # bad state
    ("Lake Notreal", "CA"),  # not a real place
]


def main():
    if not settings.CENSUS_API_KEY:
        print("CENSUS_API_KEY is not set in .env — get a free key at")
        print("  https://api.census.gov/data/key_signup.html")
        print("then add CENSUS_API_KEY=... to .env and re-run.")
        return

    c = RealCensus(settings.CENSUS_API_KEY)

    print("== REAL places (expect validation + live numbers) ==")
    for name, state in REAL:
        pid = c.validate_place(name, state)
        if not pid:
            print(f"  ✗ {name}, {state}: NOT validated (unexpected)")
            continue
        demo = c.demographics(name, state)
        pop = demo["population"]
        gr = demo["population_growth"]
        print(f"  ✓ {name}, {state} (place {pid})")
        print(f"      population: {pop.value}  [{pop.source}]")
        print(f"      growth    : {gr.value}  [{gr.source}] {gr.note}")

    print("\n== FAKE / malformed (expect rejection) ==")
    for name, state in FAKE:
        pid = c.validate_place(name, state)
        status = "rejected ✓" if pid is None else f"VALIDATED ✗ ({pid})"
        print(f"  {name}, {state}: {status}")


if __name__ == "__main__":
    main()
