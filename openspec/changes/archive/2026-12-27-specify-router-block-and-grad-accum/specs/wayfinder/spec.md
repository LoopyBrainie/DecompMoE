# Spec Delta

## MODIFIED Requirements

### Requirement: Post-FFN Geometric Mount Point

The system MUST mount the geometric routing chain at the **Post-FFN** position of each Decoder-Only Llama block. The system MUST NOT introduce Pre-Attention Dynamic Bias as a routing mechanism. FlashAttention, PagedAttention, and expert-parallel frameworks MUST remain untouched.

**Pre-Norm mount topology**: `h` denotes the residual stream at the routing chain's mount point (the block's residual state immediately before the experts are evaluated). The routing chain consumes a Pre-Normed expert input `m = Norm(h)` and produces `x_out = h + Σ_{i ∈ I_k} p_i · Expert_i(m)` (`Req 8` `#req-8`), where `Norm` is an RMSNorm with the closed form `RMSNorm(x) = γ ⊙ x / sqrt((1/d_model) · Σ_j x_j² + ε)` at `ε = 1e-6`, with `γ ∈ R^{d_model}` its per-channel gain. Norm ownership depends on the mount topology and MUST be respected: (i) if the MoE routing chain **replaces** the Dense FFN sublayer, `Norm` MUST be the block's existing FFN pre-norm `ffn_norm` (`RMSNorm_2`); (ii) if the routing chain is **mounted after** an existing Dense FFN sublayer, `Norm` MUST be an independent `moe_norm` (its own `γ`) and MUST NOT share norm weights with the Dense FFN's `ffn_norm`; in this topology `h` is the residual stream after the Dense FFN's residual add. Each norm gain is a block-level LayerNorm gain and stays outside the routing-chain parameter inventory (assumption 4 of `Req 11` `#req-11`). **Hand-off note**: this skeleton is formalize-only — no `RMSNorm` or `BlockAdapter` producer exists in `src/` (implementation deferred to the training/inference effort per `CLAUDE.md` §7); this clause binds the downstream implementation.

**Source:** `wayfinder/tickets/A2-1.md`, change `specify-router-block-and-grad-accum` design.md (Decision 2)

#### Scenario: Mount point preserves attention subsystem
- **WHEN** the routing chain executes for a token
- **THEN** it consumes the Post-FFN residual stream output and produces a residual-stream add, leaving Q/K/V paths and the attention subsystem unmodified

#### Scenario: Pre-Attention Dynamic Bias is out of scope
- **WHEN** the spec is reviewed
- **THEN** Pre-Attention Dynamic Bias appears only in Future Work notes and not as an active requirement

#### Scenario: Pre-Norm ownership under the two mount topologies
- **WHEN** the routing chain replaces the Dense FFN sublayer, or is mounted after a Dense FFN sublayer
- **THEN** in the replace topology `Norm` is the block's `ffn_norm` (`RMSNorm_2`), and in the after-Dense-FFN topology `Norm` is an independent `moe_norm` whose gain MUST NOT be shared with the Dense FFN's norm, with `h` the residual stream at the mount point; in both topologies `m = Norm(h)` and `x_out = h + Σ_{i ∈ I_k} p_i · Expert_i(m)`

### Requirement: Spherical Normalized C Extraction

The system MUST extract `C_t^l` using a four-step pipeline that enforces spherical geometry throughout: (1) per-head low-rank projection `z_t^{l,h} = W_{l,h}^K · k_t^{l,h} + W_{l,h}^V · v_t^{l,h} + b_{l,h}`; (2) per-head spherical projection `C_t^{l,h} = z_t^{l,h} / max(||z_t^{l,h}||₂, ε)`; (3) cross-head mean `z̄_t^l = (1/H_kv) · Σ_h C_t^{l,h}`; (4) final spherical projection `C_t^l = z̄_t^l / max(||z̄_t^l||₂, ε)`. The pipeline MUST be Grouped-Query-Attention aware (using `H_kv`). The per-token time complexity MUST be `O(H_kv · d_c · d_k)` and space MUST be `O(d_c)`.

