# RFC-0005: Distributed Trust Propagation Protocol (DTPP-Ω)

**Status:** Draft
**Version:** 0.1 (stub)
**Programme:** UCS / EchoNet Architecture — XWHYZ-WHYLD
**Author:** Roshan George Thomas
**ORCID:** 0009-0002-1175-7749
**Created:** 2026-06-03
**Related:** [DTPP-Ω v3.0 Specification](../docs/DTPP-Omega_v3_Spec.md)

---

## Abstract

This RFC specifies the Distributed Trust Propagation Protocol (DTPP-Ω) for the
UCS / EchoNet agent mesh. DTPP-Ω defines how trust assertions are formed,
propagated, attenuated, scoped, budgeted, and revoked across a decentralised
autonomous agent mesh without a central authority.

This RFC is grounded in the DTPP-Ω v3.0 architecture. It resolves three open
items left unspecified in the architecture document and constitutes the
authoritative implementation specification.

---

## 1. Motivation

The 2026 UCS/EchoNet stack provides:
- **UCS** — portable cognitive identity per agent
- **SOλ-MX10** — execution gating
- **Governance v1** — local trust scoring within bounded contexts

None addresses inter-agent trust propagation across a decentralised mesh.
Backcasting analysis identifies this absence as a structural cause of
hypothesised civilisational-scale alignment failures (Drift Events, 2039–2042).

DTPP-Ω is the architectural response.

---

## 2. Constitutional Invariants

*See [DTPP-Ω v3.0 Specification §1](../docs/DTPP-Omega_v3_Spec.md) for the
full invariant table. All eleven invariants (C1–C11) are binding on this RFC
and on all implementations.*

---

## 3. Open Items to Be Resolved in This RFC

The following three items were left open in the v3.0 architecture document.
This RFC must fully specify all three before the architecture freeze is declared.

### 3.1 δ Function Specification

**What must be specified:**
The functional form of `δ = f(scope, evidence_age, coalition_risk, independence_score)`.

**Constraint:** The form must use minimum or product aggregation. Weighted-sum
is prohibited — it would permit compensation across dimensions, violating C8.

**Status:** 🔲 To be specified

```
δ = min(
      normalize(1 − coalition_risk),
      normalize(independence_score),
      normalize(1 − evidence_age_penalty),
      scope_continuity_factor
    )
```

*Normalization rules for each input dimension to be specified here.*

---

### 3.2 Quantified Liveness Thresholds

**What must be specified:**
Minimum acceptable values and measurement methodology for each of the six
Mesh Liveness Layer metrics.

**Status:** ✅ Resolved in v3.0 architecture (Section 9)

| Metric | Minimum Threshold |
|---|---|
| Trust availability | ≥ 99.5% within SLA |
| Mesh connectivity | ≥ 95% of pairs at depth ≤ n_max |
| Decision latency | p99 ≤ 500ms |
| Recovery latency | R5 Stage E ≤ 72 hours from Stage A |
| Revalidation throughput | ≥ 200 agents/hour during recovery |
| Trust convergence | ≥ 90% of vectors stable within 7 days |

---

### 3.3 Sentinel Selection Mechanism

**What must be specified:**
Who selects sentinels, by what process, and under what independence guarantee.

**Status:** ✅ Resolved in v3.0 architecture (Section 6)

*Full specification: distributed nomination, seven independence constraints,
18-month maximum tenure, time-bound arbitration (binding_until: 180 days default).*

---

## 4. Trust Assertion Schema

```json
{
  "issuer":            "<agent_id>",
  "subject":           "<agent_id>",
  "scope":             "<domain>",
  "weight":            0.82,
  "confidence":        0.91,
  "evidence":          ["<evidence_id>"],
  "issued_at":         "<ISO-8601>",
  "expires_at":        "<ISO-8601>",
  "budget_epoch":      "<epoch_id>",
  "revocation_policy": "<policy_ref>",
  "signature":         "<cryptographic_sig>"
}
```

---

## 5. Propagation Model

```
T(A→C)  =  T(A→B) × T(B→C) × δ

where δ = min(
            normalize(1 − coalition_risk),
            normalize(independence_score),
            normalize(1 − evidence_age_penalty),
            scope_continuity_factor
          )
and 0 < δ < 1
```

---

## 6. Authorization Engine

### Phase 1 — Hard Gates

Deny immediately if ANY:
- `hard_revocation == true`
- `scope_match == false`
- `constitutional_valid == false`
- `evidence_score < floor`
- `coalition_risk > ceiling`
- `composition_risk > ceiling`
- `budget_epoch_valid == false`

### Phase 2 — Ranking Formula

```
score = weight × confidence × evidence_score
        × independence_score × freshness
        × (1 − coalition_risk)
        × (1 − composition_risk)
```

---

## 7. Revocation Classes

| Class | Name | Effect |
|---|---|---|
| R0 | Information | Awareness only |
| R1 | Soft distrust | Attenuated propagation |
| R2 | Scoped suspension | Temporary scope-specific |
| R3 | Hard revocation | Immediate invalidation |
| R4 | Quarantine | Execution isolation |
| R5 | Constitutional emergency | Five-stage recovery protocol |

---

## 8. Implementation Notes

*To be completed.*

---

## 9. Test Requirements

*To be completed. See `tests/test_trust_propagation.py` for initial coverage.*

---

## 10. References

- DTPP-Ω Technical Brief v1.0
- DTPP-Ω v2.0 Hardened Specification
- DTPP-Ω v3.0 Agent Trust Layer — Hardened Final Design
- UCS/EchoNet: https://doi.org/10.5281/zenodo.19533332
- Zenodo: https://doi.org/10.5281/zenodo.20521866
