# Design

## Context

See `proposal.md` — Why. `src/decompmoe/loss.py::_lambda_at` currently returns `0.0` in Phases 1–2, a cosine ramp over `[bounds[2], bounds[3])` in Phase 3, and a constant `LAMBDA_MAX = 0.001` in Phase 4. `compute_L_sep` depends only on `c_centroids`, while `wayfinder` `#req-6` / `#req-27` keep `c_i.requires_grad = False` through Phase 3 and set `c_i.requires_grad = True` only in Phase 4 as the driver-channel gradient source. The Phase-3 ramp is therefore attached to a term with no trainable-parameter gradient path, and Phase 4 begins with an effective `0 → 0.001` step.

The current live `wayfinder` `#req-12` and `#req-14` still state the Phase-3 cosine ramp and `λ = 0.001` fixed in Phase 4; skeleton `#req-11` (`Loss Composition With Staged Lambda`) states the same schedule with hard-coded `26_000 / 30_000`. The repository is formalize-only: no training loop or optimizer container exists in `src/` (`CLAUDE.md` §7).

## Goals / Non-Goals

**Goals:**
- Make `λ(t) ≡ 0` through Phase 3 (`phase ∈ {0,1,2,3}`), with no dead `L_sep` weight.
- Place the cosine ramp at the front of Phase 4, where `c_i.requires_grad = True`, with a fixed `r_ramp = 0.20` fraction of Phase-4 duration and time rescaling through `phase_boundaries(total_steps)`.
- Keep the existing public call surface unchanged (`L_total(...)`, `_lambda_at(phase, step, total_steps=100_000)`, no new public symbol); keep `LAMBDA_MAX = 0.001`.
- Update the spec delta and tests to pin exact Phase-4 endpoints, midpoint, `total_steps` rescaling, and the Phase-4 `L_sep` gradient path.

**Non-Goals:**
- Do not change `CentroidDriver` EMA/SGD rules or `c_i.requires_grad` lifecycle themselves (already specified by `wayfinder` `#req-6`, `#req-14`, `#req-27`).
- Do not implement a training loop or add a runtime caller in `src/`.
- Do not change `L_sep`'s closed form, `α = 0.01`, `L_lb`, accumulation, or multi-layer aggregation.
- Do not edit `wayfinder` `#req-27` or skeleton `#req-10` / `#req-13` for this change: `#req-27` has no λ(t) clause; skeleton `#req-10` is the SwiGLU expert contract and `#req-13` is the phase state machine; the λ schedule contract lives in skeleton `#req-11`.
- Do not touch the other planned freeze-matrix or citation-hygiene changes.

## Decisions

### Decision 1 — Phase-4 ramp formula and `r_ramp = 0.20`

For `phase in {0, 1, 2, 3}`: `λ(t) = 0.0`.

For `phase == 4`:

- `bounds = schedule.phase_boundaries(total_steps)`
- `t_start = bounds[3]`, `t_end = bounds[4]`, `T_P4 = t_end - t_start`
- `u = Clamp((step - t_start) / (r_ramp * T_P4), 0.0, 1.0)`
- `λ(step) = 0.5 * (1.0 - math.cos(math.pi * u)) * LAMBDA_MAX`, with `r_ramp = 0.20`, `LAMBDA_MAX = 0.001`

Default `total_steps = 100_000`: `bounds = (1_000, 6_000, 26_000, 56_000, 100_000)`, `t_start = 56_000`, `T_P4 = 44_000`, `r_ramp * T_P4 = 8_800`, ramp end `64_800`, midpoint `60_400` (`λ = 5e-4`), and `λ = 0.001` for `step ≥ 64_800` through `step = 100_000`.

Rescaling example `total_steps = 50_000`: `bounds = (500, 3_000, 13_000, 28_000, 50_000)`, `t_start = 28_000`, `T_P4 = 22_000`, `r_ramp * T_P4 = 4_400`, ramp end `32_400`, midpoint `30_200` (`λ = 5e-4`).

`r_ramp` is a fixed algorithm constant owned by `loss.py` (a private module-level `Final[float] = 0.20` is sufficient; it is not added to `__all__`). `_lambda_at` keeps its existing signature `(phase: int, step: int, total_steps: int = _DEFAULT_TOTAL) -> float`; `L_total` keeps its existing signature and default `total_steps = 100_000`.

**Alternatives considered:**
- Keep the Phase-3 ramp and add a tangential repulsion term to the EMA step (option 2B) — rejected because it breaks the driver-channel “pure data-statistics EMA” vs gradient-channel “projected SGD” separation and introduces an unpinned repulsion step size.
- Hard-code the 100K ramp window — rejected because every other phase consumer rescales via `phase_boundaries(total_steps)`; tests must pin the 50K rescale as well.
- Expose `r_ramp` as a public configuration field — rejected for this change because no configuration surface exists for loss hyperparameters and it would alter the public symbol/config contract; the spec pins `r_ramp = 0.20` and the primitive uses the private constant.

### Decision 2 — Phase-4 gradient path and test witness

The `L_sep` term has a live gradient only in Phase 4, where the canonical contract sets `c_i.requires_grad = True` (see `wayfinder` `#req-6`, `#req-14` Scenario “Phase 4 `c_i` is updated only by the centroid driver”, and `#req-27`). `_lambda_at` returns `0.0` in Phase 3, so `L_sep = 0` and its contribution to `L_total` is identically zero there; no change to `c_i`'s `requires_grad` toggling is needed in this change.

