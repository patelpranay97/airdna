"""
The nightly pipeline:

  discover -> validate names (Census) -> prioritize new/stale -> pre-filter
  (free Census demographics) -> gather (paid: AirROI, RentCast, LLM) -> comps
  -> formula (deal math + 1% solver) -> score -> store

Anti-hallucination invariants enforced here:
  * Names validated against Census before any paid call.
  * Every stored value is a provenance-wrapped Field.
  * Verdict-critical fields missing -> verdict = INCOMPLETE (never a guessed PASS/FAIL).
  * Spend cap pauses paid calls; paused fields become MISSING, never invented.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from . import db, scoring, settings, spend
from .config import DealModelConfig, MarketModelConfig, PREFILTER, SCORING_WEIGHTS
from .deal_math import compute_deal, max_purchase_price_for_1pct, DealParams
from .provenance import (
    Field,
    Status,
    compute_confidence,
    fields_to_dict,
    missing,
    modeled,
)
from .sources import factory


def _val(fields: Dict[str, Field], key: str):
    """Numeric/real value from a Field, or None if absent/missing."""
    f = fields.get(key)
    if f is None or f.status == Status.MISSING or f.value is None:
        return None
    return f.value


def _is_real(fields: Dict[str, Field], key: str) -> bool:
    f = fields.get(key)
    return f is not None and f.status in (Status.OK, Status.ESTIMATED)


def _settings_snapshot(overrides: Optional[dict] = None) -> dict:
    """Effective settings: code defaults < DB overrides (Settings panel) <
    per-run overrides (e.g. the seed wants a permissive pre-filter)."""
    overrides = overrides or {}
    prefilter = {**PREFILTER, **(db.get_setting("prefilter") or {}),
                 **(overrides.get("prefilter") or {})}
    weights = {**SCORING_WEIGHTS, **(db.get_setting("scoring_weights") or {})}
    deal_over = db.get_setting("deal_model") or {}
    market_over = db.get_setting("market_model") or {}
    deal_cfg = replace(DealModelConfig(), **deal_over) if deal_over else DealModelConfig()
    market_cfg = (
        replace(MarketModelConfig(), **market_over) if market_over else MarketModelConfig()
    )
    return {
        "prefilter": prefilter,
        "weights": weights,
        "deal_cfg": deal_cfg,
        "market_cfg": market_cfg,
    }


def _prioritize(candidates: List[dict], cap: int, restale_days: int) -> List[dict]:
    """New cities first, then stale (>restale_days), then most-recently-tested last."""
    seen = {(c["name"], c["state"]): c for c in db.list_cities_seen()}
    now = datetime.now()

    def sort_key(cand):
        rec = seen.get((cand["name"], cand["state"]))
        last = rec.get("last_tested") if rec else None
        if not last:
            return (0, "")  # never tested -> highest priority
        try:
            age = now - datetime.fromisoformat(last)
        except ValueError:
            return (0, "")
        if age > timedelta(days=restale_days):
            return (1, last)  # stale
        return (2, last)  # fresh -> lowest priority

    return sorted(candidates, key=sort_key)[:cap]


def run_pipeline(trigger: str = "manual", overrides: Optional[dict] = None) -> dict:
    db.init_db()
    now = datetime.now()
    now_iso = now.isoformat(timespec="seconds")
    run_id = db.start_run(now_iso, trigger)
    log: List[str] = []
    paused = False

    def say(msg: str):
        log.append(msg)

    snap = _settings_snapshot(overrides)
    prefilter = snap["prefilter"]
    deal_cfg: DealModelConfig = snap["deal_cfg"]
    market_cfg: MarketModelConfig = snap["market_cfg"]
    cap = int(prefilter.get("candidates_per_run", 15))

    census = factory.get_census()
    str_src = factory.get_str()
    home = factory.get_home()
    llm = factory.get_llm()
    say(f"sources: {factory.source_modes()}")

    # ---- 1. DISCOVER ------------------------------------------------------ #
    raw_candidates = llm.discover(limit=cap)
    if not settings.source_is_mock("llm"):
        spend.record("llm", 1, run_id, now)
    say(f"discovered {len(raw_candidates)} raw candidate name(s)")

    # ---- 2. VALIDATE NAMES (Census) before any paid call ------------------ #
    validated: List[dict] = []
    for cand in raw_candidates:
        place_id = census.validate_place(cand["name"], cand["state"])
        if not place_id:
            say(f"  dropped (not a Census place): {cand['name']}, {cand['state']}")
            continue
        db.upsert_city_seen(
            cand["name"], cand["state"], now_iso,
            discovery_source=cand.get("source_url", "discovery"),
            census_place_id=place_id,
        )
        validated.append({**cand, "census_place_id": place_id})
    say(f"{len(validated)} name(s) validated against Census")

    # ---- 3. PRIORITIZE new/stale, cap ------------------------------------ #
    selected = _prioritize(validated, cap, int(prefilter.get("restale_days", 30)))
    say(f"selected {len(selected)} after prioritize+cap (cap={cap})")

    # ---- 4. PRE-FILTER on free Census demographics ----------------------- #
    survivors: List[dict] = []
    for cand in selected:
        demo = census.demographics(cand["name"], cand["state"])
        pop = _val(demo, "population")
        growth = _val(demo, "population_growth")
        if pop is None or pop < prefilter.get("min_population", 20000):
            say(f"  pre-filter drop {cand['name']} (pop={pop})")
            continue
        if prefilter.get("require_positive_growth", True) and (growth is None or growth <= 0):
            say(f"  pre-filter drop {cand['name']} (growth={growth})")
            continue
        survivors.append({**cand, "demo": demo})
    say(f"{len(survivors)} survivor(s) after pre-filter -> paid calls")

    # ---- 5. GATHER (paid) + COMPS + FORMULA ------------------------------ #
    def paid(source: str, call_fn, fallback_keys: List[str]):
        nonlocal paused
        if settings.source_is_mock(source):
            return call_fn()
        if spend.can_spend(source):
            res = call_fn()
            spend.record(source, 1, run_id, now)
            return res
        paused = True
        say(f"  spend cap hit -> {source} paused; fields MISSING")
        return {k: missing("paid call paused: monthly spend cap reached")
                for k in fallback_keys}

    city_records: List[dict] = []
    raws: List[dict] = []

    for s in survivors:
        name, state = s["name"], s["state"]
        fields: Dict[str, Field] = dict(s["demo"])

        str_keys = ["adr_high", "adr_low", "occ_high", "occ_low",
                    "monthly_revenue", "days_high", "market_type", "seasonality"]
        fields.update(paid("airroi", lambda: str_src.metrics(name, state), str_keys))

        fields.update(paid("rentcast",
                            lambda: home.value_and_rent(name, state),
                            ["median_home_value", "avg_long_term_rent"]))
        fields.update(paid("rentcast",
                            lambda: home.comps(name, state),
                            ["median_price", "candidate_prices"]))

        fields.update(paid("llm", lambda: llm.summarize(name, state),
                           ["str_regulation", "draws", "ideal_guest",
                            "is_growing", "seasonality_narrative"]))

        # Property tax: county rate unknown in mock -> modeled from value.
        value = _val(fields, "median_home_value")
        if value is not None:
            fields["property_tax"] = modeled(
                round(value * market_cfg.default_tax_rate, 2),
                note=f"value x default rate {market_cfg.default_tax_rate:.3%}",
            )
            fields["annual_insurance"] = modeled(
                round(value * market_cfg.insurance_rate_of_value, 2),
                note=f"value x {market_cfg.insurance_rate_of_value:.3%}",
            )
            fields["arv"] = modeled(
                round(value * market_cfg.arv_multiple_of_value, 2),
                note=f"{market_cfg.arv_multiple_of_value}x as-is value",
            )
        else:
            fields["property_tax"] = missing()
            fields["annual_insurance"] = missing()
            fields["arv"] = missing()

        # ---- FORMULA ---------------------------------------------------- #
        verdict, deal, max_price, median_price, headline = _run_formula(
            name, fields, deal_cfg, market_cfg
        )

        conf = compute_confidence(fields, verdict=verdict)

        # ---- raw metrics for batch scoring ------------------------------ #
        annual_gross = deal.total_annual_gross_income if deal else None
        str_annual_rev = None
        if _val(fields, "monthly_revenue") is not None:
            str_annual_rev = _val(fields, "monthly_revenue") * 12
        ltr = _val(fields, "avg_long_term_rent")
        ltr_annual = ltr * 12 if ltr is not None else None
        reg_field = fields.get("str_regulation")
        regulation = reg_field.value if reg_field and reg_field.value else "unknown"
        raws.append(scoring.raw_metrics(
            max_price=max_price,
            median_price=median_price,
            annual_gross=annual_gross,
            str_annual_revenue=str_annual_rev,
            ltr_annual=ltr_annual,
            regulation=regulation,
            growth=_val(fields, "population_growth"),
        ))

        db.mark_tested(name, state, now_iso)
        city_records.append({
            "name": name, "state": state, "verdict": verdict,
            "max_price": max_price, "median_price": median_price,
            "headline": headline, "fields": fields, "deal": deal,
            "confidence": conf,
        })

    # ---- 6. SCORE batch --------------------------------------------------- #
    scored = scoring.score_batch(raws, snap["weights"])

    # ---- 7. STORE -------------------------------------------------------- #
    passed = 0
    for rec, sc in zip(city_records, scored):
        if rec["verdict"] == "PASS":
            passed += 1
        deal = rec["deal"]
        data = {
            "fields": fields_to_dict(rec["fields"]),
            "deal": deal.__dict__ if deal else None,
            "confidence": rec["confidence"].to_dict(),
            "score_breakdown": sc["breakdown"],
            "source_modes": factory.source_modes(),
        }
        db.upsert_result({
            "city_name": rec["name"], "state": rec["state"], "tested_at": now_iso,
            "verdict": rec["verdict"], "score": sc["score"],
            "confidence": rec["confidence"].score,
            "confidence_flag": "flagged" if rec["confidence"].flagged else "clean",
            "max_price": rec["max_price"], "median_price": rec["median_price"],
            "headline": rec["headline"], "data": data,
        })

    est_cost = spend.summary(now)["spent"]
    finish_iso = datetime.now().isoformat(timespec="seconds")
    status = "paused" if paused else "done"
    db.finish_run(run_id, finish_iso, status, candidates=len(raw_candidates),
                  tested=len(city_records), passed=passed, est_cost=est_cost,
                  log="\n".join(log))

    return {
        "run_id": run_id, "trigger": trigger, "status": status,
        "candidates": len(raw_candidates), "tested": len(city_records),
        "passed": passed, "est_cost": est_cost, "paused": paused,
        "log": log,
    }


def _run_formula(name, fields, deal_cfg: DealModelConfig, market_cfg: MarketModelConfig):
    """Returns (verdict, DealResult|None, max_price|None, median_price|None, headline)."""
    # Verdict-critical fields must come from a real source.
    if not (_is_real(fields, "adr_high") and _is_real(fields, "occ_high")
            and _is_real(fields, "median_price")):
        return ("INCOMPLETE", None, None, _val(fields, "median_price"),
                f"{name}: insufficient verified data to run the 1% test.")

    median_price = _val(fields, "median_price")
    days_high = _val(fields, "days_high") or market_cfg.default_days_high

    params = DealParams(
        purchase_price=median_price,
        closing_costs=deal_cfg.closing_costs,
        arv=_val(fields, "arv") or median_price,
        repair_costs=deal_cfg.repair_costs,
        furnishing_costs=deal_cfg.furnishing_costs,
        rehab_funding=deal_cfg.rehab_funding,
        ltv=deal_cfg.ltv, apr=deal_cfg.apr, term=deal_cfg.term, pmi=deal_cfg.pmi,
        annual_insurance=_val(fields, "annual_insurance") or 0.0,
        annual_taxes=_val(fields, "property_tax") or 0.0,
        private_amt=market_cfg.private_amt, private_apr=deal_cfg.private_apr,
        adr_high=_val(fields, "adr_high"), adr_low=_val(fields, "adr_low") or 0.0,
        occ_high=_val(fields, "occ_high"), occ_low=_val(fields, "occ_low") or 0.0,
        days_total=deal_cfg.days_total, days_high=days_high,
        cleaning_fee_charged=market_cfg.cleaning_fee_charged,
        amount_paid_to_cleaner=market_cfg.amount_paid_to_cleaner,
        cleanings_per_month_high=market_cfg.cleanings_per_month_high,
        cleanings_per_month_low=market_cfg.cleanings_per_month_low,
        utilities=deal_cfg.utilities, lawn_snow=deal_cfg.lawn_snow,
        consumables=deal_cfg.consumables, maintenance=deal_cfg.maintenance,
        new_ltv=deal_cfg.new_ltv, new_apr=deal_cfg.new_apr,
        new_term=deal_cfg.new_term, refi_closing_costs=deal_cfg.refi_closing_costs,
    )
    deal = compute_deal(params)
    sol = max_purchase_price_for_1pct(params)
    max_price = sol.max_price
    verdict = "PASS" if deal.passes_one_pct else "FAIL"

    if max_price:
        headline = (
            f"In {name}, buy under ${max_price:,.0f} to hit 1% — "
            f"local median is ${median_price:,.0f}."
        )
    else:
        headline = f"In {name}, no purchase price hits 1% on modeled assumptions."
    return (verdict, deal, max_price, median_price, headline)
