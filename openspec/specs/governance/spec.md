## Purpose

OpenSpec governance specs whose design origin is a `CLAUDE.md` amendment (or a commit amending `CLAUDE.md`) rather than any `wayfinder/tickets/*.md` ticket. This capability exists as a peer of `wayfinder` and `decompmoe-skeleton` so governance-origin Requirements do not have to lie about their `**Source:**` lineage by pointing at an unrelated `wayfinder/tickets/` entry. The `Source:` field convention for this capability is established in its first Requirement; future governance-origin Requirements MUST be filed under `governance`, not `wayfinder`, per the migration rule in the `Source Field Format Invariant for OpenSpec Specs` Requirement (`#req-gov-19`) "governance-origin requirements trigger lint failure" Scenario.

## Requirements

<a id="req-gov-1"></a>

### Requirement: Test Guard Precision for Closed-Form Numerical Claims

The system MUST guard every spec-anchored closed-form numerical claim such that the **assertion form matches the numerical type** of the claim, per `CLAUDE.md` §6 第 8 条's "对账方式依数值类型二分" (amended by commit `bec147d` 2026-09-07 21:21:31 to introduce the integer-vs-float binary exemption; sync-amended in `CLAUDE.md` §3 by commit `83a0503` 2026-09-07 22:02:52). Concrete obligations:

1. **Closed-form integer claims** — claims whose values are exact integers (e.g. `P_total = 452_329_984`, `P_active = 100_008_448`, `P_router/layer = 32_896`, per-layer MoE FLOPs `33_554_432`, total MoE FLOPs `134_217_728 = 4 × 33_554_432`, per-head extraction MACs `33_168 = macs(8, 128, 16) = H_kv·(2·d_k·d_c + d_c[bias]) + H_kv·d_c[L2-step2] + H_kv·d_c[cross-head mean, step 3] + d_c[L2-step4]`, expert parameters `N_e · 3 · d_model · d_ffn = 16 · 3 · 1024 · 2048 = 100_663_296`) MUST use **bare `==` integer equality** (Python `int == int`) — NOT `pytest.approx(...)` in any form.  The reason is version-independence, not a formula. `pytest.approx` performs a FLOATING-POINT comparison of an integer, and its tolerance semantics depend on the pytest version. [measured on pytest 9.1.1 / python 3.13.15; pyproject.toml pins pytest==9.1.1 and mpmath==1.3.0 in its dev dependency group, so the uv-run test environment is pinned; recomputable via change 2026-10-02-corr-pytest-approx-abs-semantics evidence/pytest_approx_semantics.py] When `abs` is supplied and `rel` is left at its default of `None`, the tolerance is EXACTLY `abs` -- the `tolerance` property returns before reaching the `max` branch -- so `abs=0` does NOT degenerate to a magnitude-scaled relative tolerance. Bare `==` is required because it is the only form whose zero tolerance is decidable and independent of the pytest version, at every magnitude.

2. **Closed-form float claims** — claims whose values carry floating-point rounding (e.g. bisection-derived Voronoi angles `θ_Voronoi(16, 16) ≈ 1.1735 rad`, FLOPs ratios involving divisions, percentile invariants from sampling) MUST use `pytest.approx(value, abs=...)` with the tolerance matching the closed-form computation's actual precision — NOT bare `==`. Bare `==` on a float closed-form claim would coerce silently and defeat the spec's "数值直接对账, 禁止文字断言" intent. **Exception — 4-decimal spec display literals**: a spec value displayed at 4 decimals is a *display form*, not a higher-precision claim, and is pinned at its own precision by exact `round(x, 4) == literal` — the rule `decompmoe-skeleton` req-6 already mandates for `θ_Voronoi` (`round(θ, 4) == 1.1735`). Such a literal MUST NOT be paired with an `abs=` tolerance wider than the 4dp half-unit `5e-5`, which is `2×` over-wide and admits values that do not round to the literal. The underlying higher-precision claim, where one is separately stated, is still guarded per this obligation.

3. **Bisection-derived Voronoi angles** (specialized float case) — claims whose test values come from `canonical_voronoi_angle(N_e, d_c)` (which solves `½ · I_{sin²θ}((d_c − 1)/2, 1/2) = 1/N_e` via bisection) MUST use `pytest.approx(value, abs=1e-6)` — NOT `abs=1e-4` or wider — because the bisection residual `|½ · I_{sin²θ}(7.5, 0.5) − 1/N_e|` at the canonical root is `< 1e-9` (measured residual at the canonical literal is `1.4635872379108090131680874e-17` at N_e=16 and `1.9420345120803994000206689e-18` at N_e=64). **Provenance of that pair — the 16-significant-digit decimal literal, NOT the bisection stopping criterion and NOT float64 round-off**: the true roots are `1.173547425919717470035061837345` (N_e=16) and `1.020506824783713211959619991906` (N_e=64) at mpmath `dps=120` via the **4-argument regularized form** `betainc(a, b, 0, x, regularized=True)` — the 3-argument form returns the COMPLEMENT `1 − I_x` and MUST NOT be used, per obligation 4 — so the literals sit `+2.99649e-17` rad and `−1.19596e-17` rad from them respectively, and the two quoted residuals are the DIRECT evaluation `|G(literal) − 1/N_e|` at those exact decimals (reproduced to `2.5e-28` at N_e=16 and `8.3e-27` at N_e=64, relative, at mpmath `dps=120`). The FIRST-ORDER map `Δθ · G'(θ₀)` with `G'(θ₀) = 0.4884332582187279` / `0.16238262698937345` reproduces them to `1.32e-14` and `3.80e-14` relative, and the ROUNDED offsets quoted above reproduce them only to `1.27e-6` and `1.67e-6` relative. The attribution to the literal's distance from the true root therefore HOLDS; the word “exactly” does not. The bisection stopping criterion the implementation actually uses is NOT a residual criterion: `sphere.py::_cap_radius` stops on an ABSOLUTE `θ` bracket (`hi − lo < 1e-13`), which admits `|Δθ| ≤ 1e-13` rad and hence residuals up to `G'(θ₀)·1e-13` = `4.88e-14` at N_e=16 and `1.62e-14` at N_e=64 — three orders of magnitude above what is observed. (Had the criterion been the residual form `|G − 1/N_e| < 1e-13`, it would instead admit `|Δθ| ≤ 1e-13/G'(θ₀)`, i.e. `2.04736e-13` rad at N_e=16 and `6.15829e-13` rad at N_e=64, hence residuals up to `1e-13`; that form is NOT the code's.) Recomputable via change 2026-10-02-repair-spell-numeric-literal-provenance evidence/_alpha_forensics.py and change `2026-10-19-repair-voronoi-frame-attribution-and-mc-seed-provenance` evidence/measure_frames.py.; `tests/test_sphere.py::test_voronoi_residual_below_1e_minus_9`),  and because a 6dp TRUNCATED literal carries a truncation error strictly below `1e-6` (`5e-7` is the round-half-up half-unit, not the truncation bound: `trunc6(0.9999999) = 0.999999` has error `9e-7`, which exceeds `5e-7`). `1e-6` is therefore a defensible guard, but it is NOT the minimum the 6dp display format permits -- measured, `abs=4.3e-7` already passes for `1.173547`. The **canonical Voronoi half-angle** for `(N_e=16, d_c=16)` is `1.1735474259197175 rad`, the root of the defining equation rather than any implementation's output. The **spec-referenced test literals** are this canonical value **truncated** to 6dp (truncation, not rounding-half-up: `1.1735474259197175` truncates at the 7th decimal to `1.173547`, diff `4.259e-7`, within the `1e-6` tolerance). This truncation rule governs EVERY 6dp rendering of a canonical Voronoi half-angle in a peer spec — a Requirement body stating the returned value MUST truncate, exactly as the test literals do, so that one capability carries one rounding convention.  Note that `pytest.approx(expected, abs=1e-6)` applies a tolerance of EXACTLY `1e-6`: the `rel` default is `None`, not `1e-6`, and the tolerance property returns the absolute tolerance before reaching the `max` branch. [measured on pytest 9.1.1 / python 3.13.15; pyproject.toml pins pytest==9.1.1 and mpmath==1.3.0 in its dev dependency group, so the uv-run test environment is pinned; recomputable via change 2026-10-02-corr-pytest-approx-abs-semantics evidence/pytest_approx_semantics.py] The measured truncation diffs `4.259e-7` / `6.216e-7` / `8.248e-7` all sit below it, and the tolerance is NOT tightened. Of the three literals only TWO discriminate against a defective integrator: measured against the pre-fix outputs, `1.173547` is `1.275e-6` away and `1.165847` is `1.297e-6` away (the `(N_e=17)` pre-fix output literal `1.1658482974306132` is recorded in `openspec/changes/archive/2026-10-02-fix-canonical-literal-residual-frame-and-dead-guard/evidence/oracle.py`, giving `|1.1658482974306132 − 1.165847| = 1.29743e-6`), both outside the applied criterion, whereas `1.020506` is only `8.34e-7` from its pre-fix output `1.0205068335735599` and therefore passes either way. The guard's discriminating power comes from the `(N_e=16)` and `(N_e=17)` literals; a regression that moves only the `(N_e=64)` value MUST be caught by the `round(θ, 4) == 1.0205` display guard or by the true-frame residual, not by this literal; the `(N_e=64, d_c=16)` literal is `1.0205068247837132` truncated to `1.020506`, and the `(N_e=17, d_c=16)` literal is `1.165847`. These literals are pinned at `tests/test_sphere.py::test_voronoi_monotone_in_ne` and `tests/test_sphere.py::test_voronoi_canonical_N_e_dependence` (restored by change `fix-review-findings-voronoi-precision-and-lineage`, after commit `3dd1104` had deleted them and left a tautological self-check). These test literals are distinct from the **canonical spec literal** `67.24° (≈ 1.1735 rad)` declared in `wayfinder` Req 11 4070 MVP Hyperparameter Set (the bisection-perspective 4dp form of `1.1735474259197175`). This obligation's `abs=1e-6` scopes **angle** literals only: the derived `versine` `1 − cos θ` is not an angle claim, and is instead governed by the 4-decimal-display exception in obligation 2.

