# Spec Delta

## MODIFIED Requirements

<a id="req-16"></a>

### Requirement: Centroid Driver Semantic Invariants

The package's `CentroidDriver` SHALL enforce four semantic invariants that **cannot be verified by literal-token grep alone** (data-flow analysis, runtime observation, and arithmetic comparison are required). These are the **semantic counterpart** to Requirement "Hard-Constraint Grep Invariants" and are the landing site for the two invariants that req-15 removed from grep scope:

1. **Empty-cell fallback**: `CentroidDriver.step(centroids, X, mask)` with per-expert mass `n_i = Σ_t p_{t,i} = 0` MUST preserve `c_i^(t+1) == c_i^(t)` element-wise (no direction randomization). The driver MUST NOT use `.clamp_min(ε)` as a denominator in the empty-cell branch. Verified by `test_empty_cell_preserves_centroid`.

1a. **Sub-unit soft mass is not an empty cell**: `mask` is a soft assignment, so `n_i = Σ_t p_{t,i}` is a non-negative **real number**, not a token count — it was previously written `n_i = |T_i| = Σ_t I[i ∈ Top-k(C_t)]`, which describes a hard top-k indicator rather than the assignment the driver receives. The region `0 < n_i < 1` is therefore a live regime (a dying expert) and MUST be handled as an ordinary non-empty cell: `m_i = Σ_t p_{t,i} x_t / Σ_t p_{t,i}`, with `n_i` itself as the denominator. A unit-floor or clamped-epsilon denominator MUST NOT substitute for it there, because it under-scales `m_i` by the factor `n_i` and yields neither the masked mean nor a guarded value. Under non-negative weights `n_i = 0` holds exactly when `p_{t,i} = 0` for every `t`, so Invariant 1's obligation is identical under both readings of `n_i` — they diverge only for `n_i > 0`, which Invariant 1 does not constrain.

2. **Spherical re-projection (driver output invariant)**: After every `CentroidDriver.step(...)` call across all four active phases, `max_i |‖c_i‖₂ − 1.0| < 3×10⁻⁷`. The bound is stated in **float32** arithmetic — the dtype the driver executes in — at the **frozen MVP width `d_c = 16`**, where the float32 unit roundoff is `eps32 = 1.1920928955078125e-07`; measured at that width, one driver step yields `5.96e-08` (0.50 × eps32), and two driver steps or a bare L2-normalization round-trip yield `1.1920928955078125e-07` (1.00 × eps32). The prior `10⁻⁷` sat below the round-trip error of the identity itself and was therefore unsatisfiable by any implementation, holding only when a fixture landed underneath it. `3×10⁻⁷` is an **empirical envelope at `d_c = 16`**, not a general constant: a length-`d_c` sum of squares carries dimension-dependent relative error, so no dimension-independent constant bound exists and this one MUST NOT be generalised to other widths (see Requirement "Spherical L2 Normalization — max(…z…, ε) Formula", which derives that bound). The `‖c_i‖₂ ≡ 1.0` form is a **DISPLAY FORM, not a normative equality** — `1.0` holds only in exact real arithmetic. Verified by `test_spherical_norm_is_strictly_one`.

3. **Near-zero candidate fallback (EMA phases 1–3)**: When the unnormalized candidate `u_i` has `‖u_i‖₂ < 10⁻⁹` (degenerate isotropic collapse) during Phases 1–3 EMA, `c_i^(t+1) == c_i^(t)` element-wise and no NaN appears. Verified by `test_near_zero_candidate_fallback`.

4. **Near-zero candidate fallback (Phase 4 PROJECTED_SGD)**: When the unnormalized candidate `u_i` has `‖u_i‖₂ < 10⁻⁹` during Phase 4 projected SGD, the post-step `c_i^(t+1) == c_i^(t)` element-wise and no NaN appears (the same `torch.where(use_old, prev, normalize(...))` guard pattern used in EMA must apply to Phase 4 — `centroids / ‖centroids‖.clamp_min(eps)` does NOT satisfy this invariant). Verified by `test_near_zero_candidate_fallback_phase4`.

#### Scenario: Semantic invariants are enforced by the named test scenarios
- **WHEN** the four named test scenarios (`test_empty_cell_preserves_centroid`, `test_spherical_norm_is_strictly_one`, `test_near_zero_candidate_fallback`, `test_near_zero_candidate_fallback_phase4`) all pass
- **THEN** the empty-cell fallback, spherical re-projection, and near-zero candidate fallback invariants hold for `CentroidDriver` across all four active phases

