"""Tests for `decompmoe.beta`: inverse-temperature sigmoid + gradient bounds.

ST-02 / Req 7: β = β_min + (β_max − β_min) · σ(γ), with β_min = 0.1, β_max = 32.
"""

from __future__ import annotations

import math
import re

import mpmath
import pytest
import torch

from decompmoe import beta, distance
from decompmoe.beta import _MAX_GRAD_BETA_PHASE4_INTERNAL
from decompmoe.config import MVPConfig

# ---------------------------------------------------------------------------
# β(γ) endpoint / monotonicity properties
# ---------------------------------------------------------------------------


def test_beta_endpoints() -> None:
    """β(γ → −∞) ≈ 0.1, β(γ → +∞) ≈ 32."""
    beta_low = beta.inverse_temperature(torch.tensor(-50.0))
    beta_high = beta.inverse_temperature(torch.tensor(50.0))
    assert abs(beta_low.item() - 0.1) < 1e-3, f"β(-50)={beta_low.item()} ≠ 0.1"
    assert abs(beta_high.item() - 32.0) < 1e-3, f"β(+50)={beta_high.item()} ≠ 32.0"


def test_beta_monotone() -> None:
    """β(γ₁) < β(γ₂) whenever γ₁ < γ₂."""
    gammas = torch.linspace(-10.0, 10.0, 100)
    betas = beta.inverse_temperature(gammas)
    diffs = betas[1:] - betas[:-1]
    assert (diffs > 0).all(), "β must be strictly monotonically increasing"


def test_beta_param_init_default() -> None:
    """MVPConfig().beta_initial ≈ 1.035 — derived from `wayfinder Req 7 Isotropic Squared-Chord Distance And Bounded Beta (#req-7)` closed-form β_0 = 0.1 + 31.9·σ(γ_init=−3.5).

    Per governance req-gov-1 第 2 条 + CLAUDE.md §6 第 8 条: pytest MUST derive the
    expected value from the spec closed form (NOT a self-referential literal that
    trivially equals MVPConfig.beta_initial). abs=1e-3 covers both the narrative
    4-sig-fig truncation (1.035060 → 1.035, diff = 6e-5) and closed-form computation
    noise from `inverse_temperature`.
    """
    g = torch.tensor(-3.5)
    expected = 0.1 + 31.9 * float(torch.sigmoid(g))
    actual = MVPConfig().beta_initial
    assert actual == pytest.approx(expected, abs=1e-3), (
        f"actual={actual}, expected={expected} (from closed form β_min + "
        f"(β_max − β_min) · σ(γ_init=−3.5) = 0.1 + 31.9·σ(−3.5))"
    )


def test_sigma_prime_gamma_init_health_check() -> None:
    """`wayfinder Req 7 Isotropic Squared-Chord Distance And Bounded Beta (#req-7)`: σ'(−3.5) ≈ 0.02845 (narrative 4 sig figs).

    Cold-start region health-check anchor: σ'(γ_init≈−3.5) MUST stay ≈ 0.02845
    ("healthy gradient") per `wayfinder Req 7 Isotropic Squared-Chord Distance And Bounded Beta (#req-7)` narrative. The mpmath closed form
    σ'(−3.5) = σ(−3.5)·(1−σ(−3.5)) = 0.0284530238797355598396878271273… is the
    spec-level mathematical truth; this test is the persistent pytest guard
    (`.audit/` scripts are dropped on archive — pytest is the durable layer).

    Two assertions, deliberately in different numeric frames:
      (a) `abs=1e-30` against a 31-decimal-place transcription of the closed
          form, compared in `mpmath.mpf` precision. The depth is load-bearing: a
          20-dp transcription differs from the closed form by `3.12e-22`, which
          is `3.12e8 ×` the mandated tolerance and would make the requirement
          unsatisfiable. Neither operand may be cast through `float()` —
          float64 resolution at this magnitude is `≈6.3e-18`, twelve orders of
          magnitude coarser than `1e-30`, so a float64 comparison reports green
          while guarding nothing.
      (b) `round(σ'(−3.5), 5) == 0.02845` pins the narrative 4-sig-fig disclosure
          at its own display precision. A 4-sig-fig literal MUST NOT be pinned by
          a tolerance wider than its `5e-6` half-unit.
    """
    mpmath.mp.dps = 50
    s_mp = mpmath.mpf(1) / (1 + mpmath.exp(mpmath.mpf("3.5")))
    sp_mp = s_mp * (1 - s_mp)
    # (a) mpmath closed-form anchor — spec-level mathematical truth, mpf precision.
    sp_literal = mpmath.mpf("0.0284530238797355598396878271273")
    assert sp_mp == pytest.approx(sp_literal, abs=mpmath.mpf("1e-30")), (
        f"actual={mpmath.nstr(sp_mp, 35)}; σ'(−3.5) vs 31-dp transcription "
        f"{sp_literal} at abs=1e-30"
    )
    # (b) `wayfinder Req 7 Isotropic Squared-Chord Distance And Bounded Beta (#req-7)` narrative 4-sig-fig disclosure, pinned at its own precision.
    assert round(sp_mp, 5) == 0.02845, (
        f"actual={mpmath.nstr(sp_mp, 12)}; round(σ'(−3.5), 5) must equal 0.02845 "
        f"(`wayfinder Req 7 Isotropic Squared-Chord Distance And Bounded Beta (#req-7)` narrative, 4 sig figs)"
    )


