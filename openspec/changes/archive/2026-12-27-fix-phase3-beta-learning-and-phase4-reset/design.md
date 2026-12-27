# Design

## Context

See `proposal.md` — Why. The current live specs and implementation fix `gamma_reset_for_phase2() = 0.0`, whose `β^param(0) = 16.05` sits above the entire Phase-3 cap ramp `4.0 → 16.0`; `wayfinder #req-14` and `#req-24` therefore describe Phase 3 as clamped/saturated. `schedule.phase_step_frozen_names(3)` already returns `{"c_i"}`, so `gamma` is nominally unfrozen in Phase 3, but the clamp makes its gradient zero for normal slots. The Phase-4 helper `schedule.gamma_reset_for_phase4(beta_p3: float = 16.0) -> float` is a public scalar primitive with strict domain `(1, 32)` and is exercised by several tests and package exports; the Phase-4 reset currently broadcasts one scalar `β_p3` to all experts, which would jump resurrected slots from `τ ≤ 3.4` to `16.0`.

No training loop, optimizer container, or parameter-registration consumer exists in `src/` (`formalize-only`, `CLAUDE.md` §7); this change binds the downstream training loop and keeps the Python skeleton contract exact.

## Goals / Non-Goals

**Goals:**
- Make Phase 3 `gamma` learning real for normal slots by resetting them to the non-saturated lower boundary at the Phase-2 → 3 transition, while preserving Phase-2 resurrected slots (`wayfinder` `#req-14`).
- Replace the Phase-3 → 4 global scalar broadcast with an explicit per-expert transition contract that handles `β_p3 = 1.0` without a domain error and removes the resurrected-slot jump (`wayfinder` `#req-14`, `#req-24`).
- Remove stale weight-decay statements about `gamma` and align all affected spec/test text with the `gamma` no-decay exemption.
- Preserve the existing public scalar primitive and public package surface.

**Non-Goals:**
- Do not change the Phase-2 entry reset (`gamma = 0.0`) or the `1.0 → 4.0` Phase-2 hard ramp.
- Do not relocate `λ(t)` or `L_sep` (Change 2), add the full freeze matrix (Change 3), or fix citations/wording hygiene outside the touched clauses (Change 4).
- Do not add a new public package helper or change the `req-1` public surface count (77 names / 80 total).
- Do not implement a training loop or optimizer producer in `src/`.
- Do not pin a numeric `weight_decay` coefficient for decay-group parameters.

## Decisions

### Decision 1 — Phase 3 entry reset threshold and value

At the Phase 2 → 3 boundary, reset every expert slot with `β^param(γ_i) > 4.0` (`wayfinder` `#req-7` Invariant 3 and `#req-14`) to:

`γ_p3_init = logit((4.0 − 0.1) / 31.9) = ln(3.9 / 28.0) ≈ −1.9712279570396032`

This gives `β^param(γ_p3_init) = 4.0` and local derivative `31.9·σ'(γ_p3_init) = (3.9·28.0)/31.9 = 3.42319749216301... > 0`. Slots with `β^param(γ_i) ≤ 4.0` retain their current `γ_i`; this covers Phase-2 resurrected slots whose hard-written `τ = max(1.0, 0.85·β^eff_{j*})` lies in `[1.0, 3.4]`.

The phase windows are right-open: `phase_beta_max(2, 25_999) = 3.99985` and `phase_beta_max(3, 26_000) = 4.0`, so normal slots have a `1.5e-4` boundary step at the transition. The spec and tests MUST call this a boundary step from the right-open convention, NOT “strictly continuous across Phase 2 → 3” (`wayfinder` `#req-14`).

**Alternatives considered:**
- Reset all slots to `γ_p3_init` — rejected because it would overwrite Phase-2 resurrected slots, destroying the resurrection's `τ ≤ 3.4` interior state.
- Keep `γ = 0` saturation in Phase 3 — rejected because it keeps `∂β^eff/∂γ ≡ 0` for normal slots and leaves Phase 3's γ-learning nominal only.
- Reset to a value slightly below `4.0` — rejected: `β^param = 4.0` is the exact Phase-3 start cap; the clamp gradient at equality is nonzero in the tested float32/float64 frames, and the local derivative is positive. In float32, `β^param(γ_p3_init)` is `3.9999997616...` (below the float32 cap), so tests must not assert bit-exact `4.0` in float32.

