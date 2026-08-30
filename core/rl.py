"""
Reinforcement learning for institution selection (Steps 19-23).

Deliberately a manageable tabular Q-learning agent, not deep MARL, per the
plan's own instruction. Scope (Step 20): RL only decides WHICH of the
already-filtered, already-negotiated top candidates (max 3, indices 0-2)
receives the food. It never picks an infeasible candidate because it never
sees one -- filtering happens upstream in core/filtering.py.

State (Step 22) is a small discrete tuple, kept intentionally coarse so the
Q-table stays small and learns fast:

    (quantity_bucket, expiry_bucket, distance_bucket, trust_bucket,
     demand_match, capacity_bucket, workload_bucket,
     logistics_bucket, negotiation_bucket)

Each decision is treated as a one-step episode (no chained future state),
so learning here is effectively contextual-bandit-style Q-learning: 
Q(s,a) += alpha * (reward - Q(s,a)). That's a deliberate simplification of
the general Q-update, appropriate because one offer's redistribution
decision doesn't meaningfully change the "state" of the next, unrelated
offer.
"""

import json
import os
import random
from collections import defaultdict


def _bucket(value: float, edges: list) -> int:
    for i, edge in enumerate(edges):
        if value <= edge:
            return i
    return len(edges)


LOGISTICS_BUCKETS = {"none": 0, "limited": 1, "available": 2}
NEGOTIATION_BUCKETS = {"top": 0, "middle": 1, "low": 2}
COMPARISON_BUCKETS = {"lower": 0, "similar": 1, "higher": 2}


def encode_state(quantity, remaining_shelf_hours, distance_km, trust_score,
                 demand_match: bool, capacity_remaining, workload,
                 logistics="available", negotiation_rank="top") -> tuple:
    """Encode decision context into compact, deterministic categories."""
    q_bucket = _bucket(quantity, [10, 50, 150])                # 0:small 1:medium 2:large 3:bulk
    expiry_bucket = _bucket(remaining_shelf_hours, [3, 6, 12])  # 0:critical 1:high 2:normal 3:plenty
    distance_bucket = _bucket(distance_km, [2, 5, 15])          # 0:very close ... 3:far
    trust_bucket = _bucket(trust_score, [0.3, 0.6, 0.85])       # 0:low ... 3:very high
    capacity_bucket = _bucket(capacity_remaining, [10, 50, 150])
    workload_bucket = _bucket(workload, [10, 50, 150])          # lower = less loaded = better
    logistics_bucket = LOGISTICS_BUCKETS.get(str(logistics).lower(), 1)
    negotiation_bucket = NEGOTIATION_BUCKETS.get(str(negotiation_rank).lower(), 1)

    return (q_bucket, expiry_bucket, distance_bucket, trust_bucket,
            int(bool(demand_match)), capacity_bucket, workload_bucket,
            logistics_bucket, negotiation_bucket)


def _comparison(value, reference, tolerance):
    if value < reference - tolerance:
        return 0
    if value > reference + tolerance:
        return 2
    return 1


