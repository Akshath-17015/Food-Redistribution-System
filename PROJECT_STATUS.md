# PROJECT STATUS & DECISION LAYER SPECIFICATION

## 1. Current Architecture
The food redistribution simulation executes a multi-stage pipeline for each surplus food offer:
1. **Feasibility Filtering** (`core/filtering.py`): Checks food-type compatibility, NGO capacity, and distance limits.
2. **Confidence Matching & Ranking** (`core/matching.py`): Ranks feasible NGOs using a weighted score of distance penalty, trust score, and offer quantity.
3. **Negotiation Pipeline** (`core/negotiation.py`): Simulates quantity acceptance/rejection per candidate based on workload and shelf life.
4. **Policy Selection** (`core/simulation.py`): Selects winning candidate among accepted candidates (`policy="confidence"` default, `policy="rl"` optional).
5. **Logistics Simulation** (`core/logistics.py`): Assigns vehicle, estimates ETA, and simulates transit (supports optional stochastic travel noise).
6. **Outcome Classification & Rewards** (`core/outcomes.py`, `core/rewards.py`): Determines delivery lifecycle outcome label and computes bounded scalar reward.
7. **Trust Updating** (`core/trust.py`): Updates NGO trust scores based on delivery performance.

---

## 2. Primary Policy: Confidence-Ranked Selection
- **Default Behavior**: `policy="confidence"` in `run_episode()`.
- **Logic**: Selects Candidate 0 (the top-ranked accepted candidate from confidence scoring).
- **Rationale**: Empirically proven counterfactually optimal in **99.41%** of multi-candidate choice decisions.

---

## 3. Optional Policy: Reinforcement Learning (RL)
- **Experimental Behavior**: `policy="rl"` in `run_episode()`.
- **Logic**: Encodes candidate state and selects action among accepted candidates using tabular Q-learning ($\varepsilon$-greedy exploration, $\alpha=0.15, \gamma=0.9$).
- **Backward Compatibility**: `use_rl=True` maps to `policy="rl"`. Q-table updates occur only when `learn=True`.

---

## 4. Current 5-Field RL State Representation
The candidate state (`core/rl.py`) is encoded as a compact 5-element discrete tuple:
1. **Quantity Bucket** (3 categories: small $\le 20$, medium $\le 50$, large $> 50$)
2. **Expiry/Urgency Bucket** (3 categories: urgent $\le 3\text{h}$, moderate $\le 8\text{h}$, relaxed $> 8\text{h}$)
3. **Candidate Count Bucket** (3 categories: 1 candidate, 2 candidates, 3 candidates)
4. **Overall Candidate Tradeoff** (3 categories: Candidate 0 clearly dominant, broadly comparable, alternative candidate better)
5. **Logistics Feasibility Bucket** (3 categories: all available, limited capacity/ETA, none)

---

## 5. Current Reward Structure
Bounded scalar reward $R \in [-1.0, +1.0]$ (`core/rewards.py`):
- **Base Outcome**: $+0.7$ for `early`/`on_time`, $+0.3$ for `late`, $+0.1$ for `partial`, $-1.0$ for `expired`/`failed`.
- **Waste Avoidance Bonus**: $+0.15$ when urgent food ($\le 3\text{h}$) is delivered.
- **Demand Fulfillment Bonus**: Up to $+0.15$ based on proportion of NGO demand fulfilled.
- **Distance Penalty**: Subtractions proportional to distance ratio ($d / d_{\max}$).

---

## 6. Logistics Modes
- **Deterministic Mode** (`stochastic=False`, default): $\text{ETA} = \text{distance} / \text{speed}$. Variance $= 0.000000$.
- **Stochastic Mode** (`stochastic=True`):
  - Multiplicative traffic noise $M_{\text{traffic}} \in [0.75, 1.25]$.
  - Reliability-based vehicle delay penalty ($14.35\%$ trigger rate, mean delay $1.0394\times$).
  - Reproducible with explicit random seeds.

---

## 7. Key Findings (Decision Layer Audit)
Across 10 seeds (Seeds 7–16) and 2,000 evaluation scenarios (1,695 multi-candidate choice decisions):

- **Position-0 Optimality**: **99.41%** of multi-candidate choice decisions favor Position 0 (Confidence Top Candidate).
- **Non-Zero-Action Optimality**: Only **0.59%** of decisions favor Action 1 or Action 2.
- **Theoretical Stochastic Oracle Headroom**: **+0.000162** reward units (+0.022% max theoretical upper bound).
- **Stochastic Preferred-Candidate Changes**: Stochastic travel noise changes the preferred candidate in only **0.24%** of decisions.
- **Conclusion**: Heuristic confidence ranking is structurally near-perfect; tabular RL decision optimization has essentially zero headroom for improvement.

---

## 8. Test Status
- **Unit & Integration Suite** (`tests/test_e2e.py`): **60 / 60 tests PASS** (0 failures, 0 errors, execution time $\approx 0.29\text{s}$).
- **Bytecode Compilation**: All core files (`core/simulation.py`, `core/logistics.py`, `core/rl.py`, `scripts/baseline_comparison.py`) compile with 0 syntax errors.

---

## 9. Known Limitations
- Upstream feasibility filtering and confidence scoring resolve candidate quality so effectively that candidate-level ambiguity is negligible.
- Tabular Q-learning cannot outperform heuristic confidence ranking when oracle headroom is $+0.000162$.

---

## 10. Recommended Next Development Phase
**Freeze the Decision Layer & Shift Focus to Production Backend / Real-World Features**:
1. Integrate real-world routing APIs (OSRM / OpenStreetMap / Google Maps) to replace Euclidean distance.
2. Build production REST APIs / Web UI (FastAPI backend, React frontend) for live donor offers, NGO matching, and driver dispatch.
3. Incorporate real-time inventory tracking and multi-hop hub routing algorithms.
