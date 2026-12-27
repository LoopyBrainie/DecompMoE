# Spec Delta

## MODIFIED Requirements

### Requirement: Post-FFN Geometric Mount Point

The system MUST mount the geometric routing chain at the **Post-FFN** position of each Decoder-Only Llama block. The system MUST NOT introduce Pre-Attention Dynamic Bias as a routing mechanism. FlashAttention, PagedAttention, and expert-parallel frameworks MUST remain untouched.

**Pre-Norm mount topology**: `h` denotes the residual stream at the routing chain's mount point (the block's residual state immediately before the experts are evaluated). The routing chain consumes a Pre-Normed expert input `m = Norm(h)` and produces `x_out = h + Σ_{i ∈ I_k} p_i · Expert_i(m)` (`Req 8` `#req-8`), where `Norm` is an RMSNorm with the closed form `RMSNorm(x) = rmsnorm_gain ⊙ x / sqrt((1/d_model) · Σ_j x_j² + ε)` at `ε = 1e-6`, with `rmsnorm_gain ∈ R^{d_model}` its per-channel gain (canonical parameter name `rmsnorm_gain`, distinct from the β parameterization `gamma`). Norm ownership depends on the mount topology and MUST be respected: (i) if the MoE routing chain **replaces** the Dense FFN sublayer, `Norm` MUST be the block's existing FFN pre-norm `ffn_norm` (`RMSNorm_2`); (ii) if the routing chain is **mounted after** an existing Dense FFN sublayer, `Norm` MUST be an independent `moe_norm` (its own `rmsnorm_gain`) and MUST NOT share norm weights with the Dense FFN's `ffn_norm`; in this topology `h` is the residual stream after the Dense FFN's residual add. Each norm gain is a block-level LayerNorm gain and stays outside the routing-chain parameter inventory (assumption 4 of `Req 11` `#req-11`). **Hand-off note**: this skeleton is formalize-only — no `RMSNorm` or `BlockAdapter` producer exists in `src/` (implementation deferred to the training/inference effort per `CLAUDE.md` §7); this clause binds the downstream implementation.

**Source:** `wayfinder/tickets/A2-1.md`, change `specify-router-block-and-grad-accum` design.md (Decision 2), change `specify-phase-lifecycle-and-param-groups` design.md (Decision 4)

#### Scenario: Mount point preserves attention subsystem
- **WHEN** the routing chain executes for a token
- **THEN** it consumes the Post-FFN residual stream output and produces a residual-stream add, leaving Q/K/V paths and the attention subsystem unmodified

#### Scenario: Pre-Attention Dynamic Bias is out of scope
- **WHEN** the spec is reviewed
- **THEN** Pre-Attention Dynamic Bias appears only in Future Work notes and not as an active requirement

#### Scenario: Pre-Norm ownership under the two mount topologies
- **WHEN** the routing chain replaces the Dense FFN sublayer, or is mounted after a Dense FFN sublayer
- **THEN** in the replace topology `Norm` is the block's `ffn_norm` (`RMSNorm_2`), and in the after-Dense-FFN topology `Norm` is an independent `moe_norm` whose gain MUST NOT be shared with the Dense FFN's norm, with `h` the residual stream at the mount point; in both topologies `m = Norm(h)` and `x_out = h + Σ_{i ∈ I_k} p_i · Expert_i(m)`

### Requirement: C Extraction Differentiability And Centroid Lifecycle

The system MUST compute the extraction in a fully differentiable manner (the D-path, no Straight-Through Estimator). The per-expert territory centroids `c_i^l` MUST evolve through a five-phase dual-channel lifecycle, strictly separating two orthogonal update channels:

**Driver Channel (CentroidDriver, gradient-free)**: responsible for centroid updates under explicit, deterministic rules.
- **Phase 0** — Spherical K-Means seeding (no gradient, no EMA): `c_i^(t+1) = KMeans(C)` initialization. **Phase 0 K-Means implementation is deferred to the training-time caller** (MVP scope per `CLAUDE.md §7 "Out of Scope"` — training execution out-of-scope). The canonical contract name in the codebase is `territory_seeding(C_batch, N_e, *, d_c)` (per req-2 "Formal Symbols And Code Naming" identifier map), which currently raises `NotImplementedError` with a verbatim pointer to this clause. Drivers and inference-time callers MUST NOT call `territory_seeding` at inference time; `CentroidDriver.step` Phase 0 (`Phase.SEEDING`) returns the input centroids detached as a no-op (see `extraction.py::CentroidDriver.step`, Phase 0 branch).
- **Phase 1** — Masked Spherical EMA at `α = 0.90` (`c_i^(t+1) = Normalize(0.90·c_i^(t) + 0.10·m_i^(t))`); driver channel Active; this is the "Fast Adapt (Warmup)" stage.
- **Phase 2** — Masked Spherical EMA at `α = 0.95` (`c_i^(t+1) = Normalize(0.95·c_i^(t) + 0.05·m_i^(t))`); driver channel Active; "Coarse Align" stage.
- **Phase 3** — Masked Spherical EMA at `α = 0.99` (`c_i^(t+1) = Normalize(0.99·c_i^(t) + 0.01·m_i^(t))`); driver channel Active; "High-Inertia Annealing (Pre-SGD)" stage.
- **Phase 4** — Projected SGD + L2 re-projection (`c_i^(t+1) = c_i^(t) − η·grad_c_i L_routing`, then `c_i^(t+1) ← c_i^(t+1) / ‖c_i^(t+1)‖₂`); driver channel Active and under gradient descent.

