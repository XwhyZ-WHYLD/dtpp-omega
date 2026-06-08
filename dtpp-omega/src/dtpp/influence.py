"""
DTPP-Ω — Influence Graph Engine
==================================
Tracks informal influence — the capacity of an agent to shape decisions
of other agents without holding formal trust or authority relationships.

An agent that cannot authorize but can route information to 1,000 agents
that can is a threat the trust model alone cannot see.

Design principle P5: Influence is auditable.
Constitutional constraint C6: Influence flows are subject to the same
auditability requirement as trust relationships.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


@dataclass
class InfluenceVector:
    """
    Per-agent, per-scope influence measurement.

    Fields
    ------
    agent_id : str
    scope : str
        Influence is scope-bounded (C3 applies).
    recommendation_propagation : float ∈ [0, 1]
        Rate at which this agent's recommendations are adopted by other agents,
        regardless of formal trust relationships.
    decision_correlation : float ∈ [0, 1]
        Statistical correlation between this agent's actions and subsequent
        actions by other agents — a proxy for undeclared leadership.
    information_routing : float ∈ [0, 1]
        Graph centrality measure — how often this agent is an intermediary
        in information flows between other agents.
    influence_reach : int
        Count of agents within the configured hop radius whose decisions are
        statistically influenced by this agent.
    last_updated : datetime
    """
    agent_id:                    str
    scope:                       str
    recommendation_propagation:  float
    decision_correlation:        float
    information_routing:         float
    influence_reach:             int
    last_updated:                datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    def validate(self) -> list[str]:
        violations = []
        for dim, val in [
            ("recommendation_propagation", self.recommendation_propagation),
            ("decision_correlation",       self.decision_correlation),
            ("information_routing",        self.information_routing),
        ]:
            if not (0.0 <= val <= 1.0):
                violations.append(f"Influence dimension '{dim}' = {val} out of [0,1].")
        if self.influence_reach < 0:
            violations.append("influence_reach must be non-negative.")
        return violations

    def is_disproportionate(
        self,
        trust_budget_remaining: int,
        reach_per_budget_ceiling: float = 5.0,
    ) -> bool:
        """
        Flag whether this agent's influence reach is disproportionate
        relative to its trust budget allocation.

        An agent with high influence reach but low trust budget standing
        is a governance review target.

        Parameters
        ----------
        trust_budget_remaining : int
            Agent's remaining trust budget for the current epoch.
        reach_per_budget_ceiling : float
            Maximum acceptable ratio of influence_reach to budget_remaining.
            Default: 5.0 (configurable by governance).
        """
        if trust_budget_remaining == 0:
            # Any positive reach with zero budget is disproportionate
            return self.influence_reach > 0
        ratio = self.influence_reach / trust_budget_remaining
        return ratio > reach_per_budget_ceiling

    def summary(self) -> dict:
        return {
            "agent_id":                   self.agent_id,
            "scope":                      self.scope,
            "recommendation_propagation": self.recommendation_propagation,
            "decision_correlation":       self.decision_correlation,
            "information_routing":        self.information_routing,
            "influence_reach":            self.influence_reach,
            "last_updated":               self.last_updated.isoformat(),
        }


@dataclass
class InfluenceAlert:
    """
    Generated when an agent's influence is flagged for governance review.
    Auditable under C6.
    """
    agent_id:               str
    scope:                  str
    reason:                 str
    influence_reach:        int
    trust_budget_remaining: int
    flagged_at:             datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
