#!/usr/bin/env python3
"""Re-measure the Monte-Carlo cross-seed figures the peer specs quote.

Context: change 2026-10-19-repair-voronoi-frame-attribution-and-mc-seed-provenance,
task 1.4.

The defect being corrected: `governance` req-gov-1 obligation 7 quoted a
cross-seed spread of `4.20e-5 deg` and a cross-seed SD of `1.353e-5 deg`, while
`src/decompmoe/sphere.py` quoted `3.68e-5 deg` and `1.53e-5 deg` -- FOR THE SAME
DECLARED SEED SET. Two sites, one seed set, two answers.

This script decides which site is right by re-running that exact set. It also
re-measures the three equal-area witness gaps, because
`tests/test_sphere.py::test_voronoi_angle_equal_area_witness_equal_area_
configurations` carried a second, independently stale triple.

`_great_circle_centroids` is a pure function of `(n, d_c)` with no RNG, so
`torch.manual_seed(0)` cannot explain any difference in those gaps. The
fixture is transcribed below and CROSS-CHECKED against the test's own function
rather than merely asserted to match it.

Run:  uv run python evidence/measure_mc_seeds.py
"""

from __future__ import annotations

import math
import statistics
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(_REPO / "src"))

import torch

from decompmoe import sphere

D_C = 16

# The seed set `governance` req-gov-1's Monte-Carlo Scenario DECLARES. Because
# the estimator is randomised, a figure quoted for a random variable is only
# meaningful alongside the seed set that produced it -- which is what makes a
# two-sites-one-seed-set disagreement decidable rather than a tolerance question.
DECLARED_SEEDS = (0, 1, 7, 42, 123, 999, 20260929, 31337)

# A second, consecutive run, included so the reported tolerance is checked
# against BOTH seed sets rather than only the favourable one.
CONSECUTIVE_SEEDS = tuple(range(20260929, 20260937))

# `governance`'s figures and `sphere.py`'s figures for the SAME seed set.
SITES = {
    "sphere.py:267  spread": 3.68e-5,
    "sphere.py:267  SD    ": 1.53e-5,
    "governance:28  spread": 4.20e-5,
    "governance:28  SD    ": 1.353e-5,
}


def great_circle_centroids(n: int, d_c: int) -> torch.Tensor:
    """Verbatim transcription of `tests/test_sphere.py::_great_circle_centroids`.

    Transcribed rather than imported because `tests/` is not on the static
    import path; `cross_check_fixture()` below proves the transcription is
    exact rather than trusting that it stays that way.
    """
    ring = torch.zeros(n, d_c)
    for i in range(n):
        angle = 2.0 * math.pi * i / n
        ring[i, 0] = math.cos(angle)
        ring[i, 1] = math.sin(angle)
    return ring


def cross_check_fixture() -> bool:
    """Compare the transcription against the test module's own function."""
    if str(_REPO / "tests") not in sys.path:
        sys.path.insert(0, str(_REPO / "tests"))
    try:
        from test_sphere import _great_circle_centroids as fixture
    except ImportError:
        return False
    return all(
        torch.equal(great_circle_centroids(n, D_C), fixture(n, D_C))
        for n in (8, 16, 32)
    )


def crosspolytope(n_c: int) -> torch.Tensor:
    """The `+-e_i` vertices: exactly equal-area spherical Voronoi cells."""
    return torch.cat([torch.eye(n_c), -torch.eye(n_c)], dim=0)


