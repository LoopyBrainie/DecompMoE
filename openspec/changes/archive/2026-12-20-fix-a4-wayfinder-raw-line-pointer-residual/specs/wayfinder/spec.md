# Spec Delta

## MODIFIED Requirements

### Requirement: Isotropic Squared-Chord Distance And Bounded Beta

The system MUST measure distance between `C_t^l` and `c_i^l` using the isotropic squared-chord distance `d(C, c_i) = 1 − C^T c_i ∈ [0, 2]`. The system MUST parameterize the inverse-temperature using the **parameterization-space** form `β^param(γ) = β_min + (β_max − β_min) · Sigmoid(γ)` with `β_min = 0.1` and `β_max = 32`. The corresponding logit MUST be `logit = β · (C^T c − 1) ∈ [−2β, 0]`. The system MUST bound `‖∂logit/∂C‖₂` and `‖∂logit/∂c_i‖₂` by ` ≤ β_max = 32`, and `|∂logit/∂γ_i|` by ` ≤ 0.5(β_max − β_min) = 15.95`, as hard numerical-stability guarantees derived from ticket A4-1.

**Operational-domain override (Invariant 3)**: per-phase effective β MUST be:
- **Phase 1**: `β^eff = 1.0` (fixed, regardless of `γ`).
- **Phase 2–3**: `β^eff = Clamp(β^param(γ), 1.0, β_max(t))` where `β_max(t)` is the phase-driven schedule (`1.0 → 4.0` in Phase 2, `4.0 → 16.0` in Phase 3).
- **Phase 4**: `β^eff = 1.0 + 31.0 · Sigmoid(γ')` — continuous reparameterization. On entering Phase 4, `γ` MUST be reset to `γ' = ln((β_{p3} − 1) / (32 − β_{p3}))` so `β^eff` is continuous at the boundary, and AdamW momentum MUST be reset for `γ` (per A6b-1).

`β_min = 0.1` exists to keep `σ'(γ)` non-degenerate in the parameterization space (e.g., `γ_init ≈ −3.5` gives `β_0 ≈ 1.035` with healthy gradient `σ'(−3.5) ≈ 0.02845`, verified at 50-digit mpmath precision `σ'(−3.5) = 0.0284530238797355598396878271273`). The operational-domain floor `1.0` in Phase 4 is independent and exists to prevent routing resonance.

Per-expert scalar weights `w_i` MUST NOT appear in the logit; the mixing weight for top-k routing IS the softmax probability `p_i` (per A4-2 and CLAUDE.md §6). `w_i` MUST NOT appear in any stage, in any formulation, in any reserved form.

**Source:** `wayfinder/tickets/A4-1.md`, `wayfinder/tickets/A4-2.md`, `wayfinder/tickets/A6b-1.md`

#### Scenario: Distance is bounded and gradient-safe
- **WHEN** any `(C, c_i)` pair on the unit sphere is fed into the gating function
- **THEN** the distance lies in `[0, 2]` and the per-component gradient magnitude stays below or equal to `β_max = 32`

#### Scenario: w_i is absent from the logit
- **WHEN** the logit is computed for gating
- **THEN** no learnable per-expert scalar weight `w_i` participates in `logit = β(C^T c − 1)`; mixing weights are exactly the softmax probabilities `p_i`

#### Scenario: σ'(−3.5) narrative precision matches 50-digit mpmath within 4 significant figures (narrative form)
- **WHEN** `σ'(γ) = σ(γ) · (1 − σ(γ))` is evaluated at `γ = −3.5`
- **THEN** the narrative value `σ'(−3.5) ≈ 0.02845` matches the 50-digit mpmath value `0.0284530238797355598396878271273` rounded to 4 significant figures (round-half-up at 5dp or truncate-then-format, both yield `0.02845`); the 5-sig-fig truncation would yield `0.028453`, NOT displayed; the discrepancy is intentional — narrative precision is 4 sig figs to align with `β_0 ≈ 1.035` (4 sig fig) closed-form style elsewhere in this Requirement (per Decision 4 of change `01-fix-ticket-stale-numerical-4file-batch` proposal); this is the "healthy gradient" health-check anchor for the cold-start region `γ_init ≈ −3.5`

