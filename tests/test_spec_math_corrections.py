"""Guards for the numeric corrections of change
`2026-10-29-fix-session-review-spec-math-f01-f08`.

The session reviewer returned eight findings against the live specs; each one
was a wrong NUMBER in a normative sentence. These tests pin the CORRECTED
numbers so that a later edit cannot silently restore the wrong literal.

Every assertion here is a closed form (the repo's convention: a float closed
form is pinned with `pytest.approx(..., abs=...)`, an exactly-cancelling
integer-equivalent with `==`), and every one of them re-derives the value from
the spec's own governing equation rather than restating the spec's number.

Mapping to the findings:
  * F-03  `γ*` and its derivation, and the margin of the rounded derivation
  * F-04  the `-0.006318` margin in BOTH spaces (β-space and γ-space)
  * F-05  the γ-reset tolerance is the display literal's half-unit
  * F-06  the seed entry point of the cross-seed estimator
  * F-07  the declared `beta_effective` signature
  * F-01  the degenerate cross-head mean breaks the unit-norm bound
"""

from __future__ import annotations

import inspect
import math

import pytest
import torch

from decompmoe import extraction, schedule, sphere

#: The phase-3 exit cap the parameterization-space γ* threshold is derived from.
#: This is a reference bound only: Phase-2 entry γ reset uses the Phase-2 window,
#: and Phase-3 entry resets normal slots to γ_p3_init (see Req 7 Invariant 3).
_CAP = schedule.phase_beta_max(3, 55_999)


def _sigmoid(value: float) -> float:
    return 1.0 / (1.0 + math.exp(-value))


def _logit(probability: float) -> float:
    return math.log(probability / (1.0 - probability))


def test_gamma_star_saturation_threshold_matches_its_derivation() -> None:
    """F-03: `γ*` follows from the cap, not from a mislabelled σ.

    The spec derives the threshold from `β^param(γ) = 0.1 + 31.9·σ(γ)`
    saturating at `cap = phase_beta_max(3, 55_999) = 15.9996`, hence
    `σ(γ*) = (cap − 0.1)/31.9 = 0.498420062695924765`. This is a
    **parameterization-space** reference fact (evaluated at the unfrozen
    γ=0 value against the Phase-3 exit cap), NOT a Phase-3 operational
    saturation contract: Phase-3 entry resets normal slots to
    γ_p3_init = ln(3.9/28.0). The earlier label
    `0.49841943…` was off by `6.33e-7` and made the stated equality
    `γ* = logit(0.49841943…) = −0.006319770250253427` false on its left half.
    """
    sigma_gamma_star = (_CAP - 0.1) / 31.9
    assert sigma_gamma_star == pytest.approx(0.498420062695924765, abs=1e-15), (
        f"actual={sigma_gamma_star!r}"
    )
    gamma_star = _logit(sigma_gamma_star)
    assert gamma_star == pytest.approx(-0.0063197702502534928936, abs=1e-15), (
        f"actual={gamma_star!r}"
    )
    # The spec's float64 literal stays within a float64 ulp of that value.
    assert gamma_star == pytest.approx(-0.006319770250253427, abs=1e-16), (
        f"actual={gamma_star!r}"
    )
    # And the threshold really is the saturation point: at γ* the
    # parameterisation equals the cap.
    assert 0.1 + 31.9 * _sigmoid(gamma_star) == pytest.approx(_CAP, abs=1e-12), (
        f"actual={0.1 + 31.9 * _sigmoid(gamma_star)!r}"
    )


def test_gamma_star_margin_against_the_rounded_derivation() -> None:
    """F-03: the overshoot margin is `−2.507862e-07`, not `−2.0e-6`.

    `logit(0.498420)` sits BELOW the threshold, so it does not saturate — the
    qualitative conclusion holds; only the magnitude was wrong, by `7.97×`.
    """
    sigma_gamma_star = (_CAP - 0.1) / 31.9
    gamma_star = _logit(sigma_gamma_star)
    margin = _logit(0.498420) - gamma_star
    assert margin == pytest.approx(-2.507862e-07, abs=1e-12), f"actual={margin!r}"
    assert margin < 0.0, "the rounded derivation must overshoot past γ*"


def test_rounded_literal_margin_is_named_in_both_spaces() -> None:
    """F-04: the `-0.006318` margin lives in β-space; γ-space differs 8×.

    `1.41e-5` is correct in β-space (`β^param(−0.006318) − cap`); the γ-space
    gap is `1.7702503e-06`. The spec sentence sat next to `γ*`, so a reader
    took the literal for a γ-space figure.
    """
    sigma_gamma_star = (_CAP - 0.1) / 31.9
    gamma_star = _logit(sigma_gamma_star)
    beta_space = (0.1 + 31.9 * _sigmoid(-0.006318)) - _CAP
    gamma_space = abs(gamma_star - (-0.006318))
    assert beta_space == pytest.approx(1.4117605e-05, abs=1e-12), f"actual={beta_space!r}"
    assert gamma_space == pytest.approx(1.7702503e-06, abs=1e-12), f"actual={gamma_space!r}"
    # The two spaces must not be confused: they differ by ~8×.
    assert beta_space / gamma_space == pytest.approx(7.9759, abs=1e-3), (
        f"actual={beta_space / gamma_space!r}"
    )


