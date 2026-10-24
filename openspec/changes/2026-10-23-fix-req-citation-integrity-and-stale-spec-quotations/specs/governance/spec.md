# Spec Delta

## MODIFIED Requirements

### Requirement: Test Guard Precision for Closed-Form Numerical Claims

The system MUST guard every spec-anchored closed-form numerical claim such that the **assertion form matches the numerical type** of the claim, per `CLAUDE.md` §6 第 8 条's "对账方式依数值类型二分" (amended by commit `bec147d` 2026-09-07 21:21:31 to introduce the integer-vs-float binary exemption; sync-amended in `CLAUDE.md` §3 by commit `83a0503` 2026-09-07 22:02:52). Concrete obligations:

1. **Closed-form integer claims** — claims whose values are exact integers (e.g. `P_total = 452_329_984`, `P_active = 100_008_448`, `P_router/layer = 32_896`, per-layer MoE FLOPs `33_554_432`, total MoE FLOPs `134_217_728 = 4 × 33_554_432`, per-head extraction MACs `33_168 = macs(8, 128, 16) = H_kv·(2·d_k·d_c + d_c[bias]) + H_kv·d_c[L2-step2] + H_kv·d_c[cross-head mean, step 3] + d_c[L2-step4]`, expert parameters `N_e · 3 · d_model · d_ffn = 16 · 3 · 1024 · 2048 = 100_663_296`) MUST use **bare `==` integer equality** (Python `int == int`) — NOT `pytest.approx(...)` in any form.  The reason is version-independence, not a formula. `pytest.approx` performs a FLOATING-POINT comparison of an integer, and its tolerance semantics depend on the pytest version. [measured on pytest 9.1.1 / python 3.14.8; pyproject.toml does not pin pytest, so this is environment-scoped; recomputable via change 2026-10-02-corr-pytest-approx-abs-semantics evidence/pytest_approx_semantics.py] When `abs` is supplied and `rel` is left at its default of `None`, the tolerance is EXACTLY `abs` -- the `tolerance` property returns before reaching the `max` branch -- so `abs=0` does NOT degenerate to a magnitude-scaled relative tolerance. Bare `==` is required because it is the only form whose zero tolerance is decidable and independent of the pytest version, at every magnitude.

2. **Closed-form float claims** — claims whose values carry floating-point rounding (e.g. bisection-derived Voronoi angles `θ_Voronoi(16, 16) ≈ 1.1735 rad`, FLOPs ratios involving divisions, percentile invariants from sampling) MUST use `pytest.approx(value, abs=...)` with the tolerance matching the closed-form computation's actual precision — NOT bare `==`. Bare `==` on a float closed-form claim would coerce silently and defeat the spec's "数值直接对账, 禁止文字断言" intent. **Exception — 4-decimal spec display literals**: a spec value displayed at 4 decimals is a *display form*, not a higher-precision claim, and is pinned at its own precision by exact `round(x, 4) == literal` — the rule `decompmoe-skeleton` req-6 already mandates for `θ_Voronoi` (`round(θ, 4) == 1.1735`). Such a literal MUST NOT be paired with an `abs=` tolerance wider than the 4dp half-unit `5e-5`, which is `2×` over-wide and admits values that do not round to the literal. The underlying higher-precision claim, where one is separately stated, is still guarded per this obligation.