**Gradient Channel (AdamW optimizer)**: governs `c_i.requires_grad` and across-P AdamW registration. Phase 0–3 the gradient channel is **Frozen** (`c_i.requires_grad = False`, `c_i` NOT in AdamW parameter group). Phase 4 the gradient channel is **Active as a gradient source only** (`c_i.requires_grad = True`, but `c_i` MUST NOT be registered in the AdamW parameter group — `c_i` is updated exclusively by `CentroidDriver(PROJECTED_SGD).step` and after that call `c_i.grad = None`). Freezing the gradient channel MUST NOT propagate to the driver channel — Phase 1–3 driver channel remains Active even when the gradient channel is Frozen.

**Router-Entry Detach Boundary (gradient isolation)**: `extract_C(K, V, ...)` as a pure function MUST remain fully differentiable in `(K, V, proj_W_K, proj_W_V, proj_b)` and MUST NOT call `.detach()` on `K` or `V` internally (the `No STE in forward or backward` Scenario below is preserved verbatim). To stop the auxiliary losses `L_lb` / `L_sep` from back-propagating into the attention subsystem, the `.detach()` MUST be applied at the **routing entry** — `BlockAdapter.forward_residual(x, K, V)` passes `K.detach(), V.detach()` into `extract_C` — never inside `extract_C` itself. Here `proj_W_K, proj_W_V ∈ R^{H_kv × d_k × d_c}` and `proj_b ∈ R^{H_kv × d_c}` are the router's low-rank projection parameters (router projections `W^{K,proj}`, `W^{V,proj}`, `b` of `Req 5` `#req-5`), distinct from the attention projection matrices `W^Q, W^K, W^V, W^O` in `Req 11` `#req-11` assumption 3 (which have shape `d_model × d_k`). Under this boundary the router losses still reach `(c_i, gamma, proj_W_K, proj_W_V, proj_b)` (`Req 14` `#req-14`) while the attention K/V tensors and attention projection weights receive exactly zero gradient from `L_lb` / `L_sep`; calls to `extract_C` made directly (as in the extraction tests) keep non-zero gradients w.r.t. `K` and `V`. **Hand-off note**: no `BlockAdapter.forward_residual` producer exists in `src/` (formalize-only, `CLAUDE.md` §7); this detach boundary binds the downstream routing implementation. The Phase-4 gradient-source-only clause and the `c_i` exclusion from AdamW likewise have no optimizer producer in `src/` and bind the downstream training loop.

**Empty-Cell Invariant (Invariant 1)**: `mask` is a **soft assignment**: `mask[t, i]` is the routing weight of token `t` on expert `i`, so the per-expert mass `n_i = Σ_t p_{t,i}` is a non-negative **real number**, not a token count. (`n_i` was previously written as `|T_i| = Σ_t I[i ∈ Top-k(C_t)]`, an integer top-k count; that form describes a hard top-k indicator, not the soft assignment the driver is given, and it is corrected here. Under the hard-indicator reading a non-zero `n_i` would always be `≥ 1`, which is the assumption that made a unit-floor denominator correct on the wrong domain.) If `n_i = 0` for some expert `i`, the per-expert mean MUST default to the previous centroid: `m_i^(t) ≡ c_i^(t−1)`, which yields `c_i^(t+1) = c_i^(t)`. The implementation MUST NOT use `assignment_mask.sum().clamp_min(1e-9)` style normalization; such normalization introduces direction randomization on empty cells and breaks Dead Expert Resurrection. Under non-negative weights `n_i = 0` holds exactly when `p_{t,i} = 0` for every `t`, so this obligation is unchanged by the redefinition — the two readings of `n_i` coincide on the empty-cell branch, and diverge only for `n_i > 0`.

**Spherical Re-projection Invariant (Invariant 2)**: After every driver-channel update, the centroid MUST satisfy `‖c_i^(t+1)‖₂ ≡ 1.0`. **The `≡ 1.0` form is a DISPLAY FORM, not a normative equality** — the normative claim is the bound in the owning Requirement ("Spherical Re-Projection And Zero-Vector Invariant", req-23), stated there with its arithmetic frame; `1.0` holds only in exact real arithmetic. If the unnormalized candidate `u_i` has `‖u_i‖₂ < 10⁻⁹` (degenerate isotropic collapse), the implementation MUST fall back to the previous centroid `c_i^(t+1) = c_i^(t)` to prevent NaN and preserve the geometric boundedness of `logit = β·(C^T c − 1) ∈ [−2β, 0]`.

**Source:** `wayfinder/tickets/A3-2.md`, change `fix-openspec-doc-bugs` design.md (Decision 2), change `2026-10-16-centroid-driver-soft-mass-ni-and-float32-invariant-frame` design.md (Decision 1, Decision 2), change `specify-router-block-and-grad-accum` design.md (Decision 3), change `specify-phase-lifecycle-and-param-groups` design.md (Decision 2)

#### Scenario: No STE in forward or backward
- **WHEN** gradients are back-propagated through the extraction
- **THEN** every step of the pipeline contributes a finite gradient; no surrogate (STE) is inserted between `z` and `C`

#### Scenario: Router-entry detach isolates attention K/V without weakening extract_C
- **WHEN** a router loss is back-propagated through the routing chain entry (`BlockAdapter.forward_residual(x, K, V)` -> `extract_C(K.detach(), V.detach(), ...)`) and, separately, `extract_C` is called directly on `K`, `V` with `requires_grad=True`
- **THEN** the router chain gives the attention `K` / `V` tensors zero gradient (no path through the detached inputs) while `proj_W_K`, `proj_W_V`, `proj_b` receive non-zero gradient, and a direct `extract_C` call still gives `K` and `V` non-zero gradients (no `.detach()` inside `extract_C`)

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

### Requirement: Isotropic Squared-Chord Distance And Bounded Beta

