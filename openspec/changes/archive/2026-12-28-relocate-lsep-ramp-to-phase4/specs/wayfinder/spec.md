# Spec Delta

## MODIFIED Requirements

### Requirement: Loss Composition

The system MUST train with `L_total = L_CE + α · L_lb + λ(t) · L_sep`, where `α = 0.01` is the Switch-style fixed weight on `L_lb`, and `λ(t)` follows a staged schedule: `0` in Phases 0–3; a cosine ramp from `0` to `0.001` over the front segment of Phase 4, parameterized by the Phase-4 duration fraction `r_ramp = 0.20` (`λ(t) = (0.001 / 2) · (1 − cos(π · u))` with `u = Clamp((t − t_{P4,start}) / (r_ramp · T_{P4}), 0, 1)`, where `t_{P4,start} = phase_boundaries(total_steps)[3]` and `T_{P4} = phase_boundaries(total_steps)[4] − phase_boundaries(total_steps)[3]`); and `0.001` fixed for the remainder of Phase 4 (`u = 1`). At the default `total_steps = 100_000` (Phase 4 step range `[56_000, 100_000]`; `T_{P4} = 100_000 − 56_000 = 44_000`), `t_{P4,start} = 56_000`, ramp end `64_800`, midpoint `60_400` (`λ = 5e-4`), and `λ = 0.001` for `step ≥ 64_800`. The Phase-4 `L_sep` gradient path requires `c_i.requires_grad = True` as the centroid driver-channel gradient source (`Req 6` `#req-6`, `Req 27` `#req-27`); at a Phase-4 step with `λ(t) > 0`, for a generic non-orthogonal centroid configuration, `∂(λ(t)·L_sep)/∂c_i ≠ 0`, while Phases 0–3 have `c_i.requires_grad = False` and therefore `λ(t) = 0` is mandatory rather than nominal.

**L_lb closed form**: `L_lb = N_e · Σ_i f_i.detach() · P_i`, where `f_i ∈ [0, 1]` is the per-expert hard routing fraction (averaged over the batch), `f_i.detach()` blocks gradient flow through `f_i`, and `P_i = (1/T) · Σ_t p_i(C_t)` is the per-expert differentiable soft routing probability averaged over the T tokens. The gradient path MUST run through `P_i` only (back into `logit → (C, c_i, β)`); `f_i` is treated as a non-differentiable importance weight.

**L_sep closed form (canonical Frobenius form)**: `L_sep = (‖C^T C‖_F² − N_e) / (N_e · (N_e − 1))`. The diagonal of `C^T C` contributes `N_e · 1` to the squared Frobenius norm (subtracted out), and each off-diagonal pair `(c_i, c_j)` with `i ≠ j` is counted twice (once as `(i, j)`, once as `(j, i)`). The equivalent `Σ_{i<j}` form MUST be `L_sep = (2/(N_e(N_e − 1))) · Σ_{i<j} (c_i^T c_j)²`; the `Σ_{i<j}` form with factor `1/(N_e(N_e − 1))` (half the canonical) is INCORRECT and MUST NOT appear.

The system MUST keep the notation distinction between per-token `C_t^l` and per-expert `C` matrix unambiguous.

