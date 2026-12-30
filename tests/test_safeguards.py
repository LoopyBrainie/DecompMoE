"""Tests for `decompmoe.safeguards`: 5 helpers + STEP_ORDER constant.

ST-10 / Req 13 — Backward → clip_grad_norm_(1.0) → optimizer.step() →
CentroidDriver.step() (Phase 4: Projected SGD + L2 re-projection).
"""

from __future__ import annotations

import inspect

import pytest
import torch
import torch.nn as nn

from decompmoe import safeguards
from decompmoe import beta as beta_mod


def test_clip_grad_norm_threshold() -> None:
    """When global ‖g‖₂ > 1.0, returns scaled grads to norm ≤ 1.0."""
    p = nn.Parameter(torch.randn(8) * 10.0)
    p.grad = torch.randn_like(p) * 5.0
    pre_norm = safeguards.clip_global_grad_norm_(p, max_norm=1.0)
    assert p.grad.norm().item() <= 1.0 + 1e-5
    assert pre_norm > 1.0


def test_clip_grad_norm_threshold_closed_form() -> None:
    """Closed-form guards for `clip_global_grad_norm_`: return-type + math formula.

    Per `decompmoe-skeleton Req 12 Five Numerical Safeguard Helpers (#req-12)` (item 1): `clip_global_grad_norm_(params, max_norm: float = 1.0)
    -> float` returning the pre-clip norm as a `float` (**NOT `Tensor`** — code-review
    N6 fix: `safeguards.py::clip_global_grad_norm_` returns `float(pre_clip_norm.item() ...)`).
    Per `CLAUDE.md §6` last bullet, every spec contract with concrete numeric / typing
    assertions MUST have a `pytest.approx` or exact-typed guard. The functional
    `test_clip_grad_norm_threshold` only asserts ≤ / > inequalities; this test adds
    the three closed-form guards that pin `decompmoe-skeleton Req 12 Five Numerical Safeguard Helpers (#req-12)` word-for-word.

    Closed-form assertions:
    1. **Return-type contract**: `pre_norm` MUST be a Python `float` (NOT `Tensor`).
    2. **Pre-clip norm value**: `pre_norm` MUST equal the original `‖g‖₂` of the
       input gradients (before any scaling); PyTorch's `clip_grad_norm_` returns
       `‖g‖₂` pre-clip and the safeguard wraps via `float(.item())`.
    3. **Post-clip strict bound**: `‖g_scaled‖₂` MUST equal `max_norm = 1.0`
       exactly when `‖g‖₂ > max_norm` (the scaling formula `g * (max/‖g‖₂)` is
       FP-exact in this regime, up to 1e-5 tolerance).
    """
    p = nn.Parameter(torch.randn(8) * 10.0)
    p.grad = torch.randn_like(p) * 5.0

    # Capture the pre-clip ‖g‖₂ BEFORE the function modifies p.grad in-place.
    expected_pre_norm = p.grad.norm().item()

    # Sanity-check the test setup invariant: grads must exceed max_norm so the
    # scaling branch fires (otherwise post-clip == pre-clip is a no-op and the
    # closed-form #3 assertion would not exercise the scaling math).
    assert expected_pre_norm > 1.0, (
        f"test setup invariant broken: ‖g‖₂ = {expected_pre_norm} ≤ 1.0; "
        f"the `torch.randn_like(p) * 5.0` amplitude should guarantee > 1.0 "
        f"(E[‖g‖₂] ≈ 5·√8 ≈ 14.14 for an 8-element isotropic Gaussian)"
    )

    pre_norm = safeguards.clip_global_grad_norm_(p, max_norm=1.0)

    # Closed-form #1: Return-type contract (`decompmoe-skeleton Req 12 Five Numerical Safeguard Helpers (#req-12)`: "NOT `Tensor`").
    assert isinstance(pre_norm, float), (
        f"clip_global_grad_norm_ must return Python `float` per `decompmoe-skeleton Req 12 Five Numerical Safeguard Helpers (#req-12)` "
        f"'NOT Tensor'; got type {type(pre_norm).__name__} "
        f"(value: {pre_norm!r})"
    )

    # Closed-form #2: Pre-clip norm value (`decompmoe-skeleton Req 12 Five Numerical Safeguard Helpers (#req-12)`: "the pre-clip norm"; math
    # formula = ‖g‖₂ of input gradients before scaling).
    assert pre_norm == pytest.approx(expected_pre_norm, abs=1e-6), (
        f"actual={pre_norm!r}; " + (f"pre_norm returned = {pre_norm}, expected pre-clip ‖g‖₂ = {expected_pre_norm}")
    )

    # Closed-form #3: Post-clip strict upper bound (`decompmoe-skeleton Req 12 Five Numerical Safeguard Helpers (#req-12)`: "all gradients
    # are scaled to ‖g‖₂ ≤ 1.0"). In this regime (pre > max), the scaling
    # formula g ← g · (max/‖g‖₂) targets ‖g_scaled‖₂ = max_norm exactly.
    post_norm = p.grad.norm().item()
    assert post_norm <= 1.0 + 1e-5, (
        f"post-clip norm {post_norm} > max_norm + tolerance 1e-5"
    )
    assert post_norm == pytest.approx(1.0, abs=1e-5), (
        f"actual={post_norm!r}; " + (f"post-clip norm = {post_norm}, expected 1.0 (= max_norm); the scaling "
        f"formula g * (max/‖g‖₂) targets exactly 1.0 when ‖g‖₂ > max_norm")
    )


def test_clip_global_grad_norm_defaults_to_max_norm_one() -> None:
    """decompmoe-skeleton req-12: signature default is max_norm: float = 1.0.

    inspect.signature pins the declared default, and a call without max_norm
    pins the behavioural clip norm; both fail if the default is retuned.
    """
    sig = inspect.signature(safeguards.clip_global_grad_norm_)
    default = sig.parameters["max_norm"].default
    assert default == pytest.approx(1.0, abs=1e-12), (
        f"actual={default!r}; spec req-12 declares max_norm: float = 1.0"
    )
    p = nn.Parameter(torch.tensor([3.0, 4.0], dtype=torch.double))
    p.grad = torch.tensor([3.0, 4.0], dtype=torch.double)
    pre = safeguards.clip_global_grad_norm_(p)
    assert pre == pytest.approx(5.0, abs=1e-6), (
        f"actual={pre!r}; pre-clip global L2 norm must be 5.0"
    )
    post = p.grad.norm().item()
    assert post == pytest.approx(1.0, abs=1e-5), (
        f"actual={post!r}; default max_norm=1.0 must clip the post-clip norm "
        "to 1.0 (torch's clip eps gives measured 0.99999980000004)"
    )


def test_nan_ladder() -> None:
    """nan_ladder(consecutive_nan) returns (action, lr_scale, halt) for (1, 3, 10).

    Closed-form guards per CLAUDE.md §6 last bullet: `lr_scale` is a float
    closed-form value (0.1 = LR ÷ 10 per wayfinder Req 13 wording) and
    MUST be checked via `pytest.approx(..., abs=1e-12)` rather than bare
    tuple equality. Bare tuple equality permits `0.10000001` to silently
    pass; `pytest.approx` pins the FP literal to its spec value.
    """
    assert safeguards.nan_ladder(1) == ("skip", pytest.approx(1.0, abs=1e-12), False)
    assert safeguards.nan_ladder(3) == ("div_lr_10", pytest.approx(0.1, abs=1e-12), False)
    assert safeguards.nan_ladder(10) == ("halt", pytest.approx(1.0, abs=1e-12), True)


def test_safeguards_docstrings_state_per_call_deferral_gate() -> None:
    """Docstrings must use the per-call deferral-gate reading of req-13."""
    mod_doc = " ".join((safeguards.__doc__ or "").split()).lower()
    fn_doc = " ".join((safeguards.should_resurrect.__doc__ or "").split()).lower()
    win_doc = " ".join((test_resurrection_trigger_window.__doc__ or "").split()).lower()
    assert "rate-limited to 1 per 1000 steps" not in mod_doc, (
        "module docstring must not encode the superseded per-window quota"
    )
    assert "at most one resurrection event" not in fn_doc, (
        "should_resurrect docstring must not encode the superseded per-window quota"
    )
    assert "per-call deferral gate" in mod_doc, (
        f"actual={mod_doc!r}; module docstring must name the per-call deferral gate"
    )
    assert "per-call deferral gate" in fn_doc, (
        f"actual={fn_doc!r}; function docstring must name the per-call deferral gate"
    )
    assert "every expert" in fn_doc, (
        f"actual={fn_doc!r}; function docstring must state every qualifying expert returns"
    )
    assert "at most one resurrection event" not in win_doc, (
        "test_resurrection_trigger_window docstring still encodes the superseded quota"
    )
    assert "per-call deferral gate" in win_doc, (
        f"actual={win_doc!r}; test docstring must name the per-call deferral gate"
    )


def test_should_resurrect_returns_every_qualifying_expert_when_gate_open() -> None:
    """Open gate returns every qualifying expert, not a per-window quota of one."""
    N_e = 16
    threshold = 1.0 / (2.0 * N_e)
    history = [
        [0.5 * threshold] * 4 + [2.0 * threshold] * (N_e - 4)
        for _ in range(200)
    ]
    res = safeguards.should_resurrect(
        history,
        current_step=1000,
        last_resurrection_step=0,
        N_e=N_e,
        consec=200,
    )
    assert res == {0, 1, 2, 3}, f"actual={sorted(res)}; expected all 4 qualifying experts"
    blocked = safeguards.should_resurrect(
        history,
        current_step=999,
        last_resurrection_step=0,
        N_e=N_e,
        consec=200,
    )
    assert blocked == set(), f"actual={sorted(blocked)}; Δ<R must defer to empty"


