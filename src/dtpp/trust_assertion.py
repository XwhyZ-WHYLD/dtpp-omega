"""
DTPP-Ω — Trust Assertion
========================
The atomic unit of the trust layer. Every trust relationship must be expressed
as a signed, scoped, time-bounded, budget-accounted trust assertion.

Constitutional constraints applied here:
  C3 — Mandatory scope isolation (scope field required)
  C4 — Evidence provenance (evidence list must not be empty)
  C8 — Non-compensatory (weight/confidence cannot be 0 or 1)
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import List, Optional


@dataclass
class TrustAssertion:
    """
    A signed, scoped, time-bounded trust assertion.

    Fields
    ------
    issuer : str
        Cryptographic agent ID of the vouching agent (UCS identity).
    subject : str
        Cryptographic agent ID of the vouched agent (UCS identity).
    scope : str
        Domain scope — e.g. "identity.attestation", "governance.advisory",
        "execution.tool.readonly". Trust is ONLY valid within this scope (C3).
    weight : float
        Trust weight ∈ (0, 1). Values of 0.0 or 1.0 are prohibited —
        encoding certainty is architecturally invalid.
    confidence : float
        Issuer confidence in the assertion ∈ (0, 1).
    evidence : List[str]
        References to verifiable, provenanced evidence objects.
        An empty list is invalid (C4).
    issued_at : datetime
        Issuance timestamp (UTC).
    expires_at : datetime
        Expiry timestamp (UTC). Perpetual assertions are prohibited.
    budget_epoch : str
        Trust budget epoch reference. Every assertion is charged against
        the issuer's epoch allocation (C11).
    revocation_policy : str
        Reference to the applicable revocation policy.
    signature : str
        Cryptographic signature over the full assertion.
        Unsigned assertions are invalid.
    """

    issuer: str
    subject: str
    scope: str
    weight: float
    confidence: float
    evidence: List[str]
    issued_at: datetime
    expires_at: datetime
    budget_epoch: str
    revocation_policy: str
    signature: str

    # ── Validation ────────────────────────────────────────────────────────────

    def validate(self) -> list[str]:
        """
        Validate the assertion against constitutional constraints.

        Returns a list of violation strings. An empty list means valid.
        """
        violations = []

        # C3 — scope must be declared and non-empty
        if not self.scope or not self.scope.strip():
            violations.append("C3: scope is required and must be non-empty.")

        # C4 — evidence must not be empty
        if not self.evidence:
            violations.append("C4: evidence list must not be empty. "
                               "Trust without provenance is invalid.")

        # C8 — weight and confidence must be strictly in (0, 1)
        if not (0.0 < self.weight < 1.0):
            violations.append(
                f"C8: weight must be in (0, 1) exclusive. Got {self.weight}. "
                "Encoding certainty (0 or 1) is prohibited."
            )
        if not (0.0 < self.confidence < 1.0):
            violations.append(
                f"C8: confidence must be in (0, 1) exclusive. Got {self.confidence}."
            )

        # Temporal validity
        if self.expires_at <= self.issued_at:
            violations.append("expires_at must be after issued_at. "
                               "Perpetual assertions are prohibited.")

        now = datetime.now(timezone.utc)
        if self.expires_at <= now:
            violations.append("Assertion has expired.")

        # Signature must be present
        if not self.signature or not self.signature.strip():
            violations.append("Unsigned assertions are invalid.")

        # Budget epoch must be declared (C11)
        if not self.budget_epoch or not self.budget_epoch.strip():
            violations.append("C11: budget_epoch must be declared. "
                               "Every assertion must be charged against an epoch budget.")

        return violations

    def is_valid(self) -> bool:
        return len(self.validate()) == 0

    def is_expired(self) -> bool:
        return datetime.now(timezone.utc) >= self.expires_at

    def scope_matches(self, requested_scope: str) -> bool:
        """
        Check whether this assertion covers the requested scope.
        Exact match only — scope inference is prohibited (C3).
        """
        return self.scope.strip() == requested_scope.strip()