**Key input frame (post-RoPE)**: `k_t^{l,h}` in step (1) is the **post-RoPE** key at position `t` — the tensor actually stored in the standard Llama KV Cache, i.e. `k_t^{post} = R_t · k_t^{pre}` — and `v_t^{l,h}` is the attention value. Training, Prefill, and Decode MUST all pass this same post-RoPE `K` into `extract_C`; the pipeline MUST NOT apply an inverse rotation `R_t^{-1}` and MUST NOT store a separate pre-RoPE `K` copy. Consequently `C_t^l` depends on the position `t` through `R_t`: this positional dependence is an accepted, deliberate trade-off exchanged for the `0 bytes` additional HBM requirement (`Req 17` `#req-17`, `Req 18` `#req-18`) and the `33_168 MACs` per-token extract_C budget (`Req 17` `#req-17`), and MUST NOT be treated as a defect to be removed by caching pre-RoPE keys.

**Source:** `wayfinder/tickets/A3-1.md`, change `specify-router-block-and-grad-accum` design.md (Decision 1)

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

### Requirement: C Extraction Differentiability And Centroid Lifecycle

The system MUST compute the extraction in a fully differentiable manner (the D-path, no Straight-Through Estimator). The per-expert territory centroids `c_i^l` MUST evolve through a five-phase dual-channel lifecycle, strictly separating two orthogonal update channels:

**Driver Channel (CentroidDriver, gradient-free)**: responsible for centroid updates under explicit, deterministic rules.
- **Phase 0** — Spherical K-Means seeding (no gradient, no EMA): `c_i^(t+1) = KMeans(C)` initialization. **Phase 0 K-Means implementation is deferred to the training-time caller** (MVP scope per `CLAUDE.md §7 "Out of Scope"` — training execution out-of-scope). The canonical contract name in the codebase is `territory_seeding(C_batch, N_e, *, d_c)` (per req-2 "Formal Symbols And Code Naming" identifier map), which currently raises `NotImplementedError` with a verbatim pointer to this clause. Drivers and inference-time callers MUST NOT call `territory_seeding` at inference time; `CentroidDriver.step` Phase 0 (`Phase.SEEDING`) returns the input centroids detached as a no-op (see `extraction.py::CentroidDriver.step`, Phase 0 branch).
- **Phase 1** — Masked Spherical EMA at `α = 0.90` (`c_i^(t+1) = Normalize(0.90·c_i^(t) + 0.10·m_i^(t))`); driver channel Active; this is the "Fast Adapt (Warmup)" stage.
- **Phase 2** — Masked Spherical EMA at `α = 0.95` (`c_i^(t+1) = Normalize(0.95·c_i^(t) + 0.05·m_i^(t))`); driver channel Active; "Coarse Align" stage.
- **Phase 3** — Masked Spherical EMA at `α = 0.99` (`c_i^(t+1) = Normalize(0.99·c_i^(t) + 0.01·m_i^(t))`); driver channel Active; "High-Inertia Annealing (Pre-SGD)" stage.
- **Phase 4** — Projected SGD + L2 re-projection (`c_i^(t+1) = c_i^(t) − η·grad_c_i L_routing`, then `c_i^(t+1) ← c_i^(t+1) / ‖c_i^(t+1)‖₂`); driver channel Active and under gradient descent.

**Gradient Channel (AdamW optimizer)**: governs `c_i.requires_grad` and across-P AdamW registration. Phase 0–3 the gradient channel is **Frozen** (`c_i.requires_grad = False`, `c_i` NOT in AdamW parameter group). Phase 4 the gradient channel is **Active** (`c_i.requires_grad = True`, `c_i` IS in AdamW parameter group). Freezing the gradient channel MUST NOT propagate to the driver channel — Phase 1–3 driver channel remains Active even when the gradient channel is Frozen.

**Router-Entry Detach Boundary (gradient isolation)**: `extract_C(K, V, ...)` as a pure function MUST remain fully differentiable in `(K, V, proj_W_K, proj_W_V, proj_b)` and MUST NOT call `.detach()` on `K` or `V` internally (the `No STE in forward or backward` Scenario below is preserved verbatim). To stop the auxiliary losses `L_lb` / `L_sep` from back-propagating into the attention subsystem, the `.detach()` MUST be applied at the **routing entry** — `BlockAdapter.forward_residual(x, K, V)` passes `K.detach(), V.detach()` into `extract_C` — never inside `extract_C` itself. Here `proj_W_K, proj_W_V ∈ R^{H_kv × d_k × d_c}` and `proj_b ∈ R^{H_kv × d_c}` are the router's low-rank projection parameters (router projections `W^{K,proj}`, `W^{V,proj}`, `b` of `Req 5` `#req-5`), distinct from the attention projection matrices `W^Q, W^K, W^V, W^O` in `Req 11` `#req-11` assumption 3 (which have shape `d_model × d_k`). Under this boundary the router losses still reach `(c_i, β_i, proj_W_K, proj_W_V, proj_b)` (`Req 14` `#req-14`) while the attention K/V tensors and attention projection weights receive exactly zero gradient from `L_lb` / `L_sep`; calls to `extract_C` made directly (as in the extraction tests) keep non-zero gradients w.r.t. `K` and `V`. **Hand-off note**: no `BlockAdapter.forward_residual` producer exists in `src/` (formalize-only, `CLAUDE.md` §7); this detach boundary binds the downstream routing implementation.

