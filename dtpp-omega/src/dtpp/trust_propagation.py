"""
DTPP-Ω — Trust Propagation Model
==================================
Implements the core propagation formula:

    T(A→C) = T(A→B) × T(B→C) × δ

where δ = min(
              normalize(1 − coalition_risk),
              normalize(independence_score),
              normalize(1 − evidence_age_penalty),
              scope_continuity_factor
          )
and 0 < δ < 1.

Constitutional constraints applied here:
  C2 — Mandatory trust decay: T(n+1) < T(n). No exception.
  C3 — Mandatory scope isolation: propagation blocked outside declared scope.
  C8 — Non-compensatory: δ uses min(), not weighted sum.
  C9 — Weakest-link: min() across all independence dimensions.
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional


# ── Propagation context ────────────────────────────────────────────────────────

@dataclass
class PropagationContext:
    """
    Inputs required to compute the decay factor δ for a single hop.

    Parameters
    ----------
    coalition_risk : float
        Coalition risk score ∈ [0, 1] for the intermediary node. Computed
        by the Coalition Detection Layer as max() across seven signals.
    independence_score : float
        Independence score ∈ [0, 1] for the trust path. Computed as min()
        across eight independence dimensions (C9).
    evidence_age_days : float
        Age of the backing evidence in days. Used to compute evidence_age_penalty.
    evidence_ttl_days : float
        Maximum acceptable evidence age in days (scope-specific parameter).
    scope_continuity : bool
        True if the propagation stays within the same declared scope.
        False triggers a scope_continuity_factor of 0, blocking propagation (C3).
    """
    coalition_risk: float
    independence_score: float
    evidence_age_days: float
    evidence_ttl_days: float
    scope_continuity: bool


# ── Decay factor (δ) ──────────────────────────────────────────────────────────

def compute_delta(ctx: PropagationContext) -> float:
    """
    Compute the adaptive decay factor δ for a propagation hop.

    Uses min() aggregation — consistent with C8 (non-compensatory) and C9
    (weakest-link). A weighted-sum form is explicitly prohibited: it would
    allow a high score in one dimension to compensate for a failure in another.

    Returns δ ∈ (0, 1). Never 0 or 1.
    """
    if not ctx.scope_continuity:
        # C3: propagation outside declared scope is blocked entirely.
        # Return near-zero rather than exactly zero to preserve type contract.
        return 1e-9

    # Normalise each input dimension to [0, 1] range
    coalition_factor   = _clamp(1.0 - ctx.coalition_risk)
    independence_factor = _clamp(ctx.independence_score)
    evidence_age_penalty = _compute_evidence_age_penalty(
        ctx.evidence_age_days, ctx.evidence_ttl_days
    )
    freshness_factor = _clamp(1.0 - evidence_age_penalty)
    scope_factor     = 1.0  # scope_continuity already checked above

    # min() across all four normalised dimensions (C8, C9)
    delta = min(
        coalition_factor,
        independence_factor,
        freshness_factor,
        scope_factor,
    )

    # Clamp to (0, 1) exclusive — C2 guarantees strict decay
    return _clamp(delta, lo=1e-6, hi=1.0 - 1e-6)


def _compute_evidence_age_penalty(age_days: float, ttl_days: float) -> float:
    """
    Linear penalty for evidence age relative to TTL.
    Returns 0.0 when age == 0, 1.0 when age >= ttl.
    """
    if ttl_days <= 0:
        return 1.0
    return min(1.0, age_days / ttl_days)


def _clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


# ── Single-hop propagation ────────────────────────────────────────────────────

def propagate_one_hop(
    weight_ab: float,
    weight_bc: float,
    ctx: PropagationContext,
) -> float:
    """
    Compute the propagated trust weight T(A→C) through intermediary B.

        T(A→C) = T(A→B) × T(B→C) × δ

    C2 guarantees T(A→C) < T(A→B) and T(A→C) < T(B→C).
    """
    delta = compute_delta(ctx)
    propagated = weight_ab * weight_bc * delta

    # C2: enforce strict decay — propagated weight must be less than either input
    assert propagated < weight_ab or weight_ab == 0, (
        "C2 violation: propagated weight is not less than T(A→B)"
    )
    return propagated


# ── Multi-hop chain propagation ───────────────────────────────────────────────

@dataclass
class TrustHop:
    """A single hop in a trust propagation chain."""
    weight: float          # Trust weight on this edge
    context: PropagationContext


def propagate_chain(
    hops: List[TrustHop],
    max_depth: int = 5,
) -> float:
    """
    Compute the delivered trust weight across a chain of hops.

    Enforces maximum propagation depth. Chains exceeding max_depth
    are rejected — they carry no trust.

    Returns the delivered trust weight ∈ (0, 1), or 0.0 if the chain
    is invalid, too long, or produces near-zero weight.

    C2: delivered weight decreases monotonically with depth.
    """
    if not hops:
        return 0.0

    if len(hops) > max_depth:
        # Depth limit exceeded — chain carries no trust
        return 0.0

    delivered = hops[0].weight
    for i in range(1, len(hops)):
        delivered = propagate_one_hop(
            weight_ab=delivered,
            weight_bc=hops[i].weight,
            ctx=hops[i].context,
        )
        # If trust decays below a practical floor, short-circuit
        if delivered < 1e-4:
            return 0.0

    return delivered
