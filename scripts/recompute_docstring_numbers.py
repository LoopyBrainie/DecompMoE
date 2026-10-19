"""Recompute every float64-closed number quoted in `src/decompmoe` docstrings.

Scope. This script settles label-vs-value pairings and reference-frame
attributions, i.e. the defect class a spec-side lint cannot reach. It reads
the literal out of the live docstring, recomputes it, and prints a verdict
per item. It changes no file.

Why stdlib+torch+mpmath. Every quantity here is a *float64 behaviour* claim
(what `sin(theta)**2` evaluates to, what the quadrature returns at a given
argument, where the `x >= 1.0` early return begins). Those are decided
exactly in float64. The two `abs`/`rel` columns of the
`_betainc_regularized` table are errors against a high-precision reference,
so they need mpmath, which arrives transitively via torch -> sympy (declared
deps are torch/torchvision only; see pyproject.toml).

THE REFERENCE FRAME IS LOAD-BEARING. `d = I_x(a,b)` has sensitivity
~1/(2*sqrt(1-x)) near x = 1, so near the right endpoint the two natural ways
of naming the argument differ by ~1e-12 in the RESULT:

    mpmath.mpf(x)        -> the exact BINARY value of the float the
                            implementation consumed (what the spec means by
                            "at the identical float argument")
    mpmath.mpf(repr(x))  -> the DECIMAL literal, a different number

Use `mpmath.mpf(x)`. Using `repr(x)` silently manufactures a ~1e-12 "error"
that does not exist -- the exact C6 defect this script exists to detect.

Run: `uv run python scripts/recompute_docstring_numbers.py`
"""

from __future__ import annotations

import importlib
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
# The console is gbk on this platform; without this the theta/degree labels
# below print as mojibake and the verdict table is unreadable.
sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]

# Imported via importlib rather than a top-level `from ... import` so the
# sys.path bootstrap above runs first without tripping E402.
sphere = importlib.import_module("decompmoe.sphere")
mpmath = importlib.import_module("mpmath")

mpmath.mp.dps = 50

ULP53 = 2.0**-53
PLATEAU_HALF_WIDTH = math.sqrt(ULP53)

_failures: list[str] = []


def report(claim: str, ok: bool, detail: str) -> None:
    tag = "PASS" if ok else "FAIL"
    print(f"  [{tag}] {claim}\n         {detail}")
    if not ok:
        _failures.append(claim)


