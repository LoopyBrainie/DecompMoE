# Spec Delta

## MODIFIED Requirements

### Requirement: Canonical Package And Version Identifier

The package SHALL expose `decompmoe.__canonical_name__ == "DecompMoE"`, `decompmoe.__alias__ == "GeoMoE"`, and `decompmoe.__version__` as a `str` matching PEP 440 semantics. The package SHALL expose a stable `__all__` listing every public symbol introduced by this skeleton. **De-duplication rule (normative):** "every public symbol" means the **de-duplicated union** of the `__all__` entries declared by the 13 submodules — a name declared in more than one submodule counts **once**. At MVP that union is exactly **77** names; together with the 3 package dunders (`__version__`, `__canonical_name__`, `__alias__`) the package-level `__all__` therefore has **80** entries. The **only** cross-module name collision at MVP is `flops_per_token`, declared in both `config` and `metrics` (the `metrics` definition is a passthrough wrapper that mirrors `config.flops_per_token`); the package-level `__all__` MUST bind that name to the `config` definition, and the `metrics` definition MUST remain reachable as `decompmoe.metrics.flops_per_token`. **MUST NOT:** summing the 13 per-module counts without de-duplication yields **78** and is not the expected total. The alias SHALL NOT appear as a code identifier anywhere in the package (only in design prose / docstrings).

<!-- No `**Source:**` line, deliberately. `("decompmoe-skeleton", "req-1")` is
     entry 1 of `SOURCE_EXEMPTIONS` in scripts/lint_no_source_field_drift.py:
     req-1 is grandfathered as lacking a lineage field, and the lint enforces
     that a registry entry which NOW carries one is itself a violation. Adding
     the line here would apply the delta into a spec tree where req-1 carries a
     field while still being registered as exempt -- i.e. it would turn the very
     next `/opsx:archive` red. req-1 keeps its exemption and stays consistent
     with its 19 exempt decompmoe-skeleton peers. Design lineage for this
     change is recorded in the change's own design.md Decision 6. -->

#### Scenario: Name resolution
- **WHEN** `decompmoe.__canonical_name__` is accessed
- **THEN** it returns the literal string `"DecompMoE"`

#### Scenario: Alias preserved
- **WHEN** `decompmoe.__alias__` is accessed
- **THEN** it returns the literal string `"GeoMoE"` for documentation continuity

#### Scenario: gamma_reset_for_phase2 is on the public surface

- **WHEN** the 13 submodules' `__all__` entries are de-duplicated
- **THEN** the union contains `gamma_reset_for_phase2` exactly once, it is declared by `schedule`, and `from decompmoe import gamma_reset_for_phase2` resolves
- **AND** the union size, the un-deduplicated per-module sum, and the package-level `__all__` size are **77**, **78**, and **80** respectively (integer closed forms -> bare `==`, never `pytest.approx(..., abs=0)` per governance req-gov-1 §1)
- **AND** those three counts are the values the de-duplication rule **yields**, not independent constants: they are normative, so a count that stops matching the rule is itself a violation of this Requirement rather than stale documentation. A symbol that is public but absent from `__all__` violates the enumeration obligation above, and the counts are what make that omission detectable

### Requirement: Inverse-Temperature Sigmoid With Gradient Bounds

The package SHALL provide `inverse_temperature(γ) -> Tensor` implementing `β = β_min + (β_max − β_min) · σ(γ)`, where `β_min == 0.1` and `β_max == 32`. The function SHALL be implemented with `torch.sigmoid` and SHALL be fully differentiable with respect to `γ`. The module SHALL export `MAX_GRAD_PER_C: Final[float] = 32.0`, `MAX_GRAD_PER_CI: Final[float] = 32.0`, and `MAX_GRAD_PER_GAMMA: Final[float] = 15.95` (= `0.5 · (β_max − β_min)`).

#### Scenario: Endpoint agreement
- **WHEN** `γ → −∞` (e.g. `γ = −50.0`)
- **THEN** `inverse_temperature(γ) ≈ 0.1` within `1e-3`

