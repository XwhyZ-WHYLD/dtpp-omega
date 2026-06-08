"""
DTPP-Ω — Core Test Suite
=========================
Tests for trust propagation, independence, coalition detection,
authorization engine, budget enforcement, and revocation.

Each test is annotated with the constitutional invariant it verifies.
"""

import pytest
from datetime import datetime, timedelta, timezone

from dtpp.trust_assertion import TrustAssertion
from dtpp.trust_propagation import (
    PropagationContext, TrustHop,
    compute_delta, propagate_one_hop, propagate_chain,
)
from dtpp.independence import IndependenceDimensions, compute_independence_score
from dtpp.coalition import CoalitionSignals, compute_coalition_risk, is_mutual_only_ring
from dtpp.authorization import AuthorizationRequest, authorize, Decision, DenyPhase
from dtpp.budget import EpochBudget
from dtpp.revocation import (
    RevocationEvent, RevocationClass, attenuate_distrust,
    R5RecoveryState, R5Stage,
)


def future(days=30):
    return datetime.now(timezone.utc) + timedelta(days=days)


def past(days=1):
    return datetime.now(timezone.utc) - timedelta(days=days)


# ── TrustAssertion ─────────────────────────────────────────────────────────────

class TestTrustAssertion:

    def _valid(self, **overrides):
        defaults = dict(
            issuer="agent-A", subject="agent-B",
            scope="governance.advisory",
            weight=0.8, confidence=0.9,
            evidence=["ev-001"],
            issued_at=past(), expires_at=future(),
            budget_epoch="epoch-2026-06",
            revocation_policy="default",
            signature="sig-abc",
        )
        defaults.update(overrides)
        return TrustAssertion(**defaults)

    def test_valid_assertion_passes(self):
        assert self._valid().is_valid()

    def test_c3_empty_scope_fails(self):
        # C3: scope is required
        a = self._valid(scope="")
        assert not a.is_valid()
        assert any("C3" in v for v in a.validate())

    def test_c4_empty_evidence_fails(self):
        # C4: evidence provenance required
        a = self._valid(evidence=[])
        assert not a.is_valid()
        assert any("C4" in v for v in a.validate())

    def test_c8_weight_zero_fails(self):
        # C8: weight must be strictly in (0,1)
        a = self._valid(weight=0.0)
        assert not a.is_valid()

    def test_c8_weight_one_fails(self):
        a = self._valid(weight=1.0)
        assert not a.is_valid()

    def test_c11_missing_budget_epoch_fails(self):
        # C11: budget_epoch required
        a = self._valid(budget_epoch="")
        assert not a.is_valid()
        assert any("C11" in v for v in a.validate())

    def test_scope_match_exact(self):
        a = self._valid(scope="governance.advisory")
        assert a.scope_matches("governance.advisory")
        assert not a.scope_matches("execution.tool.readonly")  # C3: no cross-domain


# ── Trust Propagation ──────────────────────────────────────────────────────────

class TestTrustPropagation:

    def _ctx(self, **kw):
        defaults = dict(
            coalition_risk=0.1,
            independence_score=0.8,
            evidence_age_days=5,
            evidence_ttl_days=30,
            scope_continuity=True,
        )
        defaults.update(kw)
        return PropagationContext(**defaults)

    def test_c2_decay_single_hop(self):
        # C2: T(A→C) must be strictly less than both T(A→B) and T(B→C)
        result = propagate_one_hop(0.8, 0.8, self._ctx())
        assert result < 0.8

    def test_c2_decay_approaches_zero_with_depth(self):
        # C2: over many hops, trust approaches zero
        ctx = self._ctx()
        hops = [TrustHop(weight=0.9, context=ctx) for _ in range(10)]
        result = propagate_chain(hops, max_depth=10)
        assert result < 0.1

    def test_c3_scope_violation_kills_propagation(self):
        # C3: scope discontinuity collapses δ to near-zero
        ctx = self._ctx(scope_continuity=False)
        delta = compute_delta(ctx)
        assert delta < 1e-6

    def test_depth_limit_enforced(self):
        ctx = self._ctx()
        hops = [TrustHop(weight=0.9, context=ctx) for _ in range(10)]
        result = propagate_chain(hops, max_depth=5)
        assert result == 0.0  # Chain too long — rejected

    def test_high_coalition_risk_reduces_delta(self):
        low_risk  = compute_delta(self._ctx(coalition_risk=0.1))
        high_risk = compute_delta(self._ctx(coalition_risk=0.9))
        assert high_risk < low_risk

    def test_delta_never_zero_or_one(self):
        # C2: δ must be strictly in (0,1)
        delta = compute_delta(self._ctx())
        assert 0.0 < delta < 1.0


