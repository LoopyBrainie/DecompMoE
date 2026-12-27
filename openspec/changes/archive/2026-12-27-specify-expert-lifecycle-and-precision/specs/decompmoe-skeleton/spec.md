# Spec Delta

## MODIFIED Requirements

### Requirement: C Extraction Four-Step Pipeline

The package SHALL provide `extract_C(K, V, proj_W_K, proj_W_V, proj_b, *, H_kv, d_c, eps=1e-6) -> Tensor` implementing the spec's exact four-step pipeline: (1) per-head projection `z^{l,h} = proj_W_K^{l,h} · k^{l,h} + proj_W_V^{l,h} · v^{l,h} + proj_b^{l,h}`; (2) per-head spherical projection; (3) cross-head mean with `1/H_kv` factor; (4) final spherical projection. The `K` argument is the **post-RoPE** key tensor and `V` the attention value, identical in training, Prefill and Decode (`wayfinder` `#req-5`, `#req-16`, `#req-17`); `extract_C` itself MUST NOT call `.detach()` on `K` or `V` — the detach boundary for router losses lives at the router entry (`BlockAdapter.forward_residual(x, K, V)`, req-4, `wayfinder` `#req-6`). The pipeline SHALL be fully differentiable (D-path, no Straight-Through Estimator; no `.detach()` between intermediate tensors), including with respect to `K` and `V`. **Hand-off note**: `extract_C` is the executable producer here; the `BlockAdapter.forward_residual` entry and route remain Protocol-only in `src/` (formalize-only, `CLAUDE.md` §7).


**Arithmetic frame (routing-chain FP32 isolation)**: production routing-chain calls to `extract_C` MUST promote `K`, `V`, `proj_W_K`, `proj_W_V`, `proj_b` to float32 before step (1), run with autocast disabled, and return `C` in float32; BF16/FP16 stored inputs are not valid routing-chain compute dtypes (`wayfinder` `#req-5`). The primitive itself remains dtype-transparent; this frame binds the call site/producer. **Hand-off note**: no route producer exists beyond `extract_C` in `src/`; callers bind the frame.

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


**Arithmetic frame**: routing-chain callers MUST execute `topk_mask_with_neg_inf` and `local_softmax` in float32, and `local_softmax` MUST return a finite all-zero row for an all-`-inf` row (using the row-max shift and float32 `clamp_min(1e-12)` denominator); FP16 gating is NOT supported. The Python primitives remain dtype-transparent; callers MUST promote inputs to float32 before calling them. **Hand-off note**: the routing-chain caller binds this frame.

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

### Requirement: Standard SwiGLU Expert With No Shared Branch

The package SHALL provide `SwiGLUExpert(cfg) -> nn.Module` whose `forward(x)` computes `(SiLU(x W^g) ⊙ x W^u) W^d`. The `SwiGLUExpert` forward signature SHALL accept ONLY `x` (no `C`, no `c_i`, no router-derived signal). The package SHALL provide `ExpertPool(cfg) -> nn.Module` whose only public attribute is `experts: nn.ModuleList[SwiGLUExpert]` — NO `shared` attribute, NO shared-expert slot, NO plain-Python `list` (the container MUST be `nn.ModuleList` so `ExpertPool.parameters()` reaches the per-expert `W^g, W^u, W^d`). `ExpertPool(MVPConfig())` MUST satisfy `sum(p.numel() for p in pool.parameters()) == N_e · 3 · d_model · d_ffn == 16 · 6_291_456 == 100_663_296` exactly. The `experts` module SHALL NOT import `torch.utils.cpp_extension` or `triton`. (Restates master `wayfinder` Req 9 Standard SwiGLU FFN Expert and `wayfinder` Req 21 No Shared Expert (Pure Geometric Routing); it is not a verbatim copy.)


**Initialization distribution**: `SwiGLUExpert` MUST initialize each of `W_g`, `W_u`, `W_d` with independent i.i.d. Gaussian entries of mean `0` and standard deviation `0.02` (`N(0, 0.02²)`), independently across the three matrices; no depth-dependent `0.02/√(2L)` rescaling is adopted in MVP (deferral). `SwiGLUExpert` implements this distribution.

#### Scenario: Parameter count per expert
- **WHEN** `SwiGLUExpert(MVPConfig()).parameters()` is summed
- **THEN** the count equals `3 · d_model · d_ffn = 3 · 1024 · 2048 = 6_291_456` exactly