def encode_candidate_state(quantity, remaining_shelf_hours, candidates) -> tuple:
    """Encode candidate set into a compact 5-element categorical state tuple (Step 24).

    Tuple elements:
        0: quantity_bucket (0: small <=40, 1: medium 40..100, 2: large >100)
        1: expiry_bucket (0: critical <=3, 1: moderate 3..8, 2: plenty >8)
        2: candidate_count (0: 1 cand, 1: 2 cands, 2: 3+ cands)
        3: overall_tradeoff (0: cand 0 clearly better, 1: broadly comparable, 2: alt cand meaningful advantage)
        4: logistics_situation (0: feasible, 1: constrained/unavailable)
    """
    if not candidates:
        candidates = [{}]
    candidates = list(candidates[:3])
    ref = candidates[0]

    q_bucket = _bucket(quantity, [40.0, 100.0])
    expiry_bucket = _bucket(remaining_shelf_hours, [3.0, 8.0])
    count_bucket = min(2, max(0, len(candidates) - 1))

    if len(candidates) <= 1:
        tradeoff_bucket = 0
    else:
        log_rank = {"available": 2, "limited": 1, "none": 0}
        ref_trust = ref.get("trust", 0.5)
        ref_dist = ref.get("distance", 0.0)
        ref_cap = ref.get("remaining_capacity", 0.0)
        ref_workload = ref.get("workload", 0.0)
        ref_log = log_rank.get(str(ref.get("logistics", "none")).lower(), 0)
        ref_demand = bool(ref.get("demand_match", False))

        alt_scores = []
        for alt in candidates[1:]:
            alt_trust = alt.get("trust", 0.5)
            alt_dist = alt.get("distance", 0.0)
            alt_cap = alt.get("remaining_capacity", 0.0)
            alt_workload = alt.get("workload", 0.0)
            alt_log = log_rank.get(str(alt.get("logistics", "none")).lower(), 0)
            alt_demand = bool(alt.get("demand_match", False))

            score = 0
            t_comp = _comparison(alt_trust, ref_trust, 0.10)
            if t_comp == 2:
                score += 1
            elif t_comp == 0:
                score -= 1

            d_comp = _comparison(alt_dist, ref_dist, 2.0)
            if d_comp == 0:
                score += 1
            elif d_comp == 2:
                score -= 1

            c_comp = _comparison(alt_cap, ref_cap, 20.0)
            if c_comp == 2:
                score += 1
            elif c_comp == 0:
                score -= 1

            w_comp = _comparison(alt_workload, ref_workload, 20.0)
            if w_comp == 0:
                score += 1
            elif w_comp == 2:
                score -= 1

            if alt_log > ref_log:
                score += 1
            elif alt_log < ref_log:
                score -= 1

            if alt_demand and not ref_demand:
                score += 1
            elif ref_demand and not alt_demand:
                score -= 1

            alt_scores.append(score)

        max_alt_score = max(alt_scores)
        if max_alt_score >= 2:
            tradeoff_bucket = 2
        elif max_alt_score >= 0:
            tradeoff_bucket = 1
        else:
            tradeoff_bucket = 0

    ref_log_str = str(ref.get("logistics", "none")).lower()
    if ref_log_str == "available" or any(str(c.get("logistics", "none")).lower() == "available" for c in candidates):
        logistics_bucket = 0
    else:
        logistics_bucket = 1

    return (q_bucket, expiry_bucket, count_bucket, tradeoff_bucket, logistics_bucket)



class QLearningAgent:
    """Tabular Q-learning over (state, action) where action in {0,1,2}."""

    NUM_ACTIONS = 3

    def __init__(self, alpha=0.1, gamma=0.9, epsilon=0.3, epsilon_decay=0.995, epsilon_min=0.05):
        self.q_table = defaultdict(lambda: [0.0] * self.NUM_ACTIONS)
        self.alpha = alpha
        self.gamma = gamma
        self.epsilon = epsilon
        self.epsilon_decay = epsilon_decay
        self.epsilon_min = epsilon_min
        self.episodes_trained = 0

    def select_action(self, state: tuple, num_available_actions: int) -> int:
        """Epsilon-greedy over only the actions that actually exist (<=3 candidates)."""
        num_available_actions = max(1, min(self.NUM_ACTIONS, num_available_actions))
        if random.random() < self.epsilon:
            return random.randint(0, num_available_actions - 1)
        q_values = self.q_table[state][:num_available_actions]
        max_q = max(q_values)
        # tie-break randomly among equally-best actions
        best = [i for i, v in enumerate(q_values) if v == max_q]
        return random.choice(best)

    def update(self, state: tuple, action: int, reward: float, next_state: tuple = None):
        """
        Q(s,a) += alpha * (reward + gamma * max_a' Q(s',a') - Q(s,a))
        With next_state=None (terminal / single-step episode), the future
        term drops out, per this module's docstring.
        """
        current_q = self.q_table[state][action]
        future_q = max(self.q_table[next_state]) if next_state is not None else 0.0
        target = reward + self.gamma * future_q
        self.q_table[state][action] = current_q + self.alpha * (target - current_q)

    def decay_epsilon(self):
        self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)
        self.episodes_trained += 1

    def save(self, path: str):
        serializable = {"|".join(map(str, k)): v for k, v in self.q_table.items()}
        payload = {
            "q_table": serializable,
            "epsilon": self.epsilon,
            "episodes_trained": self.episodes_trained,
            "alpha": self.alpha,
            "gamma": self.gamma,
        }
        os.makedirs(os.path.dirname(path), exist_ok=True) if os.path.dirname(path) else None
        with open(path, "w") as f:
            json.dump(payload, f, indent=2)

    def load(self, path: str):
        if not os.path.exists(path):
            return
        with open(path) as f:
            payload = json.load(f)
        self.q_table = defaultdict(lambda: [0.0] * self.NUM_ACTIONS)
        for key, values in payload["q_table"].items():
            state = tuple(int(x) for x in key.split("|"))
            self.q_table[state] = values
        self.epsilon = payload.get("epsilon", self.epsilon)
        self.episodes_trained = payload.get("episodes_trained", 0)

    def table_size(self) -> int:
        return len(self.q_table)