### Decision 2 — Phase 3 gradient semantics and helper scope

`phase_step_frozen_names(3)` remains exactly `{"c_i"}`; this change does not alter the routing-chain freeze helper or its exact-set tests. The Phase-3 upper clamp remains a hard envelope: a slot has `∂β^eff/∂γ = 31.9·σ'(γ) > 0` on the closed active face `1.0 ≤ β^param(γ) ≤ phase_beta_max(3, t)` (at equality with the cap this relies on PyTorch's clamp boundary subgradient convention; at the Phase-3 entry step the normal-slot reset value sits exactly on that cap); if training pushes a slot's `β^param` strictly above the cap, the clamp saturates it and the gradient becomes zero again. The spec MUST NOT claim that every slot has a nonzero gradient for all of Phase 3.

`Req 24`'s saturation derivation for the raw `γ = 0` value remains a parameterization-space fact where retained, but the Phase-3 normal slots no longer start from `γ = 0`; the Phase-2 saturation scenario is narrowed to `phase = 2`. The Phase-2 resurrected-slot gradient scenario is extended to include normal-slot Phase-3 entry reset.

**Alternatives considered:**
- Change `phase_step_frozen_names(3)` to include/exclude `gamma` — rejected: it already excludes `gamma`; changing it would break exact-set contracts and is unnecessary.
- Remove the upper clamp in Phase 3 — rejected: the cap is the specified `4.0 → 16.0` envelope and β-saturation guard defense; keeping the clamp preserves the safety contract.

### Decision 3 — Preserve scalar Phase-4 primitive; define caller-side per-expert transition

Keep `schedule.gamma_reset_for_phase4(beta_p3: float = 16.0) -> float` unchanged as the **raw scalar inverse primitive**, including strict domain `1 < beta_p3 < 32` and `ValueError` for out-of-domain input (`NaN` and `±inf` included). Keep it in `schedule.__all__` and `decompmoe.__all__`; do not add a public symbol, avoiding a change to the `req-1` 77-name / 80-total public surface and preserving all existing callers/tests.

Define the Phase-3 → 4 transition as **caller-side composition** (`wayfinder` `#req-7` Invariant 3 / `#req-24`) over the per-expert Phase-3 exit operational value `β_{p3,i}`:

1. Reject non-finite `β_{p3,i}` (`NaN`, `±inf`) with `ValueError` whose message names `gamma_reset_for_phase4` (or the transition helper/caller contract); never silently clamp NaN/inf.
2. Clamp each finite component to `[1 + ε, 32 − ε]`, with `ε = 1e-6`.
3. Apply `γ'_i = gamma_reset_for_phase4(β̃_{p3,i}) = ln((β̃_{p3,i} − 1)/(32 − β̃_{p3,i}))` elementwise, producing the `(N_e,)` vector.

For `β_{p3,i} = 16.0`, this reduces exactly to the existing `ln(15/16)` worked value. For `β_{p3,i} = 1.0`, `β̃ = 1.000001` and Phase-4 `β^eff = 1 + ε = 1.000001` (continuity up to the ε floor), avoiding the scalar primitive's `ValueError`. The existing scalar helper remains directly callable for in-domain scalars; downstream callers that have vectors perform steps 1–3 before/around the scalar call.

**Alternatives considered:**
- Change `gamma_reset_for_phase4` signature to accept `Tensor` and clamp vectors internally — rejected as the primary design because it makes behavior depend on argument type (scalar `1.0` raises while tensor `1.0` clamps) and forces a public signature/contract migration across 10 call sites.
- Add a new public `gamma_reset_for_phase4_vector` helper — rejected for this change because it would change the `req-1` public surface counts and require a `req-1` delta outside Change 1's scope; the transition can be added later as an explicit public API change if a real runtime caller needs it.

### Decision 4 — Weight-decay cleanup

Remove only stale `gamma`-weight-decay claims:
- `wayfinder #req-14`: delete the parenthetical claiming weight decay can push `β^param` back to the saturated region.
- `wayfinder #req-24`: replace “depends on `lr` and the weight-decay coefficient” with “depends on the learning rate and other unpinned optimizer settings”; the `gamma` no-decay group makes the old coupling false.
- `wayfinder #req-27`: state that the numeric `weight_decay` coefficient for decay-group parameters is unpinned, while `gamma` is in the no-decay group (`weight_decay = 0.0`) and its dynamics do not depend on that coefficient.
- `src/decompmoe/schedule.py`: remove the old “fixed point of decoupled weight decay / no extra momentum reset” rationale from `gamma_reset_for_phase2`'s docstring, while retaining the mathematically relevant saturation explanation.

Do **not** remove legitimate weight-decay text about empty-expert dispatch in `wayfinder #req-9` (`grad is None` vs all-zero gradient).

### Decision 5 — Spec and test update order

Apply in this order during implementation:
1. Update the live `wayfinder` and `decompmoe-skeleton` requirements via this change's delta (the delta must be archived through the normal OpenSpec flow).
2. Update `src/decompmoe/schedule.py` docstrings (no behavioral change to `gamma_reset_for_phase2`, `gamma_reset_for_phase4`, `beta_effective`, or `phase_step_frozen_names`).
3. Update `tests/test_schedule.py` saturation/reset tests and `tests/test_expert_lifecycle_and_precision_contract.py`; check `tests/test_spec_math_corrections.py`, `tests/test_spec_numeric_frame_fixes.py`, and `tests/test_spec_numeric_text_guards.py` for Phase-3 saturation premises.
4. Add/adjust numeric closed-form tests for `γ_p3_init`, its derivative `3.42319749216301...`, the `1.5e-4` boundary step, and the per-expert Phase-4 clamp/NaN/domain behavior. Use float64 for exact boundary equalities and approximate/tolerance assertions where float32 representation is involved.
5. Run `uv run python scripts/run_gates.py --change fix-phase3-beta-learning-and-phase4-reset` after the change is archived/validated as required by the project workflow.

## Risks / Trade-offs

- **Boundary wording risk**: “strictly continuous” could reappear in tests or prose → guard with a numeric test asserting `phase_beta_max(2, 25_999) = 3.99985`, `phase_beta_max(3, 26_000) = 4.0`, and `1.5e-4` step; use “boundary step” wording.
- **Float32 boundary risk**: `γ_p3_init` in float32 yields `β^param ≈ 3.99999976`, not bit-exact `4.0` → spec/tests distinguish float64 exact derivation from float32 operational frame; do not assert bit-exact 4.0 in float32.
- **Stale saturation tests**: several existing tests sweep Phase 2 ∪ Phase 3 or assert `g.grad == 0` at `(3, 26_000)` → update them to Phase 2 only / expected nonzero for reset normal slots; keep a test that saturation returns if `β^param` reaches the Phase-3 cap.
- **Public-contract risk**: changing `gamma_reset_for_phase4` to a required vector signature would break existing callers/tests and the `req-1` symbol count → preserve scalar primitive; document caller-side vector transition; no new export.
- **NaN/inf risk**: clamping before finite validation could silently turn `+inf` into `32 − ε` → require finite validation first and test `NaN`/`±inf` `ValueError`.
- **ε floor risk**: `β_p3,i = 1.0` becomes `1.000001`, not exact `1.0` → state tolerance/ε in spec and test boundary behavior; `β_p3,i = 16.0` remains exact `ln(15/16)`.
- **Scope-overlap risk**: other planned changes also edit `wayfinder #req-14` (`λ(t)` relocation, freeze matrix) → serialize Change 1 before Changes 2–3 and rebase their deltas on this change.

## Migration Plan

No runtime data migration is required; `src/` is formalize-only. Existing callers of `gamma_reset_for_phase4(float)` remain unaffected. Downstream training code (outside this repository) must apply the Phase-3 entry reset and the finite-check/clamp sequence at the Phase-4 transition. Rollback is the reverse spec/code-doc change: restore the old Phase-3 saturation wording and broadcast reset description; no persisted state exists to migrate.
