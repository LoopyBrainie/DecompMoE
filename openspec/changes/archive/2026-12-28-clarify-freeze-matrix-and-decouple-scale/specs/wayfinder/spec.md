# Spec Delta

## MODIFIED Requirements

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

### Requirement: No Shared Expert (Pure Geometric Routing)

**Topology scope** — under mount topology (i) (replace-FFN) of `Req 3` `#req-3`, the system MUST NOT include a shared expert. Under optional topology (ii) (after-Dense-FFN), the resident Dense FFN branch is explicitly exempt from this prohibition per `Req 3` `#req-3`; the geometric routing residual MUST NOT introduce any additional shared expert beyond that topology (ii) branch. The forward equation MUST remain exactly `x_out = h + Σ_{i ∈ I_k} p_i · Expert_i(m)` with the Pre-Norm mount `m = Norm(h)` (`Norm` per `Req 3` `#req-3`; `Req 8` `#req-8`). The system MUST preserve three mathematical guarantees: (1) no variance drift `Var[Δx | x] ≤ σ_e²`; (2) no slot encroachment between experts; (3) alignment with Mixtral's active-parameter accounting. The guarantees depend on the dual premise that experts are independently initialized and the training run is long enough for them to differentiate; the cross-covariance being approximately zero is a derived property, not an enforced one.


**Initialization variance contract (`σ_e²`)**: `σ_e²` denotes the per-expert conditional output variance at canonical initialization, `σ_e² := max_{m ∈ M_pre} Var_{W_i}[Expert_i(m) | m]`, where `M_pre` is the canonical Pre-Norm input frame of `Req 3` `#req-3` (`Norm` gain 1, RMS 1) and `W_i = {W_g, W_u, W_d}` are independent `N(0, 0.02²)` draws per `Req 9` `#req-9`. `σ_e²` is a derived quantity of initialization and input frame, not an independent tunable constant. Under the cross-covariance ≈ 0 premise, the residual increment satisfies `Var[Δx | x] = Σ_i p_i² σ_e² + cross-covariance ≤ σ_e²` because `p_i ≥ 0` and `Σ p_i = 1` imply `Σ p_i² ≤ 1`.

**Source:** `wayfinder/tickets/A5-2.md`, change `specify-router-block-and-grad-accum` design.md (Decision 2), change `specify-expert-lifecycle-and-precision` design.md (Decisions 1–4), change `clarify-freeze-matrix-and-decouple-scale` design.md (Decision 2)

#### Scenario: Forward formula strictness
- **WHEN** the routing layer is reviewed in topology (i)
- **THEN** the only summand over experts is `Σ_{i ∈ I_k} p_i · Expert_i(m)`; no separate shared branch exists. Under optional topology (ii), the resident Dense FFN branch of `Req 3` `#req-3` is outside the geometric sum and explicitly exempt from this no-shared-branch check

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
