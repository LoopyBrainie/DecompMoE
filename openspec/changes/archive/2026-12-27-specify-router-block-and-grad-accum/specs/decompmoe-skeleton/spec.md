# Spec Delta

## MODIFIED Requirements

### Requirement: Wire-Level Contracts

The package SHALL provide `Protocol` classes `GeometricRouter`, `TerritoryHolder`, and `BlockAdapter` that expose ONLY the methods/attributes required by Req 3 (Active FLOPs Parity Against Dense Baseline), 4, 16, 17, 18. `GeometricRouter` SHALL declare `extract_C(K, V) -> Tensor`, `gating_logits(C) -> Tensor`, `route(x, logits) -> Tensor`. `GeometricRouter` SHALL NOT declare any `kv_cache_c` attribute (Req 16 (Centroid Driver Semantic Invariants) / 17 violation would be caught statically). `TerritoryHolder` SHALL declare `territory_volume() -> float`, `active_territories() -> set[int]`, `coverage_balance_loss() -> Tensor`. `BlockAdapter` SHALL declare `forward_residual(self, x: Tensor, K: Tensor, V: Tensor) -> Tensor` (the routing entry: it receives the residual stream `h = x`, the post-RoPE key `K` and the value `V`, computes `m = Norm(x)` with `Norm` the Pre-Norm of `wayfinder` `#req-3` (`ffn_norm` or independent `moe_norm`), and passes `K.detach(), V.detach()` into `extract_C`); `extract_C` itself SHALL NOT detach `K` or `V` (differentiability preserved; `wayfinder` `#req-5`, `#req-6`), and `GeometricRouter.route(x, logits)` SHALL skip experts with no assigned tokens rather than dispatching an empty shard (`grad is None`, `wayfinder` `#req-8`). `GeometricRouter.extract_C(K, V)` consumes the post-RoPE key `K` and value `V` (`wayfinder` `#req-5`) and is fully differentiable in both. **Hand-off note**: `BlockAdapter` and `GeometricRouter` are Protocol stubs only; no producer exists in `src/` (formalize-only, `CLAUDE.md` §7). None of these Protocols SHALL contain an executable body (signatures only).

#### Scenario: Router signatures present
- **WHEN** `GeometricRouter` is inspected via `typing.get_type_hints` or `inspect.signature`
- **THEN** `extract_C`, `gating_logits`, `route` are listed and `kv_cache_c` is absent from the annotation set

#### Scenario: Router-entry signature and sparse-dispatch boundary
- **WHEN** `BlockAdapter.forward_residual` and `GeometricRouter.route` are inspected
- **THEN** `forward_residual` declares the parameters `(self, x, K, V)` and returns `Tensor`, and `route` retains `(self, x, logits) -> Tensor`; the router-entry detach boundary and empty-expert skip contract of `wayfinder` `#req-6` / `#req-8` hold, while `GeometricRouter.extract_C(K, V)` keeps its `(K, V)` signature

### Requirement: C Extraction Four-Step Pipeline

The package SHALL provide `extract_C(K, V, proj_W_K, proj_W_V, proj_b, *, H_kv, d_c, eps=1e-6) -> Tensor` implementing the spec's exact four-step pipeline: (1) per-head projection `z^{l,h} = W_K^{l,h} · k^{l,h} + W_V^{l,h} · v^{l,h} + b^{l,h}`; (2) per-head spherical projection; (3) cross-head mean with `1/H_kv` factor; (4) final spherical projection. The `K` argument is the **post-RoPE** key tensor and `V` the attention value, identical in training, Prefill and Decode (`wayfinder` `#req-5`, `#req-16`, `#req-17`); `extract_C` itself MUST NOT call `.detach()` on `K` or `V` — the detach boundary for router losses lives at the router entry (`BlockAdapter.forward_residual(x, K, V)`, req-4, `wayfinder` `#req-6`). The pipeline SHALL be fully differentiable (D-path, no Straight-Through Estimator; no `.detach()` between intermediate tensors), including with respect to `K` and `V`. **Hand-off note**: `extract_C` is the executable producer here; the `BlockAdapter.forward_residual` entry and route remain Protocol-only in `src/` (formalize-only, `CLAUDE.md` §7).