def test_counterfactual_floor_1_gamma_starvation() -> None:
    """`wayfinder Req 24 Beta Parameterization Space vs Operational Domain (#req-24)` counterfactual: lowering `β_min` from `0.1` to `1.0` forces
    `γ_init ≈ −6.7835`, giving `σ' ≈ 1.130e-3` — a ~25× gradient starvation
    versus the adopted `σ'(−3.5) ≈ 0.02845`.

    This is the numeric justification for `β_min = 0.1` in parameterization
    space. The spec literals previously had NO guarding test.

    `γ_init` is the root of `1.0 + 31.0·σ(γ) = 1.0·(cold-start target)`; per
    the spec the counterfactual floor forces σ'(γ_init) ≈ 1.13e-3.
    """
    sp = lambda g: 1.0 / (1.0 + mpmath.e ** (-g)) * (1.0 - 1.0 / (1.0 + mpmath.e ** (-g)))
    gamma_cf = mpmath.mpf("-6.7835")
    sp_cf = sp(gamma_cf)
    # Spec req-24 body literal: σ'(−6.7835) ≈ 1.130e-3 (float closed form → abs=1e-6).
    # `sp` is σ'(γ) = σ(γ)·(1 − σ(γ)) per wayfinder req-7, with σ = 1/(1+e^(−γ));
    # 50-digit mpmath gives σ'(−6.7835) = 1.1297450077e-3. Referenced by
    # Requirement id rather than line number — line numbers drift under edit.
    assert sp_cf == pytest.approx(1.130e-3, abs=1e-6), f"actual={float(sp_cf)}"
    # ~25× starvation vs the adopted cold-start gradient.
    sp_adopted = sp(mpmath.mpf("-3.5"))
    ratio = sp_adopted / sp_cf
    assert ratio == pytest.approx(25.0, rel=0.05, abs=0.05 * 25.0), f"actual={float(ratio)}"
    # The adopted floor is 0.1 (not 1.0) — the spec's actual prescription.
    # `BETA_MIN` is declared `Final[float]` and `0.1` is not binary-exact, so
    # req-gov-1 §2 requires `pytest.approx`. NOTE: this is a formality, not a
    # strengthening — bare `==` was the stricter check here; the migration
    # removes the coexistence of two rules within one file.
    assert beta.BETA_MIN == pytest.approx(0.1, abs=1e-12), (
        f"actual={beta.BETA_MIN}"
    )

def test_counterfactual_gamma_init_5sig_literal() -> None:
    """Spec req-24: the counterfactual `β_min = 1.0` floor forces `γ_init ≈ −6.7835`.

    This guards the 5-significant-figure literal form of a claim that previously
    read `-6.7836` — a half-up rounding of the exact value. The exact 50-digit
    mpmath value is `-6.783545399795103364342`; back-substituting `-6.7836`
    instead yields `β_0 = 1.0350582488933886469` rather than the spec's
    `β_0 = 1.035060160968266571803`.

    NOT a helper-tautology (cf. `governance/spec.md` req-gov-1, Scenario
    "Closed-form per-head extraction MACs use bare `==`" clause 3): `β_0` is
    derived here from the *adopted*-path declaration `γ_init ≈ −3.5` via
    `β^param(γ) = 0.1 + 31.9·σ(γ)`, and only then inverted to the counterfactual
    `γ_init` under `β = 1.0 + 31.0·σ(γ)`. The two sides come from two separate
    spec declarations, so this is a cross-reconciliation rather than a
    re-statement of the asserted expression.
    """
    mpmath.mp.dps = 50

    # adopted path: γ_init ≈ −3.5 → β_0 = 0.1 + 31.9·σ(−3.5)
    beta0 = mpmath.mpf("0.1") + mpmath.mpf("31.9") / (
        1 + mpmath.exp(mpmath.mpf("3.5"))
    )
    # counterfactual path: solve 1.0 + 31.0·σ(γ) = β_0 for γ
    p = (beta0 - 1) / mpmath.mpf("31.0")
    gamma_full = mpmath.log(p / (1 - p))

    # The 5-sig literal form — this is the assertion that catches the −6.7836
    # defect class: round(-6.7835454, 4) == -6.7835, while -6.7836 would fail.
    assert round(float(gamma_full), 4) == -6.7835, (
        f"actual={mpmath.nstr(gamma_full, 20)}"
    )
    # Tolerance must cover the five-sig rounding error, stated per frame:
    # in γ-space the 5-sig literal −6.7835 sits 4.5399795e-5 from the exact
    # root (−6.783545399795103364342); the *same* discrepancy in β-space is
    # |β(−6.7835) − β_0| = 1.5899599e-6, consistent with the γ-gap times the
    # local slope |dβ/dγ| = 31·σ'(−6.7835) = 0.0350220952386. abs=1e-12 would
    # be invalid for a 5-sig literal; abs=1e-4 gives 2.2× margin on the γ-space
    # gap, which is the quantity this assertion is actually measured against.
    assert gamma_full == pytest.approx(-6.7835, abs=1e-4), (
        f"actual={mpmath.nstr(gamma_full, 20)}"
    )

    # AC-91: the three req-24 Scenario intermediates that justify asserting in
    # γ-space rather than β-space.  Coordinates: wayfinder req-24 Scenario.
    gamma_gap = abs(float(mpmath.mpf("-6.7835") - gamma_full))
    assert gamma_gap == pytest.approx(4.5399795e-5, abs=5e-13), (
        f"actual={gamma_gap}"
    )
    sigma_gamma = mpmath.mpf(1) / (1 + mpmath.exp(mpmath.mpf("6.7835")))
    beta_at_literal = mpmath.mpf(1) + mpmath.mpf(31) * sigma_gamma
    beta_residual = abs(float(beta_at_literal - beta0))
    assert beta_residual == pytest.approx(1.5899599e-6, abs=5e-14), (
        f"actual={beta_residual}"
    )
    slope = float(mpmath.mpf(31) * sigma_gamma * (1 - sigma_gamma))
    assert slope == pytest.approx(0.0350220952386, abs=5e-14), (
        f"actual={slope}"
    )



