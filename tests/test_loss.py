"""Tests for `decompmoe.loss`: L_CE + α·L_lb + λ(t)·L_sep.

ST-09 / Req 12 — α = 0.01 (Switch-style); λ(t) staged schedule.
"""

from __future__ import annotations

import inspect
import math
from pathlib import Path

import pytest
import torch

from decompmoe import loss as loss_mod


def test_load_balance_alpha_fixed() -> None:
    """α == 0.01 (Switch-style) AND closed forms: uniform f = P = 1/16 →
    L_lb_raw == 1.0 and L_lb == 0.01 exact.

    Spec: skeleton "Loss Composition With Staged Lambda", Scenario
    "Alpha pinned to 0.01":
    L_lb_raw = N_e · Σ_i f_i·P_i = 16 · 16 · (1/16)² = 1.0.
    """
    torch.manual_seed(0)
    B, N, V, N_e = 1, 1, 100, 16
    task_logits = torch.randn(B, N, V)
    targets = torch.randint(0, V, (B, N))
    f = torch.full((B, N, N_e), 1.0 / N_e)
    p = torch.full((B, N, N_e), 1.0 / N_e)
    c = torch.nn.functional.normalize(torch.randn(N_e, 16), dim=-1)
    parts = loss_mod.L_total(task_logits, targets, f, p, c, phase=1, step=1_000)
    assert parts.L_lb_raw.item() == pytest.approx(1.0, abs=1e-6), (
        f"actual={parts.L_lb_raw.item()}; L_lb_raw(uniform) expected 1.0"
    )
    assert parts.L_lb.item() == pytest.approx(0.01, abs=1e-8), (
        f"actual={parts.L_lb.item()}; L_lb = α · 1.0 must equal 0.01"
    )


def test_lb_gradient_flows_through_P_i() -> None:
    """`∂L_lb/∂P_i ≠ 0` AND `∂L_lb/∂f_i ≡ 0` (wayfinder Req 12 invariant).

    Spec: skeleton "Loss Composition With Staged Lambda" Scenario
    `L_lb gradient flows through P_i only`. Verifies the spec-mandated
    double-factor closed form `L_lb = α · N_e · Σ f.detach() · P`:
      - P_i path is differentiable (gradient flows back into logit chain)
      - f_i path is blocked by `.detach()`

    Closed-form guard: under uniform routing `f = P = 1/N_e`, the spec
    closed form gives
      - `L_lb_raw = N_e · Σ (1/N_e) · (1/N_e) = 1.0`
      - `L_lb = α · L_lb_raw = 0.01 · 1.0 = 0.01` (`α = 0.01` Switch-style)
      - `∂L_lb / ∂P[b,n,i] = α · N_e · f_det_i / (B·N)`
        = `0.01 · 16 · (1/16) / (1·4) = 0.0025` for the chosen (B=1, N=4) setup.
        (Each entry is constant per i; the `α`, `N_e`, and `(B·N)` scaling
        factors are all essential — dropping α would silently raise the
        gradient to 0.25, dropping N_e would silently reduce it to α/(BN),
        and the per-(B,N) entry aggregation is what brings the per-(b,n,i)
        gradient below the per-i gradient.)
    This guards against silent zero-grad regressions and against any future
    refactor that drops either the `α` Switch-style weight or the `N_e`
    scaling factor or weakens the `f.detach()` barrier.
    """
    torch.manual_seed(0)
    B, N, N_e = 1, 4, 16  # MVP N_e=16 per CLAUDE.md §5 MVP hyperparameters
    f_uniform = torch.nn.Parameter(torch.full((B, N, N_e), 1.0 / N_e))
    p_uniform = torch.nn.Parameter(torch.full((B, N, N_e), 1.0 / N_e))
    task_logits = torch.randn(B, N, 32)
    targets = torch.randint(0, 32, (B, N))
    c = torch.nn.functional.normalize(torch.randn(N_e, 16), dim=-1)
    parts = loss_mod.L_total(task_logits, targets, f_uniform, p_uniform, c, phase=1, step=1_000)
    # Closed-form guard on the forward value (spec Req 11: α=0.01 pinned).
    assert parts.L_lb.item() == pytest.approx(0.01, abs=1e-6), (
        f"actual={parts.L_lb.item()}; expected α · 1.0 = 0.01 per "
        f"spec closed form α · N_e · Σ (1/N_e) · (1/N_e)"
    )
    grad_p = torch.autograd.grad(parts.L_lb, p_uniform, retain_graph=True)[0]
    # f MUST be detached inside L_total (spec contract); if f were used in the
    # autograd graph, ∂L_lb/∂f would be a non-None tensor (zero or nonzero).
    # The spec-mandated behavior: grad_f is exactly None (= f not in graph).
    # If a future change routes f through the graph (even if grad is numerically
    # zero), this assertion catches it.
    grad_f = torch.autograd.grad(parts.L_lb, f_uniform, retain_graph=True, allow_unused=True)[0]
    assert grad_f is None, (
        "∂L_lb/∂f_i must be detached (f not in graph); "
        f"got grad_f with shape {tuple(grad_f.shape) if grad_f is not None else 'None'}"
    )
    # Closed-form guard on ∂L_lb/∂P[b,n,i]: under uniform routing, every entry
    # equals `α · N_e · f_det_i / (B·N) = 0.01 · 16 · (1/16) / 4 = 0.0025`.
    expected_grad = 0.01 * N_e * (1.0 / N_e) / (B * N)  # = α / (B·N) = 0.0025
    assert torch.isfinite(grad_p).all()
    assert torch.allclose(grad_p, torch.full_like(grad_p, expected_grad), atol=1e-6, rtol=0.0), (
        f"∂L_lb/∂P[b,n,i] under uniform f=P=1/{N_e} must equal "
        f"α · N_e · f_det_i / (B·N) = {expected_grad} element-wise; "
        f"got min={grad_p.min().item():.3e}, max={grad_p.max().item():.3e}"
    )