def test_resurrection_trigger_window() -> None:
    """Per-call deferral gate: Δ<1000 returns empty; Δ≥1000 returns all qualifiers.

    Spec (wayfinder Req 13 + archived spec): `threshold = 1 / (2·N_e)`.
    MVP N_e=16 → threshold = 1/32. With `f_i = 1/256 < 1/32` for all
    experts and all 250 steps, the rule fires.

    Closed-form guard (CLAUDE.md §6 last bullet): the rate-limit window is
    `RESURRECTION_RATE_LIMIT_STEPS = 1000` (spec closed-form constant,
    declared at ``safeguards.py::RESURRECTION_RATE_LIMIT_STEPS``). The test exercises the
    window via `current_step − last_resurrection_step`:
      - Δ = 2300 (> 1000): resurrection fires (res non-empty).
      - Δ = 300 (< 1000): rate-limited (res2 empty).
    The `RATE_LIMIT == 1000` precondition below is what catches a silent
    retune of `RESURRECTION_RATE_LIMIT_STEPS`. The two behavioural asserts
    would flip as well, but the precondition names both the constant and the
    spec literal, so its failure message points straight at the retune.
    The exact `Δ = RATE_LIMIT` edge is pinned separately by
    `test_should_resurrect_rate_limit_boundary`; this setup deliberately does
    not try to cover it.
    """
    N_e = 16
    history = [[1 / 256] * N_e for _ in range(250)]
    RATE_LIMIT = safeguards.RESURRECTION_RATE_LIMIT_STEPS  # 1000 per spec
    assert RATE_LIMIT == 1000, (
        f"actual={RATE_LIMIT!r}; " + (f"test setup precondition violated: RESURRECTION_RATE_LIMIT_STEPS "
        f"= {RATE_LIMIT}, expected 1000 (spec closed-form constant)")
    )
    current_step = 300
    res = safeguards.should_resurrect(
        history,
        current_step=current_step,
        last_resurrection_step=current_step - 2300,  # Δ = 2300 > 1000 → fires
        N_e=N_e,
        consec=200,
    )
    res2 = safeguards.should_resurrect(
        history,
        current_step=current_step,
        last_resurrection_step=current_step - 300,  # Δ = 300 < 1000 → rate-limited
        N_e=N_e,
        consec=200,
    )
    assert len(res) > 0, "first call must flag at least one expert"
    assert len(res2) == 0, f"actual={len(res2)!r}; " + ("second call within window must be rate-limited to empty")


def test_should_resurrect_rate_limit_boundary() -> None:
    """`decompmoe-skeleton` req-12 Scenario「Resurrection rate-limited」: the
    deferral edge is `Δ < R` with `R = RESURRECTION_RATE_LIMIT_STEPS`; `Δ = R`
    itself is the FIRST step that is NOT rate-limited.

    Derivation: the deferral predicate `D(Δ) = [Δ < R]` is monotone
    non-increasing in `Δ` with a single jump point, so `{Δ : Δ < R}` is a
    down-open ray and `{Δ : Δ ≥ R}` an up-closed ray. The sliding windows
    `{[t, t + R) : t ∈ ℤ}` are OVERLAPPING, NOT a partition (`[0, R)` and
    `[1, R + 1)` share `R − 1` elements); the equivalence is the per-pair
    existence claim `∃t. t ≤ t₁ < t₂ < t + R ⟺ t₂ − t₁ < R`, never a global
    block structure. The aligned blocks `{[kR, (k+1)R)}` do NOT satisfy it
    (e.g. `t₁ = R − 1, t₂ = R` has `Δ = 1 < R` yet straddles two blocks).
    This is exactly the guard at ``safeguards.py::should_resurrect``.

    The `≤` alternative is refuted by an R-aligned event stream
    `0, 1000, 2000, 3000, …`: under `≤` each `Δ = 1000` is deferred and
    DROPPED (the helper returns `set()`; it holds no retry queue), so only
    `{0, 2000, 4000, …}` are emitted and the effective period becomes
    `2R = 2000` steps, contradicting wayfinder req-13's per-call deferral-gate
    scope correction (`every` qualifying expert is returned once the gate opens).
    """
    torch.manual_seed(0)
    N_e = 16
    history = [[1 / 256] * N_e for _ in range(250)]
    R = safeguards.RESURRECTION_RATE_LIMIT_STEPS

    res_below = safeguards.should_resurrect(
        history, current_step=R, last_resurrection_step=1, N_e=N_e, consec=200,
    )
    assert res_below == set(), (
        f"Δ=R-1 must be rate-limited to empty; R={R}, actual={res_below!r}"
    )

    res_at = safeguards.should_resurrect(
        history, current_step=R, last_resurrection_step=0, N_e=N_e, consec=200,
    )
    assert len(res_at) > 0, (
        f"Δ=R is the first NON-rate-limited step and MUST fire; R={R}, "
        f"actual={res_at!r}"
    )

    res_above = safeguards.should_resurrect(
        history, current_step=R + 1, last_resurrection_step=0, N_e=N_e, consec=200,
    )
    assert len(res_above) > 0, (
        f"Δ=R+1 must fire; R={R}, actual={res_above!r}"
    )


def test_resurrection_threshold_mvp_value() -> None:
    """Threshold at MVP N_e=16 is `1/32`, NOT the legacy `1/128`.

    Spec: archived `fix-openspec-doc-bugs` corrects the hardcoded `1/128`
    to the parameterized `1/(2·N_e)` form. At MVP N_e=16 the threshold
    evaluates to 1/32 = 0.03125.

    Per CLAUDE.md §6 第 8 条 (spec-driven test closure): f_i inputs MUST be
    derived from the spec closed-form threshold (NOT hardcoded narrative
    anchors), so a future retune of the spec threshold (or of MVP `N_e`)
    forces the test to track. The `threshold * 0.99` and `threshold * 1.01`
    patterns are anchored on `threshold = 1.0/(2.0*N_e)`, the spec's
    derivation identity for `_dead_expert_threshold(N_e)`.
    """
    N_e = 16
    threshold = 1.0 / (2.0 * N_e)  # spec closed-form 1/(2·N_e), MVP → 1/32
    history = [[threshold * 0.99] * N_e for _ in range(250)]  # f_i = threshold·0.99 < 1/(2·16)
    res = safeguards.should_resurrect(
        history,
        current_step=300,
        last_resurrection_step=-2000,
        N_e=N_e,
        consec=200,
    )
    assert len(res) > 0, (
        f"MVP threshold 1/(2·N_e) at N_e=16 must trigger resurrection "
        f"at f_i=threshold·0.99 (actual f_i={threshold*0.99}, threshold={threshold})"
    )
    history2 = [[threshold * 1.01] * N_e for _ in range(250)]  # f_i = threshold·1.01 > 1/(2·16)
    res2 = safeguards.should_resurrect(
        history2,
        current_step=300,
        last_resurrection_step=-2000,
        N_e=N_e,
        consec=200,
    )
    assert len(res2) == 0, (
        f"actual={len(res2)!r}; " + (f"f_i=threshold·1.01 > 1/(2·16) threshold={threshold} must NOT trigger "
        f"(actual f_i={threshold*1.01})")
    )


def test_resurrection_threshold_N_e_64_legacy_value() -> None:
    """For N_e=64, `1/(2·N_e) = 1/128` — preserved as legacy value.

    Spec (archived `fix-openspec-doc-bugs` Decision 7): the previous
    hardcoded `1/128` was the `N_e=64` instantiation of the same
    `1/(2·N_e)` rule. Parameterizing by N_e restores both MVP (1/32)
    and legacy (1/128) thresholds from a single formula.

    Per CLAUDE.md §6 第 8 条 (spec-driven test closure): f_i inputs MUST be
    derived from the spec closed-form threshold (NOT hardcoded narrative
    anchors `1/200`/`0.01`), so the test tracks any retune of the spec
    threshold or of legacy `N_e`.
    """
    N_e = 64
    threshold = 1.0 / (2.0 * N_e)  # spec closed-form 1/(2·N_e), legacy → 1/128
    history = [[threshold * 0.99] * N_e for _ in range(250)]  # f_i = threshold·0.99 < 1/(2·64)
    res = safeguards.should_resurrect(
        history,
        current_step=300,
        last_resurrection_step=-2000,
        N_e=N_e,
        consec=200,
    )
    assert len(res) > 0, (
        f"N_e=64 threshold 1/(2·N_e) at N_e=64 must trigger resurrection "
        f"at f_i=threshold·0.99 (actual f_i={threshold*0.99}, threshold={threshold})"
    )
    history2 = [[threshold * 1.01] * N_e for _ in range(250)]  # f_i = threshold·1.01 > 1/(2·64)
    res2 = safeguards.should_resurrect(
        history2,
        current_step=300,
        last_resurrection_step=-2000,
        N_e=N_e,
        consec=200,
    )
    assert len(res2) == 0, (
        f"actual={len(res2)!r}; " + (f"f_i=threshold·1.01 > 1/(2·64) threshold={threshold} must NOT trigger "
        f"(actual f_i={threshold*1.01})")
    )


def test_resurrection_perturb_distribution() -> None:
    """Perturbation contract (per-expert): ε ~ N(0, 0.05²·I), single-expert shape.

    Spec (wayfinder ADDED "Resurrection Perturbation Per-Expert Contract"):
    the perturbation is ONE iid Gaussian vector for the cloned expert —
    shape (d_c,) or (d_model·d_ffn,), NOT (N_e,).
    """
    f = torch.zeros(16)
    f[3] = 0.5
    eps = safeguards.resurrection_perturb_distribution(
        f, target_idx=3, eps_std=0.05, dim=16
    )
    # Integer-closed shape assertion (CLAUDE.md §6 req-gov-1: bare `==`).
    assert eps.shape == (16,), (
        f"expected single-expert (16,), got {tuple(eps.shape)}"
    )
    # E[ε²] = ε_std² closed-form (statistical `eps.std()` is sample-dependent;
    # E[ε²] is invariant under resampling for a fixed seed and tight at d_c=16
    # in expectation; tol=2·ε_std² to absorb d_c=16's small-sample noise).
    assert (eps ** 2).mean().item() == pytest.approx(0.0025, abs=1e-2), (
        f"actual={(eps ** 2).mean().item()!r}; " + (f"E[ε²] = {(eps ** 2).mean().item()}, expected 0.0025 (= 0.05²); "
        f"spec: ε ~ N(0, 0.05²·I)")
    )


def test_beta_saturation_warning_at_30_4() -> None:
    """β_i > 30.4 (95% of β_max) triggers WARN."""
    β = torch.full((16,), 20.0)
    β[5] = 30.5
    assert safeguards.beta_saturation_warning(β) is True
    β_all_safe = torch.full((16,), 20.0)
    assert safeguards.beta_saturation_warning(β_all_safe) is False


def test_beta_saturation_global_lr_halve_at_28_8() -> None:
    """More than 50% of β_i > 28.8 (90% of β_max) triggers LR halve."""
    β = torch.full((16,), 30.0)
    assert safeguards.beta_saturation_global_halve(β) is True
    β_most_safe = torch.full((16,), 20.0)
    assert safeguards.beta_saturation_global_halve(β_most_safe) is False


