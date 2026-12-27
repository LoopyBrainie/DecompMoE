# wayfinder Specification

## Purpose
将 DecompMoE（"decomposed Mixture of Experts"）的设计资产以 OpenSpec capability 形式固化，作为 Decoder-Only Llama 框架内 Post-FFN 几何路由（geometric routing）的唯一形式化真相源。该 capability 覆盖命名/术语、拓扑挂载点、C 签名提取算子、几何门控、专家结构、损失与数值稳定、5 阶段时间驱动调度、Prefill/Decode 解耦推理、6 类 baseline 与 8 项几何量化指标；显式排除 Linear Attention / SSM / RNN、训练执行、论文写作与从 dense / 其他 MoE 的 checkpoint 转换。

## Requirements

<a id="req-1"></a>

### Requirement: Naming And Alias Convention

The system MUST adopt **DecompMoE** as the canonical project name and MUST adopt **GeoMoE** as a documented alias (per CLAUDE.md §1 project-level amendment; GeoMoE was never previously a canonical name — it is a deliberate alias upgrade, not a downgrade). The alias MUST appear only in design prose and never as a code identifier.

**Source:** `wayfinder/tickets/A0-1.md`

#### Scenario: Canonical reference resolution
- **WHEN** any artifact, doc, or code comment refers to the project
- **THEN** the reference uses "DecompMoE" as the primary name, with "GeoMoE" only as a secondary alias inside design prose

<a id="req-2"></a>

### Requirement: Formal Symbols And Code Naming

The system MUST use formal symbol `Σ_i` (per-expert covariance), `P_i = Σ_i^{-1}` (precision matrix), and the subscript convention `(i ∈ 1..N_e, l ∈ 1..L, h ∈ 1..H_kv, t ∈ 1..S)` for expert / layer / head / token — where the per-head index `h` enumerates the KV-head axis (per req-5 cross-head mean `z̄_t^l = (1/H_kv) · Σ_h C_t^{l,h}`), which at MVP equals the Q-head count `H` because `H_kv = H = 8` (GQA degenerates to MHA at MVP scale per `Req 11` "4070 MVP Hyperparameter Set" (`#req-11`)); when true GQA is later enabled (`H_kv < H`), the convention remains `h ∈ 1..H_kv` (the KV-head axis is the gating-relevant axis). Under per-layer head-aggregation, head subscript `h` MUST be elided and symbols MUST collapse to per-layer `C_t^l`, `c_i^l`, `Σ_i^l`, `P_i^l`. Code identifiers MUST map to: `GeometricRouter`, `TerritoryHolder`, `territory_volume`, `active_territories`, `coverage_balance_loss`, `territory_seeding`, `territory_collapse`. **Note:** `territory_seeding` is the canonical API contract name for the Phase 0 K-Means initialization pathway. Its implementation is **deferred to the training-time caller** per req-6 Phase 0 sub-clause; the function exists as a thin contract placeholder that raises `NotImplementedError` with a verbatim pointer to req-6 Phase 0 (see the deferred-contract Requirement anchored below this one). Drivers and inference-time callers MUST NOT invoke this function. **Note:** `territory_collapse` (expert territory collapse detection) is likewise **deferred to the training-time caller** at MVP; it is NOT a MUST-level code identifier at MVP, requires NO placeholder function, and is declared spec-only by the deferred-contract Requirement anchored below this one (see also the source Open Question in archive `2026-09-23-07-fix-spec-territory-seeding-phase-0`).

**Source:** `wayfinder/tickets/A1-1.md`, `wayfinder/tickets/A2-2.md`

#### Scenario: Notation is unambiguous
- **WHEN** a formula appears in a spec, design, or doc
- **THEN** the formula uses the locked subscripts and matches the code-identifier mapping table

<a id="req-38"></a>

### Requirement: Territory Collapse Deferred Contract

The canonical API contract name `territory_collapse` (per req-2 "Formal Symbols And Code Naming" identifier map) denotes the detection of expert territory collapse, i.e. the condition in which two or more centroids `c_i` coincide so that the per-expert covariance sum degenerates. In the MVP scope (training execution out-of-scope per `CLAUDE.md` §7 "Out of Scope"), this identifier's implementation is **deferred to the training-time caller** and the codebase MUST NOT be required to expose a `territory_collapse` symbol. Unlike `territory_seeding` (see the deferred-contract Requirement anchored below req-2), this contract is **specification-only**: no placeholder function is mandated, because the MVP has no closed form for the collapse statistic and a placeholder would assert a signature whose semantics are not derived. `req-2`'s identifier map therefore lists `territory_collapse` as a **deferred, non-MUST-at-MVP** name rather than a MUST-level code identifier, which resolves the dangling-MUST gap where the name appeared in the spec but neither in `src/` nor in `tests/`. Drivers and inference-time callers MUST NOT reference `territory_collapse` at MVP. A subsequent OpenSpec change that activates it MUST first derive the collapse statistic's closed form, then update this Requirement's body and emit a superseding change adding the implementation contract — this Requirement remains as the historical anchor for the deferred state.

**Source:** `wayfinder/tickets/A1-1.md`

#### Scenario: territory_collapse is spec-only at MVP
- **WHEN** the `wayfinder` req-2 identifier map is compared against the codebase surface (`src/decompmoe/*.py` and `tests/*.py`)
- **THEN** the six MUST-level identifiers `GeometricRouter`, `TerritoryHolder`, `territory_volume`, `active_territories`, `coverage_balance_loss`, `territory_seeding` each resolve to at least one definition or reference, while `territory_collapse` is declared deferred by this Requirement and is **not** required to resolve
- **AND** this absence is recorded in the spec rather than being an undocumented gap

#### Scenario: lineage is traceable
- **WHEN** the provenance of the `territory_collapse` identifier is traced
- **THEN** `wayfinder/tickets/A1-1.md` contains the identifier in its symbol-naming mapping table, and A1-1 is already the `req-2` Source back-link — i.e. the deferral is anchored to real ticket lineage, not to an invented reference

<a id="req-3"></a>

### Requirement: Post-FFN Geometric Mount Point

The system MUST mount the geometric routing chain at the **Post-FFN** position of each Decoder-Only Llama block. The system MUST NOT introduce Pre-Attention Dynamic Bias as a routing mechanism. FlashAttention, PagedAttention, and expert-parallel frameworks MUST remain untouched.

**Pre-Norm mount topology**: `h` denotes the residual stream at the routing chain's mount point (the block's residual state immediately before the experts are evaluated). The routing chain consumes a Pre-Normed expert input `m = Norm(h)` and produces `x_out = h + Σ_{i ∈ I_k} p_i · Expert_i(m)` (`Req 8` `#req-8`), where `Norm` is an RMSNorm with the closed form `RMSNorm(x) = rmsnorm_gain ⊙ x / sqrt((1/d_model) · Σ_j x_j² + ε)` at `ε = 1e-6`, with `rmsnorm_gain ∈ R^{d_model}` its per-channel gain (canonical parameter name `rmsnorm_gain`, distinct from the β parameterization `gamma`). Norm ownership depends on the mount topology and MUST be respected: (i) if the MoE routing chain **replaces** the Dense FFN sublayer, `Norm` MUST be the block's existing FFN pre-norm `ffn_norm` (`RMSNorm_2`); (ii) if the routing chain is **mounted after** an existing Dense FFN sublayer, `Norm` MUST be an independent `moe_norm` (its own `rmsnorm_gain`) and MUST NOT share norm weights with the Dense FFN's `ffn_norm`; in this topology `h` is the residual stream after the Dense FFN's residual add. Each norm gain is a block-level LayerNorm gain and stays outside the routing-chain parameter inventory (assumption 4 of `Req 11` `#req-11`). **Hand-off note**: this skeleton is formalize-only — no `RMSNorm` or `BlockAdapter` producer exists in `src/` (implementation deferred to the training/inference effort per `CLAUDE.md` §7); this clause binds the downstream implementation.

**Mount topology applicability conditions**: Mount topology (i) (replace the Dense FFN sublayer) is the canonical architecture; it satisfies `Req 21` `#req-21` (no shared expert / no resident shared branch) and the `Req 19` `#req-19` active-core 1:1 replacement parity when `d_ffn^Dense = k · d_ffn^Expert`. Mount topology (ii) (after-Dense-FFN mount, optional extension originating from the A2-02 decision) is a resident full-capacity Dense FFN branch followed by the geometric routing residual; it is explicitly **not** subject to the `Req 21` no-shared-branch constraint or the `Req 19` 1:1 replacement FLOPs parity, and its dense-branch parameters and FLOPs are outside the `Req 11` `#req-11` reference totals.

**Source:** `wayfinder/tickets/A2-1.md`, change `specify-router-block-and-grad-accum` design.md (Decision 2), change `specify-phase-lifecycle-and-param-groups` design.md (Decision 4), change `clarify-freeze-matrix-and-decouple-scale` design.md (Decision 2)

#### Scenario: Mount point preserves attention subsystem
- **WHEN** the routing chain executes for a token
- **THEN** it consumes the Post-FFN residual stream output and produces a residual-stream add, leaving Q/K/V paths and the attention subsystem unmodified

#### Scenario: Pre-Attention Dynamic Bias is out of scope
- **WHEN** the spec is reviewed
- **THEN** Pre-Attention Dynamic Bias appears only in Future Work notes and not as an active requirement

#### Scenario: Pre-Norm ownership under the two mount topologies
- **WHEN** the routing chain replaces the Dense FFN sublayer, or is mounted after a Dense FFN sublayer
- **THEN** in the replace topology `Norm` is the block's `ffn_norm` (`RMSNorm_2`), and in the after-Dense-FFN topology `Norm` is an independent `moe_norm` whose gain MUST NOT be shared with the Dense FFN's norm, with `h` the residual stream at the mount point; in both topologies `m = Norm(h)` and `x_out = h + Σ_{i ∈ I_k} p_i · Expert_i(m)`

#### Scenario: Topology applicability conditions
- **WHEN** a model instance selects mount topology (i) (replace-FFN) or topology (ii) (after-Dense-FFN)
- **THEN** topology (i) satisfies `Req 21` `#req-21` no-shared-branch and `Req 19` `#req-19` 1:1 replacement parity when `d_ffn^Dense = k · d_ffn^Expert`, while topology (ii) is an optional extension with a resident Dense FFN branch that is explicitly exempt from both constraints and whose dense-branch parameters/FLOPs are outside the `Req 11` `#req-11` reference totals

<a id="req-4"></a>

### Requirement: Layer-Wise Head-Aggregated Routing

The system MUST compute **one** per-layer territory signature `C_t^l ∈ S^{d_c-1}` by aggregating the per-head projected-and-normalized signatures with a cross-head mean. Per-head territory routing and cross-layer KV conditioning MUST NOT be in scope.

**Source:** `wayfinder/tickets/A2-2.md`

#### Scenario: One C per layer per token
- **WHEN** a token passes through layer `l`
- **THEN** exactly one `C_t^l` exists and is consumed by the gating function of layer `l`

<a id="req-5"></a>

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
<a id="req-6"></a>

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

<a id="req-7"></a>

### Requirement: Isotropic Squared-Chord Distance And Bounded Beta

The system MUST measure distance between `C_t^l` and `c_i^l` using the isotropic squared-chord distance `d(C, c_i) = 1 − C^T c_i ∈ [0, 2]`. The canonical learnable inverse-temperature parameter is the per-expert vector `gamma ∈ R^{N_e}` (one scalar `γ_i` per expert), with `β_i = inverse_temperature(γ_i)`; the scalar `beta_effective(gamma_p: float, ...)` helper in `Req 24` `#req-24` is a non-differentiable schedule oracle only (see `Req 24`). The system MUST parameterize the inverse-temperature using the **parameterization-space** form `β^param(γ) = β_min + (β_max − β_min) · Sigmoid(γ)` with `β_min = 0.1` and `β_max = 32`. The corresponding logit MUST be `logit = β · (C^T c − 1) ∈ [−2β, 0]`. The system MUST bound `‖∂logit/∂C‖₂` and `‖∂logit/∂c_i‖₂` by ` ≤ β_max = 32`, and `|∂logit/∂γ_i|` by ` ≤ 0.5(β_max − β_min) = 15.95`, as hard numerical-stability guarantees derived from ticket A4-1.

**Operational-domain override (Invariant 3)**: per-phase effective β MUST be:
- **Phase 1**: `β^eff = 1.0` (fixed, regardless of `γ`).
- **Phase 2–3**: `β^eff = Clamp(β^param(γ), 1.0, β_max(t))` where `β_max(t)` is the phase-driven schedule (`1.0 → 4.0` in Phase 2, `4.0 → 16.0` in Phase 3). At the Phase 2 → 3 boundary, the caller MUST reset every expert slot with `β^param(γ_i) > 4.0` to `γ_p3_init = logit((4.0 − 0.1)/31.9) = ln(3.9/28.0) ≈ −1.971228` (so `β^param(γ_i) = 4.0`, the Phase-3 start cap); slots with `β^param(γ_i) ≤ 4.0` (including Phase-2 resurrected slots in `[1.0, 3.4]`) MUST retain their current `γ_i`. Because the phase windows are right-open, the normal-slot reset sits at `cap(3, 26_000) = 4.0` while the preceding in-window point is `cap(2, 25_999) = 3.99985`; this `1.5e-4` boundary step is not a stepwise-continuity claim. On the closed active face `1.0 ≤ β^param(γ) ≤ β_max(t)`, the clamp is non-saturating for gradient purposes — including equality at the upper endpoint, where PyTorch's clamp boundary subgradient passes the gradient — whereas saturation (`∂β^eff/∂γ = 0`) applies strictly above `β_max(t)`. On the closed active face `1.0 ≤ β^param(γ) ≤ β_max(t)`, the clamp is non-saturating for gradient purposes — including equality at the upper endpoint, where PyTorch's clamp boundary subgradient passes the gradient — whereas saturation (`∂β^eff/∂γ = 0`) applies strictly above `β_max(t)`.
- **Phase 4**: `β^eff = 1.0 + 31.0 · Sigmoid(γ')` — continuous reparameterization. On entering Phase 4, for each expert `i`, the transition caller MUST take that slot's Phase-3 exit operational value `β_{p3,i}`, reject non-finite values (`NaN`, `±inf`) with `ValueError`, clamp finite values to `[1 + ε, 32 − ε]` with `ε = 1e-6`, and set `γ'_i = ln((β̃_{p3,i} − 1) / (32 − β̃_{p3,i}))`; `β^eff` is then continuous up to the `ε` floor at `β_{p3,i} = 1.0`, and AdamW momentum MUST be reset for `γ` (per A6b-1). The scalar `gamma_reset_for_phase4(beta_p3: float = 16.0) -> float` remains the raw inverse primitive with strict domain `1 < beta_p3 < 32` (`ValueError` outside the domain, including `NaN` and `±inf`); no new public symbol is introduced.

`β_min = 0.1` exists to keep `σ'(γ)` non-degenerate in the parameterization space (e.g., `γ_init ≈ −3.5` gives `β_0 ≈ 1.035` with healthy gradient `σ'(−3.5) ≈ 0.02845`, verified at 50-digit mpmath precision `σ'(−3.5) = 0.0284530238797355598396878271273`). The operational-domain floor `1.0` in Phase 4 is independent and exists to prevent routing resonance.

Per-expert scalar weights `w_i` MUST NOT appear in the logit; the mixing weight for top-k routing IS the softmax probability `p_i` (per A4-2 and CLAUDE.md §6). `w_i` MUST NOT appear in any stage, in any formulation, in any reserved form.


**Arithmetic frame (routing-chain FP32 isolation)**: `C_t`, `c_i`, the dot product, `d`, `β`, `γ`/`β^eff`, and `logit` MUST be float32; reduced-precision routing is NOT supported (see `Req 5` `#req-5` and `Req 23` `#req-23`).

**Source:** `wayfinder/tickets/A4-1.md`, `wayfinder/tickets/A4-2.md`, `wayfinder/tickets/A6b-1.md`, change `specify-phase-lifecycle-and-param-groups` design.md (Decision 3), change `specify-expert-lifecycle-and-precision` design.md (Decisions 1–4), change `fix-phase3-beta-learning-and-phase4-reset` design.md (Decisions 1, 2)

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