#### Scenario: Upper endpoint agreement
- **WHEN** `γ → +∞` (e.g. `γ = 50.0`)
- **THEN** `inverse_temperature(γ) ≈ 32.0` within `1e-3`

#### Scenario: Monotonicity
- **WHEN** `γ₁ < γ₂`
- **THEN** `inverse_temperature(γ₁) < inverse_temperature(γ₂)`

#### Scenario: Gradient bound on ∂logit/∂C
- **WHEN** `torch.autograd.gradcheck` is run on `logit = β · (Cᵀc − 1)` with `β ≤ β_max`
- **THEN** `‖∂logit/∂C‖₂ ≤ β_max = 32.0`

#### Scenario: Gradient bound on ∂logit/∂c_i
- **WHEN** `torch.autograd.grad` is run on `logit = β · (Cᵀc_i − 1)` with `c_i` as the differentiation variable, `‖C‖₂ = 1` and `β ≤ β_max`
- **THEN** `‖∂logit/∂c_i‖₂ = β · ‖C‖₂ ≤ β_max = MAX_GRAD_PER_CI = 32.0`

### Requirement: Beta Parameterization Operational Domain — D1 Module-Level Constants

The package SHALL provide `inverse_temperature(gamma) -> Tensor` implementing the **parameterization-space** form `β = β_min + (β_max − β_min) · σ(γ)` with `β_min == 0.1` and `β_max == 32`. The package SHALL additionally provide `phase4_inverse_temperature(gamma_p) -> Tensor` implementing the **operational-domain** form `β^eff = 1 + 31 · σ(γ')` used in Phase 4 (the parameterization-space floor `0.1` and the operational-domain floor `1.0` are intentionally decoupled — the latter prevents routing resonance at runtime, the former keeps `σ'(γ)` non-degenerate in the cold-start region). The package SHALL provide `gamma_reset_for_phase4(beta_p3) -> float` implementing `γ' = ln((β_{p3} − 1) / (32 − β_{p3}))`; the worked example `gamma_reset_for_phase4(16.0) ≈ −0.0645385...` MUST hold within `abs=5e-6` — the half-unit of its 5-decimal display literal `−0.06454`, the bound `wayfinder` req-26 requires (the previous `abs=1e-4` was `20 ×` that half-unit); the exact value `ln(15/16) = −0.06453852113757117167292391568` (mpmath; the float64 value `math.log(15) − math.log(16) = −0.064538521137571081` is the impl-frame result of a naive two-log evaluation, NOT the exact value) sits `1.4788e-06` from that literal. The domain of `gamma_reset_for_phase4(beta_p3)` is `1 < beta_p3 < 32` (both log arguments must be strictly positive); an out-of-domain `beta_p3` (including NaN and ±inf) MUST raise `ValueError` whose message names `gamma_reset_for_phase4`, and the closed form MUST be verified at in-domain points other than the `16.0` worked example. The package SHALL provide `beta_effective(gamma, phase, step) -> Tensor` returning `1.0` for `phase == 1`, `Clamp(inverse_temperature(gamma), 1.0, phase_beta_max(phase, step))` for `phase ∈ {2, 3}` (where `phase_beta_max(phase, step)` is the **time-varying** schedule ramp under the **pinned** linear-interpolation convention `phase_beta_max(phase, step) = box(phase).lo + (box(phase).hi − box(phase).lo) · (step − phase_start) / (phase_end − phase_start)` with `phase_end` exclusive: Phase 2 range `[6_000, 26_000)` ramp `1.0 → 4.0` (so `phase_beta_max(2, 6_000) = 1.0` exact at boundary start, `phase_beta_max(2, 16_000) = 2.5` exact at midpoint, `phase_beta_max(2, 25_999) = 1 + 3·19_999/20_000 = 3.99985`); Phase 3 range `[26_000, 56_000)` ramp `4.0 → 16.0` (so `phase_beta_max(3, 26_000) = 4.0` exact at boundary start = `box(3).lo`, `phase_beta_max(3, 41_000) = 4 + 12·15_000/30_000 = 10.0` exact at midpoint, `phase_beta_max(3, 55_999) = 4 + 12·29_999/30_000 = 15.9996`). `phase_beta_max` is **distinct** from the static `phase_beta_box(phase).hi` and the `step` parameter is required), and `phase4_inverse_temperature(gamma_p)` for `phase == 4`. The module SHALL export `MAX_GRAD_PER_C: Final[float] = 32.0` (operational-domain worst case, all domains), `MAX_GRAD_PER_CI: Final[float] = 32.0` (the centroid-side twin of `MAX_GRAD_PER_C`; `∂logit/∂c_i = β·C`), and `MAX_GRAD_PER_GAMMA: Final[float] = 15.95` (**parameterization-space** worst case derived as `σ'(0) · 2 · (β_max − β_min) = 0.25 · 2 · 31.9 = 15.95`, where `σ'(0) = 0.25` is the sigmoid derivative at `γ = 0` and the inner-product factor `|Cᵀc − 1|_max = 2` is the antipodal extreme; the **operational-domain Phase 4** worst case is `σ'(0) · 2 · 31 = 0.25 · 2 · 31 = 15.5` at `γ' = 0` (canonical export per `beta.py::MAX_GRAD_PER_GAMMA_PHASE4` `MAX_GRAD_PER_GAMMA_PHASE4: Final[float] = ANTIPODAL_INNER_EXTREME * _MAX_GRAD_BETA_PHASE4_INTERNAL`); the two constants live in different domains and MUST NOT be conflated).