def test_lb_uses_detached_fractions() -> None:
    """L_lb must use `f_per_expert.detach()` specifically — AST scan checks
    the variable name AND the call, not any generic `.detach()` occurrence.

    Per CLAUDE.md §6 第 8 条: a test named "uses detached fractions" must
    fail if the SPECIFIC contract `f_det = f_per_expert.detach()` is missing
    or replaced with something semantically equivalent-but-different.
    """
    import ast as _ast

    src = inspect.getsource(loss_mod)
    tree = _ast.parse(src)

    # 1. Find any Assign where the target is `f_det` and RHS is
    #    `f_per_expert.detach()` — SPECIFIC contract.
    specific_detach = False
    for node in _ast.walk(tree):
        if isinstance(node, _ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, _ast.Name) and tgt.id == "f_det":
                    rhs = node.value
                    if (
                        isinstance(rhs, _ast.Call)
                        and isinstance(rhs.func, _ast.Attribute)
                        and rhs.func.attr == "detach"
                        and isinstance(rhs.func.value, _ast.Name)
                        and rhs.func.value.id == "f_per_expert"
                    ):
                        specific_detach = True
    assert specific_detach, (
        "loss.py must contain `f_det = f_per_expert.detach()` for L_lb"
    )

    # 2. The L_lb computation must reference `f_det` (the detached alias),
    #    NOT the raw `f_per_expert`. Slice the source to assert presence.
    #    (Implementation may compute L_lb anywhere; we check that f_det
    #    appears as a name binding/use after the assignment.)
    src_loss_block = src[src.index("f_det") :] if "f_det" in src else ""
    assert "f_det" in src_loss_block and "f_det.mean" in src_loss_block, (
        "L_lb must consume `f_det` (not raw f_per_expert)"
    )


