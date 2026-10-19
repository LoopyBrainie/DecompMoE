#!/usr/bin/env python3
"""Measure both reference frames of the bisection Voronoi residual, separately.

Context: change 2026-10-19-repair-voronoi-frame-attribution-and-mc-seed-provenance,
task 1.2. This script is the recomputation entry point that `governance`
req-gov-1 obligation 4 now cites.

It reports, for each of N_e = 16 and N_e = 64:

  * the true closed-form root (mpmath, 60+ decimal digits)
  * the TRUE frame residual at the EXACT DECIMAL literal (mpf parsed from the
    literal's text, so the evaluation point carries no rounding of its own)
  * the IMPL frame residual at `float64(literal)` (the repository's own
    `_cap_area`, i.e. the path a reader would actually exercise)
  * the decomposition of the gap between them into
      G'(root) * |float64(lit) - root|   (the float64 representation error)
    + quadrature remainder                (`_betainc_regularized`'s own error)

The point of the two frames being reported separately is that they are NOT the
same quantity: for any 16-significant-digit decimal theta, `float64(theta)` is
not `theta`, so the two frames cannot coincide. Reporting one number under both
labels is the defect class C6 in `governance` req-gov-5.

Run:  uv run python evidence/measure_frames.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import mpmath
from mpmath import betainc, mp, mpf

# `pythonpath = ["src"]` lives under `[tool.pytest.ini_options]`, so it covers
# pytest only. A standalone `uv run python evidence/<script>.py` needs the
# import root set up by hand; that is what the three lines below do.
_SRC = Path(__file__).resolve().parents[4] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from decompmoe.sphere import _cap_area, canonical_voronoi_angle

D_C = 16  # MVP signature_dim. NOTE: `_cap_area`'s second parameter is d_c, not N_e.

# The 16-significant-digit literals the peer specs quote verbatim.
LITERALS: dict[int, str] = {
    16: "1.1735474259197175",
    64: "1.0205068247837132",
}

# The values those same literals carry in `governance` req-gov-1 obligation 4,
# per frame. Kept here so the script CHECKS the spec rather than restating it.
SPEC_TRUE_FRAME = {
    16: "1.4635872379108090131680874e-17",
    64: "1.9420345120803994000206689e-18",
}


def residual_true(theta: mpf, n_experts: int) -> mpf:
    """`G(theta) - 1/N_e` with G evaluated at an arbitrary-precision theta."""
    a = mpf((D_C - 1) / 2)
    return mpf(0.5) * betainc(a, mpf("0.5"), mpf(0), mp.sin(theta) ** 2,
                             regularized=True) - mpf(1) / n_experts


def g_prime(theta: mpf) -> mpf:
    """`G'(t) = sin^(d_c-2)(t) / B((d_c-1)/2, 1/2)` — positive on (0, pi/2)."""
    a = mpf((D_C - 1) / 2)
    return mp.sin(theta) ** (D_C - 2) / mp.beta(a, mpf("0.5"))


def report(n_experts: int, mp_dps: int) -> dict[str, str]:
    mp.dps = mp_dps
    literal_text = LITERALS[n_experts]
    literal = mpf(literal_text)
    root = mpmath.findroot(lambda t: residual_true(t, n_experts), literal)

    r_true = abs(residual_true(literal, n_experts))
    r_impl = abs(_cap_area(float(literal), D_C) - 1.0 / n_experts)
    deriv = g_prime(root)
    decimal_shift = deriv * abs(literal - root)
    float_shift = deriv * abs(mpf(float(literal)) - root)
    quadrature = mpf(r_impl) - float_shift

    print(f"--- N_e = {n_experts}   (d_c = {D_C}, mp.dps = {mp_dps}) ---")
    print(f"  decimal literal            : {literal_text}")
    print(f"  true root                  : {mp.nstr(root, 40)}")
    print(f"  literal - root             : {mp.nstr(literal - root, 8)} rad")
    print(f"  float64(literal)           : {float(literal)!r}")
    print(f"  float64(literal) - root    : {mp.nstr(mpf(float(literal)) - root, 8)} rad")
    print(f"  G'(root)                   : {mp.nstr(deriv, 17)}")
    print(f"  G' * |literal - root|      : {mp.nstr(decimal_shift, 8)}")
    print(f"  G' * |float64(lit) - root| : {mp.nstr(float_shift, 8)}")
    print(f"  TRUE frame residual        : {mp.nstr(r_true, 30)}")
    print(f"  IMPL frame residual        : {r_impl!r}")
    print(f"  quadrature remainder       : {mp.nstr(quadrature, 8)}")
    print(f"  frames coincide?           : "
          f"{'YES' if r_true == mpf(r_impl) else 'NO'}  "
          f"(ratio impl/true = {mp.nstr(mpf(r_impl) / r_true, 6)})")

    # The impl's own bisection output, and its residual there. This is what
    # tests/test_sphere.py::test_voronoi_residual_below_1e_minus_9 actually
    # exercises -- a third evaluation point, distinct from both frames above.
    out = canonical_voronoi_angle(n_experts, D_C)
    print(f"  impl bisection output      : {out!r}")
    print(f"  impl residual @ its output : "
          f"{abs(_cap_area(out, D_C) - 1.0 / n_experts)!r}")

    # The bisection stopping criterion is NOT the source of either frame value.
    tol = mpf("1e-13")
    print(f"  bisection |G-1/N|<1e-13 -> |dtheta| <= "
          f"{mp.nstr(tol / deriv, 8)} rad, hence residual up to 1e-13")
    print(f"  observed / 1e-13           : "
          f"1e-13 is {mp.nstr(tol / r_true, 6)}x the TRUE frame value, "
          f"{mp.nstr(tol / mpf(r_impl), 6)}x the IMPL frame value")
    print()

    return {
        "true": mp.nstr(r_true, 30),
        "impl": repr(r_impl),
        "spec_true": SPEC_TRUE_FRAME[n_experts],
    }


def main() -> int:
    # dps=120 so the 26-significant-digit spec literals sit far inside the
    # working precision and the comparison is decided by the value, not by
    # arithmetic noise in the last place.
    results = {n: report(n, mp_dps=120) for n in (16, 64)}

    print("=== spec agreement (prefix only; see round_check.py for the rounding) ===")
    ok = True
    for n, r in results.items():
        agrees = r["true"].startswith(r["spec_true"][:20])
        ok &= agrees
        print(f"  N_e={n}: measured {r['true']}")
        print(f"          spec     {r['spec_true']}  agrees={agrees}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
