# Spec Delta

## MODIFIED Requirements

### Requirement: Spherical Normalized C Extraction

The system MUST extract `C_t^l` using a four-step pipeline that enforces spherical geometry throughout: (1) per-head low-rank projection `z_t^{l,h} = W_{l,h}^K · k_t^{l,h} + W_{l,h}^V · v_t^{l,h} + b_{l,h}`; (2) per-head spherical projection `C_t^{l,h} = z_t^{l,h} / max(||z_t^{l,h}||₂, ε)`; (3) cross-head mean `z̄_t^l = (1/H_kv) · Σ_h C_t^{l,h}`; (4) final spherical projection `C_t^l = z̄_t^l / max(||z̄_t^l||₂, ε)`. The pipeline MUST be Grouped-Query-Attention aware (using `H_kv`). The per-token time complexity MUST be `O(H_kv · d_c · d_k)` and space MUST be `O(d_c)`.

**Key input frame (post-RoPE)**: `k_t^{l,h}` in step (1) is the **post-RoPE** key at position `t` — the tensor actually stored in the standard Llama KV Cache, i.e. `k_t^{post} = R_t · k_t^{pre}` — and `v_t^{l,h}` is the attention value. Training, Prefill, and Decode MUST all pass this same post-RoPE `K` into `extract_C`; the pipeline MUST NOT apply an inverse rotation `R_t^{-1}` and MUST NOT store a separate pre-RoPE `K` copy. Consequently `C_t^l` depends on the position `t` through `R_t`: this positional dependence is an accepted, deliberate trade-off exchanged for the `0 bytes` additional HBM requirement (`Req 17` `#req-17`, `Req 18` `#req-18`) and the `33_168 MACs` per-token extract_C budget (`Req 17` `#req-17`), and MUST NOT be treated as a defect to be removed by caching pre-RoPE keys.


**Arithmetic frame (routing-chain FP32 isolation)**: The complete four-step pipeline MUST execute in float32, including both `spherical_l2_normalize` steps and the projection einsums; no step may run under BF16/FP16 autocast. Stored BF16/FP16 `K`, `V`, `proj_W_K`, `proj_W_V`, or `proj_b` MUST be promoted to float32 before step (1), `C_t^l` MUST be returned in float32, and routing-chain callers MUST disable autocast (e.g. `torch.autocast(enabled=False)`) around this computation. The BF16 `W_proj` figure of `Req 18` (`#req-18`) is an inference/storage footprint only; training uses FP32 master weights and FP32 routing computation. FP16 routing is NOT supported. The pure primitive `extract_C` remains dtype-transparent internally; this frame binds the routing-chain call site/producer. **Hand-off note**: no routing-chain producer exists in `src/` beyond the primitive; callers bind this frame.

#### Scenario: Routing chain executes in the float32 frame
- **WHEN** routing-chain inputs/weights stored in BF16 (or a BF16-stored `W_proj`) are promoted to float32 and `extract_C` runs with autocast disabled
- **THEN** the output `C_t^l` is float32 and at `d_c = 16` its squared-norm residual satisfies the derived float32 per-dtype bound of `decompmoe-skeleton` req-19, `|‖C_t^l‖₂² − 1| ≤ d_c·ε32` (`16 × 1.1920928955078125×10⁻⁷ ≈ 1.907×10⁻⁶`), whereas raw BF16 arithmetic does NOT satisfy the float32 frame


**Source:** `wayfinder/tickets/A3-1.md`, change `specify-router-block-and-grad-accum` design.md (Decision 1), change `specify-expert-lifecycle-and-precision` design.md (Decisions 1–4)

#### Scenario: Output stays on the unit sphere
- **WHEN** the pipeline produces `C_t^l`
- **THEN** `||C_t^l||₂ = 1` (within floating-point tolerance) and `C_t^l ∈ S^{d_c-1}` **provided the degenerate regime is excluded** — i.e. provided the **cross-head mean** `z̄_t^l = (1/H_kv) · Σ_h ẑ^{l,h}` satisfies `‖z̄_t^l‖₂ ≥ ε` with `ε = 1e-6` (`decompmoe-skeleton` req-19); the precondition is normative and MUST be stated on the **mean**, not on the per-head terms, because step (4) divides by `max(‖z̄_t^l‖₂, ε)`
- **AND** conditioning on the per-head norms is **insufficient**: at `H_kv = 8` with four heads projecting to `+e₀` and four to `−e₀` (every `‖z^{l,h}‖₂ = 1.0`) the mean is exactly `0` and the pipeline returns `||C_t^l||₂ = 0.0`, which violates the bound above; that counterexample and its arithmetic are recorded verbatim in `decompmoe-skeleton` req-7

#### Scenario: Complexity budget holds
- **WHEN** `H_kv`, `d_c`, `d_k` are concrete values (e.g. `H_kv=8, d_c=16, d_k=128`)
- **THEN** per-token compute is O(`H_kv · d_c · d_k`) and resident memory for the activation is O(`d_c`)

#### Scenario: post-RoPE K is the single extraction input frame
- **WHEN** `extract_C` is evaluated in training, Prefill, or Decode for a token at position `t`
- **THEN** the `K` argument is the post-RoPE key `k_t^{post} = R_t k_t^{pre}` as stored in the KV Cache, the same tensor in all three modes, with no inverse-rotation `R_t^{-1}` step and no separate pre-RoPE key storage; `C_t^l` is position-dependent through `R_t` by design

### Requirement: Isotropic Squared-Chord Distance And Bounded Beta

The system MUST measure distance between `C_t^l` and `c_i^l` using the isotropic squared-chord distance `d(C, c_i) = 1 − C^T c_i ∈ [0, 2]`. The canonical learnable inverse-temperature parameter is the per-expert vector `gamma ∈ R^{N_e}` (one scalar `γ_i` per expert), with `β_i = inverse_temperature(γ_i)`; the scalar `beta_effective(gamma_p: float, ...)` helper in `Req 24` `#req-24` is a non-differentiable schedule oracle only (see `Req 24`). The system MUST parameterize the inverse-temperature using the **parameterization-space** form `β^param(γ) = β_min + (β_max − β_min) · Sigmoid(γ)` with `β_min = 0.1` and `β_max = 32`. The corresponding logit MUST be `logit = β · (C^T c − 1) ∈ [−2β, 0]`. The system MUST bound `‖∂logit/∂C‖₂` and `‖∂logit/∂c_i‖₂` by ` ≤ β_max = 32`, and `|∂logit/∂γ_i|` by ` ≤ 0.5(β_max − β_min) = 15.95`, as hard numerical-stability guarantees derived from ticket A4-1.

**Operational-domain override (Invariant 3)**: per-phase effective β MUST be:
- **Phase 1**: `β^eff = 1.0` (fixed, regardless of `γ`).
- **Phase 2–3**: `β^eff = Clamp(β^param(γ), 1.0, β_max(t))` where `β_max(t)` is the phase-driven schedule (`1.0 → 4.0` in Phase 2, `4.0 → 16.0` in Phase 3).
- **Phase 4**: `β^eff = 1.0 + 31.0 · Sigmoid(γ')` — continuous reparameterization. On entering Phase 4, `γ` MUST be reset to `γ' = ln((β_{p3} − 1) / (32 − β_{p3}))` so `β^eff` is continuous at the boundary, and AdamW momentum MUST be reset for `γ` (per A6b-1).

`β_min = 0.1` exists to keep `σ'(γ)` non-degenerate in the parameterization space (e.g., `γ_init ≈ −3.5` gives `β_0 ≈ 1.035` with healthy gradient `σ'(−3.5) ≈ 0.02845`, verified at 50-digit mpmath precision `σ'(−3.5) = 0.0284530238797355598396878271273`). The operational-domain floor `1.0` in Phase 4 is independent and exists to prevent routing resonance.