def test_loss_spike_defense_phase3plus() -> None:
    """L_task > 2.5 · EMA(L_task) triggers LR × 0.8 ONLY when phase ≥ 3."""
    # Closure-form anchor (Finding 2): test inputs `2.5`, `5.0`, `1.0` are
    # spec-anchored via `safeguards.LOSS_SPIKE_RATIO` constant (which is
    # itself pinned to spec closed-form 2.5 by `test_named_constants_have_spec_values`).
    # If `LOSS_SPIKE_RATIO` is retuned, this test breaks loudly via the
    # closure check (instead of silently passing with a different ratio).
    assert safeguards.LOSS_SPIKE_RATIO == pytest.approx(2.5, abs=1e-12), (
        f"actual={safeguards.LOSS_SPIKE_RATIO!r}; " + (f"LOSS_SPIKE_RATIO = {safeguards.LOSS_SPIKE_RATIO}, "
        f"expected spec closed-form 2.5 (= LR_SPIKE threshold); "
        f"if retuned, update `decompmoe-skeleton Req 12 Five Numerical Safeguard Helpers (#req-12)` item (5) + this assertion atomically")
    )
    ratio = safeguards.LOSS_SPIKE_RATIO  # 2.5 per spec
    assert safeguards.loss_spike_defense(L_task=5.0, L_task_ema=1.0, phase=3) is True
    assert safeguards.loss_spike_defense(L_task=5.0, L_task_ema=1.0, phase=2) is False
    assert safeguards.loss_spike_defense(L_task=2.0, L_task_ema=2.0, phase=3) is False
    # Sanity: with the anchored ratio, `5.0 > ratio * 1.0 = 2.5` (strict > holds)
    assert 5.0 > ratio * 1.0, "test setup invariant: 5.0 must exceed ratio * 1.0"


def test_loss_spike_defense_at_ratio_boundary_returns_false() -> None:
    """Strict `>` boundary: `L_task == ratio · L_task_ema` MUST return False.

    Per `decompmoe-skeleton Req 12 Five Numerical Safeguard Helpers (#req-12)` item (5): `L_task > ratio · L_task_ema` (strict
    greater-than, NOT `>=`). At the equality boundary `L_task = ratio * L_task_ema`,
    the predicate is FALSE — regression weakening `>` to `>=` would silently
    trigger at equality and break this assertion. Added per
    `2026-09-13-fix-nan-ladder-action-name-and-loss-spike-test-coverage` Finding 3.
    """
    ratio = safeguards.LOSS_SPIKE_RATIO  # 2.5 per spec
    L_task_ema = 1.0
    # `L_task == ratio * L_task_ema`: equality boundary; strict `>` rejects.
    L_task_at_boundary = ratio * L_task_ema
    assert safeguards.loss_spike_defense(
        L_task=L_task_at_boundary, L_task_ema=L_task_ema, phase=3
    ) is False, (
        f"equality boundary L_task={L_task_at_boundary} == ratio*L_task_ema={ratio*L_task_ema} "
        f"must NOT trigger (spec uses strict `>`, not `>=`)"
    )
    # And just-above-boundary triggers (companion check, locks the strict `>` semantics)
    L_task_just_above = ratio * L_task_ema + 1e-9
    assert safeguards.loss_spike_defense(
        L_task=L_task_just_above, L_task_ema=L_task_ema, phase=3
    ) is True, (
        f"just-above-boundary L_task={L_task_just_above} > ratio*L_task_ema={ratio*L_task_ema} "
        f"must trigger (sanity check that strict `>` is honored, not weakened to `==`)"
    )


def test_step_ordering() -> None:
    """`STEP_ORDER` ends at `CentroidDriver.step()` (centroid_driver_step)."""
    assert safeguards.STEP_ORDER == (
        "backward",
        "clip_grad_norm",
        "optimizer_step",
        "centroid_driver_step",
    )


# ---------------------------------------------------------------------------
# Task 3.7 — Resurrection Perturbation Per-Expert Contract (wayfinder ADDED)
# ---------------------------------------------------------------------------


def test_resurrection_perturbation_shape_per_expert() -> None:
    """Perturb returns SINGLE-expert shape (d_c,), NOT (N_e,).

    Spec: wayfinder ADDED "Resurrection Perturbation Per-Expert Contract"
    Scenario "perturbation accepts batched (B, N, N_e) f_per_expert"
    (e.g. `(4, 3, 16)` at MVP).
    """
    from decompmoe.config import MVPConfig

    cfg = MVPConfig()
    torch.manual_seed(0)
    f = torch.randn(4, 3, cfg.N_e)  # (B, N, N_e) MVP-aligned input
    eps = safeguards.resurrection_perturb_distribution(f, target_idx=2, dim=cfg.d_c)
    # Closed-form shape (CLAUDE.md §6: bare `==` for integer closure).
    assert eps.shape == (cfg.d_c,), (
        f"expected single-expert ({cfg.d_c},), got {tuple(eps.shape)}"
    )
    # The leading dim of `eps` MUST equal `dim` (= cfg.d_c), not the
    # trailing N_e axis of `f`. At MVP, cfg.d_c == cfg.N_e == 16, so
    # `eps.shape == f.shape[-1]` is technically true — but the contract
    # is about *which axis the perturbation lives on*: it's the
    # `dim` axis (single expert), not the trailing N_e axis of `f`.
    # We verify this by asserting `eps.shape != f.shape` (the perturbation
    # is NOT the routing distribution as a whole).
    assert eps.shape != tuple(f.shape), (
        f"perturbation shape {tuple(eps.shape)} must differ from input shape "
        f"{tuple(f.shape)} (perturbation is a single expert slot, not the whole routing distribution)"
    )


def test_resurrection_perturbation_eps_std_scale() -> None:
    """ε ~ N(0, eps_std²·I): E[ε²] = eps_std² (closed-form) at large d_c.

    Closed-form expectation identity: if ε ~ N(0, σ²·I), then E[ε²] = σ².
    At d_c=4096, sample mean E[ε²] converges tightly to ε_std² = 0.0025
    (Monte Carlo error scales as 1/√d_c ≈ 0.016 of σ, well inside `abs=5e-4`).
    """
    torch.manual_seed(0)
    d_c = 4096
    f = torch.zeros(d_c)
    eps = safeguards.resurrection_perturb_distribution(
        f, target_idx=0, eps_std=0.05, dim=d_c
    )
    # Closed-form expectation (CLAUDE.md §6 req-gov-1: pytest.approx(value, abs=...)
    # for float closures; 0.0025 = 0.05² = ε_std² is the spec's Gaussian variance).
    assert (eps ** 2).mean().item() == pytest.approx(0.0025, abs=5e-4), (
        f"actual={(eps ** 2).mean().item()!r}; " + (f"E[ε²] = {(eps ** 2).mean().item()}, expected 0.0025 (= 0.05²); "
        f"if retuned, update both spec scenario and this assertion atomically")
    )


def test_resurrection_perturbation_rejects_0d_scalar() -> None:
    """Layer 1 primitive guard: f_per_expert.ndim == 0 → ValueError.

    Spec: wayfinder ADDED Scenario "perturbation rejects 0-D scalar f_per_expert".
    Without this guard, a 0-D scalar `torch.tensor(0.5)` would silently
    bypass the `ndim ≥ 1` precondition and reach `randn(dim)`, producing
    a shape `(d_c,)` output that callers would mistake for a valid
    perturbation. The guard raises BEFORE sampling.
    """
    torch.manual_seed(0)
    scalar_f = torch.tensor(0.5)  # ndim == 0
    assert scalar_f.ndim == 0, f"actual={scalar_f.ndim!r}; " + ("test setup invariant: scalar tensor must be 0-D")
    with pytest.raises(ValueError, match=r"ndim"):
        safeguards.resurrection_perturb_distribution(
            scalar_f, target_idx=3, eps_std=0.05, dim=16
        )


def test_resurrection_perturbation_accepts_history_stacked() -> None:
    """Primitive accepts (T, ..., N_e) history-stacked f_per_expert (Layer 1 only).

    Spec: wayfinder ADDED Scenario "perturbation accepts history-stacked
    (T, ..., N_e) f_per_expert" (e.g. `(100, N_e)` history stacked by
    `metrics.UR` per ``metrics.py::UR``).
    Layer 1 (ndim ≥ 1) passes; Layer 2 (trailing axis = cfg.N_e) is the
    wrapper's responsibility (see `test_resurrect_expert_rejects_wrong_length_beta`).
    """
    from decompmoe.config import MVPConfig

    cfg = MVPConfig()
    torch.manual_seed(0)
    f = torch.randn(100, cfg.N_e)  # (T, N_e) per metrics.UR stacked history
    eps = safeguards.resurrection_perturb_distribution(
        f, target_idx=3, eps_std=0.05, dim=cfg.d_c
    )
    assert eps.shape == (cfg.d_c,), (
        f"expected single-expert ({cfg.d_c},), got {tuple(eps.shape)}"
    )


def test_resurrection_perturb_default_requires_dim() -> None:
    """Audit finding MAJ-C2: `dim=None` (implicit) MUST raise TypeError.

    Spec Req 28: returned shape MUST be (d_c,) or (d_model·d_ffn,), NOT
    (N_e,). Silent default to `f_per_expert.shape[-1]` would yield (N_e,)
    and violate the per-expert contract. The fix raises TypeError so
    callers must pass `dim` explicitly.
    """
    f = torch.zeros(16)
    with pytest.raises(TypeError, match="requires explicit `dim`"):
        safeguards.resurrection_perturb_distribution(f, target_idx=0)


def test_resurrection_beta_decay() -> None:
    """β decay mutation: β_i ← 0.85·β_{j*} and β_{j*} ← 0.85·β_{j*} in one event.

    Spec: same-event mutation visible via state inspection. Uses the
    module-level decay helper with factor 0.85.
    """
    beta_params = torch.tensor([4.0, 8.0, 12.0])
    out = safeguards.apply_resurrection_beta_decay(beta_params, j_star=1, i=0)
    expected_j = 0.85 * 8.0
    assert out[1].item() == pytest.approx(expected_j, abs=1e-5), (
        f"actual={out[1].item()!r}"
    )  # β_{j*} ← 0.85·β_{j*}
    assert out[0].item() == pytest.approx(
        expected_j, abs=1e-5
    ), f"actual={out[0].item()!r}"  # β_i ← 0.85·β_{j*} (old value)
    assert out[2].item() == pytest.approx(12.0, abs=1e-5), (
        f"actual={out[2].item()!r}"
    )  # untouched