# ---------------------------------------------------------------------------
# logit range + gradient bounds (Req 7: hard numerical-stability guarantees)
# ---------------------------------------------------------------------------


def test_logit_range() -> None:
    """logit = β·(Cᵀc − 1) ∈ [−2β, 0] for C, c on the unit sphere.

    Spec: wayfinder `#req-7` — "The corresponding logit MUST be
    `logit = β · (C^T c − 1) ∈ [−2β, 0]`"; decompmoe-skeleton `#req-8` —
    "The output range of `logit` SHALL be `[−2β, 0]`".

    This test calls the REAL implementation `decompmoe.distance.logit`. An
    earlier version inlined `beta * (inner - 1.0)` for self-containment, which
    made the guard blind to `distance.py`: a global sign flip there (and only
    there) left this test green. The bound is a property of the shipped
    function, so the test must reach the shipped function.
    """
    torch.manual_seed(0)
    d_c = 16
    N = 256
    C = torch.randn(N, d_c)
    c = torch.randn(d_c)
    C_unit = C / C.norm(dim=-1, keepdim=True)
    c_unit = c / c.norm()
    beta_val = 4.0

    logits = distance.logit(C_unit, c_unit, beta_val)

    # Elementwise sign — the assertion the inlined version lacked. A range
    # check alone does not pin the sign; `logits <= 0` per element does, so a
    # flipped implementation is caught even when the sample never attains 0.
    assert (logits <= 1e-5).all(), f"logit must be <= 0 elementwise, max = {logits.max().item()}"
    assert logits.min().item() >= -2 * beta_val - 1e-5, (
        f"logit min {logits.min().item()} < -2β = {-2 * beta_val}"
    )

    # Both endpoints are attained, so the range guard is non-degenerate.
    # Measured on this exact setup (seed 0, N=256, d_c=16, float32, β=4): the
    # sampled logits span [−6.585, −0.973], strictly interior to the spec range
    # [−8, 0] — 1.415 of slack at the lower end, 0.973 at the upper. BOTH bounds
    # are therefore unexercised by the sample, so either end could drift inward
    # undetected without these two assertions. Closed-form float values →
    # `pytest.approx(..., abs=...)`.
    # Antipodal (Cᵀc = −1) → −2β;  identical (Cᵀc = 1) → 0.
    e1 = torch.eye(d_c)[0]
    assert distance.logit(e1, -e1, beta_val).item() == pytest.approx(-2 * beta_val, abs=1e-6), (
        f"actual={distance.logit(e1, -e1, beta_val).item()!r}; " + ("antipodal C, c: Cᵀc = −1 → logit = −2β exactly")
    )
    assert distance.logit(e1, e1, beta_val).item() == pytest.approx(0.0, abs=1e-6), (
        f"actual={distance.logit(e1, e1, beta_val).item()!r}; " + ("identical C, c: Cᵀc = 1 → logit = 0 exactly")
    )


def test_grad_C_bound() -> None:
    """Worst case hits the bound EXACTLY: orthogonal e_1, e_2 at β=β_max →
    ‖∂logit/∂C‖₂ == 32.0 within abs=1e-4.

    Spec: wayfinder `#req-30` "Closed-Form Gradient Bound Worst Case".
    ``logit = β·(Cᵀc − 1)`` is *linear* in C, so ``∂logit/∂C = β·c`` carries no
    ``‖C‖`` factor at any point; the orthogonality below is an attainment
    witness, not a precondition of the derivative.

    The call deliberately goes through ``distance.logit``. An inlined copy of
    the formula stays green for every mutant of the implementation, which is
    how a superseded ``β·c/‖C‖`` form survived in this very function for as long
    as the spec had already declared it wrong. The derivative identity and its
    angle-independence are pinned separately by
    ``test_grad_C_bound_is_angle_independent_in_c_i`` and
    ``test_grad_C_derivative_has_no_norm_C_factor_off_sphere``.
    """
    d_c = 16
    C = torch.nn.Parameter(torch.zeros(d_c))
    with torch.no_grad():
        C[0] = 1.0  # C = e_1
    c_unit = torch.zeros(d_c)
    with torch.no_grad():
        c_unit[1] = 1.0  # c = e_2 (orthogonal)
    logit = distance.logit(C, c_unit, beta.MAX_GRAD_PER_C)
    grad = torch.autograd.grad(logit, C)[0]
    # ∂logit/∂C = β·c ⇒ β·e_2 ⇒ ‖grad‖₂ == β_max, exactly.
    grad_norm = grad.norm().item()
    assert grad_norm == pytest.approx(32.0, abs=1e-4), (
        f"actual={grad_norm!r}; " + (f"worst-case ‖∂logit/∂C‖₂ = {grad_norm}, expected exactly 32.0")
    )