**`beta_effective` signature is exactly 3 REQUIRED positional args `(gamma, phase, step)` plus one optional 4th positional arg `total_steps` (default `100_000`)** — there is no `cfg` keyword-only parameter; `phase_beta_max` likewise takes `(phase, step, total_steps = 100_000)`, and the pinned phase windows (`[6_000, 26_000)` / `[26_000, 56_000)` / the `55_999` boundary) are the `total_steps = 100_000` ones — a call with `total_steps ≠ 100_000` moves the ramp windows and MUST NOT be described by those pins. Per `design.md` Decision 1, the algorithmic constants `β_min = 0.1` and `β_max = 32` live as module-level `Final[float]` in `decompmoe/beta.py` (not in MVPConfig and not threaded through `cfg`). The signature intentionally avoids `cfg` to keep the call site focused on the schedule / phase decision and to avoid the indirection cost of looking up constants that are already canonically placed. The three constants `31` (Phase 4 span), `31.9` (parameterization span), and `1.0` (Phase 4 floor) likewise live in `decompmoe/beta.py`.

#### Scenario: Parameterization endpoints

- **WHEN** `inverse_temperature(gamma)` is called with `gamma ∈ {-50, 0, 50}`
- **THEN** the result is `≈ 0.1` / `16.05` (midpoint) / `≈ 32.0` respectively within `1e-3`

#### Scenario: gamma reset for phase 4 boundary continuity

- **WHEN** `gamma_reset_for_phase4(16.0)` is called
- **THEN** the float64 result equals the impl-frame reading `−0.064538521137571081` — the `math.log(15) − math.log(16)` value of `ln(15/16)`, NOT the exact value (`−0.06453852113757117167292391568`, see this Requirement's body) — displayed `−0.0645385...`, 5-decimal literal `−0.06454`, within `abs=5e-6` (that literal's half-unit, per `wayfinder` req-26)

#### Scenario: beta_effective is continuous at Phase 3 → 4 boundary

- **WHEN** `beta_effective(gamma_p=ln(15/16), phase=4, step=56_000)` is called
- **THEN** the result equals `1 + 31 · σ(ln(15/16)) = 16.0` exactly (continuity with Phase 3's terminal `β_max`)

#### Scenario: gamma_reset_for_phase4 domain guard

- **WHEN** `gamma_reset_for_phase4(beta_p3)` is called with `beta_p3` outside `(1, 32)` (including `0.5`, `1.0`, `32.0`, `33.0`, NaN, ±inf)
- **THEN** it MUST raise `ValueError` whose message names `gamma_reset_for_phase4`
- **AND WHEN** called at in-domain points such as `2.0`, `8.0`, `16.0`, `31.0`
- **THEN** the returned value MUST equal `ln((beta_p3 − 1)/(32 − beta_p3))` within `abs=1e-12`