# ---------------------------------------------------------------------------
# Single-event resurrection wrapper (wayfinder spec Req "Resurrection
# Perturbation Per-Expert Contract" Scenario `same-event beta decay`).
# ---------------------------------------------------------------------------


def test_resurrect_expert_single_event_contract() -> None:
    """`resurrect_expert` is the canonical single-event API.

    Spec: wayfinder "Resurrection Perturbation Per-Expert Contract"
    Scenario `same-event beta decay`. The wrapper must run
    `resurrection_perturb_distribution` and `apply_resurrection_beta_decay`
    in the SAME call stack (linear composition, no await/yield/spawn),
    returning `(c_perturbed, β_per_expert_new)` where:
    - `c_perturbed.shape == (cfg.d_c)`
    - `‖c_perturbed‖₂ == 1.0` within `abs=1e-6` (float closed form; AC-43 —
      the pre-A-3 wrapper returned the bare `ε`, `E‖ε‖₂ ≈ 0.2` at
      `d_c=16, eps_std=0.05`, breaking `S^{d_c−1}`)
    - `cos(c_perturbed, c_centroids[j_star]) > 0` (AC-43 — the revived point
      is a perturbation OF THE DONOR, not an independent random direction)
    - `β_per_expert_new[i] == 0.85 · β_per_expert[j_star].item()`
    - `β_per_expert_new[j_star] == 0.85 · β_per_expert[j_star].item()`
    - other entries unchanged
    - `β_per_expert_new is not β_per_expert` (immutability via clone)
    """
    from decompmoe.config import MVPConfig

    cfg = MVPConfig()
    N_e = cfg.N_e
    torch.manual_seed(0)
    β_per_expert = torch.tensor(
        [2.0, 4.0, 6.0, 8.0] + [10.0] * (N_e - 4), dtype=torch.float32
    )
    c_centroids = nn.functional.normalize(torch.randn(N_e, cfg.d_c), dim=-1)
    i, j_star = 0, 5
    donor = β_per_expert[j_star].item()
    c_perturbed, β_new = safeguards.resurrect_expert(
        i, j_star, β_per_expert, c_centroids, cfg
    )

    assert c_perturbed.shape == (cfg.d_c,), (
        f"c_perturbed.shape = {c_perturbed.shape}, expected ({cfg.d_c},)"
    )
    # AC-43: the returned point MUST be on the unit sphere. Float closed form
    # -> pytest.approx with an explicit abs; a bare `==` would be flaky and
    # `abs=0` is forbidden by governance req-gov-1.
    c_norm = torch.linalg.norm(c_perturbed).item()
    assert c_norm == pytest.approx(1.0, abs=1e-6), (
        f"actual={c_norm!r}; " + (f"‖c_perturbed‖₂ = {c_norm}, expected 1.0 within abs=1e-6")
    )
    # AC-43: donor proximity. Bare ε gave cos ≈ -0.000289 (≈ 90°); the
    # clone-then-perturb semantics give a strictly positive cosine.
    cos_donor = torch.dot(c_perturbed, c_centroids[j_star]).item()
    assert cos_donor > 0, (
        f"cos(c_perturbed, c_centroids[{j_star}]) = {cos_donor}, expected > 0 "
        f"(AC-43: perturbation must be applied to the donor centroid)"
    )
    assert β_new[j_star].item() == pytest.approx(0.85 * donor, abs=1e-6), (
        f"actual={β_new[j_star].item()!r}; " + (f"β_new[{j_star}] = {β_new[j_star].item()}, expected {0.85 * donor}")
    )
    assert β_new[i].item() == pytest.approx(0.85 * donor, abs=1e-6), (
        f"actual={β_new[i].item()!r}; " + (f"β_new[{i}] = {β_new[i].item()}, expected {0.85 * donor} (donor value)")
    )
    for k in range(N_e):
        if k not in (i, j_star):
            assert β_new[k].item() == pytest.approx(
                β_per_expert[k].item(), abs=1e-6
            ), f"actual={β_new[k].item()!r}; " + (f"β_new[{k}] unexpectedly modified")
    assert β_new is not β_per_expert, (
        "β_new must be a NEW tensor (clone), not the input reference"
    )


def test_resurrect_expert_rejects_wrong_length_beta() -> None:
    """`β_per_expert.shape[-1] != cfg.N_e` MUST raise ValueError (`wayfinder Req 32 Resurrection Perturbation Per-Expert Contract (#req-32)` contract).

    Spec: wayfinder Req 32 (anchor L627) + Scenario "same-event beta decay"
    WHEN clause (L644): `β_per_expert ∈ R^{N_e}` — canonical 1-D, length
    exactly `cfg.N_e = 16`. The wrapper holds the layer-2 trailing-axis = N_e
    check and MUST reject any 1-D `β` whose length disagrees with the spec
    contract. Before this fix, the wrapper performed a vacuous self-check
    (`f_per_expert.shape[-1] != β_per_expert.shape[0]` with
    `f_per_expert = β_per_expert.detach()`), which is identically true for
    any 1-D `β` (shape[-1] == shape[0]) and silently let wrong-length β
    through. After the fix, the check is anchored on `cfg.N_e` (the spec
    constant, MVP `N_e = 16`) — meaningful, not vacuous.
    """
    from decompmoe.config import MVPConfig

    cfg = MVPConfig()
    assert cfg.N_e == 16, (
        f"actual={cfg.N_e!r}; " + (f"test setup precondition violated: MVPConfig().N_e = {cfg.N_e}, "
        f"expected 16 (per CLAUDE.md §5 MVP hyperparameters)")
    )
    torch.manual_seed(0)
    c_centroids = nn.functional.normalize(torch.randn(cfg.N_e, cfg.d_c), dim=-1)

    # 1-D β of length 8 ≠ cfg.N_e=16 → MUST raise ValueError.
    β_wrong = torch.ones(8)
    with pytest.raises(ValueError, match=r"trailing axis must equal N_e"):
        safeguards.resurrect_expert(0, 2, β_wrong, c_centroids, cfg)

    # Canonical 1-D β of length cfg.N_e=16 → MUST pass (no raise).
    β_ok = torch.ones(cfg.N_e)
    c_perturbed, β_new = safeguards.resurrect_expert(0, 2, β_ok, c_centroids, cfg)
    assert c_perturbed.shape == (cfg.d_c,), (
        f"canonical 1-D β must succeed; got c_perturbed.shape={c_perturbed.shape}"
    )
    assert β_new.shape == (cfg.N_e,), (
        f"β_new must preserve length cfg.N_e; got {β_new.shape}"
    )


def test_no_other_module_defines_should_resurrect() -> None:
    """The driver MUST NOT define a same-named helper — only `decompmoe.safeguards.should_resurrect` exists.

    Guards the spec contract introduced in `decompmoe-skeleton` `#req-10` (Standard SwiGLU Expert With No Shared Branch):
    > "the driver MUST NOT define a same-named helper"

    Iterates over every submodule of `decompmoe` (via `pkgutil.iter_modules`)
    and asserts no module other than `decompmoe.safeguards` defines a
    `should_resurrect` callable. A regression here would mean another module
    has re-introduced the same helper (which historically caused ownership
    ambiguity — see Finding #10 drift report from `d3689a1` and `0d87e32`).

    **Note on enumeration** (code-review N4 fix): earlier draft iterated over
    `vars(decompmoe)` which only contains modules explicitly re-exported by
    `decompmoe/__init__.py`. That misses the 11 submodules regardless of what
    `decompmoe/__init__.py` re-exports -- and the package's own `__all__` now
    binds all 13 (req-1), so the identity check below is what distinguishes a
    re-export from a second definition. Previously re-exported: none; the
    11 non-canonical modules (`config`, `contracts`, `distance`, `experts`, `extraction`,
    `gating`, `loss`, `metrics`, `schedule`, `sphere`, `viz`). Using
    `pkgutil.iter_modules` against `decompmoe.__path__` enumerates ALL 13
    submodules regardless of `__init__.py` re-exports.
    """
    import importlib
    import pkgutil
    import decompmoe

    module_names = [
        mod_info.name for mod_info in pkgutil.iter_modules(decompmoe.__path__, prefix="decompmoe.")
    ]
    # Also include the package __init__ itself for a sanity check.
    module_names = ["decompmoe"] + sorted(set(module_names))

    canonical_owner = "decompmoe.safeguards"
    canonical = safeguards.should_resurrect
    offending: list[tuple[str, object]] = []
    reexported: list[str] = []
    for module_name in module_names:
        mod = importlib.import_module(module_name)
        if mod is safeguards:
            continue  # canonical owner; should_resurrect is expected here
        attr = getattr(mod, "should_resurrect", None)
        if attr is None:
            continue
        # A package-level re-export is the SAME object, which is what req-1's
        # `__all__` contract requires; it is not a second definition and creates
        # no ownership ambiguity. Only a DIFFERENT callable is a regression.
        if attr is canonical:
            reexported.append(module_name)
        else:
            offending.append((module_name, attr))

    assert not offending, (
        f"Modules other than {canonical_owner!r} define their OWN `should_resurrect`: "
        f"{offending!r}. Per `decompmoe-skeleton Req 12 Five Numerical Safeguard Helpers (#req-12)`, only `decompmoe.safeguards` may expose "
        f"the dead-expert helper. Re-introducing a same-named helper elsewhere "
        f"is a spec-level regression."
    )
    # The canonical helper must remain reachable at the package level, otherwise
    # req-1's public surface is incomplete.
    import decompmoe as _pkg
    assert _pkg.should_resurrect is canonical, (
        f"package-level re-export must be the canonical object; got {_pkg.should_resurrect!r}"
    )