def test_lambda_zero_phases_0_through_3() -> None:
    """For phase ∈ {0, 1, 2, 3}, λ(t) == 0 ⇒ L_sep contribution is 0."""
    torch.manual_seed(0)
    B, N, V, N_e = 2, 4, 100, 16
    task_logits = torch.randn(B, N, V)
    targets = torch.randint(0, V, (B, N))
    f = torch.softmax(torch.randn(B, N, N_e), dim=-1)
    p = torch.softmax(torch.randn(B, N, N_e), dim=-1)
    c = torch.nn.functional.normalize(torch.randn(N_e, 16), dim=-1)
    for phase, step in ((0, 0), (1, 1_000), (2, 6_000), (3, 41_000)):
        parts = loss_mod.L_total(
            task_logits, targets, f, p, c, phase=phase, step=step
        )
        assert parts.L_sep_raw.item() > 0.0, (
            f"witness degenerate: L_sep_raw={parts.L_sep_raw.item()} must be > 0"
        )
        assert parts.L_sep.item() == pytest.approx(0.0, abs=1e-12), (
            f"actual={parts.L_sep.item()}; phase {phase} should have λ=0 ⇒ L_sep=0"
        )


def test_lambda_zero_at_former_phase3_ramp_steps() -> None:
    """All former Phase-3 ramp steps have λ == 0 after the relocation."""
    for step in (26_000, 41_000, 55_999):
        assert loss_mod._lambda_at(3, step) == pytest.approx(0.0, abs=1e-12), (
            f"actual={loss_mod._lambda_at(3, step)}; step={step}"
        )


def test_lambda_phase4_clamps_outside_window() -> None:
    """Phase-4 u is clamped below the start and above the total budget."""
    assert loss_mod._lambda_at(4, 0) == pytest.approx(0.0, abs=1e-12)
    assert loss_mod._lambda_at(4, 55_999) == pytest.approx(0.0, abs=1e-12)
    assert loss_mod._lambda_at(4, 100_001) == pytest.approx(0.001, abs=1e-12)


def test_lambda_at_rejects_degenerate_total_steps() -> None:
    """A total_steps < 2 has no positive Phase-4 window and raises ValueError."""
    for total_steps in (-10, -1, 0, 1):
        with pytest.raises(ValueError, match="_lambda_at"):
            loss_mod._lambda_at(4, 0, total_steps=total_steps)


def test_lambda_cosine_ramp_phase_4() -> None:
    """Phase-4 λ(t) cosine ramp pinned at its endpoints and midpoint.

    At the 100K default: Phase-4 starts at 56_000, T_P4 = 44_000, and the
    20% ramp ends at 56_000 + 0.20 * 44_000 = 64_800 (midpoint 60_400).
    """
    lam_start = loss_mod._lambda_at(4, 56_000)
    lam_mid = loss_mod._lambda_at(4, 60_400)
    lam_end = loss_mod._lambda_at(4, 64_800)
    lam_tail = loss_mod._lambda_at(4, 100_000)
    assert lam_start == pytest.approx(0.0, abs=1e-12), (
        f"actual={lam_start}; λ(56_000) should be 0 at the phase-4 ramp start"
    )
    assert lam_mid == pytest.approx(5e-4, abs=1e-12), (
        f"actual={lam_mid}; λ(60_400) expected 5e-4"
    )
    assert lam_end == pytest.approx(0.001, abs=1e-12), (
        f"actual={lam_end}; λ(64_800) expected 0.001"
    )
    assert lam_tail == pytest.approx(0.001, abs=1e-12), (
        f"actual={lam_tail}; λ(100_000) expected 0.001"
    )


def test_lambda_cosine_ramp_phase4_quarter_points() -> None:
    """Phase-4 λ(t) follows the cosine closed form at u = 0.25 and u = 0.75.

    Spec: `decompmoe-skeleton req-12` fixes λ(step) = 0.5·(1 − cos(π·u))·0.001
    with u = Clamp((step − 56_000)/8_800, 0, 1). The endpoints and midpoint
    coincide with a linear ramp; u = 0.25 and 0.75 are discriminating points.
    """
    u_q, u_3q = 0.25, 0.75
    expected_q = 0.5 * (1.0 - math.cos(math.pi * u_q)) * loss_mod.LAMBDA_MAX
    expected_3q = 0.5 * (1.0 - math.cos(math.pi * u_3q)) * loss_mod.LAMBDA_MAX
    linear_q = u_q * loss_mod.LAMBDA_MAX
    assert abs(expected_q - linear_q) > 1e-5, (
        f"actual={abs(expected_q - linear_q)!r}; fixture must discriminate "
        "cosine from linear"
    )
    got_q = loss_mod._lambda_at(4, 58_200)
    got_3q = loss_mod._lambda_at(4, 62_600)
    assert got_q == pytest.approx(expected_q, abs=1e-12), (
        f"actual={got_q!r}; expected cosine {expected_q!r}; "
        f"linear would give {linear_q!r}"
    )
    assert got_3q == pytest.approx(expected_3q, abs=1e-12), (
        f"actual={got_3q!r}; expected cosine {expected_3q!r}; "
        f"linear would give {u_3q * loss_mod.LAMBDA_MAX!r}"
    )


