"""
Spend tracking + hard monthly cap.

Every paid call is logged with an estimated cost. Before any paid call the
pipeline asks `can_spend()`; when the month's total reaches the cap, paid calls
pause (the run continues in degraded mode, marking fields MISSING rather than
guessing). In mock mode cost is 0 so the cap never trips.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from . import db, settings


def current_month(now: Optional[datetime] = None) -> str:
    now = now or datetime.now()
    return now.strftime("%Y-%m")


def month_total(now: Optional[datetime] = None) -> float:
    return db.month_spend(current_month(now))


def remaining_budget(now: Optional[datetime] = None) -> float:
    return max(0.0, settings.MONTHLY_SPEND_CAP - month_total(now))


def can_spend(source: str, calls: int = 1, now: Optional[datetime] = None) -> bool:
    """True if logging `calls` to `source` stays within the monthly cap."""
    cost = settings.CALL_COSTS.get(source, 0.0) * calls
    if cost == 0.0:
        return True  # free source (e.g. Census) never blocked
    return month_total(now) + cost <= settings.MONTHLY_SPEND_CAP


def record(source: str, calls: int = 1, run_id: Optional[int] = None,
           now: Optional[datetime] = None) -> float:
    """Log spend for a source and return the cost recorded."""
    now = now or datetime.now()
    cost = settings.CALL_COSTS.get(source, 0.0) * calls
    db.log_spend(
        run_id=run_id,
        now=now.isoformat(timespec="seconds"),
        source=source,
        calls=calls,
        est_cost=cost,
        month=current_month(now),
    )
    return cost


def summary(now: Optional[datetime] = None) -> dict:
    month = current_month(now)
    return {
        "month": month,
        "cap": settings.MONTHLY_SPEND_CAP,
        "spent": round(month_total(now), 4),
        "remaining": round(remaining_budget(now), 4),
        "breakdown": db.spend_breakdown(month),
    }