3. **Bisection-derived Voronoi angles** (specialized float case) — claims whose test values come from `canonical_voronoi_angle(N_e, d_c)` (which solves `½ · I_{sin²θ}((d_c − 1)/2, 1/2) = 1/N_e` via bisection) MUST use `pytest.approx(value, abs=1e-6)` — NOT `abs=1e-4` or wider — because the bisection residual `|½ · I_{sin²θ}(7.5, 0.5) − 1/N_e|` at the canonical root is `< 1e-9` (measured residual at the canonical literal is `1.4635872379108090131680874e-17` at N_e=16 and `1.9420345120803994000206689e-18` at N_e=64). **Provenance of that pair — the 16-significant-digit decimal literal, NOT the bisection stopping criterion and NOT float64 round-off**: the true roots are `1.173547425919717470035061837345` (N_e=16) and `1.020506824783713211959619991906` (N_e=64) at mpmath `dps=120` via the **4-argument regularized form** `betainc(a, b, 0, x, regularized=True)` — the 3-argument form returns the COMPLEMENT `1 − I_x` and MUST NOT be used, per obligation 4 — so the literals sit `+2.99649e-17` rad and `−1.19596e-17` rad from them respectively, and the two quoted residuals are the DIRECT evaluation `|G(literal) − 1/N_e|` at those exact decimals (reproduced to `2.5e-28` at N_e=16 and `8.3e-27` at N_e=64, relative, at mpmath `dps=120`). The FIRST-ORDER map `Δθ · G'(θ₀)` with `G'(θ₀) = 0.4884332582187279` / `0.16238262698937345` reproduces them to `1.32e-14` and `3.80e-14` relative, and the ROUNDED offsets quoted above reproduce them only to `1.27e-6` and `1.67e-6` relative. The attribution to the literal's distance from the true root therefore HOLDS; the word “exactly” does not. The bisection stopping criterion the implementation actually uses is NOT a residual criterion: `sphere.py::_cap_radius` stops on an ABSOLUTE `θ` bracket (`hi − lo < 1e-13`), which admits `|Δθ| ≤ 1e-13` rad and hence residuals up to `G'(θ₀)·1e-13` = `4.88e-14` at N_e=16 and `1.62e-14` at N_e=64 — three orders of magnitude above what is observed. (Had the criterion been the residual form `|G − 1/N_e| < 1e-13`, it would instead admit `|Δθ| ≤ 1e-13/G'(θ₀)`, i.e. `2.04736e-13` rad at N_e=16 and `6.15829e-13` rad at N_e=64, hence residuals up to `1e-13`; that form is NOT the code's.) Recomputable via change 2026-10-02-repair-spell-numeric-literal-provenance evidence/_alpha_forensics.py and change `2026-10-19-repair-voronoi-frame-attribution-and-mc-seed-provenance` evidence/measure_frames.py.; `tests/test_sphere.py::test_voronoi_residual_below_1e_minus_9`),  and because a 6dp TRUNCATED literal carries a truncation error strictly below `1e-6` (`5e-7` is the round-half-up half-unit, not the truncation bound: `trunc6(0.9999999) = 0.999999` has error `9e-7`, which exceeds `5e-7`). `1e-6` is therefore a defensible guard, but it is NOT the minimum the 6dp display format permits -- measured, `abs=4.3e-7` already passes for `1.173547`. The **canonical Voronoi half-angle** for `(N_e=16, d_c=16)` is `1.1735474259197175 rad`, the root of the defining equation rather than any implementation's output. The **spec-referenced test literals** are this canonical value **truncated** to 6dp (truncation, not rounding-half-up: `1.1735474259197175` truncates at the 7th decimal to `1.173547`, diff `4.259e-7`, within the `1e-6` tolerance). This truncation rule governs EVERY 6dp rendering of a canonical Voronoi half-angle in a peer spec — a Requirement body stating the returned value MUST truncate, exactly as the test literals do, so that one capability carries one rounding convention.  Note that `pytest.approx(expected, abs=1e-6)` applies a tolerance of EXACTLY `1e-6`: the `rel` default is `None`, not `1e-6`, and the tolerance property returns the absolute tolerance before reaching the `max` branch. [measured on pytest 9.1.1 / python 3.14.8; pyproject.toml does not pin pytest, so this is environment-scoped; recomputable via change 2026-10-02-corr-pytest-approx-abs-semantics evidence/pytest_approx_semantics.py] The measured truncation diffs `4.259e-7` / `6.216e-7` / `8.248e-7` all sit below it, and the tolerance is NOT tightened. Of the three literals only TWO discriminate against a defective integrator: measured against the pre-fix outputs, `1.173547` is `1.275e-6` away and `1.165847` is `1.297e-6` away, both outside the applied criterion, whereas `1.020506` is only `8.34e-7` from its pre-fix output `1.0205068335735599` and therefore passes either way. The guard's discriminating power comes from the `(N_e=16)` and `(N_e=17)` literals; a regression that moves only the `(N_e=64)` value MUST be caught by the `round(θ, 4) == 1.0205` display guard or by the true-frame residual, not by this literal; the `(N_e=64, d_c=16)` literal is `1.0205068247837132` truncated to `1.020506`, and the `(N_e=17, d_c=16)` literal is `1.165847`. These literals are pinned at `tests/test_sphere.py::test_voronoi_monotone_in_ne` and `tests/test_sphere.py::test_voronoi_canonical_N_e_dependence` (restored by change `fix-review-findings-voronoi-precision-and-lineage`, after commit `3dd1104` had deleted them and left a tautological self-check). These test literals are distinct from the **canonical spec literal** `67.24° (≈ 1.1735 rad)` declared in `wayfinder` Req 11 4070 MVP Hyperparameter Set (the bisection-perspective 4dp form of `1.1735474259197175`). This obligation's `abs=1e-6` scopes **angle** literals only: the derived `versine` `1 − cos θ` is not an angle claim, and is instead governed by the 4-decimal-display exception in obligation 2.

4. **Residual frame disambiguation** — claims of "< 1e-9" or similar precision bounds on bisection Voronoi output MUST specify the reference regularized incomplete beta implementation AND the **evaluation point**, and MUST NOT report one measured value under two different frame labels:
   - **impl-internal reference**: `src/decompmoe/sphere.py::_cap_area` evaluated at `float64(1.1735474259197175)` yields `|½·I_{sin²θ}(7.5, ½) − 1/16| = 9.71445146547012e-17` (N_e=16) and `3.469446951953614e-17` (N_e=64, at `float64(1.0205068247837132)`) (`< 1e-9` ✓). This frame carries the float64 representation of the evaluation point plus `_betainc_regularized`'s own quadrature error; it is NOT the bisection stopping criterion.
   - **true closed-form reference** (mpmath, 4-argument form `betainc(a, b, 0, x, regularized=True)` — the 3-argument `betainc(a, b, x, regularized=True)` returns the COMPLEMENT `1 − I_x`, not `I_x`, and MUST NOT be used) evaluated at the **exact decimal** `1.1735474259197175` yields `1.4635872379108090131680874e-17` (N_e=16) and `1.9420345120803994000206689e-18` (N_e=64) (`< 1e-9` ✓).
   The two frames MUST agree to `< 1e-9` **and MUST NOT be quoted as a single shared value**. They are measured at different numbers: the true frame consumes the exact decimal, the impl frame consumes `float64(θ)`, and `float64(1.1735474259197175) = 1.1735474259197174` lies `7.92941e-17` below the true root. The gap therefore decomposes as `G'(θ₀)·|float64(θ) − θ_exact|` (N_e=16: `3.87299e-17`) plus `_betainc_regularized`'s quadrature remainder (N_e=16: `5.84146e-17`), and **exact coincidence is unreachable at either measured evaluation point**: `float64` of the two literals differs from the exact decimals by `−1.09259e-16` (N_e=16) and `+4.00235e-17` (N_e=64), measured as `Decimal(float(lit))` against `Decimal(lit_text)` and NOT inferred from Python's shortest-round-trip `repr`, which displays an equality that does not exist. This is a measured property of the two points above, not a universal about 16-significant-digit decimals — a decimal that is float64-representable at that width (e.g. `1.500000000000000`) coincides exactly — so no universal is asserted here. A divergence between the frames beyond that decomposition is a defect signal rather than a matter of which one to quote; a coincidence claim is not available as a verdict. **Consequence**: no bisection Voronoi residual test may serve as its own independent guard on the integrator; the independent guard is the 6dp literal test of obligation 3, whose `(N_e=16)` and `(N_e=17)` truncated literals fail against a defective integrator (measured `1.275e-6` and `1.297e-6`, both outside the applied criterion, which is exactly `1e-6` (see obligation 3); the `(N_e=64)` literal does not discriminate — see obligation 3 for the split and for which guard covers it instead).