#### Scenario: Output shape on unit sphere
- **WHEN** `K ∈ R^{B × H_kv × N × d_k}` and `V ∈ R^{B × H_kv × N × d_k}` are fed in
- **THEN** `C ∈ R^{B × N × d_c}` and `‖C_t‖₂ = 1` for every token (within `1e-5`), **provided the degenerate regime is excluded** — i.e. provided the **cross-head mean** `z̄_t^l = (1/H_kv) · Σ_h ẑ^{l,h}` satisfies `‖z̄_t^l‖₂ ≥ ε` with `ε = 1e-6` (req-19). This precondition is normative, not a caveat, and it MUST be stated on the **mean** rather than on the per-head terms: step 4 divides by `max(‖z̄‖₂, ε)`, so the quantity that decides the output norm is `‖z̄‖₂`, not any individual `‖z^{l,h}‖₂`. Conditioning on the per-head norms is **insufficient** — at `H_kv = 8` with four heads projecting to `+e₀` and four to `−e₀` (all `‖z^{l,h}‖₂ = 1.0`, so the per-head form of this precondition is satisfied) the mean is exactly `0` and `extract_C` returns `‖C_t‖₂ = 0.0`, violating this Scenario's own `‖C_t‖₂ = 1` bound. The per-head sub-epsilon regime `0 < ‖z^{l,h}‖₂ < ε` named in req-19 remains a separate, sufficient-to-violate case, and is subsumed by the mean form. This Scenario previously asserted unit norm **unconditionally**, which contradicted req-19; an earlier revision of this same correction conditioned on the per-head norms and was still falsifiable, which is why the condition is now on `z̄`.

#### Scenario: Fully differentiable
- **WHEN** `torch.autograd.gradcheck` is run on `extract_C` with random `K`, `V` and the projection parameters
- **THEN** the gradient check passes with ATOL `1e-5` and no NaN

#### Scenario: Per-token MAC closed form
- **WHEN** the per-token operation count of `extract_C` is computed under the pinned **MAC** convention (1 MAC = 1 multiply + 1 accumulate; FLOPs = 2·MACs)
- **THEN** per-token MACs equal `H_kv · (2 · d_k · d_c + d_c) + H_kv · d_c + H_kv · d_c + d_c` — i.e. (i) per-head K/V/bias projection: `H_kv · (2 · d_k · d_c + d_c)` MACs, (ii) per-head L2-normalization (numerator/denominator ops only; sqrt counts as 0 MAC): `H_kv · d_c` MACs, (iii) cross-head mean with the `1/H_kv` factor (step 3 of the pipeline: a `H_kv`-long accumulation and rescale, i.e. `H_kv` multiply-accumulates over `d_c` values each): `H_kv · d_c` MACs, (iv) final L2-normalization: `d_c` MACs. At MVP (`H_kv=8, d_k=128, d_c=16`) this evaluates to `8·4112 + 8·16 + 8·16 + 16 = 32_896 + 128 + 128 + 16 = 33_168` per-token MACs exactly (within `abs=1`). Tests MUST assert the closed form (or its MVP specialization), NOT a profiler-derived op count.

#### Scenario: Cross-head awareness
- **WHEN** `H_kv = 8` GQA input is processed
- **THEN** the cross-head mean uses the `1/H_kv` factor (mathematical equivalence to a manual `mean(..., dim=1)`)

#### Scenario: extract_C keeps K/V differentiable and takes post-RoPE K
- **WHEN** `extract_C` is called directly with `K`, `V` requiring grad (post-RoPE `K`, as in training and inference)
- **THEN** the gradient w.r.t. `K` and `V` is non-zero and finite (no `.detach()` inside `extract_C`), and the router-entry detach boundary of `wayfinder` `#req-6` is enforced by the caller (`BlockAdapter.forward_residual`), not by this pure function

### Requirement: Top-K Sparse Mask With Local Softmax

