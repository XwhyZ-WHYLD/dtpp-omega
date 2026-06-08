"""
DTPP-Ω — Revocation System
============================
Six revocation classes graduated by severity.

Revocation propagates as an attenuated wave — full distrust at source,
diminishing effect at graph distance — preventing cascade collapse.

    distrust(C) = distrust(B) × α^dist(B,C)    where α ∈ (0,1)

Constitutional constraint:
  C10 — Recovery path requirement: every emergency state (including R5)
         must define an explicit recovery path. No irreversible condition.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional


class RevocationClass(str, Enum):
    R0 = "R0_information"
    R1 = "R1_soft_distrust"
    R2 = "R2_scoped_suspension"
    R3 = "R3_hard_revocation"
    R4 = "R4_quarantine"
    R5 = "R5_constitutional_emergency"


REVOCATION_DESCRIPTIONS = {
    RevocationClass.R0: "Awareness signal only. No operational effect. Logged for audit.",
    RevocationClass.R1: "Attenuated distrust propagation. Trust weight reduced at graph distance.",
    RevocationClass.R2: "Temporary suspension within declared scopes.",
    RevocationClass.R3: "Immediate invalidation. All derived trust from this node is voided.",
    RevocationClass.R4: "Execution isolation. No mesh participation permitted.",
    RevocationClass.R5: "Protocol-level threat state. Five-stage recovery protocol activated. C10 guarantees exit path.",
}


@dataclass
class RevocationEvent:
    """A revocation event against a specific agent."""
    agent_id:    str
    rev_class:   RevocationClass
    reason:      str
    issued_at:   datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    issued_by:   str = "constitutional_guard"
    scope:       Optional[str] = None   # Required for R2 (scoped suspension)

    def is_hard(self) -> bool:
        """Returns True for R3, R4, R5 — classes that trigger hard gate denial."""
        return self.rev_class in (
            RevocationClass.R3,
            RevocationClass.R4,
            RevocationClass.R5,
        )


# ── Revocation wave attenuation ───────────────────────────────────────────────

def attenuate_distrust(
    source_distrust: float,
    graph_distance: int,
    alpha: float = 0.5,
) -> float:
    """
    Compute the attenuated distrust signal at a given graph distance
    from the revoked node.

        distrust(C) = distrust(B) × α^dist(B,C)

    Parameters
    ----------
    source_distrust : float ∈ [0, 1]
        Full distrust at the source node (typically 1.0 for R3/R4).
    graph_distance : int
        Graph distance from the revoked node to the target node.
    alpha : float ∈ (0, 1)
        Attenuation factor. Default 0.5 (halves with each hop).
        Tunable by governance within constitutional bounds.

    Returns attenuated distrust ∈ [0, 1].

    Rationale: Full revocation at source; partial suspension at distance 1;
    flag-for-revalidation at threshold. Prevents cascade collapse from a
    single revocation event voiding the trust of all topologically adjacent
    nodes regardless of their own standing.
    """
    if graph_distance == 0:
        return source_distrust
    return source_distrust * (alpha ** graph_distance)


# ── R5 Recovery Protocol ──────────────────────────────────────────────────────

class R5Stage(str, Enum):
    A_DETECTION    = "A_Detection"
    B_CONTAINMENT  = "B_Containment"
    C_RECOVERY     = "C_Recovery"
    D_REVALIDATION = "D_Revalidation"
    E_REINTEGRATION = "E_Reintegration"
    COMPLETE       = "Complete"


R5_STAGE_DESCRIPTIONS = {
    R5Stage.A_DETECTION:    "Threat identified. R5 declared. Affected agents quarantined. Constitutional Guard activated.",
    R5Stage.B_CONTAINMENT:  "Compromised trust path propagation halted. Revocation attenuation applied to affected subgraph.",
    R5Stage.C_RECOVERY:     "Node state repaired. Evidence revalidated. Cryptographic keys rotated. Influence vectors reset.",
    R5Stage.D_REVALIDATION: "Independent sentinel review. Cross-audit by non-affiliated sentinels. Prior arbitration reviewed.",
    R5Stage.E_REINTEGRATION:"Trust vectors rebuilt incrementally. No immediate restoration. Influence monitoring elevated 90 days.",
    R5Stage.COMPLETE:       "R5 recovery complete. Mesh restored. C10 satisfied.",
}


@dataclass
class R5RecoveryState:
    """
    Tracks progress through the R5 five-stage recovery protocol.
    C10 guarantees this process always has an exit path.
    """
    event_id:       str
    current_stage:  R5Stage = R5Stage.A_DETECTION
    declared_at:    datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    stage_history:  list = field(default_factory=list)

    def advance(self) -> R5Stage:
        """Advance to the next recovery stage."""
        sequence = [
            R5Stage.A_DETECTION,
            R5Stage.B_CONTAINMENT,
            R5Stage.C_RECOVERY,
            R5Stage.D_REVALIDATION,
            R5Stage.E_REINTEGRATION,
            R5Stage.COMPLETE,
        ]
        idx = sequence.index(self.current_stage)
        if idx < len(sequence) - 1:
            self.stage_history.append({
                "from":       self.current_stage,
                "timestamp":  datetime.now(timezone.utc).isoformat(),
            })
            self.current_stage = sequence[idx + 1]
        return self.current_stage

    def is_complete(self) -> bool:
        return self.current_stage == R5Stage.COMPLETE

    def description(self) -> str:
        return R5_STAGE_DESCRIPTIONS[self.current_stage]