5. Every assertion described in obligations 1, 2, 3 and 7 (and the frame-disambiguation obligation 4) MUST embed `f"actual={...}"` in its failure message so a numerical regression surfaces the actual computed value at the assertion site (per `CLAUDE.md` §3 TDD convention).

6. **Tightening a test literal MUST NOT silently invalidate a stated proximity bound.** When a Scenario pins a 6dp test literal against a stated proximity bound, changing that literal MUST either (a) leave the bound satisfied, or (b) realign the bound to the actual precision the Scenario prescribes. A Scenario that carries a proximity bound numerically tighter than its own normative `pytest.approx(..., abs=...)` tolerance is **inconsistent with its own guard** — the bound is prose-only, carries no separate assertion, and MUST therefore be stated at the same magnitude as the normative tolerance rather than at an unverified tighter value. (For the bisection Voronoi Scenario the normative tolerance is `abs=1e-6`, so any stated proximity bound MUST be `1e-6`; the measured literal-to-canonical diffs are `4.259e-7` / `6.216e-7` / `8.248e-7` for `1.173547` / `1.165847` / `1.020506` respectively, so the third literal would violate a `3e-7` bound.)

7. **Monte-Carlo-derived statistical claims** (specialized non-closed-form case) — claims whose test values come from a RANDOMIZED ESTIMATOR rather than from a closed-form or deterministic root-find MUST use a **statistical tolerance derived from that estimator's own standard error**, and MUST NOT use bare `==` (the value is a random variable, not a constant to be pinned) and MUST NOT use the `abs=1e-6` of obligation 3 (which is calibrated to a deterministic bisection noise floor of `< 1e-9` and is therefore meaningless for a sampling estimator — it would be either vacuous or permanently red). Specifically the assertion MUST: (a) state, in a comment or docstring adjacent to the assertion, the estimator's standard error `σ` and the resulting tolerance, including the sample count and seed that produce it; (b) derive `σ` from the estimator's own structure rather than from an observed run, so the tolerance does not shrink to fit whatever the code happened to print; (c) carry an `f"actual={...}"` message per obligation 5. Worked instance: `src/decompmoe/sphere.py::voronoi_angle` samples `VORONOI_AREA_SAMPLES = 1_000_000` probes and returns `θ̂ = (1/N_e)·Σ_i G⁻¹(A_i)`; at the MVP point `(N_e=16, d_c=16)` the derivation MUST respect the exact constraint `Σ_i A_i ≡ 1` — every probe is assigned to exactly one `argmax` owner, so `Σ_i n_i = M` identically and `Σ_i ε_i ≡ 0` for `ε_i := A_i − 1/N_e`. The first-order term of `θ̂ − G⁻¹(1/N_e)` therefore cancels EXACTLY; the leading fluctuation is second order, `(1/(2N_e))·g''·Σ_i ε_i²` with `g'' = [G⁻¹]'' = −G''/G'³ = −24.6210` and `G'(θ₀) = 0.4884333`, both evaluated at the canonical root `θ₀ = 1.1735474259197175` (the previously quoted `−24.6207` and `0.488436` were the values at the stale pre-fix output `1.1735482746999482`, where `G' = 0.4884356933202041` and `g'' = −24.62068855018792`; the two evaluation points differ by `8.5e-7` rad, which moves the 5th significant digit of the derivatives but the downstream `SE = 1.461e-5°` and `5σ = 7.31e-5°` only by `2.6e-6` relative), so `Var(Σ_i ε_i²) ≈ 2·N_e·(A(1−A)/M)²` and the spread scales as `1/M`, NOT `1/√M`. That gives a mean standard error of `1.461e-5°` and `5σ = 7.31e-5°`, corroborated by a measured cross-seed SD of `1.5331e-05°` over the 8 seeds `0 / 1 / 7 / 42 / 123 / 999 / 20260929 / 31337` at `VORONOI_AREA_SAMPLES = 1_000_000` on the crosspolytope(32) configuration. **A measured cross-seed figure MUST name the seed set that produced it**: because the estimator is random, two sites reporting different values for the SAME named seed set is a defect in one of them and is decidable by re-running that set, not a matter of tolerance. Treating the `N_e` cell areas as INDEPENDENT — which is what an earlier revision of this Obligation did — yields `5σ = 0.0355°`, `486×` too large, and MUST NOT be reintroduced. Obligations 1, 2 and 3 do not cover this class: obligation 1 is scoped to exact integers, obligation 2 to closed-form floats, and obligation 3 to values coming from `canonical_voronoi_angle` — the measurement layer is none of these, which is why this obligation is stated separately rather than folded into obligation 2.

**Policy lineage** (for future audit): `CLAUDE.md` §6 第 8 条 was amended by commit `bec147d` (2026-09-07 21:21:31) to introduce the integer-vs-float binary exemption ("pytest.approx(..., abs=...)（浮点闭式）或精确 `==`（整数闭式）"), and re-synced in `CLAUDE.md` §3 by commit `83a0503` (2026-09-07 22:02:52) which migrated the remaining `pytest.approx(..., abs=0)` integer sites to bare `==`. This change `tighten-closed-form-eq-integer-checks` originally proposed `pytest.approx(..., abs=0)` as the canonical integer-closed-form form; the **policy reversal in commits `bec147d` + `83a0503` is the authoritative outcome** per `CLAUDE.md` §2 truth-source hierarchy (`CLAUDE.md` §6 第 8 条 > this spec delta > wayfinder tickets > code). This Requirement formalizes the post-`83a0503` state so future audit trails can trace the integer-vs-float binary exemption to its policy commits. Additionally, obligation 6 was added by change `2026-09-28-fix-a2-a3-a4-residual-precision-claims` (Decision 1) in response to a stale-bound defect in the bisection Voronoi Scenario: that Scenario originally stated each 6dp test literal lies "within `3e-7`" of the corresponding bisection output — a bound that was valid for the then-current `N_e=64` literal `1.020507` (measured diff `1.664e-7`) but went stale when change `fix-review-findings-voronoi-precision-and-lineage` (task 4.1.4, commit `b23f0e5`, 2026-09-27) corrected that literal to the 6dp truncation `1.020506` (measured diff `8.336e-7`, i.e. `2.78×` the stale bound) without realigning the bound. The bound is realigned to `1e-6`. **Superseded in part**: change `2026-10-02-fix-canonical-literal-residual-frame-and-dead-guard` corrects `sphere._betainc_regularized` to its declared intent, moving the bisection outputs onto their canonical values (`1.1735482746999482 → 1.1735474259197175`; `1.1658482974306132 → 1.1658476215516009`; `1.0205068335735599 → 1.0205068247837132`) and truncating the first two 6dp literals to `1.173547` / `1.165847`. The measured diffs therefore become `4.259e-7` / `6.216e-7` / `8.248e-7`. The sentence above's claim that the compared bisection outputs are unchanged is **true as of `b23f0e5` and false afterwards** — it is retained as the historical record of that commit, not as a present-tense claim. **Superseded in part**: change `2026-10-19-repair-voronoi-frame-attribution-and-mc-seed-provenance` withdraws the "frames coincide exactly" clause of obligation 4 and replaces the attribution clause of obligation 3; the withdrawn clause is retained verbatim in the four archived occurrences registered below, which per `openspec/specs/governance/spec.md` req-gov-5 Scenario "Archive copies are not retro-edited" remain byte-identical historical record.

**Source:** `CLAUDE.md` §6 第 8 条 (amended by `bec147d` 2026-09-07 21:21:31), `CLAUDE.md` §3 (sync-amended by `83a0503` 2026-09-07 22:02:52); change `fix-wayfinder-spec-source-field-drift` design.md (Decision 4 — L678 intentional debt + governance-migration signal); change `migrate-l678-source` design.md (Decision 1 — option (a) governance-capability migration per `fix-wayfinder-spec-source-field-drift/proposal.md` "Open Follow-ups → migrate-l678-source" section). Test anchors unchanged from the pre-migration form (in `openspec/specs/wayfinder/spec.md` req-33 L662-L704 pre-this-change): `tests/test_config.py` (`test_total_param_estimate`, `test_flops_per_layer_exact_33554432`, `test_flops_total_exact_134217728`), `tests/test_extraction.py::test_complexity_budget` (per-head MACs), `tests/test_experts.py::test_expert_pool_param_count` (expert params), `tests/test_sphere.py` (`test_voronoi_monotone_in_ne`, `test_voronoi_canonical_N_e_dependence`, `test_voronoi_residual_below_1e_minus_9` bisection precision witness), `archive/2026-09-06-tighten-test-precision-tolerance/design.md` Decision 4 (the original carve-out being closed — now superseded by `bec147d` + `83a0503` policy reversal), change `2026-09-28-fix-a2-a3-a4-residual-precision-claims` design.md (Decision 1 — stale proximity bound realignment + obligation 6).; change `2026-09-29-fix-b10-b11-b12-test-guard-fidelity` design.md (Decision 2 — 4dp `versine` display pinned by exact `round(v, 4)` under a new 4-decimal-display exception in obligations 2/3, superseding the `abs=1e-4` blessing per obligation 6), change `2026-10-02-a2-round2-spec-math-fixes` design.md (Decision D1 — the per-head extraction MAC literal synced to the four-term closed form `33_168`, superseding the three-term `33_040` form), change `2026-10-19-repair-voronoi-frame-attribution-and-mc-seed-provenance` design.md (Decisions D1–D3 — obligation 4 frame de-coincidence, obligation 3 decimal-literal provenance, obligation 7 cross-seed SD correction). **Retained occurrences of the withdrawn clause** (left byte-identical per req-gov-5's archive rule, registered here so a later auditor can distinguish deliberate history from a missed fix). **Matching rule: a registered path is one whose text contains the withdrawn clause sentence `This quantity is set by the bisection stopping criterion`; merely citing the residual literal `1.4635872379108090131680874e-17` as the pre-fix value being corrected does NOT put a file in scope** (that literal occurs in 20 archive files, 14 unregistered, and 13 of those 14 cite it only as the corrected-away value). Four registered files below carry the clause *phrase* but not the exact *sentence* — `check_base_drift.py`, `_gen_alpha_delta.py`, `check_delta_structure.py`, and `2026-10-02-repair-spell-numeric-literal-provenance/tasks.md` — and are registered because they preserve the withdrawn text in near-verbatim form: `openspec/changes/archive/2026-10-02-corr-pytest-approx-abs-semantics/evidence/check_base_drift.py`, `openspec/changes/archive/2026-10-02-corr-pytest-approx-abs-semantics/specs/governance/spec.md`, `openspec/changes/archive/2026-10-02-remeasure-and-reverdict-a1-a2-after-integrator-fix/evidence/tools/_gen_alpha_delta.py`, `openspec/changes/archive/2026-10-02-repair-spell-numeric-literal-provenance/evidence/check_delta_structure.py`, `openspec/changes/archive/2026-10-02-repair-spell-numeric-literal-provenance/evidence/gen_deltas.py`, `openspec/changes/archive/2026-10-02-repair-spell-numeric-literal-provenance/specs/decompmoe-skeleton/spec.md`, `openspec/changes/archive/2026-10-02-repair-spell-numeric-literal-provenance/specs/governance/spec.md`, `openspec/changes/archive/2026-10-02-repair-spell-numeric-literal-provenance/tasks.md`, `openspec/changes/archive/2026-10-04-fix-spec-measured-literal-frames-and-values/specs/decompmoe-skeleton/spec.md`, `openspec/changes/archive/2026-10-19-repair-voronoi-frame-attribution-and-mc-seed-provenance/proposal.md` (the change that withdrew the clause quotes it in its own Why section, so it is itself a holder and was unregistered)

#### Scenario: Closed-form parameter totals use bare `==`

- **WHEN** a test verifies any of `P_total == 452_329_984`, `P_active == 100_008_448`, `P_router/layer == 32_896` (closed-form integer parameter claims from `wayfinder` Req 11 4070 MVP Hyperparameter Set, body label "Closed-form parameter totals")
- **THEN** the assertion uses exact `==` integer equality, embeds `f"actual={...}"` in its failure message, and  a `pytest.approx(..., abs=0)` form MUST NOT appear (measured on pytest 9.1.1 an `abs=0` tolerance is exactly 0, so it introduces no relative tolerance at all; bare `==` is nevertheless required because it is the only version-independent form -- see obligation 1).

#### Scenario: Closed-form FLOPs totals use bare `==`

- **WHEN** a test verifies per-layer MoE FLOPs `33_554_432` or total MoE FLOPs `134_217_728 = 4 × 33_554_432` at any of `tests/test_config.py::test_flops_per_layer_exact_33554432` or `tests/test_config.py::test_flops_total_exact_134217728`
- **THEN** the assertion uses exact `==` integer equality, embeds `f"actual={...}"` in its failure message, and  a `pytest.approx(..., abs=0)` form MUST NOT appear (measured on pytest 9.1.1 an `abs=0` tolerance is exactly 0, so it introduces no relative tolerance at all; bare `==` is nevertheless required because it is the only version-independent form -- see obligation 1)..

#### Scenario: Closed-form per-head extraction MACs use bare `==`

- **WHEN** a test verifies per-head extraction MACs `33_168 = macs(8, 128, 16) = H_kv·(2·d_k·d_c + d_c[bias]) + H_kv·d_c[L2-step2] + H_kv·d_c[cross-head mean, step 3] + d_c[L2-step4]` at `tests/test_extraction.py::test_complexity_budget`
- **THEN** the assertion (1) uses bare `==` integer equality (NOT `pytest.approx(...)` of any form), (2) embeds `f"actual={...}"` in its failure message, AND (3) the test MUST back this assertion by (i) calling `extract_C(...)` on real inputs and verifying output shape `(B, N, d_c)`, (ii) verifying the spherical invariant `‖C‖₂ = 1`, AND (iii) deriving the MACs count from measurement of the implementation itself — acceptable mechanisms include `torch.profiler`, custom hooks, or `inspect.getsource` / AST analysis; deriving the count from a helper function in the test that re-states the closed-form formula constitutes a **tautology** and does not satisfy this Scenario. (`tests/test_extraction.py::test_complexity_budget` no longer uses the helper-tautology form: it reads `extract_C`'s own source via `inspect.getsource` / AST analysis and pins the OPERATOR SET the closed form accounts for — 2 projections, 1 bias add, 2 spherical normalizations, 1 cross-head reduction. The MAC MAGNITUDE `33_168` is the spec literal's responsibility and is pinned by a bare `==` integer comparison; the operator census is a structural guard, not a magnitude measurement, because every magnitude factor (`H_kv`, `d_k`, `d_c`) is supplied by the caller rather than read from the source. Closed by change `2026-09-28-fix-b1-b3-b6-b8-b9-test-protocol-guard-fidelity` task 4; any NEW test verifying the same claim MUST satisfy clause (3).)

#### Scenario: Closed-form expert parameter count uses bare `==`

- **WHEN** a test verifies expert parameter total `N_e · 3 · d_model · d_ffn = 16 · 3 · 1024 · 2048 = 100_663_296` at `tests/test_experts.py::test_expert_pool_param_count`
- **THEN** the assertion uses exact `==` integer equality (both the `expected = cfg.N_e * 3 * cfg.d_model * cfg.d_ffn` structural-identity check AND the literal `100_663_296` check), embeds `f"actual={...}"` in its failure message, and  a `pytest.approx(..., abs=0)` form MUST NOT appear (measured on pytest 9.1.1 an `abs=0` tolerance is exactly 0, so it introduces no relative tolerance at all; bare `==` is nevertheless required because it is the only version-independent form -- see obligation 1)..

#### Scenario: Bisection Voronoi angles use pytest.approx(abs=1e-6)

- **WHEN** a test verifies a bisection-derived Voronoi half-angle at `tests/test_sphere.py::test_voronoi_monotone_in_ne` or `tests/test_sphere.py::test_voronoi_canonical_N_e_dependence` — using the bisection-6dp test literals `1.173547 rad`, `1.165847 rad`, and `1.020506 rad` (each within `1e-6` of the canonical values `1.1735474259197175` / `1.1658476215516009` / `1.0205068247837132`; the bound is stated at `1e-6` rather than a tighter unverified figure because `1e-6` is the normative tolerance of this Scenario, and the measured diffs `4.259e-7` / `6.216e-7` / `8.248e-7` are all below it while the third exceeds `3e-7`)
- **THEN** the assertion uses `pytest.approx(value, abs=1e-6)` and embeds `f"actual={...}"` per obligation 5. `tests/test_sphere.py::test_versine_voronoi_closed_form` instead pins the spec's 4dp `versine` literals `0.6131` / `0.4771` with EXACT `round(v, 4) == literal`, under the 4-decimal-display exception added to obligations 2 and 3 (and per `decompmoe-skeleton` req-6, which already mandates `round(θ, 4) == 1.1735` for the analogous `θ` display). `versine` is a **derived non-angle** quantity, so the `angle`-claim scoping of this Scenario never applied to it. The two deviations the rounding decision rests on — `1.70583e-5` (at `0.6131`) and `3.40146e-5` (at `0.4771`), quoted to 6 significant figures — are each strictly below the 4dp half-unit `5e-5`; that strict bound is what makes `round(v, 4)` a decision on the display form rather than a coincidence, and both the quoted figures and the strict bound are pinned numerically by the same test (at `abs=1e-10`). This **supersedes** this Scenario's earlier `abs=1e-4` blessing, recorded per obligation 6: `abs=1e-4` is `2×` the 4dp half-unit and admits values that do not round to the literal. Any test verifying a bisection-derived **angle** claim with `abs=1e-4` or wider tolerance remains out of scope for this Scenario and MUST be audited by a future change.

#### Scenario: Monte-Carlo Voronoi equal-area witnesses use a derived statistical tolerance

- **WHEN** a test verifies a value produced by `src/decompmoe/sphere.py::voronoi_angle` — the Monte-Carlo measurement layer of `decompmoe-skeleton` req-6 — the assertion MUST use `pytest.approx(value, abs=...)` with `abs` at or above the estimator's derived `5σ`, and MUST NOT use `abs=1e-6` or narrower
- **THEN** the exactly-equal-area witnesses at `tests/test_sphere.py::test_voronoi_angle_known_answer_crosspolytope` and `tests/test_sphere.py::test_voronoi_angle_equal_area_witness_equal_area_configurations` use `abs=1.00147e-3` degrees — the test binds it as `_VORONOI_MC_WITNESS_TOL_DEG = 13.7 × _VORONOI_MC_5SIGMA_DEG`, so the tolerance stays traceable to its estimator instead of reading as a bare literal — which is `13.7×` the derived `5σ = 7.31e-5°`; the flat `abs=1e-3` this previously stated misstates the bound by `0.15%` and `27.2×` the measured cross-seed spread of `3.6779e-05°` (8 seeds: 0 / 1 / 7 / 42 / 123 / 999 / 20260929 / 31337, `VORONOI_AREA_SAMPLES = 1_000_000`, crosspolytope(32)), and the adjacent comment states the `σ` derivation, the sample count and the seed
- **AND** the cross-seed spread and SD quoted for that named seed set MUST be the re-runnable values `3.6779e-05°` and `1.5331e-05°` respectively; a site quoting a different figure for the same named seed set is a defect **when the two figures differ beyond their stated display precision**, decidable by re-running that set rather than a tolerance question. A difference in display precision alone — e.g. the `3.68e-5°` / `1.53e-5°` quoted in the `src/decompmoe/sphere.py` module docstring against the `3.6779e-05°` / `1.5331e-05°` quoted in the `voronoi_angle` docstring, for this same seed set, both correct roundings of the one measurement — is NOT a defect; the clause forbids a disagreement about the measurement, not a difference in how many digits a site prints. Sites are cited by symbol rather than by line number for exactly this reason: line numbers drift with every unrelated commit, and a clause that has to be re-pointed after each one cannot serve as a durable discipline
- **AND** the one-sidedness guard `tests/test_sphere.py::test_voronoi_angle_one_sided_gap` MUST use configurations whose true gap exceeds `5σ` by at least an order of magnitude (re-measured `26.8528°` / `11.3373°` / `2.5047°` against `5σ = 7.31e-5°`, i.e. `3.67e5×` / `1.55e5×` / `3.43e4×`, at `VORONOI_AREA_SEED = 20260929` with `torch.manual_seed(0)`; the previously quoted `26.8525°` / `11.3372°` / `2.4734°` were stale, the third by `0.0313°` — the ratios round identically either way, which is why the drift survived) so that a strict `≥ 0` assertion is decidable rather than noise-limited
- **AND** the commensurability bound in `tests/test_sphere.py::test_voronoi_measurement_layer` is a DEGREE-SCALE bound (`0.2°`), NOT a statistical one: that fixture's true gap `0.0399°` is a real deviation of ~`2730×` its own standard error, so a `5σ` bound would reject a real signal, and the `0.2°` bound keeps `5×` headroom over that gap instead of the `25×` the previous `1.0°` bound carried, and the property that test protects is commensurability rather than direction

### Requirement: Cross-Reference Anchor Contract

The system MUST NOT use raw line numbers as the identity of a cross-reference in any peer spec
under `openspec/specs/**`, in `src/**`, or in `tests/**`. A reference MUST resolve through a
mechanically checkable identifier instead. This Requirement exists because the absence of such a
rule let the same defect family be "fixed" five times by hand, each pass leaving siblings behind.

1. **Permitted reference forms.**

   | Target | Required form | Example |
   |---|---|---|
   | a whole Requirement | `Req N` / `req-N` / `` `#req-N` `` plus the Requirement title | `` `Req 13` Numerical Safeguards (`#req-13`) `` |
   | a table row or field block | a block-level HTML anchor on that row, referenced as `` `#req-N-slug` `` | `` `#req-20-mci` `` |
   | a code symbol | `module.py::symbol` | `` `safeguards.py::beta_saturation_warning` `` |
   | a test | `file::test_name` | `` `test_sphere.py::test_voronoi_canonical_N_e_dependence` `` |
   | a prose passage | Requirement number + title + a verbatim quotation of at least 8 characters | the quotation itself is greppable |

1a. **Title binding (what "plus the Requirement title" means operationally).** A whole-Requirement
   reference MUST bind its target by at least one of the following, all on the same line as the
   reference itself:

   | Form | Requirement |
   |---|---|
   | title fragment | a **word-aligned contiguous run of at least two words** of the target Requirement's `### Requirement:` heading text (the text after the colon), spanning **at least 8 characters**, appearing after the reference. *Word-aligned* means the fragment begins at the first character of a heading word and ends at the last character of a heading word; a fragment may not begin or end mid-word, and a single word is not a binding form. Quoting is optional; the quotation marks themselves are not part of the fragment |
   | anchor token | a `` `#req-N` `` token (or its `-slug` form) referring to the target, anywhere on the line |
   | capability qualifier | a capability name token (`wayfinder`, `decompmoe-skeleton`, `governance`, or the aliases `master`, `master wayfinder`, `skeleton`) appearing **before** the reference on the same line, **when the id is ambiguous across capabilities** per clause 3a |

   Any other whole-Requirement prose form — `Requirement 11`, `Requirement #11`, `the Requirement 11` — is NOT a permitted form: a whole-Requirement reference MUST be written in one of the forms above. Such a form MUST be reported (check C7) rather than silently ignored, because a form no check recognises is invisible to every check in this Requirement: it binds nothing, so C5 never judges it, and C4 never resolves it, while the prose still reads as a citation. The distinction that matters is between a form that is permitted but UNBOUND (a C5 failure) and a form that is not permitted AT ALL (a C7 failure); both are errors, and the second is invisible until a check can see the form. A form quoted inside a code span is a quotation OF the form, not a citation, and is not itself a C7 violation — otherwise this clause could not be written down at all, and a rule that condemns its own text is a rule that gets switched off.
   
   A capability qualifier reaches its reference only when nothing separates them: an intervening reference (e.g. `Req 9 / Req 21`) or a clause boundary (`;`) ends the qualifier's reach, and the reference then resolves against a capability the line did not name. A qualifier that is present but does not reach MUST be reported (check C8), because the resulting misresolution can bind to the wrong Requirement — and can bind by a title fragment that happens to sit on the same line, which reads as a correct citation.
   A reference that satisfies none of the three forms is a **C5 violation**. A quoted string is **not**
   a title binding merely because it is quoted: clause 1's "prose passage" row permits a verbatim
   quotation of the *passage*, and a quotation of a **guarantee sentence or formula body** does not
   bind the Requirement that contains it. A fragment MUST be compared against the target's heading
   text, never accepted on the strength of quotation alone.

   The word-alignment and two-word constraints are load-bearing, not cosmetic. Without the first,
   the substring `-Driven ` (nine characters) of the heading `Five-Phase Time-Driven Schedule`
   occurs inside `` `β^param`-driven traversal `` on the same line as a `wayfinder` `Req 14` reference and
   binds it, so a genuinely unbound reference is reported as bound. Without the second, the bare
   word `Resurrection` (twelve characters) binds the heading
   `Dead Expert Splitting Resurrection Perturbation Per-Expert Contract` from an ordinary
   sentence that happens to name the mechanism. Both constraints exist so that the count is a
   function of the corpus rather than of substring arithmetic: an unconstrained predicate admits a
   fragment set that depends on how one chooses to slice a heading, which is why the first draft
   of this clause could not reproduce its own census.

   This clause makes clause 1's existing "plus the Requirement title" requirement mechanically
   decidable. It adds no new permitted form and removes none.

2. **Block-anchor minting rule.** A block-level anchor MUST be minted only for a target with **at
   least 2 inbound references**, established by a recorded inbound-reference census rather than by
   judgement. A target with a single inbound reference MUST instead use the Requirement number plus
   a row label or symbol name. This bounds anchor growth: each anchor is a maintenance obligation
   that must be re-checked on every rename of the thing it labels.

3. **Anchor uniqueness and namespace hygiene.** Within a single spec file every `id` MUST be
   unique, and every `### Requirement:` heading MUST be immediately preceded by an HTML anchor
   element on its own line, whose `id` attribute is that Requirement's id. An anchor element
   quoted inside prose or inside a code span MUST NOT
   appear in a Requirement body — a quoted literal still occupies the id namespace when the
   document is parsed, and two Requirements sharing an id makes every anchor reference ambiguous.

3a. **Cross-capability id ambiguity (qualification, not renumbering).** The uniqueness obligation in
   clause 3 is **deliberately scoped to a single spec file**; it does not require ids to be unique
   across capabilities, and renumbering to achieve such uniqueness is NOT the remediation for an
   ambiguous reference. Where one id exists in more than one capability, a reference to it MUST
   carry a capability qualifier per clause 1a, and MUST otherwise be **counted and reported as
   ambiguous** rather than silently accepted. Reporting is by classified count in the lint summary,
   not by hard failure, because an ambiguous reference is an under-specified reference, not a
   broken one — the same distinction C4 already draws.

4. **Resolvability.** Every `req-N`, `#req-N`, and `#req-N-slug` reference in a peer spec, in
   `src/**`, or in `tests/**` MUST resolve to an anchor that exists in the named capability.
   4a. **Quoted source text freshness.** A spec that quotes a source assignment MUST
   quote the file's CURRENT text. When a spec names a source symbol as
   `module.py::SYMBOL` and then quotes the assignment, the quotation MUST equal that
   assignment line in the named module, with any trailing comment stripped and runs of
   whitespace normalised; a quotation that is only a PREFIX of the current line is
   stale and MUST be reported (check C9), because a whole-file substring test accepts
   such a quotation. The named module MUST exist in this repository: a pointer whose
   module does not exist MUST be reported (check C9), because a renamed module would
   otherwise leave the quotation unchecked forever, with no report. A pointer into
   `tests/` names a test rather than a source assignment, and is outside this clause.

5. **Enforcement.** The checks this Requirement mandates MUST be distributed across the lint scripts
   named below, each of which MUST exit non-zero on any violation it detects:

   | Check | Enforcing script |
   |---|---|
   | C1 (no line-number reference) | `scripts/lint_no_line_pointers.py` |
   | C2 (anchor uniqueness and coverage) | `scripts/lint_no_line_pointers.py` |
   | C3 (no anchor literal inside a code span) | `scripts/lint_no_line_pointers.py` |
   | C4 (reference resolvability) | `scripts/lint_no_line_pointers.py` |
   | C5 (title binding, per clause 1a) | `scripts/lint_req_gov_6_citation.py` |
   | C6 (cross-capability ambiguity report, per clause 3a) | `scripts/lint_req_gov_6_citation.py` |
   | C7 (reference form admissibility, per clause 1a) | `scripts/lint_req_citation_form.py` |
   | C8 (capability qualifier reach, per clause 1a) | `scripts/lint_req_citation_form.py` |
   | C9 (quoted source text freshness, per clause 4a) | `scripts/lint_req_citation_form.py` |

   All of them MUST be discovered by the single entry point `uv run python scripts/run_gates.py`
   through its `scripts/lint_*.py` glob, so that adding a lint requires no edit to any enumerated
   list, per `req-gov-7`.

6. **Historical-citation exemption.** A line-number reference that records history — a
   superseded coordinate, a pre-change location, or a prior-commit citation — is exempt from
   C1 when the line carries an explicit historical marker (`pre-this-change`, `histor`, the
   original-language marker, a prior commit id, `was`, `before`, or an explicit move arrow). The
   exemption is by marker, not by a registry of exempted files, so that the exemption surface
   stays visible in the document itself.

7. **Archive copies are out of scope.** `openspec/changes/**` is NOT scanned. An archived change is
   the historical record of what a past change did; retro-editing it would falsify that record. A
   pointer introduced by a change is corrected in the live spec by the change that closes it.

**Source:** `CLAUDE.md` §3 (source reverse-link rules and archive preconditions), `CLAUDE.md` §6, change `2026-10-23-fix-req-citation-integrity-and-stale-spec-quotations` design.md (Decisions D1–D8)
(anchor coverage requirement), change
`2026-10-03-fix-a4-line-pointer-drift-and-anchor-contract` design.md (Decisions D1-D8), change
`2026-10-17-enforce-req-gov-6-cross-reference-citation` design.md (Decisions D1-D6)

#### Scenario: a line-number reference is rejected

- **WHEN** a peer spec, `src/**` file, or `tests/**` file contains a line-number cross-reference
  such as `<capability> L<line>`, `req-<N> L<line>`, `<capability> L<first>-L<last>`, `line <number>`, or
  `<module>.py:<line>` that is not an exempt historical citation
- **THEN** `scripts/lint_no_line_pointers.py` MUST report a violation naming the file, the line,
  and the matched reference
- **AND** the lint MUST exit non-zero
- **AND** the reference MUST be rewritten to one of the permitted forms in clause (1)

#### Scenario: a technical label is not a line reference

- **WHEN** a document uses `L` followed by a digit as a technical label, for example `d_c[L2-step2]`
  or `L4-postmean`, where the digits denote a layer or step rather than a line
- **THEN** `scripts/lint_no_line_pointers.py` MUST NOT report it
- **AND** the label MUST remain greppable as its own token

#### Scenario: a single-reference target does not earn a block anchor

- **WHEN** the inbound-reference census reports exactly 1 inbound reference for a target
- **THEN** no block-level anchor MUST be minted for it
- **AND** the referring site MUST name the Requirement plus a row label or symbol name instead

#### Scenario: a quoted anchor literal is rejected

- **WHEN** a Requirement body contains an anchor literal inside prose or inside a code span, for
  example — any Requirement's own anchor element, whichever id it carries —
- **THEN** `scripts/lint_no_line_pointers.py` MUST report a C3 violation
- **AND** the id namespace of that spec MUST remain free of the duplicate
- **AND** the body MUST reference the target by `` `#req-20` `` plus its title instead

#### Scenario: the lint discriminates against the pre-change tree

- **WHEN** `scripts/lint_no_line_pointers.py` is evaluated against the repository state before this
  change
- **THEN** it MUST report C1 violations and exit non-zero
- **AND** it MUST report green only against the post-change state, so that a silently-passing
  check is itself detectable

#### Scenario: an unbound whole-Requirement reference is rejected

- **WHEN** a line contains a whole-Requirement reference (`Req N`, `req-N`, or `` `#req-N` ``) that
  carries no title fragment of at least 8 characters matching the target Requirement's heading
  text, no `#req-N` anchor token, and — where the id is ambiguous across capabilities — no capability
  qualifier before it
- **THEN** `scripts/lint_req_gov_6_citation.py` MUST report a C5 violation naming the file, the line,
  the reference, and the target id it failed to bind
- **AND** the lint MUST exit non-zero
- **AND** a quotation alone MUST NOT satisfy C5 unless its content is a substring of the target
  Requirement's heading text — quoting a guarantee sentence or a formula body is not title binding

#### Scenario: a bare reference to a cross-capability shared id is counted, not failed

- **WHEN** an id exists in more than one capability and a reference to it carries no capability
  qualifier before it on the same line
- **THEN** `scripts/lint_req_gov_6_citation.py` MUST count it in its ambiguity report, classified by
  cause, and MUST NOT exit non-zero on that ground alone
- **AND** the summary MUST disclose the judged total alongside the ambiguous count, so that the
  ambiguous figure cannot be read as coverage
- **AND** `wayfinder` and `decompmoe-skeleton` sharing `req-1` through `req-23` MUST NOT be reported
  as duplicate ids, because clause 3 uniqueness is per-file

#### Scenario: the citation lint discriminates against the pre-change tree

- **WHEN** `scripts/lint_req_gov_6_citation.py` is evaluated against the repository state before this
  change
- **THEN** it MUST report C5 violations for the known unbound references and exit non-zero
- **AND** it MUST report green only against the post-migration state, so that a silently-passing
  check is itself detectable
