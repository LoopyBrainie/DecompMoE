"""Guards for the numeric-frame corrections of change
`2026-12-23-fix-spec-numeric-frames-and-closed-forms`
(bucket session-review-2026-10-30/A-1).

Each test re-derives the corrected literal from its governing equation or
from the implementation frame, so that a later edit cannot silently restore
the stale value (mapping to `design.md`):

* `governance` req-gov-5 C1 instance: `-log10(5.01e-52) = 51.30016` (D6)
* `wayfinder` req-24: the two float64 readings of `γ*` name their cap (D5)
* `wayfinder` req-30: float64 `σ(γ)` saturates to `1.0` at `36.73680056967711` (D4)
* `wayfinder` req-12 / `decompmoe-skeleton` req-11: the `λ(step)` closed form (D8)
* `wayfinder` req-20 / `decompmoe-skeleton` req-22: the per-pair `D_chord` note (D7)
* `wayfinder` req-32: seed-0 resurrection Monte-Carlo readings (D9)
* `governance` req-gov-1: the angle-domain bias triple in one frame (D2)
* `governance` req-gov-1: the third gap ratio is not the same either way (D11)
* `governance` req-gov-1: the `N_e=17` pre-fix literal provenance (D6)
* `decompmoe-skeleton` req-20: the `math.log(15) − math.log(16)` impl reading (D10)
"""

from __future__ import annotations

import math

import pytest
import torch
from mpmath import betainc, findroot, mp, mpf, sin

from decompmoe import beta, loss, metrics, safeguards, schedule, sphere


def test_c1_instance_decimal_place_count_matches_magnitude() -> None:
    """`-log10(5.01e-52) = 51.30016`, not the stale `50.1`."""
    places = -math.log10(5.01e-52)
    assert places == pytest.approx(51.30016, abs=5e-6), f"actual={places!r}"
    assert places - 16 == pytest.approx(35.3, abs=0.05), f"actual={places - 16!r}"


def test_gamma_star_float64_reading_names_its_cap() -> None:
    """The float64 literals are the two cap readings, not one frame.

    `phase_beta_max(3, 55_999)` returns `15.999600000000001`, one ulp above the
    decimal `15.9996`; the two caps give the two float64 readings the spec
    distinguishes.
    """
    p_impl = (schedule.phase_beta_max(3, 55_999) - 0.1) / 31.9
    impl_reading = math.log(p_impl / (1.0 - p_impl))
    assert impl_reading == pytest.approx(-0.006319770250253427, abs=5e-19), (
        f"actual={impl_reading!r}"
    )
    p_literal = (15.9996 - 0.1) / 31.9
    literal_reading = math.log(p_literal / (1.0 - p_literal))
    assert literal_reading == pytest.approx(-0.006319770250253539, abs=5e-19), (
        f"actual={literal_reading!r}"
    )


def _sigma(g: float) -> float:
    return 1.0 / (1.0 + math.exp(-g))


def test_sigma_saturates_to_one_at_first_float_above_53_ln2() -> None:
    """float64 `σ(γ) == 1.0` from the first float at/above `53·ln 2` on."""
    threshold = 36.73680056967711
    assert threshold == math.nextafter(53.0 * math.log(2.0), math.inf), (
        f"actual={threshold!r}"
    )
    prev = math.nextafter(threshold, -math.inf)
    assert _sigma(prev) < 1.0, f"actual={_sigma(prev)!r}"
    assert _sigma(threshold) == 1.0, f"actual={_sigma(threshold)!r}"
    at_threshold = beta.inverse_temperature(
        torch.tensor(threshold, dtype=torch.float64)
    ).item()
    assert at_threshold == 32.0, f"actual={at_threshold!r}"
    below = beta.inverse_temperature(
        torch.tensor(prev, dtype=torch.float64)
    ).item()
    assert below < 32.0, f"actual={below!r}"


