# Spec Delta — `wayfinder`

## MODIFIED Requirements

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
- **THEN** it contains three backtick-wrapped ticket references `` `wayfinder/tickets/A4-1.md` ``, `` `wayfinder/tickets/A4-2.md` ``, `` `wayfinder/tickets/A6b-1.md` `` (A4-1 is the **主反链** and MUST appear first per lint `governance` `#req-gov-19` (Source Field Format Invariant for OpenSpec Specs) paren-depth-aware code-span atomic split; A4-2 covers the `w_i` 剔除 narrative at the requirement's last paragraph; A6b-1 covers the AdamW momentum reset narrative at the Phase 4 bullet)

#### Scenario: Phase 3 entry reset places normal slots on the non-saturated boundary

- **WHEN** training enters Phase 3 from Phase 2
- **THEN** every expert slot with `β^param(γ_i) > 4.0` has `β^param(γ_i) = 4.0` at `γ_p3_init = ln(3.9/28.0) ≈ −1.971228`; a slot with `β^param(γ_i) ≤ 4.0` (a Phase-2 resurrected slot in `[1.0, 3.4]`) keeps its `γ_i`; the normal-slot Phase-2 → 3 boundary step is `4.0 − 3.99985 = 1.5e-4` under the right-open phase-window convention
- **AND** at Phase 4 entry the caller rejects non-finite per-expert `β_{p3,i}`, clamps finite values to `[1 + ε, 32 − ε]` (`ε = 1e-6`), and applies the closed form elementwise; the scalar `gamma_reset_for_phase4` primitive keeps its strict `(1, 32)` domain guard

### Requirement: Standard SwiGLU FFN Expert

The system MUST implement each expert as a Standard SwiGLU FFN, isomorphic to the Llama baseline FFN: `Expert_i(x) = (SiLU(x W_i^g) ⊙ x W_i^u) W_i^d`. Each expert MUST consume `3 · d_model · d_ffn` parameters and `k · 3 · d_model · d_ffn` active parameters per routed token (Mixtral-style active-parameter accounting; aligned with Req 21 No Shared Expert (Pure Geometric Routing) guarantee (3) — "alignment with Mixtral's active-parameter accounting"). The expert MUST receive zero `C`-derived injection, so that performance differences are attributable solely to the routing chain (A0–A4). The system MUST NOT introduce a custom kernel for the SwiGLU FFN; standard vLLM / Megatron / DeepSpeed SwiGLU kernels MUST be reusable.


**Initialization contract**: `W_g`, `W_u`, and `W_d` MUST each be initialized with independent i.i.d. Gaussian entries of mean `0` and standard deviation `0.02`, i.e. `N(0, 0.02²)`, independently across the three matrices. No depth-dependent residual-variance rescaling (`0.02/√(2L)`) is adopted in the frozen MVP; a future change that adopts depth scaling MUST supersede this clause. `src/decompmoe/experts.py::SwiGLUExpert` implements this distribution.

**Source:** `wayfinder/tickets/A5-1.md`, change `specify-expert-lifecycle-and-precision` design.md (Decisions 1–4)

#### Scenario: No C injection inside experts
- **WHEN** `Expert_i(x)` is computed
- **THEN** the input `x` is the Post-FFN residual stream at the mount point and no `C` or `c_i` derived signal enters the expert

#### Scenario: SwiGLU kernel reuse
- **WHEN** the system is deployed on a supported framework
- **THEN** the SwiGLU FFN runs through that framework's fused SwiGLU kernel with no custom CUDA / retargeting replacement

#### Scenario: Initialization standard deviation is 0.02
- **WHEN** `SwiGLUExpert(MVPConfig())` is constructed after `torch.manual_seed(0)`
- **THEN** each of `W_g`, `W_u`, `W_d` has sample mean within `2×10⁻⁴` of `0.0` and sample standard deviation `pytest.approx(0.02, abs=2×10⁻⁴)`

### Requirement: No Shared Expert (Pure Geometric Routing)

The system MUST NOT include a shared expert. The forward equation MUST remain exactly `x_out = h + Σ_{i ∈ I_k} p_i · Expert_i(m)` with the Pre-Norm mount `m = Norm(h)` (`Norm` per `Req 3` `#req-3`; `Req 8` `#req-8`). The system MUST preserve three mathematical guarantees: (1) no variance drift `Var[Δx | x] ≤ σ_e²`; (2) no slot encroachment between experts; (3) alignment with Mixtral's active-parameter accounting. The guarantees depend on the dual premise that experts are independently initialized and the training run is long enough for them to differentiate; the cross-covariance being approximately zero is a derived property, not an enforced one.


**Initialization variance contract (`σ_e²`)**: `σ_e²` denotes the per-expert conditional output variance at canonical initialization, `σ_e² := max_{m ∈ M_pre} Var_{W_i}[Expert_i(m) | m]`, where `M_pre` is the canonical Pre-Norm input frame of `Req 3` `#req-3` (`Norm` gain 1, RMS 1) and `W_i = {W_g, W_u, W_d}` are independent `N(0, 0.02²)` draws per `Req 9` `#req-9`. `σ_e²` is a derived quantity of initialization and input frame, not an independent tunable constant. Under the cross-covariance ≈ 0 premise, the residual increment satisfies `Var[Δx | x] = Σ_i p_i² σ_e² + cross-covariance ≤ σ_e²` because `p_i ≥ 0` and `Σ p_i = 1` imply `Σ p_i² ≤ 1`.

**Source:** `wayfinder/tickets/A5-2.md`, change `specify-router-block-and-grad-accum` design.md (Decision 2), change `specify-expert-lifecycle-and-precision` design.md (Decisions 1–4)

#### Scenario: Forward formula strictness
- **WHEN** the routing layer is reviewed
- **THEN** the only summand over experts is `Σ_{i ∈ I_k} p_i · Expert_i(m)`; no separate shared branch exists

### Requirement: Hybrid Three-Layer Phase Triggers

The system MUST combine three trigger layers: (Layer 1) Time-Driven hard cut at the 1 K / 6 K / 26 K / 56 K / 100 K boundaries; (Layer 2) State-Driven Advisory signals — normalized entropy `R_H`, load skew `S_load`, β saturation ratio `R_β-sat`, and overlap index `L_sep / WB` (where `WB` is the per-expert orthogonality baseline the advisory ratio normalizes against, inherited from `wayfinder/tickets/A6b-2.md` (Layer-2 advisory-signal definition); a ratio `> 2.0` indicates severe centroid clustering / territory overlap). **Historical note (the WB literal):** `wayfinder/tickets/A6b-2.md` names `WB = 0.0476`; that literal carries no derivation and no recomputation entry point, and it **conflicts with** the analytically derivable uniform-centroid baseline `E[L_sep] = 1/d_c = 0.0625` at `d_c = 16` recorded in `wayfinder/tickets/A8-2.md` — so per `governance` req-gov-5 an (a)-only literal MUST NOT stand as a normative threshold, and the two values MUST NOT be treated as equivalent; neither is implemented, and `WB` is recorded here as historical, not as a live numeric requirement. **Deferral note (Layer 2):** the two concrete Layer 2 thresholds the ticket names (the `WB` literal and the `> 2.0` severe-clustering ratio) are **advisory-only and unimplemented in the MVP skeleton** — `advisory_signals()` is a pure passthrough that returns its four keyword arguments unchanged, and neither threshold appears as an executable literal in `src/decompmoe/` or `tests/`. The deferral is registered as a hand-off in the change that introduced Layer 2 and recorded in `tests/test_schedule.py::test_advisory_signals_read_only`; it is stated here so the spec body is no longer the only place lacking the annotation) — read-only and advisory only (never auto-trigger a transition); (Layer 3) Hard Cutoff at 100 K steps. Real-time monitoring of `D_c` (per-expert geodesic spread) MUST be excluded; `D_c` remains an offline metric due to its `O(N_e²)` cost and unstable threshold.