#### Scenario: Sub-unit soft mass uses n_i as the denominator
- **WHEN** `CentroidDriver.step(centroids, X, mask)` is called with a soft assignment whose per-expert mass satisfies `0 < n_i < 1` for some expert `i`
- **THEN** that expert is not treated as an empty cell, and `m_i` equals the masked mean `Σ_t p_{t,i} x_t / Σ_t p_{t,i}` — not a version of it scaled by `n_i`

#### Scenario: Spherical bound holds in the float32 frame at the frozen width
- **WHEN** `CentroidDriver.step(...)` is called and its output is checked against the spherical re-projection invariant
- **THEN** the check is performed in float32 at `d_c = 16` against `max_i |‖c_i‖₂ − 1.0| < 3×10⁻⁷`, and the check MUST NOT be reported as passing merely because its fixture landed under a tighter threshold than the frame allows

#### Scenario: Voronoi closed form is not the arctan shortcut

- **WHEN** `canonical_voronoi_angle(N_e, d_c)` is evaluated at the MVP point `(N_e = 16, d_c = 16)`
- **THEN** it returns the root of the defining equation `½ · I_{sin²θ}((d_c − 1)/2, 1/2) = 1/N_e`, which is `1.173547425920 rad` (`67.239315°`) at `d_c = 16` — **NOT** the forbidden token `arctan(pi / sqrt(d_c))`, which evaluates to `0.665773750028 rad` (`38.146026°`) at the same point and MUST NOT be the implementation's closed form
- **AND** the returned value MUST satisfy `pytest.approx(1.173547, abs=1e-6)` (the 6dp spec literal, per governance req-gov-1 obligation 3) with the actual value embedded in the failure message as `f"actual={...}"`
- **AND** a substitution of the forbidden token MUST move the result outside that tolerance by at least `1e5` times (measured: `5.078e-01` absolute error at `N_e = 16`, i.e. `507_773×` the `abs=1e-6` tolerance), so the guard discriminates rather than merely passing
- **AND** the residual frame is named: `|½·I_{sin²θ}(7.5, 1/2) − 1/16| < 1e-9` measured against the implementation-internal reference `src/decompmoe/sphere.py::_betainc_regularized`
- **AND** this Scenario is the guard that Requirement "Hard-Constraint Grep Invariants" refers to when it states the removed invariants are enforced here; the referenced name MUST be `test_canonical_voronoi_angle_not_arctan_shortcut`

<a id="req-17"></a>

### Requirement: Centroid Driver Invariant Test Scenarios

The package's test suite SHALL include the following three tests, asserting the spherical re-projection and empty-cell fallback invariants on `CentroidDriver.step(...)`:

#### Scenario: test_empty_cell_preserves_centroid
- **WHEN** `CentroidDriver.step(centroids, X, mask)` is called with a mask where `n_i = 0` for some expert `i`
- **THEN** `‖c_i^(t+1) − c_i^(t)‖₂ < 10⁻¹²` (machine-epsilon identity; no direction randomization)

#### Scenario: test_spherical_norm_is_strictly_one
- **WHEN** `CentroidDriver.step(...)` is iterated over Phase 1 (EMA_090), Phase 2 (EMA_095), Phase 3 (EMA_099), and Phase 4 (PROJECTED_SGD)
- **THEN** after every step, `max_i |‖c_i‖₂ − 1.0| < 3×10⁻⁷` for all experts, in float32 at the frozen MVP width `d_c = 16`
- **AND** the test MUST probe the frame rather than rely on a fixture that happens to land under the threshold — a fixture that passes is not evidence that the invariant is checkable, and the prior `10⁻⁷` form passed only because of one

#### Scenario: test_near_zero_candidate_fallback
- **WHEN** `CentroidDriver.step(...)` is called with input features `X` that produce a degenerate per-expert mean `‖u_i‖₂ < 10⁻⁹` for some expert `i`
- **THEN** the post-step `c_i^(t+1) == c_i^(t)` element-wise and no NaN appears in the centroid tensor

<a id="req-18"></a>

### Requirement: Centroid Four-Phase Lifecycle Driver — Phase-4 SGD Step Extension

