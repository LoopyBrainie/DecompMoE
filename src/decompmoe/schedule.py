"""5-phase time-driven schedule + 3-layer hybrid trigger (Req 14, 15).

Phase boundaries (Req 14 / A6b-1) for total_steps = 100_000:
    Phase 0 (SEEDING):       step ∈ [0,     999]
    Phase 1 (router freeze):  step ∈ [1K,   5_999]
    Phase 2 (expert freeze):  step ∈ [6K,  25_999]
    Phase 3 (β ramp 4→16):    step ∈ [26K, 55_999]
    Phase 4 (projected SGD):  step ∈ [56K,100_000]

Schedule-time β parameterization functions (skeleton "Beta Parameterization
Operational Domain"):
    - `gamma_reset_for_phase2()` — γ reset at Phase-2 entry (constant 0.0).
    - Phase-3 entry reset (caller-side, no exported helper) — normal slots with
      `β^param(γ_i) > 4.0` reset to `γ_p3_init = ln(3.9/28.0) ≈ −1.971228`.
    - `gamma_reset_for_phase4(beta_p3)` — raw scalar γ inverse primitive for
      Phase-4 entry; callers reject non-finite `β_{p3,i}` and clamp finite
      per-expert values into `[1 + 1e-6, 32 - 1e-6]` before applying it.
    - `phase_beta_max(phase, step)` — time-varying operational box hi.
    - `beta_effective(γ_p, phase, step)` — clamped operational β^eff.

3-layer hybrid trigger (Req 15 / A6b-2):
    Layer 1: time-driven hard cut at the boundaries.
    Layer 2: state-driven advisory signals (read-only).
    Layer 3: hard cutoff at 100_000 steps.
"""

from __future__ import annotations

import math
from typing import Final

import torch
from torch import Tensor

from decompmoe.beta import BETA_MAX

_DEFAULT_TOTAL: Final[int] = 100_000
_PHASE_RATIOS: Final[tuple[float, ...]] = (0.01, 0.05, 0.20, 0.30, 0.44)


def phase_boundaries(total_steps: int = _DEFAULT_TOTAL) -> tuple[int, ...]:
    """Return phase boundary timestamps for `total_steps`."""
    cumul = 0.0
    out: list[int] = []
    for ratio in _PHASE_RATIOS:
        cumul += ratio
        raw = cumul * total_steps
        if not math.isfinite(raw):
            raise ValueError(
                f"non-finite boundary: ratio={ratio}, total_steps={total_steps}"
            )
        # No handler: `raw` is finite here -- the `math.isfinite` guard above
        # raises first -- and `round()` of a finite float returns an int, so
        # TypeError / ValueError / OverflowError are all unreachable. The
        # try/except that stood here was the "fix-commit-induced-dead-
        # defensive-code" anti-pattern `scripts/lint_no_dead_defensive.py`
        # exists to catch; having been written after that lint, it also
        # slipped past its three patterns, which matched only tuples of
        # exactly two exception names.
        out.append(int(round(raw)))
    return tuple(out)


def phase_id(step: int, total_steps: int = _DEFAULT_TOTAL) -> int:
    """Return phase id for the given global step."""
    bounds = phase_boundaries(total_steps)
    if step < bounds[0]:
        return 0
    for i in range(1, len(bounds)):
        if step < bounds[i]:
            return i
    return len(bounds) - 1


def phase_step_frozen_names(phase: int) -> set[str]:
    """Return the set of **gradient-channel** parameter-name suffixes to freeze per phase.

    Spec (wayfinder Req 14 + archived `fix-openspec-doc-bugs` + change
    `specify-phase-lifecycle-and-param-groups`): the frozen set freezes
    the gradient channel (AdamW) — the driver channel (CentroidDriver)
    remains Active and executes Masked Spherical EMA in Phases 1-3
    regardless. The returned names are the canonical parameter names used
    by the codebase: `gamma` (β parameterization) and `proj_W_K` /
    `proj_W_V` / `proj_b` (router projections; never the bare `W_K` /
    `W_V` / `b` spellings). Phase 2 freezes gradient for `(c_i, gamma)`
    only — `proj_W_K`/`proj_W_V`/`proj_b` are unfrozen so they can train
    under the driver-channel EMA at α = 0.95. Phase 3 freezes gradient
    for `(c_i)` only — `gamma` is unfrozen so it can learn under AdamW after
    the Phase-3 entry reset.

    Freeze matching MUST compare exact leaf attribute names: for an
    `nn.Parameter` path `name`, the leaf is `name.rsplit(".", 1)[-1]`,
    and the parameter is frozen iff `leaf in phase_step_frozen_names(phase)`.
    Substring matching (e.g. `"b" in name`) MUST NOT be used.
    """
    if phase == 1:
        return {"c_i", "gamma", "proj_W_K", "proj_W_V", "proj_b"}
    if phase == 2:
        return {"c_i", "gamma"}
    if phase == 3:
        return {"c_i"}
    return set()


