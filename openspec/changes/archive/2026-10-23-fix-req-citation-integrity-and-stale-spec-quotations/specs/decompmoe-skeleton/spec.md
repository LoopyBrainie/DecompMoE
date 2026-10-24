# Spec Delta

## MODIFIED Requirements

### Requirement: Standard SwiGLU Expert With No Shared Branch

The package SHALL provide `SwiGLUExpert(cfg) -> nn.Module` whose `forward(x)` computes `(SiLU(x W^g) ⊙ x W^u) W^d`. The `SwiGLUExpert` forward signature SHALL accept ONLY `x` (no `C`, no `c_i`, no router-derived signal). The package SHALL provide `ExpertPool(cfg) -> nn.Module` whose only public attribute is `experts: nn.ModuleList[SwiGLUExpert]` — NO `shared` attribute, NO shared-expert slot, NO plain-Python `list` (the container MUST be `nn.ModuleList` so `ExpertPool.parameters()` reaches the per-expert `W^g, W^u, W^d`). `ExpertPool(MVPConfig())` MUST satisfy `sum(p.numel() for p in pool.parameters()) == N_e · 3 · d_model · d_ffn == 16 · 6_291_456 == 100_663_296` exactly. The `experts` module SHALL NOT import `torch.utils.cpp_extension` or `triton`. (Restates master `wayfinder` Req 9 Standard SwiGLU FFN Expert and `wayfinder` Req 21 No Shared Expert (Pure Geometric Routing); it is not a verbatim copy.)

#### Scenario: Parameter count per expert
- **WHEN** `SwiGLUExpert(MVPConfig()).parameters()` is summed
- **THEN** the count equals `3 · d_model · d_ffn = 3 · 1024 · 2048 = 6_291_456` exactly

#### Scenario: ExpertPool is an nn.Module with ModuleList
- **WHEN** `ExpertPool(MVPConfig())` is constructed
- **THEN** `isinstance(pool, nn.Module)` is `True` AND `isinstance(pool.experts, nn.ModuleList)` is `True`

#### Scenario: ExpertPool total parameter count
- **WHEN** `sum(p.numel() for p in ExpertPool(MVPConfig()).parameters())` is computed
- **THEN** the count equals `N_e · 3 · d_model · d_ffn = 16 · 6_291_456 = 100_663_296` exactly

#### Scenario: No shared-expert slot
- **WHEN** `ExpertPool(MVPConfig())` is inspected
- **THEN** it exposes `experts` but does NOT expose `shared`, `shared_expert`, or any analogous attribute

#### Scenario: No custom kernel import
- **WHEN** `experts.py` is grepped for `cpp_extension` and `triton`
- **THEN** zero matches

### Requirement: Hard-Constraint Grep Invariants