#### Scenario: Phase 3 entry reset places normal slots on the non-saturated boundary

- **WHEN** training enters Phase 3 from Phase 2
- **THEN** every expert slot with `β^param(γ_i) > 4.0` has `β^param(γ_i) = 4.0` at `γ_p3_init = ln(3.9/28.0) ≈ −1.971228`; a slot with `β^param(γ_i) ≤ 4.0` (a Phase-2 resurrected slot in `[1.0, 3.4]`) keeps its `γ_i`; the normal-slot Phase-2 → 3 boundary step is `4.0 − 3.99985 = 1.5e-4` under the right-open phase-window convention
- **AND** at Phase 4 entry the caller rejects non-finite per-expert `β_{p3,i}`, clamps finite values to `[1 + ε, 32 − ε]` (`ε = 1e-6`), and applies the closed form elementwise; the scalar `gamma_reset_for_phase4` primitive keeps its strict `(1, 32)` domain guard
<a id="req-8"></a>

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
<a id="req-9"></a>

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
<a id="req-21"></a>

### Requirement: No Shared Expert (Pure Geometric Routing)

**Topology scope** — under mount topology (i) (replace-FFN) of `Req 3` `#req-3`, the system MUST NOT include a shared expert. Under optional topology (ii) (after-Dense-FFN), the resident Dense FFN branch is explicitly exempt from this prohibition per `Req 3` `#req-3`; the geometric routing residual MUST NOT introduce any additional shared expert beyond that topology (ii) branch. The forward equation MUST remain exactly `x_out = h + Σ_{i ∈ I_k} p_i · Expert_i(m)` with the Pre-Norm mount `m = Norm(h)` (`Norm` per `Req 3` `#req-3`; `Req 8` `#req-8`). The system MUST preserve three mathematical guarantees: (1) no variance drift `Var[Δx | x] ≤ σ_e²`; (2) no slot encroachment between experts; (3) alignment with Mixtral's active-parameter accounting. The guarantees depend on the dual premise that experts are independently initialized and the training run is long enough for them to differentiate; the cross-covariance being approximately zero is a derived property, not an enforced one.


**Initialization variance contract (`σ_e²`)**: `σ_e²` denotes the per-expert conditional output variance at canonical initialization, `σ_e² := max_{m ∈ M_pre} Var_{W_i}[Expert_i(m) | m]`, where `M_pre` is the canonical Pre-Norm input frame of `Req 3` `#req-3` (`Norm` gain 1, RMS 1) and `W_i = {W_g, W_u, W_d}` are independent `N(0, 0.02²)` draws per `Req 9` `#req-9`. `σ_e²` is a derived quantity of initialization and input frame, not an independent tunable constant. Under the cross-covariance ≈ 0 premise, the residual increment satisfies `Var[Δx | x] = Σ_i p_i² σ_e² + cross-covariance ≤ σ_e²` because `p_i ≥ 0` and `Σ p_i = 1` imply `Σ p_i² ≤ 1`.

**Source:** `wayfinder/tickets/A5-2.md`, change `specify-router-block-and-grad-accum` design.md (Decision 2), change `specify-expert-lifecycle-and-precision` design.md (Decisions 1–4), change `clarify-freeze-matrix-and-decouple-scale` design.md (Decision 2)

#### Scenario: Forward formula strictness
- **WHEN** the routing layer is reviewed in topology (i)
- **THEN** the only summand over experts is `Σ_{i ∈ I_k} p_i · Expert_i(m)`; no separate shared branch exists. Under optional topology (ii), the resident Dense FFN branch of `Req 3` `#req-3` is outside the geometric sum and explicitly exempt from this no-shared-branch check

<a id="req-10"></a>

### Requirement: Territory Seeding Deferred Contract

The canonical API contract name `territory_seeding` (per req-2 "Formal Symbols And Code Naming" identifier map) for the Phase 0 Spherical K-Means initialization pathway `c_i^(t+1) = KMeans(C)` (per req-6 Phase 0 sub-clause) MUST be exposed by the codebase as a public function `territory_seeding(C_batch: Tensor, N_e: int, *, d_c: int) -> Tensor` whose signature **documents** the input batch shape `(T, d_c)` of unit-sphere points `C_batch ∈ (S^{d_c-1})^T` (spherical K-Means mathematical precondition), the per-expert count `N_e`, and the spec-level dimensionality `d_c` (keyword-only). The signature does NOT perform runtime shape or unit-sphere validation in MVP (deferred state); future active implementation MUST add `‖C_batch[t]‖₂ ≡ 1.0` precondition. In the MVP scope (training execution out-of-scope per `CLAUDE.md §7 "Out of Scope"`), the function body is a thin contract placeholder that unconditionally raises `NotImplementedError` with a message containing the verbatim substrings `"Phase 0"`, `"deferred to the training-time caller"`, `"req-2"`, and `"req-6"` so that future callers receive a self-locating error pointing to the deferred contract clauses. The function MUST be exported via `__all__` so `from decompmoe.extraction import territory_seeding` resolves without runtime side effects beyond the raise. Drivers and inference-time callers MUST NOT invoke this function; the canonical Phase 0 inference-time contract is `CentroidDriver(Phase.SEEDING).step(centroids, X, mask)` which returns the input centroids detached (no-op). Subsequent OpenSpec changes that switch `territory_seeding` from deferred to active (implementing the Spherical K-Means algorithm) MUST update this Requirement's body and emit a superseding OpenSpec change that adds a separate Requirement for the active implementation contract — this Requirement remains as the historical anchor for the deferred state.

**Source:** `wayfinder/tickets/A1-1.md`, `wayfinder/tickets/A3-2.md`, change `07-fix-spec-territory-seeding-phase-0` design.md (Decision 1)

