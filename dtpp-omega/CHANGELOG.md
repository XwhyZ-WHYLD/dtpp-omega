# Changelog

All notable changes to DTPP-Ω are documented here.

---

## [3.0.0] — 2026-06-03 — Architecture Freeze Candidate

### Added
- **C11 Trust Scarcity** — constitutional invariant bounding trust issuance per epoch
- **Component 5.10** — Influence Graph Engine (recommendation propagation, decision correlation, information routing)
- **Component 5.11** — Trust Budget Engine enforcing C11
- **Design Principle P5** — Influence is auditable
- **Section 6** — Sentinel selection fully specified: nomination process, seven independence constraints, rotation schedule, meta-sentinel audit
- **Time-bound sentinel arbitration** — every decision carries `binding_until` field (default 180 days). No permanent decisions.
- **Quantified liveness thresholds** — six Mesh Liveness Layer metrics with minimum acceptable values
- **δ function specification** — min() over four normalised inputs; weighted-sum form explicitly prohibited

### Changed
- **Authorization engine** — split into two phases: hard gates (Phase 1) and multiplicative ranking formula (Phase 2). Resolves trust starvation at scale while preserving C8.
- **Trust assertion schema** — added `budget_epoch` field for C11 accounting

### Resolved
- CTO Review Board Finding A: Trust starvation
- CTO Review Board Finding B: Sentinel arbitration permanence
- CTO Review Board Finding C: Missing influence layer
- CTO Review Board Finding D: Sentinel selection under-specified
- CTO Review Board Finding E: Trust inflation / no budget

---

## [2.0.0] — 2026-05-20 — Hardened Specification

### Added
- Constitutional invariants C1–C10 formalised as immutable protocol law
- Evidence scoring formula: min(provenance, tamper, validation) × freshness × diversity × (1 − synthetic_risk)
- Independence score: min() across eight dimensions (C9)
- Coalition risk: max() across seven signals
- R5 Constitutional Emergency five-stage recovery protocol
- Mesh Liveness Layer (qualitative)
- Temporal consistency model with four resolution mechanisms
- δ function inputs declared: f(scope, evidence_age, coalition_risk, independence_score)

### Changed
- Independence aggregation: average → minimum (C9)
- Coalition risk aggregation: average → maximum
- Revocation: broadcast → attenuated wave propagation

---

## [1.0.0] — 2026-05-01 — Technical Brief

### Added
- Initial protocol concept
- Five design principles
- Nine architectural components
- Authorization formula (multiplicative)
- Six revocation classes
- Trust-of-Trust architecture
- Constitutional guard layer
