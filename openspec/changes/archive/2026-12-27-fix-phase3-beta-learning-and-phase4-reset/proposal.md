# Proposal

## Why

Phase 3 currently inherits the Phase-2 `γ = 0` saturation state, so `β^param = 16.05` remains pinned above every `phase_beta_max(3, t)` value and `∂β^eff/∂γ ≡ 0` for normal experts throughout Phase 3. This defeats the intended 30%-of-training phase for task-driven per-expert temperature differentiation. In addition, the Phase-4 reset is specified as a single `β_p3` scalar broadcast to every expert, which jumps Phase-2 resurrected experts from `τ ≤ 3.4` to `16.0`; and several spec/docstring sentences still claim weight decay acts on `gamma`, contradicting the `weight_decay = 0.0` exemption (`wayfinder` `#req-14`, `#req-24`, `#req-27`).

## What Changes

- **Phase 3 entry reset**: at the Phase 2 → 3 boundary, reset every expert slot with `β^param(γ_i) > 4.0` to `γ_p3_init = logit((4.0 − 0.1) / 31.9) = ln(3.9 / 28.0) ≈ −1.971228`, placing `β^param` at `4.0` (Phase-3 start cap). Slots already at or below `4.0` (including Phase-2 resurrected slots in `[1.0, 3.4]`) keep their current `γ_i`. Phase 2's `γ = 0` reset and `1.0 → 4.0` hard ramp remain unchanged. This implements the Phase-3 entry reset specified by `wayfinder` `#req-7` and `#req-14`.
- **Phase 3 γ learning**: normal and resurrected slots lie on the closed active face `1.0 ≤ β^param(γ_i) ≤ phase_beta_max(3, t)` at Phase 3 entry (normal slots sit on the start cap `4.0`; resurrected slots sit in `[1.0, 3.4]`), so they receive real per-expert `∂β^eff/∂γ = 31.9·σ'(γ) > 0` gradients; at equality with the cap the nonzero gradient relies on PyTorch's clamp boundary subgradient convention. The upper clamp remains a hard envelope and saturates a slot's gradient to zero only when `β^param(γ_i)` lies strictly above `phase_beta_max(3, t)`. The Phase-2 → Phase-3 step has the existing `1.5e-4` boundary step (`3.99985 → 4.0`) from right-open phase windows; this is not claimed as stepwise continuity across the boundary.
- **Phase 3 → 4 per-expert reset**: define a per-expert vector reset using each slot's Phase-3 exit `β^eff`. The transition caller first rejects non-finite inputs (`NaN`, `±inf`) with `ValueError`, clamps each finite component to the safe open interval `[1 + ε, 32 − ε]` with `ε = 1e-6`, and then applies the closed-form inverse `γ'_i = ln((β̃_{p3,i} − 1) / (32 − β̃_{p3,i}))`. This removes the `τ ≤ 3.4 → 16.0` jump and the `β_p3 = 1.0` domain error while preserving the existing scalar `gamma_reset_for_phase4(beta_p3: float) -> float` raw primitive and its strict `(1, 32)` domain guard (`wayfinder` `#req-7` Invariant 3 / `#req-24`). No new public package symbol is added.
- **Weight-decay inconsistency cleanup**: remove stale `weight_decay`-drives-`gamma` claims from `wayfinder` `#req-14`, `#req-24`, `#req-27`, and `src/decompmoe/schedule.py` docstrings, aligning them with the `gamma` no-decay parameter group. Legitimate empty-expert dispatch weight-decay reasoning is kept.
- **Spec and tests**: update `wayfinder` `#req-7`, `#req-14`, `#req-24`, `#req-27`; `decompmoe-skeleton` `#req-13`, `#req-20`; `src/decompmoe/schedule.py` docstrings; and the saturation/reset tests in `tests/test_schedule.py` and `tests/test_expert_lifecycle_and_precision_contract.py` (including the Phase-3 saturation premise).

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `wayfinder`: Phase 3 entry non-saturated `γ` reset and gradient behavior; Phase 3 → 4 per-expert vector reset with finite validation and open-interval clamp; `weight_decay` wording cleanup (`wayfinder` `#req-14`).
- `decompmoe-skeleton`: Phase-3 schedule state-machine semantics for `gamma`; `beta` operational-domain/reset helper contract including scalar primitive compatibility and the caller-side vector transition; Phase-3 saturation/gradient test expectations.

## Impact

- **Specs**: `openspec/specs/wayfinder/spec.md` (`#req-7`, `#req-14`, `#req-24`, `#req-27`), `openspec/specs/decompmoe-skeleton/spec.md` (`#req-13`, `#req-20`).
- **Code**: `src/decompmoe/schedule.py` docstrings (stale weight-decay rationale and boundary notes); no training loop exists in `src/` (`formalize-only`, `CLAUDE.md` §7), so the Phase-3 entry reset and caller-side Phase-4 vector transition bind the downstream training loop.
- **Tests**: `tests/test_schedule.py`, `tests/test_expert_lifecycle_and_precision_contract.py`; related spec-number/text guards in `tests/test_spec_math_corrections.py`, `tests/test_spec_numeric_frame_fixes.py`, and `tests/test_spec_numeric_text_guards.py` must be checked for Phase-3 saturation assumptions.
- **Compatibility**: existing scalar `gamma_reset_for_phase4` behavior and domain guard are preserved; no public symbol is added or removed.