#### Scenario: ExpertPool is an nn.Module with ModuleList
- **WHEN** `ExpertPool(MVPConfig())` is constructed
- **THEN** `isinstance(pool, nn.Module)` is `True` AND `isinstance(pool.experts, nn.ModuleList)` is `True`

#### Scenario: ExpertPool total parameter count
- **WHEN** `sum(p.numel() for p in ExpertPool(MVPConfig()).parameters())` is computed
- **THEN** the count equals `N_e · 3 · d_model · d_ffn = 16 · 6_291_456 = 100_663_296` exactly

#### Scenario: No shared-expert slot
- **WHEN** `ExpertPool(MVPConfig())` is inspected
- **THEN** it exposes `experts` but does NOT expose `shared`, `shared_expert`, or any analogous attribute

#### Scenario: No custom kernel import
- **WHEN** `experts.py` is grepped for `cpp_extension` and `triton`
- **THEN** zero matches

### Requirement: Five Numerical Safeguard Helpers

The package SHALL provide five standalone helpers in `safeguards.py`: (1) `clip_global_grad_norm_(params, max_norm: float = 1.0) -> float` returning the pre-clip norm as a `float` (NOT `Tensor` — code-review N6 fix: `src/decompmoe/safeguards.py::clip_global_grad_norm_` returns `float(pre_clip_norm.item() ...)`); (2) `nan_ladder(consecutive_nan) -> tuple[str, float, bool]` returning `(action, lr_scale, halt)` where `action ∈ {"skip", "div_lr_10", "halt"}` for counts `(1, 3, 10)` respectively; (3) `should_resurrect(f_history, current_step, last_resurrection_step, *, N_e, consec=DEAD_EXPERT_CONSEC_STEPS, rate_limit_steps=RESURRECTION_RATE_LIMIT_STEPS, threshold=None) -> set[int]`; when `threshold=None`, the implementation calls `_dead_expert_threshold(N_e) = 1/(2·N_e)` to derive the effective threshold (at MVP `N_e = 16`, this yields `1/32`); (4) `beta_saturation_warning(β_per_expert: Tensor) -> bool` returning `True` when any `β_i > BETA_SATURATION_WARN = 30.4` (= `0.95 · BETA_MAX = 0.95 · 32`) — there is NO `β_max` parameter (code-review N7 fix: `src/decompmoe/safeguards.py::beta_saturation_warning` signature has no `β_max`; the warning threshold is sourced from the module-level `BETA_MAX` constant via `BETA_SATURATION_WARN: Final[float] = 0.95 * BETA_MAX`); (5) `loss_spike_defense(L_task: float, L_task_ema: float, phase: int, ratio: float = LOSS_SPIKE_RATIO) -> bool` returning `True` when `phase ≥ 3 and L_task > ratio · L_task_ema` — there is NO `*` keyword-only separator before `ratio` (code-review N8 fix: `src/decompmoe/safeguards.py::loss_spike_defense` defines `ratio: float = LOSS_SPIKE_RATIO` as POSITIONAL_OR_KEYWORD); the function ONLY returns the boolean — the LR-scaling action (`LR × LOSS_SPIKE_LR_SCALE = LR × 0.8`) is the CALLER's responsibility (the function emits a "should scale" signal, not the scaling itself). The dead-expert threshold `1/(2·N_e)` replaces the previous hardcoded `1/128` (which was the `N_e=64` instantiation of the same `1/(2·N_e)` rule); at MVP `N_e = 16` this evaluates to `1/32`. The constants `DEAD_EXPERT_CONSEC_STEPS = 200`, `RESURRECTION_RATE_LIMIT_STEPS = 1000`, `LOSS_SPIKE_RATIO = 2.5`, `LOSS_SPIKE_LR_SCALE = 0.8`, `BETA_SATURATION_WARN = 30.4`, `BETA_SATURATION_HALVE = 28.8` are `Final[int]` / `Final[float]` module-level constants (see `src/decompmoe/safeguards.py` 的模块级 `Final` 常量块（`BETA_SATURATION_WARN` / `DEAD_EXPERT_CONSEC_STEPS`）`); the spec references the constant identifiers rather than literal values. The standard step order SHALL be: `Backward → clip_grad_norm(1.0) → optimizer.step() → CentroidDriver.step()` (asserted via documented ordering constant `STEP_ORDER`); the final stage is aligned with `CentroidDriver.step()` — in Phase 4 it is `CentroidDriver(PROJECTED_SGD).step(...)` (Projected SGD + L2 re-projection), and after it the caller MUST explicitly set `c_i.grad = None` because `c_i` is not registered in AdamW and `optimizer.zero_grad()` does not cover it. The ordering constant `STEP_ORDER = ("backward", "clip_grad_norm", "optimizer_step", "centroid_driver_step")` describes **one optimizer step**: under gradient accumulation over `G` micro-batches the `backward` phase spans all `G` micro-batch backward passes while `clip_grad_norm_`, `optimizer_step`, `centroid_driver_step`, and the `L_task` EMA each execute once per optimizer step (`wayfinder` `#req-13`); per-micro-batch EMA updates are forbidden (at `G = 32` they collapse the Phase 3 `0.99` inertia to `0.99^{32} ≈ 0.72498`). **Hand-off note**: no accumulation loop or optimizer-step runner exists in `src/` (formalize-only, `CLAUDE.md` §7); this clause binds the downstream training loop.