def phase_beta_box(phase: int) -> tuple[float, float]:
    """Return the (lo, hi) dynamic box for β in the given phase.

    For MVP (Phase 1–4) the spec only pins boxes for Phase 2 `(1.0, 4.0)`
    and Phase 3 `(4.0, 16.0)`. The `return (1.0, 32.0)` fallback applies
    to phases the spec does not constrain (Phase 0 K-Means seeding, Phase 1
    `β^eff = 1.0` fixed, Phase 4 continuous reparameterization without a
    box clamp, and any future phase ≥ 5). MVP training flow does not hit
    this fallback; tests pin the static fallback for Phase 4
    (see `tests/test_schedule.py::test_phase4_b_dynamic_box`).
    """
    if phase == 2:
        return (1.0, 4.0)
    if phase == 3:
        return (4.0, 16.0)
    return (1.0, 32.0)


def phase_beta_max(phase: int, step: int, total_steps: int = _DEFAULT_TOTAL) -> float:
    """Time-varying β upper bound within a phase's dynamic box.

    Pinned linear convention (skeleton "Beta Parameterization Operational
    Domain"):

        phase_beta_max(phase, step) = box(phase).lo
            + (box(phase).hi − box(phase).lo) · (step − phase_start)
              / (phase_end − phase_start)

    with `phase_end` EXCLUSIVE: Phase 2 range [6_000, 26_000),
    Phase 3 range [26_000, 56_000). Other phases return the static box hi.
    """
    bounds = phase_boundaries(total_steps)
    lo, hi = phase_beta_box(phase)
    if phase == 2:
        t_start, t_end = bounds[1], bounds[2]
    elif phase == 3:
        t_start, t_end = bounds[2], bounds[3]
    else:
        return hi
    progress = max(0.0, min(1.0, (step - t_start) / (t_end - t_start)))
    return lo + (hi - lo) * progress


def gamma_reset_for_phase2() -> float:
    """γ reset value placed at Phase-2 entry: exactly `0.0`.

    Rationale (Spec Req 24
    "Phase-2 entry γ reset saturates the operational clamp (float32 frame)"
    Scenario, per change `2026-10-04-phase2-gamma-reset-ramp-closure`
    design.md Decision 3; Phase-3 scope updated by change
    `fix-phase3-beta-learning-and-phase4-reset`):

        β^param(γ) = 0.1 + 31.9·σ(γ)
        β^param(0) = 0.1 + 31.9·0.5 = 16.05
        sup{phase_beta_max(2, step)} = phase_beta_max(2, 25_999) = 3.99985
        sup{phase_beta_max(3, step)} = phase_beta_max(3, 55_999) = 15.9996

    so `β^param(0)` lies above the entire Phase-2 and Phase-3 cap ramps
    (`16.05 − 15.9996 = 5.04e-2` above the Phase-3 supremum). The upper
    clamp therefore saturates Phase 2 pointwise (`β^eff(step) ≡
    phase_beta_max(2, step)`), delivering Req 14's `1.0 → 4.0` ramp
    deterministically by the schedule cap rather than by the value of
    `β^param`. Phase-3 normal slots do NOT use `0.0` as their entry value:
    at the Phase-2 → 3 boundary they are reset to
    `γ_p3_init = ln(3.9/28.0) ≈ −1.971228` (`β^param = 4.0`), leaving the
    clamp unsaturated so per-expert γ gradients can flow; Phase-2 resurrected
    slots retain their `τ ≤ 3.4` values.

    Why `0.0` and not something closer to the saturation boundary: the exact
    threshold is `γ* = logit(σ(γ*))`, where `σ(γ*) = (cap − 0.1)/31.9 =
    0.498420062695924765` with `cap = 15.9996` (exact `γ* =
    −0.0063197702502534928936`); the float64 reading depends on the cap
    evaluated — `logit((cap − 0.1)/31.9)` at the implementation's
    `phase_beta_max(3, 55_999) = 15.999600000000001` gives
    `−0.006319770250253427`, at the decimal literal `15.9996` it gives
    `−0.006319770250253539` (`wayfinder` req-24) — whose margin is `≈ 0`
    **by construction** — it is the boundary, not a safe operating point.
    The rounded literal `−0.006318` does saturate, but only by `1.41e-5` in
    β-space (exact arithmetic), so `0.0`'s margin of `5.04e-2` is
    `≈ 3570×` larger. (Note `logit(0.498420) = −0.006320021…` overshoots past
    `γ*` and does **not** saturate at all — margin `−2.507862e-07`.)

    Structurally parallel to `gamma_reset_for_phase4`, which returns a
    closed-form scalar inverse primitive (boundary continuity). This one is
    a constant because the saturation target is constant. The scalar value
    is broadcast elementwise to all `N_e` entries of the canonical
    per-expert vector `gamma ∈ R^{N_e}`.
    """
    return 0.0