The package SHALL provide `topk_mask_with_neg_inf(logits, k) -> Tensor` masking non-top-k entries with `−float("inf")` (NOT a large finite negative). It SHALL provide `local_softmax(masked_logits) -> Tensor` that exponentiates only over the non-`-inf` entries and normalizes so `Σ_i p_i == 1` over the active set. The forward equation `x_out = h + Σ_{i ∈ I_k} p_i · Expert_i(m)` with `m = Norm(h)` (`Norm` the Pre-Norm of `wayfinder` `#req-3`: `ffn_norm` in the replace topology, or independent `moe_norm` in the after-Dense-FFN topology; `wayfinder` `#req-8`) SHALL be the ONLY routing equation present in the `gating` module (numerical compositional guard in `tests/test_gating.py::test_forward_formula_strictness`). Sparse dispatch SHALL skip experts with no assigned tokens (`grad is None`; no empty-shard dispatch, `wayfinder` `#req-8`). **Hand-off note**: no `route()` producer exists in `src/` (formalize-only, `CLAUDE.md` §7).

#### Scenario: Sentinel is −inf
- **WHEN** `topk_mask_with_neg_inf(logits, k=2)` is applied
- **THEN** non-top-k entries are exactly `-float("inf")` (verified via `torch.isinf` + sign check)

#### Scenario: Partition of unity
- **WHEN** `local_softmax(masked_logits)` is computed
- **THEN** `Σ_i p_i == 1.0` over the top-k active set (within `1e-6`)

#### Scenario: Zero gradient on masked entries
- **WHEN** `torch.autograd.grad(p_k, logits)` is called for masked indices
- **THEN** the gradient component is exactly `0.0`

#### Scenario: empty expert is skipped, not dispatched as an empty shard
- **WHEN** the top-k active set assigns zero tokens to expert `i` in a batch
- **THEN** dispatch skips `Expert_i` so its parameters keep `grad is None`; a zero-gradient tensor from an empty shard MUST NOT be attached (AdamW decoupled weight decay would drift the weights)

### Requirement: Loss Composition With Staged Lambda

The package SHALL provide `L_total(task_logits, targets, f_per_expert, p_per_expert, c_centroids, phase, step, *, cfg=None, total_steps: int = 100_000) -> LossParts` returning a dataclass with `.L_CE`, `.L_lb_raw`, `.L_sep_raw`, `.L_lb`, `.L_sep`, `.L_total` fields (`cfg` is optional — `N_e` is read from `cfg.N_e` when supplied and otherwise falls back to the routing-tensor width `f_per_expert.shape[-1]`; `total_steps` defaults to `100_000` and is threaded into the `λ(t)` schedule exactly as `schedule.phase_id` and `schedule.phase_beta_max` consume it). The constants SHALL be: `α = 0.01` (Switch-style fixed weight on `L_lb`), `λ(t)` schedule = `0` for `phase ∈ {1, 2}`, cosine ramp `0 → 0.001` during `phase == 3` (closed form `λ(step) = 0.5 · (1 − cos(π · (step − 26_000) / 30_000)) · 0.001` for `step ∈ [26_000, 56_000)`), and `0.001` fixed for `phase == 4`. The `L_lb` closed form MUST be `L_lb = N_e · Σ_i f_i.detach() · P_i`, where `P_i = (1/T) · Σ_t p_i(C_t)` is the per-expert differentiable soft routing probability; gradient MUST flow through `P_i` and be blocked through `f_i.detach()`. The previous "verified by source grep" acceptance is incorrect (permits any expression containing `.detach()`); it MUST be replaced by the testable invariant `∂L_lb / ∂P_i ≠ 0` AND `∂L_lb / ∂f_i ≡ 0`. `L_sep` SHALL equal `(‖CᵀC‖_F² − N_e) / (N_e · (N_e − 1))` (canonical Frobenius form); the `Σ_{i<j}` equivalent form MUST use factor `2/(N_e(N_e − 1))` — the factor `1/(N_e(N_e − 1))` is INCORRECT and MUST NOT appear. (The `L_lb` / `L_sep` / `λ(t)` closed forms above are mathematically equivalent to the corresponding expressions in `wayfinder` Req 12; this Requirement does not restate the total-loss composition formula `L_CE + α·L_lb + λ(t)·L_sep`, and it is NOT a verbatim copy.)