**Multi-layer aggregation (mean over layers)**: For `L` layers the per-layer auxiliary losses are `L_lb^l` and `L_sep^l` (using that layer's `C_t^l` and `c_i^l`); the system MUST aggregate them across layers by the arithmetic mean, `L_lb = (1/L) · Σ_{l=1}^{L} L_lb^l` and `L_sep = (1/L) · Σ_{l=1}^{L} L_sep^l`. Summing across layers is FORBIDDEN: at `L = 4` the sum multiplies the effective `α` / `λ(t)` auxiliary weight by 4× relative to the mean. `L_CE` is the per-token logit-level term and is not layer-aggregated by this clause. **Hand-off note**: `L_total` in `src/` accepts a single-layer `c_centroids`; multi-layer aggregation is deferred to the downstream training loop (formalize-only, `CLAUDE.md` §7).

**Gradient accumulation (global-batch statistics)**: Under gradient accumulation over `G` micro-batches forming one optimizer step, let `T_b` be the token count of micro-batch `b` and `w_b = T_b / Σ_{b'} T_{b'}` (equal-length micro-batches give `w_b = 1/G`). `f_i` and `P_i` MUST be the global-batch weighted means `f̄_i = Σ_{b=1}^{G} w_b f_i^b` and `P̄_i = Σ_{b=1}^{G} w_b P_i^b`, and `L_lb = N_e · Σ_i f̄_i.detach() · P̄_i` is formed once on those accumulated statistics. Averaging per-micro-batch `L_lb` values independently is FORBIDDEN; the two forms differ by `Σ_b w_b N_e Σ_i f_i^b P_i^b − N_e Σ_i f̄_i P̄_i = N_e Σ_i Cov^w_b(f_i, P_i)`, where `Cov^w_b(f_i, P_i) = Σ_b w_b (f_i^b − f̄_i)(P_i^b − P̄_i)` is the `w_b`-weighted population covariance across the `G` micro-batches — the per-micro-batch form carries this covariance bias, while the global-batch form evaluates the exact product of means. Closing the gradient of the global `f̄_i P̄_i` term uses the router-entry detached `(K, V)` boundary of `Req 6` (`#req-6`): the micro-batch loop accumulates task-loss gradients (equal-length micro-batches: `L_task / G` per micro-batch; unequal lengths: token-weighted by `G · w_b`) and the routing statistics, and no `G` copies of the backbone activation graph need to be retained. **Hand-off note**: no accumulation loop exists in `src/` (formalize-only, `CLAUDE.md` §7); this clause binds the downstream training loop.


**Arithmetic frame (routing-chain FP32 isolation)**: `L_CE`, `L_lb`, `L_sep`, their reductions/means, `f_i`/`P_i` statistics, and the `L_task` EMA MUST be computed in float32 (float64 is allowed only for explicitly declared accumulations; BF16/FP16 reduction is FORBIDDEN); callers MUST pass float32 tensors/statistics, under which `L_total` returns float32 loss parts. The Python primitives remain dtype-transparent; BF16/FP16 outputs from them are call-site contract violations, not supported routing frames. **Hand-off note**: multi-layer/accumulation producers remain downstream; this frame binds them.

**Source:** `wayfinder/tickets/A6a-1.md`, change `specify-router-block-and-grad-accum` design.md (Decision 4, Decision 5), change `specify-expert-lifecycle-and-precision` design.md (Decisions 1–4), change `relocate-lsep-ramp-to-phase4` design.md (Decisions 1, 2)

#### Scenario: Phase-driven lambda schedule
- **WHEN** training progresses through the schedule at the default 100K budget
- **THEN** `λ(t) == 0` in Phases 0–3; in Phase 4 `λ(56_000) == 0.0`, `λ(60_400) ≈ 5e-4` (midpoint of the 20% ramp), and `λ(64_800) == 0.001`, with `λ(t) == 0.001` for `step ∈ [64_800, 100_000]`; the separation term is never non-zero in Phases 0–3

#### Scenario: Phase-4 L_sep gradient path is live
- **WHEN** `L_total` is evaluated in Phase 4 with `c_centroids` a leaf tensor having `requires_grad = True` at a generic non-orthogonal configuration, compared with `phase ∈ {0, 1, 2, 3}` where `c_i.requires_grad = False`
- **THEN** for Phase 4 at a ramp step with `λ(t) > 0`, `∂L_sep/∂c_centroids` is non-zero (and `∂(λ(t)·L_sep)/∂c_centroids` is non-zero); in Phases 0–3 `λ(t) == 0` makes the `L_sep` contribution identically zero, so the nominal Phase-3 ramp is removed

#### Scenario: L_lb gradient flows through P_i
- **WHEN** `L_total` is back-propagated
- **THEN** `∂L_lb / ∂P_i ≠ 0` (the `P_i` path is differentiable), while `∂L_lb / ∂f_i ≡ 0` (the `f_i.detach()` path is blocked)

#### Scenario: L_sep closed form (Frobenius)
- **WHEN** `c_centroids ∈ R^{N_e × d_c}` lies on the unit sphere
- **THEN** `L_sep == (‖C^T C‖_F² − N_e) / (N_e · (N_e − 1))` within `1e-6`; the diagonal `N_e` term is subtracted exactly once

#### Scenario: global-batch accumulation removes the covariance bias
- **WHEN** `f_i^b` and `P_i^b` are measured over `G` micro-batches with token counts `T_b` and weights `w_b = T_b / Σ_{b'} T_{b'}`
- **THEN** the global-batch `L_lb = N_e · Σ_i f̄_i.detach() · P̄_i` with `f̄_i = Σ_b w_b f_i^b`, `P̄_i = Σ_b w_b P_i^b` obeys `Σ_b w_b N_e Σ_i f_i^b P_i^b − N_e Σ_i f̄_i P̄_i = N_e Σ_i Cov^w_b(f_i, P_i)` where `Cov^w_b(f_i, P_i) = Σ_b w_b (f_i^b − f̄_i)(P_i^b − P̄_i)` is the weighted population covariance; the per-micro-batch weighted average MUST NOT be substituted for it

#### Scenario: auxiliary losses aggregate by mean over layers
- **WHEN** the model has `L = 4` layers, each with its own `L_lb^l` and `L_sep^l`
- **THEN** the aggregate is `L_lb = (1/L) · Σ_l L_lb^l` and `L_sep = (1/L) · Σ_l L_sep^l`; a cross-layer sum would give `4×` the effective auxiliary weight and is forbidden

### Requirement: Five-Phase Time-Driven Schedule

The system MUST partition training into five phases with the fixed duration ratios `1% / 5% / 20% / 30% / 44%` (i.e., 1 K / 5 K / 20 K / 30 K / 44 K steps under a 100 K total). The phase boundary timestamps MUST be `1 K / 6 K / 26 K / 56 K / 100 K`. Phase 0 MUST be Spherical K-Means seeding (driver Active, gradient Frozen). Phase 1 MUST freeze the gradient channel for `(c_i, gamma, proj_W_K, proj_W_V, proj_b)` and train the expert FFNs only, with `L_lb` logged (the `α · L_lb` term stays in `L_total` per `Req 12` `#req-12`; its gradient path runs only through `P_i` into `(c_i, gamma, proj_W_K, proj_W_V, proj_b)` — exactly the set frozen in this phase — so no trainable parameter receives an `L_lb` gradient); the driver channel remains Active and executes Masked Spherical EMA at `α = 0.90`. Phase 1 β MUST be 1.0 (fixed). Phase 2 MUST freeze the gradient channel for `(c_i, gamma)` (unfreezing `proj_W_K`, `proj_W_V`, `proj_b`), train the router via driver-channel Masked Spherical EMA at `α = 0.95`, with operational `β` ramping `1.0 → 4.0` and Dead Expert Resurrection active (Phase-2 only; it MUST NOT fire in Phases 0, 1, 3, or 4; its safeguard hard write to `gamma_i`/`gamma_{j*}` per `Req 13` `#req-13` is not blocked by the Phase-2 gradient-channel freeze of `gamma`). Phase 3 MUST continue router training via driver-channel Masked Spherical EMA at `α = 0.99`, with operational `β` ramping `4.0 → 16.0`, `λ(t) ≡ 0` (the `L_sep` ramp is relocated to Phase 4 by `Req 12` `#req-12`), and Loss Spike Defense plus β Saturation Guard active; the gradient channel remains Frozen for `(c_i)` (only `gamma` leaves the frozen set — parameter-group membership). At the Phase 2 → 3 boundary the caller MUST apply the Phase-3 entry reset of `Req 7` (Isotropic Squared-Chord Distance And Bounded Beta) Invariant 3: every slot with `β^param(γ_i) > 4.0` is set to `γ_p3_init = ln(3.9/28.0) ≈ −1.971228` (`β^param = 4.0`), while slots with `β^param ≤ 4.0` (Phase-2 resurrected slots in `[1.0, 3.4]`, written to `γ = logit((τ − 0.1)/31.9)` with `τ = max(1.0, 0.85·β^eff_{j*})`) keep their current `γ_i`. Consequently at Phase-3 entry normal slots start on the upper-clamp boundary (`β^param = β_max(3, 26_000) = 4.0`) and resurrected slots start in `[1.0, 3.4]`; on the closed active face `1.0 ≤ β^param(γ) ≤ β_max(3, t)` both receive `∂β^eff/∂γ = 31.9·σ'(γ) > 0` (the normal-slot reset value gives `∂β^eff/∂γ = 3.42319749216301... > 0`), relying at equality with `β_max` on PyTorch's clamp boundary subgradient; the upper clamp remains a hard envelope and saturates the gradient to zero only when `β^param` lies strictly above `β_max(3, t)`. Phase 4 MUST unfreeze the gradient channel for every learnable parameter except `c_i` (small learning rate); `c_i` MUST NOT be registered in the AdamW parameter group and MUST be updated exclusively by the driver-channel `CentroidDriver(PROJECTED_SGD).step` (Projected SGD + L2 re-projection, `c_i ← L2Normalize(c_i − η·grad_{c_i})`), followed by explicit `c_i.grad = None`; switch to the continuous reparameterization `β^eff = 1 + 31 · σ(γ')` (with `γ'` reset per expert on entry: reject non-finite `β_{p3,i}` with `ValueError`, clamp finite values to `[1 + ε, 32 − ε]` with `ε = 1e-6`, then `γ'_i = ln((β̃_{p3,i} − 1)/(32 − β̃_{p3,i}))`; see Req 7 (Isotropic Squared-Chord Distance And Bounded Beta) Invariant 3), apply the Phase-4 cosine ramp of `Req 12` (Loss Composition) (`#req-12`) from `0` to `0.001` over the first `r_ramp = 0.20` fraction of the Phase-4 duration and hold `λ(t) = 0.001` thereafter, and MUST reset AdamW momentum only for `gamma` (the `exp_avg`, `exp_avg_sq`, and `step` slots) at the Phase 3 → 4 boundary, leaving every other parameter's AdamW buffers untouched.