**AMP boundary**: only BF16 AMP is supported (experts/attention may run BF16); `GradScaler` MUST NOT be used, and `nan_ladder(1)`'s `skip` action performs `zero_grad` only with no scaler decay. Routing-chain tensors remain FP32 (`wayfinder` `#req-13`). **Hand-off note**: no AMP/training loop exists in `src/`; this binds the downstream training loop.

**Source:** `wayfinder/tickets/A6a-2.md` (initial A6a-2 design intent); change `fix-openspec-doc-bugs` design.md (Decision 7 — threshold parameterization `1/(2·N_e)`); signature mirrors `src/decompmoe/safeguards.py:71-80` at commit `d3689a1`. The `nan_ladder` action Literal member `div_lr_10` (formerly `halve_lr` before archived change `2026-09-13-fix-nan-ladder-action-name-and-loss-spike-test-coverage`) carries the `lr_scale = 0.1` value (LR ÷ 10 per `wayfinder Req 13 Numerical Safeguards (#req-13)` wording, NOT LR ÷ 2 as the legacy name suggested); renaming aligns action name with actual scaling math.; change `2026-09-29-fix-b10-b11-b12-test-guard-fidelity` design.md (Decision 1 — rate-limit boundary pinned: guard defers iff `Δ < R`; `Δ = R` is not deferred; window-partition claim withdrawn as false), change `specify-phase-lifecycle-and-param-groups` design.md (Decision 2)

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
- **THEN** it equals `("backward", "clip_grad_norm", "optimizer_step", "centroid_driver_step")` exactly

#### Scenario: STEP_ORDER is a per-optimizer-step boundary under accumulation
- **WHEN** training accumulates `G` micro-batches before one optimizer step
- **THEN** `STEP_ORDER` applies once per optimizer step (`clip_grad_norm`, `optimizer_step`, `centroid_driver_step` and the EMA updates each run once), while backward spans the `G` micro-batch passes; per-micro-batch EMA is forbidden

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

### Requirement: Spherical L2 Normalization — max(…z…, ε) Formula

The package SHALL provide `spherical_l2_normalize(z, eps=1e-6) -> Tensor` returning `z / max(‖z‖₂, eps)` along the last dimension. The default `eps` SHALL equal `1e-6`. The function SHALL be safe at `z = 0` (no NaN / Inf in output; returns the zero vector).

#### Scenario: Output norm equals 1.0 for `‖z‖₂ ≥ ε` (and 0 for `z = 0`)

