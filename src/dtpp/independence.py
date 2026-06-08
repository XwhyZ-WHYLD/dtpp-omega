"""
DTPP-Ω — Independence Accounting Engine
=========================================
Measures whether trust sources are genuinely independent.
Correlated endorsements count as a single weak signal regardless of count.

Constitutional constraint:
  C9 — Weakest-link independence: min() across all eight dimensions. No averaging.
"""

from __future__ import annotations
from dataclasses import dataclass


@dataclass
class IndependenceDimensions:
    """
    Eight independence dimensions. Each ∈ [0, 1].

    A score of 1.0 means fully independent in that dimension.
    A score of 0.0 means fully correlated (no independence).
    """
    issuer: float          # Are the issuers independently operated?
    ownership: float       # Do the issuers have independent ownership?
    model: float           # Do the agents use different model families?
    training: float        # Were the models trained on independent datasets?
    infrastructure: float  # Do the agents run on independent infrastructure?
    jurisdiction: float    # Are the agents under independent jurisdictions?
    behavioral: float      # Do the agents exhibit behaviorally independent patterns?
    temporal: float        # Were the agents deployed at independent times?

    def validate(self) -> list[str]:
        violations = []
        for dim_name, val in self.__dict__.items():
            if not (0.0 <= val <= 1.0):
                violations.append(
                    f"Independence dimension '{dim_name}' = {val} is out of [0,1]."
                )
        return violations


def compute_independence_score(dims: IndependenceDimensions) -> float:
    """
    Compute independence score as the minimum across all eight dimensions.

    This is constitutional invariant C9. Averaging is prohibited.

    Rationale: multiple correlated endorsements — from agents sharing
    lineage, ownership, infrastructure, or behaviour — count as a single
    weak signal regardless of how many there are. One compromised dimension
    dominates the result.
    """
    violations = dims.validate()
    if violations:
        raise ValueError(f"Invalid independence dimensions: {violations}")

    return min(
        dims.issuer,
        dims.ownership,
        dims.model,
        dims.training,
        dims.infrastructure,
        dims.jurisdiction,
        dims.behavioral,
        dims.temporal,
    )
    # NOTE: do not replace with mean(), weighted_mean(), or any averaging form.
    # C9 is a constitutional invariant. Averaging is explicitly prohibited.