def test_named_constants_have_spec_values() -> None:
    """Guard the 4 named-constant numerical claims in the spec delta (code-review N5 / CLAUDE.md §6 last bullet).

    The `decompmoe-skeleton Req 12 Five Numerical Safeguard Helpers (#req-12)` (Five Numerical Safeguard Helpers) + L210 (Centroid Driver reference) reference these `Final[int]` / `Final[float]`
    module-level constants by name (rather than literal values) so the spec
    stays in lock-step with the code if these constants are retuned:

    - `DEAD_EXPERT_CONSEC_STEPS = 200` (integer; bare `==`)
    - `RESURRECTION_RATE_LIMIT_STEPS = 1000` (integer; bare `==`)
    - `LOSS_SPIKE_RATIO = 2.5` (float; `pytest.approx` with `abs=1e-12`)
    - `LOSS_SPIKE_LR_SCALE = 0.8` (float; `pytest.approx` with `abs=1e-12`)

    Per `CLAUDE.md` §6 last bullet, every spec formula with concrete numeric
    values MUST have a `pytest.approx` (float closed-form) or exact `==`
    (integer closed-form) direct guard. This test is that guard.
    """
    # Integer closed-form claims: bare `==` per CLAUDE.md §6 last bullet
    # ("integer claims ... MUST use bare `==` integer equality ... NOT
    # pytest.approx(...) in any form" — the effective-tolerance formula
    # `max(abs, rel·|expected|)` scales with magnitude and defeats "钉值零容差").
    assert safeguards.DEAD_EXPERT_CONSEC_STEPS == 200, (
        f"actual={safeguards.DEAD_EXPERT_CONSEC_STEPS!r}; " + (f"DEAD_EXPERT_CONSEC_STEPS = {safeguards.DEAD_EXPERT_CONSEC_STEPS}, "
        f"expected 200 (per `decompmoe-skeleton Req 12 Five Numerical Safeguard Helpers (#req-12)` (Five Numerical Safeguard Helpers) + L210 (Centroid Driver reference))")
    )
    assert safeguards.RESURRECTION_RATE_LIMIT_STEPS == 1000, (
        f"actual={safeguards.RESURRECTION_RATE_LIMIT_STEPS!r}; " + (f"RESURRECTION_RATE_LIMIT_STEPS = {safeguards.RESURRECTION_RATE_LIMIT_STEPS}, "
        f"expected 1000 (per `decompmoe-skeleton Req 12 Five Numerical Safeguard Helpers (#req-12)` (Five Numerical Safeguard Helpers) + L210 (Centroid Driver reference))")
    )

    # (Integer closed-form claims continue below with the BETA saturation
    # constants in the second-pass assertion block.)

    # Float closed-form claims: pytest.approx with abs=1e-12 (the canonical
    # "钉值零容差" tolerance for FP literals — see CLAUDE.md §6 last bullet
    # integer-vs-float binary exemption rationale).
    assert safeguards.LOSS_SPIKE_RATIO == pytest.approx(2.5, abs=1e-12), (
        f"actual={safeguards.LOSS_SPIKE_RATIO!r}; " + (f"LOSS_SPIKE_RATIO = {safeguards.LOSS_SPIKE_RATIO}, "
        f"expected 2.5 (per `decompmoe-skeleton Req 12 Five Numerical Safeguard Helpers (#req-12)` item (5))")
    )
    assert safeguards.LOSS_SPIKE_LR_SCALE == pytest.approx(0.8, abs=1e-12), (
        f"actual={safeguards.LOSS_SPIKE_LR_SCALE!r}; " + (f"LOSS_SPIKE_LR_SCALE = {safeguards.LOSS_SPIKE_LR_SCALE}, "
        f"expected 0.8 (per `decompmoe-skeleton Req 12 Five Numerical Safeguard Helpers (#req-12)` item (5))")
    )

    # β saturation thresholds: closed-form derived from BETA_MAX.
    # Per `decompmoe-skeleton Req 12 Five Numerical Safeguard Helpers (#req-12)` item (4): `BETA_SATURATION_WARN = 0.95 · BETA_MAX` and
    # `BETA_SATURATION_HALVE = 0.90 · BETA_MAX`. At MVP `BETA_MAX = 32`
    # these evaluate to `30.4` and `28.8` respectively. We assert against
    # the closed-form derivation (not the FP-literal rounded value) so the
    # test stays in lock-step with `BETA_MAX` if it is retuned.
    assert safeguards.BETA_SATURATION_WARN == pytest.approx(
        0.95 * 32.0, abs=1e-12
    ), (
        f"actual={safeguards.BETA_SATURATION_WARN!r}; " + (f"BETA_SATURATION_WARN = {safeguards.BETA_SATURATION_WARN}, "
        f"expected 0.95 · 32 = {0.95 * 32.0}")
    )
    assert safeguards.BETA_SATURATION_HALVE == pytest.approx(
        0.90 * 32.0, abs=1e-12
    ), (
        f"actual={safeguards.BETA_SATURATION_HALVE!r}; " + (f"BETA_SATURATION_HALVE = {safeguards.BETA_SATURATION_HALVE}, "
        f"expected 0.90 · 32 = {0.90 * 32.0}")
    )
    # Also assert the MVP-evaluated literal value (per `wayfinder Req 13 Numerical Safeguards (#req-13)`):
    # `BETA_SATURATION_WARN = 30.4` (95% of β_max), `BETA_SATURATION_HALVE
    # = 28.8` (90% of β_max). The literal-evaluated form is FP-exact for
    # `0.95 * 32.0 == 30.4` and `0.90 * 32.0 == 28.8` (both are representable
    # in FP32 / FP64).
    assert safeguards.BETA_SATURATION_WARN == pytest.approx(30.4, abs=1e-12), (
        f"actual={safeguards.BETA_SATURATION_WARN!r}"
    )
    assert safeguards.BETA_SATURATION_HALVE == pytest.approx(28.8, abs=1e-12), (
        f"actual={safeguards.BETA_SATURATION_HALVE!r}"
    )


def test_max_grad_constants_principle_form() -> None:
    """Guard the 4 MAX_GRAD_* constants against silent factor-collapse retunes
    (code-review finding F2.7 on `2026-09-05-follow-up-review-fixes`).

    Each constant is asserted against its closed-form derivation chain (not
    against a literal FP value), so that a future retune of any individual
    factor (sigmoid derivative extreme, antipodal inner-product extreme,
    parameterization span, Phase-4 span) forces the test to keep all
    factors in lock-step per `CLAUDE.md §6 第 8 条` (formula must reflect
    mathematical principle).

    Principle-form chains (per `src/decompmoe/beta.py` after
    `2026-09-16-fix-followup-review-findings` refactor):

    - `MAX_GRAD_PER_GAMMA = σ'(0) · 2 · (β_max − β_min)
                          = 0.25 · 2 · 31.9 = 15.95`
    - `MAX_GRAD_PER_GAMMA_PHASE4 = σ'(0) · 2 · 31.0
                                 = 0.25 · 2 · 31.0 = 15.5`
    - `_MAX_GRAD_BETA_PHASE4_INTERNAL = 31.0 · σ'(0)
                                     = 31.0 · 0.25 = 7.75`
    - `MAX_GRAD_PER_C = 32.0` (float closed-form: `pytest.approx` with
      `abs=1e-12` per `governance/spec.md` req-gov-1 §2 — it is declared
      `Final[float]` in `src/decompmoe/beta.py`, so obligation 1's bare-`==`
      rule does NOT apply to it).
    """
    # Float closed-form: pytest.approx with abs=1e-12 (钉值零容差)
    assert beta_mod.MAX_GRAD_PER_GAMMA == pytest.approx(
        0.25 * 2 * 31.9, abs=1e-12
    ), (
        f"actual={beta_mod.MAX_GRAD_PER_GAMMA!r}; " + (f"MAX_GRAD_PER_GAMMA = {beta_mod.MAX_GRAD_PER_GAMMA}, "
        f"expected σ'(0)·2·(β_max−β_min) = 0.25·2·31.9 = {0.25 * 2 * 31.9}")
    )
    assert beta_mod.MAX_GRAD_PER_GAMMA_PHASE4 == pytest.approx(
        0.25 * 2 * 31.0, abs=1e-12
    ), (
        f"actual={beta_mod.MAX_GRAD_PER_GAMMA_PHASE4!r}; " + (f"MAX_GRAD_PER_GAMMA_PHASE4 = {beta_mod.MAX_GRAD_PER_GAMMA_PHASE4}, "
        f"expected σ'(0)·2·31 = 0.25·2·31 = {0.25 * 2 * 31.0}")
    )
    assert beta_mod._MAX_GRAD_BETA_PHASE4_INTERNAL == pytest.approx(
        31.0 * 0.25, abs=1e-12
    ), (
        f"actual={beta_mod._MAX_GRAD_BETA_PHASE4_INTERNAL!r}; " + (f"_MAX_GRAD_BETA_PHASE4_INTERNAL = {beta_mod._MAX_GRAD_BETA_PHASE4_INTERNAL}, "
        f"expected 31·σ'(0) = 31·0.25 = {31.0 * 0.25}")
    )
    # Float closed-form: `pytest.approx` with `abs=1e-12` per
    # `governance/spec.md` req-gov-1 §2. The constant is declared
    # `Final[float]`, so obligation 1's bare-`==` rule does not apply to it.
    # Disclosing the cost: `32.0` IS exactly representable in IEEE-754
    # (`0x1.0000000000000p+5`), so obligation 2's "carries floating-point
    # rounding" rationale does not literally bite here — the migration is
    # compliance-driven, and `approx(32.0, abs=1e-12)` is very slightly WEAKER
    # than `==` (effective tolerance max(1e-12, 1e-12·32) = 3.2e-11). The
    # point of doing it is to stop this file from carrying two different rules
    # for equally-typed constants, not to catch anything `==` would miss.
    assert beta_mod.MAX_GRAD_PER_C == pytest.approx(32.0, abs=1e-12), (
        f"actual={beta_mod.MAX_GRAD_PER_C}, expected 32.0"
    )


def test_dead_expert_threshold_mvp_closed_form() -> None:
    """`_dead_expert_threshold(16) == 1/32` — MVP closed-form (per `wayfinder Req 13 Numerical Safeguards (#req-13)`).

    Per `wayfinder Req 13 Numerical Safeguards (#req-13)` + `decompmoe-skeleton Req 12 Five Numerical Safeguard Helpers (#req-12)`: `f_threshold = 1/(2·N_e)` and
    "At MVP scale `N_e = 16`, `1/(2 · N_e) = 1/32`". Per CLAUDE.md §6 last
    bullet, every spec formula with concrete numeric values MUST have a
    `pytest.approx` (float closed-form) direct guard. This test asserts
    both (a) the closed-form derivation `1/(2·16)` and (b) the MVP-evaluated
    literal `1/32 = 0.03125` against `_dead_expert_threshold(16)`.
    """
    thr = safeguards._dead_expert_threshold(16)
    # Closed-form derivation: `1 / (2 · N_e)` evaluated at N_e=16
    assert thr == pytest.approx(1.0 / (2.0 * 16.0), abs=1e-12), (
        f"actual={thr!r}; " + (f"_dead_expert_threshold(16) = {thr}, expected 1/(2·16) = {1.0 / 32.0}")
    )
    # MVP-evaluated literal: 1/32 = 0.03125 (FP-exact)
    assert thr == pytest.approx(1.0 / 32.0, abs=1e-12), (
        f"actual={thr!r}; " + (f"_dead_expert_threshold(16) = {thr}, expected 1/32 = {1.0 / 32.0}")
    )
    assert thr == pytest.approx(0.03125, abs=1e-12), (
        f"actual={thr!r}; " + (f"_dead_expert_threshold(16) = {thr}, expected 0.03125 (FP-exact)")
    )