**Empty-Cell Invariant (Invariant 1)**: `mask` is a **soft assignment**: `mask[t, i]` is the routing weight of token `t` on expert `i`, so the per-expert mass `n_i = Σ_t p_{t,i}` is a non-negative **real number**, not a token count. (`n_i` was previously written as `|T_i| = Σ_t I[i ∈ Top-k(C_t)]`, an integer top-k count; that form describes a hard top-k indicator, not the soft assignment the driver is given, and it is corrected here. Under the hard-indicator reading a non-zero `n_i` would always be `≥ 1`, which is the assumption that made a unit-floor denominator correct on the wrong domain.) If `n_i = 0` for some expert `i`, the per-expert mean MUST default to the previous centroid: `m_i^(t) ≡ c_i^(t−1)`, which yields `c_i^(t+1) = c_i^(t)`. The implementation MUST NOT use `assignment_mask.sum().clamp_min(1e-9)` style normalization; such normalization introduces direction randomization on empty cells and breaks Dead Expert Resurrection. Under non-negative weights `n_i = 0` holds exactly when `p_{t,i} = 0` for every `t`, so this obligation is unchanged by the redefinition — the two readings of `n_i` coincide on the empty-cell branch, and diverge only for `n_i > 0`.

**Spherical Re-projection Invariant (Invariant 2)**: After every driver-channel update, the centroid MUST satisfy `‖c_i^(t+1)‖₂ ≡ 1.0`. **The `≡ 1.0` form is a DISPLAY FORM, not a normative equality** — the normative claim is the bound in the owning Requirement ("Spherical Re-Projection And Zero-Vector Invariant", req-23), stated there with its arithmetic frame; `1.0` holds only in exact real arithmetic. If the unnormalized candidate `u_i` has `‖u_i‖₂ < 10⁻⁹` (degenerate isotropic collapse), the implementation MUST fall back to the previous centroid `c_i^(t+1) = c_i^(t)` to prevent NaN and preserve the geometric boundedness of `logit = β·(C^T c − 1) ∈ [−2β, 0]`.

**Source:** `wayfinder/tickets/A3-2.md`, change `fix-openspec-doc-bugs` design.md (Decision 2), change `2026-10-16-centroid-driver-soft-mass-ni-and-float32-invariant-frame` design.md (Decision 1, Decision 2), change `specify-router-block-and-grad-accum` design.md (Decision 3)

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

### Requirement: Top-K Sparse Mask With Local Softmax Gating

The system MUST route each token through exactly **k = 2** experts using a pure geometric convex combination. With the Pre-Norm mount of `Req 3` (`#req-3`), `h` is the residual stream at the mount point, `m = Norm(h)` is the normed expert input (`Norm` = `ffn_norm` in the replace topology or independent `moe_norm` in the after-Dense-FFN topology), and the forward equation MUST be `x_out = h + Σ_{i ∈ I_k} p_i · Expert_i(m)` where `I_k` is the top-k logit index set and `p_i = softmax(logit_j)_{j ∈ I_k}` is a local softmax restricted to `I_k`, guaranteeing `Σ p_i ≡ 1`. Non-top-k experts MUST be masked with logit `−∞` (a non-finite sentinel, not a large negative finite value) so their probabilities and gradients are exactly zero without a Straight-Through Estimator.

**Empty-expert dispatch**: when an expert `i` has no tokens assigned to it in the current batch (empty shard), the sparse dispatch MUST skip it entirely so that its parameters receive `grad is None`. Dispatching an empty shard (whose backward yields an all-zero gradient tensor) MUST NOT be used, because AdamW's decoupled weight decay is applied whenever `param.grad is not None`, so a zero gradient still moves the untouched expert's weights while `grad is None` leaves the weight bit-identical. **Hand-off note**: no sparse-dispatch `route()` producer exists in `src/` (formalize-only, `CLAUDE.md` §7); this clause binds the downstream implementation.

