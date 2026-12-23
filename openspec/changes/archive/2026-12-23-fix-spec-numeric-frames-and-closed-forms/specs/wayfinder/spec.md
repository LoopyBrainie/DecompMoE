# Spec Delta

## MODIFIED Requirements

### Requirement: Loss Composition

The system MUST train with `L_total = L_CE + α · L_lb + λ(t) · L_sep`, where `α = 0.01` is the Switch-style fixed weight on `L_lb`, and `λ(t)` follows a staged schedule: `0` in Phases 1–2, a cosine ramp from `0` to `0.001` during Phase 3 (`λ(step) = 0.5 · (1 − cos(π · (step − 26_000) / 30_000)) · 0.001` for `step ∈ [26_000, 56_000)`), and `0.001` fixed in Phase 4.

**L_lb closed form**: `L_lb = N_e · Σ_i f_i.detach() · P_i`, where `f_i ∈ [0, 1]` is the per-expert hard routing fraction (averaged over the batch), `f_i.detach()` blocks gradient flow through `f_i`, and `P_i = (1/T) · Σ_t p_i(C_t)` is the per-expert differentiable soft routing probability averaged over the T tokens. The gradient path MUST run through `P_i` only (back into `logit → (C, c_i, β)`); `f_i` is treated as a non-differentiable importance weight.

**L_sep closed form (canonical Frobenius form)**: `L_sep = (‖C^T C‖_F² − N_e) / (N_e · (N_e − 1))`. The diagonal of `C^T C` contributes `N_e · 1` to the squared Frobenius norm (subtracted out), and each off-diagonal pair `(c_i, c_j)` with `i ≠ j` is counted twice (once as `(i, j)`, once as `(j, i)`). The equivalent `Σ_{i<j}` form MUST be `L_sep = (2/(N_e(N_e − 1))) · Σ_{i<j} (c_i^T c_j)²`; the `Σ_{i<j}` form with factor `1/(N_e(N_e − 1))` (half the canonical) is INCORRECT and MUST NOT appear.

The system MUST keep the notation distinction between per-token `C_t^l` and per-expert `C` matrix unambiguous.

**Source:** `wayfinder/tickets/A6a-1.md`

#### Scenario: Phase-driven lambda schedule
- **WHEN** training progresses through the schedule
- **THEN** `λ(t)` equals the staged values (0 / cosine ramp / 0.001 fixed) and the separation term is never non-zero in Phases 1–2

#### Scenario: L_lb gradient flows through P_i
- **WHEN** `L_total` is back-propagated
- **THEN** `∂L_lb / ∂P_i ≠ 0` (the `P_i` path is differentiable), while `∂L_lb / ∂f_i ≡ 0` (the `f_i.detach()` path is blocked)

#### Scenario: L_sep closed form (Frobenius)
- **WHEN** `c_centroids ∈ R^{N_e × d_c}` lies on the unit sphere
- **THEN** `L_sep == (‖C^T C‖_F² − N_e) / (N_e · (N_e − 1))` within `1e-6`; the diagonal `N_e` term is subtracted exactly once

### Requirement: Hybrid Three-Layer Phase Triggers

