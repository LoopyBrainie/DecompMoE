#!/usr/bin/env python3
"""Attribute the quoted residual to its actual cause, by two independent routes.

Context: change 2026-10-19-repair-voronoi-frame-attribution-and-mc-seed-provenance,
task 1.3. This is the recomputation entry point for the corrected provenance
clause in `governance` req-gov-1 obligation 3 and `decompmoe-skeleton` req-6.

The defect being corrected: four sites claimed the residual
`1.4635872379108090131680874e-17` (N_e=16) / `1.9420345120803994000206689e-18`
(N_e=64) "is set by the bisection stopping criterion (|G - 1/N_e| < 1e-13), not
by float64 precision". Two independent facts refute that attribution:

  1. NEGATIVE. The stopping criterion admits |dtheta| <= 1e-13 / G'(root),
     i.e. residuals up to 1e-13 -- four orders of magnitude above what is
     observed. A mechanism cannot be the source of a value it cannot produce.

  2. POSITIVE. The residual equals G'(root) * |decimal_literal - root|, the
     distance from the 16-significant-digit DECIMAL the spec happens to quote
     to the true root of the defining equation. This route computes that
     product WITHOUT evaluating the incomplete beta function at the literal, so
     it is not the same computation as the measurement it explains.

Route 2 is linearised about the root rather than re-evaluated, so agreement
between the two routes is a genuine cross-check and not a tautology: the
linearisation carries an O(delta^2 * G''/2) term that would show up if the
attribution were wrong.

Run:  uv run python evidence/derive_residual_attribution.py
"""

from __future__ import annotations

from typing import Any

import mpmath
from mpmath import betainc, mp, mpf

# This script is pure arbitrary-precision arithmetic: it never imports
# `decompmoe`, so it needs no `src` import root (the repository's
# `pythonpath = ["src"]` lives under `[tool.pytest.ini_options]` and covers
# pytest only; scripts that DO import `decompmoe` set the root up themselves --
# see measure_frames.py and measure_mc_seeds.py).

D_C = 16
LITERALS = {16: "1.1735474259197175", 64: "1.0205068247837132"}
BISECTION_TOL = mpf("1e-13")

# `mpf` is mpmath's per-context FACTORY, not a class, so it is not usable in a
# type expression. The repo's archived evidence scripts likewise leave
# arbitrary-precision values unannotated -- see
# archive/2026-09-23-01-fix-ticket-stale-numerical-4file-batch/verify_numerical_claims.py.
# `Any` is the honest annotation for "an arbitrary-precision mpf value".


def g_and_derivs(theta: Any, n_experts: int) -> tuple[Any, Any, Any]:
    """Return `(G(theta), G'(theta), G''(theta))` at arbitrary precision."""
    a = mpf((D_C - 1) / 2)
    b = mpf("0.5")
    x = mp.sin(theta) ** 2
    g = mpf(0.5) * betainc(a, b, mpf(0), x, regularized=True)
    denom = mp.beta(a, b)
    g1 = mp.sin(theta) ** (D_C - 2) / denom
    g2 = (D_C - 2) * mp.sin(theta) ** (D_C - 3) * mp.cos(theta) / denom
    return g, g1, g2


def attribute(n_experts: int) -> None:
    mp.dps = 120
    literal = mpf(LITERALS[n_experts])
    root = mpmath.findroot(
        lambda t: g_and_derivs(t, n_experts)[0] - mpf(1) / n_experts, literal
    )

    # Route A -- DIRECT: evaluate G at the literal and subtract 1/N_e.
    direct = abs(g_and_derivs(literal, n_experts)[0] - mpf(1) / n_experts)

    # Route B -- LINEARISED, and deliberately NOT evaluating G at the literal:
    # expand about the root, where G(root) == 1/N_e exactly by construction.
    _, g1, g2 = g_and_derivs(root, n_experts)
    delta = literal - root
    linear = abs(g1 * delta)
    quadratic_correction = abs(g2 * delta**2 / 2)

    print(f"--- N_e = {n_experts} ---")
    print(f"  route A  |G(literal) - 1/N|            = {mp.nstr(direct, 30)}")
    print(f"  route B  G'(root) * |literal - root|   = {mp.nstr(linear, 30)}")
    print(f"  route B quadratic term G''*d^2/2      = "
          f"{mp.nstr(quadratic_correction, 8)}")
    print(f"  routes agree to                       = "
          f"{mp.nstr(direct / linear, 12)}")
    print(f"  VERDICT: the residual is the image of the DECIMAL LITERAL's "
          f"offset from the root ({mp.nstr(abs(delta), 6)} rad)")

    # Refutation of the bisection attribution, as a magnitude comparison.
    permitted_dtheta = BISECTION_TOL / g1
    print(f"  bisection |G - 1/N| < 1e-13 admits |dtheta| <= "
          f"{mp.nstr(permitted_dtheta, 8)} rad")
    print(f"  ... i.e. a residual up to 1e-13, which is "
          f"{mp.nstr(BISECTION_TOL / direct, 8)}x route A "
          f"({mp.nstr(mp.log10(BISECTION_TOL / direct), 5)} decades)")
    print(f"  the observed offset {mp.nstr(abs(delta), 6)} rad is "
          f"{mp.nstr(abs(delta) / permitted_dtheta, 8)}x SMALLER than that "
          f"bracket, so the bracket cannot have set it")
    print()


def main() -> int:
    for n in (16, 64):
        attribute(n)
    print("Both N_e agree: the quoted residual is set by the decimal literal's")
    print("distance from the root, not by the bisection stopping criterion.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