**Gradient accumulation and multi-layer aggregation**: Under gradient accumulation over `G` micro-batches with token counts `T_b` and weights `w_b = T_b / Σ_{b'} T_{b'}` (equal lengths give `w_b = 1/G`), the `L_lb` statistics MUST be the global-batch weighted means `f̄_i = Σ_b w_b f_i^b` and `P̄_i = Σ_b w_b P_i^b` with `L_lb = N_e · Σ_i f̄_i.detach() · P̄_i` evaluated once per optimizer step; per-micro-batch averaging differs by the covariance bias `N_e Σ_i Cov^w_b(f_i, P_i)` where `Cov^w_b(f_i, P_i) = Σ_b w_b (f_i^b − f̄_i)(P_i^b − P̄_i)` and MUST NOT be substituted (`wayfinder` `#req-12`). For `L` layers, `L_lb` and `L_sep` aggregate by the arithmetic mean `(1/L) · Σ_l L_lb^l` and `(1/L) · Σ_l L_sep^l`, not by a sum (at `L = 4` a sum would multiply the effective auxiliary weight by 4×). **Hand-off note**: `L_total` in `src/` accepts a single-layer `c_centroids`; accumulation and multi-layer aggregation bind the downstream training loop (formalize-only, `CLAUDE.md` §7).

#### Scenario: Alpha pinned to 0.01
- **WHEN** `L_total(...)` is evaluated with uniform `f = P = 1/N_e`
- **THEN** `L_lb_raw = N_e · Σ (1/N_e) · (1/N_e) = 1.0` exactly and the `L_lb` contribution equals `0.01 · 1.0 = 0.01` exactly regardless of phase

#### Scenario: Lambda zero in phases 1 and 2
- **WHEN** `phase ∈ {1, 2}`
- **THEN** the `L_sep` contribution equals `0.0` within `abs=1e-12` (i.e. `λ(t) == 0`)

#### Scenario: Lambda cosine ramp endpoints in phase 3
- **WHEN** `phase == 3` and `step ∈ {26_000, 41_000, 55_999}` (phase boundary, midpoint, near-end)
- **THEN** `λ(26_000) == 0.0` (cosine starts at `0`) AND `λ(41_000) ≈ 5e-4` (cosine midpoint, `0.5 · (1 − cos(π/2)) · 0.001`) AND `λ(55_999) ≈ 0.001` (cosine reaches asymptote)

#### Scenario: Lambda fixed in phase 4
- **WHEN** `phase == 4`
- **THEN** `λ(t) == 0.001` constant across `step`

#### Scenario: L_sep closed form
- **WHEN** `c_centroids ∈ R^{N_e × d_c}` is on the unit sphere AND forms an orthogonal basis (e.g. `c = I_d` truncated to `N_e` rows when `N_e = d_c`)
- **THEN** `L_sep == (‖CᵀC‖_F² − N_e) / (N_e · (N_e − 1)) == 0.0` exactly (within `abs=1e-12`)

#### Scenario: L_lb gradient flows through P_i only
- **WHEN** `L_lb` is back-propagated
- **THEN** `∂L_lb / ∂P_i ≠ 0` (differentiable through `P_i`) and `∂L_lb / ∂f_i ≡ 0` (blocked by `.detach()`)

#### Scenario: accumulation uses global-batch statistics and layer mean
- **WHEN** `G` micro-batches are accumulated into one optimizer step and `L = 4` layers each produce `L_lb^l`, `L_sep^l`
- **THEN** `L_lb` uses the global-batch weighted means `f̄_i`, `P̄_i` (identity difference = `N_e Σ_i Cov^w_b(f_i, P_i)`) and the layer aggregate is the mean over layers (`(1/L) · Σ_l`), not the sum

### Requirement: Five Numerical Safeguard Helpers