#### Scenario: territory_seeding raises NotImplementedError with spec citations
- **WHEN** `territory_seeding(C_batch, N_e, *, d_c)` is called with `C_batch = torch.randn(64, 16)` then `C_batch = C_batch / C_batch.norm(dim=-1, keepdim=True)` (L2-normalized unit-sphere points per spherical K-Means precondition, `T = 64`), `N_e = 16`, and `d_c = 16`
- **THEN** it raises `NotImplementedError` matching the regex `r"Phase 0"`
- **AND** it raises `NotImplementedError` matching the regex `r"deferred to the training-time caller"`
- **AND** it raises `NotImplementedError` matching the regex `r"req-2"`
- **AND** it raises `NotImplementedError` matching the regex `r"req-6"`
- **AND** the function signature `inspect.signature(decompmoe.extraction.territory_seeding)` equals `(C_batch, N_e, *, d_c)` — keyword-only `d_c` enforced
- **AND** the type annotations of the signature match `C_batch: Tensor`, `N_e: int`, `d_c: int`, return `Tensor` (verbatim contract per this Requirement's body)

#### Scenario: territory_seeding is exported via __all__
- **WHEN** the module `decompmoe.extraction` is imported
- **THEN** `"territory_seeding" in decompmoe.extraction.__all__` evaluates to `True` (satisfies req-2 "Formal Symbols And Code Naming" identifier-map MUST-be-in-codebase contract)
- **AND** `from decompmoe.extraction import territory_seeding` resolves without ImportError, returning a callable matching the spec signature `territory_seeding(C_batch: Tensor, N_e: int, *, d_c: int) -> Tensor`

<a id="req-11"></a>

### Requirement: 4070 MVP Hyperparameter Set

**Reclassification (Reference Instantiation)**: This Requirement is a non-architectural, parameterized Reference Instantiation table, not a scale or hardware constraint on the architecture. The normative layer is the dimension-parameterized relations and self-consistency conditions below, written in terms of `(d_model, N_e, k, d_ffn, L, d_c, H, H_kv, d_k, V)`; the concrete values `d_model = 1024`, `N_e = 16`, `k = 2`, `d_ffn = 2048`, `L = 4`, `d_c = 16`, `H = 8`, `H_kv = 8`, `d_k = 128`, `V = 32_000` and the totals ≈ 452 M / ≈ 100 M are the reference 4070 8 GB MVP instantiation only and MUST NOT be read as requirements for other experiment configurations. The historical Requirement title is retained for citation stability. The reference totals apply to mount topology (i) (replace-FFN); optional topology (ii) adds a resident Dense FFN branch of `P_dense = 3 · d_model · d_ffn^Dense` parameters and `FLOPs_Dense,branch^(l) = 6 · d_model · d_ffn^Dense` active FLOPs per layer, which are outside these reference totals and outside the `Req 19` `#req-19` parity scope (`Req 3` `#req-3`). For this reference topology (i) instantiation, the MoE active FLOPs MUST be 1:1 with a Dense baseline whose `d_ffn_dense = k · d_ffn = 4096` (each MoE token performs exactly two expert FFNs of width 2048). The geometric self-consistency check MUST hold (`θ_Voronoi > θ_{1/e}(β)` under the β condition `β > β* := 1/(1 − cos θ_Voronoi)` (`≈ 1.6310` at `(N_e=16, d_c=16)` (defined for `β ≥ 1/2`, where `arccos(1 − 1/β)` is real); the inequality is FALSE in the scheduled Phase-1 `β = 1.0` region with margin `−22.7607°`, so it MUST NOT be asserted unconditionally), with the closed-form residual `½ · I_{sin²θ}((d_c−1)/2, 1/2) − 1/N_e` evaluating to less than `1e-9` **in the impl-internal frame** — i.e. against the same `_betainc_regularized` quadrature that produced `θ`, which measures `1.74e-14` at `θ = 1.1735474259196821 rad`; read in the **true closed-form frame** (mpmath `betainc(regularized=True)`) the same residual measures `1.73e-14` at `(N_e=16, d_c=16)` and `2.67e-15` at `(N_e=64, d_c=16)`, so **both** frames meet `< 1e-9`. Per `openspec/specs/governance/spec.md` req-gov-1 obligation 4 the two frames MUST agree to `< 1e-9` and the frame MUST be named on every such claim; their agreement is the conformance signal, so a future divergence between the frames MUST be treated as a defect rather than as a choice of which frame to quote).

**Closed-form Voronoi half-angle (definitional layer)**: For N_e equal-area cells on `S^{d_c − 1}`, `θ_Voronoi(N_e, d_c)` is the unique `θ ∈ (0, π/2]` solving `½ · I_{sin² θ}((d_c − 1)/2, 1/2) = 1/N_e`, where `I_x(a, b)` is the regularized incomplete beta function. Equivalently, `versine_Voronoi(N_e, d_c) = 1 − cos θ_Voronoi` is the per-expert spherical **versine** (cap height, `1 − cos θ`); it MUST NOT be confused with `D_chord = √(2(1 − cos θ))` which uses the same `(1 − cos θ)` base but takes the square root to obtain chord length. MVP tabulated values (independent root-finding, impl-internal residual `< 1e-9` per `src/decompmoe/sphere.py::_betainc_regularized`; true closed-form residual vs mpmath at the bisection output is `≈ 1.73e-14` for `(N_e=16, d_c=16)` and `≈ 2.67e-15` for `(N_e=64, d_c=16)`, and the corresponding **angle-domain bias** of the impl bisection output from the exact equation root is `≈ 3.54e-14 rad` for `(N_e=16, d_c=16)` and `≈ 1.65e-14 rad` for `(N_e=64, d_c=16)` (`3.53844e-14 rad` and `1.64594e-14 rad` respectively at 50-digit mpmath precision) — a property of `_cap_radius`'s bisection convergence limit, which stops on an ABSOLUTE `θ` bracket (`break < 1e-13`), and not of `_betainc_regularized`, whose adaptive Gauss–Legendre quadrature now holds its own error at the float64 noise floor across the whole domain. The bias is consequently no longer signed consistently (`(16,16)` lands below the exact root, `(64,16)` above it). The same two values are already disclosed by `openspec/specs/decompmoe-skeleton/spec.md` req-6 "Bisection output + narrative precision disclosure". This angle-domain bias is far below the 4-decimal-radian and 2-decimal-degree display resolution, so every tabulated display form below is frame-independent, and the bias is likewise well within the `< 1e-6` test tolerance prescribed by `openspec/specs/governance/spec.md` req-gov-1 §3 — see the frame-disambiguation obligation in req-gov-1 §4):
- `θ_Voronoi(16, 16) ≈ 67.24° (≈ 1.1735 rad)`, `versine_Voronoi(16, 16) ≈ 0.6131`.
- `θ_Voronoi(64, 16) ≈ 58.47° (1.0205 rad)`, `versine_Voronoi(64, 16) ≈ 0.4771`.

> **Display precision note**:
> - `θ_Voronoi(16, 16) ≈ 67.24° (≈ 1.1735 rad)`: `67.24°` (4-decimal-degree = ~4-sig-fig for angle) and `≈ 1.1735 rad` (4-decimal-rad = ~5-sig-fig for rad) are dual prose forms referring to the same impl bisection output `1.1735474259196821 rad = 67.23931456363941°` (`math.degrees(1.1735474259196821)` computed exactly; the `≈` signals 4-decimal-degree prose rounding to `67.24°`). The two displays differ by `67.24° × π/180 − 1.1735 ≈ 5.94e-5 rad` due to independent prose rounding. This is a **prose-to-prose** display gap and is **NOT bounded by any test tolerance** — the 4-decimal form is asserted, but by bare equality on rounded values, not by a tolerance. The gap is `59×` the `abs=1e-6` tolerance that req-gov-1 §3 prescribes; separately, the impl bisection output `1.1735474259196821` is `47×` that tolerance away from the 4-decimal literal (`4.74e-5`, a different quantity from this `5.94e-5` prose gap). Either way the 4-decimal form MUST NOT be paired with that tolerance. The guards are the exact `round(θ, 4) == 1.1735` / `round(math.degrees(θ), 2) == 67.24` (bare `==`, per the `decompmoe-skeleton` req-6 Scenario "Bisection output + narrative precision disclosure") and the `pytest.approx(1.173547, abs=1e-6)` 6-decimal test literal. For clarity on tolerance provenance: req-gov-1 §2 fixes the *assertion form* for a float closed-form claim but prescribes **no numeric tolerance value**; the `abs=1e-6` figure comes from req-gov-1 §3, which is scoped to the 6-decimal bisection literals, not to this 4-decimal display.
> - `θ_Voronoi(64, 16) ≈ 58.47° (1.0205 rad)`: similar dual-prose pattern; impl output `1.0205068247837297 rad = 58.47073...°`; display diff `58.47° × π/180 − 1.0205 ≈ −5.99e-6 rad` (negative: `58.47° × π/180 = 1.0204940... rad < 1.0205 rad`), magnitude `|diff| ≈ 5.99e-6 rad`. As above, this is a prose-to-prose display gap with **no governing test tolerance**; the guards are the exact `round(θ, 4) == 1.0205` / `round(math.degrees(θ), 2) == 58.47` (bare `==`) and the `pytest.approx(1.020506, abs=1e-6)` 6-decimal test literal.
>
> The prose-form-vs-impl-output gap and the within-form dual-display gap together demonstrate that **prose angle precision ≠ impl-bit precision**: the `≈` symbol already signals spec-narrative precision disclosure, not strict equality. The angle-domain bias disclosed in the definitional-layer paragraph above is the *impl-frame vs exact-root* gap and is a distinct quantity from this prose-rounding gap; the two MUST NOT be conflated, and neither exceeds the display resolution of the tabulated forms.

The canonical configuration-layer API `canonical_voronoi_angle(num_experts: int, signature_dim: int) -> float` MUST return this closed-form value (computed via bisection on the equation, NOT via a hard-coded table). The measurement-layer API `voronoi_angle(centroids: Tensor) -> float` MUST return the mean per-cell equivalent-cap radius of the realised spherical Voronoi cells, `θ̂ = (1/N_e) · Σ_i G⁻¹(A_i)`, and is thereby COMMENSURABLE with `canonical_voronoi_angle(N_e, d_c) = G⁻¹(1/N_e)` (offline use only, never in the training hot path); the cap-area function `G`, its reflected `θ > π/2` branch, the Monte-Carlo estimator of the cell areas `A_i`, the one-sidedness of `D := canonical_voronoi_angle(N_e, d_c) − θ̂` together with its precondition — `G` is strictly convex on all of `(0, π/2)`, so `G⁻¹` is concave on `(0, 0.5)` and the bound is a theorem exactly when every realised cell is smaller than a hemisphere, `∀i: A_i < 0.5` — and the load-bearing nature of the per-cell form are all specified in `openspec/specs/decompmoe-skeleton/spec.md` req-6; the statistical tolerance its test guards MUST use is specified in `openspec/specs/governance/spec.md` req-gov-1 obligation 7. The specialist-collapse boundary `θ_{1/e}(β) = arccos(1 − 1/β)` MUST strictly satisfy `θ_Voronoi(N_e=16, d_c=16) > θ_{1/e}(β=16) = arccos(15/16) ≈ 20.36°` (the general condition is `β > 1/(1 − cos θ_Voronoi)`, defined for `β ≥ 1/2`; `β* ≈ 1.6310` at `(16, 16)`, so `β = 16` is the worked point, not the only admissible β).

**Parameter-count accounting (four explicit assumptions, MVP scale)**:
1. **Weight tying** — input embedding `W_emb ∈ R^{V × d_model}` is shared with `lm_head` (no extra lm_head parameter). Without tying, total grows from 452_329_984 to 452_329_984 + V·d_model = 452_329_984 + 32_768_000 = 485_097_984 (≈ 485.1 M), i.e. +32_768_000 parameters (+7.24%).
2. **GQA degenerates to MHA at MVP scale** — `H_kv · d_k = 8 · 128 = 1024 = d_model`, so attention parameters reduce to `4 · d_model²` per layer exactly; if true GQA is later enabled (`H_kv · d_k < d_model`), the formula `P_attn/layer = 2 · d_model² + 2 · d_model · d_kv` (with `d_kv = H_kv · d_k`) MUST be used.
3. **No Q/K/V/O biases** — `W^Q, W^K, W^V, W^O` carry no bias term.
4. **No LayerNorm / `β_i` / `c_i` gains, and `W^O` NOT excluded** — LayerNorm gains, `β_i`, `c_i` are excluded from the estimator (`MVPConfig` does not currently expose them as learnable parameters at MVP scale). **`W^O` is NOT excluded**: it is included in `P_attn/layer = 4 · d_model²` (Q/K/V/O) per assumption 2. Excluding it would give `452_329_984 − L·d_model² = 452_329_984 − 4_194_304 = 448_135_680` (−0.9273%), which is **not** the closed form; the implementation and all tests stand on the closed-form side.

**Closed-form parameter totals**: `P_expert = 3 · d_model · d_ffn = 3 · 1024 · 2048 = 6_291_456` (SwiGLU 3-matrix); `P_total = P_emb + L · (4 · d_model² + N_e · P_expert + P_router/layer) = 32_768_000 + 4 · (4_194_304 + 100_663_296 + 32_896) = 32_768_000 + 4 · 104_890_496 = 32_768_000 + 419_561_984 = 452_329_984` exactly; `P_active = P_emb + L · (4 · d_model² + k · P_expert + P_router/layer) = 32_768_000 + 4 · (4_194_304 + 12_582_912 + 32_896) = 32_768_000 + 4 · 16_810_112 = 32_768_000 + 67_240_448 = 100_008_448` exactly.

**Source:** `wayfinder/tickets/A5-3.md`, `wayfinder/tickets/A8-1.md`, change `fix-openspec-doc-bugs` design.md (Decision 4, 8), change `fix-math-consistency-audit-2026-08` design.md (Decision 1), change `2026-09-28-fix-a2-a3-a4-residual-precision-claims` design.md (Decision 2 — angle-domain bias disclosure aligned with `decompmoe-skeleton` req-6), change `2026-09-29-fix-voronoi-angle-measurement-layer-semantics` design.md (Decision 1 — measurement-layer commensurability contract), change `2026-10-02-audit-a2-errata-and-spec-math-fixes` design.md (Decision D6 — `W^O` exclusion reconciled with the `4·d_model²` closed form; D4 errata table row E10 — tying counterfactual restated as a closed form), change `clarify-freeze-matrix-and-decouple-scale` design.md (Decision 3)

#### Scenario: Active FLOPs parity
- **WHEN** MoE active FLOPs per token are computed against a Dense baseline
- **THEN** MoE per-token active FLOPs equal Dense per-token active FLOPs within the agreed alignment accounting

#### Scenario: Geometric self-consistency
- **WHEN** the boundary threshold `θ_{1/e}` is evaluated under `β = 16`
- **THEN** the per-layer Voronoi angle `θ_Voronoi(16, 16)` from `canonical_voronoi_angle(16, 16)` exceeds `θ_{1/e}` by a margin that prevents specialist collapse

#### Scenario: Geometric self-consistency threshold

- **WHEN** the boundary threshold `θ_{1/e}(β) = arccos(1 − 1/β)` (defined for `β ≥ 1/2`) is compared with `θ_Voronoi(16, 16)`
- **THEN** for `β ≥ 1/2`, `θ_Voronoi(16, 16) > θ_{1/e}(β)` MUST hold if and only if `β > β* = 1/(1 − cos θ_Voronoi) ≈ 1.6310`
- **AND** at the scheduled Phase-1 fixed `β = 1.0` the inequality MUST be false with margin `−22.7607°`

#### Scenario: Voronoi angle is N_e- and d_c-dependent
- **WHEN** `canonical_voronoi_angle(N_e, d_c)` is evaluated at `(64, 16)`
- **THEN** the result is `≈ 58.47°`, distinct from `canonical_voronoi_angle(16, 16) ≈ 67.24°` (the function depends on both arguments, not `d_c` alone)

#### Scenario: MVP N_e=16 pinned for Phase 0 K-Means seeding (dormant bug warning)
- **WHEN** any future implementation of Phase 0 Spherical K-Means seeding (per spec req-14 "Five-Phase Time-Driven Schedule" Phase 0 description) references wayfinder ticket `A6b-1.md` L100 (which historically stated `Spherical k-means 聚 N_e = 64 类`)
- **THEN** the implementation MUST use the MVP `N_e = 16` from this Requirement (and `d_c = 16` from this Requirement) — NOT the ticket's historical `N_e = 64` value. The historical 4.0x ratio (64/16) would produce `N_e = 64` clusters of which `64 − 16 = 48` are "orphan clusters" consistently receiving negligible routing probability mass under the MVP `k = 2` top-k routing (per this Requirement `k = 2`) — these 48 unused clusters still constitute a fatal topology mismatch because the implementation would violate the spec's `N_e = 16` invariant regardless of routing uniformity
- **AND** the `territory_seeding` code identifier from spec req-2 is the canonical name for the Phase 0 seeding module (track via a separate change for the Phase 0 K-Means implementation; this Scenario pins only the `N_e = 16` value, not the module name)

#### Scenario: Voronoi closed-form residual is bounded
- **WHEN** the returned `θ` from `canonical_voronoi_angle(N_e, d_c)` is substituted into `½ · I_{sin²θ}((d_c − 1)/2, 1/2)`
- **THEN** the residual `|½ · I_{sin²θ}((d_c − 1)/2, 1/2) − 1/N_e| < 1e-9` **in the impl-internal frame** — the `_betainc_regularized` quadrature that produced `θ`, per `openspec/specs/governance/spec.md` req-gov-1 obligation 4, measured `1.74e-14` at `(N_e=16, d_c=16)` and guarded by `tests/test_sphere.py::test_voronoi_residual_below_1e_minus_9` — which proves the returned value is a root of the spec's equation *as computed by the impl*, not a hard-coded constant
- **AND** the frame qualifier is a **conformance check, not a caveat**: read in the **true closed-form frame** (mpmath `betainc(regularized=True)`) the same residual measures `1.73e-14` at `(16, 16)` and `2.67e-15` at `(64, 16)`, so the `< 1e-9` bound stated above holds in **both** frames. Per req-gov-1 obligation 4 the two frames MUST agree to `< 1e-9`; they now agree to better than `2e-14`, and any future divergence is itself a defect signal rather than a licence to quote the flattering frame. The `< 1e-9` (impl-internal, `½ · I` metric) and the `≈ 3.54e-14 rad` angle-domain bias disclosed by the next Scenario remain distinct quantities in distinct frames and MUST NOT be conflated — the former is a residual in `½ · I`, the latter is a displacement in `θ`, and the true-CF residual at the impl output is `1.73e-14` at `(16, 16)` (`1.73e-5×` the `1e-9` figure) and `2.67e-15` at `(64, 16)` (`2.67e-6×`).

#### Scenario: Impl bisection output lies within 1e-6 rad of the exact equation root

- **WHEN** `canonical_voronoi_angle(N_e, d_c)` is compared against the exact real root of `½ · I_{sin²θ}((d_c−1)/2, ½) = 1/N_e` solved at 50-digit mpmath precision, for `(N_e, d_c) ∈ {(16, 16), (64, 16)}`
- **THEN** the angle-domain bias `|θ_impl − θ_exact|` is strictly positive AND strictly less than `1e-6 rad` (measured `3.53844e-14 rad` for `(16, 16)` and `1.64594e-14 rad` for `(64, 16)`; the pre-fix values were `8.4878023e-7 rad` and `8.7898467e-9 rad`, and the bias is now set by the bisection's absolute `break < 1e-13` bracket rather than by quadrature error, with no consistent sign — `(16, 16)` landing below the exact root and `(64, 16)` above it)
- **AND** the guard MUST be expressed as a two-sided bound rather than an equality against a pinned bias value, so that a future accuracy improvement in `_betainc_regularized` that shrinks the bias toward zero does not require revising this Requirement

#### Scenario: Reference instantiation is not an architecture scale lock
- **WHEN** the reference hyperparameter table is applied to a different `(d_model, N_e, k, d_ffn, L, d_c, H, H_kv, d_k, V)` configuration
- **THEN** the dimension-parameterized formulas and self-consistency conditions remain normative, while `1024 / 16 / 2048 / 4 / 452 M / 100 M / 4070 8 GB` are the reference instantiation values only; topology (ii) dense-branch parameters and FLOPs are outside the reference totals

<a id="req-12"></a>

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

<a id="req-13"></a>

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
<a id="req-14"></a>

### Requirement: Five-Phase Time-Driven Schedule

The system MUST partition training into five phases with the fixed duration ratios `1% / 5% / 20% / 30% / 44%` (i.e., 1 K / 5 K / 20 K / 30 K / 44 K steps under a 100 K total). The phase boundary timestamps MUST be `1 K / 6 K / 26 K / 56 K / 100 K`. Phase 0 MUST be Spherical K-Means seeding (driver Active, gradient Frozen). Phase 1 MUST freeze the gradient channel for `(c_i, gamma, proj_W_K, proj_W_V, proj_b)` and train the expert FFNs only, with `L_lb` logged (the `α · L_lb` term stays in `L_total` per `Req 12` `#req-12`; its gradient path runs only through `P_i` into `(c_i, gamma, proj_W_K, proj_W_V, proj_b)` — exactly the set frozen in this phase — so no trainable parameter receives an `L_lb` gradient); the driver channel remains Active and executes Masked Spherical EMA at `α = 0.90`. Phase 1 β MUST be 1.0 (fixed). Phase 2 MUST freeze the gradient channel for `(c_i, gamma)` (unfreezing `proj_W_K`, `proj_W_V`, `proj_b`), train the router via driver-channel Masked Spherical EMA at `α = 0.95`, with operational `β` ramping `1.0 → 4.0` and Dead Expert Resurrection active (Phase-2 only; it MUST NOT fire in Phases 0, 1, 3, or 4; its safeguard hard write to `gamma_i`/`gamma_{j*}` per `Req 13` `#req-13` is not blocked by the Phase-2 gradient-channel freeze of `gamma`). Phase 3 MUST continue router training via driver-channel Masked Spherical EMA at `α = 0.99`, with operational `β` ramping `4.0 → 16.0`, `λ(t) ≡ 0` (the `L_sep` ramp is relocated to Phase 4 by `Req 12` `#req-12`), and Loss Spike Defense plus β Saturation Guard active; the gradient channel remains Frozen for `(c_i)` (only `gamma` leaves the frozen set — parameter-group membership). At the Phase 2 → 3 boundary the caller MUST apply the Phase-3 entry reset of `Req 7` (Isotropic Squared-Chord Distance And Bounded Beta) Invariant 3: every slot with `β^param(γ_i) > 4.0` is set to `γ_p3_init = ln(3.9/28.0) ≈ −1.971228` (`β^param = 4.0`), while slots with `β^param ≤ 4.0` (Phase-2 resurrected slots in `[1.0, 3.4]`, written to `γ = logit((τ − 0.1)/31.9)` with `τ = max(1.0, 0.85·β^eff_{j*})`) keep their current `γ_i`. Consequently at Phase-3 entry normal slots start on the upper-clamp boundary (`β^param = β_max(3, 26_000) = 4.0`) and resurrected slots start in `[1.0, 3.4]`; on the closed active face `1.0 ≤ β^param(γ) ≤ β_max(3, t)` both receive `∂β^eff/∂γ = 31.9·σ'(γ) > 0` (the normal-slot reset value gives `∂β^eff/∂γ = 3.42319749216301... > 0`), relying at equality with `β_max` on PyTorch's clamp boundary subgradient; the upper clamp remains a hard envelope and saturates the gradient to zero only when `β^param` lies strictly above `β_max(3, t)`. Phase 4 MUST unfreeze the gradient channel for every learnable parameter except `c_i` (small learning rate); `c_i` MUST NOT be registered in the AdamW parameter group and MUST be updated exclusively by the driver-channel `CentroidDriver(PROJECTED_SGD).step` (Projected SGD + L2 re-projection, `c_i ← L2Normalize(c_i − η·grad_{c_i})`), followed by explicit `c_i.grad = None`; switch to the continuous reparameterization `β^eff = 1 + 31 · σ(γ')` (with `γ'` reset per expert on entry: reject non-finite `β_{p3,i}` with `ValueError`, clamp finite values to `[1 + ε, 32 − ε]` with `ε = 1e-6`, then `γ'_i = ln((β̃_{p3,i} − 1)/(32 − β̃_{p3,i}))`; see Req 7 (Isotropic Squared-Chord Distance And Bounded Beta) Invariant 3), apply the Phase-4 cosine ramp of `Req 12` (Loss Composition) (`#req-12`) from `0` to `0.001` over the first `r_ramp = 0.20` fraction of the Phase-4 duration and hold `λ(t) = 0.001` thereafter, and MUST reset AdamW momentum only for `gamma` (the `exp_avg`, `exp_avg_sq`, and `step` slots) at the Phase 3 → 4 boundary, leaving every other parameter's AdamW buffers untouched.

**Uniform sparse routing across phases**: Phases 1–4 use the single Top-k sparse routing contract of `Req 9` `#req-9` (`k = 2` at the reference instantiation) with no dense/all-expert dispatch exception; Phase 1 MUST NOT dispatch all tokens to all experts (this supersedes the historical `A6b-1` Phase-1 "all experts receive full data" reading).

**Full-model phase freeze matrix (normative training-loop contract)**:

| Phase | Expert FFN (`W_g, W_u, W_d`) | Router `W_proj` (`W^K, W^V, b`) | Router `gamma` (`β_i`) | Centroid `c_i` (Driver / Gradient) | Backbone (`Embedding` / `Attention` / `Norm` / non-routing biases) |
|---|---|---|---|---|---|
| 0 | N/A (no gradient channel) | N/A (no gradient channel) | N/A (no gradient channel) | K-Means / N/A (no gradient channel) | N/A (no gradient channel) |
| 1 | Train | Frozen | Frozen (`β = 1.0`) | EMA `α = 0.90` / Frozen | Frozen |
| 2 | Frozen (resurrection hard-write exempt) | Train | Frozen (hard ramp `1 → 4`; resurrection hard-write exempt) | EMA `α = 0.95` / Frozen | Frozen |
| 3 | Frozen | Train | Train (envelope `4 → 16`; see `Req 7` `#req-7` / this Requirement) | EMA `α = 0.99` / Frozen | Frozen |
| 4 | Train | Train | Train (`[1, 32]`) | Projected SGD / gradient source only | Train |

The matrix is the complete model-wide freeze contract; `phase_step_frozen_names(phase)` remains the routing-chain-only helper below and does not return Expert FFN or backbone names. Phase 0 is Spherical K-Means seeding with no gradient channel; the `N/A` entries are not the helper's full-name freeze set. Phase 2 and Phase 3 explicitly freeze Expert FFNs (`W_g, W_u, W_d`) and the non-routing backbone to preserve the router's geographic-learning regime; `W_proj` remains trainable in Phases 2–4 and `gamma` becomes trainable in Phase 3. `Frozen` denotes gradient-channel freezing and does not block the Phase-2 resurrection hard-write of Expert FFN weights (`W_i ← W_{j*} + ξ_W`) and `gamma` prescribed by `Req 13` `#req-13`.

**Frozen-name helper scope**: `phase_step_frozen_names(phase)` enumerates only the **routing-chain** freeze set (`c_i`, `gamma`, `proj_W_K`, `proj_W_V`, `proj_b`); it is not a complete model-wide freeze mask. Phase 1's obligation to "train the expert FFNs only" means the training loop freezes all non-expert modules too (attention, embedding/head, `rmsnorm_gain`, biases); those non-routing names are outside the helper's return set and MUST NOT be inferred from it. The full-model matrix above is enforced by the training loop and leaves the helper return sets unchanged, including the explicit Phase-2/3 Expert FFN and backbone freezes. **Hand-off note**: no training loop, optimizer container, or parameter-registration consumer exists in `src/` (formalize-only, `CLAUDE.md` §7); the γ-only AdamW reset, Phase-4 `c_i` driver-only update, `c_i.grad = None` clearing, and non-routing freeze policy bind the downstream training loop.

**Source:** `wayfinder/tickets/A6b-1.md` (historical, Phase-1 full-data reading superseded by `clarify-freeze-matrix-and-decouple-scale` Decision 1; phase freeze rule retained), change `fix-openspec-doc-bugs` design.md (Decision 2), change `specify-phase-lifecycle-and-param-groups` design.md (Decisions 1, 2, 5), change `specify-expert-lifecycle-and-precision` design.md (Decisions 1–4), change `fix-phase3-beta-learning-and-phase4-reset` design.md (Decisions 1, 2), change `relocate-lsep-ramp-to-phase4` design.md (Decisions 1, 2), change `clarify-freeze-matrix-and-decouple-scale` design.md (Decision 1)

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

#### Scenario: Full-model freeze matrix covers Phase 2 and Phase 3 experts and backbone
- **WHEN** training is in Phase 2 or Phase 3
- **THEN** Expert FFNs (`W_g, W_u, W_d`) and non-routing backbone modules are frozen, `W_proj` trains in Phases 2–4, and `gamma` is frozen in Phase 2 and trainable in Phase 3; `phase_step_frozen_names(2) == {"c_i", "gamma"}` and `phase_step_frozen_names(3) == {"c_i"}` remain unchanged
- **AND** the Phase-2 resurrection hard-write of Expert FFN weights and `gamma` remains permitted and required despite the matrix's `Frozen` cell (`Req 13` `#req-13`)

#### Scenario: All phases use Top-k sparse routing
- **WHEN** Phase 1 executes a training forward pass
- **THEN** routing dispatches only the Top-k selected experts per token (`Req 9` `#req-9`); no dense/all-expert dispatch exception exists

<a id="req-15"></a>

### Requirement: Hybrid Three-Layer Phase Triggers

The system MUST combine three trigger layers: (Layer 1) Time-Driven hard cut at the 1 K / 6 K / 26 K / 56 K / 100 K boundaries; (Layer 2) State-Driven Advisory signals — normalized entropy `R_H`, load skew `S_load`, β saturation ratio `R_β-sat`, and overlap index `L_sep / WB` (where `WB` is the per-expert orthogonality baseline the advisory ratio normalizes against, inherited from `wayfinder/tickets/A6b-2.md` (Layer-2 advisory-signal definition); a ratio `> 2.0` indicates severe centroid clustering / territory overlap). **Historical note (the WB literal):** `wayfinder/tickets/A6b-2.md` names `WB = 0.0476`; that literal carries no derivation and no recomputation entry point, and it **conflicts with** the analytically derivable uniform-centroid baseline `E[L_sep] = 1/d_c = 0.0625` at `d_c = 16` recorded in `wayfinder/tickets/A8-2.md` — so per `governance` req-gov-5 an (a)-only literal MUST NOT stand as a normative threshold, and the two values MUST NOT be treated as equivalent; neither is implemented, and `WB` is recorded here as historical, not as a live numeric requirement. **Deferral note (Layer 2):** the two concrete Layer 2 thresholds the ticket names (the `WB` literal and the `> 2.0` severe-clustering ratio) are **advisory-only and unimplemented in the MVP skeleton** — `advisory_signals()` is a pure passthrough that returns its four keyword arguments unchanged, and neither threshold appears as an executable literal in `src/decompmoe/` or `tests/`. The deferral is registered as a hand-off in the change that introduced Layer 2 and recorded in `tests/test_schedule.py::test_advisory_signals_read_only`; it is stated here so the spec body is no longer the only place lacking the annotation) — read-only and advisory only (never auto-trigger a transition); (Layer 3) Hard Cutoff at 100 K steps. Real-time monitoring of `D_c` (per-expert geodesic spread) MUST be excluded;` `D_c` remains an offline metric due to its `O(N_e²)` cost and unstable threshold.

**Source:** `wayfinder/tickets/A6b-2.md`

#### Scenario: Advisory signals not to auto-trigger
- **WHEN** an advisory signal crosses any threshold before its corresponding time-driven boundary
- **THEN** the system logs the advisory but does NOT advance the phase

<a id="req-16"></a>

### Requirement: Prefill And Decode Share The Same Algorithm

The system MUST use the same extraction algorithm for Prefill and Decode with zero branching. The system MUST project onto `(L')` and apply two spherical normalizations in both modes. The system MUST NOT write `C_t^l` into the KV Cache. During Decode, `C_t^l` MUST live in SRAM / registers only (16 floats = 64 bytes per layer per token for `d_c = 16`);` during Prefill, `C_t^l` MAY live in HBM because the backward graph must retain it. Both modes MUST feed the same **post-RoPE** `K` (the tensor stored in the KV Cache; `Req 5` `#req-5`, `Req 17` `#req-17`) and the attention value `V` into `extract_C` — training, Prefill and Decode share this input frame with zero mode branching.

**Source:** `wayfinder/tickets/A7-1.md`, change `specify-router-block-and-grad-accum` design.md (Decision 1)

#### Scenario: Single algorithm path
- **WHEN** the extraction runs in Prefill or Decode mode
- **THEN** the same four-step pipeline executes;` only the residency (SRAM vs HBM) and the backward-graph retention differ; both modes pass the post-RoPE `K` from the KV Cache to `extract_C`

<a id="req-17"></a>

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

<a id="req-18"></a>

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
<a id="req-19"></a>

### Requirement: Six Baseline Set On 4070 MVP

The system MUST, for evaluation, hold active FLOPs strictly 1:1 between the topology (i) MoE system (replace-FFN, `Req 3` `#req-3`) and the Dense baseline when `d_ffn^Dense = k · d_ffn^Expert`, and MUST report results against six baselines: (Primary, E) Dense SwiGLU `d_ffn = 4096`; (Primary, M′) Mixtral reproduction with `N_e = 8`, `k = 2`; (Primary, Q1) Qwen1.5-MoE-A2.7B compressed via QLoRA; (Direct, G) GMoE with X-space Euclidean distance; (Ablation, R) Random Routing; (Ablation, S′) Random Centroids (isolates the centroid-learning contribution per A3-2).

**Topology and scale scope**: The active-core 1:1 parity condition applies to topology (i) under the dimension-parameterized parity relation; it does not apply to optional topology (ii) (after-Dense-FFN), which carries a resident Dense FFN branch and is explicitly outside replacement equivalence (`Req 3` `#req-3`). The `4070 MVP` in the historical Requirement title names the reference instantiation only (`Req 11` `#req-11`); it is not an architectural constraint on the parity formula.

**Representation and deferral**: only **(Primary, E) Dense SwiGLU `d_ffn = 4096`** and **(Primary, M′) Mixtral reproduction (`N_e = 8`, `k = 2`)** are representable by `flops_per_token`, whose `arch` argument admits exactly `MOE` and `DENSE`. The remaining four — **(Primary, Q1) Qwen1.5-MoE-A2.7B (QLoRA)**, **(Direct, G) GMoE**, **(Ablation, R) Random Routing**, **(Ablation, S′) Random Centroids** — have zero representation in `src` and `tests` and are **deferred to the training-time caller** (training and evaluation are out of scope per `CLAUDE.md` §7). The 1:1 contract of this Requirement therefore covers only the representable subset; a reader MUST NOT read it as a performance commitment for the deferred entries.

**Active-Core FLOPs canonical formula (per token, per layer)**:
- MoE: `FLOPs_MoE,core^(l) = 8 · d_model² + k · 6 · d_model · d_ffn^Expert` (attention Q/K/V/O + top-k SwiGLU expert FFNs).
- Dense: `FLOPs_Dense,core^(l) = 8 · d_model² + 6 · d_model · d_ffn^Dense`.

**Parity constraint**: `d_ffn^Dense ≡ k · d_ffn^Expert`. At MVP this is `4096 = 2 · 2048`, yielding exact 1:1 parity.

**Explicit exclusions** (symmetric on both sides, hence not in parity accounting):
- Attention `Q K^T` and `Attn · V` (sequence-length-dependent, `4 · S · d_model` per layer).
- Output lm_head (`2 · d_model · V_vocab`).

**Routing overhead, reported separately (not part of parity)**:
`FLOPs_Routing^(l) = 4 · d_c · H_kv · d_k + 2 · N_e · d_c`, where `4 · d_c · H_kv · d_k` accounts for the `W^K, W^V` low-rank projections (each projection is a forward GEMM of `2 · H_kv · d_k · d_c`; two projections sum to `4 · d_c · H_kv · d_k`), and `2 · N_e · d_c` accounts for the gating similarity dot product `C^T c_i`. At MVP this evaluates to `4·16·8·128 + 2·16·16 = 65_536 + 512 = 66_048` FLOPs/layer; `L = 4` layers yields `264_192` FLOPs/token. Against the active-core denominator `FLOPs_MoE,core^(l) = 8·d_model² + k·6·d_model·d_ffn^Expert = 33_554_432` per layer, the ratio is `66_048 / 33_554_432 ≈ 0.001968 → ≈ 0.20%` (the previous figure `0.26%` was arithmetically inconsistent with the same-paragraph `FLOPs_MoE,core` definition; it is now corrected), within the `0.3%` allowance.

**Cross-req consistency note (vs. Req 17 / `wayfinder/tickets/A7-2.md`)**: Req 17 (`#req-17` Stateless Per-Frame C Recomputation) reports the *extract_C pipeline* cost as `33_168 MACs = 66_336 FLOPs`, which decomposes into projection-only `4·d_c·H_kv·d_k = 65_536 FLOPs` plus `+128 MACs` bias add, `+144 MACs` for the two L2-normalize steps (per-head `H_kv·d_c = 128` + final `d_c = 16`) and `+128 MACs` for the step-(3) cross-head mean with the `1/H_kv` factor (`+400 MACs = +800 FLOPs` on top of projection-only, at the convention `1 MAC = 2 FLOPs` used by Req 17). The routing-overhead line item reported here covers the *projection + gating similarity* slice and intentionally does **not** repackage the bias add, the per-head L2-normalize, the step-(3) cross-head mean, or the final L2-normalize as standalone line items; instead they remain attributable to Req 17's extract_C accounting. Net difference between the two specs at MVP is therefore `+288 FLOPs` (= `66_336 − 66_048`; decomposing the extract_C side as `(128 bias + 144 two L2 + 128 cross-head mean)·2 = 800 FLOPs` gives `800 − 512 = 288`, the prior `+32 FLOPs` having omitted the step-(3) cross-head mean's `128 MACs = 256 FLOPs`), in the direction that **Req 17's extract_C total is 288 FLOPs higher** than the `FLOPs_Routing` value quoted here. `288 / 66_048 ≈ 0.436%` is the ratio against `FLOPs_Routing` and is **not** the allowance's measure — the `0.3%` allowance is denominated in the active-core slice: `66_336 / 33_554_432 ≈ 0.1977% ≤ 0.3%`, which still holds. The prior wording conflated the two denominators, which is what made the smaller `+32 FLOPs` net read as "well under"; the allowance itself is unaffected and the net does NOT enter the parity equation under either spec. (Future revisions that consolidate the two cost items MUST retain the `0.3%` allowance invariant.)

**Source:** `wayfinder/tickets/A8-1.md`, change `2026-09-28-fix-a7-flops-attribution-and-stale-ref` design.md (Decision 1 — 144 MAC 归属标注对齐 canonical 闭式; Decision 2 — Req 17 (Stateless Per-Frame C Recomputation) 引用改为 anchor 锚点引用（消除行号漂移脆弱性）), change `2026-10-02-audit-a2-errata-and-spec-math-fixes` design.md (D4 errata table row E11 — 1:1 assertion narrowed to parity-reparameterizable entries; D4 errata table row E12 — residency figures given as closed forms with a drift guard; four baselines marked deferred; Decision D5 — cross-Req-17 reconciliation re-anchored to the active-core denominator), change `clarify-freeze-matrix-and-decouple-scale` design.md (Decision 2)

#### Scenario: Active FLOPs parity across baselines
- **WHEN** per-token active FLOPs are tabulated for each baseline
- **THEN** every MoE entry **admitting the parity reparameterization `d_ffn^Dense ≡ k · d_ffn^Expert`** equals the Dense baseline's per-token active FLOPs within the agreed accounting; entries that do not admit it (the deferred external QLoRA / GMoE checkpoints) MUST report their own stated reparameterization and MUST NOT be claimed at parity

#### Scenario: Routing overhead is reported separately
- **WHEN** the routing overhead is computed alongside the active-core FLOPs
- **THEN** `FLOPs_Routing` is reported as a standalone line item and MUST NOT enter the parity equation

#### Scenario: Topology (ii) is outside replacement parity
- **WHEN** a model uses optional topology (ii) (after-Dense-FFN)
- **THEN** its resident Dense FFN branch is excluded from the topology (i) 1:1 replacement parity contract; topology (i) remains the parity reference

<a id="req-20"></a>

### Requirement: Eight Geometric Quantification Metrics

The system MUST report eight metrics in two classes, each with a precise closed-form definition.

**Realtime Tier (computed every step)**
| Metric | Definition | Range / Notes |
|---|---|---|
| `L_sep` | `L_sep = (‖C^T C‖_F² − N_e) / (N_e · (N_e − 1))` (Frobenius form; equivalent `(2/(N_e(N_e−1))) · Σ_{i<j} (c_i^T c_j)²`) | References Req 12 (Loss Composition); positive scalar |
| `R_H` | `R_H = −(1 / ln N_e) · Σ_{i=1}^{N_e} f_i · ln f_i` | `f_i` = per-expert normalized routing fraction; `R_H ∈ [0, 1]` (1 = uniform, 0 = degenerate). **Windowing deferred**: this row's earlier text said `f_i` is taken "over a sliding window", but no window length is stated anywhere in the spec and `R_H(p)` takes a single distribution, so the window remains unimplemented by design rather than by omission — the same treatment `wayfinder` req-15 gives its Layer-2 deferral |
| `S_load` | `S_load = N_e · max_{1 ≤ i ≤ N_e} f_i` | `1` at perfect uniformity, `N_e` at full collapse to a single expert. Evaluated on a **single step**; like `R_H` it carries no window parameter, and unlike `UR` it never claimed one |
| `UR` | `UR = (1 / N_e) · Σ_{i=1}^{N_e} I[f_i > 0]` over the most recent W = 100 steps, where the indicator is evaluated on the **union** of the experts selected by any of those steps (not averaged per step) | fraction of experts actually selected at least once in the window; `UR = 1.0` under fully uniform routing and `UR = 1/N_e` when the window routes exclusively to a single expert |

**Offline Tier (computed during diagnostic runs, NOT every step)**
| Metric | Definition | Range / Notes |
|---|---|---|
| `SP_i` | `SP_i = (1 / ‖T_i‖₁) · Σ_{t ∈ T_i} c_i^T C_t`; aggregated `SP = mean({SP_i : ‖T_i‖₁ > 0})` (skip experts with empty `T_i`) | `T_i` = set of tokens routed to expert `i`. If `‖T_i‖₁ = 0`, `SP_i` is excluded; SP MUST NOT be reported as `0` |
| `D_chord` | `D_chord = (2 / (N_e(N_e−1))) · Σ_{i<j} √(2(1 − c_i^T c_j))` | mean spherical chord between off-diagonal centroid pairs; the identity `chord_ij = √(2 · versine_ij)` holds PER PAIR only (`versine_ij = 1 − c_i^T c_j`): the aggregate `D_chord` is the mean of the per-pair square roots and is NOT `√(2 · mean versine)` in general — same-configuration witness `C = [e_1, e_2, (e_1 + e_2)/√2]` (`d_c = 16`): `D_chord(C) = 0.98165` against `√(2 · mean_{i<j} versine_ij) = 1.02820`, gap `0.046549`; the two coincide only where Jensen is an equality, e.g. the orthonormal basis where both equal `√2`) |
<a id="req-20-mci"></a>
| `MCI` | `MCI = 1 / (d_c · Σ_{j=1}^{d_c} λ̃_j²)`, with `λ_j` the eigenvalues of the **uncentered** second moment `M = (1 / \|T\|) · Σ_{t ∈ T} C_t C_tᵀ` over the routed-token signature set `T`, and `λ̃_j = λ_j / Σ_r λ_r` (normalized eigenvalue of `M`) | effective-dimensionality fraction; replaces CV (whose lower bound `1/d_c` on `S^{d_c−1}` made the original `< 0.05` health target unreachable — see `wayfinder/tickets/A8-2.md`). The centered-covariance reading has its `(1/d_c, 1]` upper endpoint unreachable at `\|T\| = d_c`; this Requirement uses the **uncentered** second moment so that both endpoints of the declared range are attainable. `MCI ∈ [1/d_c, 1]` (closed range); `MCI = 1.0` when `M` is proportional to identity (uniform token-distribution across the `d_c` basis), `MCI = 1/d_c` when `M` is rank-1 |
| `CG` | `CG = ‖∇_{W^{K, V, b}} L_total‖₂` | debug-only stability probe; non-negative; MUST NOT enter quality acceptance |

