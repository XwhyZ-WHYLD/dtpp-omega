"""
DTPP-Ω — Two-Phase Authorization Engine
=========================================
Authorization proceeds in two phases:

Phase 1 — Hard Gates (binary, C8-compliant)
    Any gate failure → immediate DENY, no score computed.

Phase 2 — Ranking Formula (multiplicative, post-gate only)
    score = weight × confidence × evidence_score
            × independence_score × freshness
            × (1 − coalition_risk) × (1 − composition_risk)

Constitutional constraints applied here:
  C5 — Explainability: every decision produces a traceable explanation.
  C8 — Non-compensatory: single gate failure → denial. No compensation.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class Decision(str, Enum):
    GRANT = "GRANT"
    DENY  = "DENY"


class DenyPhase(str, Enum):
    HARD_GATE = "1_hard_gate"
    RANKING   = "2_ranking"


@dataclass
class AuthorizationRequest:
    """All inputs required for a single authorization decision."""
    # Trust vector fields
    trust_weight:        float
    confidence:          float
    evidence_score:      float
    independence_score:  float
    freshness_score:     float
    coalition_risk:      float
    composition_risk:    float

    # Hard gate inputs
    hard_revocation:     bool
    scope_match:         bool
    constitutional_valid: bool
    budget_epoch_valid:  bool

    # Thresholds (tunable by governance within constitutional bounds)
    evidence_floor:          float = 0.5
    coalition_ceiling:       float = 0.7
    composition_ceiling:     float = 0.7
    grant_threshold:         float = 0.4


@dataclass
class AuthorizationResult:
    """
    The output of an authorization decision.

    C5 — Every decision must produce a deterministic, traceable explanation.
    Black-box authorization is prohibited.
    """
    decision:             Decision
    authorization_score:  Optional[float]   # None if denied in Phase 1
    deny_phase:           Optional[DenyPhase]
    gate_failed:          Optional[str]     # Name of the gate that failed, if Phase 1 deny
    explanation:          str               # Human-readable traceable explanation (C5)

    # Phase 2 factor breakdown (populated if Phase 2 was reached)
    factors:              dict = field(default_factory=dict)


# ── Authorization engine ───────────────────────────────────────────────────────

def authorize(req: AuthorizationRequest) -> AuthorizationResult:
    """
    Execute a two-phase authorization decision.

    Phase 1: Hard gates — binary checks, immediate denial on any failure (C8).
    Phase 2: Multiplicative ranking formula — only reached if all gates pass.
    """

    # ── Phase 1: Hard Gates ────────────────────────────────────────────────
    gates = [
        ("hard_revocation",     req.hard_revocation,
         "Agent is under hard revocation (R3/R4/R5). C8: immediate denial."),

        ("scope_mismatch",      not req.scope_match,
         "Request scope not declared in trust assertion. C3 violation."),

        ("constitutional_invalid", not req.constitutional_valid,
         "Constitutional validity check failed. One or more C1–C11 invariants violated."),

        ("evidence_below_floor", req.evidence_score < req.evidence_floor,
         f"Evidence score {req.evidence_score:.3f} is below floor {req.evidence_floor:.3f}. C4."),

        ("coalition_above_ceiling", req.coalition_risk > req.coalition_ceiling,
         f"Coalition risk {req.coalition_risk:.3f} exceeds ceiling {req.coalition_ceiling:.3f}."),

        ("composition_above_ceiling", req.composition_risk > req.composition_ceiling,
         f"Composition risk {req.composition_risk:.3f} exceeds ceiling {req.composition_ceiling:.3f}."),

        ("budget_epoch_invalid", not req.budget_epoch_valid,
         "Trust assertion exceeds issuer budget for current epoch. C11."),
    ]

    for gate_name, gate_fires, explanation in gates:
        if gate_fires:
            return AuthorizationResult(
                decision=Decision.DENY,
                authorization_score=None,
                deny_phase=DenyPhase.HARD_GATE,
                gate_failed=gate_name,
                explanation=f"DENY [Phase 1 — hard gate: {gate_name}]. {explanation}",
            )

    # ── Phase 2: Ranking Formula ───────────────────────────────────────────
    factors = {
        "trust_weight":       req.trust_weight,
        "confidence":         req.confidence,
        "evidence_score":     req.evidence_score,
        "independence_score": req.independence_score,
        "freshness_score":    req.freshness_score,
        "coalition_factor":   round(1.0 - req.coalition_risk, 6),
        "composition_factor": round(1.0 - req.composition_risk, 6),
    }

    score = (
        req.trust_weight
        * req.confidence
        * req.evidence_score
        * req.independence_score
        * req.freshness_score
        * (1.0 - req.coalition_risk)
        * (1.0 - req.composition_risk)
    )

    if score >= req.grant_threshold:
        explanation = (
            f"GRANT [Phase 2 — ranking]. "
            f"All hard gates passed. "
            f"Authorization score: {score:.4f} ≥ threshold {req.grant_threshold:.4f}. "
            f"Factors: {factors}"
        )
        return AuthorizationResult(
            decision=Decision.GRANT,
            authorization_score=score,
            deny_phase=None,
            gate_failed=None,
            explanation=explanation,
            factors=factors,
        )
    else:
        explanation = (
            f"DENY [Phase 2 — ranking]. "
            f"All hard gates passed but authorization score {score:.4f} "
            f"is below threshold {req.grant_threshold:.4f}. "
            f"Factors: {factors}"
        )
        return AuthorizationResult(
            decision=Decision.DENY,
            authorization_score=score,
            deny_phase=DenyPhase.RANKING,
            gate_failed=None,
            explanation=explanation,
            factors=factors,
        )