The package SHALL provide five standalone helpers in `safeguards.py`: (1) `clip_global_grad_norm_(params, max_norm: float = 1.0) -> float` returning the pre-clip norm as a `float` (NOT `Tensor` — code-review N6 fix: `src/decompmoe/safeguards.py::clip_global_grad_norm_` returns `float(pre_clip_norm.item() ...)`); (2) `nan_ladder(consecutive_nan) -> tuple[str, float, bool]` returning `(action, lr_scale, halt)` where `action ∈ {"skip", "div_lr_10", "halt"}` for counts `(1, 3, 10)` respectively; (3) `should_resurrect(f_history, current_step, last_resurrection_step, *, N_e, consec=DEAD_EXPERT_CONSEC_STEPS, rate_limit_steps=RESURRECTION_RATE_LIMIT_STEPS, threshold=None) -> set[int]`; when `threshold=None`, the implementation calls `_dead_expert_threshold(N_e) = 1/(2·N_e)` to derive the effective threshold (at MVP `N_e = 16`, this yields `1/32`); (4) `beta_saturation_warning(β_per_expert: Tensor) -> bool` returning `True` when any `β_i > BETA_SATURATION_WARN = 30.4` (= `0.95 · BETA_MAX = 0.95 · 32`) — there is NO `β_max` parameter (code-review N7 fix: `src/decompmoe/safeguards.py::beta_saturation_warning` signature has no `β_max`; the warning threshold is sourced from the module-level `BETA_MAX` constant via `BETA_SATURATION_WARN: Final[float] = 0.95 * BETA_MAX`); (5) `loss_spike_defense(L_task: float, L_task_ema: float, phase: int, ratio: float = LOSS_SPIKE_RATIO) -> bool` returning `True` when `phase ≥ 3 and L_task > ratio · L_task_ema` — there is NO `*` keyword-only separator before `ratio` (code-review N8 fix: `src/decompmoe/safeguards.py::loss_spike_defense` defines `ratio: float = LOSS_SPIKE_RATIO` as POSITIONAL_OR_KEYWORD); the function ONLY returns the boolean — the LR-scaling action (`LR × LOSS_SPIKE_LR_SCALE = LR × 0.8`) is the CALLER's responsibility (the function emits a "should scale" signal, not the scaling itself). The dead-expert threshold `1/(2·N_e)` replaces the previous hardcoded `1/128` (which was the `N_e=64` instantiation of the same `1/(2·N_e)` rule); at MVP `N_e = 16` this evaluates to `1/32`. The constants `DEAD_EXPERT_CONSEC_STEPS = 200`, `RESURRECTION_RATE_LIMIT_STEPS = 1000`, `LOSS_SPIKE_RATIO = 2.5`, `LOSS_SPIKE_LR_SCALE = 0.8`, `BETA_SATURATION_WARN = 30.4`, `BETA_SATURATION_HALVE = 28.8` are `Final[int]` / `Final[float]` module-level constants (see `src/decompmoe/safeguards.py` 的模块级 `Final` 常量块（`BETA_SATURATION_WARN` / `DEAD_EXPERT_CONSEC_STEPS`）`); the spec references the constant identifiers rather than literal values. The standard step order SHALL be: `Backward → clip_grad_norm(1.0) → optimizer.step() → L2_norm(c_i)` (asserted via documented ordering constant `STEP_ORDER`). The ordering constant `STEP_ORDER = ("backward", "clip_grad_norm", "optimizer_step", "l2_norm")` describes **one optimizer step**: under gradient accumulation over `G` micro-batches the `backward` phase spans all `G` micro-batch backward passes while `clip_grad_norm_`, `optimizer_step`, `l2_norm`, the driver-channel EMA and the `L_task` EMA each execute once per optimizer step (`wayfinder` `#req-13`); per-micro-batch EMA updates are forbidden (at `G = 32` they collapse the Phase 3 `0.99` inertia to `0.99^{32} ≈ 0.72498`). **Hand-off note**: no accumulation loop or optimizer-step runner exists in `src/` (formalize-only, `CLAUDE.md` §7); this clause binds the downstream training loop.

**Source:** `wayfinder/tickets/A6a-2.md` (initial A6a-2 design intent); change `fix-openspec-doc-bugs` design.md (Decision 7 — threshold parameterization `1/(2·N_e)`); signature mirrors `src/decompmoe/safeguards.py:71-80` at commit `d3689a1`. The `nan_ladder` action Literal member `div_lr_10` (formerly `halve_lr` before archived change `2026-09-13-fix-nan-ladder-action-name-and-loss-spike-test-coverage`) carries the `lr_scale = 0.1` value (LR ÷ 10 per `wayfinder Req 13 Numerical Safeguards (#req-13)` wording, NOT LR ÷ 2 as the legacy name suggested); renaming aligns action name with actual scaling math.; change `2026-09-29-fix-b10-b11-b12-test-guard-fidelity` design.md (Decision 1 — rate-limit boundary pinned: guard defers iff `Δ < R`; `Δ = R` is not deferred; window-partition claim withdrawn as false)

