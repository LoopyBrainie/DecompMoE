# Spec Delta

## MODIFIED Requirements

### Requirement: Five-Phase Schedule State Machine

The package SHALL provide `phase_id(step: int) -> int` returning `0` for `step ∈ [0, 999]`, `1` for `[1_000, 5_999]`, `2` for `[6_000, 25_999]`, `3` for `[26_000, 55_999]`, `4` for `[56_000, 100_000]`. The package SHALL provide `phase_step_frozen_names(phase: int) -> set[str]` returning the **gradient-channel** parameter-name set to freeze per phase (`{"c_i", "gamma", "proj_W_K", "proj_W_V", "proj_b"}` for phase 1; `{"c_i", "gamma"}` for phase 2 — `proj_W_K`/`proj_W_V`/`proj_b` are unfrozen in phase 2 to allow them to train under the EMA; `{"c_i"}` for phase 3 — `gamma` is unfrozen; empty for phases 0/4). Freeze matching MUST compare exact leaf attribute names: for an `nn.Parameter` path `name` the leaf is `name.rsplit(".", 1)[-1]`, and the parameter is frozen iff `leaf in phase_step_frozen_names(phase)`; substring matching (e.g. `"b" in name` or `leaf in some_string`) MUST NOT be used. The package SHALL provide `should_reset_adam(prev_phase: int, next_phase: int) -> bool` returning `True` exactly when `prev_phase == 3 and next_phase == 4`; this boundary flag scopes the AdamW momentum reset to `gamma` only — the caller clears `gamma`'s `exp_avg`, `exp_avg_sq`, and `step` slots and MUST NOT touch any other parameter's optimizer state. The advisory signals (`R_H`, `S_load`, `R_β-sat`, `L_sep/WB`) SHALL be exposed via `advisory_signals(...)` but SHALL NEVER trigger phase transitions (state-machine invariance under perturbed advisory is asserted).

**Frozen-name helper scope**: `phase_step_frozen_names` returns only the **routing-chain** freeze set; it is not a whole-model freeze mask — non-routing parameters (attention, embedding/head, `rmsnorm_gain`, biases) are governed by the training loop's phase policy (see `wayfinder` `#req-14`). **Phase-3 entry gamma reset**: at the Phase 2 → 3 boundary the caller applies `wayfinder` `#req-7` / `#req-14`; every slot with `β^param(γ_i) > 4.0` is reset to `γ_p3_init = ln(3.9/28.0) ≈ −1.971228` while slots with `β^param(γ_i) ≤ 4.0` (Phase-2 resurrected slots in `[1.0, 3.4]`) retain their values; this reset does not change `phase_step_frozen_names(3) == {"c_i"}`. **Hand-off note**: no parameter-registration or optimizer-group consumer exists in `src/` (formalize-only, `CLAUDE.md` §7); the exact-leaf matching rule and the γ-only reset scope bind the downstream training loop (`phase_step_frozen_names` itself is the producer of the name sets).

#### Scenario: Phase boundaries at 100K
- **WHEN** `total_steps == 100_000`
- **THEN** the phase boundaries are `(1_000, 6_000, 26_000, 56_000, 100_000)` and phase `0 / 1 / 2 / 3 / 4` step ratios are `1% / 5% / 20% / 30% / 44%`

#### Scenario: Phase-0 and Phase-4 freeze-name set is empty
- **WHEN** `phase_step_frozen_names(0)` or `phase_step_frozen_names(4)` is called
- **THEN** the result is exactly `set()` in both cases — NOT `frozenset()`, NOT `None`, and NOT a non-empty set. Phase 0 is spherical K-Means seeding and has **no gradient channel at all** (`wayfinder` `#req-6` (Req 6 C Extraction Differentiability And Centroid Lifecycle): "Spherical K-Means seeding (no gradient, no EMA)"; the phase table under `wayfinder` `#req-27` (Req 27 CentroidDriver Dual-Channel Architecture Contract) records `| 0 | K-Means seeding | Frozen (requires_grad=False) | N/A |`), so the freeze-name set is vacuously empty. This is **not** "everything is frozen", which would instead be the full name set. Phase 4 unfreezes the entire gradient channel (wayfinder req-14), so nothing is frozen. Guarded by `tests/test_schedule.py::test_phase_step_frozen_names_phase_0_and_4_empty_set`.

