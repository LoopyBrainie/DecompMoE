# Spec Delta

## MODIFIED Requirements

<a id="req-6"></a>

### Requirement: C Extraction Differentiability And Centroid Lifecycle

The system MUST compute the extraction in a fully differentiable manner (the D-path, no Straight-Through Estimator). The per-expert territory centroids `c_i^l` MUST evolve through a five-phase dual-channel lifecycle, strictly separating two orthogonal update channels:

**Driver Channel (CentroidDriver, gradient-free)**: responsible for centroid updates under explicit, deterministic rules.
- **Phase 0** — Spherical K-Means seeding (no gradient, no EMA): `c_i^(t+1) = KMeans(C)` initialization. **Phase 0 K-Means implementation is deferred to the training-time caller** (MVP scope per `CLAUDE.md §7 "Out of Scope"` — training execution out-of-scope). The canonical contract name in the codebase is `territory_seeding(C_batch, N_e, *, d_c)` (per req-2 "Formal Symbols And Code Naming" identifier map), which currently raises `NotImplementedError` with a verbatim pointer to this clause. Drivers and inference-time callers MUST NOT call `territory_seeding` at inference time; `CentroidDriver.step` Phase 0 (`Phase.SEEDING`) returns the input centroids detached as a no-op (see `extraction.py::CentroidDriver.step`, Phase 0 branch).
- **Phase 1** — Masked Spherical EMA at `α = 0.90` (`c_i^(t+1) = Normalize(0.90·c_i^(t) + 0.10·m_i^(t))`); driver channel Active; this is the "Fast Adapt (Warmup)" stage.
- **Phase 2** — Masked Spherical EMA at `α = 0.95` (`c_i^(t+1) = Normalize(0.95·c_i^(t) + 0.05·m_i^(t))`); driver channel Active; "Coarse Align" stage.
- **Phase 3** — Masked Spherical EMA at `α = 0.99` (`c_i^(t+1) = Normalize(0.99·c_i^(t) + 0.01·m_i^(t))`); driver channel Active; "High-Inertia Annealing (Pre-SGD)" stage.
- **Phase 4** — Projected SGD + L2 re-projection (`c_i^(t+1) = c_i^(t) − η·grad_c_i L_routing`, then `c_i^(t+1) ← c_i^(t+1) / ‖c_i^(t+1)‖₂`); driver channel Active and under gradient descent.

**Gradient Channel (AdamW optimizer)**: governs `c_i.requires_grad` and across-P AdamW registration. Phase 0–3 the gradient channel is **Frozen** (`c_i.requires_grad = False`, `c_i` NOT in AdamW parameter group). Phase 4 the gradient channel is **Active** (`c_i.requires_grad = True`, `c_i` IS in AdamW parameter group). Freezing the gradient channel MUST NOT propagate to the driver channel — Phase 1–3 driver channel remains Active even when the gradient channel is Frozen.

**Empty-Cell Invariant (Invariant 1)**: `mask` is a **soft assignment**: `mask[t, i]` is the routing weight of token `t` on expert `i`, so the per-expert mass `n_i = Σ_t p_{t,i}` is a non-negative **real number**, not a token count. (`n_i` was previously written as `|T_i| = Σ_t I[i ∈ Top-k(C_t)]`, an integer top-k count; that form describes a hard top-k indicator, not the soft assignment the driver is given, and it is corrected here. Under the hard-indicator reading a non-zero `n_i` would always be `≥ 1`, which is the assumption that made a unit-floor denominator correct on the wrong domain.) If `n_i = 0` for some expert `i`, the per-expert mean MUST default to the previous centroid: `m_i^(t) ≡ c_i^(t−1)`, which yields `c_i^(t+1) = c_i^(t)`. The implementation MUST NOT use `assignment_mask.sum().clamp_min(1e-9)` style normalization; such normalization introduces direction randomization on empty cells and breaks Dead Expert Resurrection. Under non-negative weights `n_i = 0` holds exactly when `p_{t,i} = 0` for every `t`, so this obligation is unchanged by the redefinition — the two readings of `n_i` coincide on the empty-cell branch, and diverge only for `n_i > 0`.