def test_gradcheck_logit_wrt_C() -> None:
    """`torch.autograd.gradcheck` on `logit` — skeleton Scenario "Gradient bound on ∂logit/∂C".

    Spec: decompmoe-skeleton — "**WHEN** `torch.autograd.gradcheck` is run on
    `logit = β · (Cᵀc − 1)` with `β ≤ β_max` **THEN** `‖∂logit/∂C‖₂ ≤ β_max = 32.0`".

    The THEN clause is pinned by `test_grad_C_bound` and its companions, but
    the WHEN clause names a specific instrument that nothing in the tree ever
    ran: `gradcheck` had zero call sites across `src/` and `tests/`.

    Scope — what this test does and does not catch. `gradcheck` compares the
    analytic gradient against central finite differences OF THE SAME FUNCTION,
    so it detects a Jacobian that disagrees with the code that produced it
    (a `.detach()`, a straight-through estimator, a hand-written backward).
    It is **sign-blind**: flipping the sign of `logit` flips both sides and
    the check still passes — verified by mutation, `logit = β·(1 − Cᵀc)` leaves
    this test green. The sign convention is pinned separately, by
    `test_grad_bound_tracks_centroid_norm_with_centroid_as_grad_variable`
    (`torch.equal(∂logit/∂c, β·C)`) on the gradient side and by
    `test_logit_range` (`logit <= 0` elementwise) on the forward side. The two
    instruments are complementary, not redundant.
    """
    torch.manual_seed(0)
    d_c = 4
    C = torch.randn(d_c, dtype=torch.double).requires_grad_(True)
    c_raw = torch.randn(d_c, dtype=torch.double)
    c_unit = c_raw / c_raw.norm()

    assert torch.autograd.gradcheck(
        lambda C_: distance.logit(C_, c_unit, beta.MAX_GRAD_PER_C),
        (C,),
        atol=1e-9,
    ), "gradcheck on logit w.r.t. C must pass (skeleton Scenario 'Gradient bound on ∂logit/∂C')"

    # THEN clause: ‖∂logit/∂C‖₂ = β·‖c‖₂ = β (‖c‖₂ == 1), exactly.
    grad = torch.autograd.grad(distance.logit(C, c_unit, beta.MAX_GRAD_PER_C), C)[0]
    assert grad.norm().item() == pytest.approx(beta.MAX_GRAD_PER_C, abs=1e-9), (
        f"actual={grad.norm().item()!r}"
    )


def test_grad_C_bound_is_angle_independent_in_c_i() -> None:
    """`‖∂logit/∂C‖₂ == β·‖c‖₂` at EVERY angle; `c ⟂ C` is a witness, not a condition.

    Spec: wayfinder `#req-30` "the derivative carries no ‖C‖ factor and is
    angle-independent". `logit = β·(Cᵀc − 1)` is linear in `C`, so the exact
    derivative is `∂logit/∂C = β·c` and its norm `β·‖c‖₂` does **not** depend on
    the angle between `c` and `C` — orthogonality is one witness among
    infinitely many, so the superseded "attained at `c ⟂ C`" phrasing was wrong.

    This also closes part of the `c`-side coverage, and the scope is worth
    stating exactly: these tests differentiate w.r.t. `C` only, and because
    they all use a UNIT-norm centroid the asserted `β · ‖c‖₂` collapses to `β`,
    so substituting one unit centroid for another leaves every assertion
    unchanged. They cannot on their own establish the `c`-side contract. That
    gap is closed by
    `test_grad_bound_tracks_centroid_norm_with_centroid_as_grad_variable`,
    which uses a non-unit centroid and makes the centroid itself the
    differentiation variable.
    """
    torch.manual_seed(0)
    d_c = 16
    b = beta.BETA_MAX
    e1 = torch.eye(d_c, dtype=torch.double)[0]
    e2 = torch.eye(d_c, dtype=torch.double)[1]
    want = b * e1.norm().item()
    for deg in range(0, 181, 5):
        theta = math.radians(deg)
        C_vec = math.cos(theta) * e1 + math.sin(theta) * e2
        C = C_vec.clone().requires_grad_(True)
        grad = torch.autograd.grad(distance.logit(C, e1, b), C)[0]
        got = grad.norm().item()
        assert got == pytest.approx(want, abs=1e-9), (
            f"actual={got!r}; " + (f"angle {deg}°: ‖∂logit/∂C‖₂ = {got}, expected β·‖c‖₂ = {want}")
        )
    # The bound is tight at every angle, so 90° carries no special privilege.
    assert want == pytest.approx(32.0, abs=1e-9), f"actual={want!r}"