def test_lambda_closed_form_matches_implementation() -> None:
    """`λ(step) = 0.5·(1 − cos(π·(step − 26_000)/30_000))·0.001` in Phase 3."""
    for step in (26_000, 41_000, 55_999):
        want = 0.5 * (1.0 - math.cos(math.pi * (step - 26_000) / 30_000)) * 0.001
        got = loss._lambda_at(3, step)
        assert got == pytest.approx(want, abs=1e-15), f"actual={got!r} want={want!r}"


def test_d_chord_aggregate_is_not_sqrt_of_twice_mean_versine() -> None:
    """On ONE configuration, `D_chord ≠ √(2 · mean versine)` (Jensen gap).

    `C = [e_1, e_2, (e_1 + e_2)/√2]` in `d_c = 16`; the orthonormal basis is
    the Jensen-equality case where the two coincide.
    """
    c = torch.zeros(3, 16, dtype=torch.float64)
    c[0, 0] = 1.0
    c[1, 1] = 1.0
    c[2, 0] = c[2, 1] = 1.0 / math.sqrt(2.0)

    d_chord = float(metrics.D_chord(c))
    assert d_chord == pytest.approx(0.9816490972778182, abs=5e-17), (
        f"actual={d_chord!r}"
    )

    sims = c @ c.T
    iu = torch.triu_indices(3, 3, offset=1)
    versines = 1.0 - sims[iu[0], iu[1]]
    sqrt_twice_mean = math.sqrt(2.0 * float(versines.mean()))
    assert sqrt_twice_mean == pytest.approx(1.028197917921417, abs=5e-16), (
        f"actual={sqrt_twice_mean!r}"
    )
    assert d_chord - sqrt_twice_mean == pytest.approx(-0.046548820643598665, abs=5e-16), (
        f"actual={d_chord - sqrt_twice_mean!r}"
    )
    # The per-pair identity does hold: D_chord is the mean of √(2·versine_ij).
    per_pair_mean = float(torch.sqrt(2.0 * versines).mean())
    assert d_chord == pytest.approx(per_pair_mean, abs=1e-15), (
        f"actual={d_chord!r} per-pair mean={per_pair_mean!r}"
    )
    # Jensen equality case: the orthonormal basis has both sides equal to √2.
    orthonormal = float(metrics.D_chord(torch.eye(16, dtype=torch.float64)))
    assert orthonormal == pytest.approx(math.sqrt(2.0), abs=5e-16), (
        f"actual={orthonormal!r}"
    )


def test_resurrection_mc_readings_reproduce_at_seed_zero() -> None:
    """`wayfinder` req-32 readings, re-measured at `torch.manual_seed(0)`.

    Sample count `N = 200_000`, `d_c = 16`, `eps_std = 0.05`. Standard errors:
    the norm mean is a scaled chi(16) variable with
    `Var = σ²·d_c − E² = 1.2299e-3`, giving `SE = 7.84e-5`; the directional
    averages are bounded by their support (`SD ≤ 1` for cosine, `SD ≤ 90°`
    for the angle) so `SE ≤ 2.24e-3` / `0.20°`. Tolerances are 5σ.
    """
    torch.manual_seed(0)
    eps = torch.stack(
        [
            safeguards.resurrection_perturb_distribution(
                torch.ones(1), 0, eps_std=0.05, dim=16
            )
            for _ in range(200_000)
        ]
    )
    norm = eps.norm(dim=-1)
    assert float(norm.mean()) == pytest.approx(0.196810, abs=4e-4), (
        f"actual={float(norm.mean())!r}"
    )
    assert float(norm.mean()) == pytest.approx(0.196901, abs=1e-3), (
        f"actual={float(norm.mean())!r}"
    )

    donor = torch.zeros(16)
    donor[0] = 1.0
    perturbed = donor + eps
    perturbed = perturbed / perturbed.norm(dim=-1, keepdim=True)
    cos = perturbed @ donor
    assert float(cos.mean()) == pytest.approx(0.981715, abs=8e-5), (
        f"actual={float(cos.mean())!r}"
    )
    angle = torch.acos(cos.clamp(-1.0, 1.0)) * 180.0 / math.pi
    assert float(angle.mean()) == pytest.approx(10.7900, abs=2.3e-2), (
        f"actual={float(angle.mean())!r}"
    )

    bare = eps / norm.unsqueeze(-1)
    bare_cos = bare @ donor
    assert float(bare_cos.mean()) == pytest.approx(-0.00010654, abs=2.8e-3), (
        f"actual={float(bare_cos.mean())!r}"
    )
    bare_angle = torch.acos(bare_cos.clamp(-1.0, 1.0)) * 180.0 / math.pi
    assert float(bare_angle.mean()) == pytest.approx(90.0054, abs=0.17), (
        f"actual={float(bare_angle.mean())!r}"
    )
    gap = float(bare_angle.mean()) / float(angle.mean())
    assert gap == pytest.approx(8.34, abs=0.2), f"actual={gap!r}"


