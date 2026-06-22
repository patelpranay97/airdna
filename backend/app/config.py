"""
Editable deal-model configuration.

Every modeling ASSUMPTION (financing terms, expense stack, seasonality split)
lives here in one place, per the brief. These are the knobs the dashboard's
Settings panel will eventually edit.

Per the anti-hallucination rules: nothing in this file is a market FACT. These
are explicitly "modeled assumptions" and must be labeled as such wherever a
value sourced from here ends up driving a stored field. Real market numbers
(ADR, occupancy, home price, rent, tax, population, growth) come from named
APIs at gather-time and are NEVER defaulted from this config.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict

from .deal_math import DealParams


@dataclass
class DealModelConfig:
    """Default financing + expense assumptions for the representative deal."""

    # Financing
    ltv: float = 0.75
    apr: float = 0.075
    term: float = 30.0  # years
    pmi: float = 0.0  # monthly magnitude

    # Private / BRRRR loan
    private_apr: float = 0.10

    # Seasonality
    days_total: float = 365.0

    # Flat monthly operating expenses (positive magnitudes)
    utilities: float = 500.0
    lawn_snow: float = 150.0
    consumables: float = 100.0
    maintenance: float = 300.0

    # Upfront stack defaults (used when a real figure is unavailable; these are
    # modeled assumptions and must be labeled as provenance="modeled assumption")
    closing_costs: float = 6_000.0
    repair_costs: float = 10_000.0
    furnishing_costs: float = 35_000.0
    rehab_funding: float = 2_000.0

    # Property-tax fallback rate (annual % of value) when county rate unknown.
    # Labeled "modeled" downstream.
    default_tax_rate: float = 0.0136

    # Refinance (BRRRR) defaults
    new_ltv: float = 0.75
    new_apr: float = 0.07
    new_term: float = 30.0
    refi_closing_costs: float = 6_000.0


# Default scoring weights (normalized 0-100 per metric, weights sum to 1.0).
# Lives here so the Settings panel can edit it later.
SCORING_WEIGHTS: Dict[str, float] = {
    "one_pct_attainability": 0.35,  # max_price / local_median
    "gross_yield": 0.25,
    "str_vs_ltr_premium": 0.15,
    "regulatory_risk_penalty": 0.15,
    "growth": 0.10,
}

# Pre-filter thresholds (free Census data) before any paid call.
PREFILTER = {
    # Small resort/tourist towns are often the strongest STR markets (e.g.
    # Broken Bow OK, pop ~4k), so the floor is intentionally low. Editable.
    "min_population": 3_000,
    "require_positive_growth": True,
    "candidates_per_run": 15,
    "restale_days": 30,
}


@dataclass
class MarketModelConfig:
    """Modeled assumptions that turn market-sourced numbers into a deal.

    These are the bridge between API data (price, ADR, occupancy, value) and
    DealParams. Everything here is a MODELED assumption — labeled as such in
    provenance — never presented as a market fact.
    """

    # Insurance modeled as a fraction of property value (annual).
    insurance_rate_of_value: float = 0.005
    # Property-tax fallback rate when county rate is unknown (annual % of value).
    default_tax_rate: float = 0.0136

    # Seasonality: high-season days when the source gives no explicit split.
    default_days_high: float = 270.0

    # Cleaning assumptions (modeled).
    cleaning_fee_charged: float = 150.0
    amount_paid_to_cleaner: float = 100.0
    cleanings_per_month_high: float = 8.0
    cleanings_per_month_low: float = 4.0

    # The representative auto-engine deal is conventional (no private loan).
    private_amt: float = 0.0

    # ARV modeled as a multiple of the as-is value (light value-add).
    arv_multiple_of_value: float = 1.0


# Map an STR regulation status string to a 0-100 friendliness score (higher is
# friendlier). Used by scoring's regulatory-risk term. UNKNOWN is treated
# cautiously, not optimistically.
REGULATION_FRIENDLINESS = {
    "allowed": 100.0,
    "lightly_regulated": 80.0,
    "restrictive": 40.0,
    "banned": 0.0,
    "unknown": 50.0,
}


def deal_params_from_config(
    cfg: DealModelConfig,
    *,
    purchase_price: float,
    arv: float,
    annual_insurance: float,
    annual_taxes: float,
    private_amt: float,
    adr_high: float,
    adr_low: float,
    occ_high: float,
    occ_low: float,
    days_high: float,
    cleaning_fee_charged: float,
    amount_paid_to_cleaner: float,
    cleanings_per_month_high: float,
    cleanings_per_month_low: float,
) -> DealParams:
    """Assemble DealParams from config defaults + the market-sourced numbers.

    The keyword args are exactly the values that, in production, MUST come from
    APIs (price, ARV, insurance, taxes, ADR, occupancy, cleaning). The config
    supplies only modeled financing/expense assumptions.
    """
    return DealParams(
        purchase_price=purchase_price,
        closing_costs=cfg.closing_costs,
        arv=arv,
        repair_costs=cfg.repair_costs,
        furnishing_costs=cfg.furnishing_costs,
        rehab_funding=cfg.rehab_funding,
        ltv=cfg.ltv,
        apr=cfg.apr,
        term=cfg.term,
        pmi=cfg.pmi,
        annual_insurance=annual_insurance,
        annual_taxes=annual_taxes,
        private_amt=private_amt,
        private_apr=cfg.private_apr,
        adr_high=adr_high,
        adr_low=adr_low,
        occ_high=occ_high,
        occ_low=occ_low,
        days_total=cfg.days_total,
        days_high=days_high,
        cleaning_fee_charged=cleaning_fee_charged,
        amount_paid_to_cleaner=amount_paid_to_cleaner,
        cleanings_per_month_high=cleanings_per_month_high,
        cleanings_per_month_low=cleanings_per_month_low,
        utilities=cfg.utilities,
        lawn_snow=cfg.lawn_snow,
        consumables=cfg.consumables,
        maintenance=cfg.maintenance,
        new_ltv=cfg.new_ltv,
        new_apr=cfg.new_apr,
        new_term=cfg.new_term,
        refi_closing_costs=cfg.refi_closing_costs,
    )