**Source:** `wayfinder/tickets/A6b-2.md`

#### Scenario: Advisory signals not to auto-trigger
- **WHEN** an advisory signal crosses any threshold before its corresponding time-driven boundary
- **THEN** the system logs the advisory but does NOT advance the phase

### Requirement: Prefill And Decode Share The Same Algorithm

The system MUST use the same extraction algorithm for Prefill and Decode with zero branching. The system MUST project onto `(L')` and apply two spherical normalizations in both modes. The system MUST NOT write `C_t^l` into the KV Cache. During Decode, `C_t^l` MUST live in SRAM / registers only (16 floats = 64 bytes per layer per token for `d_c = 16`); during Prefill, `C_t^l` MAY live in HBM because the backward graph must retain it. Both modes MUST feed the same **post-RoPE** `K` (the tensor stored in the KV Cache; `Req 5` `#req-5`, `Req 17` `#req-17`) and the attention value `V` into `extract_C` — training, Prefill and Decode share this input frame with zero mode branching.

**Source:** `wayfinder/tickets/A7-1.md`, change `specify-router-block-and-grad-accum` design.md (Decision 1)

#### Scenario: Single algorithm path
- **WHEN** the extraction runs in Prefill or Decode mode
- **THEN** the same four-step pipeline executes; only the residency (SRAM vs HBM) and the backward-graph retention differ; both modes pass the post-RoPE `K` from the KV Cache to `extract_C`

### Requirement: Stateless Per-Frame C Recomputation