def test_grad_C_derivative_has_no_norm_C_factor_off_sphere() -> None:
    """Off the sphere the autograd norm is still `β·‖c‖₂`; the old form is wrong.

    Spec: wayfinder `#req-30` "the derivative carries no ‖C‖ factor". The
    superseded form `∂logit/∂C = β · c / ‖C‖` coincides with the exact
    derivative on the unit sphere (`‖C‖ = 1`), so it is **latent** there and
    every unit-sphere test passed. Off the sphere it diverges: at `‖C‖₂ = 2`
    with `β = β_max` it predicts `16.0` where autograd returns `32.0`.
    """
    torch.manual_seed(0)
    d_c = 16
    b = beta.BETA_MAX
    e1 = torch.eye(d_c, dtype=torch.double)[0]
    e2 = torch.eye(d_c, dtype=torch.double)[1]
    C_off = (2.0 * e1).requires_grad_(True)
    assert float(C_off.detach().norm()) == pytest.approx(2.0, abs=1e-12), (
        f"actual={float(C_off.detach().norm())!r}"
    )

    grad = torch.autograd.grad(distance.logit(C_off, e2, b), C_off)[0]
    got = grad.norm().item()
    want = b * e2.norm().item()
    old_form = b * e2.norm().item() / float(C_off.detach().norm())

    assert got == pytest.approx(want, abs=1e-9), (
        f"actual={got!r}; " + (f"off-sphere ‖∂logit/∂C‖₂ = {got}, expected β·‖c‖₂ = {want}")
    )
    assert got == pytest.approx(32.0, abs=1e-9), f"actual={got!r}"
    assert old_form == pytest.approx(16.0, abs=1e-9), f"actual={old_form!r}"
    assert got != pytest.approx(old_form, abs=1e-6), (
        "off-sphere the exact derivative and the superseded `β·c/‖C‖` form "
        f"must disagree; both gave {got}"
    )


def test_grad_C_bound_is_supremum_over_finite_gamma() -> None:
    """No finite γ attains 32.0; `β_max` is a supremum, approached as γ → ∞.

    Spec: wayfinder `#req-30` "the boundary value is the supremum, not any
    finite-gamma value". `β = β_min + (β_max − β_min)·σ(γ)` is strictly below
    `β_max` for every finite `γ` because the logistic never reaches 1.0 in
    finite precision, so `MUST be attained ... at β = β_max` asserts an
    unachievable configuration. In float64 the sigmoid only rounds to 1.0 for
    `γ ≳ 36.7368`, and even then it is a rounding artefact, not an attainment.
    """
    torch.manual_seed(0)
    d_c = 16
    e1 = torch.eye(d_c, dtype=torch.double)[0]
    e2 = torch.eye(d_c, dtype=torch.double)[1]
    C = e1.clone().requires_grad_(True)

    gaps: list[float] = []
    for gamma_val in (-20.0, -1.0, 0.0, 10.0, 30.0, 36.0):
        gamma = torch.tensor(gamma_val, dtype=torch.double, requires_grad=True)
        b = beta.inverse_temperature(gamma)
        grad = torch.autograd.grad(distance.logit(C, e2, b), C)[0]
        got = grad.norm().item()
        assert got < beta.BETA_MAX, (
            f"γ = {gamma_val}: ‖∂logit/∂C‖₂ = {got!r} must be strictly below "
            f"β_max = {beta.BETA_MAX}; no finite γ attains the bound"
        )
        assert got == pytest.approx(float(b.detach()) * e2.norm().item(), abs=1e-9), (
            f"actual={got!r}; gamma={gamma_val!r}"
        )
        gaps.append(beta.BETA_MAX - got)

    # "Approached as γ → ∞" made testable: the gap to β_max shrinks strictly
    # monotonically. Note how fast — at γ = 30 it is already ~3e-12, which is
    # why the assertion above can only be `got < β_max` and must NOT use a
    # coarse margin: any fixed epsilon either passes vacuously (eps < 3e-12) or
    # demands a gap the parameterisation does not have (eps > 3e-12).
    assert all(x > 0.0 for x in gaps), f"gap must stay positive: {gaps}"
    assert gaps == sorted(gaps, reverse=True), (
        f"gap to β_max must shrink monotonically as γ grows; got {gaps}"
    )
    assert gaps[-1] < gaps[0] * 1e-3, (
        f"gap must collapse toward 0 as γ grows; first={gaps[0]:.3e} "
        f"last={gaps[-1]:.3e}"
    )

    # The closed-range boundary value itself still evaluates to β_max.
    at_boundary = beta.BETA_MAX * e2.norm().item()
    assert at_boundary == pytest.approx(32.0, abs=1e-9), f"actual={at_boundary!r}"