The package SHALL provide `CentroidDriver(phase: Phase) -> CentroidDriver` with `Phase ∈ {SEEDING=0, EMA_090=1, EMA_095=2, EMA_099=3, PROJECTED_SGD=4}`. The `step(centroids, X, mask, *, grad=None, eta=1e-2) -> Tensor` method MUST apply, per phase. **`mask` is a REQUIRED positional parameter and MUST NOT be given a default value:** per-expert masked means `m_i` are undefined without it, and a defaulted `mask=None` invites an implementation to substitute a whole-batch mean for `m_i`, which silently broadcasts one mean to every centroid and collapses all territories to a single point. An implementation MUST reject a missing `mask` rather than substitute one.

- Phase 0 (SEEDING): `c_i ← c_i.detach()` (driver is a no-op returning the input centroids detached from the autograd graph); `c_i.requires_grad = False`. Driver is no-op; upstream spherical KMeans is assumed to have produced L2-normalized seeds. **The caller MUST supply Phase 0 seeds already satisfying `‖c_i‖₂ ≡ 1.0`** — this is a normative obligation on the caller, not a description of the driver's behaviour, and the driver MUST NOT normalise, project, or otherwise repair Phase 0 inputs. Here `≡ 1.0` is a **DISPLAY FORM, not a normative equality**: it holds only in exact real arithmetic, and the normative claim for this quantity is the float32 bound scoped to the frozen MVP width `d_c = 16` stated in Invariant 2 of Requirement "Centroid Driver Semantic Invariants"; the caller is held to that same bound. This elevation is the deliberate half of a paired correction: `wayfinder` req-23 previously asserted the spherical-norm invariant for "any Phase (including 0 K-Means)" while simultaneously declaring this driver a no-op, giving two peer specs mutually exclusive MUSTs for the same quantity. `wayfinder` req-23 has since been narrowed to **Phase 1–4**; this Requirement is the corresponding owner of the Phase 0 obligation, and the two MUSTs are no longer in conflict.
- Phase 1 (EMA_090): `c_i ← Normalize(0.90 · c_i + 0.10 · m_i) / ‖·‖₂`, driver Active, gradient channel Frozen.
- Phase 2 (EMA_095): `c_i ← Normalize(0.95 · c_i + 0.05 · m_i) / ‖·‖₂`, driver Active, gradient channel Frozen.
- Phase 3 (EMA_099): `c_i ← Normalize(0.99 · c_i + 0.01 · m_i) / ‖·‖₂`, driver Active, gradient channel Frozen.
- Phase 4 (PROJECTED_SGD): When `grad is not None`: `candidate_i = c_i − eta · grad_i`; then `c_i^(t+1) = candidate_i / ‖candidate_i‖₂`. When `grad is None`: `c_i^(t+1) = c_i / ‖c_i‖₂` (L2 retraction of the input only). Both branches apply the Invariant #4 guard pattern: when `‖candidate_i‖₂ < 10⁻⁹`, fall back to `c_i^(t)` (no `clamp_min(ε)` denominator; the same `torch.where(use_old, prev, normalize(...))` pattern used in EMA). Driver Active, gradient channel Active.

The `m_i` is the masked-mean over tokens assigned to expert `i`. `mask` is a **soft assignment**, so the per-expert mass `n_i = Σ_t p_{t,i}` is a non-negative real number and `m_i = Σ_t p_{t,i} x_t / Σ_t p_{t,i}` for every non-empty expert; `n_i` was previously written `n_i = |T_i|`, a token count, which describes a hard top-k indicator rather than the assignment the driver receives and which wrongly implies a non-zero `n_i` is always `≥ 1`. The driver MUST enforce the empty-cell invariant: if `n_i = 0`, then `m_i ≡ c_i^(t−1)` (no `clamp_min(ε)` denominator). The region `0 < n_i < 1` is NOT an empty cell and MUST use `n_i` itself as the denominator. The driver MUST enforce the spherical re-projection invariant: `‖c_i^(t+1)‖₂ ≡ 1.0` after every step — again a **DISPLAY FORM**, with the normative claim being the float32 bound at the frozen MVP width `d_c = 16` stated in Invariant 2 of Requirement "Centroid Driver Semantic Invariants"; on near-zero candidate `‖u_i‖₂ < 10⁻⁹`, fall back to `c_i^(t)`. The driver MAY call `decompmoe.safeguards.should_resurrect(f_history, current_step, last_resurrection_step, *, N_e, consec=DEAD_EXPERT_CONSEC_STEPS, rate_limit_steps=RESURRECTION_RATE_LIMIT_STEPS, threshold=None) -> set[int]` for dead-expert detection; the function itself lives in `safeguards.py` and is *called* from the driver (the driver MUST NOT define a same-named helper). When `threshold=None` is passed, the implementation derives the effective threshold via the private helper `_dead_expert_threshold(N_e) = 1/(2·N_e)`; at MVP `N_e = 16` this yields `1/32`. The dead-expert rule is parameterized by `N_e`, not hardcoded `1/128`. The constants `DEAD_EXPERT_CONSEC_STEPS = 200` and `RESURRECTION_RATE_LIMIT_STEPS = 1000` are `Final[int]` module-level constants (see `safeguards.py::DEAD_EXPERT_CONSEC_STEPS` and `safeguards.py::RESURRECTION_RATE_LIMIT_STEPS`); the spec references the constant identifiers rather than literal values to ensure the spec stays in lock-step with the code if these constants are retuned.