**Spherical Re-projection Invariant (Invariant 2)**: After every driver-channel update, the centroid MUST satisfy `‖c_i^(t+1)‖₂ ≡ 1.0`. **The `≡ 1.0` form is a DISPLAY FORM, not a normative equality** — the normative claim is the bound in the owning Requirement ("Spherical Re-Projection And Zero-Vector Invariant", req-23), stated there with its arithmetic frame; `1.0` holds only in exact real arithmetic. If the unnormalized candidate `u_i` has `‖u_i‖₂ < 10⁻⁹` (degenerate isotropic collapse), the implementation MUST fall back to the previous centroid `c_i^(t+1) = c_i^(t)` to prevent NaN and preserve the geometric boundedness of `logit = β·(C^T c − 1) ∈ [−2β, 0]`.

**Source:** `wayfinder/tickets/A3-2.md`, change `fix-openspec-doc-bugs` design.md (Decision 2), change `2026-10-16-centroid-driver-soft-mass-ni-and-float32-invariant-frame` design.md (Decision 1, Decision 2)

#### Scenario: No STE in forward or backward
- **WHEN** gradients are back-propagated through the extraction
- **THEN** every step of the pipeline contributes a finite gradient; no surrogate (STE) is inserted between `z` and `C`

#### Scenario: Phase transition updates the centroid driver
- **WHEN** training crosses a phase boundary defined in the schedule
- **THEN** the driver-channel update rule switches (K-Means → EMA 0.90 → EMA 0.95 → EMA 0.99 → Projected SGD) without altering the extraction math; the gradient-channel `requires_grad` flag switches from `False` (Phases 0–3) to `True` (Phase 4) at the Phase 3 → Phase 4 boundary

#### Scenario: Empty-cell preserves centroid
- **WHEN** the driver channel receives a batch with `n_i = 0` for some expert `i`
- **THEN** `c_i^(t+1) == c_i^(t)` element-wise within FP tolerance (no direction randomization, no `.detach()` boundary leak)

#### Scenario: Sub-unit soft mass is a real regime, not an empty cell
- **WHEN** the driver channel receives a soft assignment whose per-expert mass satisfies `0 < n_i < 1` for some expert `i` (a dying expert, not an empty one)
- **THEN** the per-expert mean is the masked mean `m_i = Σ_t p_{t,i} x_t / Σ_t p_{t,i}`, i.e. the denominator is `n_i` itself — a unit-floor or clamped-epsilon denominator MUST NOT substitute for it, because it would under-scale `m_i` by the factor `n_i` and produce neither the masked mean nor a guarded value

#### Scenario: Spherical re-projection holds after every update
- **WHEN** the driver channel completes a step in any Phase
- **THEN** `max_i |‖c_i‖₂ − 1.0| < 3×10⁻⁷` in float32 at the frozen MVP width `d_c = 16`, per the frame and scope stated in req-23; on near-zero candidate `‖u_i‖₂ < 10⁻⁹`, `c_i^(t+1) == c_i^(t)` and no NaN is produced

#### Scenario: Phase 0 K-Means deferred to caller
- **WHEN** `territory_seeding(C_batch, N_e, *, d_c)` is called with `C_batch ∈ (S^{d_c-1})^T` (a batch of unit-sphere points — `‖C_batch[t]‖₂ ≡ 1.0` for all `t ∈ [1, T]`, with `T ≥ N_e`; spherical K-Means mathematical precondition per Phase 0 sub-clause "**Spherical** K-Means"), `N_e ∈ ℕ⁺` (positive integer), and `d_c ∈ ℕ⁺`
- **THEN** it raises `NotImplementedError` whose message contains the verbatim substring `"Phase 0"` and `"deferred to the training-time caller"` (linking back to this Requirement)
- **AND** the error message references spec req-2 (the identifier map) by its anchor string `"req-2"`
- **AND** drivers and inference-time callers MUST NOT invoke this function; `CentroidDriver(Phase.SEEDING).step(centroids, X, mask)` is the canonical no-op contract for the inference-time Phase 0 path