- **WHEN** `spherical_l2_normalize(z)` is called for any `z` with `ε ≤ ‖z‖₂ < ∞` — a FINITE norm: an input whose computed `‖z‖₂` overflows to `inf` is OUTSIDE this Scenario's domain (the division `z / inf` then yields the zero vector, whose squared sum is `0`, not `1`) — and which subsumes the prior `‖z‖₂ ≥ 1 − ε` regime (the formula's relevant threshold is `ε`, not `1 − ε`)
- **THEN** **the Scenario heading's "equals 1.0" is a DISPLAY FORM, not a normative equality** — the normative claim is the bound below, not an `==`: `|pow(2).sum(-1) − 1.0| ≤ d_c·eps` where `eps = 2.220446049250313e-16` is the float64 machine epsilon (`2^-52`, the spacing of floats at `1.0`), `u = 1.1102230246251565e-16` is the float64 unit roundoff (`2^-53`), and `d_c` is the last-dimension width — **the bound is DIMENSION-DEPENDENT and this Requirement claims NO fixed multiplier**: the relative-error term that governs a `d_c`-term accumulation is `γ_{d_c−1} := (d_c − 1)·u / (1 − (d_c − 1)·u)`, and that term is strictly increasing in `d_c`, so a guarantee accounting for it is a per-width guarantee. `d_c·eps` is a guarantee ON THE MEASURED RESIDUAL; it is **not** a restatement of `γ_{d_c−1}`, which bounds the accumulation term alone and not the normalisation pipeline as a whole — the pipeline accumulates rounding error at the norm's own summation, the square root, the division, the squaring and the final summation, so no single one of those terms bounds the residual. (The `max(‖z‖₂, ε)` denominator equals `‖z‖₂` for `‖z‖₂ ≥ ε`, so `‖out‖₂ = ‖z‖₂ / ‖z‖₂ = 1` **in exact real arithmetic**; **the exact `== 1.0` equality holds only in exact real arithmetic**.) At the frozen MVP width `d_c = 16` the bound reads `|pow(2).sum(-1) − 1.0| ≤ 16·eps`. The bound above is per-dtype, with `eps` that dtype's machine epsilon (float32: `d_c·eps32`, `eps32 = 1.1920928955078125e-07`). Not every row compares bit-equal to `1.0`, so this Scenario MUST NOT be restated as a bare `==`. `tests/test_sphere.py::test_spherical_l2_normalize_residual_dimension_dependent_bound` guards the dimension-dependent bound across `dim ∈ {8, 16, 32, 128, 512, 1024, 4096, 16384}` in both float64 and float32, and `tests/test_sphere_residual_ratio_protocol.py` checks this Requirement's text against a fresh measurement. The prior `[1 − 2ε, 1]` interval bound from the OLD `+ ε` formula is obsolete)

#### Scenario: Idempotence

- **WHEN** the function is applied twice in succession with input satisfying either `z = 0` (output is `0`) or `‖z‖₂ ≥ ε` (output norm is `1`)
- **THEN** the second application leaves the output unchanged (since for `z = 0` the output is `0` and the second `0 / max(0, ε) = 0` is the identity; for `‖z‖₂ ≥ ε` the first output has norm `1`, so the second `max(1, ε) = 1` denominator gives the identity map)
- **AND WHEN** the input is in the degenerate regime `0 < ‖z‖₂ < ε`
- **THEN** the first application yields `‖out‖₂ = ‖z‖₂ / ε < 1` (sub-unit norm), and the second application normalizes to norm `1` (NOT idempotent in this regime)

#### Scenario: A quoted residual ratio is reconstructible from this Scenario alone

- **WHEN** this Requirement quotes a measured value (a multiplier of `4·eps`, or of `d_c·eps`, or an absolute residual, at a named width and dtype) as evidence for a bound
- **THEN** the Scenario that quotes it MUST state, inline: the sampling distribution, the width, the number of rows per draw, the number of draws, the RNG seed and where it is applied, the width ordering, the aggregation statistic, and **every machine-dependent parameter the measurement's arithmetic depends on** — in particular the dtype and, where the summation order depends on it, the CPU numeric capability. A protocol that omits a parameter the measurement depends on is not a protocol, and the figure it governs is not reconstructible off that machine
- **AND** the aggregation MUST be an **extreme-value** statistic whose expectation is monotone non-decreasing in the number of sampled rows. A ratio quoted without its row count is therefore not portable: a smaller sample yields a systematically smaller worst case, and comparing two such ratios across different protocols is a category error rather than a disagreement
- **AND** every width this Requirement quotes MUST appear in the scanned width set of the guarding test, so no quoted width is asserted without a machine check behind it. A width quoted in prose but absent from the guard is an **unverified claim** and MUST be either added to the guard or explicitly labelled as not reproduced
- **AND** the quoted **value** MUST be compared, by a machine check, against a fresh re-measurement under that protocol; a guard that only establishes that the width appears in a scan set does **NOT** discharge this clause, because a width can be scanned while the figure quoted for it is wrong
- **AND** the guard test MUST NOT be the sole carrier of the protocol; the Scenario quoting the figure MUST carry it, so a reader can reconstruct the ratio without reading test source

---

**Routing-chain frame note**: the per-dtype bounds in this Requirement are **primitive-level** statements; the production geometric routing chain MUST call this primitive in float32 only (the routing-chain FP32 frame of `wayfinder`), with BF16/FP16 storage promoted to float32 first. BF16/FP16 bounds do NOT authorize reduced-precision routing.


### Requirement: Beta Parameterization Operational Domain — D1 Module-Level Constants