def gamma_reset_for_phase4(beta_p3: float = 16.0) -> float:
    """Raw scalar γ inverse primitive for Phase-4 entry boundary continuity.

    Spec (skeleton "Beta Parameterization Operational Domain"): at Phase-4
    entry each expert slot is reset so that
    `phase4_inverse_temperature(γ'_i) == β̃_{p3,i}`. Closed form:
    `γ'_i = ln(β̃_{p3,i} − 1) − ln(β_max − β̃_{p3,i})` where `β_max = 32`
    is the algorithmic ceiling (per `decompmoe.beta.BETA_MAX`, not MVPConfig);
    at `β_{p3,i} = 16` this evaluates to ln(15/16) ≈ −0.0645385.

    Scalar raw-primitive domain: `1 < beta_p3 < BETA_MAX` (both log arguments
    must be strictly positive); out-of-domain inputs (including NaN and
    ±inf) raise `ValueError` (AC-77). This function does NOT broadcast a
    vector by itself. The Phase-3 → 4 transition caller MUST:
      1. reject non-finite per-expert `β_{p3,i}` (NaN, ±inf) with `ValueError`;
      2. clamp each finite component to `[1 + 1e-6, 32 - 1e-6]` (`ε = 1e-6`);
      3. apply this scalar closed form elementwise to obtain the `(N_e,)`
         vector `γ'`.
    No new public package symbol is added; the scalar path above is preserved
    for existing callers/tests.
    """
    if not (1.0 < beta_p3 < BETA_MAX):
        raise ValueError(
            f"gamma_reset_for_phase4: beta_p3={beta_p3} is outside the domain "
            f"(1, {BETA_MAX}) required by "
            f"ln(beta_p3 - 1) - ln(beta_max - beta_p3)"
        )
    return math.log(beta_p3 - 1.0) - math.log(BETA_MAX - beta_p3)