def test_grad_bound_tracks_centroid_norm_with_centroid_as_grad_variable() -> None:
    """`‖∂logit/∂C‖₂ == β·‖c‖₂` must actually track `‖c‖₂`, and `c` must be a
    differentiation variable.

    Spec: wayfinder `#req-30` — the bound's right-hand side is `β · ‖c‖₂`, so a
    guard that only ever uses a unit-norm centroid is degenerate: `‖c‖₂ = 1`
    collapses the assertion to `β`, and substituting one unit centroid for
    another leaves every assertion unchanged. That is why the unit-sphere tests
    alone cannot establish the `c`-side contract, and why the three companion
    tests in this file differentiate w.r.t. `C` only.

    Two halves:
      1. a **non-unit** centroid makes the dependence observable — `‖c‖₂ = s`
         must give exactly `β · s`, for several `s`;
      2. the centroid is made a leaf with `requires_grad_(True)`, so
         `∂logit/∂c = β · C` is exercised directly — the mirror of
         `∂logit/∂C = β · c`.
    """
    torch.manual_seed(0)
    d_c = 16
    B = beta.BETA_MAX
    e1 = torch.eye(d_c, dtype=torch.double)[0]
    e2 = torch.eye(d_c, dtype=torch.double)[1]
    C = e1.clone().requires_grad_(True)

    # (1) The bound scales with ‖c‖₂; a unit-norm-only guard cannot see this.
    for scale in (1.0, 1.5, 2.0, 3.25):
        c_scaled = scale * e2
        got = torch.autograd.grad(distance.logit(C, c_scaled, B), C)[0].norm().item()
        want = B * scale
        assert got == pytest.approx(want, abs=1e-9), (
            f"actual={got!r}; " + (f"‖c‖₂ = {scale}: ‖∂logit/∂C‖₂ = {got!r}, expected β·‖c‖₂ = {want}")
        )
    # Distinct scales must give distinct results — the guard is not degenerate.
    a = torch.autograd.grad(distance.logit(C, 1.0 * e2, B), C)[0].norm().item()
    b2 = torch.autograd.grad(distance.logit(C, 2.0 * e2, B), C)[0].norm().item()
    assert b2 != pytest.approx(a, abs=1e-6), (
        f"scaling ‖c‖₂ from 1.0 to 2.0 must change the bound; both gave {a}"
    )

    # (2) The centroid is the differentiation variable: ∂logit/∂c = β · C.
    c_leaf = (2.0 * e2).requires_grad_(True)
    assert c_leaf.requires_grad, "centroid must be a differentiable leaf here"
    grad_c = torch.autograd.grad(distance.logit(C, c_leaf, B), c_leaf)[0]
    assert torch.equal(grad_c, B * C), (
        f"∂logit/∂c must equal β·C exactly; got ‖∂logit/∂c‖₂ = "
        f"{grad_c.norm().item()!r}"
    )
    assert grad_c.norm().item() == pytest.approx(B * C.norm().item(), abs=1e-9), (
        f"actual={grad_c.norm().item()!r}"
    )


def test_max_grad_per_ci_is_the_centroid_side_twin_of_max_grad_per_c() -> None:
    """Spec req-5 / req-20: `MAX_GRAD_PER_CI: Final[float] = 32.0` is the c_i-side
    twin of `MAX_GRAD_PER_C`, and the centroid-side bound holds at equality.

    `logit = β·(Cᵀc_i − 1)` gives `∂logit/∂c_i = β·C`; on the unit sphere
    `‖∂logit/∂c_i‖₂ = β ≤ β_max = 32`, exactly as `‖∂logit/∂C‖₂ = β·‖c_i‖₂`
    (wayfinder Req 7 states both bounds in parallel).
    """
    torch.manual_seed(0)
    from decompmoe import MAX_GRAD_PER_CI as PKG_MAX_GRAD_PER_CI

    assert isinstance(beta.MAX_GRAD_PER_CI, float)
    assert beta.MAX_GRAD_PER_CI == 32.0, (
        f"actual={beta.MAX_GRAD_PER_CI!r}; "
        + (f"MAX_GRAD_PER_CI = {beta.MAX_GRAD_PER_CI}, expected 32.0")
    )
    assert beta.MAX_GRAD_PER_CI == beta.MAX_GRAD_PER_C
    assert beta.MAX_GRAD_PER_CI == beta.BETA_MAX
    assert PKG_MAX_GRAD_PER_CI == beta.MAX_GRAD_PER_CI, (
        f"actual={PKG_MAX_GRAD_PER_CI!r}; MAX_GRAD_PER_CI must be re-exported "
        "on the package surface (req-1 union)"
    )

    e1 = torch.eye(16, dtype=torch.double)[0]
    e2 = torch.eye(16, dtype=torch.double)[1]
    C = e1.clone().requires_grad_(True)
    c_leaf = e2.clone().requires_grad_(True)
    grad_c = torch.autograd.grad(
        distance.logit(C, c_leaf, beta.MAX_GRAD_PER_CI), c_leaf
    )[0].norm().item()
    assert grad_c == pytest.approx(beta.MAX_GRAD_PER_CI, abs=1e-9), (
        f"actual={grad_c!r}; ‖∂logit/∂c_i‖₂ on the unit sphere must equal "
        f"MAX_GRAD_PER_CI = {beta.MAX_GRAD_PER_CI}"
    )