#### Scenario: Global clip threshold
- **WHEN** `clip_global_grad_norm_(params, max_norm=1.0)` is called with `‖g‖₂ > 1.0`
- **THEN** all gradients are scaled to `‖g‖₂ ≤ 1.0`

#### Scenario: NaN escalation ladder
- **WHEN** `nan_ladder(c)` is called for `c ∈ {1, 3, 10}`
- **THEN** the returned tuple is `("skip", 1.0, False)` / `("div_lr_10", 0.1, False)` / `("halt", 1.0, True)` respectively

#### Scenario: NaN ladder default at consecutive_nan=0 (no NaN observed)
- **WHEN** `nan_ladder(0)` is called
- **THEN** the returned tuple is `("skip", 1.0, False)` — defensive default: when no NaN has been observed yet, the ladder falls back to skip-and-keep-LR (caller is expected to call only when a NaN flag has been raised). For `c ∉ {1, 3, 10}` and `c > 0` (e.g. `c=2`, `c=5`, `c=9`), the ladder returns the highest-priority tier that has been crossed: `c ∈ [1, 2] → ("skip", 1.0, False)`; `c ∈ [3, 9] → ("div_lr_10", 0.1, False)`; `c ≥ 10 → ("halt", 1.0, True)` (this matches wayfinder Req 13 'Numerical Safeguards' strict-greater-than ladder tiers (anchor `#req-13`) and is the implementation in `safeguards.py::nan_ladder`).

#### Scenario: Resurrection rate-limited
- **WHEN** `should_resurrect(f_history, current_step, last_resurrection_step, ...)` is called, with `Δ := current_step − last_resurrection_step` and `R := RESURRECTION_RATE_LIMIT_STEPS` (at MVP `R = 1000`)
- **THEN** the rate-limit guard defers the call — returning `set()` at `safeguards.py::should_resurrect` (the rate_limit_steps branch) — **if and only if** `Δ < R`; for `Δ ≥ R` the guard does not defer and the call proceeds to the dead-expert trigger. `Δ = R` is therefore **not** deferred: it is the first step the guard lets through. The helper may still return `set()` for reasons unrelated to rate limiting — `len(f_history) < consec` (`safeguards.py::should_resurrect`, the consec branch), or no expert meeting the per-step trigger (`safeguards.py::should_resurrect`, the per-step f_i < threshold branch); those are not deferrals and are outside this Scenario. **Derivation**: the guard predicate `D(Δ) := [Δ < R]` is monotone non-increasing in `Δ` with exactly one jump point, so the deferred set `{Δ : Δ < R}` is a down-open ray and the passing set `{Δ : Δ ≥ R}` an up-closed ray; the two meet at `Δ = R`. The `R`-long half-open-window reading is equivalent to the guard **per pair**: two events `t₁ < t₂` lie in a common window `[t, t + R)` **iff** `∃t. t ≤ t₁ < t₂ < t + R`, which is `⟺ Δ < R`. (The family `{[t, t + R) : t ∈ ℤ}` is **overlapping, not a partition** — `[0, R)` and `[1, R+1)` share `R−1 = 999` elements — so the equivalence is the per-pair existence claim above and never a global block structure; the `R`-aligned blocks `{W_{kR}}` are a genuine partition but do **not** satisfy it, e.g. `t₁ = R−1, t₂ = R` has `Δ = 1 < R` yet straddles two blocks.) Which side `Δ = R` falls on is fixed by the counterexample, not by that reading: under the `≤` alternative the `R`-aligned event stream `0, R, 2R, 3R, …` has every `Δ = R` event deferred and **dropped outright** (the helper returns `set()` and holds no retry queue), so for any caller that advances `last_resurrection_step` no more often than it emits, the realised rate is strictly below one event per `R` steps, contradicting wayfinder Req 13's "rate-limited to once per 1000 steps". (No caller in this repository writes `last_resurrection_step`; the counterexample is therefore stated caller-model-independently rather than by a concrete period.) Guarded by `tests/test_safeguards.py::test_should_resurrect_rate_limit_boundary` (pins `Δ = R−1` → empty, `Δ = R` → non-empty, `Δ = R+1` → non-empty); the mutation that turns it red is flipping `safeguards.py::should_resurrect`'s `<` to `<=`.