<a id="req-20-source"></a>
**Source:** `wayfinder/tickets/A8-2.md`, change `fix-openspec-doc-bugs` design.md (Decision 8), change `fix-math-consistency-audit-2026-08` design.md (Decision 5)

#### Scenario: Realtime vs offline classification
- **WHEN** metrics are reported
- **THEN** `L_sep`, `R_H`, `S_load`, `UR` are available every step; `SP`, `D_chord`, `MCI`, `CG` are computed offline

#### Scenario: L_sep Frobenius consistency
- **WHEN** `L_sep` from the metrics module is compared to `L_sep` from the loss module under the same `c_centroids`
- **THEN** the two values are equal within `1e-6`

#### Scenario: Dead-expert SP is undefined
- **WHEN** an expert `i` has `‖T_i‖₁ = 0` in the current offline window
- **THEN** `SP_i` is reported as `undefined` (e.g. `NaN` with a `dead=True` flag, or omitted), NOT as `0.0`; the aggregated `SP` excludes this expert

#### Scenario: R_H is bounded
- **WHEN** `R_H(p)` is computed for any probability vector `p` over `N_e` experts
- **THEN** `R_H ∈ [0, 1]` within `1e-6`

#### Scenario: SP closed-form on orthonormal-aligned inputs
- **WHEN** `SP(orthonormal_centroids, assignments, signatures)` is called with every assigned token's signature exactly aligned with its centroid (`C_t = c_{a(t)}` for all `t ∈ T_i`)
- **THEN** the aggregated `SP = mean({SP_i : ‖T_i‖₁ > 0})` equals `1.0` within `abs=1e-6` (each `SP_i = c_i^T c_i = 1`)