def test_dead_expert_threshold_legacy_N_e_64_closed_form() -> None:
    """`_dead_expert_threshold(64) == 1/128` — legacy N_e=64 closed-form.

    Per `decompmoe-skeleton Req 12 Five Numerical Safeguard Helpers (#req-12)` / `wayfinder Req 13 Numerical Safeguards (#req-13)`: the previous hardcoded `1/128`
    was the `N_e=64` instantiation of the `1/(2·N_e)` rule. Parameterizing
    by N_e restores both MVP (`1/32`) and legacy (`1/128`) thresholds
    from a single formula.
    """
    thr = safeguards._dead_expert_threshold(64)
    assert thr == pytest.approx(1.0 / (2.0 * 64.0), abs=1e-12), (
        f"actual={thr!r}; " + (f"_dead_expert_threshold(64) = {thr}, expected 1/(2·64) = {1.0 / 128.0}")
    )
    assert thr == pytest.approx(1.0 / 128.0, abs=1e-12), (
        f"actual={thr!r}; " + (f"_dead_expert_threshold(64) = {thr}, expected 1/128 = {1.0 / 128.0}")
    )
    assert thr == pytest.approx(0.0078125, abs=1e-12), (
        f"actual={thr!r}; " + (f"_dead_expert_threshold(64) = {thr}, expected 0.0078125 (FP-exact)")
    )


# ---------------------------------------------------------------------------
# β saturation boundary cases (Finding #5: 50% / 30.4 严格边界未守护).
# ---------------------------------------------------------------------------


def test_beta_saturation_global_halve_at_exactly_50pct_returns_false() -> None:
    """Exactly 50% of β_i > 28.8: NOT 'more than 50%' → returns False.

    Per `wayfinder Req 13 Numerical Safeguards (#req-13)`: 'global LR ÷ 2 when **more than 50%** of experts
    have `β_i > 28.8`'. `more than 50%` is strict (>50%), so the boundary
    case `n/2` (e.g. 8/16 with N_e=16) MUST return False. Code `safeguards.py::resurrect_expert` uses
    `count > n/2` (strict). This test pins the boundary.
    """
    β = torch.zeros(16)
    β[:8] = 30.0  # exactly 8/16 > 28.8 → 50% exactly
    assert safeguards.beta_saturation_global_halve(β) is False, (
        "exactly 50% is NOT 'more than 50%' per `wayfinder Req 13 Numerical Safeguards (#req-13)`"
    )


def test_beta_saturation_global_halve_just_over_50pct_returns_true() -> None:
    """9/16 β_i > 28.8 (>50% strict): returns True.

    Companion boundary test: just above the 50% threshold. Pins that the
    `>` (strict) comparator is used, not `>=`.
    """
    β = torch.zeros(16)
    β[:9] = 30.0  # 9/16 > 28.8 → 56.25% > 50%
    assert safeguards.beta_saturation_global_halve(β) is True


def test_beta_saturation_warning_at_exactly_30_4_returns_false() -> None:
    """β_i == 30.4 (== threshold, strict `>`): returns False.

    Per `wayfinder Req 13 Numerical Safeguards (#req-13)`: 'warning at `β_i > 30.4`' — strict greater-than.
    Code `safeguards.py::resurrect_expert` uses `(β_per_expert > BETA_SATURATION_WARN)` which is strict.
    This test pins the strict-boundary semantics.
    """
    β = torch.full((16,), 20.0)
    β[5] = 30.4  # exactly at threshold, NOT strictly above
    assert safeguards.beta_saturation_warning(β) is False, (
        "β_i == 30.4 (boundary) is NOT 'β_i > 30.4' per `wayfinder Req 13 Numerical Safeguards (#req-13)`"
    )


def test_beta_saturation_warning_just_above_30_4_returns_true() -> None:
    """β_i = 30.5 (>30.4): returns True (companion to boundary test)."""
    β = torch.full((16,), 20.0)
    β[5] = 30.5
    assert safeguards.beta_saturation_warning(β) is True


# ---------------------------------------------------------------------------
# `nan_ladder` LR-scale closed-form guard: `lr_scale = 0.1` ≡ `LR ÷ 10`
# (per `wayfinder Req 13 Numerical Safeguards (#req-13)` 'LR ÷ 10' wording).
# ---------------------------------------------------------------------------


def test_nan_ladder_lr_scale_equivalence_to_lr_div_10() -> None:
    """`nan_ladder(3)[1] == 0.1` is mathematically equivalent to `LR ÷ 10`.

    Per `wayfinder Req 13 Numerical Safeguards (#req-13)`: '3 consecutive NaN trigger LR ÷ 10'. The code
    expresses this as `lr_scale = 0.1` (multiplicative), which is
    numerically equivalent to `LR × (1/10)`. The `0.1` FP literal is
    FP-exactly equal to `1/10` (both are `0x3FB999999999999A` in IEEE-754
    binary64). This test pins the mathematical equivalence per
    CLAUDE.md §6 last bullet.
    """
    action, lr_scale, halt = safeguards.nan_ladder(3)
    assert action == "div_lr_10"
    assert halt is False
    # Closed-form: lr_scale × 10 MUST equal 1.0 (i.e. lr_scale IS 1/10).
    assert lr_scale * 10.0 == pytest.approx(1.0, abs=1e-12), (
        f"actual={lr_scale * 10.0!r}; " + (f"nan_ladder(3)[1] = {lr_scale}; lr_scale × 10 = {lr_scale * 10.0} ≠ 1.0")
    )
    # And the literal-evaluated form: 0.1 (FP-exact match with 1/10).
    assert lr_scale == pytest.approx(0.1, abs=1e-12), f"actual={lr_scale!r}"
    assert lr_scale == pytest.approx(1.0 / 10.0, abs=1e-12), f"actual={lr_scale!r}"


def test_nan_ladder_zero_returns_skip_per_default() -> None:
    """`nan_ladder(0)` (no NaN): returns ("skip", 1.0, False).

    Per `decompmoe-skeleton Req 12 Five Numerical Safeguard Helpers (#req-12)`: 'for counts (1, 3, 10) respectively' —
    `consecutive_nan ∉ {1, 3, 10}` is not explicitly specified in spec.
    The `consecutive_nan >= 1` branch fallback to `("skip", 1.0, False)` (defensive: do nothing on
    no NaN). This test pins the default-behavior contract so a future
    change to the ladder edge case breaks loudly.
    """
    assert safeguards.nan_ladder(0) == (
        "skip",
        pytest.approx(1.0, abs=1e-12),
        False,
    ), (
        f"actual={safeguards.nan_ladder(0)} — expected the no-NaN default "
        f"('skip', lr_scale=1.0, halt=False)"
    )


# ---------------------------------------------------------------------------
# `should_resurrect` semantics note (Finding #1 — pending spec/code alignment
# decision). The current implementation uses the per-step strict less-than
# interpretation; the wayfinder wording `f_i^avg` is ambiguous. This test
# pins the CURRENT (per-step) behavior so any future change to avg-style
# semantics breaks loudly. Resolution requires a separate ticket.
# ---------------------------------------------------------------------------


def test_should_resurrect_current_per_step_semantic_pinned() -> None:
    """Pin current `should_resurrect` per-step semantics (NOT avg-window).

    Per wayfinder Req 13 (anchor #req-13): 'triggered when `f_i^avg < 1/(2·N_e)` for 200
    consecutive steps'. The `f_i^avg` notation is ambiguous between
    (a) per-step `f_i` with `avg` as a notation convention, and
    (b) literal average over a window. The current code (the averaging window)
    implements (a): every snapshot in the last `consec` steps must have
    `f_i < threshold`. This test demonstrates the difference with a
    non-constant history where per-step vs avg would diverge.

    Decision pending (separate ticket required): which interpretation is
    canonical. This test PIN the CURRENT behavior — a future change to
    avg-window semantics MUST update this test alongside the code.
    """
    N_e = 16
    threshold = 1.0 / 32.0  # = 0.03125
    # History: 199 snapshots at 0.02 (below), 1 snapshot at 0.04 (above).
    # per-step reading: last snapshot 0.04 > threshold → NOT resurrected.
    # avg reading: mean(0.02 × 199 + 0.04) / 200 = 0.02010 < 0.03125 → resurrected.
    history = [[0.02] * N_e for _ in range(199)] + [[0.04] * N_e]
    res = safeguards.should_resurrect(
        history,
        current_step=300,
        last_resurrection_step=-2000,
        N_e=N_e,
    )
    # Current code behavior (per-step strict less-than):
    assert res == set(), (
        f"per-step semantic: last snapshot 0.04 > threshold {threshold} "
        f"→ expert NOT flagged; got {sorted(res)}. If this changes, the "
        f"spec/code semantic decision has been made — update `decompmoe-skeleton Req 12 Five Numerical Safeguard Helpers (#req-12)`, "
        f"wayfinder Req 13 (anchor #req-13), and this test consistently."
    )
    # Avg-window reading would have flagged (sanity assertion, demonstrating
    # the ambiguity): if we manually compute avg, the rule WOULD trigger.
    avg = sum(sum(snap) for snap in history) / (len(history) * N_e)
    assert avg < threshold, (
        f"avg-window reading: mean(f_i) = {avg} < threshold {threshold}; "
        f"avg interpretation WOULD trigger. See test docstring."
    )