The system MUST measure distance between `C_t^l` and `c_i^l` using the isotropic squared-chord distance `d(C, c_i) = 1 − C^T c_i ∈ [0, 2]`. The canonical learnable inverse-temperature parameter is the per-expert vector `gamma ∈ R^{N_e}` (one scalar `γ_i` per expert), with `β_i = inverse_temperature(γ_i)`; the scalar `beta_effective(gamma_p: float, ...)` helper in `Req 24` `#req-24` is a non-differentiable schedule oracle only (see `Req 24`). The system MUST parameterize the inverse-temperature using the **parameterization-space** form `β^param(γ) = β_min + (β_max − β_min) · Sigmoid(γ)` with `β_min = 0.1` and `β_max = 32`. The corresponding logit MUST be `logit = β · (C^T c − 1) ∈ [−2β, 0]`. The system MUST bound `‖∂logit/∂C‖₂` and `‖∂logit/∂c_i‖₂` by ` ≤ β_max = 32`, and `|∂logit/∂γ_i|` by ` ≤ 0.5(β_max − β_min) = 15.95`, as hard numerical-stability guarantees derived from ticket A4-1.

**Operational-domain override (Invariant 3)**: per-phase effective β MUST be:
- **Phase 1**: `β^eff = 1.0` (fixed, regardless of `γ`).
- **Phase 2–3**: `β^eff = Clamp(β^param(γ), 1.0, β_max(t))` where `β_max(t)` is the phase-driven schedule (`1.0 → 4.0` in Phase 2, `4.0 → 16.0` in Phase 3).
- **Phase 4**: `β^eff = 1.0 + 31.0 · Sigmoid(γ')` — continuous reparameterization. On entering Phase 4, `γ` MUST be reset to `γ' = ln((β_{p3} − 1) / (32 − β_{p3}))` so `β^eff` is continuous at the boundary, and AdamW momentum MUST be reset for `γ` (per A6b-1).

`β_min = 0.1` exists to keep `σ'(γ)` non-degenerate in the parameterization space (e.g., `γ_init ≈ −3.5` gives `β_0 ≈ 1.035` with healthy gradient `σ'(−3.5) ≈ 0.02845`, verified at 50-digit mpmath precision `σ'(−3.5) = 0.0284530238797355598396878271273`). The operational-domain floor `1.0` in Phase 4 is independent and exists to prevent routing resonance.

Per-expert scalar weights `w_i` MUST NOT appear in the logit; the mixing weight for top-k routing IS the softmax probability `p_i` (per A4-2 and CLAUDE.md §6). `w_i` MUST NOT appear in any stage, in any formulation, in any reserved form.

**Source:** `wayfinder/tickets/A4-1.md`, `wayfinder/tickets/A4-2.md`, `wayfinder/tickets/A6b-1.md`, change `specify-phase-lifecycle-and-param-groups` design.md (Decision 3)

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

### Requirement: Numerical Safeguards

The system MUST execute the standard training step as `Backward → clip_grad_norm_(1.0) → optimizer.step() → CentroidDriver.step()`, whose final stage is `CentroidDriver(PROJECTED_SGD).step` in Phase 4 (Projected SGD + L2 re-projection, a first-order Riemannian SGD equivalent on the spherical constraint). `c_i` MUST NOT be registered in the AdamW parameter group in any phase; after the Phase-4 driver step returns, the caller MUST explicitly set `c_i.grad = None` (because `optimizer.zero_grad()` clears only registered parameters and does not cover `c_i`). The system MUST implement all five safeguards: (1) Global Gradient Clipping at threshold `1.0` covering all learnable parameters — the clipped parameter set MUST include `c_i` in Phase 4 (`c_i.requires_grad = True`) even though `c_i` is excluded from the AdamW parameter group, so callers MUST pass both the optimizer's parameters and `c_i` to `clip_global_grad_norm_`; (2) NaN Detection & Escalation with `1 skip → 3 consecutive NaN trigger LR ÷ 10 → 10 consecutive NaN halt training`; (3) Dead Expert Splitting Resurrection triggered when `f_i^avg < 1 / (2 · N_e)` for 200 consecutive steps (clones `j* = argmax f_j^avg`, perturbs with `ε ~ N(0, 0.05² I)`, sets `β_i ← 0.85 · β_{j*}` and `β_{j*} ← 0.85 · β_{j*}`, rate-limited to once per 1000 steps). At MVP scale `N_e = 16`, `1/(2 · N_e) = 1/32`; the rule is `f_threshold = 1/(2 · N_e)` parameterized by `N_e`, not a hardcoded `1/128` from a prior `N_e = 64` design; (4) β Saturation Guard with warning at `β_i > 30.4` (95% of `β_max`) and global `LR ÷ 2` when more than 50% of experts have `β_i > 28.8` (90% of `β_max`); (5) Loss Spike Defense in Phase 3+ with `L_task > 2.5 · EMA(L_task)` triggering `LR × 0.8`.

**Accumulation boundary (STEP_ORDER scope)**: The standard step order `Backward → clip_grad_norm_(1.0) → optimizer.step() → CentroidDriver.step()` describes **one optimizer step**. Under gradient accumulation over `G` micro-batches, the `backward` phase spans the `G` micro-batch backward passes — accumulating `L_task / G` gradients and the routing statistics per `Req 12` (`#req-12`) — while `clip_grad_norm_(1.0)`, `optimizer.step()`, `CentroidDriver.step()` (driver-channel Masked Spherical EMA in Phases 1–3; Projected SGD + L2 re-projection in Phase 4, followed by `c_i.grad = None`) and the `L_task` EMA update MUST each execute exactly once per optimizer step, never per micro-batch. Per-micro-batch EMA updates are forbidden: at `G = 32` they turn the Phase 3 inertia `0.99` into `0.99^{32} ≈ 0.72498` per optimizer step, collapsing the High-Inertia Annealing stage. **Hand-off note**: no accumulation loop or optimizer-step runner exists in `src/` (formalize-only, `CLAUDE.md` §7); this clause binds the downstream training loop. The Phase-4 `c_i` exclusion from AdamW, the `c_i.grad = None` clearing, and the inclusion of `c_i` in the global clipping set likewise bind the downstream training loop.