The package SHALL satisfy the following source-level invariants, asserted by **literal-token grep tests** (any invariant requiring data-flow / semantic analysis is NOT a grep invariant; see Requirement "Centroid Driver Semantic Invariants" for the semantic layer):
- NO occurrence of `StraightThroughEstimator` or `straight_through` in `src/decompmoe/`
- NO occurrence of `w_i` in the body of `distance.logit` (signature-level invariant already covered)
- NO occurrence of `shared` attribute in `ExpertPool`
- NO `import`/`from` statement under `src/decompmoe/` names `torch.utils.cpp_extension` or `triton` (a line-scoped literal-token grep over import statements only, so a docstring that merely MENTIONS the token does not match — `extraction.py`'s module docstring names both tokens in prose; guarded by `tests/test_experts.py::test_no_custom_kernel_imports_repo_wide`)
- NO field `kv_cache_c` in `GeometricRouter` Protocol

(The two previously-listed invariants — `.clamp_min(ε)` empty-cell denominator and the literal `arctan(pi / sqrt(d_c))` token — are removed from this Requirement because they cannot be verified by literal grep alone: the former requires data-flow analysis (the `.clamp_min` call result must be checked to be a denominator), and the latter can be circumvented by a syntactically different but semantically equivalent expression. Both invariants are restated under decompmoe-skeleton Req 16 Centroid Driver Semantic Invariants (`#req-16`), each with its own named guard: the `.clamp_min(ε)` empty-cell denominator by Scenario "Semantic invariants are enforced by the named test scenarios" via `tests/test_schedule.py::test_empty_cell_preserves_centroid`, and the `arctan(pi / sqrt(d_c))` token by Scenario "Voronoi closed form is not the arctan shortcut" via `tests/test_sphere.py::test_canonical_voronoi_angle_not_arctan_shortcut`.)

#### Scenario: Hard constraints hold
- **WHEN** the literal-token grep invariants above are evaluated against `src/decompmoe/`
- **THEN** all invariants pass

### Requirement: Beta Parameterization Operational Domain — D1 Module-Level Constants

The package SHALL provide `inverse_temperature(gamma) -> Tensor` implementing the **parameterization-space** form `β = β_min + (β_max − β_min) · σ(γ)` with `β_min == 0.1` and `β_max == 32`. The package SHALL additionally provide `phase4_inverse_temperature(gamma_p) -> Tensor` implementing the **operational-domain** form `β^eff = 1 + 31 · σ(γ')` used in Phase 4 (the parameterization-space floor `0.1` and the operational-domain floor `1.0` are intentionally decoupled — the latter prevents routing resonance at runtime, the former keeps `σ'(γ)` non-degenerate in the cold-start region). The package SHALL provide `gamma_reset_for_phase4(beta_p3) -> float` implementing `γ' = ln((β_{p3} − 1) / (32 − β_{p3}))`; the worked example `gamma_reset_for_phase4(16.0) ≈ −0.0645385...` MUST hold within `abs=1e-4`. The package SHALL provide `beta_effective(gamma, phase, step) -> Tensor` returning `1.0` for `phase == 1`, `Clamp(inverse_temperature(gamma), 1.0, phase_beta_max(phase, step))` for `phase ∈ {2, 3}` (where `phase_beta_max(phase, step)` is the **time-varying** schedule ramp under the **pinned** linear-interpolation convention `phase_beta_max(phase, step) = box(phase).lo + (box(phase).hi − box(phase).lo) · (step − phase_start) / (phase_end − phase_start)` with `phase_end` exclusive: Phase 2 range `[6_000, 26_000)` ramp `1.0 → 4.0` (so `phase_beta_max(2, 6_000) = 1.0` exact at boundary start, `phase_beta_max(2, 16_000) = 2.5` exact at midpoint, `phase_beta_max(2, 25_999) = 1 + 3·19_999/20_000 = 3.99985`); Phase 3 range `[26_000, 56_000)` ramp `4.0 → 16.0` (so `phase_beta_max(3, 26_000) = 4.0` exact at boundary start = `box(3).lo`, `phase_beta_max(3, 41_000) = 4 + 12·15_000/30_000 = 10.0` exact at midpoint, `phase_beta_max(3, 55_999) = 4 + 12·29_999/30_000 = 15.9996`). `phase_beta_max` is **distinct** from the static `phase_beta_box(phase).hi` and the `step` parameter is required), and `phase4_inverse_temperature(gamma_p)` for `phase == 4`. The module SHALL export `MAX_GRAD_PER_C: Final[float] = 32.0` (operational-domain worst case, all domains) and `MAX_GRAD_PER_GAMMA: Final[float] = 15.95` (**parameterization-space** worst case derived as `σ'(0) · 2 · (β_max − β_min) = 0.25 · 2 · 31.9 = 15.95`, where `σ'(0) = 0.25` is the sigmoid derivative at `γ = 0` and the inner-product factor `|Cᵀc − 1|_max = 2` is the antipodal extreme; the **operational-domain Phase 4** worst case is `σ'(0) · 2 · 31 = 0.25 · 2 · 31 = 15.5` at `γ' = 0` (canonical export per `beta.py::MAX_GRAD_PER_GAMMA_PHASE4` `MAX_GRAD_PER_GAMMA_PHASE4: Final[float] = ANTIPODAL_INNER_EXTREME * _MAX_GRAD_BETA_PHASE4_INTERNAL`); the two constants live in different domains and MUST NOT be conflated).

**`beta_effective` signature is exactly 3 positional args `(gamma, phase, step)`** — there is no `cfg` keyword-only parameter. Per `design.md` Decision 1, the algorithmic constants `β_min = 0.1` and `β_max = 32` live as module-level `Final[float]` in `decompmoe/beta.py` (not in MVPConfig and not threaded through `cfg`). The signature intentionally avoids `cfg` to keep the call site focused on the schedule / phase decision and to avoid the indirection cost of looking up constants that are already canonically placed. The three constants `31` (Phase 4 span), `31.9` (parameterization span), and `1.0` (Phase 4 floor) likewise live in `decompmoe/beta.py`.

#### Scenario: Parameterization endpoints

- **WHEN** `inverse_temperature(gamma)` is called with `gamma ∈ {-50, 0, 50}`
- **THEN** the result is `≈ 0.1` / `16.05` (midpoint) / `≈ 32.0` respectively within `1e-3`

#### Scenario: gamma reset for phase 4 boundary continuity

- **WHEN** `gamma_reset_for_phase4(16.0)` is called
- **THEN** the result equals `ln(15/16) ≈ −0.0645385...` within `abs=1e-4`

#### Scenario: beta_effective is continuous at Phase 3 → 4 boundary

- **WHEN** `beta_effective(gamma_p=ln(15/16), phase=4, step=56_000)` is called
- **THEN** the result equals `1 + 31 · σ(ln(15/16)) = 16.0` exactly (continuity with Phase 3's terminal `β_max`)

---