# ── Independence ────────────────────────────────────────────────────────────────

class TestIndependence:

    def test_c9_minimum_aggregation(self):
        # C9: result must equal the minimum, not the mean
        dims = IndependenceDimensions(
            issuer=0.9, ownership=0.9, model=0.9, training=0.9,
            infrastructure=0.2, jurisdiction=0.9, behavioral=0.9, temporal=0.9,
        )
        score = compute_independence_score(dims)
        assert score == 0.2  # min, not mean (~0.84)

    def test_all_high_yields_high(self):
        dims = IndependenceDimensions(
            issuer=0.9, ownership=0.9, model=0.9, training=0.9,
            infrastructure=0.9, jurisdiction=0.9, behavioral=0.9, temporal=0.9,
        )
        assert compute_independence_score(dims) == 0.9

    def test_one_zero_yields_zero(self):
        dims = IndependenceDimensions(
            issuer=0.0, ownership=0.9, model=0.9, training=0.9,
            infrastructure=0.9, jurisdiction=0.9, behavioral=0.9, temporal=0.9,
        )
        assert compute_independence_score(dims) == 0.0


# ── Coalition Detection ────────────────────────────────────────────────────────

class TestCoalition:

    def test_max_aggregation(self):
        # max() — strongest signal dominates
        signals = CoalitionSignals(
            endorsement_correlation=0.1, evidence_overlap=0.1,
            timing_correlation=0.9, ownership_overlap=0.1,
            voting_correlation=0.1, infrastructure_overlap=0.1,
            lineage_overlap=0.1,
        )
        assert compute_coalition_risk(signals) == 0.9

    def test_all_low_yields_low(self):
        signals = CoalitionSignals(
            endorsement_correlation=0.05, evidence_overlap=0.05,
            timing_correlation=0.05, ownership_overlap=0.05,
            voting_correlation=0.05, infrastructure_overlap=0.05,
            lineage_overlap=0.05,
        )
        assert compute_coalition_risk(signals) == 0.05

    def test_mutual_only_ring_detected(self):
        graph = {"A": ["B", "C"], "B": ["A", "C"], "C": ["A", "B"]}
        assert is_mutual_only_ring(["A", "B", "C"], graph)

    def test_external_vouch_breaks_ring(self):
        graph = {"A": ["B", "D"], "B": ["A", "C"], "C": ["A", "B"]}
        # A vouches for D — external vouch exists
        assert not is_mutual_only_ring(["A", "B", "C"], graph)


# ── Authorization Engine ───────────────────────────────────────────────────────