#### Scenario: SP closed-form on 60° offset
- **WHEN** `SP` is called with every assigned token's signature at `60°` from its centroid (`c_i^T C_t = cos 60° = 0.5` for all `t ∈ T_i`)
- **THEN** the aggregated `SP` equals `0.5` within `abs=1e-6`

#### Scenario: SP range bound
- **WHEN** `SP(any_centroids, any_assignments, any_signatures)` is called
- **THEN** `-1 - 1e-6 ≤ SP ≤ 1 + 1e-6` (cosine-kernel range, exact up to FP error; SP negative when most signatures lie on the antipodal side of their centroid)

#### Scenario: D_chord closed-form on orthonormal basis
- **WHEN** `D_chord(c_centroids)` is called with `centroids ∈ R^{N_e × d_c}` forming an orthonormal subset (e.g. first `d_c` rows of `I_{d_c}` when `N_e = d_c`)
- **THEN** the result equals `sqrt(2)` within `abs=1e-6` (mean of `√(2·1)` over `c_i^T c_j = 0` pairs)

#### Scenario: MCI closed-form on uniform token distribution
- **WHEN** `MCI(token_signatures)` is called with `|T| = d_c · k` signatures, each `e_j ∈ R^{d_c}` (the `d_c` standard basis vectors) represented exactly `k` times (so the uncentered second moment `M = (1/|T|) · Σ_t C_t C_tᵀ = I/d_c` exactly)
- **THEN** the result equals `1.0` exactly within `abs=1e-12` (every dimension equally active ⇒ `Σλ̃² = 1/d_c` ⇒ `MCI = 1/(d_c · 1/d_c) = 1.0`)

#### Scenario: MCI closed-form on rank-1 token distribution
- **WHEN** `MCI(token_signatures)` is called with all `|T|` signatures equal to the same unit vector `e_1` (so `M = e_1 e_1ᵀ` is rank-1 with eigenvalues `{1, 0, ..., 0}`)
- **THEN** the result equals `1/d_c` exactly within `abs=1e-12` (one dimension active ⇒ `Σλ̃² = 1` ⇒ `MCI = 1/d_c` — the lower endpoint of the declared `[1/d_c, 1]` range, attained)

#### Scenario: CG zero-gradient invariance
- **WHEN** `CG(zero_grad)` is called with all-zero input gradient
- **THEN** the result equals `0.0` exactly within `abs=1e-12` (L2 norm of the zero vector is zero)

#### Scenario: CG positive homogeneity
- **WHEN** `CG(g)` and `CG(2·g)` are both evaluated for any non-zero gradient `g`
- **THEN** `|CG(2·g) − 2·CG(g)| < 1e-6` (L2 norm is positively homogeneous of degree 1)

#### Scenario: UR window, axis semantics and closed form
- **WHEN** `UR(f_per_expert)` is called with a history of `T` per-expert routing
  vectors, given either as a list of `T` tensors of shape `(N_e,)` or as a single
  tensor of shape `(T, N_e)`
- **THEN** only the most recent `W = 100` entries of the **time axis** are reduced
  (list index for the list form, axis 0 for the tensor form), so a 200-step history
  and its trailing 100 steps MUST give the same value; and the reduction is the
  **union** over the window, i.e. `UR = (1 / N_e) · |{i : f_{t,i} > 0 for some t in
  the window}|` — **not** the mean of the per-step fractions. Rationale: the
  indicator is indexed by expert alone and the row's gloss is a fraction *of
  experts*; averaging per step would make the same expression two different
  quantities for `T = 1` versus `T > 1`.
- **AND** for a single step `f ∈ R^{N_e}` (the `T = 1` special case) `UR` equals
  the number of strictly-positive entries divided by `N_e`; with exactly 3 of
  `N_e = 16` experts active this is `3/16 = 0.1875` (float closed form, MUST be
  pinned with `pytest.approx(3/16, abs=1e-9)`)
- **AND** an input whose active-expert set is constant across the window MUST NOT
  distinguish the two aggregations — with 8 single-expert steps cycling over 4
  distinct experts the union reading gives `4/16 = 0.25` while the per-step-mean
  reading gives `1/16 = 0.0625`; the difference is observable only when the active
  set varies **within** the window

#### Scenario: UR rejects inputs with no time axis
- **WHEN** `UR` is called with a 0-dim tensor, or with a tensor of `ndim ≥ 3` such
  as the `(B, N, N_e)` batched routing tensor that req-28 lists as canonical for
  `f_per_expert`
- **THEN** it raises `ValueError` naming the required shapes. A `(B, N, N_e)` input
  has **no** step axis — each `B × N` element is a token, not a step — so reducing
  its axis 0 would silently drop whole batch rows rather than truncate a history.
  Callers MUST reduce over tokens first and pass `(T, N_e)`

#### Scenario: req-20 is the single canonical source for the MCI closed form

- **WHEN** `MCI(token_signatures)` is implemented per `#req-20-mci`
- **THEN** the implementation uses `M = (1/|T|) · Σ C_t C_t^T` uncentered second moment (NOT centered covariance, NOT convex hull radius), with eigenvalues `λ_j` extracted from `M`, normalized to `λ̃_j = λ_j / Σ_r λ_r`, and the result is `1 / (d_c · Σ λ̃_j²)`
- **AND** the result lies in `MCI ∈ [1/d_c, 1]` closed range with both endpoints attainable, guarded by the two `MCI closed-form` Scenarios above at `abs=1e-12`
- **AND** no other Requirement restates this closed form: a Requirement that points at this one MUST reference `#req-20-mci` rather than a line number or a verbatim copy, so that editing this Requirement cannot invalidate a pointer elsewhere

#### Scenario: all-dead window makes the aggregated SP undefined
- **WHEN** EVERY expert `i` has `‖T_i‖₁ = 0` in the current offline window, so the surviving set `{SP_i : ‖T_i‖₁ > 0}` is empty (`mean(∅)` is undefined)
- **THEN** the aggregated `SP` is reported as `undefined` — encoded as `NaN` — and MUST NOT be reported as `0.0`

#### Scenario: a live measurement of exactly 0.0 exists, so 0.0 is not available as a sentinel
- **WHEN** per-token alignment terms `c_i^T C_t` cancel exactly within each live expert (e.g. `+0.6` and `−0.6` in equal number, which IEEE-754 evaluates to exactly `0.0`), and every expert is live
- **THEN** the aggregated `SP` is exactly `0.0` — a legitimate, bit-exact measurement — which is precisely why `0.0` MUST NOT double as the all-dead sentinel

#### Scenario: all-dead sentinel is distinguishable from a live zero
- **WHEN** the aggregated `SP` of an all-dead window is bit-compared (`torch.equal`) against a live window whose per-token alignment terms cancel exactly, so that the live aggregated `SP` is exactly `0.0`
- **THEN** the two results MUST NOT compare equal: the all-dead result MUST be `NaN`, never a `0.0` sentinel

#### Scenario: an empty signature set takes the same undefined path
- **WHEN** the offline signature set itself is empty (`|T| = 0`), so every per-expert token count `n_i` is `0`
- **THEN** the aggregated `SP` is `NaN` under the same contract as the all-dead case above, NOT `0.0`

#### Scenario: the SP range bound is asserted only for finite results
- **WHEN** `SP(any_centroids, any_assignments, any_signatures)` returns a finite value
- **THEN** `-1 - 1e-6 ≤ SP ≤ 1 + 1e-6` holds; and when the same call returns the `NaN` sentinel (every expert dead) the range assertion is NOT applicable and MUST NOT be read as violated — the `NaN` sentinel lies, by convention, OUTSIDE the declared range `SP ∈ [-1, 1]`, and MUST NOT participate in any downstream aggregation or comparison

#### Scenario: NaN is not clamped into the range
- **WHEN** the aggregated `SP` is `NaN` and a downstream step would clamp, average or threshold it
- **THEN** that step MUST NOT substitute `0.0` or any in-range value; the `NaN` MUST propagate unchanged or be filtered by an explicit caller decision

<a id="req-35"></a>

### Requirement: CG n=1 boundary behavior

The `CG = ‖∇_{W^{K, V, b}} L_total‖₂` metric MUST satisfy the L2-norm identity at the `n=1` boundary: for any single-element gradient tensor `g` with `‖g‖₂ = |g.item()|`. When `g.numel() == 1`, the metric MUST return `abs(g.item())` (no special-case branch — the L2 norm definition handles it directly). The behavior is dimension-agnostic: `g` may be 1D, 2D, or N-D so long as `g.numel() == 1`.

**Source:** `wayfinder/tickets/A8-2.md` (Eight Metrics design lineage — `CG = ‖∇_{W^{K, V, b}} L_total‖₂` defined as debug-only stability probe in the Eight Metrics table); `openspec/specs/wayfinder/spec.md` Req 20 (CG) (parent requirement anchor — the top-level Eight Metrics definition the new boundary Scenarios extend); `tests/test_metrics.py::test_cg_n_eq_1_returns_magnitude` (assertion anchor — closed-form L2-norm guard for `numel()==1` inputs covering 1D and multi-dim); `CLAUDE.md §2` 真相源层级 (`spec > wayfinder > code` — 想修改 DecompMoE 行为,先改 OpenSpec spec); `/code-review max` LOW 7 (audit trigger — CRIT-3 fix in `change 2026-09-05-fix-metrics-cg-closed-form` silently changed CG behavior at `n=1` from `0.0` mean-pairwise to `abs(value)` L2 norm; the new behavior is mathematically correct but the boundary was never documented in the active spec).

#### Scenario: CG n=1 positive value
- **WHEN** `CG(torch.tensor([5.0]))` is called with a single-element positive 1D tensor
- **THEN** the result equals `5.0` exactly within `abs=1e-12` (L2 norm of `[5.0]` is `5.0`)

#### Scenario: CG n=1 negative value
- **WHEN** `CG(torch.tensor([-5.0]))` is called with a single-element negative 1D tensor
- **THEN** the result equals `5.0` exactly within `abs=1e-12` (L2 norm is magnitude-invariant)

#### Scenario: CG n=1 zero value
- **WHEN** `CG(torch.tensor([0.0]))` is called with a single-element zero 1D tensor
- **THEN** the result equals `0.0` exactly within `abs=1e-12` (L2 norm of `[0.0]` is `0.0`)

#### Scenario: CG n=1 multi-dim numel==1
- **WHEN** `CG(torch.tensor([[5.0]]))` or `CG(torch.tensor([[[-5.0]]]))` is called with a multi-dimensional tensor whose `numel()` equals `1`
- **THEN** the result equals the absolute value of the sole element (`5.0` or `-5.0` → `5.0`) exactly within `abs=1e-12` (L2 norm is dimension-agnostic when `numel()==1`)

<a id="req-25"></a>

### Requirement: Six-Module Visualization Toolchain

