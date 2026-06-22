"""
Weighted scoring. Each metric is normalized 0-100, then combined with editable
weights. Normalization is min-max across the batch being scored, so scores are
relative to the current cohort (except regulation, which is an absolute 0-100
friendliness scale).

Weights (default, editable in Settings):
  one_pct_attainability  35%   max_price / local_median
  gross_yield            25%   annual gross income / local_median
  str_vs_ltr_premium     15%   STR annual revenue / (LTR rent * 12)
  regulatory_risk        15%   friendliness (higher = lower risk)
  growth                 10%   population growth
"""

from __future__ import annotations

from typing import Dict, List, Optional

from .config import REGULATION_FRIENDLINESS, SCORING_WEIGHTS

# Metrics that get min-max normalized across the batch.
_NORMALIZE = ["one_pct_attainability", "gross_yield", "str_vs_ltr_premium", "growth"]


def raw_metrics(
    *,
    max_price: Optional[float],
    median_price: Optional[float],
    annual_gross: Optional[float],
    str_annual_revenue: Optional[float],
    ltr_annual: Optional[float],
    regulation: Optional[str],
    growth: Optional[float],
) -> Dict[str, Optional[float]]:
    """Compute the raw (un-normalized) metric values for one city. None where
    the underlying data is missing — never invented."""

    def ratio(a, b):
        if a is None or b is None or b == 0:
            return None
        return a / b

    return {
        "one_pct_attainability": ratio(max_price, median_price),
        "gross_yield": ratio(annual_gross, median_price),
        "str_vs_ltr_premium": ratio(str_annual_revenue, ltr_annual),
        "growth": growth,
        # Absolute 0-100 scale; "unknown" handled cautiously (50), not optimistically.
        "regulation_friendliness": REGULATION_FRIENDLINESS.get(
            (regulation or "unknown"), 50.0
        ),
    }


def _minmax(values: List[Optional[float]]) -> Dict[int, float]:
    """Return index->normalized(0-100). None values map to 0 (worst)."""
    present = [(i, v) for i, v in enumerate(values) if v is not None]
    out = {i: 0.0 for i in range(len(values))}
    if not present:
        return out
    vmin = min(v for _, v in present)
    vmax = max(v for _, v in present)
    for i, v in present:
        if vmax == vmin:
            out[i] = 100.0  # all equal -> all full marks on this metric
        else:
            out[i] = 100.0 * (v - vmin) / (vmax - vmin)
    return out


def score_batch(
    raws: List[Dict[str, Optional[float]]],
    weights: Dict[str, float] = None,
) -> List[Dict]:
    """Score a cohort. Returns one dict per city: {score, breakdown}."""
    weights = weights or SCORING_WEIGHTS
    n = len(raws)
    if n == 0:
        return []

    # Normalize the batch-relative metrics.
    normed: Dict[str, Dict[int, float]] = {}
    for key in _NORMALIZE:
        normed[key] = _minmax([r.get(key) for r in raws])

    results = []
    for i in range(n):
        breakdown = {}
        total = 0.0
        for key, weight in weights.items():
            if key == "regulatory_risk_penalty":
                norm = raws[i].get("regulation_friendliness", 50.0)
                raw_val = raws[i].get("regulation_friendliness")
            elif key in normed:
                norm = normed[key].get(i, 0.0)
                raw_val = raws[i].get(key)
            else:
                norm = 0.0
                raw_val = raws[i].get(key)
            contribution = norm * weight
            total += contribution
            breakdown[key] = {
                "raw": raw_val,
                "normalized": round(norm, 1),
                "weight": weight,
                "contribution": round(contribution, 2),
            }
        results.append({"score": round(total, 2), "breakdown": breakdown})
    return results