Per-expert scalar weights `w_i` MUST NOT appear in the logit; the mixing weight for top-k routing IS the softmax probability `p_i` (per A4-2 and CLAUDE.md §6). `w_i` MUST NOT appear in any stage, in any formulation, in any reserved form.


**Arithmetic frame (routing-chain FP32 isolation)**: `C_t`, `c_i`, the dot product, `d`, `β`, `γ`/`β^eff`, and `logit` MUST be float32; reduced-precision routing is NOT supported (see `Req 5` `#req-5` and `Req 23` `#req-23`).

**Source:** `wayfinder/tickets/A4-1.md`, `wayfinder/tickets/A4-2.md`, `wayfinder/tickets/A6b-1.md`, change `specify-phase-lifecycle-and-param-groups` design.md (Decision 3), change `specify-expert-lifecycle-and-precision` design.md (Decisions 1–4)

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

### Requirement: Top-K Sparse Mask With Local Softmax Gating

The system MUST route each token through exactly **k = 2** experts using a pure geometric convex combination. With the Pre-Norm mount of `Req 3` (`#req-3`), `h` is the residual stream at the mount point, `m = Norm(h)` is the normed expert input (`Norm` = `ffn_norm` in the replace topology or independent `moe_norm` in the after-Dense-FFN topology), and the forward equation MUST be `x_out = h + Σ_{i ∈ I_k} p_i · Expert_i(m)` where `I_k` is the top-k logit index set and `p_i = softmax(logit_j)_{j ∈ I_k}` is a local softmax restricted to `I_k`, guaranteeing `Σ p_i ≡ 1`. Non-top-k experts MUST be masked with logit `−∞` (a non-finite sentinel, not a large negative finite value) so their probabilities and gradients are exactly zero without a Straight-Through Estimator.

**Empty-expert dispatch**: when an expert `i` has no tokens assigned to it in the current batch (empty shard), the sparse dispatch MUST skip it entirely so that its parameters receive `grad is None`. Dispatching an empty shard (whose backward yields an all-zero gradient tensor) MUST NOT be used, because AdamW's decoupled weight decay is applied whenever `param.grad is not None`, so a zero gradient still moves the untouched expert's weights while `grad is None` leaves the weight bit-identical. **Hand-off note**: no sparse-dispatch `route()` producer exists in `src/` (formalize-only, `CLAUDE.md` §7); this clause binds the downstream implementation.


**Gating arithmetic frame (routing-chain FP32 isolation)**: `topk_mask_with_neg_inf` and `local_softmax` MUST execute in float32; the softmax MUST use the row-max shift and MUST return a finite all-zero row for an all-`-inf` row (the float32 `clamp_min(1e-12)` denominator branch). FP16 gating is NOT supported (underflow of `exp(-64)` and of `clamp_min(1e-12)` can zero out active-set mass or produce `0/0` on an all-`-inf` row). `p_i` is float32. The Python primitives `topk_mask_with_neg_inf`/`local_softmax` remain dtype-transparent; callers MUST promote inputs to float32 (or run outside autocast) before invoking them, so a BF16 output from the primitive is a call-site contract violation, not an alternate supported routing frame. **Hand-off note**: the routing-chain caller binds this frame.

**Source:** `wayfinder/tickets/A4-2.md`, change `specify-router-block-and-grad-accum` design.md (Decision 2, Decision 3), change `specify-expert-lifecycle-and-precision` design.md (Decisions 1–4)

#### Scenario: Native sparse sub-gradient
- **WHEN** back-propagation reaches the masking step
- **THEN** non-top-k experts receive exactly zero gradient; top-k experts receive standard softmax-Jacobian gradients

#### Scenario: Convex combination constraint
- **WHEN** the gate emits `p_i`
- **THEN** `Σ_{i ∈ I_k} p_i = 1.0` and the residual stream add is `h + Σ p_i · Expert_i(m)` with `m = Norm(h)` (`Norm` per `Req 3` `#req-3`)

#### Scenario: Empty expert dispatch is skipped
- **WHEN** an expert `i` has no assigned tokens in the batch during top-k sparse dispatch
- **THEN** `Expert_i` is not invoked for an empty shard and its parameters keep `grad is None`; the router MUST NOT attach an all-zero gradient tensor to it (AdamW decoupled weight decay would drift the weight even with a zero gradient)

#### Scenario: all-masked row yields finite zeros in the float32 frame
- **WHEN** `local_softmax` is called on a float32 row whose entries are all `-inf`
- **THEN** the result is the finite all-zero vector (no NaN/Inf)


### Requirement: Standard SwiGLU FFN Expert

The system MUST implement each expert as a Standard SwiGLU FFN, isomorphic to the Llama baseline FFN: `Expert_i(x) = (SiLU(x W_i^g) ⊙ x W_i^u) W_i^d`. Each expert MUST consume `3 · d_model · d_ffn` parameters and `k · 3 · d_model · d_ffn` active parameters per routed token (Mixtral-style active-parameter accounting; aligned with Req 21 No Shared Expert (Pure Geometric Routing) guarantee (3) — "alignment with Mixtral's active-parameter accounting"). The expert MUST receive zero `C`-derived injection, so that performance differences are attributable solely to the routing chain (A0–A4). The system MUST NOT introduce a custom kernel for the SwiGLU FFN; standard vLLM / Megatron / DeepSpeed SwiGLU kernels MUST be reusable.


**Initialization contract**: `W_g`, `W_u`, and `W_d` MUST each be initialized with independent i.i.d. Gaussian entries of mean `0` and standard deviation `0.02`, i.e. `N(0, 0.02²)`, independently across the three matrices. No depth-dependent residual-variance rescaling (`0.02/√(2L)`) is adopted in the frozen MVP; a future change that adopts depth scaling MUST supersede this clause. `src/decompmoe/experts.py::SwiGLUExpert` implements this distribution.

**Source:** `wayfinder/tickets/A5-1.md`, change `specify-expert-lifecycle-and-precision` design.md (Decisions 1–4)

#### Scenario: No C injection inside experts
- **WHEN** `Expert_i(x)` is computed
- **THEN** the input `x` is the Post-FFN residual stream at the mount point and no `C` or `c_i` derived signal enters the expert

#### Scenario: SwiGLU kernel reuse
- **WHEN** the system is deployed on a supported framework
- **THEN** the SwiGLU FFN runs through that framework's fused SwiGLU kernel with no custom CUDA / / retargeting replacement

#### Scenario: Initialization standard deviation is 0.02
- **WHEN** `SwiGLUExpert(MVPConfig())` is constructed after `torch.manual_seed(0)`
- **THEN** each of `W_g`, `W_u`, `W_d` has sample mean within `2×10⁻⁴` of `0.0` and sample standard deviation `pytest.approx(0.02, abs=2×10⁻⁴)`


### Requirement: Loss Composition

The system MUST train with `L_total = L_CE + α · L_lb + λ(t) · L_sep`, where `α = 0.01` is the Switch-style fixed weight on `L_lb`, and `λ(t)` follows a staged schedule: `0` in Phases 1–2, a cosine ramp from `0` to `0.001` during Phase 3 (`λ(step) = 0.5 · (1 − cos(π · (step − 26_000) / 30_000)) · 0.001` for `step ∈ [26_000, 56_000)`), and `0.001` fixed in Phase 4.

**L_lb closed form**: `L_lb = N_e · Σ_i f_i.detach() · P_i`, where `f_i ∈ [0, 1]` is the per-expert hard routing fraction (averaged over the batch), `f_i.detach()` blocks gradient flow through `f_i`, and `P_i = (1/T) · Σ_t p_i(C_t)` is the per-expert differentiable soft routing probability averaged over the T tokens. The gradient path MUST run through `P_i` only (back into `logit → (C, c_i, β)`); `f_i` is treated as a non-differentiable importance weight.