**Frozen-name helper scope**: `phase_step_frozen_names(phase)` enumerates only the **routing-chain** freeze set (`c_i`, `gamma`, `proj_W_K`, `proj_W_V`, `proj_b`); it is not a complete model-wide freeze mask. Phase 1's obligation to "train the expert FFNs only" means the training loop freezes all non-expert modules too (attention, embedding/head, `rmsnorm_gain`, biases); those non-routing names are outside the helper's return set and MUST NOT be inferred from it. **Hand-off note**: no training loop, optimizer container, or parameter-registration consumer exists in `src/` (formalize-only, `CLAUDE.md` §7); the γ-only AdamW reset, Phase-4 `c_i` driver-only update, `c_i.grad = None` clearing, and non-routing freeze policy bind the downstream training loop.

**Source:** `wayfinder/tickets/A6b-1.md`, change `fix-openspec-doc-bugs` design.md (Decision 2), change `specify-phase-lifecycle-and-param-groups` design.md (Decisions 1, 2, 5), change `specify-expert-lifecycle-and-precision` design.md (Decisions 1–4), change `fix-phase3-beta-learning-and-phase4-reset` design.md (Decisions 1, 2), change `relocate-lsep-ramp-to-phase4` design.md (Decisions 1, 2)

#### Scenario: Phase boundary timestamps
- **WHEN** training crosses 1 K, 6 K, 26 K, 56 K, or 100 K steps
- **THEN** the system transitions to Phase 1, 2, 3, 4, or END respectively