**Source:** `wayfinder/tickets/A4-2.md`, change `specify-router-block-and-grad-accum` design.md (Decision 2, Decision 3)

#### Scenario: Native sparse sub-gradient
- **WHEN** back-propagation reaches the masking step
- **THEN** non-top-k experts receive exactly zero gradient; top-k experts receive standard softmax-Jacobian gradients

#### Scenario: Convex combination constraint
- **WHEN** the gate emits `p_i`
- **THEN** `Σ_{i ∈ I_k} p_i = 1.0` and the residual stream add is `h + Σ p_i · Expert_i(m)` with `m = Norm(h)` (`Norm` per `Req 3` `#req-3`)

#### Scenario: Empty expert dispatch is skipped
- **WHEN** an expert `i` has no assigned tokens in the batch during top-k sparse dispatch
- **THEN** `Expert_i` is not invoked for an empty shard and its parameters keep `grad is None`; the router MUST NOT attach an all-zero gradient tensor to it (AdamW decoupled weight decay would drift the weight even with a zero gradient)

### Requirement: Loss Composition

The system MUST train with `L_total = L_CE + α · L_lb + λ(t) · L_sep`, where `α = 0.01` is the Switch-style fixed weight on `L_lb`, and `λ(t)` follows a staged schedule: `0` in Phases 1–2, a cosine ramp from `0` to `0.001` during Phase 3 (`λ(step) = 0.5 · (1 − cos(π · (step − 26_000) / 30_000)) · 0.001` for `step ∈ [26_000, 56_000)`), and `0.001` fixed in Phase 4.

**L_lb closed form**: `L_lb = N_e · Σ_i f_i.detach() · P_i`, where `f_i ∈ [0, 1]` is the per-expert hard routing fraction (averaged over the batch), `f_i.detach()` blocks gradient flow through `f_i`, and `P_i = (1/T) · Σ_t p_i(C_t)` is the per-expert differentiable soft routing probability averaged over the T tokens. The gradient path MUST run through `P_i` only (back into `logit → (C, c_i, β)`); `f_i` is treated as a non-differentiable importance weight.

**L_sep closed form (canonical Frobenius form)**: `L_sep = (‖C^T C‖_F² − N_e) / (N_e · (N_e − 1))`. The diagonal of `C^T C` contributes `N_e · 1` to the squared Frobenius norm (subtracted out), and each off-diagonal pair `(c_i, c_j)` with `i ≠ j` is counted twice (once as `(i, j)`, once as `(j, i)`). The equivalent `Σ_{i<j}` form MUST be `L_sep = (2/(N_e(N_e − 1))) · Σ_{i<j} (c_i^T c_j)²`; the `Σ_{i<j}` form with factor `1/(N_e(N_e − 1))` (half the canonical) is INCORRECT and MUST NOT appear.

The system MUST keep the notation distinction between per-token `C_t^l` and per-expert `C` matrix unambiguous.