**L_sep closed form (canonical Frobenius form)**: `L_sep = (‖C^T C‖_F² − N_e) / (N_e · (N_e − 1))`. The diagonal of `C^T C` contributes `N_e · 1` to the squared Frobenius norm (subtracted out), and each off-diagonal pair `(c_i, c_j)` with `i ≠ j` is counted twice (once as `(i, j)`, once as `(j, i)`). The equivalent `Σ_{i<j}` form MUST be `L_sep = (2/(N_e(N_e − 1))) · Σ_{i<j} (c_i^T c_j)²`; the `Σ_{i<j}` form with factor `1/(N_e(N_e − 1))` (half the canonical) is INCORRECT and MUST NOT appear.

The system MUST keep the notation distinction between per-token `C_t^l` and per-expert `C` matrix unambiguous.

**Multi-layer aggregation (mean over layers)**: For `L` layers the per-layer auxiliary losses are `L_lb^l` and `L_sep^l` (using that layer's `C_t^l` and `c_i^l`); the system MUST aggregate them across layers by the arithmetic mean, `L_lb = (1/L) · Σ_{l=1}^{L} L_lb^l` and `L_sep = (1/L) · Σ_{l=1}^{L} L_sep^l`. Summing across layers is FORBIDDEN: at `L = 4` the sum multiplies the effective `α` / `λ(t)` auxiliary weight by 4× relative to the mean. `L_CE` is the per-token logit-level term and is not layer-aggregated by this clause. **Hand-off note**: `L_total` in `src/` accepts a single-layer `c_centroids`; multi-layer aggregation is deferred to the downstream training loop (formalize-only, `CLAUDE.md` §7).

**Gradient accumulation (global-batch statistics)**: Under gradient accumulation over `G` micro-batches forming one optimizer step, let `T_b` be the token count of micro-batch `b` and `w_b = T_b / Σ_{b'} T_{b'}` (equal-length micro-batches give `w_b = 1/G`). `f_i` and `P_i` MUST be the global-batch weighted means `f̄_i = Σ_{b=1}^{G} w_b f_i^b` and `P̄_i = Σ_{b=1}^{G} w_b P_i^b`, and `L_lb = N_e · Σ_i f̄_i.detach() · P̄_i` is formed once on those accumulated statistics. Averaging per-micro-batch `L_lb` values independently is FORBIDDEN; the two forms differ by `Σ_b w_b N_e Σ_i f_i^b P_i^b − N_e Σ_i f̄_i P̄_i = N_e Σ_i Cov^w_b(f_i, P_i)`, where `Cov^w_b(f_i, P_i) = Σ_b w_b (f_i^b − f̄_i)(P_i^b − P̄_i)` is the `w_b`-weighted population covariance across the `G` micro-batches — the per-micro-batch form carries this covariance bias, while the global-batch form evaluates the exact product of means. Closing the gradient of the global `f̄_i P̄_i` term uses the router-entry detached `(K, V)` boundary of `Req 6` (`#req-6`): the micro-batch loop accumulates task-loss gradients (equal-length micro-batches: `L_task / G` per micro-batch; unequal lengths: token-weighted by `G · w_b`) and the routing statistics, and no `G` copies of the backbone activation graph need to be retained. **Hand-off note**: no accumulation loop exists in `src/` (formalize-only, `CLAUDE.md` §7); this clause binds the downstream training loop.


**Arithmetic frame (routing-chain FP32 isolation)**: `L_CE`, `L_lb`, `L_sep`, their reductions/means, `f_i`/`P_i` statistics, and the `L_task` EMA MUST be computed in float32 (float64 is allowed only for explicitly declared accumulations; BF16/FP16 reduction is FORBIDDEN); callers MUST pass float32 tensors/statistics, under which `L_total` returns float32 loss parts. The Python primitives remain dtype-transparent; BF16/FP16 outputs from them are call-site contract violations, not supported routing frames. **Hand-off note**: multi-layer/accumulation producers remain downstream; this frame binds them.

**Source:** `wayfinder/tickets/A6a-1.md`, change `specify-router-block-and-grad-accum` design.md (Decision 4, Decision 5), change `specify-expert-lifecycle-and-precision` design.md (Decisions 1–4)

#### Scenario: Phase-driven lambda schedule
- **WHEN** training progresses through the schedule
- **THEN** `λ(t)` equals the staged values (0 / cosine ramp / 0.001 fixed) and the separation term is never non-zero in Phases 1–2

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

### Requirement: Numerical Safeguards

The system MUST execute the standard training step as `Backward → clip_grad_norm_(1.0) → optimizer.step() → CentroidDriver.step()`, whose final stage is `CentroidDriver(PROJECTED_SGD).step` in Phase 4 (Projected SGD + L2 re-projection, a first-order Riemannian SGD equivalent on the spherical constraint). `c_i` MUST NOT be registered in the AdamW parameter group in any phase; after the Phase-4 driver step returns, the caller MUST explicitly set `c_i.grad = None` (because `optimizer.zero_grad()` clears only registered parameters and does not cover `c_i`). The system MUST implement all five safeguards: (1) Global Gradient Clipping at threshold `1.0` covering all learnable parameters — the clipped parameter set MUST include `c_i` in Phase 4 (`c_i.requires_grad = True`) even though `c_i` is excluded from the AdamW parameter group, so callers MUST pass both the optimizer's parameters and `c_i` to `clip_global_grad_norm_`; (2) NaN Detection & Escalation with `1 skip → 3 consecutive NaN trigger LR ÷ 10 → 10 consecutive NaN halt training`; (3) Dead Expert Splitting Resurrection triggered when `f_i^avg < 1 / (2 · N_e)` for 200 consecutive steps (donor `j* = argmax f_j^avg`, active in **Phase 2 only**, rate-limited to once per 1000 steps). A resurrection event MUST execute in a single event before the next forward/optimizer step and MUST include: (a) centroid clone-and-perturb `c_i ← L2Normalize(c_{j*} + ε_c)` with `ε_c ~ N(0, 0.05² I)`; (b) expert-weight synchronization for every `W ∈ {W_g, W_u, W_d}`: `W_i ← W_{j*} + ξ_W`, where `ξ_W` has i.i.d. entries `N(0, (10⁻⁴)² I)` (std `10⁻⁴`, variance `10⁻⁸`) with the same rule and scale for all three matrices and donor weights read before mutation; (c) operational β writeback: with donor operational `β^eff_{j*}` read before writes, set `τ := max(1.0, 0.85 · β^eff_{j*})` and assign `τ` to **both** slots `i` and `j*`; in the Phase 2–3 Clamp frame (upper bound `β_max(phase, step)`) write `γ_i = γ_{j*} = logit((τ − 0.1)/31.9)` on the per-expert vector `gamma ∈ R^{N_e}` (Phase-4 resurrection is not active in this change; if enabled later, the Phase-4 inverse is `γ' = logit((τ − 1)/31)` with its `τ = 1` boundary defined by that change); (d) AdamW state handling: clear the entire optimizer state (`exp_avg`, `exp_avg_sq`, `step`) for expert `i`'s three weight tensors without copying donor state, and, if a `gamma` optimizer state exists, zero only the `exp_avg` and `exp_avg_sq` slices at `[i]` and `[j*]` (no-op in Phase 2 when `gamma` is frozen / has no state); all other parameters' state is untouched. `phase_step_frozen_names(2)` including `gamma` freezes the **gradient channel** only and MUST NOT block this safeguard hard write. The canonical `resurrect_expert` signature and return shape stay unchanged; in Phase 2 the caller passes the operational `β^eff` vector as `β_per_expert`, receives pre-floor `0.85·β^eff_{j*}` in both slots, and performs weight/gamma/AdamW hand-off in the same event. **Hand-off note**: no `ExpertPool` or optimizer-state container exists in `src/` (formalize-only, `CLAUDE.md` §7); weight synchronization, inverse-γ writeback, and optimizer-state clearing bind the downstream training loop. At MVP scale `N_e = 16`, `1/(2 · N_e) = 1/32`; the rule is `f_threshold = 1/(2 · N_e)` parameterized by `N_e`, not a hardcoded `1/128` from a prior `N_e = 64` design; (4) β Saturation Guard with warning at `β_i > 30.4` (95% of `β_max`) and global `LR ÷ 2` when more than 50% of experts have `β_i > 28.8` (90% of `β_max`); (5) Loss Spike Defense in Phase 3+ with `L_task > 2.5 · EMA(L_task)` triggering `LR × 0.8`.

**Accumulation boundary (STEP_ORDER scope)**: The standard step order `Backward → clip_grad_norm_(1.0) → optimizer.step() → CentroidDriver.step()` describes **one optimizer step**. Under gradient accumulation over `G` micro-batches, the `backward` phase spans the `G` micro-batch backward passes — accumulating `L_task / G` gradients and the routing statistics per `Req 12` (`#req-12`) — while `clip_grad_norm_(1.0)`, `optimizer.step()`, `CentroidDriver.step()` (driver-channel Masked Spherical EMA in Phases 1–3; Projected SGD + L2 re-projection in Phase 4, followed by `c_i.grad = None`) and the `L_task` EMA update MUST each execute exactly once per optimizer step, never per micro-batch. Per-micro-batch EMA updates are forbidden: at `G = 32` they turn the Phase 3 inertia `0.99` into `0.99^{32} ≈ 0.72498` per optimizer step, collapsing the High-Inertia Annealing stage. **Hand-off note**: no accumulation loop or optimizer-step runner exists in `src/` (formalize-only, `CLAUDE.md` §7); this clause binds the downstream training loop. The Phase-4 `c_i` exclusion from AdamW, the `c_i.grad = None` clearing, and the inclusion of `c_i` in the global clipping set likewise bind the downstream training loop.


**Mixed-precision / dtype policy (routing-chain FP32 isolation, BF16-only AMP)**: experts and attention matrices MAY run under BF16 autocast; the routing chain — `extract_C` (including both `spherical_l2_normalize` steps), distance/`logit`, `topk_mask_with_neg_inf`/`local_softmax`, `CentroidDriver`, `L_CE`/`L_lb`/`L_sep` reductions, `c_i`, `gamma`, and `β^eff` — MUST execute in float32, with any BF16/FP16 stored inputs or `W_proj` promoted to float32 before computation and autocast disabled (e.g. `torch.autocast(enabled=False)`). Only BF16 AMP is supported; `GradScaler` MUST NOT be used, and the NaN ladder's skip step performs `zero_grad` only. FP16 routing is NOT supported (underflow of `exp(-64)` and `clamp_min(1e-12)` breaks local-softmax probabilities and all-`−inf` rows). `CentroidDriver.step`, `L_total` and the gating primitives remain dtype-transparent; routing-chain callers MUST promote their inputs to float32 before invoking them. **Hand-off note**: the routing-chain producer/autocast context binds the downstream implementation.

**Source:** `wayfinder/tickets/A6a-2.md` (historical, threshold `1/128`), change `fix-openspec-doc-bugs` design.md (Decision 7 — threshold superseded by `1/(2·N_e)`); change `2026-09-29-fix-b10-b11-b12-test-guard-fidelity` design.md (Decision 4 — rate-limit window edge pinned as exclusive (`Δ = R` not deferred) and the per-window-quota reading corrected to the implemented per-call deferral gate), change `specify-router-block-and-grad-accum` design.md (Decision 4), change `specify-phase-lifecycle-and-param-groups` design.md (Decision 2), change `specify-expert-lifecycle-and-precision` design.md (Decisions 1–4)

#### Scenario: Standard step ordering
- **WHEN** a training step completes
- **THEN** the order is `Backward → clip(1.0) → optimizer.step() → CentroidDriver.step()`; in Phase 4 the last call is `CentroidDriver(PROJECTED_SGD).step(...)` which performs Projected SGD and L2 re-projection, `c_i` lies on the unit sphere after the step, and `c_i.grad` is explicitly set to `None` afterwards; `c_i` is NOT in the AdamW parameter group

#### Scenario: NaN escalation ladder
- **WHEN** consecutive NaN step counts are 1, 3, and 10 respectively
- **THEN** the responses are: `skip` + `zero_grad` (the BF16-only AMP policy uses no `GradScaler`, so there is no scaler decay); `LR ÷ 10`; `halt` and alert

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

The system MUST partition training into five phases with the fixed duration ratios `1% / 5% / 20% / 30% / 44%` (i.e., 1 K / 5 K / 20 K / 30 K / 44 K steps under a 100 K total). The phase boundary timestamps MUST be `1 K / 6 K / 26 K / 56 K / 100 K`. Phase 0 MUST be Spherical K-Means seeding (driver Active, gradient Frozen). Phase 1 MUST freeze the gradient channel for `(c_i, gamma, proj_W_K, proj_W_V, proj_b)` and train the expert FFNs only, with `L_lb` logged (the `α · L_lb` term stays in `L_total` per `Req 12` `#req-12`; its gradient path runs only through `P_i` into `(c_i, gamma, proj_W_K, proj_W_V, proj_b)` — exactly the set frozen in this phase — so no trainable parameter receives an `L_lb` gradient); the driver channel remains Active and executes Masked Spherical EMA at `α = 0.90`. Phase 1 β MUST be 1.0 (fixed). Phase 2 MUST freeze the gradient channel for `(c_i, gamma)` (unfreezing `proj_W_K`, `proj_W_V`, `proj_b`), train the router via driver-channel Masked Spherical EMA at `α = 0.95`, with operational `β` ramping `1.0 → 4.0` and Dead Expert Resurrection active (Phase-2 only; it MUST NOT fire in Phases 0, 1, 3, or 4; its safeguard hard write to `gamma_i`/`gamma_{j*}` per `Req 13` `#req-13` is not blocked by the Phase-2 gradient-channel freeze of `gamma`). Phase 3 MUST continue router training via driver-channel Masked Spherical EMA at `α = 0.99`, with operational `β` ramping `4.0 → 16.0`, `λ(t)` cosine-ramping `0 → 0.001`, and Loss Spike Defense plus β Saturation Guard active; the gradient channel remains Frozen for `(c_i)` (only `gamma` leaves the frozen set — parameter-group membership). For a slot not hard-written by Phase-2 resurrection, per `Req 24` `#req-24` the Phase-2/3 upper clamp saturates, so `∂β^eff/∂γ ≡ 0` through Phase 3; exception: a slot hard-written by a Phase-2 resurrection to `γ = logit((τ − 0.1)/31.9)` with `τ = max(1.0, 0.85·β^eff_{j*}) ≤ max(1.0, 0.85·β_max(2, step)) < β_max(3, step)` has at Phase-3 entry an unsaturated interior `β^param(γ) = τ > 1.0`, so at Phase-3 entry its `β^eff = τ` (does not follow the `4.0 → 16.0` ramp) and, for `1.0 < β^param(γ) < β_max(3, step)`, `∂β^eff/∂γ = 31.9·σ'(γ) > 0`; the Phase-3 `gamma` AdamW update may subsequently train these slots (weight decay can push `β^param` back to the saturated region where the gradient is 0). Phase 4 MUST unfreeze the gradient channel for every learnable parameter except `c_i` (small learning rate); `c_i` MUST NOT be registered in the AdamW parameter group and MUST be updated exclusively by the driver-channel `CentroidDriver(PROJECTED_SGD).step` (Projected SGD + L2 re-projection, `c_i ← L2Normalize(c_i − η·grad_{c_i})`), followed by explicit `c_i.grad = None`; switch to the continuous reparameterization `β^eff = 1 + 31 · σ(γ')` (with `γ'` reset on entry for continuity, see Req 7 (Isotropic Squared-Chord Distance And Bounded Beta) Invariant 3), fix `λ = 0.001`, and MUST reset AdamW momentum only for `gamma` (the `exp_avg`, `exp_avg_sq`, and `step` slots) at the Phase 3 → 4 boundary, leaving every other parameter's AdamW buffers untouched.

**Frozen-name helper scope**: `phase_step_frozen_names(phase)` enumerates only the **routing-chain** freeze set (`c_i`, `gamma`, `proj_W_K`, `proj_W_V`, `proj_b`); it is not a complete model-wide freeze mask. Phase 1's obligation to "train the expert FFNs only" means the training loop freezes all non-expert modules too (attention, embedding/head, `rmsnorm_gain`, biases); those non-routing names are outside the helper's return set and MUST NOT be inferred from it. **Hand-off note**: no training loop, optimizer container, or parameter-registration consumer exists in `src/` (formalize-only, `CLAUDE.md` §7); the γ-only AdamW reset, Phase-4 `c_i` driver-only update, `c_i.grad = None` clearing, and non-routing freeze policy bind the downstream training loop.

**Source:** `wayfinder/tickets/A6b-1.md`, change `fix-openspec-doc-bugs` design.md (Decision 2), change `specify-phase-lifecycle-and-param-groups` design.md (Decisions 1, 2, 5), change `specify-expert-lifecycle-and-precision` design.md (Decisions 1–4)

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

#### Scenario: Phase 2 resurrection hard-writes gamma despite gradient freeze
- **WHEN** Phase 2 has `gamma` in `phase_step_frozen_names(2)` and a resurrection event fires for `(i, j*)`
- **THEN** the safeguard hard write sets `γ_i = γ_{j*} = logit((max(1.0, 0.85 · β^eff_{j*}) − 0.1)/31.9)` on the per-expert `(N_e,)` vector without requiring an autograd path; the gradient-channel freeze remains in force for ordinary backward updates


### Requirement: Hardware And Kernel Friendliness

The system MUST keep `W_proj = {W^K, W^V, b}` (`H_kv·(2·d_k·d_c) + H_kv·d_c = 8·4096 + 8·16 = 32_896` parameters → `65_792 B = 64.25 KiB` in BF16, i.e. ≈ 64 KiB with 1 KiB = 1024 B) 100% resident in L2 cache and the per-head K/V workspace (`H_kv·d_k = 8·128 = 1024` elements × 4 B fp32 = `4_096 B = 4.00 KiB`) together with `z`, `ẑ`, `z̄` (per-head, hence `H_kv·d_c·4 = 512 B` each at MVP) and `C` (post-mean, hence `d_c·4 = 64 B`), i.e. `3·512 + 64 = 1_600 B` for the four listed tensors, 100% resident in SRAM / registers, with zero additional HBM traffic attributable to the geometric routing chain. **Correction to the prior wording**: the four listed tensors `z`, `ẑ`, `z̄`, `C` sum to exactly `1_600 B` at MVP and therefore do NOT account for the 4 KB figure — only the per-head K/V workspace `H_kv·d_k·4 B = 4_096 B` is exactly 4 KB. `H_kv`, `d_k` and `d_c` MUST be pinned by tests, because a silent drift in any of them invalidates both residency figures without turning any existing test red. The system MUST be compatible — without custom kernels — with FlashDecoding, PagedAttention, vLLM, TGI, SGLang, TensorRT-LLM, Megatron-LM, and DeepSpeed-MoE. `torch.compile` is an optional optimization path (Inductor can auto-fuse the four native ops) but MUST NOT be required for MVP correctness.


**Storage vs training compute frame (A4-03)**: the BF16 `65_792 B = 64.25 KiB` figure for `W_proj` is the **inference/storage** footprint, not the training compute dtype. In training, optimizer master weights for `W_proj` MUST be FP32 and every routing-chain use MUST be promoted to FP32 per `Req 5` `#req-5`; in inference, BF16-stored `W_proj` MUST likewise be promoted to FP32 before routing-chain computation. The workspace figures already stated in fp32 (`4 B` per element) are unchanged.

**Source:** `wayfinder/tickets/A7-3.md`, change `2026-10-02-audit-a2-errata-and-spec-math-fixes` design.md (D4 errata table row E12 — residency figures given as closed forms (`65_792 B` / `4_096 B`) with an explicit `H_kv`·`d_k`·`d_c` drift guard), change `specify-expert-lifecycle-and-precision` design.md (Decisions 1–4)

#### Scenario: No custom kernel required
- **WHEN** the system runs under any supported framework
- **THEN** it operates correctly using the framework's standard fused SwiGLU kernel and standard attention kernels with no project-specific CUDA or retargeting replacement

#### Scenario: Zero HBM delta
- **WHEN** HBM traffic is profiled for the geometric routing chain
- **THEN** the additional HBM bytes per token attributable to the chain equal zero (all intermediate state is on-chip)

### Requirement: No Shared Expert (Pure Geometric Routing)

The system MUST NOT include a shared expert. The forward equation MUST remain exactly `x_out = h + Σ_{i ∈ I_k} p_i · Expert_i(m)` with the Pre-Norm mount `m = Norm(h)` (`Norm` per `Req 3` `#req-3`; `Req 8` `#req-8`). The system MUST preserve three mathematical guarantees: (1) no variance drift `Var[Δx | x] ≤ σ_e²`; (2) no slot encroachment between experts; (3) alignment with Mixtral's active-parameter accounting. The guarantees depend on the dual premise that experts are independently initialized and the training run is long enough for them to differentiate; the cross-covariance being approximately zero is a derived property, not an enforced one.


**Initialization variance contract (`σ_e²`)**: `σ_e²` denotes the per-expert conditional output variance at canonical initialization, `σ_e² := max_{m ∈ M_pre} Var_{W_i}[Expert_i(m) | m]`, where `M_pre` is the canonical Pre-Norm input frame of `Req 3` `#req-3` (`Norm` gain 1, RMS 1) and `W_i = {W_g, W_u, W_d}` are independent `N(0, 0.02²)` draws per `Req 9` `#req-9`. `σ_e²` is a derived quantity of initialization and input frame, not an independent tunable constant. Under the cross-covariance ≈ 0 premise, the residual increment satisfies `Var[Δx | x] = Σ_i p_i² σ_e² + cross-covariance ≤ σ_e²` because `p_i ≥ 0` and `Σ p_i = 1` imply `Σ p_i² ≤ 1`.

**Source:** `wayfinder/tickets/A5-2.md`, change `specify-router-block-and-grad-accum` design.md (Decision 2), change `specify-expert-lifecycle-and-precision` design.md (Decisions 1–4)

#### Scenario: Forward formula strictness
- **WHEN** the routing layer is reviewed
- **THEN** the only summand over experts is `Σ_{i ∈ I_k} p_i · Expert_i(m)`;` no separate shared branch exists

### Requirement: Resurrection Perturbation Per-Expert Contract

The Dead Expert Splitting Resurrection pathway (Req 13 (Numerical Safeguards)) MUST perturb the **single cloned expert** (centroid and/or expert weights) — not the per-expert routing frequency vector `f_per_expert`. The perturbation API `resurrection_perturb_distribution(f_per_expert, target_idx, eps_std=0.05, *, dim: int | None = None)` MUST accept `f_per_expert` as the leading positional argument with **shape `(..., N_e)`** — the trailing axis MUST equal `N_e` and leading dims are arbitrary (canonical call sites pass `(N_e,)`, `(T, N_e)`, or `(B, N, N_e)` matching the per-expert routing-frequency convention used by `decompmoe.loss` and `decompmoe.metrics`). Layer 1 shape enforcement (primitive-side, at this primitive): `f_per_expert.ndim ≥ 1` so the primitive cannot silently receive a 0-D scalar. Layer 2 wrapper-side enforcement (trailing-axis = `cfg.N_e` pair-check, enforced at the canonical call site `resurrect_expert`) is described in Req 32 (Resurrection Perturbation Per-Expert Contract — Single-Event Wrapper). `target_idx` is a positional integer naming the expert slot the perturbation is attributed to, and the primitive MUST NOT consume it (it does not select which expert to perturb — the caller's `target_idx` value carries no behavioural meaning); the canonical wrapper in req-32 passes the **donor** `j_star`, because the perturbed quantity is the donor's centroid per req-13's "clones `j*`", while `i` remains the dead expert whose slot is being repaired. `eps_std=0.05` is a positional-or-keyword Gaussian perturbation scale, and `dim` is a **keyword-only** parameter sourcing the per-expert dimensionality (centroid `d_c` or expert-weight `d_model · d_ffn`). `dim=None` MUST raise `TypeError` (explicit `dim` is required so the return-shape contract is enforced at the call site). The returned tensor MUST have leading dimension `dim` — corresponding to a single expert slot — NOT the `(N_e,)` shape of `f_per_expert`. The β double-write semantic (`β_i ← 0.85 · β_{j*}` and `β_{j*} ← 0.85 · β_{j*}`) is defined in Req 13 (Numerical Safeguards); this primitive does not mutate `β_per_expert` — that mutation is the wrapper's responsibility. (References Req 13 (Numerical Safeguards).)


**Weight-perturbation scale is distinct from centroid scale**: the centroid perturbation path uses `eps_std = 0.05` (`ε_c ~ N(0, 0.05² I)`); the expert-weight clone synchronization of `Req 13` `#req-13` / `Req 32` `#req-32` uses the separate Gaussian standard deviation `10⁻⁴` (variance `10⁻⁸`) and MUST NOT reuse the centroid `0.05` scale. If `dim` names expert-weight dimensionality (`d_model · d_ffn`), the caller passes the required `eps_std` scale explicitly; this primitive's default remains `0.05` for centroid calls.

**Source:** `wayfinder/tickets/A6a-2.md` (initial A6a-2 design intent); change `fix-math-consistency-audit-2026-08` design.md (Decision 4 — per-expert perturbation contract); signature mirrors the `resurrection_perturb_distribution` function in `src/decompmoe/safeguards.py` at commit `263ac19 feat(safeguards): per-expert resurrection perturb shape + same-event beta decay` (Layer 1 primitive-side `ndim ≥ 1` guard inside that function), change `specify-expert-lifecycle-and-precision` design.md (Decisions 1–4)

#### Scenario: perturbation output shape matches a single expert slot
- **WHEN** `resurrection_perturb_distribution(f_per_expert, target_idx=3, eps_std=0.05, dim=16)` is called (explicit `dim` required; `dim=None` raises `TypeError`)
- **THEN** the returned tensor has shape `(d_c,)` or `(d_model · d_ffn,)` (single expert), NOT `(N_e,)` (whole routing distribution)

### Requirement: Resurrection Perturbation Per-Expert Contract — Single-Event Wrapper

The Dead Expert Splitting Resurrection pathway (Req 13 (Numerical Safeguards)) MUST perturb the **single cloned expert** (centroid and/or expert weights) — not the per-expert routing frequency vector `f_per_expert`. The perturbation API `resurrection_perturb_distribution(f_per_expert, target_idx, eps_std=0.05, *, dim: int | None = None)` MUST accept `f_per_expert` as the leading positional argument with **shape `(..., N_e)`** — the trailing axis MUST equal `N_e` and leading dims are arbitrary (canonical call sites pass `(N_e,)`, `(T, N_e)`, or `(B, N, N_e)`). Layer 2 shape enforcement (wrapper-side, at this wrapper): `f_per_expert.shape[-1] == cfg.N_e` pair-check. The vacuous self-check `f_per_expert.shape[-1] == β_per_expert.shape[0]` (which is identically true given `f_per_expert = β_per_expert.detach()` inside this wrapper, where `shape[-1] == shape[0]`) was an earlier draft and was corrected by commit `0b2202e` to anchor on the spec-defined `cfg.N_e`. Layer 1 primitive-side enforcement (`ndim ≥ 1`) is described in Req 28 (Resurrection Perturbation Per-Expert Contract). `target_idx` is a positional integer, `eps_std=0.05` is a positional-or-keyword perturbation scale, and `dim` is a **keyword-only** parameter sourcing the per-expert dimensionality. `dim=None` MUST raise `TypeError`. The returned tensor MUST have leading dimension `dim` — corresponding to a single expert slot — NOT the `(N_e,)` shape of `f_per_expert`. The β double-write semantic (`β_i ← 0.85 · β_{j*}` and `β_{j*} ← 0.85 · β_{j*}`) is defined in Req 13 (Numerical Safeguards); this wrapper additionally guarantees same-call-stack execution (see wrapper contract paragraph below). (References Req 13 (Numerical Safeguards).)

**The canonical single-event API is `resurrect_expert(i, j_star, β_per_expert, c_centroids, cfg) -> tuple[Tensor, Tensor]`** which returns `(c_perturbed, β_per_expert_new)` and guarantees that the centroid perturbation and the β double-write happen in the **same Python call stack** — no `yield` / `await` / background-task scheduling between the two operations. Callers MUST use `resurrect_expert` for the resurrection pathway; the two primitives `resurrection_perturb_distribution` and `apply_resurrection_beta_decay` remain available for low-level composition but their separate invocation does NOT satisfy the "same resurrection event" contract above. The wrapper signature takes `cfg: MVPConfig` so the per-expert dimensionality `cfg.d_c` is sourced from the canonical config rather than re-derived from `β_per_expert.shape` (which would conflate centroid dimension with the `N_e` routing dimension — the very bug the per-expert contract exists to prevent). It additionally takes `c_centroids: Tensor` of shape `(N_e, d_c)` as a **required per-call argument**, because Req 28 (Resurrection Perturbation Per-Expert Contract)'s "perturb the single cloned expert" is unsatisfiable without it: neither `MVPConfig` nor `β_per_expert` carries a centroid, and a per-call parameter is the correct home for it because the donor differs on every resurrection event, whereas `MVPConfig` is a frozen configuration singleton. **The clone source is row `j_star` (the donor), not row `i`** — `i` is the dead expert whose own centroid is exactly the degenerate quantity the resurrection exists to replace, and this matches the β double-write, which likewise reads its pre-write value from `β_per_expert[j_star]`. A wrapper that cloned row `i` would be a no-op dressed as a resurrection.


**Weight / gamma / AdamW hand-off (A4-01)**: the canonical API signature `resurrect_expert(i, j_star, β_per_expert, c_centroids, cfg) -> (c_perturbed, β_per_expert_new)` MUST remain unchanged (no weight or optimizer arguments, no new return values). In a Phase-2 resurrection event the caller MUST pass the current per-expert operational `β^eff` vector as `β_per_expert`, so the wrapper's returned `β_per_expert_new` holds the pre-floor target `0.85·β^eff_{j*}` in both slots `i` and `j*`. The downstream training loop MUST, in the same resurrection event before the next forward/optimizer step: (i) synchronize `ExpertPool.experts[i]`'s `W_g/W_u/W_d` with `W_i ← W_{j*} + ξ_W`, `ξ_W ~ N(0, (10⁻⁴)² I)` per `Req 13` `#req-13`; (ii) apply `τ := max(1.0, β_per_expert_new[j*])` to both slots and write `γ_i = γ_{j*} = logit((τ − 0.1)/31.9)` on the per-expert `(N_e,)` `gamma` vector (Phase-2 Clamp frame with upper bound `β_max(2, step)`); (iii) clear optimizer state per `Req 13`. `phase_step_frozen_names(2)` including `gamma` blocks only gradient-channel updates, not these hard writes. Weight sync/gamma/AdamW have no producer in `src/` (no `ExpertPool` or optimizer container); this hand-off binds the downstream training loop (`CLAUDE.md` §7).

**Source:** `wayfinder/tickets/A6a-2.md` (initial A6a-2 design intent); change `fix-math-consistency-audit-2026-08` design.md (Decision 4 — per-expert perturbation contract); signature mirrors the `resurrect_expert` function in `src/decompmoe/safeguards.py` at commit `263ac19 feat(safeguards): per-expert resurrection perturb shape + same-event beta decay` (Layer 2 wrapper-side anchor `cfg.N_e` per commit `0b2202e fix(safeguards): replace vacuous β-length self-check with cfg.N_e meaningful guard` at the `cfg.N_e` guard inside `resurrect_expert`), change `specify-expert-lifecycle-and-precision` design.md (Decisions 1–4)

#### Scenario: perturbation accepts 1-D (N_e,) f_per_expert
- **WHEN** `resurrection_perturb_distribution(f_per_expert, target_idx=3, eps_std=0.05, dim=16)` is called with `f_per_expert.shape == (N_e,)` (e.g. `(16,)` at MVP)
- **THEN** the returned tensor has shape `(d_c,)` or `(d_model · d_ffn,)` (single expert), NOT `(N_e,)` (whole routing distribution)

#### Scenario: perturbation accepts batched (B, N, N_e) f_per_expert
- **WHEN** `resurrection_perturb_distribution(f_per_expert, target_idx=3, eps_std=0.05, dim=16)` is called with `f_per_expert.shape == (B, N, N_e)` (e.g. `(4, 3, 16)` at MVP — matches the `L_lb` hot-path shape per `loss.py::LossComposition`)
- **THEN** the returned tensor has shape `(d_c,)` or `(d_model · d_ffn,)` (single expert), NOT `(N_e,)` (whole routing distribution)

#### Scenario: perturbation accepts history-stacked (T, ..., N_e) f_per_expert
- **WHEN** `resurrection_perturb_distribution(f_per_expert, target_idx=3, eps_std=0.05, dim=16)` is called with `f_per_expert.shape == (T, ..., N_e)` (e.g. `(100, N_e)` history stacked by `metrics.UR` per `src/decompmoe/metrics.py::UR`)
- **THEN** the returned tensor has shape `(d_c,)` or `(d_model · d_ffn,)` (single expert), NOT `(N_e,)` (whole routing distribution)

#### Scenario: perturbation rejects 0-D scalar f_per_expert
- **WHEN** `resurrection_perturb_distribution(f_per_expert=(), target_idx=3, dim=16)` is called with `f_per_expert.ndim == 0`
- **THEN** the primitive raises `ValueError` (Layer 1 guard: ndim ≥ 1)

#### Scenario: wrapper pair-checks f_per_expert trailing axis vs cfg.N_e
- **WHEN** `resurrect_expert(i=3, j_star=0, β_per_expert, c_centroids, cfg)` is called with `β_per_expert.detach()` (the wrapper's internal `f_per_expert = β_per_expert.detach()`) whose trailing axis length `!= cfg.N_e` (the canonical N_e sourced from `cfg.MVPConfig`, **NOT** `β_per_expert.shape[0]` — the latter would be a vacuous self-check given `f_per_expert = β_per_expert.detach()`, where `shape[-1] == shape[0]` identically)
- **THEN** the wrapper raises `ValueError` (Layer 2 guard: trailing-axis = N_e pair-check, anchored on `cfg.N_e`)

#### Scenario: same-event beta decay
- **WHEN** `resurrect_expert(i, j_star, β_per_expert, c_centroids, cfg)` is called with any valid `MVPConfig cfg` and a `c_centroids` of shape `(N_e, d_c)` with unit-norm rows, valid expert indices `i` and `j_star` (`0 ≤ i, j_star < N_e`, `i ≠ j_star`), and a valid `β_per_expert ∈ R^{N_e}` (positive finite values)
- **THEN** the returned `c_perturbed` is `L2Normalize(c_centroids[j_star] + ε)` where `ε` is the output of `resurrection_perturb_distribution(β_per_expert.detach(), j_star, eps_std=0.05, dim=cfg.d_c)`, and the returned `β_per_expert_new` is the output of `apply_resurrection_beta_decay(β_per_expert, j_star, i)`, with both calls executed in the **same call stack** (no `await` / `yield` / `spawn` between them — verifiable by inspecting the wrapper's linear code path which is a synchronous function composition)
- **AND** `β_per_expert_new[i] == 0.85 · β_per_expert[j_star].item()` within `abs=1e-6` (donor value is read from `β_per_expert[j_star]` BEFORE either write, per the immutability clause; this matches the canonical pattern in `apply_resurrection_beta_decay`)
- **AND** `β_per_expert_new[j_star] == 0.85 · β_per_expert[j_star].item()` within `abs=1e-6` (the donor's own β is also decayed by the same factor)
- **AND** `c_perturbed.shape == (cfg.d_c,)` (single-expert slot shape, consistent with the perturbation output shape scenario above)
- **AND** `‖c_perturbed‖₂ == 1.0` within `abs=1e-6` — the resurrection MUST return a point on the unit sphere `S^{d_c−1}`. This is the invariant the bare-ε behaviour broke: `ε ~ N(0, eps_std²·I)` has RMS norm `eps_std·sqrt(d_c) = 0.2` at `d_c = 16, eps_std = 0.05`, so assigning it to `c_i` violated the sphere constraint before any other invariant could be checked. The **mean** norm is strictly smaller and has the exact closed form `E‖ε‖₂ = eps_std · √2 · Γ((d_c+1)/2) / Γ(d_c/2) = 0.196901` at these values (the `eps_std·sqrt(d_c)` figure is the RMS, i.e. `√(E‖ε‖₂²)`, and overstates the mean by 1.57% at `d_c = 16`; measured `0.196810` over 200 000 samples at `torch.manual_seed(0)` — recompute entry: `src/decompmoe/safeguards.py::resurrection_perturb_distribution` (`torch.randn(200_000, 16) * 0.05`, mean of `‖ε‖₂`)). This is a **float** closed form and MUST be pinned with `pytest.approx(0.196901, abs=1e-3)` against a Monte-Carlo mean, not with the RMS literal. This is a **float** closed form and MUST be pinned with `pytest.approx(1.0, abs=1e-6)`, never with a bare `==`
- **AND** `cos(c_perturbed, c_centroids[j_star]) > 0` — the returned point is a perturbation **of the donor**, not an independent random direction. Measured over 200 000 samples at `d_c = 16, eps_std = 0.05` (seed-0 entry: `torch.manual_seed(0)` then `torch.randn(200_000, 16) * 0.05`, donor fixed at `e_0`) the mean cosine is `0.981715` and the mean angle `10.7900°`; the bare-ε behaviour gave `−0.00010654` and `90.0054°`, i.e. an `8.34×` angle gap and a vector that was orthogonal to the donor
- **AND** `β_per_expert_new is not β_per_expert` (immutability: the input tensor is never mutated in-place; `apply_resurrection_beta_decay` clones internally)

#### Scenario: clone source is the donor row, not the dead expert
- **WHEN** `resurrect_expert(i, j_star, β_per_expert, c_centroids, cfg)` is called with `i != j_star` and `c_centroids` of shape `(N_e, d_c)` with unit-norm rows
- **THEN** the clone is taken from `c_centroids[j_star]` (the donor) and NOT from `c_centroids[i]`; with `eps_std → 0` the returned `c_perturbed` converges to `c_centroids[j_star]`
- **AND** an implementation that cloned row `i` MUST be rejected: `i` is the dead expert, so its centroid is the degenerate quantity the resurrection is meant to replace, and cloning it would return a perturbed copy of the very state being repaired

#### Scenario: operational beta writeback round-trips through the Phase 2 clamp frame
- **WHEN** at a Phase-2 `(phase=2, step)` a donor has operational `β^eff_{j*}` in `[1.0, β_max(2, step)]`
- **THEN** `τ = max(1.0, 0.85·β^eff_{j*})`, `γ = logit((τ − 0.1)/31.9)`, and `Clamp(0.1 + 31.9·σ(γ), 1.0, β_max(2, step))` recovers `τ` within `abs=1e-6`; both slots `i` and `j*` receive the same `γ`

### Requirement: Beta Parameterization Space vs Operational Domain

The system MUST maintain a clean separation between two domains: the **parameterization space** (`β^param(γ) = 0.1 + 31.9 · σ(γ)`, theoretical interval `[0.1, 32]`) and the **operational domain** (per-phase effective `β^eff`). `β_min = 0.1` exists in parameterization space to keep `σ'(γ)` non-degenerate in the cold-start region (e.g., `γ_init ≈ −3.5` gives `β_0 ≈ 1.035` with healthy gradient `σ'(−3.5) ≈ 0.02845`, verified at 50-digit mpmath precision `σ'(−3.5) = 0.0284530238797355598396878271273`; lowering the floor to `1.0` (i.e., switching to the counterfactual parameterization `β = 1.0 + 31.0 · σ(γ)`) would require `γ_init ≈ −6.7835`, with `σ'(-6.7835) ≈ 1.130e-3`, a 25× gradient starvation). The operational floor `1.0` is independent and exists to prevent routing resonance at runtime.

**Canonical `gamma` shape and helper boundary**: the learnable inverse-temperature parameter is the per-expert vector `gamma ∈ R^{N_e}` (one scalar `gamma_i` per expert; MVP `N_e = 16`), and the per-expert temperature is `β_i = β^param(gamma_i) = 0.1 + 31.9 · σ(gamma_i)` elementwise. The scalar reset helpers `gamma_reset_for_phase2()` and `gamma_reset_for_phase4(β_p3)` return scalar values broadcast elementwise to all `gamma_i`. `schedule.py::beta_effective(gamma_p: float, phase, step)` is a **non-differentiable schedule-layer scalar helper**: it casts through `float()`/`torch.as_tensor`, which severs the autograd graph, so it MUST NOT be used in forward/backward computation requiring gradients; differentiable forward/backward uses `decompmoe.beta.inverse_temperature(gamma)` (Phases 2–3) or `phase4_inverse_temperature(gamma)` (Phase 4) on the `(N_e,)` vector, composed with the scalar `phase_beta_max(phase, step)` clamp. The per-phase formulas below are written in scalar form and apply elementwise per expert `i`. **Hand-off note**: no routing/gating forward producer exists in `src/` for the per-expert `gamma` vector (formalize-only, `CLAUDE.md` §7); `beta_effective` is the only schedule-layer producer (scalar oracle), while the differentiable per-expert path binds the downstream routing implementation.

Per-phase effective `β^eff`:

- Phase 1: `β^eff = 1.0` (fixed, regardless of `γ`).
- Phase 2–3: `β^eff = Clamp(β^param(γ), 1.0, β_max(t))` where `β_max(t)` is the phase schedule (`1.0 → 4.0` Phase 2, `4.0 → 16.0` Phase 3).
- Phase 4: `β^eff = 1 + 31.0 · σ(γ')` — continuous reparameterization. On Phase 4 entry, `γ` is reset to `γ' = ln((β_{p3} − 1) / (32 − β_{p3}))` so `β^eff` is continuous at the boundary, and AdamW momentum for `γ` is reset. This avoids the hard-clamp gradient-zero trap at the `[1.0, 32.0]` box boundary.

**Source:** `wayfinder/tickets/A4-1.md`, `wayfinder/tickets/A6b-1.md`, change `2026-09-28-fix-a2-a3-a4-residual-precision-claims` design.md (Decision 3 — counterfactual `γ_init` last-digit rounding correction; exact 50-digit mpmath value `−6.783545399795103364342` derived from `β_0 = 0.1 + 31.9·σ(−3.5) = 1.035060160968266571803`), change `2026-10-04-phase2-gamma-reset-ramp-closure` design.md (Decision 1 — Phase-2 entry γ reset and the Phase-2/3 gradient-path boundary; the two added Scenarios), change `specify-phase-lifecycle-and-param-groups` design.md (Decision 3), change `specify-expert-lifecycle-and-precision` design.md (Decisions 1–4)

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

#### Scenario: Phase-2 resurrection reopens the Phase-3 γ gradient for its two slots

- **WHEN** `γ` is a tensor with `requires_grad = True`, and `β^eff` is composed as the constant `1.0` for phase 1, as `Clamp(inverse_temperature(γ), 1.0, phase_beta_max(phase, step))` for phases 2–3, or as `phase4_inverse_temperature(γ)` for phase 4
- **THEN** `∂β^eff/∂γ ≡ 0` for phase 1 (constant function `1.0`) and for phases 2–3 when `β^param(γ)` lies above the upper clamp `phase_beta_max(phase, step)` (upper-clamp saturation at `cap(step)`); for a slot whose `γ` was hard-written by a Phase-2 resurrection to `γ = logit((τ − 0.1)/31.9)` with `τ = max(1.0, 0.85·β^eff_{j*}) ≤ max(1.0, 0.85·phase_beta_max(2, step)) < phase_beta_max(3, step)`, at Phase-3 entry `β^param(γ) = τ > 1.0` is unsaturated, `β^eff = τ` does not follow the `4.0 → 16.0` ramp, and for any interior point `1.0 < β^param(γ) < phase_beta_max(phase, step)` the gradient is `∂β^eff/∂γ = 31.9·σ'(γ) > 0` (AdamW may subsequently train these slots; saturation re-engages if `β^param` reaches the upper clamp)
- **AND** for Phase 4 at the reset point `γ' = ln(15/16)`, `σ(γ') = 15/31` and `σ'(γ') = (15/31)(16/31) = 240/961`, so `∂β^eff/∂γ' = 31 · σ'(γ') = 240/31 ≈ 7.7419355`
- **AND** the three gradient quantities MUST NOT be conflated: `7.75 = 31·σ'(0)` is the **upper bound at `γ' = 0`** (exported as `MAX_GRAD_PER_GAMMA_PHASE4 / 2`); `240/31` is the **slope at the reset point**; `0.9077 = 31.9·σ'(−3.5)` is a **parameterization-space** quantity at `γ_init` and is NOT an operational-domain value
- **AND** the schedule-layer helper `beta_effective` MUST keep taking `gamma_p: float` and returning a leaf tensor (`requires_grad = False`, `grad_fn = None`) — the differentiable primitives remain `inverse_temperature` and `phase4_inverse_temperature` in `decompmoe/beta.py`

#### Scenario: `gamma` is a per-expert vector and `beta_effective` is a non-differentiable scalar helper
- **WHEN** the learnable inverse-temperature parameter `gamma` has canonical shape `(N_e,) = (16,)` and `beta.inverse_temperature(gamma)` is evaluated, versus `schedule.beta_effective(gamma_p: float, phase, step)` called with a scalar
- **THEN** `inverse_temperature(gamma)` returns a `(N_e,)` per-expert `β_i` vector differentiable w.r.t. `gamma`; `beta_effective` takes `gamma_p: float`, returns a leaf tensor with `requires_grad = False` and `grad_fn = None`, and MUST NOT be used for forward/backward gradients (the graph is severed by `float()`); the per-expert operational path composes `inverse_temperature(gamma_i)` with the scalar `phase_beta_max(phase, step)` cap
