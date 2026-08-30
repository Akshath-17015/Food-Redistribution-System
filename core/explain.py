"""
Explainability (Step 28).

Turns the score components already stored on a Bid (trust_component,
distance_component, quantity_component) into a plain-language explanation.
Pure function so it can be reused by the API response and, later, a
frontend "why was this NGO chosen?" panel.
"""


def explain_match(trust_component: float, distance_component: float, quantity_component: float,
                   confidence: float, ngo_name: str = "this NGO") -> str:
    components = {
        "trust": trust_component or 0.0,
        "distance": distance_component or 0.0,
        "quantity": quantity_component or 0.0,
    }
    dominant = max(components, key=components.get)

    reasons = {
        "trust": f"{ngo_name}'s strong track record (trust) was the biggest factor",
        "distance": f"{ngo_name}'s proximity to the restaurant was the biggest factor",
        "quantity": "the offer size strongly matched what this NGO can typically absorb",
    }

    return (
        f"Confidence {confidence*100:.0f}% — {reasons[dominant]}. "
        f"Breakdown: trust {components['trust']*100:.0f}%, "
        f"distance {components['distance']*100:.0f}%, "
        f"quantity {components['quantity']*100:.0f}% (of the 40/40/20 weighting)."
    )