#### Scenario: Adam momentum reset on Phase 4 entry
- **WHEN** the schedule enters Phase 4
- **THEN** only `gamma`'s AdamW state — `exp_avg`, `exp_avg_sq`, and `step` — is reset before the first Phase 4 step; every other parameter's AdamW buffers are untouched; and `gamma` is reset per expert `i` to `γ'_i = ln((β̃_{p3,i} − 1) / (32 − β̃_{p3,i}))`, where `β̃_{p3,i}` is that slot's Phase-3 exit `β^eff` after rejecting non-finite inputs with `ValueError` and clamping finite values to `[1 + ε, 32 − ε]` with `ε = 1e-6`, so `β^eff` is continuous up to the `ε` floor at `β_{p3,i} = 1.0`

#### Scenario: Phase 4 `c_i` is updated only by the centroid driver
- **WHEN** a Phase 4 training step executes
- **THEN** `c_i` is NOT in the AdamW parameter group (so `optimizer.step()` does not change `c_i` and `optimizer.zero_grad()` does not clear it); `c_i.requires_grad = True` supplies `grad_{c_i}` to `CentroidDriver(PROJECTED_SGD).step(...)`, which performs Projected SGD + L2 re-projection so `‖c_i‖₂ = 1` (impl frame); after the driver step returns, the caller explicitly sets `c_i.grad = None`