**Source:** `wayfinder/tickets/A6a-2.md` (historical, threshold `1/128`), change `fix-openspec-doc-bugs` design.md (Decision 7 — threshold superseded by `1/(2·N_e)`); change `2026-09-29-fix-b10-b11-b12-test-guard-fidelity` design.md (Decision 4 — rate-limit window edge pinned as exclusive (`Δ = R` not deferred) and the per-window-quota reading corrected to the implemented per-call deferral gate), change `specify-router-block-and-grad-accum` design.md (Decision 4), change `specify-phase-lifecycle-and-param-groups` design.md (Decision 2)

#### Scenario: Standard step ordering
- **WHEN** a training step completes
- **THEN** the order is `Backward → clip(1.0) → optimizer.step() → CentroidDriver.step()`; in Phase 4 the last call is `CentroidDriver(PROJECTED_SGD).step(...)` which performs Projected SGD and L2 re-projection, `c_i` lies on the unit sphere after the step, and `c_i.grad` is explicitly set to `None` afterwards; `c_i` is NOT in the AdamW parameter group

#### Scenario: NaN escalation ladder
- **WHEN** consecutive NaN step counts are 1, 3, and 10 respectively
- **THEN** the responses are: skip + zero_grad (+ AMP scaler decay); `LR ÷ 10`; halt and alert

#### Scenario: Resurrection respects rate limit
- **WHEN** `should_resurrect(f_history, current_step, last_resurrection_step, *, N_e, ...)` is called with `Δ := current_step − last_resurrection_step` and `R := RESURRECTION_RATE_LIMIT_STEPS` (at MVP `R = 1000`)
- **THEN** the call is **deferred** — it returns `set()` at the rate-limit guard — **if and only if `Δ < R`**. The window edge is **exclusive**: `Δ = R` is **not** deferred and the call proceeds to the dead-expert trigger. The normative formalization (monotone single-jump predicate, the per-pair window equivalence, and the `R`-aligned counterexample that fixes the edge) is `openspec/specs/decompmoe-skeleton/spec.md` req-12 Scenario "Resurrection rate-limited"; guarded by `tests/test_safeguards.py::test_should_resurrect_rate_limit_boundary`. **Scope correction**: the prior wording — "two experts meet the dead-expert trigger within the same 1000-step window … only one resurrection event executes; the second is deferred" — described a **per-window quota of one resurrection**, which `should_resurrect` does **not** implement: it returns **every** expert satisfying the per-step trigger in the call (`safeguards.py::should_resurrect`, no one-per-window clipping). The rate limit is a **per-call deferral gate** only, and this Scenario is restated to match the implemented contract; the superseded reading is recorded here rather than silently dropped.

#### Scenario: Beta saturation guard
- **WHEN** any single executor reaches `β_i > 30.4` or more than 50% of experts cross `β_i > 28.8`
- **THEN** the system logs a warning or halves the global learning rate respectively

#### Scenario: step boundary and EMA run once per optimizer step
- **WHEN** training uses gradient accumulation over `G = 32` micro-batches for one optimizer step
- **THEN** backward runs per micro-batch, while `clip_grad_norm_(1.0)`, `optimizer.step()`, `CentroidDriver.step()` (the driver-channel update) and the `L_task` EMA each run once per optimizer step; a per-micro-batch EMA would make the Phase 3 `0.99` inertia equal `0.99^{32} ≈ 0.72498` and MUST NOT occur

### Requirement: Five-Phase Time-Driven Schedule

The system MUST partition training into five phases with the fixed duration ratios `1% / 5% / 20% / 30% / 44%` (i.e., 1 K / 5 K / 20 K / 30 K / 44 K steps under a 100 K total). The phase boundary timestamps MUST be `1 K / 6 K / 26 K / 56 K / 100 K`. Phase 0 MUST be Spherical K-Means seeding (driver Active, gradient Frozen). Phase 1 MUST freeze the gradient channel for `(c_i, gamma, proj_W_K, proj_W_V, proj_b)` and train the expert FFNs only, with `L_lb` logged (the `α · L_lb` term stays in `L_total` per `Req 12` `#req-12`; its gradient path runs only through `P_i` into `(c_i, gamma, proj_W_K, proj_W_V, proj_b)` — exactly the set frozen in this phase — so no trainable parameter receives an `L_lb` gradient); the driver channel remains Active and executes Masked Spherical EMA at `α = 0.90`. Phase 1 β MUST be 1.0 (fixed). Phase 2 MUST freeze the gradient channel for `(c_i, gamma)` (unfreezing `proj_W_K`, `proj_W_V`, `proj_b`), train the router via driver-channel Masked Spherical EMA at `α = 0.95`, with operational `β` ramping `1.0 → 4.0` and Dead Expert Resurrection active. Phase 3 MUST continue router training via driver-channel Masked Spherical EMA at `α = 0.99`, with operational `β` ramping `4.0 → 16.0`, `λ(t)` cosine-ramping `0 → 0.001`, and Loss Spike Defense plus β Saturation Guard active; the gradient channel remains Frozen for `(c_i)` (only `gamma` leaves the frozen set — parameter-group membership, not a nonzero gradient: per `Req 24` `#req-24` the Phase-2/3 upper clamp saturates, so `∂β^eff/∂γ ≡ 0` through Phase 3). Phase 4 MUST unfreeze the gradient channel for every learnable parameter except `c_i` (small learning rate); `c_i` MUST NOT be registered in the AdamW parameter group and MUST be updated exclusively by the driver-channel `CentroidDriver(PROJECTED_SGD).step` (Projected SGD + L2 re-projection, `c_i ← L2Normalize(c_i − η·grad_{c_i})`), followed by explicit `c_i.grad = None`; switch to the continuous reparameterization `β^eff = 1 + 31 · σ(γ')` (with `γ'` reset on entry for continuity, see Req 7 (Isotropic Squared-Chord Distance And Bounded Beta) Invariant 3), fix `λ = 0.001`, and MUST reset AdamW momentum only for `gamma` (the `exp_avg`, `exp_avg_sq`, and `step` slots) at the Phase 3 → 4 boundary, leaving every other parameter's AdamW buffers untouched.

