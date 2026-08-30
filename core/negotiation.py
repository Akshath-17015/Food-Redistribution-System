"""
Multi-agent negotiation (Steps 12 & 13).

Pure logic, no DB/ORM dependency, so it's usable identically by the live
backend, the simulation engine, and unit tests. Candidates are expected to
already be feasibility-filtered (core/filtering.py) and confidence-scored
(core/matching.py) before reaching here.
"""

from dataclasses import dataclass, field
from typing import Optional, List

MAX_NEGOTIATION_ROUNDS = 3
MIN_SHELF_LIFE_TO_NEGOTIATE_HOURS = 1.0  # below this, skip straight to fallback


@dataclass
class Candidate:
    ngo_id: int
    confidence: float
    capacity_remaining: float
    trust: float
    distance_km: float
    workload: float = 0.0  # current_load, lower is better


@dataclass
class NegotiationResult:
    accepted: bool
    ngo_id: Optional[int] = None
    accepted_quantity: float = 0.0
    rounds_used: int = 0
    reason: str = ""
    attempted_ngo_ids: List[int] = field(default_factory=list)


def select_top_candidates(candidates: List[Candidate], n: int = 3) -> List[Candidate]:
    """Step 12: narrow to the top n by confidence before negotiating."""
    return sorted(candidates, key=lambda c: c.confidence, reverse=True)[:n]


def _propose(candidate: Candidate, requested_quantity: float):
    """
    One round of a single candidate's response. Returns (accepted_qty, rejected)
    accepted_qty of 0 means outright rejection; a value < requested_quantity is
    a counteroffer (partial fulfilment).
    """
    if candidate.capacity_remaining <= 0:
        return 0.0, True
    if candidate.capacity_remaining >= requested_quantity:
        return requested_quantity, False
    # Counteroffer: candidate can only take what it has room for.
    return candidate.capacity_remaining, False


def run_negotiation(
    requested_quantity: float,
    candidates: List[Candidate],
    remaining_shelf_life_hours: float,
    max_rounds: int = MAX_NEGOTIATION_ROUNDS,
    min_acceptable_ratio: float = 0.5,
) -> NegotiationResult:
    """
    Step 12/13: Offer -> top candidates -> bids -> negotiation -> final selection,
    with safeguards so it can't run forever or outlive the food's shelf life.
    """
    if remaining_shelf_life_hours < MIN_SHELF_LIFE_TO_NEGOTIATE_HOURS:
        return NegotiationResult(accepted=False, reason="expiry_too_close_for_negotiation")

    top = select_top_candidates(candidates, n=3)
    if not top:
        return NegotiationResult(accepted=False, reason="no_candidates")

    attempted = []
    rounds_used = 0

    for candidate in top:
        attempted.append(candidate.ngo_id)
        for _ in range(max_rounds):
            rounds_used += 1
            offered_qty, rejected = _propose(candidate, requested_quantity)

            if rejected or offered_qty <= 0:
                break  # try the next candidate (Step 13 fallback)

            ratio = offered_qty / requested_quantity if requested_quantity else 0
            if ratio >= min_acceptable_ratio:
                return NegotiationResult(
                    accepted=True,
                    ngo_id=candidate.ngo_id,
                    accepted_quantity=offered_qty,
                    rounds_used=rounds_used,
                    reason="accepted" if ratio >= 0.999 else "partial_accepted",
                    attempted_ngo_ids=attempted,
                )
            # Counteroffer too small to be worth it -> reject and move on
            break

        if rounds_used >= max_rounds * len(top):
            return NegotiationResult(
                accepted=False, reason="max_rounds_exceeded",
                rounds_used=rounds_used, attempted_ngo_ids=attempted,
            )

    return NegotiationResult(
        accepted=False, reason="no_agreement",
        rounds_used=rounds_used, attempted_ngo_ids=attempted,
    )