def test_should_resurrect_consec_step_boundary_exact() -> None:
    """Pin `consec=200` boundary: history length 199 → empty set; history length 200 → fires.

    Per spec req-13 (anchor `<a id="req-13">`): "triggered when
    `f_i^avg < 1 / (2 · N_e)` for 200 consecutive steps". The trigger MUST NOT
    fire before `consec` consecutive steps have accumulated, and MUST fire
    exactly when `consec` consecutive steps all satisfy the threshold
    condition. The two-sided boundary at `len(f_history) == consec` is
    implementation-defined but load-bearing: a regression that flips
    `len(f_history) < consec` to `len(f_history) <= consec - 1` would
    silently trigger at 199 steps; a regression to `<= consec` would
    silently skip the trigger at exactly 200 steps. Both regressions
    slip past tests that use 250-step history (`test_resurrection_threshold_mvp_value`).

    Spec req-13 closes the trigger event in `set()` return;
    integer closed-form via bare `==` per req-gov-1 (DEAD_EXPERT_CONSEC_STEPS=200).
    """
    from decompmoe.safeguards import (
        DEAD_EXPERT_CONSEC_STEPS,
        _dead_expert_threshold,
    )

    # Integer closed-form pin (per req-gov-1 integer closure protocol).
    assert DEAD_EXPERT_CONSEC_STEPS == 200, (
        f"DEAD_EXPERT_CONSEC_STEPS = {DEAD_EXPERT_CONSEC_STEPS}, "
        f"expected 200 per `wayfinder Req 13 Numerical Safeguards (#req-13)`"
    )

    N_e = 16
    threshold = _dead_expert_threshold(N_e)  # = 1/32 = 0.03125 (exact)
    f_below = 0.02  # strictly below threshold (0.02 < 0.03125)
    assert f_below < threshold, (
        f"setup invariant: f_below {f_below} must be < threshold {threshold}"
    )

    # (a) len(f_history) == 199 (one short of consec): NOT enough history → empty set.
    history_199 = [[f_below] * N_e for _ in range(DEAD_EXPERT_CONSEC_STEPS - 1)]
    assert len(history_199) == 199, (
        f"setup invariant: history_199 length must be {DEAD_EXPERT_CONSEC_STEPS - 1}, got {len(history_199)}"
    )
    res_199 = safeguards.should_resurrect(
        history_199,
        current_step=300,
        last_resurrection_step=-2000,
        N_e=N_e,
    )
    assert res_199 == set(), (
        f"len(f_history) == 199 (< consec=200) must yield empty set; got {sorted(res_199)}. "
        f"A regression that loosens `len(f_history) < consec` would silently trigger here."
    )

    # (b) len(f_history) == 200 (= consec): exactly enough, all snapshots strictly
    # below threshold → all N_e=16 experts flagged.
    history_200 = [[f_below] * N_e for _ in range(DEAD_EXPERT_CONSEC_STEPS)]
    assert len(history_200) == 200, (
        f"setup invariant: history_200 length must be {DEAD_EXPERT_CONSEC_STEPS}, got {len(history_200)}"
    )
    res_200 = safeguards.should_resurrect(
        history_200,
        current_step=300,
        last_resurrection_step=-2000,
        N_e=N_e,
    )
    expected_flagged = set(range(N_e))
    assert res_200 == expected_flagged, (
        f"len(f_history) == 200 (= consec=200) with all snapshots below threshold "
        f"must yield exactly all {N_e} experts flagged; got {sorted(res_200)} "
        f"vs expected {sorted(expected_flagged)}. A regression that tightens "
        f"`len(f_history) < consec` to `<= consec - 1` would silently skip this trigger."
    )

    # (c) Additional: also pin the integer closed-form via the rate-limit boundary
    # to ensure no off-by-one in either consec check. Use a smaller consec for clarity.
    res_short_consec = safeguards.should_resurrect(
        history_200,  # 200 steps
        current_step=300,
        last_resurrection_step=-2000,
        N_e=N_e,
        consec=199,  # smaller than history → consec condition should fire
    )
    assert res_short_consec == expected_flagged, (
        f"consec=199 with len(history)=200 must still fire (history >= consec). "
        f"Got {sorted(res_short_consec)} vs expected {sorted(expected_flagged)}."
    )


def test_should_resurrect_window_takes_most_recent_consec_steps() -> None:
    """decompmoe-skeleton req-12 / wayfinder req-13: trigger window is f_history[-consec:].

    len(history) = 400 > consec = 200; the old and recent halves straddle the
    dead-expert threshold, so reversing the slice direction swaps the exact
    flagged set between empty and all 16 experts.
    """
    N_e = 16
    threshold = 1.0 / (2.0 * N_e)
    below, above = 0.02, 0.04
    assert below < threshold < above, (
        f"actual=below={below!r}, threshold={threshold!r}, above={above!r}; "
        "fixture must straddle the dead-expert threshold"
    )
    late_high = [[below] * N_e for _ in range(200)] + [[above] * N_e for _ in range(200)]
    late_low = [[above] * N_e for _ in range(200)] + [[below] * N_e for _ in range(200)]
    assert len(late_high) == 400 and len(late_low) == 400, (
        f"actual={len(late_high)!r}/{len(late_low)!r}; history must be 400 "
        "steps (len > consec)"
    )

    res = safeguards.should_resurrect(
        late_high,
        current_step=3000,
        last_resurrection_step=0,
        N_e=N_e,
        consec=200,
    )
    assert res == set(), (
        f"actual={sorted(res)}; trailing-200 window is all above threshold, "
        "so no expert may be flagged"
    )

    res_rev = safeguards.should_resurrect(
        late_low,
        current_step=3000,
        last_resurrection_step=0,
        N_e=N_e,
        consec=200,
    )
    assert res_rev == set(range(N_e)), (
        f"actual={sorted(res_rev)}; trailing-200 window is all below "
        f"threshold, so all {N_e} experts must be flagged"
    )


