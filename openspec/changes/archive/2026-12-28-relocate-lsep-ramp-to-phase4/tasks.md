# Tasks

## 1. Loss schedule implementation

- [x] 1.1 Update `src/decompmoe/loss.py`: change the module docstring `λ(t)` line to Phases 0–3 = 0; Phase-4 cosine ramp; Phase-4 fixed, add a private `Final[float]` `r_ramp = 0.20` constant (not added to `__all__`), and replace `_lambda_at`'s existing phase-specific branches with the Phase-4 ramp: `u = Clamp((step - bounds[3]) / (r_ramp * (bounds[4] - bounds[3])), 0, 1)`, `λ = 0.5 * (1 - cos(pi * u)) * LAMBDA_MAX` for `phase == 4`; keep `_lambda_at(phase, step, total_steps=_DEFAULT_TOTAL)` and `L_total(...)` signatures unchanged, and keep phase 0/other fallback at `0.0`; verify with `uv run python -c "from decompmoe.loss import _lambda_at; assert _lambda_at(4, 56_000)==0.0; assert abs(_lambda_at(4, 60_400)-5e-4)<1e-12; assert abs(_lambda_at(4, 64_800)-1e-3)<1e-12; assert _lambda_at(3, 41_000)==0.0"`.
- [x] 1.2 Update and add numeric closed-form tests in `tests/test_loss.py`: replace the Phase-3 cosine ramp test with the Phase-4 ramp endpoints (`56_000 → 0.0`, `60_400 → 5e-4`, `64_800 → 0.001`), verify Phases 0–3 are zero (including `phase=3, step=41_000`), verify `total_steps=50_000` rescaling (`28_000 → 0`, `30_200 → 5e-4`, `32_400 → 0.001`), verify the fixed `0.001` tail through `step=100_000`, update `test_sep_raw_wired_into_l_total` to use a positive-λ Phase-4 step (e.g. `60_400`), and add the Phase-4 `L_sep` gradient test with a generic non-orthogonal `requires_grad=True` centroid leaf; verify `uv run pytest tests/test_loss.py` passes.
- [x] 1.3 Update the remaining λ-schedule tests: `tests/test_a3_contract_alignment.py` (`test_lambda_at_100k_schedule_is_unchanged`, `test_lambda_at_rescales_with_total_steps`) to the Phase-4 schedule while keeping `test_lambda_at_signature_accepts_total_steps` green, and `tests/test_spec_numeric_frame_fixes.py::test_lambda_closed_form_matches_implementation` to the Phase-4 `u` formula at the 100K endpoints/midpoint; verify `uv run pytest tests/test_a3_contract_alignment.py tests/test_spec_numeric_frame_fixes.py` passes.
- [x] 1.4 Confirm no public API/export change: `loss.__all__` and `decompmoe.__all__` remain unchanged and `_LAMBDA_RAMP_FRACTION`/`_lambda_at` are not exported; verify `uv run pytest tests/test_a3_contract_alignment.py -k "all_is_deduplicated or all_entries_resolve or star_import"` passes.

## 2. Spec delta and consistency

- [x] 2.1 Confirm the `wayfinder` delta (`#req-12`, `#req-14`) and `decompmoe-skeleton` delta (`#req-11`) each contain the full modified requirement blocks with all existing scenarios preserved, the Phase-4 formula/endpoints and `r_ramp = 0.20`, and the Phase-4 `L_sep` gradient scenario; verify `openspec validate relocate-lsep-ramp-to-phase4` exits 0.
- [x] 2.2 Verify no stale Phase-3 ramp statement remains in the edited requirement text (delta blocks or, after archive, live specs): grep for the old `(step − 26_000) / 30_000` and `λ(t) cosine-ramping 0 → 0.001` forms in the modified blocks; confirm only Phase-4 wording remains. (Run against the delta before archive and live after archive.)

## 3. Integration verification

- [x] 3.1 Run `uv run pytest` and confirm the full test suite is green with the relocated λ schedule and updated numeric guards.
- [x] 3.2 If any pre-existing test or docstring still asserts `λ(56_000) = 0.001` or the Phase-3 cosine ramp (outside the files above), update it to the Phase-4 schedule and rerun `uv run pytest`; verify the final full-suite run exits 0.

## Workflow follow-up

- Before archive, write the anchor-ledger baseline: `uv run python scripts/run_gates.py anchor-ledger --write openspec/changes/relocate-lsep-ramp-to-phase4/evidence/anchor-ledger-before.json --change relocate-lsep-ramp-to-phase4`.
- Archive the change through the project OpenSpec workflow after review; run `uv run python scripts/run_gates.py --change relocate-lsep-ramp-to-phase4`.
- After archive, verify the moved ledger file with `uv run python scripts/run_gates.py anchor-ledger --verify <archived-change-dir>/evidence/anchor-ledger-before.json` (the archive directory is the dated `openspec/changes/archive/2026-12-28-relocate-lsep-ramp-to-phase4/` or its actual dated equivalent).
- After archive, perform the independent post-archive numeric self-consistency check and dual-spec cross-check required by `CLAUDE.md` §3: recompute the Phase-4 λ endpoints/midpoint/rescaling from the live formulas, compare live `wayfinder` `#req-12`/`#req-14` with skeleton `#req-11`, and run `uv run pytest`.
- Rebase the planned Change 3 (freeze matrix / scale decoupling) onto the archived result because it also edits `wayfinder #req-14`.
- After archive, confirm the live `wayfinder` `#req-12` / `#req-14` and skeleton `#req-11` blocks match the delta and rerun the gate.
- After archive, verify `tests/test_skeleton_verbatim_claims.py` req-11 delta/live alignment (the live skeleton `#req-11` block must equal the newest delta block) by running `uv run pytest tests/test_skeleton_verbatim_claims.py`.