4. **Residual frame disambiguation** — claims of "< 1e-9" or similar precision bounds on bisection Voronoi output MUST specify the reference regularized incomplete beta implementation AND the **evaluation point**, and MUST NOT report one measured value under two different frame labels:
   - **impl-internal reference**: `src/decompmoe/sphere.py::_cap_area` evaluated at `float64(1.1735474259197175)` yields `|½·I_{sin²θ}(7.5, ½) − 1/16| = 9.71445146547012e-17` (N_e=16) and `3.469446951953614e-17` (N_e=64, at `float64(1.0205068247837132)`) (`< 1e-9` ✓). This frame carries the float64 representation of the evaluation point plus `_betainc_regularized`'s own quadrature error; it is NOT the bisection stopping criterion.
   - **true closed-form reference** (mpmath, 4-argument form `betainc(a, b, 0, x, regularized=True)` — the 3-argument `betainc(a, b, x, regularized=True)` returns the COMPLEMENT `1 − I_x`, not `I_x`, and MUST NOT be used) evaluated at the **exact decimal** `1.1735474259197175` yields `1.4635872379108090131680874e-17` (N_e=16) and `1.9420345120803994000206689e-18` (N_e=64) (`< 1e-9` ✓).
   The two frames MUST agree to `< 1e-9` **and MUST NOT be quoted as a single shared value**. They are measured at different numbers: the true frame consumes the exact decimal, the impl frame consumes `float64(θ)`, and `float64(1.1735474259197175) = 1.1735474259197174` lies `7.92941e-17` below the true root. The gap therefore decomposes as `G'(θ₀)·|float64(θ) − θ_exact|` (N_e=16: `3.87299e-17`) plus `_betainc_regularized`'s quadrature remainder (N_e=16: `5.84146e-17`), and **exact coincidence is unreachable at either measured evaluation point**: `float64` of the two literals differs from the exact decimals by `−1.09259e-16` (N_e=16) and `+4.00235e-17` (N_e=64), measured as `Decimal(float(lit))` against `Decimal(lit_text)` and NOT inferred from Python's shortest-round-trip `repr`, which displays an equality that does not exist. This is a measured property of the two points above, not a universal about 16-significant-digit decimals — a decimal that is float64-representable at that width (e.g. `1.500000000000000`) coincides exactly — so no universal is asserted here. A divergence between the frames beyond that decomposition is a defect signal rather than a matter of which one to quote; a coincidence claim is not available as a verdict. **Consequence**: no bisection Voronoi residual test may serve as its own independent guard on the integrator; the independent guard is the 6dp literal test of obligation 3, whose `(N_e=16)` and `(N_e=17)` truncated literals fail against a defective integrator (measured `1.275e-6` and `1.297e-6`, both outside the applied criterion, which is exactly `1e-6` (see obligation 3); the `(N_e=64)` literal does not discriminate — see obligation 3 for the split and for which guard covers it instead).

5. Every assertion described in obligations 1, 2, 3 and 7 (and the frame-disambiguation obligation 4) MUST embed `f"actual={...}"` in its failure message so a numerical regression surfaces the actual computed value at the assertion site (per `CLAUDE.md` §3 TDD convention).

6. **Tightening a test literal MUST NOT silently invalidate a stated proximity bound.** When a Scenario pins a 6dp test literal against a stated proximity bound, changing that literal MUST either (a) leave the bound satisfied, or (b) realign the bound to the actual precision the Scenario prescribes. A Scenario that carries a proximity bound numerically tighter than its own normative `pytest.approx(..., abs=...)` tolerance is **inconsistent with its own guard** — the bound is prose-only, carries no separate assertion, and MUST therefore be stated at the same magnitude as the normative tolerance rather than at an unverified tighter value. (For the bisection Voronoi Scenario the normative tolerance is `abs=1e-6`, so any stated proximity bound MUST be `1e-6`; the measured literal-to-canonical diffs are `4.259e-7` / `6.216e-7` / `8.248e-7` for `1.173547` / `1.165847` / `1.020506` respectively, so the third literal would violate a `3e-7` bound.)

7. **Monte-Carlo-derived statistical claims** (specialized non-closed-form case) — claims whose test values come from a RANDOMIZED ESTIMATOR rather than from a closed-form or deterministic root-find MUST use a **statistical tolerance derived from that estimator's own standard error**, and MUST NOT use bare `==` (the value is a random variable, not a constant to be pinned) and MUST NOT use the `abs=1e-6` of obligation 3 (which is calibrated to a deterministic bisection noise floor of `< 1e-9` and is therefore meaningless for a sampling estimator — it would be either vacuous or permanently red). Specifically the assertion MUST: (a) state, in a comment or docstring adjacent to the assertion, the estimator's standard error `σ` and the resulting tolerance, including the sample count and seed that produce it; (b) derive `σ` from the estimator's own structure rather than from an observed run, so the tolerance does not shrink to fit whatever the code happened to print; (c) carry an `f"actual={...}"` message per obligation 5. Worked instance: `src/decompmoe/sphere.py::voronoi_angle` samples `VORONOI_AREA_SAMPLES = 1_000_000` probes and returns `θ̂ = (1/N_e)·Σ_i G⁻¹(A_i)`; at the MVP point `(N_e=16, d_c=16)` the derivation MUST respect the exact constraint `Σ_i A_i ≡ 1` — every probe is assigned to exactly one `argmax` owner, so `Σ_i n_i = M` identically and `Σ_i ε_i ≡ 0` for `ε_i := A_i − 1/N_e`. The first-order term of `θ̂ − G⁻¹(1/N_e)` therefore cancels EXACTLY; the leading fluctuation is second order, `(1/(2N_e))·g''·Σ_i ε_i²` with `g'' = [G⁻¹]'' = −G''/G'³ = −24.6210` and `G'(θ₀) = 0.4884333`, both evaluated at the canonical root `θ₀ = 1.1735474259197175` (the previously quoted `−24.6207` and `0.488436` were the values at the stale pre-fix output `1.1735482746999482`, where `G' = 0.4884356933202041` and `g'' = −24.62068855018792`; the two evaluation points differ by `8.5e-7` rad, which moves the 5th significant digit of the derivatives but the downstream `SE = 1.461e-5°` and `5σ = 7.31e-5°` only by `2.6e-6` relative), so `Var(Σ_i ε_i²) ≈ 2·N_e·(A(1−A)/M)²` and the spread scales as `1/M`, NOT `1/√M`. That gives a mean standard error of `1.461e-5°` and `5σ = 7.31e-5°`, corroborated by a measured cross-seed SD of `1.5331e-05°` over the 8 seeds `0 / 1 / 7 / 42 / 123 / 999 / 20260929 / 31337` at `VORONOI_AREA_SAMPLES = 1_000_000` on the crosspolytope(32) configuration. **A measured cross-seed figure MUST name the seed set that produced it**: because the estimator is random, two sites reporting different values for the SAME named seed set is a defect in one of them and is decidable by re-running that set, not a matter of tolerance. **The re-run entry point MUST be stated together with the figure**: the `voronoi_angle` estimator seeds a PRIVATE `torch.Generator` from the module constant `VORONOI_AREA_SEED` (`src/decompmoe/sphere.py`), so `torch.manual_seed(...)` does **NOT** affect it — a re-run MUST set that constant per seed (e.g. `monkeypatch.setattr(sphere, "VORONOI_AREA_SEED", sd)`) and re-invoke; a figure quoted without that entry point is not re-runnable and MUST be treated as unverified. Treating the `N_e` cell areas as INDEPENDENT — which is what an earlier revision of this Obligation did — yields `5σ = 0.0355°`, `486×` too large, and MUST NOT be reintroduced. Obligations 1, 2 and 3 do not cover this class: obligation 1 is scoped to exact integers, obligation 2 to closed-form floats, and obligation 3 to values coming from `canonical_voronoi_angle` — the measurement layer is none of these, which is why this obligation is stated separately rather than folded into obligation 2.

8. **Test-dependency pin** — The test environment MUST pin `pytest==9.1.1` and `mpmath==1.3.0` in `pyproject.toml`'s `[dependency-groups].dev` so that `uv run python scripts/run_gates.py` executes under the versions whose `pytest.approx` semantics obligations 1–7 state. `pytest 9.2.0` MUST NOT be substituted without re-measuring: it rejects the `mpmath.mpf` tolerance at `tests/test_beta.py` with `TypeError: absolute tolerance for a scalar value must be an int, float or Decimal, got mpf`, and its inexact-tolerance check iterates a 0-d `torch.Tensor` at `tests/test_router_block_and_grad_accum_contract.py`. `mpmath` is pinned explicitly because the tests guarding obligations 1–3 (notably `tests/test_beta.py` and `tests/test_sphere.py`) consume `mpmath.mpf` directly rather than through a transitive dependency.

**Policy lineage** (for future audit): `CLAUDE.md` §6 第 8 条 was amended by commit `bec147d` (2026-09-07 21:21:31) to introduce the integer-vs-float binary exemption ("pytest.approx(..., abs=...)（浮点闭式）或精确 `==`（整数闭式）"), and re-synced in `CLAUDE.md` §3 by commit `83a0503` (2026-09-07 22:02:52) which migrated the remaining `pytest.approx(..., abs=0)` integer sites to bare `==`. This change `tighten-closed-form-eq-integer-checks` originally proposed `pytest.approx(..., abs=0)` as the canonical integer-closed-form form; the **policy reversal in commits `bec147d` + `83a0503` is the authoritative outcome** per `CLAUDE.md` §2 truth-source hierarchy (`CLAUDE.md` §6 第 8 条 > this spec delta > wayfinder tickets > code). This Requirement formalizes the post-`83a0503` state so future audit trails can trace the integer-vs-float binary exemption to its policy commits. Additionally, obligation 6 was added by change `2026-09-28-fix-a2-a3-a4-residual-precision-claims` (Decision 1) in response to a stale-bound defect in the bisection Voronoi Scenario: that Scenario originally stated each 6dp test literal lies "within `3e-7`" of the corresponding bisection output — a bound that was valid for the then-current `N_e=64` literal `1.020507` (measured diff `1.664e-7`) but went stale when change `fix-review-findings-voronoi-precision-and-lineage` (task 4.1.4, commit `b23f0e5`, 2026-09-27) corrected that literal to the 6dp truncation `1.020506` (measured diff `8.336e-7`, i.e. `2.78×` the stale bound) without realigning the bound. The bound is realigned to `1e-6`. **Superseded in part**: change `2026-10-02-fix-canonical-literal-residual-frame-and-dead-guard` corrects `sphere._betainc_regularized` to its declared intent, moving the bisection outputs onto the canonical roots' neighbourhood — the implementation returns `1.173547425919682`, `1.1658476215515672` and `1.0205068247837297`, which differ from the exact roots `1.173547425919717470035…`, `1.165847621551600901362…` and `1.02050682478371321196…` by `3.53843862743e-14`, `3.37199205163e-14` and `1.64593646749e-14` rad respectively (all three measured in the same frame: the float64 bisection output value subtracted from the mpmath exact root at 50-digit precision; the earlier `3.3701362e-14` and `1.648804e-14` literals were derived from the printed decimal form rather than the float64 value, so the sentence mixed two frames — corrected here, and now consistent with `wayfinder` req-11 which quotes the same binary64-frame values for `(N_e=16, d_c=16)` and `(N_e=64, d_c=16)`) (the `_cap_radius` `break < 1e-13` absolute bracketing deviation recorded in `wayfinder` req-11 and `decompmoe-skeleton` req-6 — the outputs do **NOT** equal the roots) and truncating the first two 6dp literals to `1.173547` / `1.165847`. The measured diffs therefore become `4.259e-7` / `6.216e-7` / `8.248e-7`. The sentence above's claim that the compared bisection outputs are unchanged is **true as of `b23f0e5` and false afterwards** — it is retained as the historical record of that commit, not as a present-tense claim. **Superseded in part**: change `2026-10-19-repair-voronoi-frame-attribution-and-mc-seed-provenance` withdraws the "frames coincide exactly" clause of obligation 4 and replaces the attribution clause of obligation 3; the withdrawn clause is retained verbatim in the four archived occurrences registered below, which per `openspec/specs/governance/spec.md` req-gov-5 Scenario "Archive copies are not retro-edited" remain byte-identical historical record. Change `pin-test-deps-pytest-9-1-1` design.md (Decision 1 — pin test environment to pytest 9.1.1 + mpmath 1.3.0) adds obligation 8 and replaces the unpinned-pytest environment notes.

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
- **AND** the one-sidedness guard `tests/test_sphere.py::test_voronoi_angle_one_sided_gap` MUST use configurations whose true gap exceeds `5σ` by at least an order of magnitude (re-measured `26.8528°` / `11.3373°` / `2.5047°` against `5σ = 7.31e-5°`, i.e. `3.67e5×` / `1.55e5×` / `3.43e4×`, at `VORONOI_AREA_SEED = 20260929` with `torch.manual_seed(0)`; the previously quoted `26.8525°` / `11.3372°` / `2.4734°` were stale, the third by `0.0313°` — the claim that the ratios round identically either way is FALSE — the third ratio moves from `3.38e4×` to `3.43e4×` (`1.27%` higher, `(2.5047 − 2.4734)/2.4734`), because the numerator moved by `0.0313°`; only the first two ratios round identically (`3.67e5×` and `1.55e5×`), so the drift survived only where the rounding hid it) so that a strict `≥ 0` assertion is decidable rather than noise-limited
- **AND** the commensurability bound in `tests/test_sphere.py::test_voronoi_measurement_layer` is a DEGREE-SCALE bound (`0.2°`), NOT a statistical one: that fixture's true gap `0.0399°` is a real deviation of ~`2730×` its own standard error, so a `5σ` bound would reject a real signal, and the `0.2°` bound keeps `5×` headroom over that gap instead of the `25×` the previous `1.0°` bound carried, and the property that test protects is commensurability rather than direction

#### Scenario: Test dependency versions are pinned in the uv environment
- **WHEN** `pyproject.toml`'s `[dependency-groups].dev` is read and `uv run python` imports `pytest` and `mpmath`
- **THEN** the dev group contains `pytest==9.1.1` and `mpmath==1.3.0`, `uv run python` reports `pytest 9.1.1` and `mpmath 1.3.0`, and `uv run python scripts/run_gates.py` runs the pytest gate under that pinned environment; changing either pin MUST update this Requirement and re-measure obligations 1–7

<a id="req-gov-2"></a>

### Requirement: Ticket `(historical, ...)` supersede annotation pattern — CLAUDE.md §3 source-field rules application

The system SHALL treat the ticket `(historical, <original reading>; superseded by spec req-N <Requirement title> (`#req-N`) via <change> Decision M)` annotation pattern, when appended to `wayfinder/tickets/A8-2.md` (or any other wayfinder ticket lineage entry), as a **CLAUDE.md §3 source-field rules application** — the annotation verbatim references the spec requirement anchor (`req-N` plus its `#req-N` anchor and title), the wayfinder ticket (`<ID>.md`), and the spec-end chain-of-authority decisions (`<change> Decision M`). The line-addressed form `(historical, <original reading>; superseded by spec req-N L### via <change> Decision M)` is **legacy**: annotations already carrying it stay as written (they are historical lineage records and rewriting them would corrupt the audit trail), but no NEW annotation may use it. This pattern is enforced by `scripts/lint_no_source_field_drift.py` (per CLAUDE.md §3 "Source reverse-link" rules); the ticket-body form of the annotation is enforced by `scripts/lint_ticket_annotation_form.py`, which scans `wayfinder/tickets/*.md` directly (no existing lint scans that tree: `scripts/lint_no_line_pointers.py` `SCAN_ROOTS` is `("openspec/specs", "src", "tests")`); and the line-addressed form is rejected by `scripts/lint_no_line_pointers.py` check C1 on any NEW annotation. It matches the existing source-field convention established by `req-gov-1` Policy lineage.