def test_angle_domain_bias_triple_is_measured_in_one_frame() -> None:
    """All three biases are |mpmath exact root − float64 output| at 50 digits."""
    mp.dps = 50

    def root_for(num_experts: int):
        def residual(th):
            return (
                mpf("0.5")
                * betainc(
                    mpf(15) / mpf(2), mpf("0.5"), 0, sin(th) ** 2, regularized=True
                )
                - mpf(1) / num_experts
            )

        return findroot(residual, mpf("1.1"))

    expected = {16: 3.53843862743e-14, 17: 3.37199205163e-14, 64: 1.64593646749e-14}
    for num_experts, literal in expected.items():
        root = root_for(num_experts)
        impl = sphere.canonical_voronoi_angle(num_experts, 16)
        bias = abs(mpf(root) - mpf(impl))
        assert float(bias) == pytest.approx(literal, abs=5e-26), (
            f"actual={float(bias)!r} (N_e={num_experts})"
        )


def test_third_gap_ratio_is_not_identical_either_way() -> None:
    """`governance` req-gov-1: the third ratio is `3.43e4×`, not `3.38e4×`."""
    five_sigma = 7.31e-5
    assert 26.8528 / five_sigma == pytest.approx(3.67e5, abs=500), (
        f"actual={26.8528 / five_sigma!r}"
    )
    assert 11.3373 / five_sigma == pytest.approx(1.55e5, abs=500), (
        f"actual={11.3373 / five_sigma!r}"
    )
    assert 2.5047 / five_sigma == pytest.approx(3.43e4, abs=500), (
        f"actual={2.5047 / five_sigma!r}"
    )
    stale = 2.4734 / five_sigma
    assert stale == pytest.approx(3.38e4, abs=500), f"actual={stale!r}"
    assert 2.5047 / five_sigma - stale == pytest.approx(428.18, abs=1.0), (
        f"actual={2.5047 / five_sigma - stale!r}"
    )
    relative_move = (2.5047 - 2.4734) / 2.4734
    assert relative_move == pytest.approx(0.0127, abs=5e-5), (
        f"actual={relative_move!r}"
    )


def test_n_e_17_prefix_literal_reproduces_the_gap() -> None:
    """`governance` req-gov-1: `|1.1658482974306132 − 1.165847| = 1.29743e-6`."""
    gap = abs(1.1658482974306132 - 1.165847)
    assert gap == pytest.approx(1.29743e-6, abs=5e-12), f"actual={gap!r}"


def test_gamma_reset_impl_frame_reading_is_the_two_log_value() -> None:
    """`decompmoe-skeleton` req-20: `math.log(15) − math.log(16)` is impl frame."""
    two_log = math.log(15) - math.log(16)
    assert two_log == pytest.approx(-0.064538521137571081, abs=5e-19), (
        f"actual={two_log!r}"
    )
    assert two_log == schedule.gamma_reset_for_phase4(16.0), (
        f"actual={two_log!r}"
    )
    # The single-log form is a different float64 number (7 ulps apart).
    assert abs(two_log - math.log(15 / 16)) > 0.0, (
        f"actual={abs(two_log - math.log(15 / 16))!r}"
    )