The new test MUST use a **generic non-orthogonal** `c_centroids` leaf with `requires_grad = True` at a positive ramp step (e.g. `step = 60_400`, `λ = 5e-4`) so that `∂L_sep/∂c_centroids` is non-zero, and verify that at `phase = 3`, `step = 41_000`, `λ = 0` and the `L_sep` contribution is zero. It also verifies `L_sep == λ * L_sep_raw` at the midpoint. This witnesses both the new schedule and the useful gradient path rather than only checking a scalar function.

### Decision 3 — Exact delta targets and requirement scope

The live anchors are:

- `wayfinder` `#req-12` `Loss Composition`: schedule formula + scenario.
- `wayfinder` `#req-14` `Five-Phase Time-Driven Schedule`: Phase 3 λ→0, Phase 4 λ ramp, and a Phase-4 ramp-start scenario.
- `decompmoe-skeleton` `#req-11` `Loss Composition With Staged Lambda`: constants, closed-form ramp, and scenarios.

The earlier plan's skeleton target names `#req-10` / `#req-13` are not λ clauses: `#req-10` is `Standard SwiGLU Expert With No Shared Branch`; `#req-13` is `Five-Phase Schedule State Machine`, and its anchor is followed by no λ formula. The `#req-11` block is the actual staged-λ requirement and contains the existing `26_000 / 30_000` text that must be replaced. `wayfinder` `#req-27` contains no λ clause; it already states the Phase-4 `c_i.requires_grad = True` / gradient-source semantics and is not modified here.

The `wayfinder`/`decompmoe-skeleton` delta files copy the entire modified requirement blocks (including unchanged scenarios), per the OpenSpec MODIFIED requirement workflow. Source lines of the modified `wayfinder` Requirements append `change relocate-lsep-ramp-to-phase4 design.md (Decisions 1, 2)` after the existing ticket/source backlinks; skeleton `#req-11` has no `**Source:**` field and remains covered by `SOURCE_EXEMPTIONS` (`scripts/lint_no_source_field_drift.py`), so its delta leaves Source unchanged (do not add a Source field there without removing the exemption).

### Decision 4 — Implementation shape (planning only; no code is changed by this proposal)

When `/opsx:apply` is run later:

- `src/decompmoe/loss.py`:
  - update module docstring `λ(t)` line (currently `phase 1–2 = 0, phase 3 = cosine ramp ..., phase 4 = 0.001`);
  - replace the `phase in (1, 2)` / `phase == 3` / `phase == 4` branches in `_lambda_at` with the Decision 1 formula; keep phase 0/other fallback behavior returning `0.0`;
  - keep `__all__` unchanged (no new public symbol).
- `tests/test_loss.py`: replace Phase-3 ramp tests with Phase-4 ramp tests and Phase 0–3 zero tests; update `test_sep_raw_wired_into_l_total` at `step = 56_000` (λ=0) and add a positive-λ step assertion; add the gradient-path test.
- `tests/test_a3_contract_alignment.py`: update the two lambda tests and keep the signature/default test (signature unchanged).
- `tests/test_spec_numeric_frame_fixes.py`: update the λ closed-form test from Phase 3 `(step − 26_000)/30_000` to the Phase-4 `u` formula at `60_400` midpoint.
- Check `tests/test_skeleton_verbatim_claims.py` req-11 delta/live alignment as part of archive, and any spec-text guards that quote the old Phase-3 lambda formula.

## Risks / Trade-offs

- **Training behavior change at Phase 4 start** → previously `λ(56_000) = 0.001`; now `λ(56_000) = 0` with ramp to `64_800`. This is intended, but downstream training experiments must use the new schedule; no persisted state exists in this formalize-only repo, so rollback is a pure spec/code revert.
- **Round/boundary edge** → `phase_boundaries(total_steps)` uses `round()`; tests pin default 100K and 50K boundaries, and `u` is clamped to `[0,1]`. Avoid comparing floating cosine values with bare `==`; use `pytest.approx` for `5e-4` and exact `0.0` only where cosine phase is exact (`u=0`, `u=1`), following governance `req-gov-1`.
- **Non-orthogonal test witness** → if the gradient test accidentally uses an orthogonal basis, `L_sep` is zero at its stationary/zero point and can look like missing wiring; use a deterministic seed and assert the witness configuration has non-zero `L_sep_raw` / gradient, following the existing `test_sep_raw_wired_into_l_total` style.
- **Spec delta drift** → the `#req-11` delta block must match the live skeleton block after archive; changing only one copy would trip `tests/test_skeleton_verbatim_claims.py`. Preserve the full block and run the normal gate/archive flow.
- **Overlap with Change 3** → both changes touch `wayfinder` `#req-14`; apply this change after Change 1 and rebase Change 3 on top; do not parallel-archive.

## Migration Plan

This proposal changes only planning artifacts. On later apply/archive:

1. Apply the `wayfinder` and `decompmoe-skeleton` deltas through OpenSpec archive.
2. Update `src/decompmoe/loss.py` docstring and `_lambda_at` per Decision 4.
3. Update the listed tests and add the Phase-4 ramp/gradient guards.
4. Run `uv run pytest` and `uv run python scripts/run_gates.py --change relocate-lsep-ramp-to-phase4`; record the anchor ledger as required for archive.
5. Rollback: revert the delta/live spec, `loss.py`, and tests to the prior `λ(t)` schedule; no data migration is required.