**Multi-layer aggregation (mean over layers)**: For `L` layers the per-layer auxiliary losses are `L_lb^l` and `L_sep^l` (using that layer's `C_t^l` and `c_i^l`); the system MUST aggregate them across layers by the arithmetic mean, `L_lb = (1/L) · Σ_{l=1}^{L} L_lb^l` and `L_sep = (1/L) · Σ_{l=1}^{L} L_sep^l`. Summing across layers is FORBIDDEN: at `L = 4` the sum multiplies the effective `α` / `λ(t)` auxiliary weight by 4× relative to the mean. `L_CE` is the per-token logit-level term and is not layer-aggregated by this clause. **Hand-off note**: `L_total` in `src/` accepts a single-layer `c_centroids`; multi-layer aggregation is deferred to the downstream training loop (formalize-only, `CLAUDE.md` §7).

**Gradient accumulation (global-batch statistics)**: Under gradient accumulation over `G` micro-batches forming one optimizer step, let `T_b` be the token count of micro-batch `b` and `w_b = T_b / Σ_{b'} T_{b'}` (equal-length micro-batches give `w_b = 1/G`). `f_i` and `P_i` MUST be the global-batch weighted means `f̄_i = Σ_{b=1}^{G} w_b f_i^b` and `P̄_i = Σ_{b=1}^{G} w_b P_i^b`, and `L_lb = N_e · Σ_i f̄_i.detach() · P̄_i` is formed once on those accumulated statistics. Averaging per-micro-batch `L_lb` values independently is FORBIDDEN; the two forms differ by `Σ_b w_b N_e Σ_i f_i^b P_i^b − N_e Σ_i f̄_i P̄_i = N_e Σ_i Cov^w_b(f_i, P_i)`, where `Cov^w_b(f_i, P_i) = Σ_b w_b (f_i^b − f̄_i)(P_i^b − P̄_i)` is the `w_b`-weighted population covariance across the `G` micro-batches — the per-micro-batch form carries this covariance bias, while the global-batch form evaluates the exact product of means. Closing the gradient of the global `f̄_i P̄_i` term uses the router-entry detached `(K, V)` boundary of `Req 6` (`#req-6`): the micro-batch loop accumulates task-loss gradients (equal-length micro-batches: `L_task / G` per micro-batch; unequal lengths: token-weighted by `G · w_b`) and the routing statistics, and no `G` copies of the backbone activation graph need to be retained. **Hand-off note**: no accumulation loop exists in `src/` (formalize-only, `CLAUDE.md` §7); this clause binds the downstream training loop.

**Source:** `wayfinder/tickets/A6a-1.md`, change `specify-router-block-and-grad-accum` design.md (Decision 4, Decision 5)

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

The system MUST execute the standard training step as `Backward → clip_grad_norm_(1.0) → optimizer.step() → L2_norm(c_i)`, which is a first-order Riemannian SGD equivalent on the spherical constraint. The system MUST implement all five safeguards: (1) Global Gradient Clipping at threshold `1.0` covering all learnable parameters; (2) NaN Detection & Escalation with `1 skip → 3 consecutive NaN trigger LR ÷ 10 → 10 consecutive NaN halt training`; (3) Dead Expert Splitting Resurrection triggered when `f_i^avg < 1 / (2 · N_e)` for 200 consecutive steps (clones `j* = argmax f_j^avg`, perturbs with `ε ~ N(0, 0.05² I)`, sets `β_i ← 0.85 · β_{j*}` and `β_{j*} ← 0.85 · β_{j*}`, rate-limited to once per 1000 steps). At MVP scale `N_e = 16`, `1/(2 · N_e) = 1/32`; the rule is `f_threshold = 1/(2 · N_e)` parameterized by `N_e`, not a hardcoded `1/128` from a prior `N_e = 64` design; (4) β Saturation Guard with warning at `β_i > 30.4` (95% of `β_max`) and global `LR ÷ 2` when more than 50% of experts have `β_i > 28.8` (90% of `β_max`); (5) Loss Spike Defense in Phase 3+ with `L_task > 2.5 · EMA(L_task)` triggering `LR × 0.8`.

**Accumulation boundary (STEP_ORDER scope)**: The standard step order `Backward → clip_grad_norm_(1.0) → optimizer.step() → L2_norm(c_i)` describes **one optimizer step**. Under gradient accumulation over `G` micro-batches, the `backward` phase spans the `G` micro-batch backward passes — accumulating `L_task / G` gradients and the routing statistics per `Req 12` (`#req-12`) — while `clip_grad_norm_(1.0)`, `optimizer.step()`, `L2_norm(c_i)`, the driver-channel Masked Spherical EMA update (`Req 6` `#req-6`) and the `L_task` EMA update MUST each execute exactly once per optimizer step, never per micro-batch. Per-micro-batch EMA updates are forbidden: at `G = 32` they turn the Phase 3 inertia `0.99` into `0.99^{32} ≈ 0.72498` per optimizer step, collapsing the High-Inertia Annealing stage. **Hand-off note**: no accumulation loop or optimizer-step runner exists in `src/` (formalize-only, `CLAUDE.md` §7); this clause binds the downstream training loop.

**Source:** `wayfinder/tickets/A6a-2.md` (historical, threshold `1/128`), change `fix-openspec-doc-bugs` design.md (Decision 7 — threshold superseded by `1/(2·N_e)`); change `2026-09-29-fix-b10-b11-b12-test-guard-fidelity` design.md (Decision 4 — rate-limit window edge pinned as exclusive (`Δ = R` not deferred) and the per-window-quota reading corrected to the implemented per-call deferral gate), change `specify-router-block-and-grad-accum` design.md (Decision 4)

#### Scenario: Standard step ordering
- **WHEN** a training step completes
- **THEN** the order is `Backward → clip(1.0) → step → L2_norm(c_i)` and `c_i` lies on the unit sphere after the step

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
- **THEN** backward runs per micro-batch, while `clip_grad_norm_(1.0)`, `optimizer.step()`, `L2_norm(c_i)`, the driver-channel EMA and the `L_task` EMA each run once per optimizer step; a per-micro-batch EMA would make the Phase 3 `0.99` inertia equal `0.99^{32} ≈ 0.72498` and MUST NOT occur

### Requirement: Prefill And Decode Share The Same Algorithm

The system MUST use the same extraction algorithm for Prefill and Decode with zero branching. The system MUST project onto `(L')` and apply two spherical normalizations in both modes. The system MUST NOT write `C_t^l` into the KV Cache. During Decode, `C_t^l` MUST live in SRAM / registers only (16 floats = 64 bytes per layer per token for `d_c = 16`);` during Prefill, `C_t^l` MAY live in HBM because the backward graph must retain it. Both modes MUST feed the same **post-RoPE** `K` (the tensor stored in the KV Cache; `Req 5` `#req-5`, `Req 17` `#req-17`) and the attention value `V` into `extract_C` — training, Prefill and Decode share this input frame with zero mode branching.

**Source:** `wayfinder/tickets/A7-1.md`, change `specify-router-block-and-grad-accum` design.md (Decision 1)

#### Scenario: Single algorithm path
- **WHEN** the extraction runs in Prefill or Decode mode
- **THEN** the same four-step pipeline executes;` only the residency (SRAM vs HBM) and the backward-graph retention differ; both modes pass the post-RoPE `K` from the KV Cache to `extract_C`

### Requirement: Stateless Per-Frame C Recomputation

The system MUST recompute `C_t^l` every Decode step from `(K_t, V_t)` with no carry-over state, using the formula `C_t = L2_Norm((1/H_kv) · Σ_h L2_Norm(W_h^K k_t^{(h)} + W_h^V v_t^{(h)} + b_h))`. The recomputation MUST cost approximately 65.5 K FLOPs per token projection-only (with `H_kv = 8`, `d_k = 128`, `d_c = 16`; the projection-only cost is `4·d_c·H_kv·d_k = 65_536` FLOPs — bias `H_kv·d_c = 128` MACs, per-head L2-normalize `H_kv·d_c = 128` MACs, the cross-head mean with the `1/H_kv` factor (pipeline step 3) `H_kv·d_c = 128` MACs, and final L2-normalize `d_c = 16` MACs (the two L2 steps combined: `+144` MACs) are reported separately and bring the full extract_C pipeline to `33_168 MACs = 66_336 FLOPs` per the skeleton spec, ~1.22% above the projection-only figure (`32_768` projection-only + `128` bias + `128` per-head L2 + `128` cross-head mean + `16` final L2 = `33_168`; the prior `33_040 MACs = 66_080 FLOPs` / `~0.83%` omitted the step-(3) cross-head mean) and MUST introduce 0 bytes of additional HBM traffic because all activations fit in registers / SRAM. The recomputation MUST keep C-extraction overhead under 0.5% of total decoder latency. The `k_t^{(h)}` in this formula is the **post-RoPE** key tensor `k_t^{post} = R_t k_t^{pre}` as stored in the KV Cache (the same input frame as Prefill and training, `Req 5` `#req-5`, `Req 16` `#req-16`); Decode MUST NOT apply an inverse rotation `R_t^{-1}` and MUST NOT store a separate pre-RoPE copy, so the stateless recomputation keeps the 0-bytes-additional-HBM guarantee. The resulting position dependence of `C_t` through `R_t` is the accepted trade-off stated in `Req 5`.

**Source:** `wayfinder/tickets/A7-2.md`, change `2026-09-28-fix-a7-flops-attribution-and-stale-ref` design.md (Decision 1 — 144 MAC 归属标注对齐 canonical 闭式), change `2026-10-02-audit-a2-errata-and-spec-math-fixes` design.md (Decision D5 — per-token MAC total corrected to `33_168 MACs = 66_336 FLOPs`; step-(3) cross-head mean `H_kv·d_c` added), change `specify-router-block-and-grad-accum` design.md (Decision 1)

#### Scenario: No C caching
- **WHEN** a Decode step completes
- **THEN** no per-token C state survives into the next step;` the next step recomputes from fresh `(K_t, V_t)`

#### Scenario: Decoder latency budget
- **WHEN** decoder latency is profiled on the MVP configuration
- **THEN** the C-extraction slice is below 0.5% of total decoder time

#### Scenario: Decode consumes the cached post-RoPE K without extra HBM
- **WHEN** a Decode step recomputes `C_t^l` from the KV Cache
- **THEN** `k_t^{(h)}` is the cached post-RoPE key `R_t k_t^{pre}` with no `R_t^{-1}` inverse rotation and no pre-RoPE key copy stored, contributing 0 bytes of additional HBM traffic

### Requirement: No Shared Expert (Pure Geometric Routing)

The system MUST NOT include a shared expert. The forward equation MUST remain exactly `x_out = h + Σ_{i ∈ I_k} p_i · Expert_i(m)` with the Pre-Norm mount `m = Norm(h)` (`Norm` per `Req 3` `#req-3`; `Req 8` `#req-8`). The system MUST preserve three mathematical guarantees: (1) no variance drift `Var[Δx | x] ≤ σ_e²`; (2) no slot encroachment between experts; (3) alignment with Mixtral's active-parameter accounting. The guarantees depend on the dual premise that experts are independently initialized and the training run is long enough for them to differentiate; the cross-covariance being approximately zero is a derived property, not an enforced one.

**Source:** `wayfinder/tickets/A5-2.md`, change `specify-router-block-and-grad-accum` design.md (Decision 2)

#### Scenario: Forward formula strictness
- **WHEN** the routing layer is reviewed
- **THEN** the only summand over experts is `Σ_{i ∈ I_k} p_i · Expert_i(m)`;` no separate shared branch exists

### Requirement: Forward Formula Numerical Verification (Routing Layer)

The forward equation `x_out = h + Σ_{i ∈ I_k} p_i · Expert_i(m)` with `m = Norm(h)` (`Norm` per `Req 3` `#req-3`; `Req 8` `#req-8`) and Req 21 No Shared Expert (Pure Geometric Routing) MUST hold bit-exactly under any residual stream `h`, any top-k selection `I_k`, any soft mixing `p_i`. The verification is **numerical**, not a source-grep test. **Scope note (honest disclosure)**: `src/decompmoe/` currently exports the routing primitives `topk_mask_with_neg_inf` and `local_softmax` but **no `x_out` producer** — the residual-add lives in a downstream `GeometricRouter.route()` that is not yet implemented (outside this skeleton capability's scope per `CLAUDE.md` §7 "推理引擎实现代码留给后续 effort"). The Scenario below therefore guards the **compositional identity on the exported primitives** (given fixed `h`, `I_k`, `p_i` and stub experts `E_i` that already absorb `Expert_i(m)`, the composition `h + Σ_{i ∈ I_k} p_i · E_i` is the only `x_out` consistent with these primitives), which is falsifiable against the primitive implementations. When a `route()` producer is added, this Scenario MUST be extended to assert against it directly.

**Source:** `wayfinder/tickets/A2-2.md` (historical, layer-wise head-aggregated routing topology that feeds the forward chain), `wayfinder/tickets/A4-2.md` (historical, top-k sparse mask + local softmax composition); change `fix-math-consistency-audit-2026-08` design.md (Decision 7 — closed-form numerical verification form `x_out = x + Σp_i·E_i` within `abs=1e-6` added by this change), change `specify-router-block-and-grad-accum` design.md (Decision 2)

#### Scenario: x_out is the closed-form residual add
- **WHEN** the routing primitives `topk_mask_with_neg_inf` + `local_softmax` are composed with fixed `h`, `I_k`, `p_i`, and stub experts `E_i` that absorb `Expert_i(m)` to form `h + Σ_{i ∈ I_k} p_i · E_i` (the composition currently living in the test, since no `route()` producer is implemented — see the scope note in this Requirement's body)
- **THEN** `h + Σ_{i ∈ I_k} p_i · E_i` matches an independent `torch.softmax`-derived re-computation within `abs=1e-6`, and `Σ_{i ∈ I_k} p_i ≡ 1` holds within `abs=1e-6` (Req 8 (Top-K Sparse Mask With Local Softmax Gating))

---
