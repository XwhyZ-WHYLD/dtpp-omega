"""
DTPP-Ω — Trust Budget Engine
==============================
Enforces constitutional invariant C11 — Trust Scarcity.

No node may create unlimited trust assertions per epoch.
Rollover is prohibited — unspent budget is voided at epoch end.
This prevents hoarding and burst-attack strategies.

Rationale: Without issuance limits, trust is inflationary.
Cheap endorsements flood the mesh and collapse signal-to-noise ratio.
Scarcity restores informational value to vouching assertions.
"""

from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional


@dataclass
class EpochBudget:
    """
    Trust budget for a single agent in a single epoch.

    Fields
    ------
    agent_id : str
    epoch_id : str
    total_allocation : int
        Maximum assertions issuable in this epoch.
    consumed : int
        Assertions issued so far.
    epoch_start : datetime
    epoch_end : datetime
    budget_class : str
        Budget tier (e.g. "standard", "tier2", "sentinel").
        Higher classes receive larger allocations.
    """
    agent_id:         str
    epoch_id:         str
    total_allocation: int
    consumed:         int
    epoch_start:      datetime
    epoch_end:        datetime
    budget_class:     str = "standard"

    @property
    def remaining(self) -> int:
        return max(0, self.total_allocation - self.consumed)

    @property
    def is_epoch_active(self) -> bool:
        now = datetime.now(timezone.utc)
        return self.epoch_start <= now <= self.epoch_end

    @property
    def is_epoch_expired(self) -> bool:
        return datetime.now(timezone.utc) > self.epoch_end

    def can_issue(self, count: int = 1) -> bool:
        """
        Return True if the agent has sufficient budget to issue `count`
        more assertions in the current epoch.
        """
        if not self.is_epoch_active:
            return False
        return self.remaining >= count

    def consume(self, count: int = 1) -> bool:
        """
        Consume `count` units from the budget.
        Returns True on success, False if insufficient budget.
        Rollover is never granted — C11 is a constitutional invariant.
        """
        if not self.can_issue(count):
            return False
        self.consumed += count
        return True

    def void_at_epoch_end(self) -> None:
        """
        Void unspent budget at epoch end.
        Rollover is prohibited by C11.
        Unspent units are not carried to the next epoch.
        """
        # The budget simply expires — no action needed other than
        # ensuring the next epoch starts with a fresh allocation.
        # This method exists as an explicit documentation hook.
        pass

    def summary(self) -> dict:
        return {
            "agent_id":         self.agent_id,
            "epoch_id":         self.epoch_id,
            "budget_class":     self.budget_class,
            "total_allocation": self.total_allocation,
            "consumed":         self.consumed,
            "remaining":        self.remaining,
            "epoch_active":     self.is_epoch_active,
            "epoch_expired":    self.is_epoch_expired,
        }


# ── Default allocations by budget class ──────────────────────────────────────
# Set by the Constitutional Guard Layer.
# Governance may adjust within constitutional bounds.

BUDGET_CLASS_DEFAULTS: dict[str, int] = {
    "standard":  100,
    "tier2":     250,
    "tier3":     500,
    "sentinel": 1000,
}