def test_grad_gamma_bound() -> None:
    """Worst case: γ = 0, c = −e_1 → |∂logit/∂γ| == 15.95 within abs=1e-3.

    Spec: wayfinder ADDED "Closed-Form Gradient Bound Worst Case":
    |dσ/dγ| ≤ 0.25 at γ=0; |Cᵀc − 1| maximal (= 2) when c = −C.
    |∂β/∂γ|·|Cᵀc−1| ≤ σ'(0) · 2 · (β_max − β_min)
                        = 0.25 · 2 · 31.9 = 15.95 — the spec-pinned value is 15.95.
    """
    torch.manual_seed(0)
    d_c = 16
    gamma = torch.nn.Parameter(torch.tensor(0.0))
    C_unit = torch.zeros(d_c)
    with torch.no_grad():
        C_unit[0] = 1.0  # C = e_1
    c_unit = -C_unit.clone()  # c = −e_1 (antipodal, worst case)
    inner = (C_unit * c_unit).sum()
    logit = beta.inverse_temperature(gamma) * (inner - 1.0)
    grad = torch.autograd.grad(logit, gamma)[0]
    # Reference the principle-form derivation chain (not `beta.MAX_GRAD_PER_GAMMA`
    # which is itself derived as `SIGMA_PRIME_AT_ZERO * ANTIPODAL_INNER_EXTREME *
    # (BETA_MAX - BETA_MIN)`). This forces the test to track all three factors.
    # `abs=1e-6` per `CLAUDE.md §6 第 8 条` (bisection Voronoi 一律 `abs=1e-6`):
    # the autograd computation accumulates ~1.9e-7 FP error vs the principle-chain
    # analytic value, which is below 1e-6 but above the 1e-12 "钉值零容差" floor
    # (the latter applies only to FP-exact constant-vs-literal comparisons, not
    # autograd-vs-analytic comparisons).
    assert abs(grad.item()) == pytest.approx(
        beta.SIGMA_PRIME_AT_ZERO * beta.ANTIPODAL_INNER_EXTREME * (beta.BETA_MAX - beta.BETA_MIN),
        abs=1e-6,
    ), (
        f"actual={abs(grad.item())!r}; " + (f"worst-case |∂logit/∂γ| = {abs(grad.item())}, expected "
        f"σ'(0)·2·(β_max−β_min) = "
        f"{beta.SIGMA_PRIME_AT_ZERO * beta.ANTIPODAL_INNER_EXTREME * (beta.BETA_MAX - beta.BETA_MIN)}")
    )


# ---------------------------------------------------------------------------
# Hard-constraint constants are exported (grep / import-level invariant)
# ---------------------------------------------------------------------------


def test_constants_exported() -> None:
    """beta module must export MAX_GRAD_PER_C and MAX_GRAD_PER_GAMMA as Final[float],
    with the logit-gradient bound asserted against its principle-form derivation chain
    `σ'(0) · 2 · (β_max − β_min) = 0.25 · 2 · 31.9 = 15.95` (per Req 7 declaration +
    Req 30 derivation / A4-1).

    The literal `0.25 * 2 * 31.9` (rather than `beta.SIGMA_PRIME_AT_ZERO *
    beta.ANTIPODAL_INNER_EXTREME * (beta.BETA_MAX - beta.BETA_MIN)`) is used so that
    a future retune of any sub-constant forces this test to fail, exposing silent
    factor-collapse drift. `abs=1e-12` per `governance/spec.md req-gov-1` item 2
    (浮点闭式, tolerance matching FP-exact precision) + project convention for
    FP-exact constant-vs-literal comparisons.
    """
    assert hasattr(beta, "MAX_GRAD_PER_C")
    assert hasattr(beta, "MAX_GRAD_PER_CI")
    assert hasattr(beta, "MAX_GRAD_PER_GAMMA")
    assert isinstance(beta.MAX_GRAD_PER_C, float)
    assert isinstance(beta.MAX_GRAD_PER_CI, float)
    assert isinstance(beta.MAX_GRAD_PER_GAMMA, float)
    assert beta.MAX_GRAD_PER_C == pytest.approx(32.0, abs=1e-12), (
        f"actual={beta.MAX_GRAD_PER_C!r}; " + (f"MAX_GRAD_PER_C = {beta.MAX_GRAD_PER_C}, expected 32.0")
    )
    assert beta.MAX_GRAD_PER_GAMMA == pytest.approx(0.25 * 2 * 31.9, abs=1e-12), (
        f"actual={beta.MAX_GRAD_PER_GAMMA!r}; " + (f"MAX_GRAD_PER_GAMMA = {beta.MAX_GRAD_PER_GAMMA}, "
        f"expected σ'(0)·2·(β_max−β_min) = 0.25·2·31.9 = {0.25 * 2 * 31.9}")
    )


def test_max_grad_per_gamma_phase4_closed_form() -> None:
    """Phase-4 logit-gradient bound closed-form check (per wayfinder req-24 Beta Parameterization Space vs Operational Domain
    and decompmoe-skeleton req-20 Beta Parameterization Operational Domain — D1 Module-Level Constants declaration +
    Req 30 derivation chain / A4-1).

    Spec derivation: |∂logit/∂γ'|_max = 31·σ'(0)·|Cᵀc − 1|_max
                   = 31·0.25·2 = 15.5.
    Guards against silent divergence between the internal β-only bound
    (`_MAX_GRAD_BETA_PHASE4_INTERNAL`) and the exported logit bound
    (`MAX_GRAD_PER_GAMMA_PHASE4`) — derivation chain promise in
    `decompmoe.beta` L42-45.
    """
    assert beta.MAX_GRAD_PER_GAMMA_PHASE4 == pytest.approx(0.25 * 2 * 31.0, abs=1e-12), (
        f"actual={beta.MAX_GRAD_PER_GAMMA_PHASE4!r}; " + (f"MAX_GRAD_PER_GAMMA_PHASE4 = {beta.MAX_GRAD_PER_GAMMA_PHASE4}, "
        f"expected σ'(0)·2·31 = 0.25·2·31 = {0.25 * 2 * 31.0}")
    )


