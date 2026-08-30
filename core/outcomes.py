"""
Centralized delivery outcome evaluation (Step 16).

The single place that decides what actually happened to a delivery, from
raw data (quantities, timing, terminal status). Trust (core/trust.py),
rewards (core/rewards.py), analytics, and the frontend should all consume
this output rather than re-deriving it.
"""

from dataclasses import dataclass

SUCCESSFUL = "successful"
EARLY = "early"
ON_TIME = "on_time"
LATE = "late"
PARTIAL = "partial"
REJECTED = "rejected"
FAILED = "failed"
EXPIRED = "expired"

PARTIAL_THRESHOLD = 0.95  # below this fraction delivered, call it partial


@dataclass
class Outcome:
    label: str
    quantity_ratio: float


def determine_outcome(
    terminal_status: str,           # one of core.states terminal values, or None if still active
    promised_quantity: float,
    delivered_quantity: float,
    deadline_hours: float,
    actual_hours_taken: float,
) -> Outcome:
    if terminal_status == "rejected":
        return Outcome(REJECTED, 0.0)
    if terminal_status == "expired":
        return Outcome(EXPIRED, 0.0)
    if terminal_status == "failed":
        ratio = (delivered_quantity / promised_quantity) if promised_quantity else 0.0
        return Outcome(FAILED, round(ratio, 4))

    ratio = (delivered_quantity / promised_quantity) if promised_quantity else 0.0
    ratio = round(min(1.0, ratio), 4)

    if ratio < PARTIAL_THRESHOLD:
        return Outcome(PARTIAL, ratio)

    if deadline_hours and actual_hours_taken < deadline_hours * 0.5:
        return Outcome(EARLY, ratio)
    if not deadline_hours or actual_hours_taken <= deadline_hours:
        return Outcome(ON_TIME, ratio)
    return Outcome(LATE, ratio)


# Maps an outcome label to the trust event vocabulary in core/trust.py,
# so outcome evaluation and trust updates never drift apart.
OUTCOME_TO_TRUST_EVENT = {
    SUCCESSFUL: "success",
    EARLY: "early_delivery",
    ON_TIME: "success",
    LATE: "late_delivery",
    PARTIAL: "partial_delivery",
    REJECTED: "rejected",
    FAILED: "failed",
    EXPIRED: "expired",
}