The package SHALL provide `inverse_temperature(gamma) -> Tensor` implementing the **parameterization-space** form `β = β_min + (β_max − β_min) · σ(γ)` with `β_min == 0.1` and `β_max == 32`. The package SHALL additionally provide `phase4_inverse_temperature(gamma_p) -> Tensor` implementing the **operational-domain** form `β^eff = 1 + 31 · σ(γ')` used in Phase 4 (the parameterization-space floor `0.1` and the operational-domain floor `1.0` are intentionally decoupled — the latter prevents routing resonance at runtime, the former keeps `σ'(γ)` non-degenerate in the cold-start region). The package SHALL provide `gamma_reset_for_phase4(beta_p3) -> float` implementing `γ' = ln((β_{p3} − 1) / (32 − β_{p3}))`; the worked example `gamma_reset_for_phase4(16.0) ≈ −0.0645385...` MUST hold within `abs=5e-6` — the half-unit of its 5-decimal display literal `−0.06454`, the bound `wayfinder` req-26 requires (the previous `abs=1e-4` was `20 ×` that half-unit); the exact value `ln(15/16) = −0.06453852113757117167292391568` (mpmath; the float64 value `math.log(15) − math.log(16) = −0.064538521137571081` is the impl-frame result of a naive two-log evaluation, NOT the exact value) sits `1.4788e-06` from that literal. The domain of `gamma_reset_for_phase4(beta_p3)` is `1 < beta_p3 < 32` (both log arguments must be strictly positive); an out-of-domain `beta_p3` (including NaN and ±inf) MUST raise `ValueError` whose message names `gamma_reset_for_phase4`, and the closed form MUST be verified at in-domain points other than the `16.0` worked example. The canonical learnable inverse-temperature parameter is the per-expert vector `gamma ∈ R^{N_e}` (shape `(N_e,)` at MVP); `inverse_temperature(gamma)` MUST accept this vector and return a same-shape per-expert `β_i` tensor and remain differentiable w.r.t. `gamma`. `beta_effective(gamma_p: float, phase: int, step: int, total_steps: int = 100_000) -> Tensor` is the non-differentiable schedule-layer scalar helper (casts through `float()`/`torch.as_tensor`, returns a leaf tensor) and MUST NOT be used for gradient-carrying forward/backward. It returns `1.0` for `phase == 1`, `Clamp(inverse_temperature(gamma), 1.0, phase_beta_max(phase, step))` for `phase ∈ {2, 3}` (where `phase_beta_max(phase, step)` is the **time-varying** schedule ramp under the **pinned** linear-interpolation convention `phase_beta_max(phase, step) = box(phase).lo + (box(phase).hi − box(phase).lo) · (step − phase_start) / (phase_end − phase_start)` with `phase_end` exclusive: Phase 2 range `[6_000, 26_000)` ramp `1.0 → 4.0` (so `phase_beta_max(2, 6_000) = 1.0` exact at boundary start, `phase_beta_max(2, 16_000) = 2.5` exact at midpoint, `phase_beta_max(2, 25_999) = 1 + 3·19_999/20_000 = 3.99985`); Phase 3 range `[26_000, 56_000)` ramp `4.0 → 16.0` (so `phase_beta_max(3, 26_000) = 4.0` exact at boundary start = `box(3).lo`, `phase_beta_max(3, 41_000) = 4 + 12·15_000/30_000 = 10.0` exact at midpoint, `phase_beta_max(3, 55_999) = 4 + 12·29_999/30_000 = 15.9996`). `phase_beta_max` is **distinct** from the static `phase_beta_box(phase).hi` and the `step` parameter is required), and `phase4_inverse_temperature(gamma_p)` for `phase == 4`. The module SHALL export `MAX_GRAD_PER_C: Final[float] = 32.0` (operational-domain worst case, all domains), `MAX_GRAD_PER_CI: Final[float] = 32.0` (the centroid-side twin of `MAX_GRAD_PER_C`; `∂logit/∂c_i = β·C`), and `MAX_GRAD_PER_GAMMA: Final[float] = 15.95` (**parameterization-space** worst case derived as `σ'(0) · 2 · (β_max − β_min) = 0.25 · 2 · 31.9 = 15.95`, where `σ'(0) = 0.25` is the sigmoid derivative at `γ = 0` and the inner-product factor `|Cᵀc − 1|_max = 2` is the antipodal extreme; the **operational-domain Phase 4** worst case is `σ'(0) · 2 · 31 = 0.25 · 2 · 31 = 15.5` at `γ' = 0` (canonical export per `beta.py::MAX_GRAD_PER_GAMMA_PHASE4` `MAX_GRAD_PER_GAMMA_PHASE4: Final[float] = ANTIPODAL_INNER_EXTREME * _MAX_GRAD_BETA_PHASE4_INTERNAL`); the two constants live in different domains and MUST NOT be conflated).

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
