import logging
from sqlalchemy.orm import Session
from backend.models import FoodOffer, User, Bid, Delivery, StorageHub
from core.matching import (
    TRUST_WEIGHT,
    DISTANCE_WEIGHT,
    QUANTITY_WEIGHT,
    calculate_confidence,
    distance_score,
    quantity_score,
)
from core.expiry import is_expired, remaining_shelf_life_hours, urgency_level
from core.filtering import filter_candidates
from core.negotiation import Candidate as NegCandidate, run_negotiation
from core.hub import can_route_to_hub, receive_into_hub
from core import states

logger = logging.getLogger(__name__)

CONFIDENCE_THRESHOLD = 0.5


def run_orchestrator(db: Session):
    """
    The Multi-Agent Orchestrator with Confidence-Based Decision Making.

    Pipeline (Steps 5, 6, 7, 10, 11, 12, 13, 15):
      1. Skip/expire already-expired offers.
      2. Candidate filtering (feasibility only).
      3. Confidence scoring on the feasible set (explainable components).
      4. Negotiation among the top-3 feasible candidates (bids, counteroffers,
         round/timeout/expiry safeguards) rather than blindly taking #1.
      5. Agreement -> create Bid + Delivery, using the shared state machine.
      6. No agreement -> route to storage hub if feasible; otherwise leave
         the offer available for the next orchestrator pass (capacity may
         free up) unless it's critically close to expiry, in which case
         it's marked wasted.

    NOTE on scope: this wires core/negotiation.py and core/hub.py into the
    live DB-backed path. core/logistics.py (vehicle assignment) and
    core/rl.py (learned selection) are NOT wired in here -- both would
    require new DB tables (a Vehicle model, persisted Q-table storage) that
    haven't been added/migrated, and this couldn't be verified against a
    live server in the environment this was written in. They remain fully
    built, tested, and usable via core/simulation.py, but plugging them
    into this file is real follow-up work, not done here.
    """
    offers = db.query(FoodOffer).filter(FoodOffer.status == "available").all()
    if not offers:
        return

    ngos = db.query(User).filter(User.role == "ngo").all()

    for offer in offers:
        try:
            _process_offer(db, offer, ngos)
        except Exception:
            db.rollback()
            logger.exception(f"Orchestrator: unhandled error processing offer {offer.id}, skipping it.")


def _process_offer(db, offer, ngos):
    # --- Step 5: never allocate expired food ---
    if is_expired(offer.created_at, offer.expiry_hours):
        offer.status = "wasted"
        db.commit()
        logger.info(f"Orchestrator: offer {offer.id} ({offer.food_type}) expired before matching.")
        return

    restaurant = db.query(User).filter(User.id == offer.restaurant_id).first()

    # --- Step 10: candidate filtering (feasibility only) ---
    candidates = filter_candidates(db, offer, restaurant, ngos)
    remaining_hours = remaining_shelf_life_hours(offer.created_at, offer.expiry_hours)
    urgency = urgency_level(remaining_hours)

    # --- Step 11: confidence scoring, kept per-candidate for negotiation ranking ---
    scored = {}  # ngo_id -> (ngo, agent, distance, confidence, components)
    neg_candidates = []
    for ngo, agent, distance in candidates:
        confidence = calculate_confidence(
            distance=distance, max_distance=agent.max_distance_km,
            trust_score=ngo.trust_score, quantity=offer.quantity,
        )
        components = {
            "trust_component": round(ngo.trust_score * TRUST_WEIGHT, 4),
            "distance_component": round(distance_score(distance, agent.max_distance_km) * DISTANCE_WEIGHT, 4),
            "quantity_component": round(quantity_score(offer.quantity) * QUANTITY_WEIGHT, 4),
        }
        scored[ngo.id] = (ngo, agent, distance, confidence, components)
        if confidence >= CONFIDENCE_THRESHOLD:
            neg_candidates.append(NegCandidate(
                ngo_id=ngo.id, confidence=confidence,
                capacity_remaining=ngo.remaining_capacity(),
                trust=ngo.trust_score, distance_km=distance,
                workload=ngo.current_load or 0.0,
            ))

    # --- Steps 12/13: negotiation among the top candidates, with safeguards ---
    result = run_negotiation(offer.quantity, neg_candidates, remaining_hours)

    if result.accepted:
        ngo, agent, distance, confidence, components = scored[result.ngo_id]
        _assign_match(db, offer, ngo, confidence, distance, components, result.accepted_quantity)
        return

    # --- Step 15: no agreement -> try the storage hub as fallback ---
    hub = db.query(StorageHub).first()
    if hub:
        decision = can_route_to_hub(hub.capacity, hub.current_stock, offer.quantity,
                                     offer.created_at, offer.expiry_hours)
        if decision.feasible:
            hub.current_stock = receive_into_hub(hub.current_stock, offer.quantity)
            offer.status = "hub"
            db.commit()
            logger.info(f"Orchestrator: offer {offer.id} routed to hub "
                        f"(negotiation result: {result.reason}).")
            return

    if urgency == "critical":
        offer.status = "wasted"
        db.commit()
        logger.info(f"Orchestrator: offer {offer.id} wasted "
                     f"(negotiation: {result.reason}, hub infeasible, urgency critical).")
    else:
        # Leave it "available" -- capacity may free up before the next pass.
        logger.info(f"Orchestrator: offer {offer.id} unmatched this pass "
                     f"(negotiation: {result.reason}); will retry.")


def _assign_match(db, offer, ngo, confidence, distance, components, accepted_quantity=None):
    accepted_quantity = accepted_quantity if accepted_quantity is not None else offer.quantity
    is_partial = accepted_quantity < offer.quantity
    bid_status = "accepted" if offer.auto_accept else "pending"

    existing_bid = db.query(Bid).filter(Bid.offer_id == offer.id, Bid.ngo_id == ngo.id).first()
    if existing_bid:
        bid = existing_bid
        bid.status = bid_status
        bid.confidence_score = confidence
    else:
        bid = Bid(offer_id=offer.id, ngo_id=ngo.id, status=bid_status, confidence_score=confidence)
        db.add(bid)

    bid.distance_km = distance
    bid.trust_component = components["trust_component"]
    bid.distance_component = components["distance_component"]
    bid.quantity_component = components["quantity_component"]
    if is_partial:
        bid.counter_quantity = accepted_quantity

    if offer.auto_accept:
        offer.status = "assigned"
        # Step 6/7: create the Delivery record that tracks the physical handoff
        delivery = Delivery(
            offer_id=offer.id,
            ngo_id=ngo.id,
            status=states.ACCEPTED,
            quantity=accepted_quantity,
        )
        db.add(delivery)
        ngo.current_load = (ngo.current_load or 0.0) + accepted_quantity
        logger.info(
            f"Orchestrator: offer {offer.id} auto-accepted by {ngo.name} "
            f"({confidence*100:.0f}% confidence, {accepted_quantity}/{offer.quantity} units"
            f"{' -- partial' if is_partial else ''})."
        )
    else:
        offer.status = "negotiating"
        logger.info(
            f"Orchestrator: offer {offer.id} awaiting manual approval for {ngo.name} "
            f"({confidence*100:.0f}% confidence, {accepted_quantity}/{offer.quantity} units)."
        )

    db.commit()