#### Scenario: Gradient channel Frozen does not block driver channel
- **WHEN** training is in Phase 1, 2, or 3 with the gradient channel Frozen for the relevant parameter
- **THEN** the driver channel still updates `c_i` via Masked Spherical EMA (Phases 1–3) at the prescribed `α`, while `c_i.requires_grad = False`; `c_i` is NOT registered in the AdamW parameter group

#### Scenario: Phase 2 resurrection hard-writes gamma despite gradient freeze
- **WHEN** Phase 2 has `gamma` in `phase_step_frozen_names(2)` and a resurrection event fires for `(i, j*)`
- **THEN** the safeguard hard write sets `γ_i = γ_{j*} = logit((max(1.0, 0.85 · β^eff_{j*}) − 0.1)/31.9)` on the per-expert `(N_e,)` vector without requiring an autograd path; the gradient-channel freeze remains in force for ordinary backward updates

#### Scenario: Phase 3 entry reset enables the γ gradient

- **WHEN** training enters Phase 3 from Phase 2
- **THEN** a normal slot with `β^param(γ_i) > 4.0` is reset to `γ_p3_init = ln(3.9/28.0) ≈ −1.971228`, giving `β^param = 4.0` and `∂β^eff/∂γ = 31.9·σ'(γ_p3_init) = 3.42319749216301... > 0` at `step = 26_000`; a Phase-2 resurrected slot in `[1.0, 3.4]` retains its `γ_i` and its unsaturated gradient; the upper clamp saturates a slot only once its `β^param` exceeds `phase_beta_max(3, t)` (at equality PyTorch's clamp boundary subgradient passes the gradient)

#### Scenario: Phase 4 lambda ramp begins at zero
- **WHEN** the schedule enters Phase 4 at the default 100K budget
- **THEN** `λ(56_000) == 0.0`, ramps by the `Req 12` (Loss Composition) cosine schedule (`#req-12`) through `λ(60_400) ≈ 5e-4`, reaches `λ(64_800) == 0.001`, and remains `0.001` for `step ∈ [64_800, 100_000]`; the Phase-3 term is identically zero (`λ(t) ≡ 0`)