#### Scenario: Phase-1 router freeze
- **WHEN** `phase_step_frozen_names(1)` is called
- **THEN** the result equals `{"c_i", "gamma", "proj_W_K", "proj_W_V", "proj_b"}` (the gradient-channel frozen set; driver channel still updates `c_i` via EMA at `α = 0.90`)

#### Scenario: Phase-2 centroid/gamma freeze
- **WHEN** `phase_step_frozen_names(2)` is called
- **THEN** the result equals `{"c_i", "gamma"}` (gradient-channel frozen; `proj_W_K`/`proj_W_V`/`proj_b` are unfrozen to learn under the driver-channel EMA at `α = 0.95`)

#### Scenario: Phase-3 centroid-only freeze
- **WHEN** `phase_step_frozen_names(3)` is called
- **THEN** the result equals `{"c_i"}` — only `c_i` stays gradient-channel frozen in Phase 3; `gamma` is unfrozen
#### Scenario: Adam reset boundary
- **WHEN** `should_reset_adam(3, 4)` is called
- **THEN** it returns `True`; for every other `(prev, next)` pair it returns `False`; at the `True` boundary the caller resets only `gamma`'s AdamW state (`exp_avg`, `exp_avg_sq`, `step`) and leaves every other parameter's optimizer buffers untouched

#### Scenario: freeze matching uses exact leaf attribute names
- **WHEN** a parameter path such as `experts.0.proj_b`, `router.gamma`, or `router.proj_W_K` is tested against `phase_step_frozen_names(phase)`
- **THEN** the leaf is `name.rsplit(".", 1)[-1]` and membership is exact (`leaf in frozen_set`); a parameter whose leaf merely contains a frozen name as a substring (e.g. `experts.0.bias` or `router.beta_i`; neither is in the Phase-1 set) MUST NOT be considered frozen — note `proj_b` IS in the Phase-1 set by exact leaf equality, not because its spelling contains `"b"`; Phase 1 set is exactly `{"c_i", "gamma", "proj_W_K", "proj_W_V", "proj_b"}`, Phase 2 `{"c_i", "gamma"}`, Phase 3 `{"c_i"}`, Phase 0/4 `set()`

#### Scenario: Phase-3 entry reset preserves the Phase-3 freeze set

- **WHEN** Phase 3 is entered from Phase 2
- **THEN** the caller resets normal slots to `γ_p3_init = ln(3.9/28.0) ≈ −1.971228` while `phase_step_frozen_names(3)` remains exactly `{"c_i"}` and `phase_step_frozen_names(2)` remains `{"c_i", "gamma"}`

### Requirement: Beta Parameterization Operational Domain — D1 Module-Level Constants