def report_seeds(label: str, centroids: torch.Tensor, seeds: tuple[int, ...],
                 canonical_deg: float) -> tuple[float, float]:
    """Sweep `voronoi_angle` across `seeds`, restoring the module default.

    The seed reaches the sampler through the module-level constant
    `VORONOI_AREA_SEED`, so overriding it per seed is the only supported way to
    vary the draw; the previous value is restored so this script leaves no
    trace on the imported module.
    """
    saved = sphere.VORONOI_AREA_SEED
    try:
        thetas = []
        for seed in seeds:
            sphere.VORONOI_AREA_SEED = seed
            thetas.append(math.degrees(sphere.voronoi_angle(centroids)))
    finally:
        sphere.VORONOI_AREA_SEED = saved

    gaps = [canonical_deg - t for t in thetas]
    spread = max(gaps) - min(gaps)
    sd = statistics.stdev(gaps)
    print(f"--- {label} ---")
    print(f"  seeds           : {list(seeds)}")
    print(f"  canonical (deg) : {canonical_deg:.7f}")
    print("  theta_hat (deg) : " + " ".join(f"{t:.7f}" for t in thetas))
    print("  gap (deg)       : " + " ".join(f"{g:.6e}" for g in gaps))
    print(f"  spread          : {spread:.4e}")
    print(f"  SD              : {sd:.4e}")
    print(f"  all gaps >= 0?  : {all(g >= 0 for g in gaps)}  "
          f"(Jensen one-sided bound)")
    print()
    return spread, sd


def report_witness_gaps() -> list[float]:
    """The three exactly-equal-area witnesses, under the test's own fixture."""
    torch.manual_seed(0)
    sphere.VORONOI_AREA_SEED = 20260929
    cases = (
        ("crosspolytope32", crosspolytope(D_C)),
        ("greatcircle16", great_circle_centroids(16, D_C)),
        ("greatcircle8", great_circle_centroids(8, D_C)),
    )
    print(f"--- equal-area witness gaps (seed {sphere.VORONOI_AREA_SEED}, "
          f"M={sphere.VORONOI_AREA_SAMPLES}) ---")
    gaps = []
    for name, centroids in cases:
        n_e = centroids.shape[0]
        theta = math.degrees(sphere.voronoi_angle(centroids))
        canonical = math.degrees(sphere.canonical_voronoi_angle(n_e, D_C))
        gap = canonical - theta
        gaps.append(gap)
        print(f"  {name:16s} N_e={n_e:2d}  theta={theta:.7f}  "
              f"canonical={canonical:.7f}  gap={gap:.6e}")
    print()
    return gaps


def main() -> int:
    checked = cross_check_fixture()
    print(f"fixture transcription matches tests/test_sphere.py: {checked}\n")

    centroids = crosspolytope(D_C)
    canonical_deg = math.degrees(sphere.canonical_voronoi_angle(32, D_C))

    spread, sd = report_seeds("DECLARED seed set", centroids,
                              DECLARED_SEEDS, canonical_deg)
    consec_spread, consec_sd = report_seeds(
        "consecutive seeds (second set)", centroids, CONSECUTIVE_SEEDS,
        canonical_deg)
    gaps = report_witness_gaps()

    print("=== verdict: two sites quoted different figures for ONE seed set ===")
    for label, quoted in SITES.items():
        measured = spread if "spread" in label else sd
        delta = abs(measured - quoted)
        print(f"  {label}  quoted {quoted:.4e}  measured {measured:.4e}  "
              f"delta {delta:.2e}  -> {'MATCH' if delta < 5e-8 else 'MISMATCH'}")

    five_sigma = 7.31e-05  # obligation 7's derived value
    observed = max(spread, consec_spread)
    print()
    print(f"  max gap across BOTH seed sets : {observed:.4e} deg")
    print(f"  derived 5 sigma (obligation 7) : {five_sigma:.4e} deg")
    print(f"  -> 5 sigma covers the observed spread: {five_sigma > observed}")

    print()
    print("  decompmoe-skeleton req-6 witness gaps : "
          "6.4561e-5 / 2.4817e-5 / 2.2667e-5")
    print(f"  measured                             : "
          f"{gaps[0]:.6e} / {gaps[1]:.6e} / {gaps[2]:.6e}")
    print("  tests/test_sphere.py claimed          : 6.5e-5 / 1.0e-4 / 0.0 "
          "(stale)")
    return 0 if checked else 1


if __name__ == "__main__":
    raise SystemExit(main())