def test_lambda_ramp_rescales_with_total_steps() -> None:
    """A 50K run ramps over the 50K Phase-4 window, not the 100K window.

    phase_boundaries(50_000) = (500, 3_000, 13_000, 28_000, 50_000);
    T_P4 = 22_000 and the 20% ramp ends at 28_000 + 4_400 = 32_400
    (midpoint 30_200).
    """
    half = 50_000
    assert loss_mod._lambda_at(4, 28_000, total_steps=half) == pytest.approx(
        0.0, abs=1e-12
    )
    assert loss_mod._lambda_at(4, 30_200, total_steps=half) == pytest.approx(
        5e-4, abs=1e-12
    )
    assert loss_mod._lambda_at(4, 32_400, total_steps=half) == pytest.approx(
        0.001, abs=1e-12
    )
    assert loss_mod._lambda_at(4, 30_200, total_steps=half) != loss_mod._lambda_at(
        4, 30_200
    )


def test_lambda_fixed_in_phase_4() -> None:
    """For phase == 4 after the ramp (step ≥ 64_800), λ(t) == 0.001."""
    torch.manual_seed(0)
    B, N, V, N_e = 2, 4, 100, 16
    task_logits = torch.randn(B, N, V)
    targets = torch.randint(0, V, (B, N))
    f = torch.softmax(torch.randn(B, N, N_e), dim=-1)
    p = torch.softmax(torch.randn(B, N, N_e), dim=-1)
    c = torch.nn.functional.normalize(torch.randn(N_e, 16), dim=-1)
    parts1 = loss_mod.L_total(task_logits, targets, f, p, c, phase=4, step=64_800)
    parts2 = loss_mod.L_total(task_logits, targets, f, p, c, phase=4, step=100_000)
    assert parts1.L_sep_raw.item() > 0.0
    assert parts2.L_sep_raw.item() > 0.0
    got1 = parts1.L_sep.item()
    got2 = parts2.L_sep.item()
    want1 = 0.001 * parts1.L_sep_raw.item()
    want2 = 0.001 * parts2.L_sep_raw.item()
    assert got1 == pytest.approx(want1, abs=1e-9), (
        f"actual={got1} vs 0.001 * L_sep_raw={want1} at step 64_800"
    )
    assert got2 == pytest.approx(want2, abs=1e-9), (
        f"actual={got2} vs 0.001 * L_sep_raw={want2} at step 100_000"
    )