<a id="req-22"></a>

### Requirement: Empty-Cell Fallback Invariant

`mask` is a **soft assignment**, so for any expert `i` the per-expert mass `n_i = Σ_t p_{t,i}` is a non-negative real number. (`n_i` was previously written as `|T_i| = Σ_t I[i ∈ Top-k(C_t)]`, an integer top-k count describing a hard top-k indicator rather than the soft assignment the driver receives; that form is corrected here. Under the hard-indicator reading a non-zero `n_i` would always be `≥ 1`; the soft reading admits `0 < n_i < 1`, which is a live regime for a dying expert and is NOT an empty cell.) When `n_i = 0` in the current batch, the per-expert mean MUST default to the previous centroid: `m_i^(t) ≡ c_i^(t−1)`, which yields `c_i^(t+1) = c_i^(t)`. Implementations MUST NOT use `assignment_mask.sum().clamp_min(ε)` style normalization on empty cells: dividing by a clamped epsilon produces a direction-randomized unit vector (or zero divided by epsilon) that introduces phantom expert drift and breaks Dead Expert Resurrection. Hard guarantee: `c_i^(t+1) == c_i^(t)` element-wise within FP tolerance whenever `n_i = 0`. Because `n_i = 0` under non-negative weights holds exactly when every `p_{t,i} = 0`, this Requirement's obligation is identical under both readings of `n_i`; the redefinition changes only the `n_i > 0` branch, which this Requirement does not constrain.

**Source:** `wayfinder/tickets/A3-2.md`, change `fix-openspec-doc-bugs` design.md (Decision 2), change `2026-10-16-centroid-driver-soft-mass-ni-and-float32-invariant-frame` design.md (Decision 1)

#### Scenario: Empty-cell preserves centroid exactly
- **WHEN** the driver channel receives a batch where expert `i` has `n_i = 0`
- **THEN** the post-step centroid satisfies `‖c_i^(t+1) − c_i^(t)‖₂ < 10⁻¹²` (machine-epsilon identity)

#### Scenario: No phantom updates from clamped normalization
- **WHEN** an implementation is audited via source grep
- **THEN** there is no `.clamp_min(1e-9)` / `.clamp_min(ε)` call whose result is used as a denominator in the empty-cell branch (denominator-zero would propagate and break the invariant)

#### Scenario: Sub-unit soft mass is not treated as empty
- **WHEN** the driver channel receives a soft assignment with `0 < n_i < 1` for some expert `i`
- **THEN** the expert is NOT treated as an empty cell: the post-step centroid is not required to equal `c_i^(t)`, and the mean uses `n_i` itself as the denominator rather than a clamped surrogate

<a id="req-23"></a>

### Requirement: Spherical Re-Projection And Zero-Vector Invariant

**Phase scope.** The norm invariant of this Requirement is asserted for **Phase 1–4** only (1–3 EMA and 4 Projected SGD). **Phase 0 (K-Means seeding) is explicitly excluded**: its driver is a no-op that returns the input centroids unchanged, so it performs no driver-channel update for this Requirement to constrain, and the `‖c_i‖₂ ≈ 1.0` precondition for Phase 0 is the caller's obligation per `decompmoe-skeleton` req-18. This narrowing resolves a peer-spec contradiction in which this Requirement asserted the invariant for "any Phase (including 0)" while req-18 assigned Phase 0 normalization to the caller against a no-op driver.

