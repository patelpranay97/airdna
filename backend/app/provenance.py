"""
Provenance + confidence primitives — the anti-hallucination spine.

Every gathered value is a `Field`: a value plus WHERE it came from and HOW
trustworthy it is. Numbers that feed the verdict must carry a real source
(status OK/ESTIMATED). LLM narrative without a source URL is UNVERIFIED. Missing
data is MISSING and never silently replaced by a guess.

Confidence is computed mechanically from these statuses, and a PASS resting on
weak data is flagged rather than presented clean.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from enum import Enum
from typing import Any, Dict, List, Optional


class Status(str, Enum):
    OK = "ok"  # real value from a named API
    ESTIMATED = "estimated"  # derived/AVM fallback, labeled not-actual
    MODELED = "modeled"  # modeled assumption from config, not a market fact
    UNVERIFIED = "unverified"  # LLM claim with no source URL
    MISSING = "missing"  # could not obtain — never guessed


@dataclass
class Field:
    value: Optional[Any]
    source: str  # API name, URL(s), or "modeled assumption"
    status: Status
    note: str = ""

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["status"] = self.status.value
        return d


# Convenience constructors -------------------------------------------------- #
def ok(value: Any, source: str, note: str = "") -> Field:
    return Field(value=value, source=source, status=Status.OK, note=note)


def estimated(value: Any, source: str, note: str = "") -> Field:
    return Field(value=value, source=source, status=Status.ESTIMATED, note=note)


def modeled(value: Any, note: str = "") -> Field:
    return Field(value=value, source="modeled assumption", status=Status.MODELED, note=note)


def unverified(value: Any, note: str = "no source URL returned") -> Field:
    return Field(value=value, source="unverified", status=Status.UNVERIFIED, note=note)


def missing(note: str = "could not verify") -> Field:
    return Field(value=None, source="—", status=Status.MISSING, note=note)


# --------------------------------------------------------------------------- #
# Confidence
# --------------------------------------------------------------------------- #
# Fields whose absence/weakness makes the verdict itself untrustworthy.
VERDICT_CRITICAL = ["adr_high", "occ_high", "median_price"]

# All fields counted toward the data-confidence score.
CONFIDENCE_FIELDS = [
    "population",
    "population_growth",
    "adr_high",
    "adr_low",
    "occ_high",
    "occ_low",
    "monthly_revenue",
    "median_home_value",
    "avg_long_term_rent",
    "property_tax",
    "median_price",
    "str_regulation",
    "draws",
    "is_growing",
]


def _is_real(field: Optional[Field]) -> bool:
    """A field counts as 'real' for confidence if it's OK or ESTIMATED."""
    return field is not None and field.status in (Status.OK, Status.ESTIMATED)


@dataclass
class Confidence:
    score: float  # 0..1, fraction of tracked fields that are real
    real_fields: int
    total_fields: int
    missing_fields: List[str]
    unverified_fields: List[str]
    verdict_trustworthy: bool  # all VERDICT_CRITICAL fields are real
    flagged: bool  # PASS resting on weak data, or untrustworthy verdict
    reasons: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def compute_confidence(
    fields: Dict[str, Field],
    *,
    verdict: str,
    weak_threshold: float = 0.6,
) -> Confidence:
    real = [k for k in CONFIDENCE_FIELDS if _is_real(fields.get(k))]
    missing_f = [
        k for k in CONFIDENCE_FIELDS
        if fields.get(k) is None or fields[k].status == Status.MISSING
    ]
    unverified_f = [
        k for k in CONFIDENCE_FIELDS
        if fields.get(k) is not None and fields[k].status == Status.UNVERIFIED
    ]
    total = len(CONFIDENCE_FIELDS)
    score = len(real) / total if total else 0.0

    verdict_ok = all(_is_real(fields.get(k)) for k in VERDICT_CRITICAL)

    reasons: List[str] = []
    flagged = False
    if not verdict_ok:
        missing_critical = [k for k in VERDICT_CRITICAL if not _is_real(fields.get(k))]
        reasons.append(
            "verdict-critical field(s) not from a real source: "
            + ", ".join(missing_critical)
        )
        flagged = True
    if verdict == "PASS" and score < weak_threshold:
        reasons.append(
            f"PASS rests on weak data (confidence {score:.0%} < {weak_threshold:.0%})"
        )
        flagged = True
    if verdict == "PASS" and unverified_f:
        reasons.append("PASS with unverified LLM fields: " + ", ".join(unverified_f))
        flagged = True

    return Confidence(
        score=round(score, 3),
        real_fields=len(real),
        total_fields=total,
        missing_fields=missing_f,
        unverified_fields=unverified_f,
        verdict_trustworthy=verdict_ok,
        flagged=flagged,
        reasons=reasons,
    )


def fields_to_dict(fields: Dict[str, Field]) -> Dict[str, Any]:
    """Serialize a field map for JSON storage."""
    return {k: v.to_dict() for k, v in fields.items()}
