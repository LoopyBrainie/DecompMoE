# Proposal

## Why

`L_sep` is a function of the centroid matrix `C = [c_1, …, c_{N_e}]` only, while Phases 0–3 keep `c_i.requires_grad = False` (the centroid driver is EMA / K-Means in those phases). The current Phase-3 cosine ramp `0 → 0.001` therefore attaches a non-zero weight to a term that has **no gradient path to any trainable parameter**, and then drops the effective weight from `0` to `0.001` as a step at the Phase-3 → Phase-4 boundary. Relocating the ramp to the start of Phase 4, where `c_i.requires_grad = True` as the driver-channel gradient source, gives the separation term a live gradient path while removing both the dead Phase-3 ramp and the entry step.

## What Changes

- **λ(t) schedule relocation** (`wayfinder` `#req-12`, `#req-14`; `decompmoe-skeleton` `#req-11`):
  - Phases 0–3: `λ(t) ≡ 0`.
  - Phase 4 front segment, parameterized by Phase-4 duration fraction `r_ramp ∈ (0, 1)` (this change pins `r_ramp = 0.20`): cosine ramp `0 → λ_max = 0.001` over `u = Clamp((t − t_P4_start) / (r_ramp · T_P4), 0, 1)`:
    `λ(t) = (λ_max / 2) · (1 − cos(π · u))`, where `t_P4_start`, `T_P4` come from `phase_boundaries(total_steps)`.
  - Phase 4 remainder (`u = 1`): `λ(t) ≡ λ_max = 0.001`.
  - At the default 100 K budget: Phase-4 start `56_000`, ramp end `64_800`, midpoint `60_400` (`λ = 5e-4`), fixed `0.001` thereafter.
- **Phase-4 `L_sep` gradient validity**: define the Phase-4 gradient path explicitly — `c_i.requires_grad = True` makes `∂(λ(t)·L_sep)/∂c_i` non-zero for a generic centroid configuration, and update the spec/tests to assert that path.
- **Non-breaking implementation update**: change `src/decompmoe/loss.py::_lambda_at` and its module docstring; keep the public signature of `_lambda_at` / `L_total` unchanged (`_lambda_at(phase, step, total_steps=100_000)`), and do not add a new public symbol.
- **Tests**: update the Phase-3 ramp tests and Phase-4 fixed-lambda tests, and add closed-form guards for the Phase-4 ramp endpoints, midpoint, `total_steps` rescaling, and the Phase-4 `c_i` gradient path.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `wayfinder`: `Loss Composition` (`#req-12`) and `Five-Phase Time-Driven Schedule` (`#req-14`) — move `λ(t)` ramp from Phase 3 to the front of Phase 4 and pin `r_ramp = 0.20`.
- `decompmoe-skeleton`: `Loss Composition With Staged Lambda` (`#req-11`) — update the `L_total` / λ(t) constants and scenarios to match the relocated Phase-4 ramp.

## Impact

- **Specs**: `openspec/specs/wayfinder/spec.md` (`#req-12`, `#req-14`), `openspec/specs/decompmoe-skeleton/spec.md` (`#req-11`).
- **Code**: `src/decompmoe/loss.py` (`_lambda_at`, module docstring); no public export or signature change.
- **Tests**: `tests/test_loss.py`, `tests/test_a3_contract_alignment.py`, `tests/test_spec_numeric_frame_fixes.py`; dependent text/delta guards as required.
- **Behavioral effect (formalize-only training contract)**: Phase 3 `L_sep` is exactly zero; Phase 4 starts at `λ=0` instead of `0.001` and reaches `0.001` at step `64_800` under the default 100 K budget. No runtime training loop exists in `src/` (`CLAUDE.md` §7); this change binds the downstream training loop and the loss primitive.
- **Out of scope**: `CentroidDriver` EMA rule, `c_i.requires_grad` lifecycle itself (already specified in `wayfinder` `#req-6` / `#req-27`), and other planned changes (`#req-14` freeze-matrix work or citation hygiene).