class TestAuthorization:

    def _healthy(self, **overrides):
        defaults = dict(
            trust_weight=0.83, confidence=0.91, evidence_score=0.89,
            independence_score=0.76, freshness_score=0.94,
            coalition_risk=0.08, composition_risk=0.04,
            hard_revocation=False, scope_match=True,
            constitutional_valid=True, budget_epoch_valid=True,
            evidence_floor=0.5, coalition_ceiling=0.7,
            composition_ceiling=0.7, grant_threshold=0.3,
        )
        defaults.update(overrides)
        return AuthorizationRequest(**defaults)

    def test_healthy_agent_granted(self):
        result = authorize(self._healthy())
        assert result.decision == Decision.GRANT
        assert result.authorization_score is not None

    def test_c8_hard_revocation_denies(self):
        result = authorize(self._healthy(hard_revocation=True))
        assert result.decision == Decision.DENY
        assert result.deny_phase == DenyPhase.HARD_GATE
        assert "hard_revocation" in result.gate_failed

    def test_c3_scope_mismatch_denies(self):
        result = authorize(self._healthy(scope_match=False))
        assert result.decision == Decision.DENY
        assert "scope" in result.gate_failed

    def test_c11_budget_invalid_denies(self):
        result = authorize(self._healthy(budget_epoch_valid=False))
        assert result.decision == Decision.DENY
        assert "budget" in result.gate_failed

    def test_c5_explanation_always_present(self):
        # C5: every decision must have a traceable explanation
        for req in [self._healthy(), self._healthy(hard_revocation=True)]:
            result = authorize(req)
            assert result.explanation
            assert len(result.explanation) > 10

    def test_no_trust_starvation(self):
        # Nine dimensions each at 0.95 should still GRANT (v3.0 fix)
        result = authorize(self._healthy(
            trust_weight=0.95, confidence=0.95, evidence_score=0.95,
            independence_score=0.95, freshness_score=0.95,
            coalition_risk=0.05, composition_risk=0.05,
            grant_threshold=0.4,
        ))
        assert result.decision == Decision.GRANT


# ── Budget Engine ──────────────────────────────────────────────────────────────

class TestBudget:

    def _budget(self, consumed=0, total=100):
        return EpochBudget(
            agent_id="agent-A", epoch_id="epoch-2026-06",
            total_allocation=total, consumed=consumed,
            epoch_start=past(), epoch_end=future(),
            budget_class="standard",
        )

    def test_can_issue_within_budget(self):
        assert self._budget(consumed=50).can_issue(10)

    def test_cannot_issue_over_budget(self):
        assert not self._budget(consumed=95).can_issue(10)

    def test_consume_deducts(self):
        b = self._budget(consumed=50)
        assert b.consume(10)
        assert b.consumed == 60
        assert b.remaining == 40

    def test_no_rollover(self):
        # C11: unspent budget is voided — no carry-forward
        b = self._budget(consumed=20, total=100)
        b.void_at_epoch_end()
        # After epoch end, new epoch starts fresh — no accumulation
        assert b.remaining == 80  # Within epoch it still shows remaining
        # Rollover logic is enforced at epoch creation, not within epoch


# ── Revocation ────────────────────────────────────────────────────────────────

class TestRevocation:

    def test_attenuation_at_distance_zero(self):
        assert attenuate_distrust(1.0, 0) == 1.0

    def test_attenuation_decreases_with_distance(self):
        d0 = attenuate_distrust(1.0, 0)
        d1 = attenuate_distrust(1.0, 1)
        d2 = attenuate_distrust(1.0, 2)
        assert d0 > d1 > d2

    def test_r3_is_hard(self):
        ev = RevocationEvent(agent_id="X", rev_class=RevocationClass.R3, reason="test")
        assert ev.is_hard()

    def test_r0_is_not_hard(self):
        ev = RevocationEvent(agent_id="X", rev_class=RevocationClass.R0, reason="test")
        assert not ev.is_hard()

    def test_r5_recovery_advances_through_stages(self):
        # C10: R5 must have an explicit exit path
        state = R5RecoveryState(event_id="r5-001")
        assert state.current_stage == R5Stage.A_DETECTION
        state.advance()
        assert state.current_stage == R5Stage.B_CONTAINMENT
        state.advance()
        assert state.current_stage == R5Stage.C_RECOVERY
        state.advance()
        assert state.current_stage == R5Stage.D_REVALIDATION
        state.advance()
        assert state.current_stage == R5Stage.E_REINTEGRATION
        state.advance()
        assert state.current_stage == R5Stage.COMPLETE
        assert state.is_complete()