**Documenting-only meta Requirement**: This Requirement does NOT introduce new governance contract. It documents the existing CLAUDE.md §3 source-field rules application pattern for ticket `(historical, ...)` supersede annotations, declared at this governance boundary because the pattern is a cross-cutting governance convention rather than a per-capability behavior. The **ticket advisory boundary** concept (advisory scope vs operational impact distinction, monitoring obligation, drift remediation protocol) that this Requirement anticipated has since been formalized as `req-gov-4` ("Ticket Advisory Boundary — Stale Contamination Monitoring") in this same file, applied by `change 09-fix-claude-md-ticket-advisory-boundary` and archived at `openspec/changes/archive/2026-09-23-fix-claude-md-ticket-advisory-boundary`. This paragraph previously described that change as a "planning draft, NOT YET proposed/applied/archived"; the archived state supersedes it.

**Source:** `CLAUDE.md` (`governance/CLAUDE.md` back-link per `CLAUDE.md` §3 Workflow Conventions source-field rules)

#### Scenario: Ticket A8-2 supersede annotations follow CLAUDE.md §3 source-field rules verbatim

- **WHEN** `wayfinder/tickets/A8-2.md` supersede annotations italic `(historical, ..., superseded by spec req-20-mci (#req-20-mci) ... via ...)` annotations are appended
- **THEN** each annotation contains the canonical pattern verbatim: `(historical, <original reading>; superseded by spec req-N <Requirement title> (`#req-N`) via <change> Decision M)` — 3 reverse-links complete (ticket + spec anchor + change Decision), backtick-wrapped, with the spec anchor (`wayfinder/tickets/A6a-2.md` for the wayfinder ticket-side lineage); the line-addressed variant `req-N L###` is legacy and MUST NOT appear in a NEW annotation
- **AND** no new `governance` operational contract is introduced (the existing `req-gov-1` integer-vs-float guard + CLAUDE.md §3 source-field rules are sufficient for this drift remediation instance; the ticket-advisory-boundary formalization is the separate, already-archived change `09-fix-claude-md-ticket-advisory-boundary`, applied as `req-gov-4`)
- **AND** the `.audit/` evidence file edits (`.audit/spec-math-audit.md` verify-14 entry + `.audit/audit-verification/audit-verification.md` verify-15 verdict) do NOT require new governance anchoring — `.audit/` is a temporary audit evidence library (per `.audit/README.md`), not governed by spec Requirements
- **AND** the `governance` spec.md anchor coverage remains consistent: existing `req-gov-1` anchor unchanged; this Requirement is `req-gov-2`, a documenting-only meta Requirement (not an operational contract); the next governance contract introduced by a separate change was `req-gov-3`, and the ticket advisory boundary formalization is `req-gov-4`

#### Scenario: Ticket A8-2 centered-covariance supersede annotation preserved

- **WHEN** the A8-2 section carrying the `λ_j = C 分布协方差矩阵的特征值` historical definition attempt is read
- **THEN** that section preserves its original wording verbatim AND is immediately followed by an italic `(historical, centered-covariance reading; superseded by spec req-20-mci (#req-20-mci) uncentered second moment via `fix-openspec-doc-bugs` design.md Decision 8 + `fix-math-consistency-audit-2026-08` design.md Decision 5 — centered reading has `(1/d_c, 1]` upper endpoint unreachable at `|T| = d_c`)` annotation

#### Scenario: Ticket A8-2 convex-hull-radius supersede annotation preserved

- **WHEN** the A8-2 section carrying the `原 CV（C 分布凸包半径）` historical reading is read
- **THEN** that section preserves its original wording verbatim AND is immediately followed by an italic `(historical, geometric convex hull radius CV reading; superseded by spec req-20-mci (#req-20-mci) uncentered second moment via `fix-openspec-doc-bugs` design.md Decision 8 + `fix-math-consistency-audit-2026-08` design.md Decision 5 — CV lower bound `1/d_c` on `S^{d_c-1}` makes original `< 0.05` health target unreachable)` annotation

#### Scenario: the two A8-2 annotations jointly cover the req-20 Reason argument

- **WHEN** both A8-2 supersede annotations are read together
- **THEN** they jointly cover both clauses of the `wayfinder` `#req-20-mci` Reason supersede argument — the `(1/d_c, 1]` upper endpoint unreachable at `|T| = d_c` for the centered reading, and the `1/d_c` lower bound on `S^{d_c−1}` making the original `< 0.05` health target unreachable for the CV reading
- **AND** both name the **same** supersession target and the **same** chain of authority

#### Scenario: ticket supersede annotation form is machine-checked by a dedicated lint

- **WHEN** the gate set is discovered (`scripts/run_gates.py` `LINT_GLOB = "lint_*.py"`) or `wayfinder/tickets/*.md` is scanned directly
- **THEN** `scripts/lint_ticket_annotation_form.py` MUST report `path:line` plus the violated clause and exit 1 on any violation, exit 0 otherwise, over two clauses enforced at **different force**:
  - **V-ANCHOR (blocking)** — the `superseded by spec req-N` clause of a NEW (non-legacy) annotation MUST carry its `(#req-N)` anchor
  - **V-DECISION (blocking, existence only)** — where an annotation carries a `... Decision N` chain of authority, the change name it cites MUST resolve to an existing change under `openspec/changes/archive/` (date prefixes normalised away on both sides)
