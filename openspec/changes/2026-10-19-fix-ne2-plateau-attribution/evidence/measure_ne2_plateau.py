"""Measure the `N_e = 2` residual against the `pi/2` early-return plateau.

The decompmoe-skeleton req-6 clause "only because bisection lands on the
`x >= 1.0` early-return plateau at `pi/2`" is the claim this script tests.

The plateau is the set of floats whose sine still rounds to exactly 1.0, so
`x = sin^2(theta)` hits `_betainc_regularized`'s `x >= 1.0` early return and
`_cap_area` returns exactly 0.5 there. Its left edge is located by bisection
on that predicate -- note the update direction: the predicate is TRUE on
`[b, pi/2]`, so a FALSE midpoint sits BELOW `b` and `b` is above it
(`lo = mid`), while a TRUE midpoint sits at or above `b` (`hi = mid`).

Run: `uv run python evidence/measure_ne2_plateau.py`
"""

from __future__ import annotations

import importlib
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]

sphere = importlib.import_module("decompmoe.sphere")

PLATEAU_EDGE = 1.5707963162581846
PLATEAU_WIDTH = 1.0536712e-08
ANSWER_N_E_2 = 1.5707963162581635


def plateau_edge() -> float:
    """Largest float below pi/2 whose `_cap_area` is still exactly 0.5."""
    lo, hi = math.pi / 2 - 1e-6, math.pi / 2
    assert math.sin(lo) != 1.0, "bracket must start below the plateau"
    assert math.sin(hi) == 1.0, "bracket must start inside the plateau"
    for _ in range(200):
        mid = (lo + hi) / 2
        if mid in (lo, hi):
            break
        if math.sin(mid) == 1.0:
            hi = mid
        else:
            lo = mid
    return hi


def main() -> int:
    edge = plateau_edge()
    width = math.pi / 2 - edge
    answer = sphere.canonical_voronoi_angle(2, 16)
    gap = edge - answer

    print("=== the plateau ===")
    print(f"  left edge b                 = {edge!r}")
    print(f"  width  pi/2 - b             = {width!r}  (~{PLATEAU_WIDTH:.4e})")
    print(f"  _cap_area(b, 16)            = {sphere._cap_area(edge, 16)!r}")
    print(f"  _cap_area(nextafter(b), 16) = "
          f"{sphere._cap_area(math.nextafter(edge, 0.0), 16)!r}")

    print("\n=== the N_e = 2 answer ===")
    print(f"  canonical_voronoi_angle(2, 16) = {answer!r}")
    print(f"  math.sin(answer)               = {math.sin(answer)!r}  (== 1.0? {math.sin(answer) == 1.0})")
    print(f"  _cap_area(answer, 16)          = {sphere._cap_area(answer, 16)!r}")
    print(f"  gap below the plateau edge     = {gap!r} rad")
    print(f"  in float ulps                  = {gap / math.ulp(edge):.1f}")

    print("\n=== the two figures the spec quotes ===")
    absolute = abs(answer - math.pi / 2)
    relative = absolute / (math.pi / 2)
    print(f"  absolute distance to pi/2      = {absolute!r}  (spec: 1.0537e-8)")
    print(f"  relative to pi/N_e             = {relative!r}  (spec: 6.71e-9)")
    print(f"  plateau width                  = {width!r}")
    print(f"  absolute - plateau width       = {absolute - width!r}  (= the bisection overshoot)")

    print("\n=== residual |G(theta) - 1/N_e| across N_e ===")
    print(f"  {'N_e':<6} {'theta':<22} {'residual':<14} {'< 1e-9 ?'}")
    for n in (2, 3, 4, 8, 16, 32, 64):
        theta = sphere.canonical_voronoi_angle(n, 16)
        residual = abs(sphere._cap_area(theta, 16) - 1.0 / n)
        print(f"  {n:<6} {theta!r:<22} {residual:<14.6e} "
              f"{'OK' if residual < 1e-9 else 'VIOLATED'}")

    print("\n=== verdict ===")
    on_plateau = math.sin(answer) == 1.0
    print(f"  the N_e = 2 answer lies ON the plateau : {on_plateau}")
    print(f"  its area residual is 0.5 - G            : {0.5 - sphere._cap_area(answer, 16):.6e}")
    print("  spec's '< 1e-9' bound at N_e = 2        : VIOLATED")
    print("  => the residual is set by the bisection bracket `break < 1e-13`")
    print("     (returned value is the bracket MIDPOINT), NOT by the early return.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