**Arithmetic frame and bound.** After every driver-channel update in Phase 1–4, the centroid MUST satisfy `max_i |‖c_i‖₂ − 1.0| < 3×10⁻⁷`. The `‖c_i^(t+1)‖₂ ≡ 1.0` form is a **DISPLAY FORM, not a normative equality**: `1.0` holds only in exact real arithmetic, and the normative claim is this bound.

- **Frame**: the bound is stated in **float32** arithmetic — the dtype the driver executes in — at the **frozen MVP width `d_c = 16`**, where the float32 unit roundoff is `eps32 = 1.1920928955078125e-07`. Measured at that width: one driver step yields `max_i |‖c_i‖₂ − 1.0| = 5.96e-08` (0.50 × eps32); a bare L2-normalization round-trip `normalize(normalize(x))` yields `1.1920928955078125e-07` (1.00 × eps32); and a scan of 3000 draws × 4 phases at the MVP `N_e = 16` yields a worst case of `1.7881393432617188e-07` (**1.5 × eps32**) — a stable limit rather than a random tail, since 400 and 3000 draws return the same value. The prior `1e-7` sat below the round-trip error of the identity itself, so the invariant was unsatisfiable by any implementation and held only when a fixture happened to land underneath it.
- **Scope, and what this constant is NOT**: `3×10⁻⁷` is an **empirical envelope at `d_c = 16`**, roughly **1.7×** the observed worst case (`1.7881393432617188e-07`, itself 1.5 × eps32) and roughly 5× *tighter* than the dimension-dependent float32 envelope `d_c · eps32 = 1.91e-06`. It is a constant only because `d_c` is frozen at 16. A length-`d_c` sum of squares carries dimension-dependent relative error, so **no dimension-independent constant bound exists**: any claim of the form `≤ C·eps` for a fixed `C` is false at large `d_c`, and this constant MUST NOT be generalised to other widths. `decompmoe-skeleton` req-19 derives that dimension-dependent bound for `spherical_l2_normalize` and records the identical warning; the two MUST be read together.
- If the unnormalized candidate `u_i` satisfies `‖u_i‖₂ < 10⁻⁹` (degenerate isotropic collapse from the spherical EMA), the implementation MUST fall back to the previous centroid `c_i^(t+1) = c_i^(t)` to prevent NaN propagation and preserve the geometric boundedness of `logit = β · (C^T c − 1) ∈ [−2β, 0]`. The hard guarantee `‖c_i‖₂ = 1` is required by Req 7 (`d ∈ [0, 2]`, `‖∂logit/∂C‖ ≤ β_max = 32`).

**Source:** `wayfinder/tickets/A3-2.md`, change `fix-openspec-doc-bugs` design.md (Decision 2), change `2026-10-16-centroid-driver-soft-mass-ni-and-float32-invariant-frame` design.md (Decision 2)

#### Scenario: Spherical norm is strictly one in Phase 1-4
- **WHEN** the driver channel completes a step in **Phase 1–4** (1–3 EMA or 4 Projected SGD; Phase 0 K-Means is out of scope for this Requirement — see the Phase scope note above)
- **THEN** `max_i |‖c_i‖₂ − 1.0| < 3×10⁻⁷` over all experts, in float32 at the frozen MVP width `d_c = 16`

#### Scenario: The bound is an envelope at the frozen width, not a general constant
- **WHEN** the bound above is read at any width other than the frozen MVP `d_c = 16`
- **THEN** it does not apply; the applicable bound at that width is the dimension-dependent one derived in `decompmoe-skeleton` req-19, and `3×10⁻⁷` MUST NOT be carried across widths

#### Scenario: Near-zero candidate falls back
- **WHEN** the unnormalized candidate `u_i` has `‖u_i‖₂ < 10⁻⁹`
- **THEN** the post-step `c_i^(t+1) == c_i^(t)` element-wise and no NaN appears in the centroid tensor