def src_text(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def _norm(text: str) -> str:
    """Map U+2212 MINUS SIGN to ASCII '-' so docstring arithmetic parses."""
    return text.replace("\u2212", "-")


# --- claim 1: the `_betainc_regularized` x/θ table ------------------------
#
# Each row pairs an angle label with the float64 value of sin^2(that angle).
# A defect is a row whose printed x is not sin^2 of its own label.

_TABLE_ROW = re.compile(
    r"(?P<label>\u03b8\s*=\s*(?P<deg>[\d.]+)\u00b0|1\s*-\s*1\s*ulp)"
    r"\s+x\s*=\s*(?P<x>\d*\.\d+)"
    r"(?:\s+abs\s+(?P<abs>\S+))?"
    r"(?:\s+rel\s+(?P<rel>\S+))?"
)


def check_table() -> None:
    print("\n=== claim 1  _betainc_regularized docstring, angle/x pairing ===")
    doc = _norm(src_text("src/decompmoe/sphere.py"))
    rows = list(_TABLE_ROW.finditer(doc))
    if not rows:
        _failures.append("claim 1: table not found")
        print("  [FAIL] table rows not parsed")
        return

    for row in rows:
        label = " ".join(row.group("label").split())
        printed = float(row.group("x"))
        if row.group("deg") is not None:
            deg = float(row.group("deg"))
            expected = math.sin(math.radians(deg)) ** 2
            exact = printed == expected
            detail = (
                f"label {label!r}: printed x={printed!r} "
                f"sin^2({deg})={expected!r} "
                f"deficit(printed)={1 - printed:.6e} deficit(expected)={1 - expected:.6e}"
            )
            if not exact:
                ratio = (1 - printed) / (1 - expected)
                detail += f"  deficit ratio={ratio:.4g}"
            report(f"claim 1 row {label}", exact, detail)
        else:
            expected = math.nextafter(1.0, 0.0)
            exact = printed == expected
            report(
                f"claim 1 row {label!r}",
                exact,
                f"printed x={printed!r} nextafter(1.0,0)={expected!r}",
            )

    if any(row.group("abs") for row in rows):
        check_error_columns(rows)


def check_error_columns(rows: list[re.Match[str]]) -> None:
    """Validate the table's abs/rel columns against mpmath.

    The reference is `mpmath.mpf(x)` -- the exact binary value of the float
    the implementation consumed. Passing `repr(x)` instead shifts the
    reference by ~4e-17, which `I_x`'s ~1/(2*sqrt(1-x)) sensitivity near
    x = 1 amplifies into a ~1e-12 phantom error.
    """
    print("\n=== claim 1  _betainc_regularized docstring, abs/rel vs mpmath ===")
    a_exact, b_exact = mpmath.mpf("7.5"), mpmath.mpf("0.5")
    for row in rows:
        label = " ".join(row.group("label").split())
        x = float(row.group("x"))
        impl = sphere._betainc_regularized(x, 7.5, 0.5)
        exact = mpmath.betainc(a_exact, b_exact, 0, mpmath.mpf(x), regularized=True)
        delta = abs(mpmath.mpf(impl) - exact)
        rel = delta / exact
        if row.group("abs") is None:
            continue
        claimed_abs, claimed_rel = row.group("abs"), row.group("rel")
        ok_abs = mpmath.nstr(delta, 3) == mpmath.nstr(mpmath.mpf(claimed_abs), 3)
        ok_rel = mpmath.nstr(rel, 3) == mpmath.nstr(mpmath.mpf(claimed_rel), 3)
        report(
            f"claim 1 abs/rel row {label}",
            ok_abs and ok_rel,
            f"measured abs={mpmath.nstr(delta, 4)} rel={mpmath.nstr(rel, 4)} "
            f"vs printed abs={claimed_abs} rel={claimed_rel}",
        )


# --- claim 2: the 1-ulp neighbour -----------------------------------------
#
# `_cap_area` below 0.5 loses `sqrt(eps)/B((d_c-1)/2, 1/2)` as x -> 1, so a
# k-fold larger deficit means a k*k-fold larger argument gap. The docstring
# attributes `0.49999997735653384` to the 1-ulp neighbour; this checks which
# argument gap actually produces it.

def _cap_area_at_x(x: float, d_c: int) -> float:
    return 0.5 * sphere._betainc_regularized(x, (d_c - 1) / 2.0, 0.5)


def check_ulp_neighbours() -> None:
    print("\n=== claim 2  canonical_voronoi_angle docstring, 1-ulp attribution ===")
    d_c = 16
    doc = _norm(src_text("src/decompmoe/sphere.py"))
    m = re.search(
        r"at the 1-ulp neighbour the\s*\n?\s*helper returns `([\d.]+)`", doc
    )
    if not m:
        _failures.append("claim 2: quoted 1-ulp value not found")
        print("  [FAIL] quoted 1-ulp value not parsed")
        return
    printed = float(m.group(1))

    one = math.nextafter(1.0, 0.0)
    two = math.nextafter(one, 0.0)
    v1 = _cap_area_at_x(one, d_c)
    v2 = _cap_area_at_x(two, d_c)

    report(
        "claim 2 quoted value IS the 1-ulp neighbour",
        printed == v1,
        f"docstring={printed!r}  1-ulp={v1!r}  2-ulp={v2!r}"
        + (
            ""
            if printed == v1
            else f"  -> matches the 2-ulp neighbour instead: {printed == v2}"
        ),
    )
    print(f"         deficit 1-ulp={0.5 - v1:.6e}  2-ulp={0.5 - v2:.6e}  "
          f"printed={0.5 - printed:.6e}")
    print(f"         ratio(printed/1-ulp)={(0.5 - printed) / (0.5 - v1):.6f}")


# --- claim 3: G'' sign sweep ----------------------------------------------
#
# The docstring asserts in the present tense that a coarse stencil shows sign
# changes which are quadrature artefacts, while the HISTORY block at 183-194
# records that the current helper shows none. The branch that decides which
# sentence is true is the measured sign at each stencil width.

def _true_gpp(theta: float, d_c: int) -> float:
    a = (d_c - 1) / 2.0
    log_beta = math.lgamma(a) + math.lgamma(0.5) - math.lgamma(a + 0.5)
    return (d_c - 2) * math.sin(theta) ** (d_c - 3) * math.cos(theta) / math.exp(log_beta)


def check_gpp_signs() -> None:
    print("\n=== claim 3  voronoi_angle docstring, G'' sign across widths ===")
    d_c = 16
    lo, hi = math.radians(82.0), math.radians(88.0)
    n = 61
    grid = [lo + (hi - lo) * i / (n - 1) for i in range(n)]
    print("         h        sign changes over 82-88 deg      worst |stencil-true|/true")
    # Per-width bands, ~5x the measured worst: wide enough to survive a
    # different libm, far too tight to hide a wrong beta parameter.
    bands = {1e-2: 2e-3, 1e-3: 5e-5, 1e-4: 5e-6, 1e-5: 5e-4}
    for h, band in sorted(bands.items()):
        flips = 0
        worst = 0.0
        for theta in grid:
            stencil = (
                sphere._cap_area(theta + h, d_c)
                - 2 * sphere._cap_area(theta, d_c)
                + sphere._cap_area(theta - h, d_c)
            ) / (h * h)
            truth = _true_gpp(theta, d_c)
            if stencil * truth < 0:
                flips += 1
            if truth != 0.0:
                worst = max(worst, abs(stencil - truth) / abs(truth))
        print(f"         {h:<8g} {flips:<34d} {worst:.3e}")
        report(
            f"claim 3 no sign change, stencil matches closed form at h={h:g}",
            flips == 0 and worst <= band,
            f"sign changes={flips}, worst relative deviation={worst:.3e} "
            f"(band {band:g}); zero flips at every width is what retired the "
            f"'coarse stencil shows sign changes' claim",
        )


# --- claim 4 / 6: the pi/2 plateau and the N_e=2 frame split ---------------

def check_plateau_and_frame() -> None:
    print("\n=== claim 4  plateau width ===")
    print(f"         sqrt(2^-53)          = {PLATEAU_HALF_WIDTH!r}")
    print(f"         pi/2 - plateau_width = {math.pi / 2 - PLATEAU_HALF_WIDTH!r}")
    for d_c in (2, 4, 16, 32, 64):
        got = sphere.canonical_voronoi_angle(2, d_c)
        print(f"         canonical_voronoi_angle(2, {d_c:2d}) = {got!r}  "
              f"pi/2-got = {math.pi / 2 - got!r}")

    # Measure the plateau instead of restating its closed form. `_cap_area`
    # returns exactly 0.5 iff `math.sin(theta) == 1.0`, so the plateau is the
    # set of floats in [b, pi/2], b = pi/2 - ~sqrt(2^-53). Bisect for b.
    #
    # Update rule: pred(TRUE) <=> theta >= b. So a FALSE midpoint sits BELOW b
    # and the boundary is above it -> lo = mid; a TRUE midpoint sits AT OR
    # ABOVE b -> hi = mid. Inverting those two silently breaks the
    # pred(hi) == TRUE invariant and the search collapses onto lo.
    lo, hi = math.pi / 2 - 1e-6, math.pi / 2
    if math.sin(lo) == 1.0 or math.sin(hi) != 1.0:
        _failures.append("claim 4: plateau bracket does not straddle the edge")
        print("  [FAIL] bracket does not straddle the plateau edge")
    else:
        for _ in range(200):
            mid = (lo + hi) / 2
            if mid in (lo, hi):
                break
            if math.sin(mid) == 1.0:
                hi = mid
            else:
                lo = mid
        # lo ends up one step BELOW the plateau (last FALSE); the largest
        # float that still returns exactly 0.5 is hi.
        if math.sin(hi) != 1.0 or math.sin(lo) == 1.0:
            _failures.append("claim 4: bisection invariant broken")
            print("  [FAIL] bisection invariant broken: "
                  f"sin(hi)==1.0 is {math.sin(hi) == 1.0}, "
                  f"sin(lo)==1.0 is {math.sin(lo) == 1.0}")
        else:
            edge = hi
            measured = math.pi / 2 - edge
            print(f"         measured plateau width = {measured!r}")
            print(f"         (ratio to sqrt(2^-53) = {measured / PLATEAU_HALF_WIDTH:.6f})")
            report(
                "claim 4 measured plateau width is O(sqrt(2^-53))",
                0.99 <= measured / PLATEAU_HALF_WIDTH <= 1.01,
                f"largest float below pi/2 whose _cap_area is exactly 0.5 is "
                f"{edge!r} -> width {measured:.6e} rad vs sqrt(2^-53)="
                f"{PLATEAU_HALF_WIDTH:.6e} rad",
            )
            report(
                "claim 4 _cap_area == 0.5 exactly when sin(theta) == 1.0",
                sphere._cap_area(edge, 16) == 0.5
                and sphere._cap_area(math.nextafter(edge, 0.0), 16) != 0.5,
                f"at edge _cap_area={sphere._cap_area(edge, 16)!r}; one step below "
                f"{sphere._cap_area(math.nextafter(edge, 0.0), 16)!r}",
            )

    print("\n=== claim 6  N_e=2 residual frame split ===")
    got = sphere.canonical_voronoi_angle(2, 16)
    absolute = abs(got - math.pi / 2)
    relative = absolute / (math.pi / 2)
    print(f"         returned            = {got!r}")
    print(f"         absolute |th - pi/2| = {absolute:.6e}")
    print(f"         relative to pi/N_e  = {relative:.6e}")
    print("         decompmoe-skeleton req-6 Scenario claims absolute 1.0537e-8 / relative 6.71e-9")
    report(
        "claim 6 relative figure is the pi/N_e-normalised one",
        abs(relative - 6.71e-9) < 5e-12,
        f"relative={relative:.6e} is 6.71e-9; the DISTANCE to pi/2 is the "
        f"absolute {absolute:.6e} (=1.0537e-8), which is what the docstring "
        f"currently mislabels 6.71e-09 as",
    )


# --- claim 8: metrics.py `__all__` counts ----------------------------------

def check_public_surface() -> None:
    print("\n=== claim 8  _UR_WINDOW_STEPS comment, public-surface counts ===")
    submodules = [
        "beta", "config", "contracts", "distance", "experts", "extraction",
        "gating", "loss", "metrics", "safeguards", "schedule", "sphere", "viz",
    ]
    per_module: dict[str, list[str]] = {}
    for name in submodules:
        module = importlib.import_module(f"decompmoe.{name}")
        per_module[name] = list(module.__all__)

    union = sorted({n for names in per_module.values() for n in names})
    flat_sum = sum(len(names) for names in per_module.values())

    import decompmoe

    pkg_all = list(decompmoe.__all__)
    dunders = {"__version__", "__canonical_name__", "__alias__"}

    print(f"         submodules           = {len(submodules)}")
    print(f"         de-duplicated union  = {len(union)}")
    print(f"         un-deduplicated sum  = {flat_sum}")
    print(f"         package __all__      = {len(pkg_all)} "
          f"(= {len(union)} names + {len(dunders)} dunders -> {len(union) + len(dunders)})")

    report("claim 8 de-duplicated union is 76", len(union) == 76, f"got {len(union)}")
    report("claim 8 un-deduplicated sum is 77", flat_sum == 77, f"got {flat_sum}")
    report(
        "claim 8 package __all__ is 79",
        len(pkg_all) == len(union) + len(dunders),
        f"got {len(pkg_all)}",
    )

    metrics_src = src_text("src/decompmoe/metrics.py")
    comment = re.search(r"#.*?public surface at the (\d+)-name union", metrics_src)
    if not comment:
        _failures.append("claim 8: union-count comment not found")
        print("  [FAIL] comment mentioning the N-name union not parsed")
    else:
        claimed = int(comment.group(1))
        report(
            "claim 8 metrics.py comment states the true union size",
            claimed == len(union),
            f"comment says {claimed}, actual union is {len(union)}"
            + ("" if claimed == len(union) else "  <-- comment is wrong"),
        )


def main() -> int:
    print("Recomputing docstring numbers against the live tree.")
    print(f"ULP at 1.0 (2^-53) = {ULP53!r}")

    check_table()
    check_ulp_neighbours()
    check_gpp_signs()
    check_plateau_and_frame()
    check_public_surface()

    print("\n" + "=" * 70)
    if _failures:
        print(f"VERDICT: {len(_failures)} claim(s) DISCONFIRMED by recomputation")
        for f in _failures:
            print(f"  - {f}")
    else:
        print("VERDICT: every recomputed value matches its docstring")
    return 1 if _failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