The package SHALL provide `inverse_temperature(gamma) -> Tensor` implementing the **parameterization-space** form `β = β_min + (β_max − β_min) · σ(γ)` with `β_min == 0.1` and `β_max == 32`. The package SHALL additionally provide `phase4_inverse_temperature(gamma_p) -> Tensor` implementing the **operational-domain** form `β^eff = 1 + 31 · σ(γ')` used in Phase 4 (the parameterization-space floor `0.1` and the operational-domain floor `1.0` are intentionally decoupled — the latter prevents routing resonance at runtime, the former keeps `σ'(γ)` non-degenerate in the cold-start region). The package SHALL provide `gamma_reset_for_phase4(beta_p3: float = 16.0) -> float` implementing the raw scalar inverse primitive `γ' = ln((β_{p3} − 1) / (32 − β_{p3}))`; the worked example `gamma_reset_for_phase4(16.0) ≈ −0.0645385...` MUST hold within `abs=5e-6` — the half-unit of its 5-decimal display literal `−0.06454`, the bound `wayfinder` req-26 requires (the previous `abs=1e-4` was `20 ×` that half-unit); the exact value `ln(15/16) = −0.06453852113757117167292391568` (mpmath; the float64 value `math.log(15) − math.log(16) = −0.064538521137571081` is the impl-frame result of a naive two-log evaluation, NOT the exact value) sits `1.4788e-06` from that literal. The domain of the scalar `gamma_reset_for_phase4(beta_p3)` is `1 < beta_p3 < 32` (both log arguments must be strictly positive); an out-of-domain `beta_p3` (including NaN and ±inf) MUST raise `ValueError` whose message names `gamma_reset_for_phase4`, and the closed form MUST be verified at in-domain points other than the `16.0` worked example. The Phase 3 → 4 transition is caller-side: the caller MUST reject non-finite per-expert `β_{p3,i}` with `ValueError`, clamp each finite component to `[1 + ε, 32 − ε]` with `ε = 1e-6`, and apply the scalar closed form elementwise to produce the `(N_e,)` vector `γ'_i`; no additional public package symbol is introduced. The Phase-3 entry reset constant is `γ_p3_init = ln(3.9/28.0) ≈ −1.971228` (`β^param = 4.0`), applied to slots with `β^param(γ_i) > 4.0` at the Phase 2 → 3 boundary; slots with `β^param(γ_i) ≤ 4.0` retain their `γ_i`. The canonical learnable inverse-temperature parameter is the per-expert vector `gamma ∈ R^{N_e}` (shape `(N_e,)` at MVP); `inverse_temperature(gamma)` MUST accept this vector and return a same-shape per-expert `β_i` tensor and remain differentiable w.r.t. `gamma`. `beta_effective(gamma_p: float, phase: int, step: int, total_steps: int = 100_000) -> Tensor` is the non-differentiable schedule-layer scalar helper (casts through `float()`/`torch.as_tensor`, returns a leaf tensor) and MUST NOT be used for gradient-carrying forward/backward. It returns `1.0` for `phase == 1`, `Clamp(inverse_temperature(gamma), 1.0, phase_beta_max(phase, step))` for `phase ∈ {2, 3}` (where `phase_beta_max(phase, step)` is the **time-varying** schedule ramp under the **pinned** linear-interpolation convention `phase_beta_max(phase, step) = box(phase).lo + (box(phase).hi − box(phase).lo) · (step − phase_start) / (phase_end − phase_start)` with `phase_end` exclusive: Phase 2 range `[6_000, 26_000)` ramp `1.0 → 4.0` (so `phase_beta_max(2, 6_000) = 1.0` exact at boundary start, `phase_beta_max(2, 16_000) = 2.5` exact at midpoint, `phase_beta_max(2, 25_999) = 1 + 3·19_999/20_000 = 3.99985`); Phase 3 range `[26_000, 56_000)` ramp `4.0 → 16.0` (so `phase_beta_max(3, 26_000) = 4.0` exact at boundary start = `box(3).lo`, `phase_beta_max(3, 41_000) = 4 + 12·15_000/30_000 = 10.0` exact at midpoint, `phase_beta_max(3, 55_999) = 4 + 12·29_999/30_000 = 15.9996`). `phase_beta_max` is **distinct** from the static `phase_beta_box(phase).hi` and the `step` parameter is required), and `phase4_inverse_temperature(gamma_p)` for `phase == 4`. The module SHALL export `MAX_GRAD_PER_C: Final[float] = 32.0` (operational-domain worst case, all domains), `MAX_GRAD_PER_CI: Final[float] = 32.0` (the centroid-side twin of `MAX_GRAD_PER_C`; `∂logit/∂c_i = β·C`), and `MAX_GRAD_PER_GAMMA: Final[float] = 15.95` (**parameterization-space** worst case derived as `σ'(0) · 2 · (β_max − β_min) = 0.25 · 2 · 31.9 = 15.95`, where `σ'(0) = 0.25` is the sigmoid derivative at `γ = 0` and the inner-product factor `|Cᵀc − 1|_max = 2` is the antipodal extreme; the **operational-domain Phase 4** worst case is `σ'(0) · 2 · 31 = 0.25 · 2 · 31 = 15.5` at `γ' = 0` (canonical export per `beta.py::MAX_GRAD_PER_GAMMA_PHASE4` `MAX_GRAD_PER_GAMMA_PHASE4: Final[float] = ANTIPODAL_INNER_EXTREME * _MAX_GRAD_BETA_PHASE4_INTERNAL`); the two constants live in different domains and MUST NOT be conflated).