def test_sep_raw_wired_into_l_total() -> None:
    """`L_total` MUST actually compose `L_sep = λ(t)·compute_L_sep(c)`.

    Spec req-12: `L_sep = (‖CᵀC‖_F² − N_e) / (N_e·(N_e−1))` and
    `L_total = L_CE + α·L_lb + λ(t)·L_sep`.

    Wiring guard: the closed forms above are only reachable by calling
    `compute_L_sep` directly, and `test_lambda_fixed_in_phase_4` compares
    `L_sep` against `L_sep_raw` *from the same `LossParts`* — so both stay
    self-consistent even if the call site were rewired to a stub (e.g.
    `L_sep_raw = torch.zeros(())`) or if `L_total` dropped the separation
    term. Here `L_sep_raw` is re-derived **independently from `c`** so a
    zero-stub fails, and the final assertion pins the 3-term composition.
    """
    torch.manual_seed(7)
    B, N, V = 2, 4, 100
    N_e, d_c = 8, 4
    task_logits = torch.randn(B, N, V)
    targets = torch.randint(0, V, (B, N))
    f = torch.softmax(torch.randn(B, N, N_e), dim=-1)
    p = torch.softmax(torch.randn(B, N, N_e), dim=-1)
    c = torch.nn.functional.normalize(torch.randn(N_e, d_c), dim=-1)

    parts = loss_mod.L_total(task_logits, targets, f, p, c, phase=4, step=60_400)

    # Independent re-derivation of the spec closed form (NOT compute_L_sep).
    G = c @ c.T
    expected_sep_raw = float(((G * G).sum() - N_e) / (N_e * (N_e - 1)))
    assert expected_sep_raw > 0.0, (
        f"test setup is degenerate: expected_sep_raw={expected_sep_raw} must be > 0"
    )
    assert parts.L_sep_raw.item() == pytest.approx(expected_sep_raw, abs=1e-9), (
        f"actual={parts.L_sep_raw.item()}; L_total must expose the spec "
        f"L_sep closed form {expected_sep_raw} re-derived from c"
    )

    lam = loss_mod._lambda_at(4, 60_400)
    assert parts.L_sep.item() == pytest.approx(lam * expected_sep_raw, abs=1e-9), (
        f"actual={parts.L_sep.item()}; expected λ={lam} * L_sep_raw="
        f"{expected_sep_raw}"
    )

    expected_total = parts.L_CE.item() + parts.L_lb.item() + parts.L_sep.item()
    assert parts.L_total.item() == pytest.approx(expected_total, abs=1e-6), (
        f"actual={parts.L_total.item()}; L_total must equal "
        f"L_CE({parts.L_CE.item()}) + L_lb({parts.L_lb.item()}) + "
        f"L_sep({parts.L_sep.item()})"
    )


def test_phase4_l_sep_gradient_path() -> None:
    """In Phase 4, λ > 0 and c_centroids.requires_grad=True give a live gradient.

    Uses a generic non-orthogonal centroid matrix so L_sep (and its derivative)
    is non-zero; Phase 3 at the former ramp midpoint has λ == 0 and therefore
    contributes no L_sep gradient.
    """
    torch.manual_seed(7)
    B, N, V = 2, 4, 100
    N_e, d_c = 8, 4
    task_logits = torch.randn(B, N, V)
    targets = torch.randint(0, V, (B, N))
    f = torch.softmax(torch.randn(B, N, N_e), dim=-1)
    p = torch.softmax(torch.randn(B, N, N_e), dim=-1)
    c = torch.nn.functional.normalize(torch.randn(N_e, d_c), dim=-1).detach().clone()
    c.requires_grad_(True)

    parts = loss_mod.L_total(task_logits, targets, f, p, c, phase=4, step=60_400)
    lam = loss_mod._lambda_at(4, 60_400)
    assert lam == pytest.approx(5e-4, abs=1e-12)
    assert parts.L_sep.item() == pytest.approx(
        lam * parts.L_sep_raw.item(), abs=1e-9
    )
    grad = torch.autograd.grad(parts.L_sep, c, allow_unused=True)[0]
    assert grad is not None, "Phase-4 L_sep must be connected to c_centroids"
    assert torch.isfinite(grad).all(), f"non-finite gradient: {grad}"
    assert float(grad.norm().item()) > 0.0, (
        "generic non-orthogonal centroids must yield a non-zero Phase-4 L_sep gradient"
    )

    c3 = c.detach().clone().requires_grad_(True)
    parts3 = loss_mod.L_total(task_logits, targets, f, p, c3, phase=3, step=41_000)
    assert parts3.L_sep.item() == pytest.approx(0.0, abs=1e-12)
    grad3 = torch.autograd.grad(parts3.L_sep, c3, allow_unused=True)[0]
    assert grad3 is None or float(grad3.abs().max().item()) == 0.0, (
        f"actual grad3={grad3}; Phase-3 λ=0 must contribute zero L_sep gradient"
    )