**Frozen-name helper scope**: `phase_step_frozen_names(phase)` enumerates only the **routing-chain** freeze set (`c_i`, `gamma`, `proj_W_K`, `proj_W_V`, `proj_b`); it is not a complete model-wide freeze mask. Phase 1's obligation to "train the expert FFNs only" means the training loop freezes all non-expert modules too (attention, embedding/head, `rmsnorm_gain`, biases); those non-routing names are outside the helper's return set and MUST NOT be inferred from it. **Hand-off note**: no training loop, optimizer container, or parameter-registration consumer exists in `src/` (formalize-only, `CLAUDE.md` §7); the γ-only AdamW reset, Phase-4 `c_i` driver-only update, `c_i.grad = None` clearing, and non-routing freeze policy bind the downstream training loop.

**Source:** `wayfinder/tickets/A6b-1.md`, change `fix-openspec-doc-bugs` design.md (Decision 2), change `specify-phase-lifecycle-and-param-groups` design.md (Decisions 1, 2, 5)

#### Scenario: Phase boundary timestamps
- **WHEN** training crosses 1 K, 6 K, 26 K, 56 K, or 100 K steps
- **THEN** the system transitions to Phase 1, 2, 3, 4, or END respectively

#### Scenario: Adam momentum reset on Phase 4 entry
- **WHEN** the schedule enters Phase 4
- **THEN** only `gamma`'s AdamW state — `exp_avg`, `exp_avg_sq`, and `step` — is reset before the first Phase 4 step; every other parameter's AdamW buffers are untouched; and `gamma` is reset to `γ' = ln((β_{p3} − 1) / (32 − β_{p3}))` (broadcast elementwise to all `N_e` entries) so `β^eff` is continuous at the boundary

#### Scenario: Phase 4 `c_i` is updated only by the centroid driver
- **WHEN** a Phase 4 training step executes
- **THEN** `c_i` is NOT in the AdamW parameter group (so `optimizer.step()` does not change `c_i` and `optimizer.zero_grad()` does not clear it); `c_i.requires_grad = True` supplies `grad_{c_i}` to `CentroidDriver(PROJECTED_SGD).step(...)`, which performs Projected SGD + L2 re-projection so `‖c_i‖₂ = 1` (impl frame); after the driver step returns, the caller explicitly sets `c_i.grad = None`

#### Scenario: Gradient channel Frozen does not block driver channel
- **WHEN** training is in Phase 1, 2, or 3 with the gradient channel Frozen for the relevant parameter
- **THEN** the driver channel still updates `c_i` via Masked Spherical EMA (Phases 1–3) at the prescribed `α`, while `c_i.requires_grad = False`; `c_i` is NOT registered in the AdamW parameter group

### Requirement: Beta Parameterization Space vs Operational Domain

The system MUST maintain a clean separation between two domains: the **parameterization space** (`β^param(γ) = 0.1 + 31.9 · σ(γ)`, theoretical interval `[0.1, 32]`) and the **operational domain** (per-phase effective `β^eff`). `β_min = 0.1` exists in parameterization space to keep `σ'(γ)` non-degenerate in the cold-start region (e.g., `γ_init ≈ −3.5` gives `β_0 ≈ 1.035` with healthy gradient `σ'(−3.5) ≈ 0.02845`, verified at 50-digit mpmath precision `σ'(−3.5) = 0.0284530238797355598396878271273`; lowering the floor to `1.0` (i.e., switching to the counterfactual parameterization `β = 1.0 + 31.0 · σ(γ)`) would require `γ_init ≈ −6.7835`, with `σ'(-6.7835) ≈ 1.130e-3`, a 25× gradient starvation). The operational floor `1.0` is independent and exists to prevent routing resonance at runtime.

**Canonical `gamma` shape and helper boundary**: the learnable inverse-temperature parameter is the per-expert vector `gamma ∈ R^{N_e}` (one scalar `gamma_i` per expert; MVP `N_e = 16`), and the per-expert temperature is `β_i = β^param(gamma_i) = 0.1 + 31.9 · σ(gamma_i)` elementwise. The scalar reset helpers `gamma_reset_for_phase2()` and `gamma_reset_for_phase4(β_p3)` return scalar values broadcast elementwise to all `gamma_i`. `schedule.py::beta_effective(gamma_p: float, phase, step)` is a **non-differentiable schedule-layer scalar helper**: it casts through `float()`/`torch.as_tensor`, which severs the autograd graph, so it MUST NOT be used in forward/backward computation requiring gradients; differentiable forward/backward uses `decompmoe.beta.inverse_temperature(gamma)` (Phases 2–3) or `phase4_inverse_temperature(gamma)` (Phase 4) on the `(N_e,)` vector, composed with the scalar `phase_beta_max(phase, step)` clamp. The per-phase formulas below are written in scalar form and apply elementwise per expert `i`. **Hand-off note**: no routing/gating forward producer exists in `src/` for the per-expert `gamma` vector (formalize-only, `CLAUDE.md` §7); `beta_effective` is the only schedule-layer producer (scalar oracle), while the differentiable per-expert path binds the downstream routing implementation.

Per-phase effective `β^eff`:

- Phase 1: `β^eff = 1.0` (fixed, regardless of `γ`).
- Phase 2–3: `β^eff = Clamp(β^param(γ), 1.0, β_max(t))` where `β_max(t)` is the phase schedule (`1.0 → 4.0` Phase 2, `4.0 → 16.0` Phase 3).
- Phase 4: `β^eff = 1 + 31.0 · σ(γ')` — continuous reparameterization. On Phase 4 entry, `γ` is reset to `γ' = ln((β_{p3} − 1) / (32 − β_{p3}))` so `β^eff` is continuous at the boundary, and AdamW momentum for `γ` is reset. This avoids the hard-clamp gradient-zero trap at the `[1.0, 32.0]` box boundary.