#### Scenario: Beta saturation warning threshold
- **WHEN** any single `β_i > 30.4`
- **THEN** `beta_saturation_warning` returns `True` (= 95% of `β_max = 32`)

#### Scenario: Beta saturation global halve threshold
- **WHEN** more than 50% of `β_i > 28.8` (= 90% of `β_max = 32`)
- **THEN** the global halving predicate returns `True`

#### Scenario: Loss spike defense gating
- **WHEN** `phase < 3` (i.e. phase ∈ {0, 1, 2})
- **THEN** `loss_spike_defense` returns `False` even if `L_task > 2.5 · L_task_ema` (defense is Phase-3+ only)

#### Scenario: Step ordering pinned
- **WHEN** `safeguards.STEP_ORDER` is accessed
- **THEN** it equals `("backward", "clip_grad_norm", "optimizer_step", "l2_norm")` exactly

#### Scenario: STEP_ORDER is a per-optimizer-step boundary under accumulation
- **WHEN** training accumulates `G` micro-batches before one optimizer step
- **THEN** `STEP_ORDER` applies once per optimizer step (`clip_grad_norm`, `optimizer_step`, `l2_norm` and the EMA updates each run once), while backward spans the `G` micro-batch passes; per-micro-batch EMA is forbidden

#### Scenario: `should_resurrect` semantic interpretation (per-step vs avg-window)
- **WHEN** the dead-expert trigger is evaluated at time `t` with `f_history` containing the last `consec` snapshots
- **THEN** expert `i` is flagged iff every snapshot `f_history[-consec:][j][i]` satisfies `f_history[-consec:][j][i] < threshold` (per-step strict less-than interpretation). The wayfinder Req 13 wording `f_i^avg < 1/(2·N_e)` for 200 consecutive steps is interpreted as "per-step `f_i < threshold` sustained over the 200-snapshot window" rather than "literal mean-over-window `< threshold`". **Mathematical equivalence disambiguation**: let `H = f_history[-consec:]` be the last `consec` snapshots and `T = threshold`. Two readings are mathematically distinct:
  - **avg-window reading**: `flag_avg(i) ⟺ (1/consec) · Σ_{j=0..consec-1} H[j][i] < T` — i.e., the **windowed temporal mean** of `f_i` falls below threshold.
  - **per-step reading (current code)**: `flag_step(i) ⟺ ∀ j ∈ [0, consec): H[j][i] < T` — i.e., **every** per-step value falls strictly below threshold.

  The relationship is one-directional in general: `flag_step ⟹ flag_avg` **IS** universally true (proved by elementary algebra: `∀ j: H[j][i] < T` ⇒ `Σ_{j=0..consec-1} H[j][i] < consec · T` ⇒ `(1/consec) · Σ_{j=0..consec-1} H[j][i] < T`); the **non-universal** direction is `flag_avg ⟹ flag_step`, demonstrated by the counterexample below. However, on **constant history** (`H[j][i] = v` for all `j`) the two readings agree (both reduce to `v < T`); on **non-constant history** they can disagree. The per-step reading is therefore the **strictly tighter trigger**: any history flagged by per-step is also flagged by avg-window — written as **per-step ⊊ avg-window** (per-step triggers a **strict subset** of the histories that avg-window triggers on; per-step never triggers on a history that avg-window misses, but the converse fails). The current implementation commits to the per-step reading because (a) at MVP `N_e = 16`, the per-expert routing fraction `f_i` already aggregates token-level routing information per step (one snapshot = one batch's per-expert top-k fraction), leaving no temporal smoothing to perform; (b) a single transient spike `f_i ≥ threshold` above the dead-expert threshold within the window correctly suppresses resurrection under per-step, matching the wayfinder Req 13 wording's "for 200 consecutive steps" temporal qualifier (every step must be below, not merely the average over the window).

  **Worked counterexample (per-step vs avg-window divergence on non-constant history)**: let `consec = 200`, `threshold = 1/(2·N_e) = 1/32 ≈ 0.03125`, and consider the history `H[j][i] = 0.005` for `j ∈ [0, 198]` and `H[199][i] = 0.99` (199 sub-threshold steps followed by one super-threshold spike):
  - avg-window: `(199 · 0.005 + 1 · 0.99) / 200 = (0.995 + 0.99) / 200 = 1.985 / 200 = 0.009925` — `0.009925 < 0.03125` ⇒ TRIGGER (resurrect).
  - per-step: `199` sub-threshold checks pass, `0.99 < 0.03125` is FALSE ⇒ NO TRIGGER (do not resurrect).

  Reverse direction: history `H[j][i] = 0.05` for `j ∈ [0, 198]` and `H[199][i] = 0.005` (199 super-threshold steps followed by one sub-threshold step):
  - avg-window: `(199 · 0.05 + 1 · 0.005) / 200 = (9.95 + 0.005) / 200 = 9.955 / 200 = 0.049775` — `0.049775 < 0.03125` is FALSE ⇒ NO TRIGGER.
  - per-step: `199` super-threshold checks fail (`0.05 < 0.03125` FALSE) ⇒ NO TRIGGER.

  Both readings agree on constant history (`H[j][i] = 0.005` everywhere): avg-window `= 0.005 < 0.03125` ⇒ TRIGGER; per-step `0.005 < 0.03125` for every `j` ⇒ TRIGGER.

  **Universal-direction positive worked example (algebra proof's positive complement to Counterexample A; verifies `flag_step ⟹ flag_avg` on non-constant history)**: let `consec = 200`, `threshold = 1/(2·N_e) = 1/32 ≈ 0.03125`, and consider the history `H[j][i] = 0.001` for `j ∈ [0, 198]` and `H[199][i] = 0.030` (every snapshot has every `f_i` strictly below threshold, but the values are non-constant across the window):
  - per-step: every snapshot has every `f_i = 0.001 < 0.03125` AND the final snapshot `f_i = 0.030 < 0.03125` ⇒ all 16 experts TRIGGER.
  - avg-window: `(199 · 0.001 + 1 · 0.030) / 200 = (0.199 + 0.030) / 200 = 0.229 / 200 = 0.001145` — `0.001145 < 0.03125` ⇒ TRIGGER (resurrect).
  - Both readings agree on the TRIGGER side on this non-constant history, confirming the algebra proof's universal direction `flag_step ⟹ flag_avg`: every history that per-step flags is also flagged by avg-window. This is the **positive** counterpoint to Counterexample A's **negative** — together they establish `per-step ⊊ avg-window` (per-step ⊊ set-of-flags-by-avg-window; per-step is a strict subset, not a strict superset and not co-extensive).

  **Notational pin on `f_i^avg`** (wayfinder Req 13): the superscript `avg` is **NOT** "averaged over the 200-step window". It denotes **averaged across experts** (i.e., `f_i` is itself the per-expert routing fraction, an average across tokens within the batch, normalized to sum to 1 across all `N_e` experts at each step). The trigger condition reads in unambiguous form: "the per-expert routing fraction `f_i` (already a cross-expert average within a single step) stays below `1/(2·N_e)` for 200 consecutive steps". The "200 consecutive steps" temporal qualifier pins the per-step reading; a windowed temporal mean would require the qualifier "for 200 steps on average", which the wayfinder Req 13 wording does not contain. Cross-reference: wayfinder Req 13's `f_i^avg` notation is used identically in the `R_H` formula `R_H = −(1/ln N_e) · Σ_i f_i · ln f_i` (wayfinder Req 20 metric definition) where `f_i` is unambiguously a per-step per-expert fraction; the same notation must carry the same meaning in Req 13 (Five-Phase Schedule State Machine)'s `f_i^avg < 1/(2·N_e)` trigger.

  **Open follow-up**: a future ticket adopting avg-window semantics would re-evaluate the trigger condition as `flag_avg(i)` above, and MUST update spec + code + the `test_should_resurrect_current_per_step_semantic_pinned` guard test atomically; the existing guard test in `tests/test_safeguards.py` continues to pin the current per-step behavior.
