"""
Deal-math core for the STR market discovery engine.

This module is DETERMINISTIC PYTHON. No LLM, no network, no estimation.
Every number that drives the 1% verdict is computed here from explicit inputs.
The formulas are implemented literally as specified in the project brief — do
not paraphrase or "optimize" them in ways that change results.

Conventions
-----------
* Flat recurring expenses (utilities, lawn/snow, consumables, maintenance) and
  the annual insurance/tax figures are passed in as POSITIVE magnitudes and
  negated internally. Inside the math, every expense line is a negative number,
  matching the source spreadsheet.
* PMT follows the standard finance convention: a loan (positive present value)
  produces a NEGATIVE payment. So mortgage/private/refi payments are already
  negative when they enter the expense sum.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Optional


# --------------------------------------------------------------------------- #
# Mortgage payment
# --------------------------------------------------------------------------- #
def pmt(rate: float, nper: float, pv: float) -> float:
    """Excel-equivalent PMT for a fully-amortizing loan.

    rate : periodic interest rate (e.g. apr/12)
    nper : number of periods (e.g. term_years*12)
    pv   : present value / loan principal (positive)

    Returns a NEGATIVE number (cash outflow) for a positive ``pv``.
    """
    if nper == 0:
        return 0.0
    if rate == 0:
        return -pv / nper
    return -(pv * rate) / (1.0 - (1.0 + rate) ** (-nper))


# --------------------------------------------------------------------------- #
# Inputs
# --------------------------------------------------------------------------- #
@dataclass
class DealParams:
    """All inputs for a single whole-home deal.

    Flat expenses + insurance + taxes are POSITIVE magnitudes here.
    """

    # Acquisition
    purchase_price: float
    closing_costs: float
    arv: float
    repair_costs: float
    furnishing_costs: float
    rehab_funding: float

    # Primary financing
    ltv: float
    apr: float
    term: float  # years
    pmi: float = 0.0  # monthly PMI magnitude (positive)

    # Carrying costs (annual, positive magnitudes)
    annual_insurance: float = 0.0
    annual_taxes: float = 0.0

    # Private / BRRRR loan (interest-only)
    private_amt: float = 0.0
    private_apr: float = 0.0

    # Income — seasonal STR
    adr_high: float = 0.0
    adr_low: float = 0.0
    occ_high: float = 0.0
    occ_low: float = 0.0
    days_total: float = 365.0
    days_high: float = 0.0

    # Cleaning
    cleaning_fee_charged: float = 0.0
    amount_paid_to_cleaner: float = 0.0
    cleanings_per_month_high: float = 0.0
    cleanings_per_month_low: float = 0.0

    # Flat monthly operating expenses (positive magnitudes)
    utilities: float = 0.0
    lawn_snow: float = 0.0
    consumables: float = 0.0
    maintenance: float = 0.0

    # Refinance (BRRRR) assumptions
    new_ltv: float = 0.0
    new_apr: float = 0.0
    new_term: float = 0.0  # years
    refi_closing_costs: float = 0.0


# --------------------------------------------------------------------------- #
# Results
# --------------------------------------------------------------------------- #
@dataclass
class DealResult:
    # Income
    annual_income_high: float
    annual_income_low: float
    annual_rental_income: float
    total_cleanings: float
    cleaning_income_yr: float
    cleaning_cost_yr: float
    total_annual_gross_income: float
    total_monthly_gross_income: float

    # Loan
    total_loan: float

    # Monthly expense lines (each negative)
    mortgage: float
    private_loan: float
    insurance: float
    property_tax: float
    cleaning: float
    utilities: float
    lawn_snow: float
    consumables: float
    maintenance: float
    total_monthly_expenses: float

    # Deal results
    total_annual_net_cash_flow: float
    monthly_net_cash_flow: float
    roi: float
    cash_on_cash: float
    equity: float

    # 1% rule
    one_pct_threshold: float
    one_pct_ratio: float  # monthly_net / purchase_price
    passes_one_pct: bool

    # Refinance (BRRRR)
    new_loan: float
    new_payment: float
    money_left_in_deal: float
    refi_monthly_expenses: float
    refi_monthly_cash_flow: float
    refi_cash_on_cash: float


def _safe_div(num: float, den: float) -> float:
    return num / den if den != 0 else float("nan")


# --------------------------------------------------------------------------- #
# Core computation
# --------------------------------------------------------------------------- #
def compute_deal(p: DealParams) -> DealResult:
    """Compute the full deal result from inputs. Pure function."""

    # ---- INCOME (per season) ---------------------------------------------- #
    days_high = p.days_high
    days_low = p.days_total - p.days_high

    annual_income_high = p.adr_high * p.occ_high * days_high
    annual_income_low = p.adr_low * p.occ_low * days_low
    annual_rental_income = annual_income_high + annual_income_low

    # ---- CLEANING --------------------------------------------------------- #
    cleanings_per_yr_high = (days_high / 30.0) * p.cleanings_per_month_high
    cleanings_per_yr_low = (days_low / 30.0) * p.cleanings_per_month_low
    total_cleanings = cleanings_per_yr_high + cleanings_per_yr_low
    cleaning_income_yr = p.cleaning_fee_charged * total_cleanings
    cleaning_cost_yr = p.amount_paid_to_cleaner * total_cleanings

    # ---- GROSS ------------------------------------------------------------ #
    total_annual_gross_income = annual_rental_income + cleaning_income_yr
    total_monthly_gross_income = total_annual_gross_income / 12.0

    # ---- MONTHLY EXPENSES (each negative) --------------------------------- #
    total_loan = (p.purchase_price * p.ltv) + p.rehab_funding
    mortgage = pmt(p.apr / 12.0, p.term * 12.0, total_loan) - p.pmi
    private_loan = -(p.private_amt * p.private_apr / 12.0)
    insurance = -p.annual_insurance / 12.0
    property_tax = -p.annual_taxes / 12.0
    cleaning = -cleaning_cost_yr / 12.0
    utilities = -p.utilities
    lawn_snow = -p.lawn_snow
    consumables = -p.consumables
    maintenance = -p.maintenance

    total_monthly_expenses = (
        mortgage
        + private_loan
        + insurance
        + property_tax
        + cleaning
        + utilities
        + lawn_snow
        + consumables
        + maintenance
    )

    # ---- DEAL RESULTS ----------------------------------------------------- #
    total_annual_net_cash_flow = total_annual_gross_income + (total_monthly_expenses * 12.0)
    monthly_net_cash_flow = total_annual_net_cash_flow / 12.0

    roi = _safe_div(
        total_annual_net_cash_flow,
        p.purchase_price + p.closing_costs + p.repair_costs + p.furnishing_costs,
    )
    cash_on_cash = _safe_div(
        total_annual_net_cash_flow,
        p.purchase_price
        + p.repair_costs
        + p.furnishing_costs
        + p.closing_costs
        - total_loan
        - p.private_amt,
    )
    equity = p.arv - p.purchase_price - p.repair_costs - p.furnishing_costs

    # ---- 1% RULE ---------------------------------------------------------- #
    one_pct_threshold = 0.01 * p.purchase_price
    one_pct_ratio = _safe_div(monthly_net_cash_flow, p.purchase_price)
    passes_one_pct = monthly_net_cash_flow >= one_pct_threshold

    # ---- REFINANCE (BRRRR) ------------------------------------------------ #
    new_loan = p.arv * p.new_ltv
    new_payment = pmt(p.new_apr / 12.0, p.new_term * 12.0, new_loan)
    money_left_in_deal = (
        p.purchase_price
        + p.closing_costs
        + p.repair_costs
        + p.furnishing_costs
        - new_loan
        + p.refi_closing_costs
    )
    # NOTE: original sheet omits lawn_snow and the old loans here.
    refi_monthly_expenses = (
        insurance
        + property_tax
        + cleaning
        + utilities
        + consumables
        + maintenance
        + new_payment
    )
    refi_monthly_cash_flow = total_monthly_gross_income + refi_monthly_expenses
    refi_cash_on_cash = _safe_div(refi_monthly_cash_flow * 12.0, money_left_in_deal)

    return DealResult(
        annual_income_high=annual_income_high,
        annual_income_low=annual_income_low,
        annual_rental_income=annual_rental_income,
        total_cleanings=total_cleanings,
        cleaning_income_yr=cleaning_income_yr,
        cleaning_cost_yr=cleaning_cost_yr,
        total_annual_gross_income=total_annual_gross_income,
        total_monthly_gross_income=total_monthly_gross_income,
        total_loan=total_loan,
        mortgage=mortgage,
        private_loan=private_loan,
        insurance=insurance,
        property_tax=property_tax,
        cleaning=cleaning,
        utilities=utilities,
        lawn_snow=lawn_snow,
        consumables=consumables,
        maintenance=maintenance,
        total_monthly_expenses=total_monthly_expenses,
        total_annual_net_cash_flow=total_annual_net_cash_flow,
        monthly_net_cash_flow=monthly_net_cash_flow,
        roi=roi,
        cash_on_cash=cash_on_cash,
        equity=equity,
        one_pct_threshold=one_pct_threshold,
        one_pct_ratio=one_pct_ratio,
        passes_one_pct=passes_one_pct,
        new_loan=new_loan,
        new_payment=new_payment,
        money_left_in_deal=money_left_in_deal,
        refi_monthly_expenses=refi_monthly_expenses,
        refi_monthly_cash_flow=refi_monthly_cash_flow,
        refi_cash_on_cash=refi_cash_on_cash,
    )


# --------------------------------------------------------------------------- #
# Iterative max-price solver
# --------------------------------------------------------------------------- #
@dataclass
class SolverResult:
    max_price: Optional[float]
    iterations: int
    converged: bool
    note: str = ""


def max_purchase_price_for_1pct(
    base: DealParams,
    low: float = 1_000.0,
    high: float = 20_000_000.0,
    tol: float = 0.5,
    max_iter: int = 200,
) -> SolverResult:
    """Find the highest purchase price at which the deal still hits the 1% rule.

    We solve f(price) = monthly_net_cash_flow(price) - 0.01*price == 0.

    The mortgage scales with price (total_loan = price*ltv + rehab_funding), so
    monthly_net is a DECREASING function of price while the 0.01*price target is
    INCREASING. f is therefore strictly decreasing with a single root. We do NOT
    use the naive monthly_net/0.01 — the mortgage is recomputed at every
    candidate price via bisection.

    Returns the price where the deal just barely passes. Buying at or below this
    price means monthly_net >= 1% of that price.
    """

    def f(price: float) -> float:
        r = compute_deal(replace(base, purchase_price=price))
        return r.monthly_net_cash_flow - 0.01 * price

    f_low = f(low)
    f_high = f(high)

    # f is decreasing: expect f(low) > 0 and f(high) < 0.
    if f_low < 0:
        # Even the cheapest price fails the 1% rule — no passing price exists.
        return SolverResult(
            max_price=None,
            iterations=0,
            converged=False,
            note=f"Deal fails 1% even at price={low:,.0f}; income too low.",
        )
    if f_high > 0:
        # Still passing at the top of the bracket — widen or report bound.
        return SolverResult(
            max_price=high,
            iterations=0,
            converged=False,
            note=f"Deal still passes 1% at upper bound price={high:,.0f}; "
            "bracket too narrow.",
        )

    lo, hi = low, high
    iterations = 0
    while hi - lo > tol and iterations < max_iter:
        mid = (lo + hi) / 2.0
        if f(mid) > 0:
            lo = mid  # still passing — push price higher
        else:
            hi = mid
        iterations += 1

    return SolverResult(
        max_price=(lo + hi) / 2.0,
        iterations=iterations,
        converged=(hi - lo <= tol),
    )
