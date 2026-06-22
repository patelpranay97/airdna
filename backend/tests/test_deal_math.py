"""
Unit tests for the deal-math core.

The anchor is the brief's check case. If this drifts, the whole engine's
verdicts are wrong, so it is tested explicitly and tightly.
"""

import math

import pytest

from app.deal_math import (
    DealParams,
    compute_deal,
    max_purchase_price_for_1pct,
    pmt,
)


def check_case_params(purchase_price: float = 464_000.0) -> DealParams:
    """The exact check case from the brief."""
    return DealParams(
        purchase_price=purchase_price,
        closing_costs=6_000.0,
        arv=415_000.0,
        repair_costs=10_000.0,
        furnishing_costs=35_000.0,
        rehab_funding=2_000.0,
        ltv=0.75,
        apr=0.075,
        term=30.0,
        pmi=0.0,
        annual_insurance=8_000.0,
        annual_taxes=6_316.0,
        private_amt=116_000.0,
        private_apr=0.10,
        adr_high=520.0,
        adr_low=380.0,
        occ_high=0.75,
        occ_low=0.25,
        days_total=365.0,
        days_high=270.0,
        cleaning_fee_charged=100.0,
        amount_paid_to_cleaner=100.0,
        cleanings_per_month_high=8.0,
        cleanings_per_month_low=4.0,
        utilities=500.0,
        lawn_snow=150.0,
        consumables=100.0,
        maintenance=300.0,
        # refi assumptions (not asserted in the brief; sane defaults)
        new_ltv=0.75,
        new_apr=0.07,
        new_term=30.0,
        refi_closing_costs=6_000.0,
    )


# --------------------------------------------------------------------------- #
# PMT
# --------------------------------------------------------------------------- #
def test_pmt_sign_and_value():
    # 350,000 loan @ 7.5%/yr, 30yr -> ~ -2447.38/mo
    payment = pmt(0.075 / 12.0, 30 * 12, 350_000.0)
    assert payment < 0
    assert math.isclose(payment, -2447.38, abs_tol=0.5)


def test_pmt_zero_rate():
    assert math.isclose(pmt(0.0, 360, 360_000.0), -1000.0, abs_tol=1e-9)


# --------------------------------------------------------------------------- #
# Check case — the anchor
# --------------------------------------------------------------------------- #
def test_check_case_annual_net():
    r = compute_deal(check_case_params())
    assert math.isclose(r.total_annual_net_cash_flow, 46_442.0, abs_tol=10.0)


def test_check_case_monthly_net():
    r = compute_deal(check_case_params())
    assert math.isclose(r.monthly_net_cash_flow, 3_870.0, abs_tol=2.0)


def test_check_case_fails_one_pct():
    r = compute_deal(check_case_params())
    assert r.passes_one_pct is False
    # 1% verdict ratio ~ 0.83%
    assert math.isclose(r.one_pct_ratio * 100, 0.83, abs_tol=0.02)
    assert math.isclose(r.one_pct_threshold, 4_640.0, abs_tol=1e-6)


def test_check_case_income_breakdown():
    r = compute_deal(check_case_params())
    assert math.isclose(r.annual_income_high, 105_300.0, abs_tol=1e-6)
    assert math.isclose(r.annual_income_low, 9_025.0, abs_tol=1e-6)
    assert math.isclose(r.annual_rental_income, 114_325.0, abs_tol=1e-6)


def test_check_case_cleaning():
    r = compute_deal(check_case_params())
    # high: (270/30)*8 = 72 ; low: (95/30)*4 = 12.6667 ; total 84.6667
    assert math.isclose(r.total_cleanings, 84.66667, abs_tol=1e-4)
    assert math.isclose(r.cleaning_income_yr, 8_466.667, abs_tol=1e-2)
    assert math.isclose(r.cleaning_cost_yr, 8_466.667, abs_tol=1e-2)


def test_check_case_gross():
    r = compute_deal(check_case_params())
    assert math.isclose(r.total_annual_gross_income, 122_791.667, abs_tol=1e-2)


def test_check_case_total_loan():
    r = compute_deal(check_case_params())
    assert math.isclose(r.total_loan, 350_000.0, abs_tol=1e-6)


def test_check_case_expense_lines_are_negative():
    r = compute_deal(check_case_params())
    for line in (
        r.mortgage,
        r.private_loan,
        r.insurance,
        r.property_tax,
        r.cleaning,
        r.utilities,
        r.lawn_snow,
        r.consumables,
        r.maintenance,
    ):
        assert line < 0


def test_check_case_private_loan_interest_only():
    r = compute_deal(check_case_params())
    # interest-only: -(116000 * 0.10 / 12) = -966.667
    assert math.isclose(r.private_loan, -966.667, abs_tol=1e-2)


def test_check_case_equity():
    r = compute_deal(check_case_params())
    # arv - price - repair - furnishing = 415000 - 464000 - 10000 - 35000
    assert math.isclose(r.equity, -94_000.0, abs_tol=1e-6)


def test_check_case_roi_and_coc_defined():
    r = compute_deal(check_case_params())
    # ROI = annual_net / (price + closing + repair + furnishing)
    assert math.isclose(
        r.roi, 46_442.0 / (464_000 + 6_000 + 10_000 + 35_000), abs_tol=5e-4
    )
    assert not math.isnan(r.cash_on_cash)


# --------------------------------------------------------------------------- #
# Iterative max-price solver
# --------------------------------------------------------------------------- #
def test_solver_finds_max_price():
    base = check_case_params()
    res = max_purchase_price_for_1pct(base)
    assert res.converged
    assert res.max_price is not None
    # Hand-derived crossing ~ $413,480
    assert math.isclose(res.max_price, 413_480.0, abs_tol=200.0)


def test_solver_max_price_is_below_failing_price():
    # The check case FAILS at 464k, so the max passing price must be lower.
    base = check_case_params()
    res = max_purchase_price_for_1pct(base)
    assert res.max_price < 464_000.0


def test_solver_result_actually_passes_at_max_price():
    """The defining property: at max_price the deal sits on the 1% line."""
    base = check_case_params()
    res = max_purchase_price_for_1pct(base)
    from dataclasses import replace

    r = compute_deal(replace(base, purchase_price=res.max_price))
    # monthly_net should equal 1% of price within a tight tolerance
    assert math.isclose(
        r.monthly_net_cash_flow, 0.01 * res.max_price, abs_tol=2.0
    )


def test_solver_mortgage_scales_not_naive():
    """Guard against the naive monthly_net/0.01 shortcut.

    The naive answer would be monthly_net(464k)/0.01 = ~387,000, which is
    materially different from the correct ~413,480 because the mortgage shrinks
    as price drops. If someone reintroduces the naive formula this fails.
    """
    base = check_case_params()
    res = max_purchase_price_for_1pct(base)
    naive = compute_deal(base).monthly_net_cash_flow / 0.01
    assert abs(res.max_price - naive) > 10_000.0


def test_solver_no_passing_price_when_income_too_low():
    """If income can't cover even a tiny price's 1%, solver returns None."""
    base = check_case_params()
    # Gut the income.
    base.adr_high = 50.0
    base.adr_low = 50.0
    base.occ_high = 0.10
    base.occ_low = 0.10
    res = max_purchase_price_for_1pct(base)
    assert res.max_price is None
    assert not res.converged
