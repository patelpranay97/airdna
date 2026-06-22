"""
Manual demo of the deal-math core + max-price solver on the brief's check case.

Run:  python solver_demo.py
"""

from dataclasses import replace

from app.deal_math import compute_deal, max_purchase_price_for_1pct
from tests.test_deal_math import check_case_params


def money(x):
    return f"${x:,.2f}"


def main():
    params = check_case_params()
    r = compute_deal(params)

    print("=" * 64)
    print("CHECK CASE — whole-home deal @ purchase price", money(params.purchase_price))
    print("=" * 64)
    print("Annual rental income      :", money(r.annual_rental_income))
    print("  high season             :", money(r.annual_income_high))
    print("  low season              :", money(r.annual_income_low))
    print("Total cleanings/yr        :", round(r.total_cleanings, 4))
    print("Cleaning income/yr        :", money(r.cleaning_income_yr))
    print("Total annual gross income :", money(r.total_annual_gross_income))
    print("Total monthly gross income:", money(r.total_monthly_gross_income))
    print("-" * 64)
    print("Total loan                :", money(r.total_loan))
    print("Mortgage (mo)             :", money(r.mortgage))
    print("Private loan (mo)         :", money(r.private_loan))
    print("Insurance (mo)            :", money(r.insurance))
    print("Property tax (mo)         :", money(r.property_tax))
    print("Cleaning (mo)             :", money(r.cleaning))
    print("Utilities/lawn/cons/maint :", money(r.utilities + r.lawn_snow + r.consumables + r.maintenance))
    print("Total monthly expenses    :", money(r.total_monthly_expenses))
    print("-" * 64)
    print("ANNUAL NET CASH FLOW      :", money(r.total_annual_net_cash_flow))
    print("MONTHLY NET CASH FLOW     :", money(r.monthly_net_cash_flow))
    print("ROI                       :", f"{r.roi*100:.2f}%")
    print("Cash-on-cash              :", f"{r.cash_on_cash*100:.2f}%")
    print("Equity                    :", money(r.equity))
    print("-" * 64)
    print("1% threshold (1% of price):", money(r.one_pct_threshold))
    print("1% ratio (net/price)      :", f"{r.one_pct_ratio*100:.2f}%")
    print("1% VERDICT                :", "PASS" if r.passes_one_pct else "FAIL")
    print("=" * 64)

    sol = max_purchase_price_for_1pct(params)
    print("\nMAX-PRICE SOLVER")
    print("  converged   :", sol.converged, f"({sol.iterations} iterations)")
    print("  max price   :", money(sol.max_price) if sol.max_price else "None")
    if sol.note:
        print("  note        :", sol.note)

    if sol.max_price:
        check = compute_deal(replace(params, purchase_price=sol.max_price))
        print("  sanity: monthly_net @ max_price :", money(check.monthly_net_cash_flow))
        print("          1% of max_price         :", money(0.01 * sol.max_price))
        print(
            f'\n  HEADLINE: "Buy under {money(sol.max_price)} to hit 1% '
            f'(modeled on this deal\'s assumptions)."'
        )


if __name__ == "__main__":
    main()