**Source:** `wayfinder/tickets/A6a-2.md` (initial A6a-2 design intent); change `fix-openspec-doc-bugs` design.md (Decision 7 — threshold parameterization `1/(2·N_e)`); signature mirrors `safeguards.py::clip_global_grad_norm_` as of commit `d3689a1`; change `2026-10-16-centroid-driver-soft-mass-ni-and-float32-invariant-frame` design.md (Decision 1 — `n_i` is soft assignment mass; Decision 2 — spherical bound gains its float32 frame and width scope).

The `step` signature `(*, grad=None, eta=1e-2)` REPLACES the legacy `(centroids, X, mask, eps=1e-6)` contract: the `eps` parameter is removed (no longer used by any active phase); the `grad` keyword is REQUIRED for the projected SGD step (no positional gradient argument); the `eta` keyword defaults to `1e-2` (conservative; spec does not pin a specific value beyond the linear convention); when `grad is None` the P4 branch is the identity L2 retraction (no SGD step applied — this is the backward-compatible fallback for callers that do not provide a gradient). Callers that previously passed `eps=1e-6` will need to remove the kwarg (breaking change; no in-repo callers pass `eps`).

#### Scenario: Phase-4 SGD-1-step closed form

- **WHEN** `CentroidDriver(PROJECTED_SGD).step(centroids, X, mask, grad=grad, eta=eta)` is called with `centroids ∈ R^{N_e × d_c}` (unit-norm rows), `grad ∈ R^{N_e × d_c}` with `‖grad_i‖₂ = 0.05` for all `i`, and `eta = 1e-2`
- **THEN** for every expert `i` where `‖centroids[i] − eta · grad[i]‖₂ ≥ 1e-9`: `c_i^(t+1) == (centroids[i] − eta · grad[i]) / ‖centroids[i] − eta · grad[i]‖₂` within `abs=1e-7` (closed-form SGD step followed by L2 retraction)
- **AND** for every expert `i`: the spherical re-projection invariant holds after the full P4 path, including the SGD step. This is the same claim as Invariant 2 of Requirement "Centroid Driver Semantic Invariants", and inherits that Requirement's float32 frame and width scope rather than carrying a bound of its own

#### Scenario: Phase-4 SGD with near-zero candidate falls back to c_i^(t)

- **WHEN** `CentroidDriver(PROJECTED_SGD).step(centroids, X, mask, grad=grad, eta=eta)` is called and for some expert `i` the post-SGD candidate `‖centroids[i] − eta · grad[i]‖₂ < 1e-9` (e.g. `centroids[i] = +grad[i] / ‖grad[i]‖₂` and `eta · ‖grad[i]‖₂ = 1`)
- **THEN** `c_i^(t+1) == c_i^(t)` element-wise (Invariant #4 fallback applies to the full P4 path, not only to the EMA branches) and no NaN appears in the centroid tensor

#### Scenario: Phase-4 with `grad=None` preserves the legacy L2-retraction semantics

- **WHEN** `CentroidDriver(PROJECTED_SGD).step(centroids, X, mask)` is called with the default `grad=None` and `eta=1e-2`
- **THEN** `c_i^(t+1) == centroids[i] / ‖centroids[i]‖₂` element-wise within `abs=1e-7` (the legacy P4 behavior — L2 retraction of the input — is preserved exactly when no gradient is provided; this is the backward-compatibility contract for callers predating the SGD step addition)