def test_lb_N_e_comes_from_cfg_not_tensor_width() -> None:
    """The spec's `N_e` multiplier MUST come from `cfg.N_e` when supplied.

    Spec req-12 closed form: `L_lb = N_e · Σ_i f_i.detach() · P_i`, where
    `N_e` is the model-wide constant. The call site therefore has to read the
    authoritative configured value rather than inferring `N_e` from the
    routing tensor's last dimension.

    The two are deliberately made inconsistent here (tensor width 8 vs
    `cfg.N_e = 4`) because that is the *only* way to tell the two sources
    apart; under a correct call they coincide by the `N_e` invariant, and a
    test using matching widths would pass under either implementation.
    """
    torch.manual_seed(11)
    B, N, V = 2, 4, 100
    width = 8
    task_logits = torch.randn(B, N, V)
    targets = torch.randint(0, V, (B, N))
    f = torch.softmax(torch.randn(B, N, width), dim=-1)
    p = torch.softmax(torch.randn(B, N, width), dim=-1)
    c = torch.nn.functional.normalize(torch.randn(width, 4), dim=-1)

    from decompmoe.config import MVPConfig

    cfg = MVPConfig(N_e=4)
    parts = loss_mod.L_total(
        task_logits, targets, f, p, c, phase=1, step=1_000, cfg=cfg
    )

    expected = float(
        (f.detach().mean(dim=(0, 1)) * p.mean(dim=(0, 1))).sum() * cfg.N_e
    )
    assert parts.L_lb_raw.item() == pytest.approx(expected, abs=1e-6), (
        f"actual={parts.L_lb_raw.item()}; expected cfg.N_e={cfg.N_e} scaling "
        f"→ {expected} (tensor width would give "
        f"{expected / cfg.N_e * width})"
    )


def test_sep_formula_orthonormal_degenerate() -> None:
    """Orthonormal basis → L_sep == 0.0 (DEGENERATE boundary case).

    Spec: skeleton "Loss Composition With Staged Lambda", Scenario
    "L_sep closed form" (orthonormal-basis degenerate boundary): for an
    orthonormal centroid set, ‖CᵀC‖_F² == N_e exactly, so the numerator
    vanishes identically.
    """
    N_e, d_c = 16, 16
    c = torch.eye(N_e, d_c)
    L_sep = loss_mod.compute_L_sep(c)
    assert L_sep.item() == pytest.approx(0.0, abs=1e-12), (
        f"actual={L_sep.item()}; L_sep(orthonormal basis) expected 0"
    )


def test_sep_formula_non_degenerate() -> None:
    """Non-degenerate L_sep must match spec closed form exactly (abs=1e-9).

    Spec: L_sep = (‖CᵀC‖_F² − N_e) / (N_e·(N_e−1)). For non-orthogonal
    centroids, the implementation must compute this value — a degenerate
    `compute_L_sep = torch.zeros_like` would fail. Test with N_e=8, d_c=4
    so columns must overlap (rank-constrained).
    """
    torch.manual_seed(42)
    N_e, d_c = 8, 4
    c = torch.nn.functional.normalize(torch.randn(N_e, d_c), dim=-1)
    G = c @ c.T
    fro_sq = (G * G).sum()
    expected = (fro_sq - N_e) / (N_e * (N_e - 1))
    actual = loss_mod.compute_L_sep(c)
    assert actual.item() > 0, "L_sep must be > 0 for non-orthogonal centroids"
    assert actual.item() == pytest.approx(float(expected), abs=1e-9), (
        f"actual={actual.item()}; L_sep expected {float(expected)}"
    )

    # Sanity: pair-wise reformulation is mathematically equivalent but
    # may differ in floating point summation order (~1e-8). Tolerance
    # abs=1e-6 captures the equivalence without false-failing on order.
    pair_sum = 0.0
    for i in range(N_e):
        for j in range(i + 1, N_e):
            pair_sum += float(G[i, j]) ** 2
    expected_pairs = (2.0 / (N_e * (N_e - 1))) * pair_sum
    assert actual.item() == pytest.approx(expected_pairs, abs=1e-6), (
        f"actual={actual.item()}; L_sep pair-wise form expected {expected_pairs}"
    )


def test_token_vs_expert_C_notation() -> None:
    """loss source must distinguish per-token `C_t^l` vs per-expert `c_i^l`."""
    src = Path(loss_mod.__file__).read_text(encoding="utf-8")
    assert "C_t^l" in src or "C_t" in src
    assert "c_i^l" in src or "c_i" in src