- **AND** whether the cited **Decision number** is the one that actually produced the supersession MUST NOT be asserted as a gate condition: that is not recoverable from the artifacts (the `β_0` closed form was written by 19 archived deltas, `req-22`'s anchor is duplicated across two capabilities, `req-32` was touched by 5 changes), and at least one annotation that satisfies the shape — `wayfinder/tickets/A4-1.md`, citing `fix-math-consistency-audit-2026-08 Decision 1` for the `β_0` supersession — cites a Decision whose body contains no beta term at all. An annotation carrying **no** citation MUST be reported in the lint's summary count and MUST NOT fail the gate
- **AND** the gate set MUST contain no exemption table, per-line `# noqa`, environment variable or CLI flag that exempts a pre-existing annotation — the lint is content-driven so that line drift cannot rot an exemption, mirroring the "NO exemption table" design of `scripts/lint_no_line_pointers.py`
- **AND** the lint MUST NOT report deliberately malformed text inside its own test fixtures, mirroring the self-exemption convention of `scripts/lint_no_line_pointers.py`
- **AND** parenthesis balancing MUST ignore parentheses inside backtick code spans, so that an annotation quoting deliberately unbalanced math (e.g. `` `(1/d_c, 1]` `` in `wayfinder/tickets/A8-2.md`) is still located and checked rather than silently dropped

---

<a id="req-gov-3"></a>

### Requirement: Loop Severity Framework Gap Closure

The system MUST close two severity-framework gaps observed in the DecompMoE audit-verification loop (per `.audit/audit-verification/audit-verification.md` 9 meta-发现清单 #6 severity 误标 pattern + #8 dormant bug framework gap, both surfaced after verify-30 三轴收官 2026-09-19): (a) the current `LOOPS.md` severity framework is **pure reactive** — only upgrading to HIGH when finding has already infected `src/`, leaving dormant bugs (0 active impact but high latent risk × trigger probability) unaddressed; (b) the audit-verification loop has a **default-MEDIUM inertia** bias — when finding text already contains explicit severity keywords (`低危`/`正面记录`/`不构成硬冲突`), audit-verification verdicts still tend to use MEDIUM rather than adopting the finding's self-graded severity.

Concrete obligations:

1. **Dormant bug escalation trigger** — if a finding's `latent_risk ∈ {MEDIUM, HIGH}` OR `trigger_probability ∈ {MEDIUM, HIGH}` (either-dimension rule, per independent-dimension criterion), the audit-verification verdict severity MUST escalate to `HIGH dormant-bug`, even when the current functional impact is 0. The dormant-bug classification is **proactive risk management**, distinct from the reactive HIGH-upgrade rule (which requires "已传染 src/"); the two rules coexist and are applied independently.

   - `latent_risk ∈ {LOW, MEDIUM, HIGH}` evaluation criteria:
     - `LOW` — finding stale value not currently in any foreseeable code path (e.g. doc-level only)
     - `MEDIUM` — finding stale value will affect a deferred feature with limited blast radius (e.g. optional debug metric, optional aux loss)
     - `HIGH` — finding stale value will cause fatal error or 10x+ performance regression if the deferred feature is implemented (e.g. 48 orphan clusters, NaN propagation, security bug)
   - `trigger_probability ∈ {LOW, MEDIUM, HIGH}` evaluation criteria:
     - `LOW` — finding stale value lives in an unused stub / never-read dead code / explicitly-archived ticket
     - `MEDIUM` — finding stale value lives in a ticket that may be read for related-but-not-immediate work
     - `HIGH` — finding stale value lives in the ONLY explicit spec for a deferred feature that the next implementer will read first
   - **Escalation rule**: severity up to `HIGH dormant-bug` ⟺ `latent_risk ∈ {MEDIUM, HIGH} ∨ trigger_probability ∈ {MEDIUM, HIGH}` (either-dimension rule — conservative, max coverage). When both dimensions are `LOW`, finding retains its current MEDIUM (no escalation).

2. **Audit self-correction (reading-finding-text-first rule)** — before the audit-verification loop decides verdict severity in axis-γ 复核, the loop MUST first grep the finding text against the keyword set `{"低危", "正面记录", "正面alignment", "不构成硬冲突", "phasing deferred", "not implemented", "NOT IMPLEMENTED", "no_op", "deferred"}`. If any keyword matches, the loop MUST adopt the finding's self-graded severity:
   - `{"低危", "不构成硬冲突"}` → verdict-LOW
   - `{"正面记录", "正面alignment"}` → verdict-INFO
   - `{"phasing deferred", "not implemented", "NOT IMPLEMENTED", "no_op", "deferred"}` → trigger dormant-bug assessment (per obligation 1)

   The verdict text MUST cite which keyword triggered the auto-adoption (e.g. `finding-keyword "低危文字漂移" → verdict-LOW`). The loop MUST NOT default to MEDIUM if finding-text-explicit severity is detectable from keywords. This rule is **preventive** (applied before default-MEDIUM inertia kicks in), not post-hoc.

3. **Verdict embedding obligation** — every audit-verification verdict MUST embed in its severity-decision text the form `finding-keyword "<kw>" × finding-text-self-grade "<grade>" ⇒ verdict-<severity>` (e.g. `finding-keyword "低危文字漂移" × finding-text-self-grade "LOW" ⇒ verdict-LOW`; for dormant-bug case, `finding-keyword "NOT IMPLEMENTED" × latent_risk "HIGH (48 orphan clusters fatal)" × trigger_probability "HIGH (any Phase 0 reader reads ticket L100)" ⇒ verdict-HIGH dormant-bug`). The embedded form is the audit trail that the rule was honored.

4. **`LOOPS.md` reference binding** — `LOOPS.md` §DecompMoE audit-verification loop "Cycle 单元"段 axis-γ 子段 and §DecompMoE spec-math audit loop "Finding 升格路径"段 MUST each reference this Requirement as the single source of truth for the dormant-bug escalation and audit self-correction clauses. `LOOPS.md` MUST NOT restate the rule in different wording (drift risk); instead it cites this Requirement by capability path (`governance/spec.md` req `Loop Severity Framework Gap Closure`) and Scenario ID.

5. **LOOPS.md version-control prerequisite** — any `LOOPS.md` surgical edit MUST operate on a `LOOPS.md` that is tracked in the repository's git history (not untracked). The change that first adds new content to `LOOPS.md` MUST split into two commits: (i) `chore(audit): import LOOPS.md to version control` (pure import with no content change), then (ii) the substantive edit commit. This prerequisite ensures the audit-verification loop has stable anchors when grepping `LOOPS.md` line numbers in future cycles.

**Source:** `CLAUDE.md` §3 (LOOPS.md is a project-level process doc parallel to `CLAUDE.md`, both governance-origin); `CLAUDE.md` §2 (truth-source hierarchy — spec > doc > code, so process rules live in spec not in LOOPS.md); change `08-fix-loops-md-dormant-bug-framework` design.md (Decision 1 — closed-form dormant-bug risk function `latent_risk ∈ {MEDIUM, HIGH} ∨ trigger_probability ∈ {MEDIUM, HIGH}` ⇒ HIGH dormant-bug; Decision 2 — reading-finding-text-first rule). Test anchors unchanged from the meta-finding surface (in `.audit/audit-verification/audit-verification.md` `verify-30` 三轴收官 evidence): meta-06 (severity 误标 pattern, 2/24 = 8.3% 误标率, verify-21 + verify-24 实证 cycle-17 INFO + cycle-1 LOW 双误标); meta-08 (dormant bug framework gap, verify-18 实证 cycle-13 latent_risk=HIGH × trigger_probability=HIGH ⇒ dormant-bug, 原话建议 L1358-1359 "建议 LOOPS.md 修订: 在 LOOPS.md severity 框架中加 dormant bug 升级条款"); cycle-5 retro-application as no-op boundary case (L1349 latent_risk=LOW + spec 已 supersede ⇒ MEDIUM retained); cycle-17 finding-keyword "正面记录" → verdict-INFO (L1542); cycle-1 finding-keyword "低危文字漂移" → verdict-LOW (cycle-1 finding-1 record); `LOOPS.md` "Finding 升格路径" 段 (scope of LOOPS-B edit); `LOOPS.md` "audit-verification loop axis-γ" 子段 (scope of LOOPS-A edit); `LOOPS.md` "修改记录" 段 (scope of LOOPS-C edit); `openspec/specs/governance/spec.md` req-gov-19 "Source Field Format Invariant for OpenSpec Specs" "governance-origin requirements trigger lint failure" Scenario (governance-migration justification for this Requirement living in `governance/spec.md` not `wayfinder/spec.md`); `openspec/specs/governance/spec.md` req-gov-1 (Test Guard Precision for Closed-Form Numerical Claims — design precedent for governance-origin Requirement); `openspec/specs/governance/spec.md` req-gov-2 (Ticket `(historical, ...)` supersede annotation pattern — pre-existing meta Requirement, NOT modified by this delta; `req-gov-3` chosen to avoid anchor collision).

> **Note**: The `LOOPS.md` line ranges (L64-69, L118-122, L178-198) reference **pre-edit** positions; post this change's surgical edits, those sections shift to L64-70 (Finding 升格路径 +1 bullet for dormant bug 升级条款), L118-124 (axis-γ 子段 +1 line for Reading finding text first rule + 1 line for dormant bug HIGH bullet), L180-201 (修改记录段 + 1 entry). Future readers using these references should `git log --follow LOOPS.md` for line-range history.

#### Scenario: Dormant bug latent risk × trigger probability escalates to HIGH

- **WHEN** an audit-verification loop's axis-γ 复核 finds that a finding satisfies the dormant-bug risk function (`latent_risk ∈ {MEDIUM, HIGH} ∨ trigger_probability ∈ {MEDIUM, HIGH}`, the either-dimension rule)
- **THEN** the audit-verification verdict severity MUST escalate to `HIGH dormant-bug`, distinct from the reactive HIGH (传染 src/) upgrade
- **AND** the verdict MUST cite both `latent_risk` value and `trigger_probability` value explicitly with reasoning (e.g. `latent_risk=HIGH (48 orphan clusters fatal if Phase 0 implemented) × trigger_probability=HIGH (any future Phase 0 reader reads ticket `wayfinder/tickets/A6b-1.md`) ⇒ HIGH dormant-bug`)
- **AND** the cited reasoning MUST be retrievable from the finding's own evidence section (no external reference required); the audit trail is self-contained
- **AND** when both `latent_risk` and `trigger_probability` are `LOW`, finding retains its current MEDIUM (no escalation); this case is the no-op boundary that distinguishes dormant-bug from ordinary stale-finding
- **AND** the scenario is verified by retro-application to `.audit/audit-verification/audit-verification.md` cycle-13 finding 1 (verify-18 evidence L1316-1322): `latent_risk=HIGH` (48 orphan clusters fatal if Phase 0 implemented) × `trigger_probability=HIGH` (any future Phase 0 reader reads ticket `A6b-1.md` "各阶段详细动作" 段) ⇒ dormant-bug HIGH upgrade (was MEDIUM borderline + dormant bug 标注 pre-this-change, becomes HIGH dormant-bug post-this-change)
- **AND** the scenario is verified by retro-application to `.audit/audit-verification/audit-verification.md` historical cycle-5 finding 1 (verify-18 evidence L1349): `latent_risk=LOW` (spec 已 supersede) × `trigger_probability=LOW` (ticket 已 deprecated for forward Phase 0 — **inferred**; source L1349 comparison table has only `finding / 当前 impact / latent risk / severity 评级` 4 columns and **no `trigger_probability` column**; inference: cycle-5 stale claim is doc-level θ_Voronoi drift (52° vs 67.24°) per the table's "低 (spec 已 supersede)" annotation, AND cycle-5 ticket has been superseded by spec req-11 (4070 MVP Hyperparameter Set; the audit log cited this point as req-1) verbatim (verify-2 axis-β CITE-OK×4 records this supersede), so trigger_probability meets the LOW criterion "explicitly-archived ticket" from this Requirement's obligation 1 evaluation criteria — cross-referenced from cycle-13 evidence base showing the same author flagged `trigger_probability` as inferable from spec/ticket state) ⇒ MEDIUM retained (no dormant-bug escalation); cycle-5 is the no-op boundary case

#### Scenario: Audit self-correction reads finding-text-explicit severity before defaulting to MEDIUM

- **WHEN** audit-verification axis-γ 复核 begins for any finding
- **THEN** the loop MUST grep finding text against the keyword set `{"低危", "正面记录", "正面alignment", "不构成硬冲突", "phasing deferred", "not implemented", "NOT IMPLEMENTED", "no_op", "deferred"}` BEFORE deciding verdict severity (preventive step)
- **AND** if `{"低危", "不构成硬冲突"}` matches, the verdict MUST adopt `LOW` (not MEDIUM)
- **AND** if `{"正面记录", "正面alignment"}` matches, the verdict MUST adopt `INFO` (not MEDIUM)
- **AND** if `{"phasing deferred", "not implemented", "NOT IMPLEMENTED", "no_op", "deferred"}` matches, the verdict MUST trigger dormant-bug assessment per Scenario above (not direct MEDIUM)
- **AND** the verdict text MUST cite which keyword triggered the auto-adoption (e.g. `finding-keyword "低危文字漂移" → verdict-LOW`; `finding-keyword "正面记录" → verdict-INFO`; `finding-keyword "NOT IMPLEMENTED" → trigger dormant-bug assessment`)
- **AND** the loop MUST NOT default to MEDIUM if finding-text-explicit severity is detectable from keywords (preventive override)
- **AND** the scenario is verified by retro-application to `.audit/audit-verification/audit-verification.md` cycle-17 finding 1 (verify-21 evidence L1534-1564): finding text contains `正面记录` + `alignment 完美` ⇒ verdict MUST be INFO (was MEDIUM 误标 pre-this-change, becomes INFO post-this-change via finding-keyword "正面记录" auto-adoption)
- **AND** the scenario is verified by retro-application to `.audit/audit-verification/audit-verification.md` cycle-1 finding 1 (verify-24 evidence L1795-1813): finding text contains `不构成硬冲突` + `低危文字漂移` ⇒ verdict MUST be LOW (was MEDIUM 误标 pre-this-change, becomes LOW post-this-change via finding-keyword "低危文字漂移" auto-adoption)
- **AND** the scenario's mislabeling-rate target is 0% (was 8.3% = 2/24 pre-this-change, per verify-21 + verify-24 evidence); future audit-verification loops MUST track this metric and any regression to >0% indicates reading-finding-text-first rule violation

<a id="req-gov-4"></a>

### Requirement: Ticket Advisory Boundary — Stale Contamination Monitoring

The advisory status of `wayfinder/tickets/*.md` (per `CLAUDE.md` §8 "2026-08-21 裁决") SHALL NOT be interpreted as "ticket stale has no operational impact". Specifically:

1. **Advisory non-binding scope** — tickets MAY be superseded by OpenSpec changes without amending the ticket itself; this is the ONLY meaning of "advisory". The advisory scope covers ticket-edit policy (whether ticket text may diverge from spec) and does NOT extend to claims about ticket-side information having no downstream effect on `src/` or `tests/`.

2. **Operational impact** — ticket stale values MAY propagate to `src/` via three empirically-observed channels: (i) MVPConfig default values copied directly from ticket numbers (per `commit adf41ef` 2026-09-19 history: `MVPConfig.beta_initial = 1.0` was originally sourced from `wayfinder/tickets/A4-1.md` `β_0 ≈ 1.0`; closed by `commit adf41ef` migrating to spec closed-form `0.1 + 31.9 · Sigmoid(γ_init)`); (ii) tests `assert MVPConfig().field == stale_value` LOCKS the propagation (per `commit adf41ef` history: `tests/test_beta.py::test_beta_param_init_default` originally had `assert MVPConfig().beta_initial == 1.0`; closed by migration to `pytest.approx(expected, abs=1e-3)` deriving expected from spec closed form); (iii) any implementation reading ticket directly without consulting spec reproduces stale values (cycle-9 worst-case: ticket `A6a-2.md` `f_i^avg < 1/128` historical vs spec `1 / (2 · N_e)` parameterized form, the `src/` boundary now uses spec parameterization per `src/decompmoe/safeguards.py::_dead_expert_threshold` `_dead_expert_threshold(N_e) = 1.0 / (2.0 * N_e)`).

3. **Monitoring obligation** — `.audit/audit-verification/audit-verification.md` MUST periodically verify the ticket ↔ spec ↔ src triangle for drift propagation. The empirical evidence base (cycle-9 ticket-stale pattern + remaining MEDIUM finding family across multiple cycles) establishes that "ticket-stale → src-pollution" is a recurring pattern requiring active monitoring, NOT a passive advisory. A "传染链已断" verdict (the spec is the truth source and the stale propagation has been interrupted at the `src/` boundary) does NOT exempt the project from this monitoring obligation — recurrence remains possible whenever a new contributor reads a ticket without consulting the corresponding spec. The path named in this clause is the one that exists in the repository (`.audit/audit-verification/audit-verification.md`); the bare `.audit/audit-verification.md` form previously named here does not resolve.

4. **Drift remediation protocol** — when ticket stale is detected propagating to `src/`: (a) ticket MUST receive a `(historical, <original reading>; superseded by spec req-N <Requirement title> (`#req-N`) via <change> Decision M)` annotation preserving the decision chain (canonical form per `openspec/specs/governance/spec.md` req-gov-19 "Source Field Format Invariant for OpenSpec Specs" Scenario "every Source field contains a wayfinder ticket reference"; the line-addressed `req-N L###` variant is legacy and MUST NOT be newly written); (b) `src/` default values MUST be updated to spec canonical values; (c) tests using `assert == stale_value` MUST migrate to `pytest.approx(spec_value, abs=...)` per `CLAUDE.md` §6 第 8 条 float closed-form convention (formalized by `req-gov-1`).

**Source:** `CLAUDE.md` §8 (cycle-7 audit-verification meta-洞察 boundary clarification, amended by this change)

#### Scenario: ticket advisory scope is bounded to ticket-edit policy

- **WHEN** a developer reads `CLAUDE.md` §8 "ticket 为历史决策记录（参考性、非约束性）" together with this Requirement's clause (1)
- **THEN** the advisory interpretation MUST be limited to ticket-edit policy (whether `wayfinder/tickets/*.md` text may diverge from spec), and MUST NOT be extended to claims that ticket-side numerical values have no downstream effect on `src/` or `tests/`

#### Scenario: three contamination channels are independently verifiable

- **WHEN** audit-verification loop checks ticket ↔ spec ↔ src triangle for drift propagation (per clause (3) monitoring obligation)
- **THEN** the three contamination channels enumerated in clause (2) — (i) MVPConfig default values copied from ticket, (ii) tests `assert == stale_value` LOCKS, (iii) reader-ticket-not-spec reproductions — MUST each be independently verifiable by (a) `grep` of MVPConfig dataclass fields against ticket numerical claims, (b) `grep` of `assert MVPConfig().field ==` patterns in `tests/`, (c) absence of canonical-API guards in any module reading ticket-derived constants directly

#### Scenario: drift remediation protocol enforces three-step closure

- **WHEN** a ticket-stale finding is detected propagating to `src/` (per audit-verification three-axis verdict or independent reviewer)
- **THEN** closure of that finding MUST execute the three steps enumerated in clause (4) — (a) ticket `(historical, ...)` annotation, (b) `src/` default value update, (c) tests `pytest.approx` migration — in that order, and a partial closure (e.g., step (a) without (b) and (c)) MUST NOT be considered a fully-closed finding under this Requirement

#### Scenario: the monitoring obligation names a path that resolves

- **WHEN** a reader resolves the path named in clause (3) against the repository tree
- **THEN** the named path MUST exist as a readable file; a monitoring obligation pointing at a path that does not resolve leaves the obligation without an executable referent and MUST be reported as a defect

<a id="req-gov-5"></a>

### Requirement: Numeric Literal Provenance in Specs

**Source:** `CLAUDE.md` §6 (Hard Constraints), `CLAUDE.md` §2 (Truth Source Hierarchy), change `2026-10-02-repair-spell-numeric-literal-provenance` design.md (Decision A2 magnitude self-consistency, Decision A3 three machine-checkable defect classes), change `2026-10-19-repair-voronoi-frame-attribution-and-mc-seed-provenance` design.md (Decision D4 — fourth defect class C6)

The system MUST NOT admit a numeric literal into any peer spec under `openspec/specs/**` unless the literal carries provenance, and MUST NOT let a literal without provenance carry a proof obligation.

Concretely: a spec numeric literal MUST state (a) the value, (b) **what determines that value** — the governing equation, convergence criterion, or estimator whose property it is — and (c) a recomputation entry point (a derivation chain, or a named script/change whose evidence reproduces it). A literal that satisfies (a) alone is a magic number and MUST NOT enter a spec.

Four defect classes are named because they are machine-checkable without re-running an oracle, and because this repository has produced one instance of each:

1. **C1 — magnitude impossibility.** The literal's decimal precision exceeds what its claimed computation path can produce. Discriminator: if the literal is a residual of magnitude `r`, the compared quantities must agree to `-log10(r)` decimal places; a single float64 operation has a rounding floor near `1e-16` (53-bit mantissa). A literal demanding agreement far below that floor is impossible on the claimed path and MUST be replaced, not restated. Repository instance: a bisection residual quoted as `5.01e-52`, which would require 51.3 decimal places of agreement (`-log10(5.01e-52) = 51.30016`) — 35 orders of magnitude below the float64 floor.
2. **C2 — a bracket tolerance presented as a root property.** A value produced by a solver's internal convergence criterion MUST NOT be labelled as the value at the mathematical root unless it is evaluated at that root by the definition equation. If it is a bracket tolerance, the spec MUST say so. Repository instance: the same `5.01e-52`, which is the oracle's own bisection bracket residual, not the residual at the canonical root (measured `1.4635872379108090131680874e-17` at N_e=16 and `1.9420345120803994000206689e-18` at N_e=64, mpmath `betainc(a, b, 0, x, regularized=True)` at dps=60).
3. **C3 — an API default read as an API semantic.** A statement about what a library call *does* MUST be established by reading the library's source and by a behavioural construction, not by its documentation wording or by a remembered default. Repository instance: a claim that `pytest.approx(expected, abs=T)` applies `max(T, rel*|expected|)`; on pytest 9.1.1 the `rel` default is `None`, not `1e-6`, and the `abs` branch returns before the `max`, so the tolerance is exactly `T`.
4. **C6 — a single measured value presented under two reference frames.** Two labels that name different computation paths MUST NOT quote the same number unless that number was measured in both. Discriminator: re-measure each labelled path at the evaluation point the spec names; if the two results differ, the shared value is a C6 defect regardless of whether both sit inside a stated bound. The two labels MUST additionally name their **evaluation point**, because a frame is defined by the triple (path, precision, evaluation point) and dropping the third makes two frames incomparable. Repository instance: `governance` req-gov-1 obligation 4 quoted `1.4635872379108090131680874e-17` as both the impl-internal and the true closed-form value of the same residual and asserted the frames "coincide exactly"; measured, the impl-internal value is `9.71445146547012e-17` at N_e=16 and `3.469446951953614e-17` at N_e=64. **C4 and C5 are deliberately skipped**: they are already bound by `governance` req-gov-6 to unrelated classes, and `C3` is already double-booked between this Requirement and req-gov-6, so this enumeration continues at C6 rather than registering a second meaning for an occupied code.

#### Scenario: A magnitude-impossible literal is detected without re-deriving it

- **WHEN** a numeric literal in a peer spec is a residual of magnitude `r` and its text names a float64 computation path
- **THEN** the required decimal agreement `-log10(r)` MUST be at most 16 decimal places
- **AND** if `-log10(r) > 16`, the literal MUST fail the check and MUST NOT be restated into another literal; the defect class MUST be recorded as C1
- **AND** the failure message MUST embed the actual magnitude as `f"actual={...}"`

#### Scenario: A bracket tolerance is labelled as such

- **WHEN** a spec literal is produced by a solver's convergence criterion rather than evaluated at a mathematical root
- **THEN** the spec MUST label it as the convergence criterion's tolerance and MUST NOT describe it as the value at the root
- **AND** if the spec claims a root value, that value MUST be obtained by evaluating the governing definition equation at the root
- **AND** the two MUST NOT be interchanged in the same Requirement

#### Scenario: An API-semantics claim is settled by source and behaviour, not by wording

- **WHEN** a spec states what a third-party API call does with a given argument combination
- **THEN** the claim MUST be accompanied by a source reference and by a behavioural construction that discriminates between the candidate readings
- **AND** if two candidate readings give the SAME result for the claim at hand, the spec MUST state which reading it used rather than leaving it implicit
- **AND** the environment in which the claim was measured MUST be named, because library defaults are version-dependent

#### Scenario: Two reference frames are not credited with one shared value

- **WHEN** a peer spec labels two or more values with reference-frame labels naming different computation paths
- **THEN** each label MUST carry its OWN measured value, and MUST name the evaluation point it was measured at
- **AND** two labels MUST NOT quote the same number unless that number was measured under both paths; the lint MUST report C6 naming the file, both labels and the shared literal, and MUST exit non-zero
- **AND** the lint MUST report green only against a tree in which each labelled value was measured on its own path, so that a silently-passing check is itself detectable
- **AND** `openspec/changes/archive/**` MUST be out of scope, per the "Archive copies are not retro-edited" Scenario below

#### Scenario: Archive copies are not retro-edited

- **WHEN** a defective literal also appears inside `openspec/changes/archive/**`
- **THEN** the archived copy MUST be left byte-identical, because it is the historical record of what a past change did
- **AND** this Requirement's Source field MUST register the retained occurrence so a later auditor can distinguish "deliberately retained history" from "missed fix"

#### Scenario: Numeric assertions inside this Requirement obey the discipline it states

- **WHEN** a Scenario of this Requirement asserts a numeric value
- **THEN** an integer closed form MUST use bare `==` and a float closed form MUST use `pytest.approx(value, abs=...)`
- **AND** the failure message MUST embed the computed value as `f"actual={...}"`
- **AND** `pytest.approx(..., abs=0)` MUST NOT appear on an integer closed form

<a id="req-gov-6"></a>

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
- **AND** `wayfinder` and `decompmoe-skeleton` sharing `req-1` through `req-22` MUST NOT be reported
  as duplicate ids, because clause 3 uniqueness is per-file

#### Scenario: the citation lint discriminates against the pre-change tree

- **WHEN** `scripts/lint_req_gov_6_citation.py` is evaluated against the repository state before this
  change
- **THEN** it MUST report C5 violations for the known unbound references and exit non-zero
- **AND** it MUST report green only against the post-migration state, so that a silently-passing
  check is itself detectable

<a id="req-gov-7"></a>

### Requirement: Archive Gate Must Be Executable

Every gate named as an `/opsx:archive` precondition MUST be a runnable command, MUST
exit non-zero on a tree that carries the defect class it claims to detect, and MUST be
reachable from a single named entry point. `CLAUDE.md` §3 MUST NOT enumerate individual
lint scripts: a list that must be edited by hand whenever a lint is added can and does
drift out of step with the scripts actually present, and a drifted list is a gate that
silently covers nothing.

**Source:** `CLAUDE.md` §3 (Workflow Conventions — the `/opsx:archive` precondition clause),
change `2026-10-03-a5-archive-gate-executability` design.md (Decision D1 — glob discovery
replaces enumeration)

#### Scenario: The gate list is not a separate list

- **WHEN** a new lint is added under `scripts/`
- **THEN** it MUST become part of the archive precondition without any edit to `CLAUDE.md`
- **AND** the precondition MUST name one entry-point command, not a per-script list

#### Scenario: A gate that cannot fail is not a gate

- **WHEN** the entry point discovers zero lints
- **THEN** it MUST exit non-zero
- **AND** it MUST NOT report a pass on the grounds that no discovered lint reported a violation

#### Scenario: The change being archived is validated as a change

- **WHEN** the archive precondition runs for a change with no spec delta and no `skip_specs`
- **THEN** the entry point MUST exit non-zero
- **AND** the reported cause MUST name the missing delta or the missing `skip_specs` marker
- **AND** the check MUST be scoped to the change being archived, so that unrelated stale changes in the same directory do not determine the result

<a id="req-gov-8"></a>

### Requirement: Gate Result Must Be Reproducible

A gate run MUST record `git rev-parse HEAD` and three content-sensitive components: the committed base (`git rev-parse HEAD`), a digest of the *content* of every tracked modification staged or unstaged (`sha256(git diff HEAD)`), and a digest of every untracked file's bytes enumerated individually, so that a new file inside an untracked directory counts
before executing, and MUST re-verify both after the last gate completes. If either
differs, the run MUST be reported as INVALID — a state distinct from both pass and
failure. An archive MUST be gated against a quiesced worktree, because a green result
computed over a tree that changed mid-run describes content that no longer exists. A digest of `git status --porcelain` does not satisfy this Requirement: porcelain encodes a path and a status letter, not content, so two worktrees differing only in the bytes of an already-dirty file produce byte-identical porcelain and therefore a byte-identical digest.

**Source:** `CLAUDE.md` §3 (Workflow Conventions), change
`2026-10-03-a5-archive-gate-executability` design.md (Decision D2 — exit code 2 reserved
for an unstable worktree)

#### Scenario: The worktree changes while the gates run

- **WHEN** the post-run `git rev-parse HEAD` or worktree digest differs from the pre-run value
- **THEN** the entry point MUST report `GATE RESULT INVALID`
- **AND** it MUST exit with a code distinct from both the pass code and the violation code
- **AND** it MUST NOT print a pass summary for that run

#### Scenario: A dirty state with an unchanged file count is still a change

- **GIVEN** two different dirty worktrees that contain the same number of changed entries
- **THEN** the run MUST still detect the change
- **AND** the comparison MUST NOT rely on a changed-entry count alone

#### Scenario: A stable run is reported normally

- **WHEN** every gate completes and the pre-run and post-run snapshots are identical
- **THEN** the result MUST be reported as pass or violation according to the gates alone

#### Scenario: Two worktrees differing only in the bytes of a dirty file

- **GIVEN** one tracked file already modified, whose content then changes again without its path or its status changing
- **THEN** a digest of `git status --porcelain` MUST be identical for both states
- **AND** the run MUST still detect the change, from tracked content rather than from porcelain
- **AND** a derived count of changed entries MUST NOT be treated as an independent signal, because it is a coarser function of the same porcelain string

<a id="req-gov-10"></a>

### Requirement: Spec Anchor Ledger Survives Archive And Names Every Loss

`openspec archive` MUST leave the spec anchor ledger unchanged. The archive
procedure MUST be: write the ledger, archive, compare the ledger, restore any lost
anchor surgically, re-verify. Re-running the archive MUST NOT be used to repair a
lost anchor, because a second archive overwrites the first repair.

A point-in-time coverage check MUST NOT be treated as sufficient on its own. It
does detect a swallowed anchor, because a swallow removes one Requirement's
block-start anchor while leaving the heading count alone, and a simultaneously
added Requirement carries its own anchor, so the deficit cannot be cancelled. What
it cannot do is name anything: it reports a per-capability deficit rather than the
anchor id or the Requirement that lost it, it cannot see an anchor id that
survived but was re-attached to a different Requirement, and it cannot separate a
lost anchor from one the change declared and never added. The ledger comparison
MUST supply those three, and MUST report a lost anchor by id and by the Requirement
it introduced, in a list separate from the declared-but-never-added one and from the
deliberately-removed one.

A deliberately removed anchor is a **third** class, distinct from both of the
others. A `## REMOVED Requirements` block carries no anchor of its own — the block
is a Requirement heading plus Reason and Migration — so the removed anchor id MUST
be recovered by matching the removed Requirement's title against the *baseline*
ledger, never by taking the delta's own word for it: the ledger exists to report
what the archive actually did, not to re-assert what the delta asked for. A
deliberately removed anchor MUST NOT be reported as lost. Reporting it would emit a
permanent false "restore surgically, do NOT re-run archive" instruction, and
following that instruction is itself wrong — restoring the anchor of a Requirement
the change deliberately deleted resurrects a Requirement that was supposed to be
gone. The lookup MUST be scoped by capability, because anchor ids are
per-capability and an unscoped id match against another capability's ledger MUST NOT
be treated as a hit. A deliberate removal MUST still be disclosed in its own
labelled list even when it accompanies a genuine loss, so that the exclusion cannot
be applied over-broadly. When any of the three classes is non-empty, the report MUST
state that counts alone cannot separate **three** classes, not two.

**Source:** `CLAUDE.md` §6 (Hard Constraints — the 100% anchor coverage clause), change `2026-10-03-a5-archive-gate-executability` design.md (Decision D4 — a ledger, not a point-in-time count), corrected by change `2026-10-03-fix-a5-review-findings-round-2` design.md (Decision D2 — the D4 premise was measured and is false), extended by change `2026-10-04-close-gate-snapshot-and-ledger-class-drift` design.md (Decision D1 — a deliberate removal is a third class, not a loss)

#### Scenario: A swallowed anchor is a count deficit, not an invisible loss

- **WHEN** the archive drops the anchor of the Requirement following the one it rewrote
- **THEN** the Requirement-heading count and the block-start anchor count diverge
- **AND** a point-in-time coverage check MUST report the uncovered Requirement
- **AND** the deficit MUST NOT be cancellable by any simultaneous addition, because an added Requirement carries its own anchor and moves both counts together

#### Scenario: Naming what a count cannot

- **GIVEN** a baseline ledger and a current ledger taken across one archive
- **THEN** a before/after comparison MUST name each lost anchor id and the Requirement title it introduced
- **AND** it MUST report an anchor id whose id is unchanged but whose introduced title changed, which a count-based check reports as fully covered
- **AND** only a before/after comparison is permitted to make that claim

#### Scenario: Lost and never-added are separate classes

- **GIVEN** a baseline ledger, one anchor that disappeared, and one anchor the change declared it would add but which is absent
- **THEN** both MUST be reported
- **AND** they MUST appear in separate labelled lists
- **AND** a report giving only the net count MUST be treated as insufficient

#### Scenario: A block boundary requires the Requirement heading to follow the anchor

- **WHEN** a standalone anchor line is followed by a blank line and prose rather than a `### Requirement:` heading
- **THEN** it MUST NOT be treated as a Requirement block start
- **AND** an anchor quoted inline inside prose MUST NOT be counted as a Requirement header

#### Scenario: A section sub-anchor is not a declared Requirement

- **GIVEN** an `## ADDED Requirements` delta block whose Requirement also carries a block-level section anchor such as `req-20-mci`
- **THEN** only the anchor that introduces the `### Requirement:` heading MUST be collected as a declared addition
- **AND** the section anchor MUST NOT be reported as a declared-but-never-added anchor, because the declared set is compared against block starts, which never contain it

#### Scenario: Repairing a lost anchor

- **WHEN** the ledger comparison reports a lost anchor
- **THEN** the anchor and its following blank line MUST be restored by direct edit

#### Scenario: A deliberately removed anchor is a third class, not a loss

- **GIVEN** a baseline ledger naming a Requirement that the change's `## REMOVED Requirements` block deletes, alongside a genuinely swallowed anchor and a declared-but-absent anchor
- **THEN** the deliberate removal MUST be reported in its own labelled list
- **AND** it MUST NOT appear in the lost list, because restoring the anchor of a deliberately deleted Requirement is itself wrong
- **AND** the report MUST state that counts alone cannot separate **three** classes, not two
- **AND** a removed anchor id that another capability still uses MUST NOT be excluded, because the lookup MUST be scoped by capability

<a id="req-gov-11"></a>

### Requirement: Spec Requirements Carry A Source Field

Every Requirement in a capability spec MUST carry a top-level `**Source:**` field. A
Requirement that ships without one MUST fail the gate. Requirements that predate this
Requirement and have no field MUST be listed in a registry of justified exemptions,
and the registry MUST be an explicit, reviewable list of anchor ids rather than a count
or a prefix, so that a newly authored Requirement without a field fails immediately.

A registry entry MUST record the capability and the anchor id it exempts. An entry that
names an anchor id which no longer exists, or which now carries a field, MUST itself be
reported, so the registry cannot silently outlive the defect it was written to excuse.

The gate MUST locate the `**Source:**` field with a pattern that accepts a leading
indent, a `>` quote marker, or an ordered-list marker ahead of the field, and MUST
slice the field body from the **end of that pattern's match**. A fixed-length slice
MUST NOT be used: because the field marker is not at a constant offset once those
prefixes are permitted, a fixed-length slice cuts the body at the wrong place and
reports a correctly formed field as a violation. A line yielded as a Source-field
line but not matched by the pattern MUST be reported as an internal inconsistency
rather than silently skipped, so a future change to the field generator cannot turn
a body-slicing bug into a silently absent check.

**Source:** `CLAUDE.md` §3 (Source 反链 requirement) and §6 (the ban on unverifiable clauses), change `2026-10-03-fix-a5-review-findings-round-2` design.md (Decision D4 — grandfather, do not fabricate lineage), extended by change `2026-10-04-close-gate-snapshot-and-ledger-class-drift` design.md (Decision D2 — slice the field body at the match end, never at a fixed length)

#### Scenario: A new Requirement without a Source field

- **WHEN** a Requirement is added to a capability spec without a top-level `**Source:**` field
- **THEN** the Source-field gate MUST report the capability and the Requirement title
- **AND** it MUST exit non-zero

#### Scenario: A pre-existing Requirement with no field is exempt by id

- **GIVEN** a Requirement whose anchor id appears in the justified-exemption registry
- **THEN** the existence check MUST NOT report it
- **AND** the registry MUST be reported separately from the violation list, so a green run does not imply full coverage

#### Scenario: A stale exemption is itself a finding

- **GIVEN** a registry entry whose anchor id no longer exists, or whose Requirement now carries a `**Source:**` field
- **THEN** the gate MUST report the stale entry
- **AND** it MUST exit non-zero, so the registry must be pruned rather than accumulate

#### Scenario: The Source field body is sliced at the match end, not at a fixed length

- **GIVEN** a `**Source:**` field preceded by an indent, a `>` quote marker, or an ordered-list marker
- **THEN** the field body MUST be sliced at the end of the pattern match on the field marker
- **AND** a fixed-length slice MUST NOT be used, because it cuts the body at the wrong offset and reports a correctly formed field as a violation

<a id="req-gov-12"></a>

### Requirement: Ledger Baseline Identity Must Be Declared And Judgmentable

A ledger entry produced by the gate entry point MUST carry a field recording, alongside
the committed base it was written at, **which tree its anchors were read from**. The
field MUST be present on every entry, and MUST NOT be named after the committed base,
because the content a ledger entry actually holds is read from the working tree while
the base it names is read from `git rev-parse HEAD`. On a dirty worktree those two are
**constructionally decoupled**: both values are correct, and the entry is
self-contradictory to any reader who infers the content from the field name.

The field's value is the digest of the working tree's content at write time when the
tree differed from the committed base, and `null` when it did not. `null` is a recorded
value stating that the content **is** the committed base's content — not an omitted
field. Absence of the field is a third, distinct state and means the entry predates the
contract.

A comparison whose baseline is reconstructed **from the committed base alone** MUST NOT
return a pass or a violation when the entry's declared baseline is the working tree, and
MUST NOT return a pass or a violation when the digest field is absent. Both cases MUST
return a third outcome — *unknown* — distinct from both pass and violation. This extends
`req-gov-8`'s rule that a pass and a "do not know" must never be read as the same thing
from the gate layer down to the ledger layer.

The baseline shapes and their verdicts are:

| Entry shape | Declared baseline | Permitted verdict for a HEAD-only comparison |
|---|---|---|
| field present, value `null` | the committed base | pass / violation |
| field present, value a digest string | the working tree | **unknown** |
| field present, value of any other type or an empty string | **unknown** | **unknown** |
| field absent (legacy entry) | **unknown** | **unknown** |

Writing a ledger entry MUST NOT be refused because the working tree is dirty. The
archive procedure writes the ledger before the archive runs, at a point where the
change's spec delta has been applied but not yet committed, so a dirty working tree is
the **normal** state of that procedure rather than an anomaly. A digest records which
tree the entry came from; it is a **provenance marker, not a write gate**. Turning it
into a precondition would deadlock the legal procedure.

A count of anchors MUST be qualified by the counting rule that produced it. A bare
count is not self-describing: counting only anchors immediately followed by a
Requirement heading and counting every anchor element yield different totals on the same
tree, and a reader who recomputes with the other rule cannot tell which the number meant.
A legacy entry or prose figure MUST additionally be recorded as *not reconstructible*
when no version-controlled object can rebuild it, so that it is never cited alongside
figures that can be recomputed.

**Source:** `CLAUDE.md` §3 (archive precondition and ledger precondition; "文字断言不构成可验条款" — a text-only obligation is not an enforceable clause), `CLAUDE.md` §6 (bare-`==` for integer closed forms, `pytest.approx(..., abs=...)` for float), change
`2026-10-04-archive-evidence-provenance` design.md (Decision D2 — digest is a provenance marker not a write gate; Decision D4 — the lint scans the change under the knife plus `docs/**`, scoped by `GATE_CHANGE`; Decision D11 — a scanned file MUST NOT restate this lint's own output), change
`2026-10-04-a5-archive-gate-executability` design.md (Decision D2 — `req-gov-8`'s
content-sensitive digests, reused verbatim as the ledger digest recipe)

#### Scenario: The ledger was written while the worktree was dirty

- **WHEN** a ledger entry is written while the working tree has tracked modifications or untracked files
- **THEN** the entry MUST carry a non-empty working-tree content digest
- **AND** the entry MUST NOT be rejected, refused, or skipped
- **AND** a later comparison that reconstructs the baseline from the committed base alone MUST report the outcome as *unknown*, not as a pass and not as a violation

#### Scenario: A legacy ledger entry carries no digest field

- **WHEN** a comparison is run against a file that parses as a ledger entry but has no working-tree digest field
- **THEN** the tool MUST report the outcome as *unknown*
- **AND** it MUST NOT report a pass on the grounds that no rule was violated
- **AND** it MUST NOT report an anchor-level violation on the grounds that the missing field makes the entry malformed

#### Scenario: The input is not a ledger entry at all

- **WHEN** a comparison is run against a file that does not parse as a ledger entry
- **THEN** the tool MUST reject the input as a caller error
- **AND** it MUST NOT present that rejection as an anchor-level verdict
- **AND** the distinction MUST remain visible, so that "your input was not a ledger" is never read as "your anchors drifted"

> The previous wording of the legacy scenario forbade *any* violation for a malformed
> entry, which collided with this one: a file with no `ledger` key is rejected before
> the three-state logic is reached, and that rejection is a parse failure, not a
> comparison. The prohibition is now scoped to anchor-level verdicts, where it
> protects the property that matters — a missing baseline field can never be
> misreported as anchor drift.

#### Scenario: A clean worktree makes the two values coincide

- **WHEN** a ledger entry is written while the working tree is clean
- **THEN** the digest field MUST be `null`
- **AND** a comparison against the committed base MUST still be able to return an ordinary pass or violation

#### Scenario: A dirty worktree is the normal state of the archive procedure

- **WHEN** the ledger is written as part of the archive precondition, at a point where the change's delta has been applied but not yet committed
- **THEN** the write MUST proceed
- **AND** the entry MUST record that its baseline is the working tree rather than the committed base

#### Scenario: A bare anchor count with no stated counting rule

- **WHEN** evidence text states an anchor count without naming the counting rule that produced it
- **THEN** the gate MUST report the entry as lacking a declared baseline
- **AND** a recomputation under the other counting rule MUST NOT be treated as a contradiction of the stated figure

<a id="req-gov-13"></a>

### Requirement: Default Relative Term In A Numerical Comparison Must Be Declared And Derived

A numerical comparison performed by a comparator whose relative-tolerance parameter defaults to a nonzero value MUST supply that parameter explicitly, and the supplied value MUST be derivable from the magnitude of the protected quantity and the precision the spec declares for it. A comparison MUST NOT rely on an unstated default relative term. A comparator whose relative term defaults to absent (an absolute-only form) is not constrained by this Requirement; it is constrained by req-gov-18 (absolute-tolerance derivation) instead, so an absent relative term is not an exemption from declaring a derived absolute bound.

#### Scenario: Relative term left at an unstated default
- **WHEN** a test compares two values with a comparator whose relative-tolerance parameter defaults to a nonzero value (e.g. `torch.allclose` with `rtol` defaulting to `1e-5`) and does not supply `rtol` explicitly
- **THEN** the relative term MUST be treated as undeclared, and the assertion MUST NOT be counted as satisfying a derived-tolerance obligation

#### Scenario: Absolute-only comparator is judged under req-gov-18, not here
- **WHEN** a comparator omits the relative term because its form is absolute-only (the relative term defaults to absent)
- **THEN** the assertion MUST NOT be counted as satisfying this Requirement; its absolute tolerance is judged under req-gov-18 instead

**Source:** `CLAUDE.md` §6 (Hard Constraints — 数值直接对账 / 阈值须可导出), §6 第 8 条 (对账方式依数值类型二分), change `generalize-numeric-comparison-tolerance-obligation` design.md (Decision D2 — originating audit findings FIX-001, 隐式 `rtol` 默认参与判定; FIX-020, req-gov-1 枚举代替一般义务)

<a id="req-gov-14"></a>

### Requirement: Numerical Comparison Must Declare At Least One Tolerance

A numerical comparison MUST NOT be asserted without supplying at least one of an absolute tolerance or a relative tolerance. A comparison whose pass condition is therefore decided entirely by comparator defaults MUST NOT appear, because no party selected either bound.

#### Scenario: Neither tolerance supplied
- **WHEN** a test asserts a numerical comparison supplying neither an absolute nor a relative tolerance (e.g. `torch.allclose(a, b)` with no `atol`/`rtol`)
- **THEN** the assertion violates this Requirement, because its pass condition is decided solely by comparator defaults

#### Scenario: At least one tolerance supplied
- **WHEN** a test asserts a numerical comparison supplying at least one explicit tolerance (absolute or relative)
- **THEN** the assertion satisfies this Requirement

**Source:** `CLAUDE.md` §6 (Hard Constraints — 数值直接对账 / 禁止文字断言), change `generalize-numeric-comparison-tolerance-obligation` design.md (Decision D2 — originating audit finding FIX-001, 3 处比较完全不给容差)

<a id="req-gov-15"></a>

### Requirement: Negative-Polarity Numerical Comparison Must Declare Its Tolerance

A comparison asserted in the negative (an assertion that two quantities differ beyond a tolerance) MUST supply its tolerance explicitly. For a negative-polarity assertion the relative term widens the band of values considered equal, making the assertion harder to satisfy; an unstated default relative term therefore acts in the direction opposite to a positive-polarity assertion. An undeclared tolerance on such an assertion MUST be treated as not given.

#### Scenario: Negative-polarity assertion with unstated default
- **WHEN** a test asserts `not <comparator>(a, b)` without supplying `rtol`, on a comparator whose relative term defaults to a nonzero value
- **THEN** the default relative term widens the equality band and makes the negative assertion stricter; the tolerance MUST be treated as undeclared and MUST be supplied explicitly to state the assertion's true bound

#### Scenario: Negative-polarity assertion with declared tolerance
- **WHEN** a test asserts a negative-polarity comparison supplying its tolerance explicitly
- **THEN** the assertion satisfies this Requirement

**Source:** `CLAUDE.md` §6 (Hard Constraints — 测试须测原理, 阈值须可导出), change `generalize-numeric-comparison-tolerance-obligation` design.md (Decision D3 — originating audit finding FIX-001, 8 处 `assert not torch.allclose` 中默认 `rtol` 方向与失明相反)

<a id="req-gov-16"></a>

### Requirement: Tensor Closed Form Is Guarded By An Explicit Relative Term

A spec-declared float closed form whose value is a **tensor** MUST be guarded by `torch.allclose(a, b, atol=X, rtol=0.0)` with `X` explicit and derived, or by an exact-equality assertion when the claim is an identity. `pytest.approx` MUST NOT guard it. A **scalar** float closed form continues under req-gov-1 obligation 2 to use `pytest.approx`; this extends that form to tensors.

**Source:** `CLAUDE.md` §6, change `generalize-numeric-comparison-tolerance-obligation` design.md (D6)

#### Scenario: Tensor closed form guarded by an explicit absolute tolerance
- **WHEN** a test verifies a spec-declared float closed form whose value is a tensor, using `torch.allclose(a, b, atol=X, rtol=0.0)` with `X` stated and derived
- **THEN** the assertion satisfies this Requirement

#### Scenario: Tensor closed form guarded by pytest.approx
- **WHEN** a test guards a tensor-valued closed-form claim with `pytest.approx`
- **THEN** the assertion violates this Requirement, because pytest dispatches a `torch.Tensor` through its internal `ApproxNumpy` path, yields a bare `bool` that drops the `f"actual={...}"` message, and checks neither dtype nor shape

<a id="req-gov-17"></a>

### Requirement: Ticket Drift Guard — Association Key And Value Comparison

A ticket's numeric value that contradicts the specification Requirement it is bound to MUST carry a `(historical, ...)` supersede annotation naming that Requirement. The binding MUST be derived mechanically from the specification capabilities' `**Source:**` fields and from the annotations in the ticket corpus; a registry of bindings MUST NOT be maintained. A machine check MUST decide this and MUST report every site where it does not hold.

#### Scenario: the association key is derived, not registered
- **WHEN** the check computes the binding set over the specification capabilities and the ticket corpus
- **THEN** every ticket named by a backtick-wrapped `wayfinder/tickets/<ID>.md` reverse link in a Requirement's top-level `**Source:**` field MUST appear as a lineage binding, the first such link in that field MUST be that Requirement's primary reverse link, and every `(historical, ...)` annotation naming a Requirement MUST appear as a supersession binding
- **AND** the derivation MUST reuse the tokenizer that already enforces the `**Source:**` field form rules, so that the binding set and the field form cannot disagree
- **AND** a ticket that neither surface binds MUST be reported in the summary as unbound, and MUST NOT be silently skipped

#### Scenario: a ticket value contradicting its bound Requirement is reported
- **WHEN** a bound ticket states, for a quantity in the declared vocabulary, a value that is not equivalent to any value the bound Requirement states for that quantity
- **THEN** the check MUST report the ticket file, the site, the bound Requirement, the quantity, and both values, and MUST exit non-zero when it runs in blocking mode

#### Scenario: the comparison decides by value-set membership
- **WHEN** the check compares a ticket site's value for a quantity against the bound Requirement
- **THEN** the site MUST be reported when its value is not a member of the set of values the Requirement states for that quantity
- **AND** the Rule MUST NOT require the Requirement to state exactly one value for the quantity, because a Requirement that tabulates several widths states several values for the same quantity and a single-value rule would make the comparison vacuous for exactly the quantities most worth comparing

#### Scenario: equivalence is decided at four significant digits
- **WHEN** two numeric values are compared for equivalence
- **THEN** they MUST be treated as equivalent when they are equal as numbers rounded to four significant digits, the narrative-precision convention the closed-form claims in this repository already use
- **AND** a value stated with a different unit, as a range, as an inequality, or as an enumeration MUST NOT be compared as a bare number, and MUST be reported as not comparable

#### Scenario: the compared vocabulary is declared here, not only in code
- **WHEN** the check determines which quantity tokens are eligible for comparison
- **THEN** the eligible tokens MUST be exactly `β_0`, `β_min`, `β_max`, `β^eff`, `γ_init`, `γ'`, `σ'`, `N_e`, `k`, `L`, `V`, `H`, `H_kv`, `d_k`, `d_c`, `d_model`, `d_ffn`, `θ_Voronoi`, `θ_{1/e}`, `versine`, `D_chord`, `MCI`, `CG`, `SP`, `n_i`, `p_i`, `w_i`
- **AND** extending that set MUST be a change to this Requirement, not to the implementation alone, so that the check's criterion stays predictable and its growth stays visible

#### Scenario: an annotated site is exempt and a misdirected annotation is reported
- **WHEN** a ticket site is covered by a `(historical, ...)` supersede annotation
- **THEN** the check MUST NOT report the site as a drift violation, and if the annotation names a Requirement that does not contradict that site, the check MUST report a stale annotation and exit non-zero

#### Scenario: the exemption follows the site, not the line
- **WHEN** a ticket site's covering annotation sits in the same block as the site rather than on the site's own line
- **THEN** the check MUST treat the site as exempt, because the annotation form in use places the annotation on the following line as well as inline
- **AND** a site covered by an explicit historical marker, or lying inside a block that quotes the specification verbatim, MUST NOT be reported either
- **AND** no exemption may be granted by a file-level registry: the exemption surface MUST remain visible in the artifacts themselves

#### Scenario: a drift violation is closed by an annotation, not by a silent edit
- **WHEN** a drift violation is closed
- **THEN** the ticket MUST receive a `(historical, ...)` supersede annotation naming the bound Requirement, in the canonical form fixed by `#req-gov-2`
- **AND** changing the ticket's stated value instead of annotating it is permitted only when the ticket's value, not the specification's, is the erroneous one, because a ticket is advisory and MUST NOT be edited in a way that changes the specification's meaning

#### Scenario: archive copies are out of scope
- **WHEN** ticket text carrying a contradicting value also appears inside `openspec/changes/archive/**`
- **THEN** the archived copy MUST be left byte-identical, and the check MUST NOT report it, because an archived change is the historical record of what a past change did

#### Scenario: the check cannot pass vacuously
- **WHEN** the check is evaluated against a synthetic ticket-and-Requirement pair whose values contradict each other
- **THEN** it MUST report that pair and exit non-zero
- **AND** the check's summary MUST disclose the judged population alongside the violation count, so that a zero violation count cannot be read as coverage of the corpus

#### Scenario: the check's publication mode and its corpus reliability are disclosed
- **WHEN** the check runs
- **THEN** its summary MUST state the mode it runs in, so that a zero exit code is never read as "no drift exists" rather than "this mode does not block"
- **AND** the mode MUST be recorded together with the measurement it was decided from, because the mode turns on the true-drift share of the measured candidates and that share is a property of the corpus at one measurement point
- **AND** when the measured candidates are predominantly not drifts, the Requirement's known limitations MUST record that the value comparison is not reliable on that corpus, and the check MUST NOT then be published in blocking mode

**Source:** `CLAUDE.md` §8 (2026-08-21 裁决 — ticket advisory boundary), `CLAUDE.md` §3 (source reverse-link rules), change `2026-10-25-add-ticket-drift-guard` design.md (Decisions D1–D9)

<a id="req-gov-18"></a>

### Requirement: Absolute Tolerance In A Numerical Comparison Must Be Derived And Declared

A numerical comparison supplying an absolute tolerance MUST declare it as a derived bound: derivable from the protected quantity's magnitude with (a) the dtype's machine epsilon, `k·eps·|x|` for an integer `k ≥ 1`; (b) the half-unit of a spec-declared display precision, `½·10^{-m}`; or (c) a derived statistical bound (`5σ`, req-gov-1 obligation 7). An absolute-only comparator is not exempt via req-gov-13, and a tolerance below the dtype's resolution MUST NOT stand as a precision claim.

#### Scenario: Absolute-only comparator with a bound below the dtype resolution
- **WHEN** a test compares a float32 quantity of magnitude 1 against `0` with `pytest.approx(0.0, abs=1e-10)`, a comparator whose relative term defaults to absent and is therefore judged by this Requirement rather than by req-gov-13
- **THEN** the assertion violates this Requirement: `1e-10` is neither a dtype-derived bound (`eps·|x| = 1.1920928955078125e-7`), a display half-unit, nor a derived statistical bound, and it sits `1192.09×` below the float32 resolution at that magnitude (`1.1920928955078125e-7 / 1e-10 = 1192.0928955078125`), so the outcome would be decided by float32 rounding rather than by the claim it guards; the bound MUST be restated as a `k·eps·|x|`-derived bound (integer `k ≥ 1`) in a dtype whose resolution supports it — float64 at `|x| = 1` has `eps = 2.220446049250313e-16` — or as an exact-equality assertion

#### Scenario: Absolute tolerance derived from the dtype's resolution or the display half-unit
- **WHEN** a test supplies an absolute tolerance derived at the dtype's resolution (`k·eps·|x|` for an integer `k ≥ 1`; float64 at `|x| = 1` gives `eps = 2.220446049250313e-16`, so `k = 1` yields that bound) or the half-unit of a declared display precision (`5e-5` at 4 decimals, the half-unit of `round(x, 4) == literal`)
- **THEN** the assertion satisfies this Requirement, and its `f"actual={...}"` failure message is required per obligation 5 of `governance` req-gov-1

**Source:** `CLAUDE.md` §6 (Hard Constraints — 测试须测原理, 阈值须可导出), `CLAUDE.md` §6 第 8 条 (对账方式依数值类型二分), change `2026-12-20-close-absolute-only-tolerance-exemption` design.md (Decision D1 — 关闭 req-gov-13 的 absolute-only 豁免; originating audit finding FIX-020, req-gov-1 枚举代替一般义务的残项)

<a id="req-gov-19"></a>

### Requirement: Source Field Format Invariant for OpenSpec Specs

Every `**Source:**` field in `openspec/specs/**/spec.md` MUST carry a backtick-wrapped primary reverse-link as its first top-level item — `CLAUDE.md` for `governance`, `wayfinder/tickets/<ID>.md` for the other capabilities — with optional secondary `change ... design.md` references only after it. The format and zero-exemption checks below are enforced by `scripts/lint_no_source_field_drift.py`.

#### Scenario: Source-field format contract and structural checks
- **WHEN** a `**Source:**` field in `openspec/specs/**/spec.md` is written or audited
- **THEN** the following normative format contract and structural checks MUST hold:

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

**Source:** `CLAUDE.md` §3 (Source 反链 lint rules — backtick wrapper and primary-first ordering); `CLAUDE.md` §6 第 8 条 (hard-constraint clause); change `fix-spec-citations-wording-and-hygiene` design.md (Decision 5 — migrate the Source-field format invariant to governance)