#### Scenario: MVPConfig.beta_initial default derives from spec closed-form β_min + (β_max−β_min)·σ(γ_init), NOT self-referential literal
- **WHEN** `MVPConfig().beta_initial` is asserted against a pytest.approx value
- **THEN** the expected value MUST be derived from the spec closed form `β_min + (β_max − β_min) · Sigmoid(γ_init)` with `β_min = 0.1`, `β_max = 32`, `γ_init = −3.5` (i.e., `0.1 + 31.9·σ(−3.5) ≈ 1.035060`, narrative `≈ 1.035` per this Requirement (`#req-7`)); the assertion MUST NOT degenerate to a self-referential comparison against a hard-coded literal that equals `MVPConfig.beta_initial` (which would always pass regardless of whether `inverse_temperature` actually evaluates the closed form)
- **AND** the tolerance MUST be `abs=1e-3` to cover both the narrative 4-sig-fig truncation (`1.035060 → 1.035` diff = `6e-5`) AND any closed-form computation noise from the `inverse_temperature` implementation

#### Scenario: σ'(−3.5) is guarded by a 50-digit mpmath pytest assertion (durable across archive of `.audit/`)
- **WHEN** `σ'(γ) = σ(γ) · (1 − σ(γ))` is evaluated at `γ = −3.5` in `tests/test_beta.py`
- **THEN** there MUST exist a pytest assertion `σ'(−3.5) == pytest.approx(0.0284530238797355598396878271273, abs=1e-30)` that nails the mpmath closed form. The literal MUST be a transcription of the closed form accurate to at least 31 decimal places, because `abs=1e-30` is only satisfiable at that depth: the 31-dp transcription above differs from the closed form by `3.93e-34`, whereas a 20-dp truncation (`0.02845302387973555984`) differs by `3.12e-22` — `3.12e8 ×` the mandated tolerance, so the requirement would be unsatisfiable as previously written
- **AND** both operands of that assertion MUST be compared in `mpmath.mpf` precision; neither side may be routed through `float()`. float64 resolution at this magnitude is `≈6.3e-18` (`eps·|x|`; ULP `≈3.5e-18`), about twelve orders of magnitude coarser than `abs=1e-30`, so a float64-cast comparison makes the tolerance inert and the 钉值零容差 guarantee non-existent even when the test reports green
- **AND** a paired assertion `round(σ'(−3.5), 5) == 0.02845` that nails the `#req-7` β_0 narrative 4-sig-fig precision disclosure at its own 4-sig-fig display precision. A 4-sig-fig display literal MUST NOT be pinned by a tolerance wider than its half-unit `5e-6`; the previous `abs=1e-5` was exactly `2 ×` that half-unit, the same defect class `governance` req-gov-1 already rejected for the Voronoi `versine` literals
- **AND** this test MUST be retained after archive of `.audit/audit-verification/` (i.e., it lives in the durable `tests/` tree, not in the drop-on-archive audit tree)

#### Scenario: Source field lists all three referenced tickets
- **WHEN** the `**Source:**` field of this Requirement is enumerated
- **THEN** it contains three backtick-wrapped ticket references `` `wayfinder/tickets/A4-1.md` ``, `` `wayfinder/tickets/A4-2.md` ``, `` `wayfinder/tickets/A6b-1.md` `` (A4-1 is the **主反链** and MUST appear first per lint req-34 paren-depth-aware code-span atomic split; A4-2 covers the `w_i` 剔除 narrative at the requirement's last paragraph; A6b-1 covers the AdamW momentum reset narrative at the Phase 4 bullet)