def test_gamma_reset_tolerance_is_within_the_display_half_unit() -> None:
    """F-05: the tolerance may not exceed the display literal's half-unit.

    `wayfinder` req-26 rules out a tolerance wider than `5e-6` for the
    5-decimal literal `−0.06454`; `skeleton` req-20 and the matching test
    previously used `abs=1e-4`, which is `20 ×` that half-unit.
    """
    g_reset = schedule.gamma_reset_for_phase4(16.0)
    assert g_reset == pytest.approx(math.log(15.0 / 16.0), abs=1e-15), (
        f"actual={g_reset!r}"
    )
    distance_to_literal = abs(g_reset - (-0.06454))
    assert distance_to_literal == pytest.approx(1.4788e-06, abs=1e-09), (
        f"actual={distance_to_literal!r}"
    )
    assert distance_to_literal <= 5e-6, "the tightened tolerance must still hold"


def test_voronoi_area_seed_entry_point_is_the_module_constant(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """F-06: the estimator's seed is `VORONOI_AREA_SEED`, not the global RNG.

    `voronoi_angle` builds a PRIVATE `torch.Generator` seeded from the module
    constant, so `torch.manual_seed` cannot move it. The spec now names the
    entry point; this test pins the behaviour that statement rests on.
    """
    monkeypatch.setattr(sphere, "VORONOI_AREA_SAMPLES", 20_000)
    centroids = torch.eye(4, dtype=torch.float64)

    torch.manual_seed(1234)
    first = sphere.voronoi_angle(centroids)
    torch.manual_seed(4321)
    second = sphere.voronoi_angle(centroids)
    assert first == second, (
        "torch.manual_seed must not reach the private generator"
    )

    monkeypatch.setattr(sphere, "VORONOI_AREA_SEED", 7)
    third = sphere.voronoi_angle(centroids)
    assert third != first, "the module constant is the seed entry point"


def test_beta_effective_signature_matches_the_declared_contract() -> None:
    """F-07: three required positional args plus an optional `total_steps`.

    The spec used to declare "exactly 3 positional args", while the
    implementation also accepts `total_steps` (default `100_000`).
    """
    signature = inspect.signature(schedule.beta_effective)
    parameters = list(signature.parameters.values())
    required = [
        parameter.name
        for parameter in parameters
        if parameter.default is inspect.Parameter.empty
        and parameter.kind
        in (
            inspect.Parameter.POSITIONAL_ONLY,
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
        )
    ]
    assert required == ["gamma_p", "phase", "step"]
    assert signature.parameters["total_steps"].default == 100_000, (
        f"actual={signature.parameters['total_steps'].default!r}"
    )
    assert not any(parameter.name == "cfg" for parameter in parameters)

    cap_signature = inspect.signature(schedule.phase_beta_max)
    assert cap_signature.parameters["total_steps"].default == 100_000, (
        f"actual={cap_signature.parameters['total_steps'].default!r}"
    )


def test_degenerate_cross_head_mean_breaks_the_unit_norm_bound() -> None:
    """F-01: the unit-norm bound needs a precondition on the cross-head MEAN.

    Four heads projecting to `+e₀` and four to `−e₀` give every per-head
    projection norm `1.0`, yet the cross-head mean is exactly `0` and the
    pipeline returns `‖C_t‖₂ = 0.0`. Conditioning on the per-head norms is
    therefore insufficient — the spec now says so.
    """
    batch, heads, tokens, d_k, d_c = 1, 8, 1, 8, 16
    K = torch.zeros(batch, heads, tokens, d_k)
    V = torch.zeros(batch, heads, tokens, d_k)
    # `extract_C` contracts `torch.einsum("bhnd,hde->bhne", K, proj_W_K)`,
    # so the projections carry no batch dimension.
    W_K = torch.zeros(heads, d_k, d_c)
    W_V = torch.zeros(heads, d_k, d_c)
    bias = torch.zeros(batch, heads, d_c)
    bias[0, :4, 0] = 1.0
    bias[0, 4:, 0] = -1.0

    C = extraction.extract_C(K, V, W_K, W_V, bias, H_kv=heads, d_c=d_c)
    norms = C.norm(dim=-1)
    assert float(norms.max()) == pytest.approx(0.0, abs=1e-12), (
        f"actual={float(norms.max())!r}; " + ("the degenerate cross-head mean must collapse the output norm")
    )