**`beta_effective` signature is exactly 3 REQUIRED positional args `(gamma, phase, step)` plus one optional 4th positional arg `total_steps` (default `100_000`)** — there is no `cfg` keyword-only parameter; `phase_beta_max` likewise takes `(phase, step, total_steps = 100_000)`, and the pinned phase windows (`[6_000, 26_000)` / `[26_000, 56_000)` / the `55_999` boundary) are the `total_steps = 100_000` ones — a call with `total_steps ≠ 100_000` moves the ramp windows and MUST NOT be described by those pins. Per `design.md` Decision 1, the algorithmic constants `β_min = 0.1` and `β_max = 32` live as module-level `Final[float]` in `decompmoe/beta.py` (not in MVPConfig and not threaded through `cfg`). The signature intentionally avoids `cfg` to keep the call site focused on the schedule / phase decision and to avoid the indirection cost of looking up constants that are already canonically placed. The three constants `31` (Phase 4 span), `31.9` (parameterization span), and `1.0` (Phase 4 floor) likewise live in `decompmoe/beta.py`.

**Hand-off note**: no gating/forward producer exists in `src/` for the per-expert `gamma` vector (formalize-only, `CLAUDE.md` §7); `inverse_temperature` / `beta_effective` are the module-level producers and the per-expert forward/backward path binds the downstream implementation.


**Arithmetic frame**: the differentiable `inverse_temperature(gamma)` / `phase4_inverse_temperature(gamma)` path, `gamma`, `β^param`, `β^eff`, and the `local_softmax` logits MUST execute in float32; BF16/FP16 routing beta arithmetic is NOT supported (`wayfinder` `#req-13`). **Hand-off note**: routing-chain callers bind this frame.

#### Scenario: Parameterization endpoints

- **WHEN** `inverse_temperature(gamma)` is called with `gamma ∈ {-50, 0, 50}`
- **THEN** the result is `≈ 0.1` / `16.05` (midpoint) / `≈ 32.0` respectively within `1e-3`

#### Scenario: gamma is a per-expert vector and beta_effective is a scalar helper
- **WHEN** `inverse_temperature(gamma)` is called with a `(N_e,) = (16,)` `gamma` vector requiring grad, and `beta_effective(gamma_p, phase, step)` is called with a scalar float
- **THEN** `inverse_temperature(gamma)` returns shape `(16,)` differentiable w.r.t. `gamma`; `beta_effective` returns a leaf tensor with `requires_grad = False` and `grad_fn = None` (graph severed by `float()`); the per-expert operational path composes `inverse_temperature(gamma_i)` with the scalar `phase_beta_max(phase, step)` cap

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

#### Scenario: Phase-3 entry reset and per-expert Phase-4 transition

- **WHEN** Phase 3 is entered with a per-expert `γ` vector containing normal slots (`β^param > 4.0`) and Phase-2 resurrected slots (`β^param ≤ 4.0`), and Phase 4 is later entered with per-expert `β_{p3,i}`
- **THEN** the caller resets normal slots to `γ_p3_init = ln(3.9/28.0) ≈ −1.971228` and leaves resurrected slots unchanged; at Phase 4 entry it rejects `NaN`/`±inf` with `ValueError`, clamps finite `β_{p3,i}` to `[1 + ε, 32 − ε]` (`ε = 1e-6`), and applies `ln((β̃ − 1)/(32 − β̃))` elementwise to produce the `(N_e,)` `γ'` vector; the scalar `gamma_reset_for_phase4` keeps its strict `(1, 32)` domain guard
