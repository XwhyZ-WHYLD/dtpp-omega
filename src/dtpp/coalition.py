"""
DTPP-Ω — Coalition Detection Layer
=====================================
Detects trust cartels — coordinated clusters of agents that cross-vouch
to manufacture artificial trust depth.

Coalition risk is computed as max() across seven signals.
This prevents adversaries from hiding behind averaged scores.
"""

from __future__ import annotations
from dataclasses import dataclass


@dataclass
class CoalitionSignals:
    """
    Seven coalition detection signals. Each ∈ [0, 1].

    A score of 1.0 means maximum cartel signal in that dimension.
    A score of 0.0 means no signal detected.
    """
    endorsement_correlation: float  # Are endorsements suspiciously correlated?
    evidence_overlap: float         # Do agents share the same evidence objects?
    timing_correlation: float       # Are vouching events suspiciously synchronized?
    ownership_overlap: float        # Do agents share ownership structures?
    voting_correlation: float       # Do agents vote together in governance?
    infrastructure_overlap: float   # Do agents share infrastructure?
    lineage_overlap: float          # Do agents share model/training lineage?

    def validate(self) -> list[str]:
        violations = []
        for signal_name, val in self.__dict__.items():
            if not (0.0 <= val <= 1.0):
                violations.append(
                    f"Coalition signal '{signal_name}' = {val} is out of [0,1]."
                )
        return violations


def compute_coalition_risk(signals: CoalitionSignals) -> float:
    """
    Compute coalition risk as the maximum across all seven signals.

    Rationale: an adversary should not be able to hide a strong coalition
    signal in one dimension by performing well on six others. The strongest
    evidence of compromise dominates. This mirrors the weakest-link philosophy
    of C9 applied to the attack detection dimension.

    NOTE: do not replace with mean() or weighted_mean().
    The max() form is architecturally required.
    """
    violations = signals.validate()
    if violations:
        raise ValueError(f"Invalid coalition signals: {violations}")

    return max(
        signals.endorsement_correlation,
        signals.evidence_overlap,
        signals.timing_correlation,
        signals.ownership_overlap,
        signals.voting_correlation,
        signals.infrastructure_overlap,
        signals.lineage_overlap,
    )


def is_mutual_only_ring(agent_ids: list[str], vouching_graph: dict[str, list[str]]) -> bool:
    """
    Detect a closed mutual-only vouching ring.

    A mutual-only ring is a set of agents where every agent has vouched
    only for other agents in the same set — with no external vouching paths.
    These are rejected by definition as unverifiable (Sybil resistance).

    Parameters
    ----------
    agent_ids : list of agent IDs forming the suspected ring
    vouching_graph : dict mapping agent_id → list of agents it has vouched for

    Returns True if the group forms a closed mutual-only ring.
    """
    agent_set = set(agent_ids)
    for agent in agent_ids:
        vouched_for = set(vouching_graph.get(agent, []))
        external_vouches = vouched_for - agent_set
        if external_vouches:
            # Agent has at least one external vouch — not a closed ring
            return False
    return True