The system MUST recompute `C_t^l` every Decode step from `(K_t, V_t)` with no carry-over state, using the formula `C_t = L2_Norm((1/H_kv) · Σ_h L2_Norm(W_h^K k_t^{(h)} + W_h^V v_t^{(h)} + b_h))`. The recomputation MUST cost approximately 65.5 K FLOPs per token projection-only (with `H_kv = 8`, `d_k = 128`, `d_c = 16`; the projection-only cost is `4·d_c·H_kv·d_k = 65_536` FLOPs — bias `H_kv·d_c = 128` MACs, per-head L2-normalize `H_kv·d_c = 128` MACs, the cross-head mean with the `1/H_kv` factor (pipeline step 3) `H_kv·d_c = 128` MACs, and final L2-normalize `d_c = 16` MACs (the two L2 steps combined: `+144` MACs) are reported separately and bring the full extract_C pipeline to `33_168 MACs = 66_336 FLOPs` per the skeleton spec, ~1.22% above the projection-only figure (`32_768` projection-only + `128` bias + `128` per-head L2 + `128` cross-head mean + `16` final L2 = `33_168`; the prior `33_040 MACs = 66_080 FLOPs` / `~0.83%` omitted the step-(3) cross-head mean) and MUST introduce 0 bytes of additional HBM traffic because all activations fit in registers / SRAM. The recomputation MUST keep C-extraction overhead under 0.5% of total decoder latency. The `k_t^{(h)}` in this formula is the **post-RoPE** key tensor `k_t^{post} = R_t k_t^{pre}` as stored in the KV Cache (the same input frame as Prefill and training, `Req 5` `#req-5`, `Req 16` `#req-16`); Decode MUST NOT apply an inverse rotation `R_t^{-1}` and MUST NOT store a separate pre-RoPE copy, so the stateless recomputation keeps the 0-bytes-additional-HBM guarantee. The resulting position dependence of `C_t` through `R_t` is the accepted trade-off stated in `Req 5`.

**Source:** `wayfinder/tickets/A7-2.md`, change `2026-09-28-fix-a7-flops-attribution-and-stale-ref` design.md (Decision 1 — 144 MAC 归属标注对齐 canonical 闭式), change `2026-10-02-audit-a2-errata-and-spec-math-fixes` design.md (Decision D5 — per-token MAC total corrected to `33_168 MACs = 66_336 FLOPs`; step-(3) cross-head mean `H_kv·d_c` added), change `specify-router-block-and-grad-accum` design.md (Decision 1)

#### Scenario: No C caching
- **WHEN** a Decode step completes
- **THEN** no per-token C state survives into the next step; the next step recomputes from fresh `(K_t, V_t)`

#### Scenario: Decoder latency budget
- **WHEN** decoder latency is profiled on the MVP configuration
- **THEN** the C-extraction slice is below 0.5% of total decoder time

#### Scenario: Decode consumes the cached post-RoPE K without extra HBM
- **WHEN** a Decode step recomputes `C_t^l` from the KV Cache
- **THEN** `k_t^{(h)}` is the cached post-RoPE key `R_t k_t^{pre}` with no `R_t^{-1}` inverse rotation and no pre-RoPE key copy stored, contributing 0 bytes of additional HBM traffic

### Requirement: Six-Module Visualization Toolchain

The system MUST define the six-module visualization interface contract: 3D PCA scatter (fixed camera angles 25°/135°); `D_c` heatmap with Optimal Leaf Ordering; 2D Voronoi tessellation with elliptical β fitting; trajectory animation with fixed `W_PCA` across frames; TensorBoard dashboard; and PlantUML diagram documentation. The declared implementation stack MUST be `matplotlib`, `scikit-learn`, `scipy`, `imageio`, `tensorboard`, and `plantuml`. The concrete Protocol surface is defined by `decompmoe-skeleton` `#req-14` (`Six Visualization Module Protocol Stubs`): six `Protocol` stubs in `viz.py` plus `IMPLEMENTATION_STACK`. Executable visualization implementations are deferred to a later training/inference-tooling effort (`CLAUDE.md` §7); this Requirement binds only the interface contract and MUST NOT be read as an implementation deliverable.

**Source:** `wayfinder/tickets/A8-3.md`, change `fix-spec-citations-wording-and-hygiene` design.md (Decision 2 — align visualization wording with `decompmoe-skeleton` Protocol stubs)

#### Scenario: Toolchain completeness
- **WHEN** the visualization interface contract or `decompmoe.viz` Protocol stubs are inspected
- **THEN** all six visualization Protocol interfaces are exported through their declared public surface without bespoke scripting, while executable implementations remain deferred per `CLAUDE.md` §7

## REMOVED Requirements

### Requirement: Source Field Format Invariant for OpenSpec Specs

**Reason**: This Requirement is a pure Source-field formatting gate derived from `CLAUDE.md` §3 / §6, not a wayfinder-ticket behavior. It was held in `wayfinder` only as a grandfathered `SOURCE_EXEMPTIONS` entry, while its own migration rule requires governance-origin Requirements to live in `governance`.

**Migration**: The complete requirement and its Scenarios are rehomed in `governance` as `#req-gov-19` (`Source Field Format Invariant for OpenSpec Specs`) with a `` `CLAUDE.md` `` primary Source reverse-link. Remove `("wayfinder", "req-34")` from `SOURCE_EXEMPTIONS`; update references that named `wayfinder` `#req-34` to `governance` `#req-gov-19`.