**Source:** `wayfinder/tickets/A4-1.md`, `wayfinder/tickets/A6b-1.md`, change `2026-09-28-fix-a2-a3-a4-residual-precision-claims` design.md (Decision 3 — counterfactual `γ_init` last-digit rounding correction; exact 50-digit mpmath value `−6.783545399795103364342` derived from `β_0 = 0.1 + 31.9·σ(−3.5) = 1.035060160968266571803`), change `2026-10-04-phase2-gamma-reset-ramp-closure` design.md (Decision 1 — Phase-2 entry γ reset and the Phase-2/3 gradient-path boundary; the two added Scenarios), change `specify-phase-lifecycle-and-param-groups` design.md (Decision 3)

#### Scenario: Parameterization floor preserves cold-start gradient

- **WHEN** `γ` is initialized to `γ_init ≈ −3.5`
- **THEN** `β_0 ≈ 1.035` and `σ'(γ_init) ≥ 0.02` (healthy gradient in the cold-start region)

#### Scenario: Phase 3 → 4 transition is continuous

- **WHEN** Phase 4 is entered at `β_{p3} = 16.0`
- **THEN** `γ' = ln(15/16) ≈ −0.0645385...` is set, AdamW momentum for `γ` is reset, and `β^eff(Phase 4, t=0) = 16.0` exactly (continuity)

#### Scenario: Counterfactual β_min = 1.0 forces a 5-significant-figure γ_init

- **WHEN** the counterfactual parameterization `β = 1.0 + 31.0 · σ(γ)` is required to reproduce the same `β_0` as the adopted `β^param(γ) = 0.1 + 31.9 · σ(γ)` at `γ_init ≈ −3.5`
- **THEN** the required `γ_init` is `≈ −6.7835` (exact 50-digit mpmath value `−6.783545399795103364342`), NOT `−6.7836` — the latter back-substitutes to `β_0 = 1.0350582488933886469` instead of the spec's `β_0 = 1.035060160968266571803`
- **AND** the test guarding this claim MUST derive `β_0` independently from the adopted-path declaration `γ_init ≈ −3.5` and then invert it to the counterfactual `γ_init` (a cross-reconciliation of two separate spec declarations, not a re-statement of the asserted expression), and MUST assert the 5-sig literal form via `round(γ_full, 4) == -6.7835` so that a half-up rounding of the exact value to `-6.7836` fails the guard
- **AND** the guard tolerance MUST accommodate the rounding error of the 5-sig literal `−6.7835`, stated with its reference frame explicit rather than as a single unlabelled number: in **γ-space** the literal sits `4.54e-5` from the exact root (`|−6.7835 − (−6.783545399795103364342)| = 4.5399795e-5`), and it is this γ-space gap that the normative `abs=1e-4` tolerance bounds (`2.2×` the gap); the *same* discrepancy expressed in **β-space** is `|β(−6.7835) − β_0| = 1.5899599e-6`, consistent with the γ-gap times the local slope `|dβ/dγ| = 31 · σ'(−6.7835) = 0.0350220952386` (`4.5399795e-5 × 0.0350220952386 = 1.5899959e-6`, matching the exact β residual to `2.3e-5` relative). A tolerance near machine epsilon is NOT valid for a 5-significant-figure literal. (For contrast the rejected `−6.7836` literal has β-space residual `1.9120749e-6` at slope `0.0350186011251` — only `20%` larger than the `−6.7835` residual — while its γ-space gap is `5.46e-5` rather than `4.54e-5`. A β-space guard therefore does **not** separate the two literals: any `abs` that admits `1.5899599e-6` also admits `1.9120749e-6`, so the discriminating assertion is necessarily in γ-space — the `round(γ_full, 4) == -6.7835` guard above, which `−6.7836` fails by `1e-4`.)

#### Scenario: Phase-2 entry γ reset saturates the operational clamp (float32 frame)