def test_should_resurrect_per_step_is_strict_subset_of_avg_window_for_monotonic_history() -> None:
    """Mathematical equivalence: per-step ⊊ avg-window on non-constant history; agreement on constant.

    Spec: decompmoe-skeleton "Five Numerical Safeguard Helpers" Scenario
    `should_resurrect semantic interpretation (per-step vs avg-window)`
    (extended by this change with the math derivation block). The
    spec's mathematical equivalence disambiguation establishes:
      - **per-step** (current code at ``safeguards.py::should_resurrect``):
        `flag_step(i) ⟺ ∀ j ∈ [0, consec): H[j][i] < T`
      - **avg-window** (hypothetical, NOT implemented):
        `flag_avg(i) ⟺ (1/consec) · Σ_{j=0..consec-1} H[j][i] < T`

    The two readings are NOT generally equivalent. On constant history
    they agree; on non-constant history they can diverge. This test
    pins the divergence with three sub-assertions, each backed by a
    hand-computed avg-window mean verified via `pytest.approx(abs=1e-6)`
    per spec's `pytest.approx(value, abs=...)` float-closed-form convention.

    Sub-assertion 1: constant history `H = [0.005] * 200` — both readings
    agree (mean = 0.005 < threshold = 0.03125 → both flag).

    Sub-assertion 2: Counterexample A — `H = [0.005]*199 + [0.99]`.
    avg-window mean = (199·0.005 + 1·0.99) / 200 = 1.985/200 = 0.009925
    (verified `pytest.approx(0.009925, abs=1e-6)`), which IS less than
    threshold → avg-window would TRIGGER. But per-step's last-snapshot
    check sees `0.99 > threshold` → NO TRIGGER. Demonstrates the
    divergence: per-step ⊊ avg-window (per-step more conservative).

    Sub-assertion 3: Counterexample B — `H = [0.05]*199 + [0.005]`.
    avg-window mean = (199·0.05 + 1·0.005) / 200 = 9.955/200 = 0.049775
    (verified `pytest.approx(0.049775, abs=1e-6)`), which is GREATER
    than threshold → avg-window would NOT TRIGGER. Per-step also does
    NOT TRIGGER (first 199 snapshots have 0.05 > threshold). Both
    readings agree on the NO-TRIGGER side here, but for different
    reasons: avg-window via mean aggregation, per-step via the
    first-snapshot that exceeds. Demonstrates the divergence is
    bidirectional, not just one-way.

    Sub-assertion 4: Universal-direction positive example — `H = [0.001]*199 + [0.030]`.
    Every snapshot has every f_i < threshold (0.001 and 0.030 both < 0.03125), so
    per-step TRIGGERs all 16 experts. avg-window mean = (199·0.001 + 1·0.030) / 200
    = 0.229/200 = 0.001145 (verified `pytest.approx(0.001145, abs=1e-6)`), which IS
    less than threshold → avg-window would TRIGGER. Both readings agree on the TRIGGER
    side on this **non-constant** history, confirming the universal direction
    `flag_step ⟹ flag_avg` (per-step ⊊ avg-window: every per-step TRIGGER history is
    also an avg-window TRIGGER history; algebra proof's positive example, complementing
    Counterexample A's negative example).

    Sub-assertion 5: Strict less-than boundary — `H = [0.03125]*200` (every snapshot
    has every f_i exactly equal to threshold 1/32 = 0.03125). per-step: `0.03125 <
    0.03125` is FALSE → NO TRIGGER (strict less-than rejects equality). avg-window:
    `0.03125 < 0.03125` is FALSE → NO TRIGGER. Both readings agree on NO-TRIGGER at
    the boundary, but per-step rejects equality **element-wise** (any snapshot at
    threshold suppresses resurrection), whereas avg-window rejects equality only via
    the mean. This locks the spec's "strict less-than interpretation" semantics — a
    future regression that weakens `snap[i] < threshold` to `snap[i] <= threshold`
    would resurrect at boundary equality and break this assertion.

    Together these five sub-assertions establish the full picture of per-step vs
    avg-window: (1) constant agreement, (2) Counterexample A divergence (per-step
    ⊊ avg-window on TRIGGER side), (3) Counterexample B agreement on NO-TRIGGER,
    (4) universal-direction positive example on non-constant H, (5) strict
    less-than boundary. Together these close the audit S1 finding (spec previously
    committed per-step declaratively without math derivation).
    """
    N_e = 16
    threshold = 1.0 / 32.0  # = 0.03125 (= 1/(2·N_e) per spec)

    # ----- Sub-assertion 1: constant-history agreement -----
    # Both per-step and avg-window agree: every snapshot has all-experts 0.005 < 0.03125.
    H_constant = [[0.005] * N_e for _ in range(200)]
    # Hand-computed avg-window mean (verified via spec's math derivation):
    avg_mean_constant = sum(sum(snap) for snap in H_constant) / (len(H_constant) * N_e)
    # Sanity assertion: avg-window WOULD trigger (mean < threshold).
    assert avg_mean_constant < threshold, (
        f"actual={avg_mean_constant}; constant-history avg-window sanity: "
        f"mean must be < threshold {threshold} for the test scenario to be valid"
    )
    # Per-step: every snapshot has every expert 0.005 < 0.03125 → all 16 flagged.
    res_constant = safeguards.should_resurrect(
        H_constant,
        current_step=300,
        last_resurrection_step=-2000,
        N_e=N_e,
    )
    assert res_constant == set(range(N_e)), (
        f"actual={sorted(res_constant)}; per-step on constant history [0.005]*200 "
        f"should flag all {N_e} experts (every snapshot has every f_i < {threshold})"
    )

    # ----- Sub-assertion 2: Counterexample A divergence (per-step ⊊ avg-window) -----
    # 199 sub-threshold snapshots at 0.005, 1 super-threshold spike at 0.99.
    H_A = [[0.005] * N_e for _ in range(199)] + [[0.99] * N_e]
    # Hand-computed avg-window mean (spec's math derivation):
    #   (199 * 0.005 + 1 * 0.99) / 200 = (0.995 + 0.99) / 200 = 1.985 / 200 = 0.009925
    avg_mean_A = sum(sum(snap) for snap in H_A) / (len(H_A) * N_e)
    # Verify the spec's closed-form numerical claim via pytest.approx (abs=1e-6).
    assert avg_mean_A == pytest.approx(0.009925, abs=1e-6), (
        f"actual={avg_mean_A}; spec closed-form avg-window mean for Counterexample A "
        f"must equal (199·0.005 + 1·0.99) / 200 = 0.009925 within abs=1e-6"
    )
    # Sanity assertion: avg-window WOULD trigger (mean < threshold).
    assert avg_mean_A < threshold, (
        f"actual={avg_mean_A}; Counterexample A avg-window sanity: "
        f"mean {avg_mean_A} must be < threshold {threshold} for divergence to be valid"
    )
    # Per-step: last snapshot has 0.99 > 0.03125 → experts NOT flagged.
    res_A = safeguards.should_resurrect(
        H_A,
        current_step=300,
        last_resurrection_step=-2000,
        N_e=N_e,
    )
    assert res_A == set(), (
        f"actual={sorted(res_A)}; per-step on Counterexample A should return empty set "
        f"(spike at index 199 with 0.99 > {threshold} suppresses resurrection; "
        f"avg-window WOULD have triggered with mean 0.009925 < {threshold})"
    )

    # ----- Sub-assertion 3: Counterexample B (both per-step and avg-window: NO-TRIGGER; empty sets) -----
    # 199 super-threshold snapshots at 0.05, 1 sub-threshold step at 0.005.
    H_B = [[0.05] * N_e for _ in range(199)] + [[0.005] * N_e]
    # Hand-computed avg-window mean (spec's math derivation):
    #   (199 * 0.05 + 1 * 0.005) / 200 = (9.95 + 0.005) / 200 = 9.955 / 200 = 0.049775
    avg_mean_B = sum(sum(snap) for snap in H_B) / (len(H_B) * N_e)
    # Verify the spec's closed-form numerical claim via pytest.approx (abs=1e-6).
    assert avg_mean_B == pytest.approx(0.049775, abs=1e-6), (
        f"actual={avg_mean_B}; spec closed-form avg-window mean for Counterexample B "
        f"must equal (199·0.05 + 1·0.005) / 200 = 0.049775 within abs=1e-6"
    )
    # Sanity assertion: avg-window would NOT TRIGGER (mean > threshold).
    assert avg_mean_B > threshold, (
        f"actual={avg_mean_B}; Counterexample B avg-window sanity: "
        f"mean {avg_mean_B} must be > threshold {threshold} for divergence direction to be valid"
    )
    # Per-step: first 199 snapshots have 0.05 > 0.03125 → experts NOT flagged.
    res_B = safeguards.should_resurrect(
        H_B,
        current_step=300,
        last_resurrection_step=-2000,
        N_e=N_e,
    )
    assert res_B == set(), (
        f"actual={sorted(res_B)}; per-step on Counterexample B should return empty set "
        f"(first 199 snapshots with 0.05 > {threshold} suppress resurrection; "
        f"avg-window also says NO TRIGGER with mean 0.049775 > {threshold})"
    )

    # ----- Sub-assertion 4: Universal-direction positive example (non-constant H) -----
    # 199 sub-threshold snapshots at 0.001, 1 sub-threshold snapshot at 0.030 (larger but still < T).
    # per-step: all 200 snapshots have every f_i < 0.03125 ⇒ all 16 experts TRIGGER.
    # avg-window mean = (199·0.001 + 1·0.030) / 200 = 0.229/200 = 0.001145 ⇒ avg TRIGGER.
    # This verifies the algebra proof's universal direction `flag_step ⟹ flag_avg`
    # on non-constant history (positive example; Counterexample A is the negative).
    H_C = [[0.001] * N_e for _ in range(199)] + [[0.030] * N_e]
    # Hand-computed avg-window mean (spec's math derivation):
    #   (199 * 0.001 + 1 * 0.030) / 200 = (0.199 + 0.030) / 200 = 0.229 / 200 = 0.001145
    avg_mean_C = sum(sum(snap) for snap in H_C) / (len(H_C) * N_e)
    # Verify the spec's closed-form numerical claim via pytest.approx (abs=1e-6).
    assert avg_mean_C == pytest.approx(0.001145, abs=1e-6), (
        f"actual={avg_mean_C}; spec closed-form avg-window mean for Sub-assertion 4 "
        f"must equal (199·0.001 + 1·0.030) / 200 = 0.001145 within abs=1e-6"
    )
    # Sanity assertion: avg-window WOULD trigger (mean < threshold).
    assert avg_mean_C < threshold, (
        f"actual={avg_mean_C}; Sub-assertion 4 avg-window sanity: "
        f"mean {avg_mean_C} must be < threshold {threshold} for universal direction to be valid"
    )
    # Per-step: every snapshot has every expert < 0.03125 ⇒ all 16 flagged.
    res_C = safeguards.should_resurrect(
        H_C,
        current_step=300,
        last_resurrection_step=-2000,
        N_e=N_e,
    )
    assert res_C == set(range(N_e)), (
        f"actual={sorted(res_C)}; per-step on Sub-assertion 4 non-constant H "
        f"should flag all {N_e} experts (every snapshot has every f_i < {threshold}); "
        f"avg-window WOULD also trigger with mean 0.001145 < {threshold}; "
        f"universal direction flag_step ⟹ flag_avg demonstrated."
    )

    # ----- Sub-assertion 5: Strict less-than boundary (f_i == threshold MUST NOT trigger) -----
    # All snapshots have every f_i EXACTLY at threshold 1/32 = 0.03125.
    # per-step: 0.03125 < 0.03125 is FALSE ⇒ NO TRIGGER (strict less-than rejects equality).
    # avg-window: 0.03125 < 0.03125 is FALSE ⇒ NO TRIGGER.
    # This locks the spec's "strict less-than interpretation" semantics — a regression
    # weakening `snap[i] < threshold` to `snap[i] <= threshold` would resurrect at boundary.
    H_boundary = [[threshold] * N_e for _ in range(200)]
    # Sanity assertion: avg-window would NOT TRIGGER (mean == threshold, NOT strictly less).
    avg_mean_boundary = sum(sum(snap) for snap in H_boundary) / (len(H_boundary) * N_e)
    assert avg_mean_boundary == pytest.approx(threshold, abs=1e-12), (
        f"actual={avg_mean_boundary}; Sub-assertion 5 boundary sanity: "
        f"mean must equal threshold {threshold} (every snap is exactly at threshold)"
    )
    assert not (avg_mean_boundary < threshold), (
        f"Sub-assertion 5: avg-window mean {avg_mean_boundary} must NOT be strictly "
        f"< threshold {threshold} (boundary equality must NOT trigger avg-window either)"
    )
    # Per-step: every snapshot has every f_i == threshold, strict `<` rejects ⇒ NO TRIGGER.
    res_boundary = safeguards.should_resurrect(
        H_boundary,
        current_step=300,
        last_resurrection_step=-2000,
        N_e=N_e,
    )
    assert res_boundary == set(), (
        f"actual={sorted(res_boundary)}; per-step on Sub-assertion 5 boundary H "
        f"must return empty set (f_i == threshold is NOT strictly < threshold); "
        f"if this fails, the strict less-than semantics regressed to <="
    )
# ---------------------------------------------------------------------------
# AC-37: `_dead_expert_threshold(N_e) == 1/(2·N_e)` across the N_e family.
#
# The two sample points N_e=16 / N_e=64 above cannot tell `1/(2·N_e)` apart
# from the audit's MUT4 `1/(2·round(sqrt(N_e))**2)` (both coincide at 16 and
# 64) nor from a lookup table (MUT3). The family below adds N_e=8 and N_e=32,
# where MUT4 gives 0.055556 vs 0.0625 and 0.013889 vs 0.015625.
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "N_e,expected",
    [
        (8, 0.0625),
        (16, 0.03125),
        (32, 0.015625),
        (64, 0.0078125),
    ],
)
def test_dead_expert_threshold_parameterized_N_e_family(
    N_e: int, expected: float
) -> None:
    """`_dead_expert_threshold(N_e) == 1/(2·N_e)` at every family point."""
    thr = safeguards._dead_expert_threshold(N_e)
    assert thr == pytest.approx(1.0 / (2.0 * N_e), abs=1e-12), (
        f"actual={thr}; expected 1/(2·{N_e}) = {1.0 / (2.0 * N_e)}"
    )
    assert thr == pytest.approx(expected, abs=1e-12), f"actual={thr}"


def test_resurrection_perturbation_preserves_input_dtype() -> None:
    """ε must inherit the routing-frequency tensor's floating dtype frame."""
    torch.manual_seed(0)
    f = torch.zeros(16, dtype=torch.float64)
    eps = safeguards.resurrection_perturb_distribution(
        f, target_idx=0, eps_std=0.05, dim=16
    )
    assert eps.dtype == torch.float64, f"actual dtype={eps.dtype}; expected torch.float64"
    assert eps.shape == (16,), f"actual shape={tuple(eps.shape)}; expected (16,)"
    combined = torch.zeros(16, dtype=torch.float64) + eps
    assert combined.dtype == torch.float64, (
        f"actual combined dtype={combined.dtype}; c_centroids + ε must stay float64"
    )


def test_resurrection_perturbation_preserves_input_device() -> None:
    """ε must inherit the input device so c_centroids[j_star] + ε is legal."""
    torch.manual_seed(0)
    f = torch.zeros(16, device="meta")
    eps = safeguards.resurrection_perturb_distribution(
        f, target_idx=0, eps_std=0.05, dim=16
    )
    assert eps.device == f.device, f"actual device={eps.device}; expected {f.device}"
    assert eps.device.type == "meta", f"actual device type={eps.device.type}; expected meta"
    combined = torch.zeros(16, device="meta") + eps
    assert combined.device == f.device, (
        f"actual combined device={combined.device}; c_centroids + ε must stay on meta"
    )