The system MUST provide a production-ready visualization toolchain with six modules: 3D PCA scatter (fixed camera angles 25°/135°);` `D_c` heatmap with Optimal Leaf Ordering;` 2D Voronoi tessellation with elliptical β fitting;` trajectory animation with fixed `W_PCA` across frames;` TensorBoard dashboard;` and PlantUML diagram documentation. The implementation stack MUST be `matplotlib`, `scikit-learn`, `scipy`, `imageio`, `tensorboard`, and `plantuml`.

**Source:** `wayfinder/tickets/A8-3.md`

#### Scenario: Toolchain completeness
- **WHEN** an experimenter needs to inspect a trained model
- **THEN** each of the six modules is available without bespoke scripting beyond their public APIs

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
- If the unnormalized candidate `u_i` satisfies `‖u_i‖₂ < 10⁻⁹` (degenerate isotropic collapse from the spherical EMA), the implementation MUST fall back to the previous centroid `c_i^(t+1) = c_i^(t)` to prevent NaN propagation and preserve the geometric boundedness of `logit = β · (C^T c − 1) ∈ [−2β, 0]`. The hard guarantee `‖c_i‖₂ = 1` is required by Req 7 (Isotropic Squared-Chord Distance And Bounded Beta) (`d ∈ [0, 2]`, `‖∂logit/∂C‖ ≤ β_max = 32`).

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

<a id="req-24"></a>

### Requirement: Beta Parameterization Space vs Operational Domain

The system MUST maintain a clean separation between two domains: the **parameterization space** (`β^param(γ) = 0.1 + 31.9 · σ(γ)`, theoretical interval `[0.1, 32]`) and the **operational domain** (per-phase effective `β^eff`). `β_min = 0.1` exists in parameterization space to keep `σ'(γ)` non-degenerate in the cold-start region (e.g., `γ_init ≈ −3.5` gives `β_0 ≈ 1.035` with healthy gradient `σ'(−3.5) ≈ 0.02845`, verified at 50-digit mpmath precision `σ'(−3.5) = 0.0284530238797355598396878271273`; lowering the floor to `1.0` (i.e., switching to the counterfactual parameterization `β = 1.0 + 31.0 · σ(γ)`) would require `γ_init ≈ −6.7835`, with `σ'(-6.7835) ≈ 1.130e-3`, a 25× gradient starvation). The operational floor `1.0` is independent and exists to prevent routing resonance at runtime.

**Canonical `gamma` shape and helper boundary**: the learnable inverse-temperature parameter is the per-expert vector `gamma ∈ R^{N_e}` (one scalar `gamma_i` per expert; MVP `N_e = 16`), and the per-expert temperature is `β_i = β^param(gamma_i) = 0.1 + 31.9 · σ(gamma_i)` elementwise. The scalar reset helper `gamma_reset_for_phase2()` returns `0.0` broadcast elementwise to all `gamma_i`. `gamma_reset_for_phase4(beta_p3: float = 16.0) -> float` is the raw scalar inverse primitive with strict domain `1 < beta_p3 < 32` (out-of-domain, including `NaN` and `±inf`, raises `ValueError`); the Phase 3 → 4 transition caller first validates that every per-expert `β_{p3,i}` is finite (rejecting `NaN`/`±inf` with `ValueError`), clamps each finite component to `[1 + ε, 32 − ε]` with `ε = 1e-6`, and then applies the closed form elementwise to produce the `(N_e,)` vector `γ'_i`; no new public helper is introduced. `schedule.py::beta_effective(gamma_p: float, phase, step)` is a **non-differentiable schedule-layer scalar helper**: it casts through `float()`/`torch.as_tensor`, which severs the autograd graph, so it MUST NOT be used in forward/backward computation requiring gradients; differentiable forward/backward uses `decompmoe.beta.inverse_temperature(gamma)` (Phases 2–3) or `phase4_inverse_temperature(gamma)` (Phase 4) on the `(N_e,)` vector, composed with the scalar `phase_beta_max(phase, step)` clamp. The per-phase formulas below are written in scalar form and apply elementwise per expert `i`. **Hand-off note**: no routing/gating forward producer exists in `src/` for the per-expert `gamma` vector (formalize-only, `CLAUDE.md` §7); `beta_effective` is the only schedule-layer producer (scalar oracle), while the differentiable per-expert path binds the downstream routing implementation.

Per-phase effective `β^eff`:

- Phase 1: `β^eff = 1.0` (fixed, regardless of `γ`).
- Phase 2–3: `β^eff = Clamp(β^param(γ), 1.0, β_max(t))` where `β_max(t)` is the phase schedule (`1.0 → 4.0` Phase 2, `4.0 → 16.0` Phase 3).
- Phase 4: `β^eff = 1 + 31.0 · σ(γ')` — continuous reparameterization. On Phase 4 entry, for each expert `i`, `γ` is reset from that slot's Phase-3 exit `β_{p3,i}` by rejecting non-finite values with `ValueError`, clamping finite values to `[1 + ε, 32 − ε]` with `ε = 1e-6`, and setting `γ'_i = ln((β̃_{p3,i} − 1)/(32 − β̃_{p3,i}))`; `β^eff` is continuous up to the `ε` floor at `β_{p3,i} = 1.0`, and AdamW momentum for `γ` is reset. This avoids the hard-clamp gradient-zero trap at the `[1.0, 32.0]` box boundary.

**Source:** `wayfinder/tickets/A4-1.md`, `wayfinder/tickets/A6b-1.md`, change `2026-09-28-fix-a2-a3-a4-residual-precision-claims` design.md (Decision 3 — counterfactual `γ_init` last-digit rounding correction; exact 50-digit mpmath value `−6.783545399795103364342` derived from `β_0 = 0.1 + 31.9·σ(−3.5) = 1.035060160968266571803`), change `2026-10-04-phase2-gamma-reset-ramp-closure` design.md (Decision 1 — Phase-2 entry γ reset and the Phase-2/3 gradient-path boundary; the two added Scenarios), change `specify-phase-lifecycle-and-param-groups` design.md (Decision 3), change `specify-expert-lifecycle-and-precision` design.md (Decisions 1–4), change `fix-phase3-beta-learning-and-phase4-reset` design.md (Decisions 1, 2)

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

- **WHEN** `β^eff` is evaluated at the Phase-2 entry γ reset value `gamma_reset_for_phase2() = 0.0`, for `phase = 2` and `step` swept over the Phase-2 window `[6_000, 26_000)`
- **THEN** in the declared **float32 operational frame** — the frame the implementation runs in, because `torch.as_tensor(<python float>)` adopts the torch default float dtype and the clamp's `max` scalar is therefore cast to float32 before it saturates — the result MUST be **bit-identical** to `torch.tensor(phase_beta_max(phase, step), dtype=torch.float32)`. This is the saturated-branch identity: the clamp returns its upper bound, so the exact-arithmetic equality `β^eff ≡ phase_beta_max` holds by construction
- **AND** the reset value MUST keep that saturation **strict within the same frame**: `float32(β^param(0)) = 16.0499992 > float32(phase_beta_max(3, 55_999)) = 15.9996004`, i.e. margin `0.0503988` in the float32 frame (`0.0504` in exact arithmetic). The exact saturation threshold is `γ* = logit(σ(γ*))`, where `σ(γ*) = (cap − 0.1)/31.9 = 0.498420062695924765` with `cap = phase_beta_max(3, 55_999) = 15.9996` — hence `γ* = −0.0063197702502534928936` in exact arithmetic (`−0.006319770250253427` in float64 — the reading of `logit((cap − 0.1)/31.9)` at the implementation's `cap = phase_beta_max(3, 55_999)`, which is `15.999600000000001`; at the decimal literal `15.9996` the same recipe gives `−0.006319770250253539`, so the frame MUST name which cap it evaluated) — whose margin is `≈ 0` **by construction**: it is the boundary itself, not a safe operating point. The rounded literal `−0.006318` does saturate, but only by `1.41e-5` **in β-space** (exact arithmetic; `1.34e-5` in the float32 frame), while the **γ-space** gap is `1.7702503e-06`, so `0.0` is the boundary-robust choice by a factor of `≈ 3570` in exact arithmetic (the earlier `≈ 3574` came from feeding the already-rounded `1.41e-5` back into the ratio). Note that the *derivation* `logit(0.498420) = −0.0063200210364567038` overshoots into a **negative** margin of `−2.507862e-07` relative to `γ*` and does not saturate at all: any γ at or below it violates this clause. This γ* comparison is a **parameterization-space reference fact only** (evaluated at the unfrozen value `γ = 0` against the Phase-3 exit cap to show the margin exceeds every phase-2/3 cap); it is NOT a Phase-3 operational saturation contract — Phase-3 entry resets normal slots to `γ_p3_init` per Req 7 (Isotropic Squared-Chord Distance And Bounded Beta) Invariant 3, and Req 14 (Five-Phase Time-Driven Schedule) governs the operational gradient.
- **AND** the offset between the float32 result and the float64-computed `phase_beta_max` is **representation error only**, measured max `4.10e-7` over the same sweep (≈ half-ulp at 16). It is **documentation, NOT a test tolerance**
- **AND** the equality MUST **NOT** be restated as a bare `==` against a float64-computed `phase_beta_max`: such a form is unsatisfiable by construction and, read as a guard, looks stricter while being weaker. This follows the `decompmoe-skeleton` req-19 display-form precedent (a "equals 1.0" claim degraded from exact equality to a provable bound, with an explicit prohibition on restating it as bare `==`) and governance req-gov-1 §2
- **AND** the lower clamp MUST NOT engage in Phase 2 — the prior behaviour pinned `β^eff` at `1.035` from step `6_233` onward (because `phase_step_frozen_names(2)` includes `gamma`, so `γ` was frozen at `γ_init` and `β^param ≡ 1.035060`), which violated Req 14 (Five-Phase Time-Driven Schedule)'s `1.0 → 4.0` ramp; the arrival step of any `β^param`-driven traversal MUST NOT be relied upon, because it is not determined by this spec — it depends on the learning rate and other unpinned optimizer settings

#### Scenario: Phase-2 resurrection reopens the Phase-3 γ gradient for its two slots

- **WHEN** `γ` is a tensor with `requires_grad = True`, and `β^eff` is composed as the constant `1.0` for phase 1, as `Clamp(inverse_temperature(γ), 1.0, phase_beta_max(phase, step))` for phases 2–3, or as `phase4_inverse_temperature(γ)` for phase 4
- **THEN** `∂β^eff/∂γ ≡ 0` for phase 1 (constant function `1.0`) and for phases 2–3 when `β^param(γ)` lies strictly above the upper clamp `phase_beta_max(phase, step)` (upper-clamp saturation at `cap(step)`); at Phase-3 entry every slot with `β^param > 4.0` is reset to `γ_p3_init = ln(3.9/28.0) ≈ −1.971228` (`β^param = 4.0`), so the normal slot starts on the Phase-3 start cap (`β^param = 4.0`) with `∂β^eff/∂γ = 31.9·σ'(γ_p3_init) = 3.42319749216301... > 0`, relying at equality with `phase_beta_max(3, 26_000)` on PyTorch's clamp boundary subgradient convention; for a slot whose `γ` was hard-written by a Phase-2 resurrection to `γ = logit((τ − 0.1)/31.9)` with `τ = max(1.0, 0.85·β^eff_{j*}) ≤ max(1.0, 0.85·phase_beta_max(2, step)) < phase_beta_max(3, step)`, at Phase-3 entry `β^param(γ) = τ ≥ 1.0` (`τ = 1.0` is on the lower-clamp boundary) is unsaturated, `β^eff = τ` does not follow the `4.0 → 16.0` ramp, and for any point on the closed active face `1.0 ≤ β^param(γ) ≤ phase_beta_max(phase, step)` the gradient is `∂β^eff/∂γ = 31.9·σ'(γ) > 0` (AdamW may subsequently train these slots; saturation sets the gradient to zero only when `β^param` lies strictly above the upper clamp, with endpoint equality relying on PyTorch's clamp boundary subgradient convention)
- **AND** for Phase 4 at the reset point `γ' = ln(15/16)`, `σ(γ') = 15/31` and `σ'(γ') = (15/31)(16/31) = 240/961`, so `∂β^eff/∂γ' = 31 · σ'(γ') = 240/31 ≈ 7.7419355`
- **AND** the three gradient quantities MUST NOT be conflated: `7.75 = 31·σ'(0)` is the **upper bound at `γ' = 0`** (exported as `MAX_GRAD_PER_GAMMA_PHASE4 / 2`); `240/31` is the **slope at the reset point**; `0.9077 = 31.9·σ'(−3.5)` is a **parameterization-space** quantity at `γ_init` and is NOT an operational-domain value
- **AND** the schedule-layer helper `beta_effective` MUST keep taking `gamma_p: float` and returning a leaf tensor (`requires_grad = False`, `grad_fn = None`) — the differentiable primitives remain `inverse_temperature` and `phase4_inverse_temperature` in `decompmoe/beta.py`

#### Scenario: `gamma` is a per-expert vector and `beta_effective` is a non-differentiable scalar helper
- **WHEN** the learnable inverse-temperature parameter `gamma` has canonical shape `(N_e,) = (16,)` and `beta.inverse_temperature(gamma)` is evaluated, versus `schedule.beta_effective(gamma_p: float, phase, step)` called with a scalar
- **THEN** `inverse_temperature(gamma)` returns a `(N_e,)` per-expert `β_i` vector differentiable w.r.t. `gamma`; `beta_effective` takes `gamma_p: float`, returns a leaf tensor with `requires_grad = False` and `grad_fn = None`, and MUST NOT be used for forward/backward gradients (the graph is severed by `float()`); the per-expert operational path composes `inverse_temperature(gamma_i)` with the scalar `phase_beta_max(phase, step)` cap
<a id="req-27"></a>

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

**Parameter groups and weight-decay exemptions**: AdamW parameter groups MUST be formed as follows: (i) **no-decay group** — `weight_decay = 0.0` — contains `gamma` (the β parameterization parameter), `rmsnorm_gain` (the RMSNorm per-channel gain, distinct from `gamma`), and every bias parameter (including `proj_b`; attention projections have no bias per Req 11 `#req-11` assumption 3); (ii) **decay group** — AdamW's normal `weight_decay` — contains the remaining matrix parameters: expert `W_g/W_u/W_d`, attention `W^{Q,K,V,O}`, router `proj_W_K/proj_W_V`, and embedding/head weights when present; (iii) `c_i` is excluded from AdamW entirely (hence naturally weight-decay exempt). The numeric values of `lr`, warmup, cosine schedule, and the `weight_decay` coefficient are intentionally NOT pinned by this spec (for decay-group parameters); only the grouping/exemption semantics are normative. `gamma` is in the no-decay group (`weight_decay = 0.0`) and its dynamics do not depend on the decay coefficient. **Hand-off note**: no optimizer-construction or training-loop producer exists in `src/` (formalize-only, `CLAUDE.md` §7); this clause binds the downstream training loop, including the Phase-4 `c_i` exclusion, the post-step `c_i.grad = None` clearing, and the γ-only AdamW reset scope.

**Optimizer scope and resource-constraint boundary**: This Requirement pins only optimizer algorithm and parameter-group semantics (`gamma` / `rmsnorm_gain` / biases in the no-decay group, `c_i` absent from AdamW, `gamma`-only momentum reset, and AdamW for the remaining matrices). It does NOT require or forbid implementation-level resource choices such as 8-bit AdamW states, gradient/activation checkpointing, or a specific GPU memory budget; those belong to the external concrete training-experiment configuration and MUST NOT be written into this architecture spec as normative requirements or used to override the architectural contracts of `Req 3` `#req-3`, `Req 11` `#req-11`, `Req 13` `#req-13`, `Req 14` `#req-14`, `Req 19` `#req-19`, or `Req 21` `#req-21`.

**Source:** `wayfinder/tickets/A6b-1.md` (historical, phase freeze rule per phase; Driver/Gradient channel structure for this freeze added by `fix-openspec-doc-bugs` Decision 2), change `fix-openspec-doc-bugs` design.md (Decision 2), change `specify-phase-lifecycle-and-param-groups` design.md (Decisions 2, 4), change `fix-phase3-beta-learning-and-phase4-reset` design.md (Decision 3), change `clarify-freeze-matrix-and-decouple-scale` design.md (Decision 4)

#### Scenario: Driver Channel Active during Gradient Channel Frozen
- **WHEN** training is in Phase 1, 2, or 3 with the gradient channel Frozen for `c_i`
- **THEN** the driver channel updates `c_i` per the table above; `c_i.requires_grad = False`; `c_i` is NOT in the AdamW parameter group; the empty-cell and spherical re-projection invariants (Reqs above) hold

#### Scenario: Phase 4 switches Gradient Channel to Active
- **WHEN** training enters Phase 4
- **THEN** `c_i.requires_grad = True` only as a gradient source; `c_i` is NOT registered in the AdamW parameter group; `c_i` is updated exactly once per step by `CentroidDriver(PROJECTED_SGD).step(...)`; after that call `c_i.grad = None`; only `gamma`'s AdamW momentum state (`exp_avg`/`exp_avg_sq`/`step`) is reset; `gamma` is reset per expert to `γ'_i = ln((β̃_{p3,i} − 1)/(32 − β̃_{p3,i}))` with non-finite rejection and `[1 + ε, 32 − ε]` clamping (`wayfinder` Req 14 (Five-Phase Time-Driven Schedule))

#### Scenario: weight-decay groups and `c_i` exclusion
- **WHEN** the AdamW parameter groups are constructed
- **THEN** `gamma`, `rmsnorm_gain`, and every bias (including `proj_b`) have `weight_decay = 0.0`; `c_i` is absent from AdamW entirely; remaining matrix parameters (`W_g/W_u/W_d`, `W^{Q,K,V,O}`, `proj_W_K/proj_W_V`, embedding/head) are in the normal decay group; no specific `lr`/warmup/cosine/`weight_decay` numeric value is pinned by this spec

#### Scenario: Optimizer scope excludes resource-specific implementation choices
- **WHEN** an experiment uses 8-bit AdamW states, activation checkpointing, or a particular GPU memory budget
- **THEN** those choices are experiment-configuration concerns and do not alter the optimizer algorithm/parameter-group semantics pinned by this Requirement or the architectural requirements `Req 3` `#req-3`, `Req 11` `#req-11`, `Req 13` `#req-13`, `Req 14` `#req-14`, `Req 19` `#req-19`, or `Req 21` `#req-21`

<a id="req-26"></a>

### Requirement: Operational Domain γ' Reset Closed-Form Worked Example

On entering Phase 4, the system MUST reset `γ` to `γ' = ln((β_{p3} − 1) / (32 − β_{p3}))` so that `β^eff` is continuous at the Phase 3 → 4 boundary. Here the closed form is the raw scalar primitive applied to a finite, clamped component; the per-expert bulk transition MUST first reject non-finite `β_{p3,i}` (`NaN`, `±inf`) with `ValueError` and clamp finite components to `[1 + ε, 32 − ε]` (`ε = 1e-6`) per Req 7 (Isotropic Squared-Chord Distance And Bounded Beta) Invariant 3 and Req 24 (Beta Parameterization Space vs Operational Domain). The worked example for `β_{p3} = 16.0` MUST evaluate to `γ' = ln(15/16) ≈ −0.0645385...`. AdamW momentum state for `gamma` only — the `exp_avg`, `exp_avg_sq`, and `step` slots — MUST be reset on the same boundary; every other parameter's AdamW buffers MUST remain untouched. The closed form is pinned: `gamma_reset_for_phase4(16.0) ≈ −0.06454`, stated at 5-decimal display precision and therefore guarded by the exact rounding assertion `round(gamma_reset_for_phase4(16.0), 5) == -0.06454`. A 5-decimal display literal MUST NOT be pinned by a tolerance wider than its own half-unit `5e-6`; the previous `abs=1e-4` was `20 ×` that half-unit and admitted any γ-reset wrong by up to `0.15%` relative, which `governance` req-gov-1 obligation 2 forbids under either the display-literal or the float-closed-form reading. (References Req 7 (Isotropic Squared-Chord Distance And Bounded Beta) Invariant 3 / Req 24 (Beta Parameterization Space vs Operational Domain).)

**Hand-off note**: no optimizer-state container exists in `src/` (formalize-only, `CLAUDE.md` §7); the γ-only `exp_avg`/`exp_avg_sq`/`step` reset binds the downstream training loop.

**Source:** `wayfinder/tickets/A4-1.md` (historical, γ parameterization origin: `β_min + (β_max−β_min)·σ(γ)`), `wayfinder/tickets/A6b-2.md` (historical, phase-boundary optimizer state policy); change `fix-math-consistency-audit-2026-08` design.md (Decision 2 — closed-form `γ' = ln((β_{p3}−1)/(32−β_{p3}))` added by this change), change `specify-phase-lifecycle-and-param-groups` design.md (Decision 1)

#### Scenario: gamma reset is a real root of the boundary continuity equation

- **WHEN** the schedule enters Phase 4 with `β_{p3} = 16.0`
- **THEN** `γ' = ln((16 − 1) / (32 − 16)) = ln(15/16) ≈ −0.0645385...` and the resulting `β^eff(Phase 4, t=0) = 1 + 31 · σ(γ') = 16.0` exactly (continuity at the boundary); only `gamma`'s AdamW state (`exp_avg`, `exp_avg_sq`, `step`) is reset, and every other parameter's AdamW buffers remain untouched

<a id="req-33"></a>

### Requirement: Phase 2 β Box Equality

The operational `β_max(t)` box for Phase 2 MUST be `(1.0, 4.0)`, NOT `(1.0, 32.0)`. The Phase 3 box MUST be `(4.0, 16.0)` (unchanged from prior revisions). The configuration-layer API `phase_beta_box(phase: int) -> tuple[float, float]` MUST return these values verbatim, and MUST NOT fall through to a default `(1.0, 32.0)` for Phase 2. The schedule-time-varying API `phase_beta_max(phase, step)` MUST return the time-varying upper bound `β_max(t)` that ramps `1.0 → 4.0` across Phase 2 and `4.0 → 16.0` across Phase 3 (linear in step between box endpoints), distinct from the static `phase_beta_box(phase).hi`. (References Req 14 (Five-Phase Time-Driven Schedule).)

**Source:** `wayfinder/tickets/A6b-1.md` (historical, A6b-1 phase-ramp design intent (1.0→4.0 Phase 2, 4.0→16.0 Phase 3); `phase_beta_box` tuple-return API + exact-equal Scenario added by `fix-math-consistency-audit-2026-08` Decision 3), change `fix-math-consistency-audit-2026-08` design.md (Decision 3)

#### Scenario: phase_beta_box returns the per-phase box, not the global [1, 32]
- **WHEN** `phase_beta_box(2)` is called
- **THEN** the result equals `(1.0, 4.0)` exactly
- **AND WHEN** `phase_beta_box(3)` is called
- **THEN** the result equals `(4.0, 16.0)` exactly

#### Scenario: phase_beta_max is time-varying with pinned linear convention
- **WHEN** `phase_beta_max(2, step)` is evaluated under the **pinned** linear-interpolation convention `phase_beta_max(phase, step) = box(phase).lo + (box(phase).hi − box(phase).lo) · (step − phase_start) / (phase_end − phase_start)` with `phase_end` exclusive (Phase 2 range `[6_000, 26_000)`, Phase 3 range `[26_000, 56_000)`)
- **THEN** the exact-value assertions at canonical step positions hold: `phase_beta_max(2, 6_000) == 1.0` (boundary start), `phase_beta_max(2, 16_000) == 2.5` (midpoint: `1 + 3·10_000/20_000`), `phase_beta_max(3, 26_000) == 4.0` (Phase 3 boundary start = box(3).lo), `phase_beta_max(3, 41_000) == 10.0` (midpoint: `4 + 12·15_000/30_000`) — all within `abs=1e-9`

---

<a id="req-28"></a>

### Requirement: Resurrection Perturbation Per-Expert Contract

The Dead Expert Splitting Resurrection pathway (Req 13 (Numerical Safeguards)) MUST perturb the **single cloned expert** (centroid and/or expert weights) — not the per-expert routing frequency vector `f_per_expert`. The perturbation API `resurrection_perturb_distribution(f_per_expert, target_idx, eps_std=0.05, *, dim: int | None = None)` MUST accept `f_per_expert` as the leading positional argument with **shape `(..., N_e)`** — the trailing axis MUST equal `N_e` and leading dims are arbitrary (canonical call sites pass `(N_e,)`, `(T, N_e)`, or `(B, N, N_e)` matching the per-expert routing-frequency convention used by `decompmoe.loss` and `decompmoe.metrics`). Layer 1 shape enforcement (primitive-side, at this primitive): `f_per_expert.ndim ≥ 1` so the primitive cannot silently receive a 0-D scalar. Layer 2 wrapper-side enforcement (trailing-axis = `cfg.N_e` pair-check, enforced at the canonical call site `resurrect_expert`) is described in Req 32 (Resurrection Perturbation Per-Expert Contract — Single-Event Wrapper). `target_idx` is a positional integer naming the expert slot the perturbation is attributed to, and the primitive MUST NOT consume it (it does not select which expert to perturb — the caller's `target_idx` value carries no behavioural meaning); the canonical wrapper in req-32 passes the **donor** `j_star`, because the perturbed quantity is the donor's centroid per req-13's "clones `j*`", while `i` remains the dead expert whose slot is being repaired. `eps_std=0.05` is a positional-or-keyword Gaussian perturbation scale, and `dim` is a **keyword-only** parameter sourcing the per-expert dimensionality (centroid `d_c` or expert-weight `d_model · d_ffn`). `dim=None` MUST raise `TypeError` (explicit `dim` is required so the return-shape contract is enforced at the call site). The returned tensor MUST have leading dimension `dim` — corresponding to a single expert slot — NOT the `(N_e,)` shape of `f_per_expert`. The β double-write semantic (`β_i ← 0.85 · β_{j*}` and `β_{j*} ← 0.85 · β_{j*}`) is defined in Req 13 (Numerical Safeguards); this primitive does not mutate `β_per_expert` — that mutation is the wrapper's responsibility. (References Req 13 (Numerical Safeguards).)


**Weight-perturbation scale is distinct from centroid scale**: the centroid perturbation path uses `eps_std = 0.05` (`ε_c ~ N(0, 0.05² I)`); the expert-weight clone synchronization of `Req 13` `#req-13` / `Req 32` `#req-32` uses the separate Gaussian standard deviation `10⁻⁴` (variance `10⁻⁸`) and MUST NOT reuse the centroid `0.05` scale. If `dim` names expert-weight dimensionality (`d_model · d_ffn`), the caller passes the required `eps_std` scale explicitly; this primitive's default remains `0.05` for centroid calls.

**Source:** `wayfinder/tickets/A6a-2.md` (initial A6a-2 design intent); change `fix-math-consistency-audit-2026-08` design.md (Decision 4 — per-expert perturbation contract); signature mirrors the `resurrection_perturb_distribution` function in `src/decompmoe/safeguards.py` at commit `263ac19 feat(safeguards): per-expert resurrection perturb shape + same-event beta decay` (Layer 1 primitive-side `ndim ≥ 1` guard inside that function), change `specify-expert-lifecycle-and-precision` design.md (Decisions 1–4)

#### Scenario: perturbation output shape matches a single expert slot
- **WHEN** `resurrection_perturb_distribution(f_per_expert, target_idx=3, eps_std=0.05, dim=16)` is called (explicit `dim` required; `dim=None` raises `TypeError`)
- **THEN** the returned tensor has shape `(d_c,)` or `(d_model · d_ffn,)` (single expert), NOT `(N_e,)` (whole routing distribution)
<a id="req-29"></a>

### Requirement: β^eff Phase 3 → 4 Continuity Closed-Form

On entering Phase 4 with `β_{p3} = 16.0`, the operational effective β MUST equal `16.0` exactly at `t = 0` of Phase 4. This pins the closed form `β^eff(Phase 4, t=0) = 1 + 31 · σ(γ'(β_{p3}))` with `γ'(β_{p3}) = ln((β_{p3} − 1) / (32 − β_{p3}))`. The hard-clamp gradient-zero trap at the `[1.0, 32.0]` box boundary is intentionally avoided by the continuous reparameterization. For a bulk per-expert implementation, the same input finite-check (`NaN`/`±inf` → `ValueError`) and `[1 + ε, 32 − ε]` clamp (`ε = 1e-6`) obligations from Req 7 (Isotropic Squared-Chord Distance And Bounded Beta) Invariant 3 apply before this scalar closed form is evaluated elementwise. **Limit-continuity note**: under the pinned `phase_end`-exclusive convention (see "Phase 2 β Box Equality"), Phase 3's `β_max` asymptotically approaches `16.0` from below as `step → 56_000⁻` (the last attainable value is `phase_beta_max(3, 55_999) = 15.9996`); the jump at the boundary is `4.0e-4`, which is small enough to be benign for gradient flow but large enough to require the limit-style wording. (References Req 7 (Isotropic Squared-Chord Distance And Bounded Beta) Invariant 3 / Req 24 (Beta Parameterization Space vs Operational Domain).)

**Source:** `wayfinder/tickets/A6b-2.md` (historical, phase-boundary optimizer state reset policy at P3 → P4; closed-form `γ'` derivation for β^eff continuity added by `fix-math-consistency-audit-2026-08` Decision 2), change `fix-math-consistency-audit-2026-08` design.md (Decision 2)

#### Scenario: β^eff is continuous at Phase 3 → 4 boundary
- **WHEN** the schedule transitions from Phase 3 to Phase 4 with `β_{p3} = 16.0`
- **THEN** `β^eff(Phase 4, t=0) = 1 + 31 · σ(ln(15/16)) = 16.0` exactly, and `|β_max(Phase 3, step=55_999) − β^eff(Phase 4, step=56_000)| < 5e-4` (limit-continuity: Phase 3 `β_max` approaches `16.0` as `step → 56_000⁻`, residual at the boundary is `16.0 − 15.9996 = 4e-4`; no hard-clamp gradient-zero trap)

---

<a id="req-30"></a>

### Requirement: Closed-Form Gradient Bound Worst Case

The bound `‖∂logit/∂C‖₂ ≤ β_max = 32` in Req 7 (Isotropic Squared-Chord Distance And Bounded Beta) is a **supremum over the closed range of `β`, not a value attained by any finite `γ`**. The exact derivative is `∂logit/∂C = β · c` — `logit = β · (C^T c − 1)` is linear in `C`, so the derivative carries NO `‖C‖` factor — whence `‖∂logit/∂C‖₂ = β · ‖c‖₂`, which is **independent of the angle between `c` and `C`**; `c ⟂ C` is one WITNESS, not a necessary condition and not "the" worst-case configuration. Because `β = 0.1 + 31.9 · σ(γ)` is strictly below `32` for every finite `γ` **in the real-arithmetic frame** (where `β_max = 32` is a supremum, approached as `γ → ∞`, and MUST NOT be reported as attained by any finite `γ`), while in the **float64 implementation frame** `σ(γ)` saturates to exactly `1.0` from `γ = 36.73680056967711` onward (the first float64 at or above `53 · ln 2 = 36.736800569677101…`, where `1 + exp(−γ)` rounds to `1.0`) so that `β == 32.0` IS attained at finite `γ` — the two statements are frame-scoped and MUST NOT be applied to each other's frame; **The earlier form `∂logit/∂C = β · c / ‖C‖` is WRONG off the sphere**: it coincides with the exact derivative only on `‖C‖ = 1`, and returns `β · ‖c‖₂ / 2` where autograd returns `β · ‖c‖₂` at `‖C‖ = 2`. The bound `|∂logit/∂γ| ≤ 0.5 · (β_max − β_min) = 15.95` in Req 7 (Isotropic Squared-Chord Distance And Bounded Beta) MUST be attained at `γ = 0, c = −C` (so `β = 16.05`, `inner = −1`, `(β_max − β_min) · σ'(γ) · (inner − 1) = 31.9 · 0.25 · (−2) = −15.95`). (References Req 7 (Isotropic Squared-Chord Distance And Bounded Beta).)

**Source:** `wayfinder/tickets/A4-1.md` (historical, MAX_GRAD_PER_C = β_max = 32 bound declared in A4-1; worst-case attainability verification at orthogonal unit vectors added by `fix-math-consistency-audit-2026-08` Decision 6), change `fix-math-consistency-audit-2026-08` design.md (Decision 6), change `2026-10-14-opx2-sp-all-dead-nan-and-box-attainment` design.md (Decision D-3)

#### Scenario: gradient bound is tight at orthogonal unit vectors
- **WHEN** `logit = β_max · (C^T c − 1)` with `C = e_1`, `c = e_2`, `β = β_max`
- **THEN** `‖∂logit/∂C‖₂ == 32.0` within `abs=1e-4`

#### Scenario: the boundary value is the supremum, not any finite-gamma value
- **WHEN** the same expression is evaluated at the closed-range boundary `β = β_max = 32`, versus at any `β = 0.1 + 31.9 · σ(γ)` for a finite `γ`
- **THEN** at `β = β_max` the value is `32.0` (the boundary evaluation asserted above), while at every finite `γ` the real-arithmetic value is strictly `< 32.0`; `32.0` is the supremum, approached as `γ → ∞`, and in the real-arithmetic frame MUST NOT be reported as attained by any finite `γ`; in the float64 implementation frame `σ(γ)` saturates to `1.0` at `γ ≥ 36.73680056967711` (the first float64 at or above `53 · ln 2`) so `β == 32.0` IS attained there

#### Scenario: the derivative carries no ‖C‖ factor and is angle-independent
- **WHEN** `logit = β · (C^T c − 1)` is differentiated with respect to `C`, sweeping the angle between `c` and `C` over `θ ∈ [0°, 180°]` at `‖C‖₂ = ‖c‖₂ = 1`, and additionally at `‖C‖₂ = 2` off the sphere
- **THEN** `‖∂logit/∂C‖₂ == β · ‖c‖₂` at every angle within `abs=1e-6` (orthogonality is not required), and at `‖C‖₂ = 2` the autograd value still equals `β · ‖c‖₂` — never `β · ‖c‖₂ / ‖C‖₂`

#### Scenario: gamma-gradient bound is tight at antipodal config
- **WHEN** `logit = inverse_temperature(γ=0) · (inner − 1)` with `C = e_1`, `c = −e_1`
- **THEN** `|∂logit/∂γ| == 15.95` within `abs=1e-3`

<a id="req-31"></a>

### Requirement: Forward Formula Numerical Verification (Routing Layer)

The forward equation `x_out = h + Σ_{i ∈ I_k} p_i · Expert_i(m)` with `m = Norm(h)` (`Norm` per `Req 3` `#req-3`; `Req 8` `#req-8`) and Req 21 No Shared Expert (Pure Geometric Routing) MUST hold bit-exactly under any residual stream `h`, any top-k selection `I_k`, any soft mixing `p_i`. The verification is **numerical**, not a source-grep test. **Scope note (honest disclosure)**: `src/decompmoe/` currently exports the routing primitives `topk_mask_with_neg_inf` and `local_softmax` but **no `x_out` producer** — the residual-add lives in a downstream `GeometricRouter.route()` that is not yet implemented (outside this skeleton capability's scope per `CLAUDE.md` §7 "推理引擎实现代码留给后续 effort"). The Scenario below therefore guards the **compositional identity on the exported primitives** (given fixed `h`, `I_k`, `p_i` and stub experts `E_i` that already absorb `Expert_i(m)`, the composition `h + Σ_{i ∈ I_k} p_i · E_i` is the only `x_out` consistent with these primitives), which is falsifiable against the primitive implementations. When a `route()` producer is added, this Scenario MUST be extended to assert against it directly.

**Source:** `wayfinder/tickets/A2-2.md` (historical, layer-wise head-aggregated routing topology that feeds the forward chain), `wayfinder/tickets/A4-2.md` (historical, top-k sparse mask + local softmax composition); change `fix-math-consistency-audit-2026-08` design.md (Decision 7 — closed-form numerical verification form `x_out = x + Σp_i·E_i` within `abs=1e-6` added by this change), change `specify-router-block-and-grad-accum` design.md (Decision 2)

#### Scenario: x_out is the closed-form residual add
- **WHEN** the routing primitives `topk_mask_with_neg_inf` + `local_softmax` are composed with fixed `h`, `I_k`, `p_i`, and stub experts `E_i` that absorb `Expert_i(m)` to form `h + Σ_{i ∈ I_k} p_i · E_i` (the composition currently living in the test, since no `route()` producer is implemented — see the scope note in this Requirement's body)
- **THEN** `h + Σ_{i ∈ I_k} p_i · E_i` matches an independent `torch.softmax`-derived re-computation within `abs=1e-6`, and `Σ_{i ∈ I_k} p_i ≡ 1` holds within `abs=1e-6` (Req 8 (Top-K Sparse Mask With Local Softmax Gating))

---

<a id="req-32"></a>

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
<a id="req-34"></a>

### Requirement: Source Field Format Invariant for OpenSpec Specs

Every `**Source:**` field in `openspec/specs/**/spec.md` MUST carry a **primary reverse-link** to its design lineage as the **first top-level item** of the field, with each reverse-link token **wrapped in backticks** (inline code span). The required primary reverse-link is per-capability:

- `openspec/specs/governance/spec.md` — primary reverse-link MUST be a backtick-wrapped `CLAUDE.md` reference (governance-origin lineage).
- All other `openspec/specs/**/spec.md` (wayfinder-ticketed, decompmoe-skeleton, future peers that cite wayfinder tickets) — primary reverse-link MUST be a backtick-wrapped `wayfinder/tickets/<ID>.md` reference.

A `change <name> design.md (Decision N)` reference MAY appear additionally as a **secondary** link after the primary reverse-link, but its presence does NOT substitute for the primary ticket / governance reverse-link. The primary reverse-link MUST NOT be preceded by any `change \`foo\` design.md (Decision N)` clause or other secondary reference.

When the ticket's value at the time of writing differs from the current spec value (e.g. a threshold changed by a later change), the primary ticket reference MUST use the `(historical, <original-value>; superseded by <change> Decision N)` annotation format — preserving the ticket's original value, marking it as historical, and naming the superseding change explicitly. Naked ticket references that omit the annotation but imply current-value parity with the spec are NOT permitted for tickets whose recorded value has been superseded.

This invariant MUST be enforced at archive time by `scripts/lint_no_source_field_drift.py`. The lint script performs three structural checks on every `**Source:**` line:

1. **Capability-aware presence, two independent parts** — the line MUST contain the per-capability required primary reverse-link marker (`CLAUDE.md` for governance, `wayfinder/tickets/` for all others), AND at least one backtick-wrapped code span MUST name a concrete file in the per-capability required form: `wayfinder/tickets/<ID>.md` for ticket lineage (where `<ID>` is the ticket file's stem, e.g. `A4-1`), or the literal `CLAUDE.md` for governance, which has no file to name. The bare directory form `wayfinder/tickets/` and the extension-less form `wayfinder/tickets/<ID>` MUST each be reported as violations: neither resolves to a file, and at the gate they are indistinguishable from the canonical form, so an untraceable reverse-link could pass.
2. **Backtick wrapping** — every occurrence of the per-capability required primary reverse-link substring MUST appear inside a backtick-delimited code span; a reverse-link that appears outside a code span is a violation regardless of substring presence.
3. **Primary-first ordering** — the first top-level item (the substring from the `**Source:**` marker up to the first `,` or `;` at paren-depth 0, with code-span atomicity so a delimiter inside a backtick pair does NOT split) MUST be a backtick-wrapped code span whose contents include the per-capability required primary reverse-link substring.

The three checks are independent — a line may fail ① while passing ②③ (substring present, backticked, first item is the backticked primary), or fail ②③ while passing ① (substring present in plain text), or fail all three. The lint script reports each violation with a distinct reason code so a developer can fix the right thing.

The rules are content-based (not line-number based) so they survive spec edits without producing chronic exemption-table rot. The rules are zero-exemption: NO lines are permitted to bypass them, including governance-level requirements whose design origin is a `CLAUDE.md` amendment rather than a ticket (governance is honored by the per-capability substring dispatch, NOT by a carve-out).

#### Scenario: every Source field contains a wayfinder ticket reference

- **WHEN** `scripts/lint_no_source_field_drift.py` is run against `openspec/specs/**/spec.md`
- **THEN** the script enumerates every line beginning with `**Source:**` and verifies (a) the line contains the per-capability marker substring `wayfinder/tickets/` (or `CLAUDE.md` for the governance capability), and (b) at least one backtick-wrapped code span matches the per-capability form (`wayfinder/tickets/<ID>.md`, or the literal `CLAUDE.md` for governance)
- **AND** the script exits with code `0` if and only if every such line satisfies the substring check
- **AND** the script outputs a per-line violation report (file path, line number, the violating line content) when any violation exists, with no aggregate-only summary that hides which line failed

#### Scenario: superseded values use the historical annotation format

- **WHEN** a spec Requirement's value differs from the corresponding `wayfinder/tickets/<ID>.md` original value
- **THEN** the Source field MUST be written as `**Source:** \`wayfinder/tickets/<ID>.md\` (historical, <original-value>; superseded by <change-name> Decision <N>), change \`<change-name>\` design.md (Decision <N>)`
- **AND** the `(historical, ...)` annotation MUST include the original value (e.g. a threshold, a constant, a formula term) so a reader can reconstruct the design history without leaving the spec

#### Scenario: governance-origin requirements trigger lint failure

- **WHEN** a spec Requirement's design origin is a `CLAUDE.md` amendment (or a commit amending `CLAUDE.md`) rather than any `wayfinder/tickets/*.md` ticket
- **THEN** the Source field is **required** to still contain a per-capability required reverse-link (`CLAUDE.md` for the governance capability; for wayfinder-ticketed capabilities, a `wayfinder/tickets/<ID>.md` reference with an honest `(historical, ...)` annotation)
- **AND** any such requirement whose honest annotation cannot be written (because no A* ticket is its legitimate design predecessor) MUST be migrated to a separate governance capability (e.g. `openspec/specs/governance/spec.md`) before archive, so the wayfinder main spec never carries Source fields the lint rule cannot validate
- **AND** until such migration occurs, the lint failure on that specific line is the **intended design signal** that the change owning that line is incomplete — it MUST NOT be silently suppressed by an exemption table

#### Scenario: reverse-link must be wrapped in backticks

- **WHEN** a `**Source:**` line in `openspec/specs/**/spec.md` contains the per-capability required primary reverse-link marker (`wayfinder/tickets/` for wayfinder-ticketed / decompmoe-skeleton specs, `CLAUDE.md` for governance specs) OUTSIDE a backtick-delimited code span
- **THEN** `scripts/lint_no_source_field_drift.py` MUST report a violation with reason `"unbackticked reverse-link: <substring>"` for that line
- **AND** the lint script's check is structural: it MUST strip code spans from the line body and verify that the remaining (unbackticked) text does NOT contain the required substring
- **AND** a backtick-wrapped reverse-link on the same line that satisfies ① still passes (multiple backticked reverse-links on a single line are permitted, e.g. `**Source:** \`wayfinder/tickets/A2-1.md\`, \`wayfinder/tickets/A2-2.md\``)
- **AND** the scenario is verified by `tests/test_lint_no_source_field_drift.py::test_unbackticked_refs_flags_bare_substring` and `::test_unbackticked_refs_ignores_backticked_substring`

#### Scenario: primary reverse-link must be the first top-level item

- **WHEN** a `**Source:**` line in `openspec/specs/**/spec.md` is split by `,` or `;` at paren-depth 0 (with code-span atomicity: a backtick toggles an atomic flag so a delimiter inside a code span does NOT split)
- **THEN** the first top-level item MUST be a backtick-wrapped code span whose contents include the per-capability required primary reverse-link substring
- **AND** `scripts/lint_no_source_field_drift.py` MUST report a violation with reason `"first item is not the primary reverse-link (first code span = <...>, required substring = <required>)"` for any line whose first top-level item is not the primary reverse-link
- **AND** the lint script's split is paren-depth aware: a comma inside `(...)` does NOT split (e.g. `**Source:** \`wayfinder/tickets/A6a-2.md\` (initial A6a-2 design intent), change \`fix-openspec-doc-bugs\` design.md (Decision 1, 2)` has only TWO top-level items, not four)
- **AND** the lint script's split is code-span atomic: a comma inside `` `...` `` does NOT split (e.g. `**Source:** \`wayfinder/tickets/A2-1.md\`, change \`foo, bar, baz\` design.md (Decision 1)` has only TWO top-level items, not four)
- **AND** the scenario is verified by `tests/test_lint_no_source_field_drift.py::test_split_top_level_items_paren_depth` and `::test_first_item_must_be_primary_reverse_link`

#### Scenario: secondary references in parenthetical annotations use bare ticket IDs

- **WHEN** a `**Source:**` line's primary reverse-link is backtick-wrapped as the first top-level item, and a parenthetical annotation immediately following the primary contains a ticket reference (e.g. a `supersedes` or `compare with` clause)
- **THEN** the annotation's ticket reference MUST be written as a bare ticket ID (e.g. `A6a-2.md`), NOT as a backtick-prefixed full path (e.g. `` `wayfinder/tickets/A6a-2.md` ``)
- **AND** the reason is: a bare full-path reference inside a paren annotation would (under the strict reading of check ② "every occurrence of the per-capability required primary reverse-link substring MUST appear inside a backtick-delimited code span") trigger an `unbackticked reverse-link` violation on the secondary occurrence — because `wayfinder/tickets/` is a substring prefix that appears in any full-path ticket reference
- **AND** the canonical live example is `openspec/specs/wayfinder/spec.md` `req-13` 的 `**Source:**` 字段: ``**Source:** `wayfinder/tickets/A6a-2.md` (historical, threshold `1/128`), change `fix-openspec-doc-bugs` design.md (Decision 7 — threshold superseded by `1/(2·N_e)`)`` — the paren annotation uses bare `1/128` (the value), bare `1/(2·N_e)` (the superseding formula), and bare ticket IDs in change-decision clauses; it MUST NOT use `` `wayfinder/tickets/...` `` in any non-first-item paren annotation
- **AND** the scenario is verified by `tests/test_lint_no_source_field_drift.py::test_first_item_is_primary_with_historical_annotation`

#### Scenario: tokenizer handles single-backtick code spans only

- **WHEN** a `**Source:**` line uses Markdown constructs that the lint script's hand-rolled tokenizer does NOT support — namely double-backtick code spans (`` ``...`` ``), backslash-escaped backticks (`\\\``), or multi-line Source fields whose `,` / `;` delimiters appear on subsequent lines
- **THEN** the lint script MUST report a violation for the line (rather than silently passing or raising an unhandled exception)
- **AND** the canonical double-backtick behavior: a `` `` `` toggles `in_code_span` to False immediately, so all subsequent text is treated as outside code span. A Source line written with double-backtick spans will be parsed by the lint as if it used single-backtick spans — which will likely produce a false-positive `unbackticked reverse-link` violation on the second half of the double-backtick span content
- **AND** the canonical backslash-escape behavior: `\`` is treated as a regular character (the escape is not recognized), so the next backtick will toggle `in_code_span` normally — producing unpredictable parse state
- **AND** the canonical multi-line behavior: the lint script reads `**Source:**` lines one line at a time; a Source field whose content continues onto subsequent lines is NOT concatenated — the subsequent lines are scanned as separate `**Source:**` lines (none of which will match the regex), and the original line's body is processed as a self-contained single-line Source field, almost certainly failing check ① because the body is incomplete
- **AND** the convention enforced by this Scenario is: Source fields MUST use single-backtick code spans exclusively, MUST NOT use backslash-escapes inside backticks, and MUST be written on a single line. Any violation of these conventions MUST be fixed by rewriting the line, not by expecting the lint script to handle the edge case
#### Scenario: Bare-directory and extension-less reverse-link forms are violations

- **WHEN** a `**Source:**` line's only ticket reverse-link is the bare directory form `` `wayfinder/tickets/` `` or the extension-less form `` `wayfinder/tickets/A4-1` ``
- **THEN** the script MUST report a violation stating that the reverse-link does not name a concrete file
- **AND** it MUST NOT be reported as passing merely because the marker substring is present, backtick-wrapped, and first
- **AND** the canonical form `` `wayfinder/tickets/A4-1.md` `` MUST pass unchanged
- **AND** the governance form `` `CLAUDE.md` `` MUST pass unchanged, since governance lineage names a file already and the tightened form check MUST NOT be asymmetric between capabilities