def test_max_grad_per_gamma_phase4() -> None:
    """Operational-domain Phase 4 worst case: γ' = 0, c = −C (antipodal) →
    |∂logit/∂γ'| == 15.5 within abs=1e-3.

    Spec: skeleton ADDED "Beta Parameterization Operational Domain":
    logit = β · (Cᵀc − 1); β^eff(γ') = 1 + 31·σ(γ') ⇒
    max |∂logit/∂γ'| = 31·σ'(0)·|Cᵀc − 1|_max = 31·0.25·2 = 15.5.
    (For β-only gradient bound see `test_max_grad_beta_phase4` below.)
    """
    gamma_p = torch.nn.Parameter(torch.tensor(0.0))
    C_unit = torch.zeros(16)
    with torch.no_grad():
        C_unit[0] = 1.0
    c_unit = -C_unit.clone()  # c = −C (antipodal worst case: Cᵀc − 1 = −2)
    logit = beta.phase4_inverse_temperature(gamma_p) * ((C_unit * c_unit).sum() - 1.0)
    grad = torch.autograd.grad(logit, gamma_p)[0]
    # Reference the principle-form derivation chain (not `beta.MAX_GRAD_PER_GAMMA_PHASE4`
    # which is itself derived as `ANTIPODAL_INNER_EXTREME * _MAX_GRAD_BETA_PHASE4_INTERNAL`
    # = `ANTIPODAL_INNER_EXTREME * 31.0 * SIGMA_PRIME_AT_ZERO`). This forces the test
    # to track all three factors (antipodal extreme, Phase-4 span, sigmoid-derivative
    # extreme). `abs=1e-6` per `CLAUDE.md §6 第 8 条` (autograd-vs-analytic comparison
    # tolerates FP error accumulation, distinct from 钉值零容差 floor of 1e-12 which
    # applies only to FP-exact constant-vs-literal).
    assert abs(grad.item()) == pytest.approx(
        beta.ANTIPODAL_INNER_EXTREME * 31.0 * beta.SIGMA_PRIME_AT_ZERO, abs=1e-6
    ), (
        f"actual={abs(grad.item())!r}; " + (f"Phase-4 worst case |∂logit/∂γ'| = {abs(grad.item())}, "
        f"expected 2·31·σ'(0) = "
        f"{beta.ANTIPODAL_INNER_EXTREME * 31.0 * beta.SIGMA_PRIME_AT_ZERO}")
    )


def test_max_grad_beta_phase4() -> None:
    """Operational-domain Phase 4 β-only gradient bound: |∂β^eff/∂γ'| == 7.75
    within abs=1e-3.

    Spec: β^eff(γ') = 1 + 31·σ(γ'); σ'(γ') = σ(γ')(1−σ(γ')) with
    max σ'(0) = 0.25; thus max |∂β^eff/∂γ'| = 31·0.25 = 7.75.
    (Distinct from MAX_GRAD_PER_GAMMA_PHASE4 = 15.5 which multiplies in
    the inner-product factor |Cᵀc − 1|_max = 2.)
    """
    gamma_p = torch.nn.Parameter(torch.tensor(0.0))
    beta_only = beta.phase4_inverse_temperature(gamma_p)
    grad = torch.autograd.grad(beta_only, gamma_p)[0]
    # Reference the renamed internal constant directly so the test tracks
    # any retune of the derivation chain (single source of truth — avoids
    # the inline-literal anti-pattern that would silently pass if the
    # derivation were ever generalized, e.g. to a non-symmetric sigmoid
    # extreme).
    assert abs(grad.item()) == pytest.approx(
        _MAX_GRAD_BETA_PHASE4_INTERNAL, abs=1e-3
    ), (
        f"actual={abs(grad.item())!r}; " + (f"Phase-4 worst case |∂β^eff/∂γ'| = {abs(grad.item())}, "
        f"expected {_MAX_GRAD_BETA_PHASE4_INTERNAL}")
    )


def test_max_grad_per_gamma_phase4_closed_form_docstring_cites_wayfinder_req24_and_skeleton_req20() -> None:
    doc = test_max_grad_per_gamma_phase4_closed_form.__doc__ or ""
    flat = " ".join(doc.split())
    assert "wayfinder req-24" in flat
    assert "decompmoe-skeleton req-20" in flat
    assert "Beta Parameterization Space vs Operational Domain" in flat
    assert "Beta Parameterization Operational Domain — D1 Module-Level Constants" in flat
    assert re.search(r"\bReq\.?\s*22\b", doc) is None
    lines = [line.strip() for line in doc.splitlines()]
    assert any(
        "wayfinder req-24" in line
        and "Beta Parameterization Space vs Operational Domain" in line
        for line in lines
    )
    assert any(
        "decompmoe-skeleton req-20" in line
        and "Beta Parameterization Operational Domain — D1 Module-Level Constants" in line
        for line in lines
    )
