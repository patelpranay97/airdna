"""
Seed the dashboard so it shows a populated, ranked list on first run.

Runs the full mock pipeline with a permissive pre-filter so the seed includes
the instructive edge cases (INCOMPLETE markets, banned/restrictive regulation,
unverified LLM fields, estimated comps) — not just clean PASSes.

Usage:  python -m app.seed
"""

from __future__ import annotations

from . import db
from .pipeline import run_pipeline


SEED_OVERRIDES = {
    "prefilter": {
        # Permissive so edge-case cities flow all the way through to results.
        "min_population": 3000,
        "require_positive_growth": False,
        "candidates_per_run": 30,
    }
}


def main():
    db.init_db()
    summary = run_pipeline(trigger="seed", overrides=SEED_OVERRIDES)
    print("Seed complete:")
    for k in ("candidates", "tested", "passed", "est_cost", "status"):
        print(f"  {k:11}: {summary[k]}")
    print(f"  db         : {db.settings.DB_PATH}")
    print("\nTested cities (by score):")
    for r in db.list_results():
        flag = "⚠" if r["confidence_flag"] == "flagged" else " "
        print(f"  {flag} {r['score']:6.1f}  {r['verdict']:10} "
              f"conf={r['confidence']:.0%}  {r['city_name']}, {r['state']}")


if __name__ == "__main__":
    main()