def beta_effective(
    gamma_p: float,
    phase: int,
    step: int,
    total_steps: int = _DEFAULT_TOTAL,
) -> Tensor:
    """Operational β^eff (per-phase formulas of wayfinder Req 24 Beta
    Parameterization Space vs Operational Domain (`#req-24`)).

    Spec declarations:
      Phase 1: β^eff = 1.0 (fixed, regardless of γ)              — Req 24 Phase 1 row
      Phase 2-3: Clamp(β^param(γ), 1.0, β_max(t))               — Req 24 Phase 2-3 row
                 where β^param(γ) = 0.1 + 31.9 · σ(γ)
      Phase 4:  β^eff = 1 + 31 · σ(γ')                          — Req 24 Phase 4 row
                 (γ'_i from per-expert caller-side reset; no clamp).

    Signature is 3 positional args plus a defaulted `total_steps`, so that
    `total_steps` reaches `phase_beta_max` below. There is no dead `cfg` param
    (the constants β_min / β_max / 31 / 31.9 are module-level in
    `decompmoe.beta`). The canonical learnable inverse-temperature parameter
    is the per-expert vector `gamma ∈ R^{N_e}`; differentiable forward/backward
    uses `beta.inverse_temperature(gamma)` / `phase4_inverse_temperature(gamma)`.
    This helper is a **non-differentiable schedule-layer scalar oracle**:
    `float()` / `torch.as_tensor` sever the autograd graph, so it MUST NOT be
    used for gradient-carrying forward/backward.

    Contract (per change `2026-10-04-phase2-gamma-reset-ramp-closure`
    design.md Decision 2): this is a **schedule-layer helper** and is
    **non-differentiable by design**. `gamma_p: float` is converted with
    `torch.as_tensor` and the result is read back through `float(... .item())`,
    so the returned tensor is always a leaf with `requires_grad=False` and
    `grad_fn=None` — in every phase, Phase 4 included. A γ gradient path
    therefore cannot be obtained by calling this function with a Tensor; the
    differentiable primitives are `inverse_temperature` and
    `phase4_inverse_temperature` in `decompmoe.beta`, which the caller
    composes with the box. The caller-γ-free operational path is obtained by
    composing the same two primitives with the per-phase γ reset:
    `beta_effective(gamma_reset_for_phase2(), phase, step)` in Phase 2, and
    `beta_effective(gamma_p3_init, phase, step)` with
    `gamma_p3_init = ln(3.9/28.0)` for Phase-3 normal slots after the entry
    reset.

    Precision frame: `torch.as_tensor(<python float>)` adopts the torch
    default floating dtype, so the returned value is rounded to that dtype
    while `phase_beta_max` below computes in Python-float (float64)
    precision. The two agree exactly only for caps that are representable in
    both. Callers comparing against `phase_beta_max` must state which frame
    they are asserting in (see governance req-gov-1 obligation 4 on residual
    frame disambiguation).
    """
    # Canonical learnable parameter shape and helper boundary (wayfinder
    # Req 24): `gamma` is the per-expert vector `gamma ∈ R^{N_e}` and the
    # differentiable forward/backward path uses `inverse_temperature(gamma)`
    # / `phase4_inverse_temperature(gamma)` on that vector. This schedule
    # helper is intentionally non-differentiable: `float()` / `torch.as_tensor`
    # sever the graph, so it MUST NOT be used for gradient-carrying
    # forward/backward; it is a scalar schedule oracle only.
    from decompmoe.beta import (
        inverse_temperature,
        phase4_inverse_temperature,
    )

    if phase == 1:
        # Req 24 Phase 1 row: fixed 1.0 (γ-independent exploration phase).
        return torch.tensor(1.0)
    if phase in (2, 3):
        # Req 24 Phase 2-3 row: Clamp(β^param(γ), 1.0, β_max(t))
        beta_raw = inverse_temperature(torch.as_tensor(float(gamma_p)))
        cap = phase_beta_max(phase, step, total_steps)
        return torch.tensor(float(beta_raw.clamp(min=1.0, max=cap).item()))
    if phase == 4:
        # Req 24 Phase 4 row: 1 + 31 · σ(γ'); the γ' reset already places this
        # at β_p3 on entry, so no further clamp needed (spec does not
        # request one for Phase 4).
        beta_raw = phase4_inverse_temperature(torch.as_tensor(float(gamma_p)))
        return torch.tensor(float(beta_raw.item()))
    raise ValueError(f"unknown phase: {phase}")


def should_reset_adam(prev_phase: int, next_phase: int) -> bool:
    """Return True iff `prev_phase == 3 and next_phase == 4`.

    Scope (wayfinder Req 14/24/26): when this returns `True`, the caller
    resets only `gamma`'s AdamW state — the `exp_avg`, `exp_avg_sq`, and
    `step` slots — and MUST leave every other parameter's optimizer
    buffers untouched. `c_i` is excluded from AdamW entirely.
    """
    return prev_phase == 3 and next_phase == 4


def advisory_signals(
    *,
    R_H: float,
    S_load: float,
    R_beta_sat: float,
    L_sep_WB: float,
) -> dict[str, float]:
    """Layer-2 advisory signals (read-only; never triggers phase transitions)."""
    return {
        "R_H": R_H,
        "S_load": S_load,
        "R_beta_sat": R_beta_sat,
        "L_sep_WB": L_sep_WB,
    }


__all__ = [
    "phase_boundaries",
    "phase_id",
    "phase_step_frozen_names",
    "phase_beta_box",
    "phase_beta_max",
    "gamma_reset_for_phase2",
    "gamma_reset_for_phase4",
    "beta_effective",
    "should_reset_adam",
    "advisory_signals",
]