- **WHEN** `β^eff` is evaluated at the Phase-2 entry γ reset value `gamma_reset_for_phase2() = 0.0`, for `phase ∈ {2, 3}` and `step` swept over the pinned phase grid
- **THEN** in the declared **float32 operational frame** — the frame the implementation runs in, because `torch.as_tensor(<python float>)` adopts the torch default float dtype and the clamp's `max` scalar is therefore cast to float32 before it saturates — the result MUST be **bit-identical** to `torch.tensor(phase_beta_max(phase, step), dtype=torch.float32)`. This is the saturated-branch identity: the clamp returns its upper bound, so the exact-arithmetic equality `β^eff ≡ phase_beta_max` holds by construction
- **AND** the reset value MUST keep that saturation **strict within the same frame**: `float32(β^param(0)) = 16.0499992 > float32(phase_beta_max(3, 55_999)) = 15.9996004`, i.e. margin `0.0503988` in the float32 frame (`0.0504` in exact arithmetic). The exact saturation threshold is `γ* = logit(σ(γ*))`, where `σ(γ*) = (cap − 0.1)/31.9 = 0.498420062695924765` with `cap = phase_beta_max(3, 55_999) = 15.9996` — hence `γ* = −0.0063197702502534928936` in exact arithmetic (`−0.006319770250253427` in float64 — the reading of `logit((cap − 0.1)/31.9)` at the implementation's `cap = phase_beta_max(3, 55_999)`, which is `15.999600000000001`; at the decimal literal `15.9996` the same recipe gives `−0.006319770250253539`, so the frame MUST name which cap it evaluated) — whose margin is `≈ 0` **by construction**: it is the boundary itself, not a safe operating point. The rounded literal `−0.006318` does saturate, but only by `1.41e-5` **in β-space** (exact arithmetic; `1.34e-5` in the float32 frame), while the **γ-space** gap is `1.7702503e-06`, so `0.0` is the boundary-robust choice by a factor of `≈ 3570` in exact arithmetic (the earlier `≈ 3574` came from feeding the already-rounded `1.41e-5` back into the ratio). Note that the *derivation* `logit(0.498420) = −0.0063200210364567038` overshoots into a **negative** margin of `−2.507862e-07` relative to `γ*` and does not saturate at all: any γ at or below it violates this clause
- **AND** the offset between the float32 result and the float64-computed `phase_beta_max` is **representation error only**, measured max `4.10e-7` over the same sweep (≈ half-ulp at 16). It is **documentation, NOT a test tolerance**
- **AND** the equality MUST **NOT** be restated as a bare `==` against a float64-computed `phase_beta_max`: such a form is unsatisfiable by construction and, read as a guard, looks stricter while being weaker. This follows the `decompmoe-skeleton` req-19 display-form precedent (a "equals 1.0" claim degraded from exact equality to a provable bound, with an explicit prohibition on restating it as bare `==`) and governance req-gov-1 §2
- **AND** the lower clamp MUST NOT engage in Phase 2 — the prior behaviour pinned `β^eff` at `1.035` from step `6_233` onward (because `phase_step_frozen_names(2)` includes `gamma`, so `γ` was frozen at `γ_init` and `β^param ≡ 1.035060`), which violated Req 14 (Five-Phase Time-Driven Schedule)'s `1.0 → 4.0` ramp; the arrival step of any `β^param`-driven traversal MUST NOT be relied upon, because it is not determined by this spec — it depends on `lr` and the weight-decay coefficient, neither of which is pinned

#### Scenario: The γ gradient path exists only from Phase 4 onward

- **WHEN** `γ` is a tensor with `requires_grad = True`, and `β^eff` is composed as the constant `1.0` for phase 1, as `Clamp(inverse_temperature(γ), 1.0, phase_beta_max(phase, step))` for phases 2–3, or as `phase4_inverse_temperature(γ)` for phase 4
- **THEN** `∂β^eff/∂γ ≡ 0` for phases 1–3 — Phase 1 is the constant function `1.0`, Phases 2–3 are upper-clamp saturation at `cap(t)`
- **AND** for Phase 4 at the reset point `γ' = ln(15/16)`, `σ(γ') = 15/31` and `σ'(γ') = (15/31)(16/31) = 240/961`, so `∂β^eff/∂γ' = 31 · σ'(γ') = 240/31 ≈ 7.7419355`
- **AND** the three gradient quantities MUST NOT be conflated: `7.75 = 31·σ'(0)` is the **upper bound at `γ' = 0`** (exported as `MAX_GRAD_PER_GAMMA_PHASE4 / 2`); `240/31` is the **slope at the reset point**; `0.9077 = 31.9·σ'(−3.5)` is a **parameterization-space** quantity at `γ_init` and is NOT an operational-domain value
- **AND** the schedule-layer helper `beta_effective` MUST keep taking `gamma_p: float` and returning a leaf tensor (`requires_grad = False`, `grad_fn = None`) — the differentiable primitives remain `inverse_temperature` and `phase4_inverse_temperature` in `decompmoe/beta.py`

#### Scenario: `gamma` is a per-expert vector and `beta_effective` is a non-differentiable scalar helper
- **WHEN** the learnable inverse-temperature parameter `gamma` has canonical shape `(N_e,) = (16,)` and `beta.inverse_temperature(gamma)` is evaluated, versus `schedule.beta_effective(gamma_p: float, phase, step)` called with a scalar
- **THEN** `inverse_temperature(gamma)` returns a `(N_e,)` per-expert `β_i` vector differentiable w.r.t. `gamma`; `beta_effective` takes `gamma_p: float`, returns a leaf tensor with `requires_grad = False` and `grad_fn = None`, and MUST NOT be used for forward/backward gradients (the graph is severed by `float()`); the per-expert operational path composes `inverse_temperature(gamma_i)` with the scalar `phase_beta_max(phase, step)` cap

### Requirement: Operational Domain γ' Reset Closed-Form Worked Example

On entering Phase 4, the system MUST reset `γ` to `γ' = ln((β_{p3} − 1) / (32 − β_{p3}))` so that `β^eff` is continuous at the Phase 3 → 4 boundary. The worked example for `β_{p3} = 16.0` MUST evaluate to `γ' = ln(15/16) ≈ −0.0645385...`. AdamW momentum state for `gamma` only — the `exp_avg`, `exp_avg_sq`, and `step` slots — MUST be reset on the same boundary; every other parameter's AdamW buffers MUST remain untouched. The closed form is pinned: `gamma_reset_for_phase4(16.0) ≈ −0.06454`, stated at 5-decimal display precision and therefore guarded by the exact rounding assertion `round(gamma_reset_for_phase4(16.0), 5) == -0.06454`. A 5-decimal display literal MUST NOT be pinned by a tolerance wider than its own half-unit `5e-6`; the previous `abs=1e-4` was `20 ×` that half-unit and admitted any γ-reset wrong by up to `0.15%` relative, which `governance` req-gov-1 obligation 2 forbids under either the display-literal or the float-closed-form reading. (References Req 7 (Isotropic Squared-Chord Distance And Bounded Beta) Invariant 3 / Req 24 (Beta Parameterization Space vs Operational Domain).)

**Hand-off note**: no optimizer-state container exists in `src/` (formalize-only, `CLAUDE.md` §7); the γ-only `exp_avg`/`exp_avg_sq`/`step` reset binds the downstream training loop.

**Source:** `wayfinder/tickets/A4-1.md` (historical, γ parameterization origin: `β_min + (β_max−β_min)·σ(γ)`), `wayfinder/tickets/A6b-2.md` (historical, phase-boundary optimizer state policy); change `fix-math-consistency-audit-2026-08` design.md (Decision 2 — closed-form `γ' = ln((β_{p3}−1)/(32−β_{p3}))` added by this change), change `specify-phase-lifecycle-and-param-groups` design.md (Decision 1)

#### Scenario: gamma reset is a real root of the boundary continuity equation

- **WHEN** the schedule enters Phase 4 with `β_{p3} = 16.0`
- **THEN** `γ' = ln((16 − 1) / (32 − 16)) = ln(15/16) ≈ −0.0645385...` and the resulting `β^eff(Phase 4, t=0) = 1 + 31 · σ(γ') = 16.0` exactly (continuity at the boundary); only `gamma`'s AdamW state (`exp_avg`, `exp_avg_sq`, `step`) is reset, and every other parameter's AdamW buffers remain untouched

### Requirement: CentroidDriver Dual-Channel Architecture Contract

The system MUST unify all centroid `c_i` lifecycle updates through a single `CentroidDriver` abstraction, with strictly orthogonal Driver Channel (gradient-free) and Gradient Channel (AdamW) responsibilities:

| Phase | Driver Channel (CentroidDriver) | Gradient Channel (AdamW) | EMA α | Physical meaning |
|---|---|---|---|---|
| 0 | K-Means seeding | Frozen (`requires_grad=False`) | N/A | Topological manifold init |
| 1 | Masked Spherical EMA | Frozen | `0.90` | Fast feature alignment (warmup) |
| 2 | Masked Spherical EMA | Frozen | `0.95` | Coarse manifold convergence |
| 3 | Masked Spherical EMA | Frozen | `0.99` | High-inertia annealing (pre-SGD) |
| 4 | Projected SGD + L2 re-projection | Excluded from AdamW (grad source only: `requires_grad=True`) | N/A | End-to-end joint optimization; `c_i` updated only by the driver |

Driver Channel guarantees: phases 1–3 execute Masked Spherical EMA at the prescribed `α` even when the Gradient Channel is Frozen (the previous "Phase 1 Frozen rule" matrix cell in A6b-1 is hereby superseded); phase 4 executes Projected SGD + L2 re-projection (`c_i ← L2Normalize(c_i − η·grad_{c_i})`). Gradient Channel guarantees: phases 0–3 set `c_i.requires_grad = False` and exclude `c_i` from the AdamW parameter group; phase 4 sets `c_i.requires_grad = True` **only as a gradient source for the driver channel** and MUST NOT register `c_i` in the AdamW parameter group. After each Phase-4 `CentroidDriver(PROJECTED_SGD).step(...)` call the caller MUST explicitly set `c_i.grad = None` (because `optimizer.zero_grad()` only clears registered parameters).

**Parameter groups and weight-decay exemptions**: AdamW parameter groups MUST be formed as follows: (i) **no-decay group** — `weight_decay = 0.0` — contains `gamma` (the β parameterization parameter), `rmsnorm_gain` (the RMSNorm per-channel gain, distinct from `gamma`), and every bias parameter (including `proj_b`; attention projections have no bias per Req 11 `#req-11` assumption 3); (ii) **decay group** — AdamW's normal `weight_decay` — contains the remaining matrix parameters: expert `W_g/W_u/W_d`, attention `W^{Q,K,V,O}`, router `proj_W_K/proj_W_V`, and embedding/head weights when present; (iii) `c_i` is excluded from AdamW entirely (hence naturally weight-decay exempt). The numeric values of `lr`, warmup, cosine schedule, and the `weight_decay` coefficient are intentionally NOT pinned by this spec (deferral; consistent with the Req 24 `#req-24` note that the `β^param` traversal arrival depends on unpinned `lr` and weight-decay coefficient); only the grouping/exemption semantics are normative. **Hand-off note**: no optimizer-construction or training-loop producer exists in `src/` (formalize-only, `CLAUDE.md` §7); this clause binds the downstream training loop, including the Phase-4 `c_i` exclusion, the post-step `c_i.grad = None` clearing, and the γ-only AdamW reset scope.

**Source:** `wayfinder/tickets/A6b-1.md` (historical, phase freeze rule per phase; Driver/Gradient channel structure for this freeze added by `fix-openspec-doc-bugs` Decision 2), change `fix-openspec-doc-bugs` design.md (Decision 2), change `specify-phase-lifecycle-and-param-groups` design.md (Decisions 2, 4)

#### Scenario: Driver Channel Active during Gradient Channel Frozen
- **WHEN** training is in Phase 1, 2, or 3 with the gradient channel Frozen for `c_i`
- **THEN** the driver channel updates `c_i` per the table above; `c_i.requires_grad = False`; `c_i` is NOT in the AdamW parameter group; the empty-cell and spherical re-projection invariants (Reqs above) hold

#### Scenario: Phase 4 switches Gradient Channel to Active
- **WHEN** training enters Phase 4
- **THEN** `c_i.requires_grad = True` only as a gradient source; `c_i` is NOT registered in the AdamW parameter group; `c_i` is updated exactly once per step by `CentroidDriver(PROJECTED_SGD).step(...)`; after that call `c_i.grad = None`; only `gamma`'s AdamW momentum state (`exp_avg`/`exp_avg_sq`/`step`) is reset; `gamma` is reset to `γ' = ln((β_{p3} − 1) / (32 − β_{p3}))`

#### Scenario: weight-decay groups and `c_i` exclusion
- **WHEN** the AdamW parameter groups are constructed
- **THEN** `gamma`, `rmsnorm_gain`, and every bias (including `proj_b`) have `weight_decay = 0.0`; `c_i` is absent from AdamW entirely; remaining matrix parameters (`W_g/W_u/W_d`, `W^{Q,K,V,O}`, `proj_W_K/proj_W_V`, embedding/head) are in the normal decay group; no specific `lr`/warmup/cosine/`weight_decay` numeric value is pinned by this spec
