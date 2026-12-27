# Tasks

## 1. Source docstrings and spec contract

- [x] 1.1 Update `src/decompmoe/schedule.py` docstrings only: remove the decoupled-weight-decay rationale from `gamma_reset_for_phase2` (retain the saturation-math explanation), update `gamma_reset_for_phase4` to document that it remains the strict-domain scalar raw primitive, and note the caller-side finite-check / `[1 + ε, 32 − ε]` clamp / per-expert transition and the `γ_p3_init = ln(3.9/28.0)` Phase-3 entry reset constant; verify `uv run pytest tests/test_schedule.py::test_gamma_reset_for_phase4_domain_guard tests/test_schedule.py::test_gamma_reset_for_phase4_in_domain_closed_form` passes.
- [x] 1.2 Confirm no public API change: `schedule.__all__` and `decompmoe.__all__` still contain the existing names and no new symbol; verify `uv run pytest tests/test_a3_contract_alignment.py -k "public_surface or all"` passes.

## 2. Phase 3 entry reset and gradient tests

- [x] 2.1 Add numeric closed-form tests in `tests/test_schedule.py` for `γ_p3_init = ln(3.9/28.0) ≈ −1.9712279570396032`, `β^param(γ_p3_init) = 4.0` in float64, the local derivative `(3.9·28.0)/31.9 = 3.42319749216301...`, and the right-open boundary values `phase_beta_max(2, 25_999) = 3.99985` / `phase_beta_max(3, 26_000) = 4.0` with step `1.5e-4`; verify the targeted `uv run pytest tests/test_schedule.py -k "<new test names>"` run passes.
- [x] 2.2 Update `tests/test_schedule.py` saturation tests that currently assume Phase 3 starts at `γ = 0.0`: scope the raw-`γ=0` bit-exact saturation sweep to Phase 2, retain/check Phase-3 cap monotonicity where useful, and assert that a normal slot at the Phase-3 entry reset has nonzero gradient at `step = 26_000` while a Phase-2 saturated slot still has zero gradient; verify `uv run pytest tests/test_schedule.py` passes.
- [x] 2.3 Update `tests/test_expert_lifecycle_and_precision_contract.py` (`test_phase2_gamma_freeze_and_per_expert_shape`) so its `g_sat` zero-gradient assertion is evaluated under Phase 2 saturation (or explicitly at a Phase-3 saturated point), and add/retain assertions that the Phase-3 entry reset point has the expected nonzero derivative; verify `uv run pytest tests/test_expert_lifecycle_and_precision_contract.py` passes.
- [x] 2.4 Audit `tests/test_spec_math_corrections.py`, `tests/test_spec_numeric_frame_fixes.py`, `tests/test_phase_lifecycle_and_param_groups_contract.py`, and `tests/test_spec_numeric_text_guards.py` for stale “whole Phase 2 ∪ 3 saturation” or `phase_step_frozen_names(3)` assumptions; update only assertions whose premise changed by the Phase-3 entry reset, then verify the affected files with `uv run pytest <files>`.

## 3. Phase 4 per-expert transition tests

- [x] 3.1 Add tests in `tests/test_schedule.py` for the caller-side per-expert transition: a `(N_e,)` vector containing `β_p3 = 1.0`, multiple interior values, and `16.0`; verify finite values are clamped to `[1 + ε, 32 − ε]` (`ε = 1e-6`), `β_p3 = 16.0` still yields `ln(15/16)`, `β_p3 = 1.0` yields finite `γ'` and Phase-4 `β^eff = 1 + ε`, and `NaN` / `±inf` raise `ValueError`; run `uv run pytest tests/test_schedule.py -k "<new test names>"`.
- [x] 3.2 Keep the existing scalar `gamma_reset_for_phase4` tests intact (including domain guard and closed-form in-domain points); verify `uv run pytest tests/test_schedule.py::test_gamma_reset_for_phase4_boundary_continuity tests/test_schedule.py::test_gamma_reset_for_phase4_domain_guard tests/test_schedule.py::test_gamma_reset_for_phase4_in_domain_closed_form` passes.

## 4. Integration verification

- [x] 4.1 Run `uv run pytest` and confirm the full test suite is green with the updated Phase-3/Phase-4 contracts.
- [x] 4.2 Verify the delta spec requirements contain full modified requirement blocks (no partial scenarios) and keep the scalar `gamma_reset_for_phase4` domain guard / no-new-public-symbol statements consistent with the code and tests; verify `openspec validate fix-phase3-beta-learning-and-phase4-reset` exits 0.

## Workflow follow-up

- Archive the change through the project's OpenSpec workflow after review; run `uv run python scripts/run_gates.py --change fix-phase3-beta-learning-and-phase4-reset` and `uv run python scripts/run_gates.py anchor-ledger --verify` as required by the repository gate process.
- Rebase Change 2 and Change 3 deltas onto the archived result because they also touch `wayfinder #req-14`.