The system MUST combine three trigger layers: (Layer 1) Time-Driven hard cut at the 1 K / 6 K / 26 K / 56 K / 100 K boundaries; (Layer 2) State-Driven Advisory signals — normalized entropy `R_H`, load skew `S_load`, β saturation ratio `R_β-sat`, and overlap index `L_sep / WB` (where `WB` is the per-expert orthogonality baseline the advisory ratio normalizes against, inherited from `wayfinder/tickets/A6b-2.md` (Layer-2 advisory-signal definition); a ratio `> 2.0` indicates severe centroid clustering / territory overlap). **Historical note (the WB literal):** `wayfinder/tickets/A6b-2.md` names `WB = 0.0476`; that literal carries no derivation and no recomputation entry point, and it **conflicts with** the analytically derivable uniform-centroid baseline `E[L_sep] = 1/d_c = 0.0625` at `d_c = 16` recorded in `wayfinder/tickets/A8-2.md` — so per `governance` req-gov-5 an (a)-only literal MUST NOT stand as a normative threshold, and the two values MUST NOT be treated as equivalent; neither is implemented, and `WB` is recorded here as historical, not as a live numeric requirement. **Deferral note (Layer 2):** the two concrete Layer 2 thresholds the ticket names (the `WB` literal and the `> 2.0` severe-clustering ratio) are **advisory-only and unimplemented in the MVP skeleton** — `advisory_signals()` is a pure passthrough that returns its four keyword arguments unchanged, and neither threshold appears as an executable literal in `src/decompmoe/` or `tests/`. The deferral is registered as a hand-off in the change that introduced Layer 2 and recorded in `tests/test_schedule.py::test_advisory_signals_read_only`; it is stated here so the spec body is no longer the only place lacking the annotation) — read-only and advisory only (never auto-trigger a transition); (Layer 3) Hard Cutoff at 100 K steps. Real-time monitoring of `D_c` (per-expert geodesic spread) MUST be excluded;` `D_c` remains an offline metric due to its `O(N_e²)` cost and unstable threshold.

**Source:** `wayfinder/tickets/A6b-2.md`

#### Scenario: Advisory signals not to auto-trigger
- **WHEN** an advisory signal crosses any threshold before its corresponding time-driven boundary
- **THEN** the system logs the advisory but does NOT advance the phase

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

### Requirement: Beta Parameterization Space vs Operational Domain

The system MUST maintain a clean separation between two domains: the **parameterization space** (`β^param(γ) = 0.1 + 31.9 · σ(γ)`, theoretical interval `[0.1, 32]`) and the **operational domain** (per-phase effective `β^eff`). `β_min = 0.1` exists in parameterization space to keep `σ'(γ)` non-degenerate in the cold-start region (e.g., `γ_init ≈ −3.5` gives `β_0 ≈ 1.035` with healthy gradient `σ'(−3.5) ≈ 0.02845`, verified at 50-digit mpmath precision `σ'(−3.5) = 0.0284530238797355598396878271273`; lowering the floor to `1.0` (i.e., switching to the counterfactual parameterization `β = 1.0 + 31.0 · σ(γ)`) would require `γ_init ≈ −6.7835`, with `σ'(-6.7835) ≈ 1.130e-3`, a 25× gradient starvation). The operational floor `1.0` is independent and exists to prevent routing resonance at runtime. Per-phase effective `β^eff`:

- Phase 1: `β^eff = 1.0` (fixed, regardless of `γ`).
- Phase 2–3: `β^eff = Clamp(β^param(γ), 1.0, β_max(t))` where `β_max(t)` is the phase schedule (`1.0 → 4.0` Phase 2, `4.0 → 16.0` Phase 3).
- Phase 4: `β^eff = 1 + 31.0 · σ(γ')` — continuous reparameterization. On Phase 4 entry, `γ` is reset to `γ' = ln((β_{p3} − 1) / (32 − β_{p3}))` so `β^eff` is continuous at the boundary, and AdamW momentum for `γ` is reset. This avoids the hard-clamp gradient-zero trap at the `[1.0, 32.0]` box boundary.

**Source:** `wayfinder/tickets/A4-1.md`, `wayfinder/tickets/A6b-1.md`, change `2026-09-28-fix-a2-a3-a4-residual-precision-claims` design.md (Decision 3 — counterfactual `γ_init` last-digit rounding correction; exact 50-digit mpmath value `−6.783545399795103364342` derived from `β_0 = 0.1 + 31.9·σ(−3.5) = 1.035060160968266571803`), change `2026-10-04-phase2-gamma-reset-ramp-closure` design.md (Decision 1 — Phase-2 entry γ reset and the Phase-2/3 gradient-path boundary; the two added Scenarios)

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
- **AND** the lower clamp MUST NOT engage in Phase 2 — the prior behaviour pinned `β^eff` at `1.035` from step `6_233` onward (because `phase_step_frozen_names(2)` includes `beta_i`, so `γ` was frozen at `γ_init` and `β^param ≡ 1.035060`), which violated Req 14 (Five-Phase Time-Driven Schedule)'s `1.0 → 4.0` ramp; the arrival step of any `β^param`-driven traversal MUST NOT be relied upon, because it is not determined by this spec — it depends on `lr` and the weight-decay coefficient, neither of which is pinned

#### Scenario: The γ gradient path exists only from Phase 4 onward

- **WHEN** `γ` is a tensor with `requires_grad = True`, and `β^eff` is composed as the constant `1.0` for phase 1, as `Clamp(inverse_temperature(γ), 1.0, phase_beta_max(phase, step))` for phases 2–3, or as `phase4_inverse_temperature(γ)` for phase 4
- **THEN** `∂β^eff/∂γ ≡ 0` for phases 1–3 — Phase 1 is the constant function `1.0`, Phases 2–3 are upper-clamp saturation at `cap(t)`
- **AND** for Phase 4 at the reset point `γ' = ln(15/16)`, `σ(γ') = 15/31` and `σ'(γ') = (15/31)(16/31) = 240/961`, so `∂β^eff/∂γ' = 31 · σ'(γ') = 240/31 ≈ 7.7419355`
- **AND** the three gradient quantities MUST NOT be conflated: `7.75 = 31·σ'(0)` is the **upper bound at `γ' = 0`** (exported as `MAX_GRAD_PER_GAMMA_PHASE4 / 2`); `240/31` is the **slope at the reset point**; `0.9077 = 31.9·σ'(−3.5)` is a **parameterization-space** quantity at `γ_init` and is NOT an operational-domain value
- **AND** the schedule-layer helper `beta_effective` MUST keep taking `gamma_p: float` and returning a leaf tensor (`requires_grad = False`, `grad_fn = None`) — the differentiable primitives remain `inverse_temperature` and `phase4_inverse_temperature` in `decompmoe/beta.py`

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

### Requirement: Resurrection Perturbation Per-Expert Contract — Single-Event Wrapper

The Dead Expert Splitting Resurrection pathway (Req 13 (Numerical Safeguards)) MUST perturb the **single cloned expert** (centroid and/or expert weights) — not the per-expert routing frequency vector `f_per_expert`. The perturbation API `resurrection_perturb_distribution(f_per_expert, target_idx, eps_std=0.05, *, dim: int | None = None)` MUST accept `f_per_expert` as the leading positional argument with **shape `(..., N_e)`** — the trailing axis MUST equal `N_e` and leading dims are arbitrary (canonical call sites pass `(N_e,)`, `(T, N_e)`, or `(B, N, N_e)`). Layer 2 shape enforcement (wrapper-side, at this wrapper): `f_per_expert.shape[-1] == cfg.N_e` pair-check. The vacuous self-check `f_per_expert.shape[-1] == β_per_expert.shape[0]` (which is identically true given `f_per_expert = β_per_expert.detach()` inside this wrapper, where `shape[-1] == shape[0]`) was an earlier draft and was corrected by commit `0b2202e` to anchor on the spec-defined `cfg.N_e`. Layer 1 primitive-side enforcement (`ndim ≥ 1`) is described in Req 28 (Resurrection Perturbation Per-Expert Contract). `target_idx` is a positional integer, `eps_std=0.05` is a positional-or-keyword perturbation scale, and `dim` is a **keyword-only** parameter sourcing the per-expert dimensionality. `dim=None` MUST raise `TypeError`. The returned tensor MUST have leading dimension `dim` — corresponding to a single expert slot — NOT the `(N_e,)` shape of `f_per_expert`. The β double-write semantic (`β_i ← 0.85 · β_{j*}` and `β_{j*} ← 0.85 · β_{j*}`) is defined in Req 13 (Numerical Safeguards); this wrapper additionally guarantees same-call-stack execution (see wrapper contract paragraph below). (References Req 13 (Numerical Safeguards).)

**The canonical single-event API is `resurrect_expert(i, j_star, β_per_expert, c_centroids, cfg) -> tuple[Tensor, Tensor]`** which returns `(c_perturbed, β_per_expert_new)` and guarantees that the centroid perturbation and the β double-write happen in the **same Python call stack** — no `yield` / `await` / background-task scheduling between the two operations. Callers MUST use `resurrect_expert` for the resurrection pathway; the two primitives `resurrection_perturb_distribution` and `apply_resurrection_beta_decay` remain available for low-level composition but their separate invocation does NOT satisfy the "same resurrection event" contract above. The wrapper signature takes `cfg: MVPConfig` so the per-expert dimensionality `cfg.d_c` is sourced from the canonical config rather than re-derived from `β_per_expert.shape` (which would conflate centroid dimension with the `N_e` routing dimension — the very bug the per-expert contract exists to prevent). It additionally takes `c_centroids: Tensor` of shape `(N_e, d_c)` as a **required per-call argument**, because Req 28 (Resurrection Perturbation Per-Expert Contract)'s "perturb the single cloned expert" is unsatisfiable without it: neither `MVPConfig` nor `β_per_expert` carries a centroid, and a per-call parameter is the correct home for it because the donor differs on every resurrection event, whereas `MVPConfig` is a frozen configuration singleton. **The clone source is row `j_star` (the donor), not row `i`** — `i` is the dead expert whose own centroid is exactly the degenerate quantity the resurrection exists to replace, and this matches the β double-write, which likewise reads its pre-write value from `β_per_expert[j_star]`. A wrapper that cloned row `i` would be a no-op dressed as a resurrection.

**Source:** `wayfinder/tickets/A6a-2.md` (initial A6a-2 design intent); change `fix-math-consistency-audit-2026-08` design.md (Decision 4 — per-expert perturbation contract); signature mirrors the `resurrect_expert` function in `src/decompmoe/safeguards.py` at commit `263ac19 feat(safeguards): per-expert resurrection perturb shape + same-event beta decay` (Layer 2 wrapper-side anchor `cfg.N_e` per commit `0b2202e fix(safeguards): replace vacuous β-length self-check with cfg.N_e meaningful guard` at the `cfg.N_e` guard inside `resurrect_expert`)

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

---
