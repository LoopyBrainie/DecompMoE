"""Adjudicate the enumerated numeric claims in `src/decompmoe`'s docstrings.

Scope. This script settles label-vs-value pairings and reference-frame
attributions, i.e. the defect class a spec-side lint cannot reach. It reads
the literal out of the live docstring, recomputes it, and prints a verdict
per item. It changes no file.

The claims adjudicated here are the ones enumerated below -- 1 (the
`_betainc_regularized` error table), 2 (the 1-ulp attribution), 3 (the `G''`
sign sweep), 4 (the `pi/2` plateau), 6 (the `N_e = 2` frame split), 8 (the
package's public-surface counts), and the prose claims 9-15. There is no
claim 5 and no claim 7: the numbering has gaps, and this docstring used to
imply otherwise by claiming to cover "every" quoted number.

It does NOT cover every quoted number. The per-literal coverage of
`src/decompmoe/sphere.py`'s docstrings -- every prose figure, with an
explicit exemption list for the ones that cannot be recomputed -- belongs to
`tests/test_sphere_docstring_numeric_recompute.py`. This script owns the
MEASUREMENT and the CRITERION; that test owns the coverage. Both call the
same primitives below, so the two cannot drift apart -- which is the failure
mode that let a wrong figure survive behind a vacuous assertion.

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

import ast
import contextlib
import decimal
import importlib
import math
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, cast

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
# The console is gbk on this platform; without this the theta/degree labels
# below print as mojibake and the verdict table is unreadable.
#
# IMPORT-SAFE: this module is loaded by `tests/test_sphere_docstring_numeric_
# recompute.py` through importlib, and pytest's captured stdout is not
# guaranteed to carry `reconfigure`. A module-level AttributeError here would
# take the whole test module down, so the call is best-effort.
with contextlib.suppress(AttributeError):
    cast(Any, sys.stdout).reconfigure(encoding="utf-8")

# Imported via importlib rather than a top-level `from ... import` so the
# sys.path bootstrap above runs first without tripping E402.
sphere = importlib.import_module("decompmoe.sphere")
mpmath = importlib.import_module("mpmath")

mpmath.mp.dps = 50

ULP53 = 2.0**-53
PLATEAU_HALF_WIDTH = math.sqrt(ULP53)

_failures: list[str] = []
_records: list[tuple[str, bool, str]] = []


def report(claim: str, ok: bool, detail: str) -> bool:
    tag = "PASS" if ok else "FAIL"
    print(f"  [{tag}] {claim}\n         {detail}")
    _records.append((claim, ok, detail))
    if not ok:
        _failures.append(claim)
    return ok


def run_claim(fn: Callable[[], None]) -> list[tuple[str, bool, str]]:
    """Run a claim function and return the records it produced.

    The test module consumes the claims through this entry point instead of
    re-implementing them: the PARSING, the MEASUREMENT and the CRITERION stay
    in one place, so a guard cannot drift away from the tool that produced
    the numbers it checks.
    """
    start = len(_records)
    fn()
    return _records[start:]


# --- the shared measurement primitives -------------------------------------
#
# These are the SINGLE owner of every numeric comparison this repository
# makes about `src/decompmoe/sphere.py`'s docstrings. The verdict table below
# and `tests/test_sphere_docstring_numeric_recompute.py` both call them, so
# the criterion cannot drift between the two -- the failure mode that let a
# figure which is wrong by a factor of nine survive behind an assertion that
# was passing.


def printed_significant_digits(literal: str) -> int:
    """How many significant digits the printed literal carries.

    `1.09e-16` carries three, `0.4999998481030135` carries sixteen. Trailing
    zeros do not count (`Decimal.normalize` drops them), and a bare `1e-08`
    carries one.
    """
    return len(decimal.Decimal(literal).normalize().as_tuple().digits)


def matches_at_printed_precision(
    measured: float, printed: str, sig: int | None = None
) -> bool:
    """The printed literal must BE the measured value at its own precision.

    A tolerance band cannot do this job. A figure quoted at N significant
    digits carries a rounding error of ~0.5 * 10^-N relative, which is the
    SAME magnitude as a change in its own last digit -- so a band wide enough
    to admit the rounding also admits the typo. Rounding the measured value
    to the quoted precision is exact instead, and it is the form
    governance req-gov-1's "对账方式依数值类型二分" asks for.

    `sig` overrides the count derived from the literal; it exists for the
    figures quoted at a precision other than the one their literal shows
    (the req-6 numbers, quoted at seven significant digits).
    """
    if sig is None:
        sig = printed_significant_digits(printed)
    return float(printed) == float(f"{measured:.{sig}g}")


def error_columns_at(
    x: float, a: float = 7.5, b: float = 0.5
) -> tuple[float, float]:
    """`(abs, rel)` error of `_betainc_regularized` against mpmath.

    The reference is `mpmath.mpf(x)` -- the EXACT BINARY value of the float
    the implementation consumed. Passing `repr(x)` instead shifts the
    reference by ~4e-17, which `I_x`'s ~1/(2*sqrt(1-x)) sensitivity near
    x = 1 amplifies into a ~1e-12 phantom error.
    """
    impl = sphere._betainc_regularized(x, a, b)
    exact = mpmath.betainc(
        mpmath.mpf(a), mpmath.mpf(b), 0, mpmath.mpf(x), regularized=True
    )
    delta = abs(mpmath.mpf(impl) - exact)
    return float(delta), float(delta / exact)


def exact_cap_area(theta: float, d_c: int) -> mpmath.mpf:
    """The exact cap area `1/2 * I_{sin^2(theta)}((d_c-1)/2, 1/2)`."""
    a = mpmath.mpf(d_c - 1) / 2
    return mpmath.mpf(1) / 2 * mpmath.betainc(
        a,
        mpmath.mpf(1) / 2,
        0,
        mpmath.sin(mpmath.mpf(theta)) ** 2,
        regularized=True,
    )


def exact_root_angle(num_experts: int, d_c: int) -> mpmath.mpf:
    """The exact root of `G(theta) = 1/N_e` on `(0, pi/2]`, at 50 digits."""
    target = mpmath.mpf(1) / num_experts
    lo, hi = mpmath.mpf(0), mpmath.pi / 2
    for _ in range(200):
        mid = (lo + hi) / 2
        if exact_cap_area(mid, d_c) < target:
            lo = mid
        else:
            hi = mid
        if hi - lo < mpmath.mpf(10) ** (-(mpmath.mp.dps - 5)):
            break
    return (lo + hi) / 2


def angle_deviation_at(num_experts: int, d_c: int) -> float:
    """`|theta_impl - theta_exact_root|` in radians."""
    impl = sphere.canonical_voronoi_angle(num_experts, d_c)
    return float(abs(mpmath.mpf(impl) - exact_root_angle(num_experts, d_c)))


def area_residual_at(
    theta: float, num_experts: int, d_c: int, *, exact: bool
) -> float:
    """`|G(theta) - 1/N_e|` at the returned angle.

    `exact=True` uses the closed form; `exact=False` uses the
    implementation's own `_cap_area`. The two differ, and the docstring
    quotes both kinds, so they must not be conflated.
    """
    target = mpmath.mpf(1) / num_experts
    if exact:
        return float(abs(exact_cap_area(theta, d_c) - target))
    return float(abs(mpmath.mpf(sphere._cap_area(theta, d_c)) - target))


def cap_area_step_at(d_c: int = 16, h: float = 1e-7) -> tuple[float, float, float]:
    """`(G(pi/2), G(pi/2 - h), step)` from the implementation's own `_cap_area`."""
    at = sphere._cap_area(math.pi / 2, d_c)
    below = sphere._cap_area(math.pi / 2 - h, d_c)
    return at, below, abs(at - below)


def closed_form_inflation(deg: float) -> float:
    """The retired implementation's error function, in degrees.

    `e(theta) = arccos(1 - 2*sin(theta/2)) - theta` -- the chord magnitude
    mistaken for the versine. It is a closed form, so every figure the
    docstring quotes from it is recomputable even though the implementation
    that produced it is gone.
    """
    theta = math.radians(deg)
    return math.degrees(math.acos(1.0 - 2.0 * math.sin(theta / 2.0)) - theta)


def residual_factor_range(
    num_experts: int = 16, dims: tuple[int, ...] = (2, 4, 6, 8, 16, 32)
) -> tuple[float, float]:
    """The `(angle deviation / G residual)` range over `dims`.

    The docstring's "those are smaller by a factor of X-Y" compares two
    DIFFERENT quantities at the returned angle: the angle-domain deviation
    against the exact `G` residual. Both scale with the same offset from the
    root, so the ratio is INVARIANT against a one-ulp change of the returned
    angle -- which is what makes it worth pinning at all.
    """
    ratios = []
    for d_c in dims:
        theta = sphere.canonical_voronoi_angle(num_experts, d_c)
        deviation = angle_deviation_at(num_experts, d_c)
        residual = area_residual_at(theta, num_experts, d_c, exact=True)
        ratios.append(deviation / residual)
    return min(ratios), max(ratios)


def docstring_of(name: str) -> str:
    """The live docstring of `name`, read from the module's parsed source.

    `ast` rather than a whole-file regex: a regex over the file cannot tell
    a docstring's prose from the code around it.
    """
    tree = ast.parse(src_text("src/decompmoe/sphere.py"))
    holders = (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
    for node in ast.walk(tree):
        if not isinstance(node, holders):
            continue
        if getattr(node, "name", "<module>") != name:
            continue
        doc = ast.get_docstring(node, clean=True)
        if doc is not None:
            # U+2212 MINUS SIGN, not ASCII '-', so the patterns must see a
            # hyphen.
            return doc.replace("\u2212", "-")
    raise AssertionError(f"docstring for {name!r} not found")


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
        ok_abs = matches_at_printed_precision(float(delta), claimed_abs)
        ok_rel = matches_at_printed_precision(float(rel), claimed_rel)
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


def bisect_plateau_edge() -> float | None:
    """The largest float below `pi/2` whose `_cap_area` is exactly `0.5`.

    Found by BISECTION on the definitional property (`math.sin(theta) ==
    1.0`), so the measurement never depends on the closed form the
    docstring quotes. Returns `None` -- and records the failure -- when the
    bracket or the search invariant breaks.

    Update rule: pred(TRUE) <=> theta >= b. So a FALSE midpoint sits BELOW b
    and the boundary is above it -> lo = mid; a TRUE midpoint sits AT OR
    ABOVE b -> hi = mid. Inverting those two silently breaks the
    pred(hi) == TRUE invariant and the search collapses onto lo.
    """
    lo, hi = math.pi / 2 - 1e-6, math.pi / 2
    if math.sin(lo) == 1.0 or math.sin(hi) != 1.0:
        _failures.append("plateau: bracket does not straddle the edge")
        print("  [FAIL] bracket does not straddle the plateau edge")
        return None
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
        _failures.append("plateau: bisection invariant broken")
        print("  [FAIL] bisection invariant broken: "
              f"sin(hi)==1.0 is {math.sin(hi) == 1.0}, "
              f"sin(lo)==1.0 is {math.sin(lo) == 1.0}")
        return None
    return hi


def check_plateau_figures() -> None:
    """The plateau / `N_e = 2` figures the docstring prints as LITERALS.

    The RELATIONS between these figures were already guarded; the LITERALS
    were not. A docstring can print a wrong difference and still satisfy
    every relation it states, so "the relation holds" is not the same as
    "the number printed is the number measured" -- and the second is what
    a reader actually copies.
    """
    print("\n=== claim 18  canonical_voronoi_angle docstring, the plateau literals ===")
    doc = docstring_of("canonical_voronoi_angle")

    answer = re.search(
        r"canonical_voronoi_angle\(2, d_c\)`\s+returns\s+`([\d.]+)`", doc
    )
    argument = re.search(r"`x = sin\^2` is `([\d.]+)`", doc)
    agreement = re.search(
        r"agree to `([\d.e+-]+)` relative, the gap being the `([\d.e+-]+)` float",
        doc,
    )
    overshoot = re.search(r"the two differ by `([\d.e+-]+)`", doc)
    if not (answer and argument and agreement and overshoot):
        _failures.append("claim 18: the plateau literals not found")
        print("  [FAIL] the plateau literals not parsed")
        return

    # The `N_e = 2` answer and the argument it is evaluated at.
    got = sphere.canonical_voronoi_angle(2, 16)
    report(
        "claim 18 the N_e=2 answer IS the printed float",
        float(answer.group(1)) == got,
        f"measured={got!r} printed={answer.group(1)}",
    )
    x_2ulp = math.sin(got) ** 2
    report(
        "claim 18 the 2-ulp argument IS the printed float",
        float(argument.group(1)) == x_2ulp,
        f"measured={x_2ulp!r} printed={argument.group(1)}",
    )

    # The measured plateau width, from the same bisection claim 4 uses.
    edge = bisect_plateau_edge()
    if edge is None:
        return
    width = math.pi / 2 - edge
    _report_measurement(
        "claim 18 the width's relative agreement with 2^(-53/2)",
        abs(width - PLATEAU_HALF_WIDTH) / PLATEAU_HALF_WIDTH,
        agreement.group(1),
    )
    _report_measurement(
        "claim 18 the float grid near pi/2",
        math.ulp(1.0),
        agreement.group(2),
    )
    _report_measurement(
        "claim 18 the bisection's overshoot",
        abs((math.pi / 2 - got) - width),
        overshoot.group(1),
    )


def check_stencil_and_display_figures() -> None:
    """The stencil values and the two display literals the docstring prints.

    Same reason as `check_plateau_figures`: the relations were guarded, the
    printed numbers were not. The stencil's two values are a PAIR -- the
    measurement and the closed form it is compared against -- so a docstring
    that printed the right pair in the wrong order, or with one digit
    wrong, would satisfy every relation it states.
    """
    print("\n=== claim 19  docstring literals, the stencil pair and the displays ===")

    stencil_doc = docstring_of("_betainc_regularized")
    s = re.search(
        r"stencil `([\d.]+)` at\s+`h = ([\d.e+-]+)`, true `([\d.]+)`", stencil_doc
    )
    if not s:
        _failures.append("claim 19: the stencil literals not found")
        print("  [FAIL] the stencil literals not parsed")
        return
    theta = math.radians(82.6036)
    h = float(s.group(2))
    measured_stencil = (
        sphere._cap_area(theta + h, 16)
        - 2 * sphere._cap_area(theta, 16)
        + sphere._cap_area(theta - h, 16)
    ) / (h * h)
    _report_measurement(
        "claim 19 the stencil value", measured_stencil, s.group(1)
    )
    _report_measurement(
        "claim 19 the closed form beside it", _true_gpp(theta, 16), s.group(3)
    )

    # The argument reached from below, at the same float the step used.
    doc = docstring_of("canonical_voronoi_angle")
    argument = re.search(
        r"`x = math\.sin\(pi/2 - 1e-7\) \*\* 2 =\s+([\d.]+)`", doc
    )
    if not argument:
        _failures.append("claim 19: the pi/2-1e-7 argument not found")
        print("  [FAIL] the pi/2-1e-7 argument not parsed")
        return
    _report_measurement(
        "claim 19 the argument reached from below",
        math.sin(math.pi / 2 - 1e-7) ** 2,
        argument.group(1),
    )

    # The size of the true step, quoted at two significant digits.
    step = re.search(
        r"continuous there to\s+`([\d.e+-]+)`, the size of the true step", doc
    )
    if not step:
        _failures.append("claim 19: the continuity step display not found")
        print("  [FAIL] the continuity step display not parsed")
        return
    true_step = float(mpmath.mpf(1) / 2 - exact_cap_area(math.pi / 2 - 1e-7, 16))
    _report_measurement("claim 19 the continuity step", true_step, step.group(1))

    # The MVP angle, quoted in degrees at four significant digits.
    angle_doc = docstring_of("voronoi_angle")
    display = re.search(r"canonical\(16, 16\) =\s+([\d.]+)\u00b0", angle_doc)
    if not display:
        _failures.append("claim 19: the MVP angle display not found")
        print("  [FAIL] the MVP angle display not parsed")
        return
    measured_deg = math.degrees(sphere.canonical_voronoi_angle(16, 16))
    _report_measurement("claim 19 the MVP angle in degrees", measured_deg, display.group(1))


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
    edge = bisect_plateau_edge()
    if edge is not None:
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


# --- the prose claims ------------------------------------------------------
#
# Everything above adjudicates a figure the docstrings quote in a TABLE or
# in a short parenthetical. The claims below adjudicate the ones quoted in
# PROSE, where a wrong figure has no structure to betray it: the MVP point,
# the small-x side, the angle-domain deviation table, the impl-internal
# residuals, the pi/2 step, the G'' magnitude, and the retired
# implementation's closed-form inflation.
#
# Every one of them is a MEASUREMENT: the figure is recomputed from the live
# code (or, for the retired implementation, from the closed form that
# describes it) and compared against the literal the docstring prints, at
# the literal's own precision.


def _report_measurement(
    label: str,
    measured: float,
    printed: str,
    *,
    sig: int | None = None,
    note: str = "",
) -> bool:
    """Compare one measured figure against the literal the docstring prints."""
    digits = sig if sig is not None else printed_significant_digits(printed)
    expected = float(f"{measured:.{digits}g}")
    ok = float(printed) == expected
    report(
        label,
        ok,
        f"measured={measured:.10g} printed={printed} "
        f"(the measured value at {digits} significant digit(s) is {expected:.10g})"
        + (f"  {note}" if note else ""),
    )
    return ok


def check_mvp_point_error() -> None:
    print("\n=== claim 9  _betainc_regularized docstring, MVP point error ===")
    doc = docstring_of("_betainc_regularized")
    m = re.search(
        r"at the MVP point \(`a = 7\.5`, `b = 1/2`,\s*`x = ([\d.]+)`\) "
        r"it is `([\d.e+-]+)` \(relative `([\d.e+-]+)`\)",
        doc,
    )
    if not m:
        _failures.append("claim 9: MVP point figures not found")
        print("  [FAIL] MVP point figures not parsed")
        return
    x = float(m.group(1))
    abs_err, rel_err = error_columns_at(x, 7.5, 0.5)
    _report_measurement("claim 9 MVP point abs", abs_err, m.group(2))
    _report_measurement("claim 9 MVP point rel", rel_err, m.group(3))


def check_small_x_errors() -> None:
    print("\n=== claim 10  _betainc_regularized docstring, small-x errors ===")
    doc = docstring_of("_betainc_regularized")
    m = re.search(
        r"the errors are\s*`([\d.e+-]+)` at `x = ([\d.e+-]+)`, "
        r"`([\d.e+-]+)` at `x = ([\d.e+-]+)` and `([\d.e+-]+)` at\s*"
        r"`x = ([\d.e+-]+)`",
        doc,
    )
    if not m:
        _failures.append("claim 10: small-x figures not found")
        print("  [FAIL] small-x figures not parsed")
        return
    pairs = (
        (m.group(1), m.group(2)),
        (m.group(3), m.group(4)),
        (m.group(5), m.group(6)),
    )
    for abs_lit, x_lit in pairs:
        abs_err, _rel = error_columns_at(float(x_lit), 0.5, 0.5)
        _report_measurement(
            f"claim 10 small-x abs at x = {x_lit}", abs_err, abs_lit
        )


def check_angle_deviation_table() -> None:
    print("\n=== claim 11  canonical_voronoi_angle docstring, angle-domain deviation ===")
    doc = docstring_of("canonical_voronoi_angle")
    block = re.search(
        r"in \*\*radians\*\* \(exact root taken at 50 decimal\s+digits\) is\s*"
        r"(.*?)\s*These are NOT the `G` residuals",
        doc,
        re.DOTALL,
    )
    if not block:
        _failures.append("claim 11: angle-deviation table not found")
        print("  [FAIL] angle-deviation table not located")
        return
    pairs = re.findall(r"d_c=(\d+)\s+([\d.e+-]+)", block.group(1))
    if len(pairs) != 6:
        _failures.append(f"claim 11: expected 6 deviation rows, found {len(pairs)}")
        print(f"  [FAIL] expected 6 deviation rows, found {len(pairs)}")
        return
    for d_c_lit, value_lit in pairs:
        measured = angle_deviation_at(16, int(d_c_lit))
        _report_measurement(
            f"claim 11 angle deviation at d_c={d_c_lit}", measured, value_lit
        )

    m = re.search(r"e\.g\.\s+`([\d.e+-]+)`\s+vs\s+`([\d.e+-]+)`\s+at\s+`d_c\s*=\s*16`", doc)
    if not m:
        _failures.append("claim 11: the G residual figure not found")
        print("  [FAIL] the G residual figure not parsed")
        return
    theta = sphere.canonical_voronoi_angle(16, 16)
    measured = area_residual_at(theta, 16, 16, exact=True)
    _report_measurement(
        "claim 11 G residual at d_c=16 (exact G at the returned theta)",
        measured,
        m.group(1),
        note="the angle-domain deviation is the OTHER quantity and is checked above",
    )


def check_impl_residuals() -> None:
    print("\n=== claim 12  canonical_voronoi_angle docstring, impl-internal residuals ===")
    doc = docstring_of("canonical_voronoi_angle")
    m = re.search(
        r"impl-internal\s+residual is `([\d.e+-]+)`\s+at\s+`\((\d+), (\d+)\)`, "
        r"`([\d.e+-]+)`\s+at\s+`\((\d+), (\d+)\)`\s+and\s+"
        r"`([\d.e+-]+)`\s+at\s+`\((\d+), (\d+)\)`",
        doc,
    )
    if not m:
        _failures.append("claim 12: impl-internal residual figures not found")
        print("  [FAIL] impl-internal residual figures not parsed")
        return
    triples = (
        (m.group(1), int(m.group(2)), int(m.group(3))),
        (m.group(4), int(m.group(5)), int(m.group(6))),
        (m.group(7), int(m.group(8)), int(m.group(9))),
    )
    for value_lit, n_e, d_c in triples:
        theta = sphere.canonical_voronoi_angle(n_e, d_c)
        measured = area_residual_at(theta, n_e, d_c, exact=False)
        _report_measurement(
            f"claim 12 impl-internal residual at ({n_e}, {d_c})",
            measured,
            value_lit,
            note="the implementation's own G at the angle it returned",
        )


def check_n_e_3_example() -> None:
    print("\n=== claim 13  canonical_voronoi_angle docstring, the N_e=3 example ===")
    doc = docstring_of("canonical_voronoi_angle")
    m = re.search(r"canonical_voronoi_angle\(3, 16\) = ([\d.]+)", doc)
    if not m:
        _failures.append("claim 13: the N_e=3 example not found")
        print("  [FAIL] the N_e=3 example not parsed")
        return
    measured = sphere.canonical_voronoi_angle(3, 16)
    printed = m.group(1)
    # A float64 CLOSED FORM: the printed literal must BE the returned float.
    report(
        "claim 13 canonical_voronoi_angle(3, 16) IS the printed float",
        float(printed) == measured,
        f"measured={measured!r} printed={printed!r}",
    )


def check_pi2_step() -> None:
    print("\n=== claim 14  canonical_voronoi_angle docstring, the pi/2 step ===")
    doc = docstring_of("canonical_voronoi_angle")
    m = re.search(
        r"`_cap_area\(pi/2, 16\)`\s*= ([\d.]+)\s*"
        r"`_cap_area\(pi/2 - 1e-7, 16\)`\s*= ([\d.]+)",
        doc,
    )
    s = re.search(
        r"a step of `([\d.e+-]+)`, which IS the true step\s+—\s+"
        r"`([\d.e+-]+)`\s+at this\s+same float argument,\s+"
        r"`([\d.e+-]+)`\s+at exact",
        doc,
    )
    if not m or not s:
        _failures.append("claim 14: the pi/2 step figures not found")
        print("  [FAIL] the pi/2 step figures not parsed")
        return
    at, below, impl_step = cap_area_step_at(16, 1e-7)
    report(
        "claim 14 _cap_area(pi/2, 16) is exactly 0.5",
        float(m.group(1)) == at == 0.5,
        f"measured={at!r} printed={m.group(1)}",
    )
    report(
        "claim 14 _cap_area(pi/2 - 1e-7, 16) IS the printed float",
        float(m.group(2)) == below,
        f"measured={below!r} printed={m.group(2)}",
    )
    _report_measurement(
        "claim 14 the step at the same float argument", impl_step, s.group(1)
    )
    _report_measurement(
        "claim 14 the step at the same float argument (restated)",
        impl_step,
        s.group(2),
    )
    exact_step = float(mpmath.mpf(1) / 2 - exact_cap_area(math.pi / 2 - 1e-7, 16))
    _report_measurement(
        "claim 14 the true step at exact pi/2 - 1e-7", exact_step, s.group(3)
    )


def check_gpp_magnitude_and_stencil() -> None:
    print("\n=== claim 15  voronoi_angle docstring, G'' magnitude and stencil error ===")
    doc = docstring_of("voronoi_angle")
    m = re.search(r"runs `\+?([\d.]+)`\u2026`\+?([\d.]+)`", doc)
    if not m:
        _failures.append("claim 15: the G'' range figures not found")
        print("  [FAIL] the G'' range figures not parsed")
        return
    lo, hi = math.radians(82.0), math.radians(88.0)
    n = 61
    grid = [lo + (hi - lo) * i / (n - 1) for i in range(n)]
    values = [_true_gpp(theta, 16) for theta in grid]
    _report_measurement(
        "claim 15 G'' minimum over 82-88 deg", min(values), m.group(1)
    )
    _report_measurement(
        "claim 15 G'' maximum over 82-88 deg", max(values), m.group(2)
    )

    s = re.search(
        r"so `h = ([\d.e+-]+)`\s+is already the optimum at `([\d.]+)\u00b0`\s+"
        r"\(`rel = ([\d.e+-]+)`\)\s+and every smaller `h`\s+makes it WORSE\s+"
        r"\(`h = ([\d.e+-]+)`\s+\u2192\s+`([\d.e+-]+)`\)",
        doc,
    )
    if not s:
        _failures.append("claim 15: the stencil-error figures not found")
        print("  [FAIL] the stencil-error figures not parsed")
        return
    h_opt = float(s.group(1))
    angle = float(s.group(2))
    h_small = float(s.group(4))
    theta = math.radians(angle)
    truth = _true_gpp(theta, 16)

    def stencil_rel(h: float) -> float:
        stencil = (
            sphere._cap_area(theta + h, 16)
            - 2 * sphere._cap_area(theta, 16)
            + sphere._cap_area(theta - h, 16)
        ) / (h * h)
        return abs(stencil - truth) / abs(truth)

    _report_measurement(
        f"claim 15 stencil rel at h={h_opt:g}", stencil_rel(h_opt), s.group(3)
    )
    _report_measurement(
        f"claim 15 stencil rel at h={h_small:g}", stencil_rel(h_small), s.group(5)
    )
    # The ORDERING is the load-bearing half of the sentence: the stencil
    # error is dominated by the quadrature, not by truncation, so shrinking
    # the step makes it worse.
    report(
        "claim 15 the optimum step beats the smaller one by an order of magnitude",
        stencil_rel(h_opt) * 10 < stencil_rel(h_small),
        f"rel(h={h_opt:g})={stencil_rel(h_opt):.3e} "
        f"rel(h={h_small:g})={stencil_rel(h_small):.3e}",
    )


def check_retired_inflation() -> None:
    print("\n=== claim 16  voronoi_angle docstring, the retired implementation ===")
    doc = docstring_of("voronoi_angle")
    m = re.search(
        r"over the sampled grid \(([^)]*)\)\s+by\s+`([^`]+)`",
        doc,
    )
    if not m:
        _failures.append("claim 16: the retired inflation grid not found")
        print("  [FAIL] the retired inflation grid not parsed")
        return
    angles = [float(a.replace("\u00b0", "")) for a in m.group(1).split("/")]
    values = [
        v.strip().lstrip("+").rstrip("\u00b0") for v in m.group(2).split("/")
    ]
    for angle, value_lit in zip(angles, values, strict=True):
        _report_measurement(
            f"claim 16 retired inflation at {angle:g} deg",
            closed_form_inflation(angle),
            value_lit,
        )

    p = re.search(
        r"true peak `\+?([\d.]+)\u00b0`\s+at\s+"
        r"`\u03b8\* = 2\u00b7arcsin\(1/3\) = ([\d.]+)\u00b0`",
        doc,
    )
    if not p:
        _failures.append("claim 16: the retired inflation peak not found")
        print("  [FAIL] the retired inflation peak not parsed")
        return
    theta_star = math.degrees(2 * math.asin(1 / 3))
    _report_measurement("claim 16 the retired inflation peak", closed_form_inflation(theta_star), p.group(1))
    _report_measurement("claim 16 the peak angle", theta_star, p.group(2))

    e = re.search(
        r"\(`e\(180\u00b0\) = ([\d.]+)`, `e\(0\.5\u00b0\) = \+?([\d.]+)\u00b0`,\s*"
        r"`e\(179\u00b0\) = \+?([\d.]+)\u00b0`\)",
        doc,
    )
    if not e:
        _failures.append("claim 16: the retired inflation end points not found")
        print("  [FAIL] the retired inflation end points not parsed")
        return
    _report_measurement("claim 16 retired inflation at 180 deg", closed_form_inflation(180.0), e.group(1))
    _report_measurement("claim 16 retired inflation at 0.5 deg", closed_form_inflation(0.5), e.group(2))
    _report_measurement("claim 16 retired inflation at 179 deg", closed_form_inflation(179.0), e.group(3))

    c = re.search(r"where the canonical answer is `([\d.]+)\u00b0`", doc)
    if not c:
        _failures.append("claim 16: the crosspolytope canonical angle not found")
        print("  [FAIL] the crosspolytope canonical angle not parsed")
        return
    # A crosspolytope in d_c = 16 dimensions has 2 * 16 = 32 sites.
    measured = math.degrees(sphere.canonical_voronoi_angle(32, 16))
    _report_measurement(
        "claim 16 the crosspolytope canonical angle",
        measured,
        c.group(1),
        note="canonical_voronoi_angle(32, 16) in degrees",
    )


def check_residual_factor_range() -> None:
    print("\n=== claim 17  canonical_voronoi_angle docstring, the residual factor range ===")
    doc = docstring_of("canonical_voronoi_angle")
    m = re.search(r"smaller by\s+a factor of ([\d.]+)\u2013([\d.]+)", doc)
    if not m:
        _failures.append("claim 17: the residual factor range not found")
        print("  [FAIL] the residual factor range not parsed")
        return
    low, high = residual_factor_range()
    _report_measurement("claim 17 the factor range's lower end", low, m.group(1))
    _report_measurement("claim 17 the factor range's upper end", high, m.group(2))


def main() -> int:
    print("Recomputing docstring numbers against the live tree.")
    print(f"ULP at 1.0 (2^-53) = {ULP53!r}")

    check_table()
    check_ulp_neighbours()
    check_gpp_signs()
    check_plateau_and_frame()
    check_public_surface()
    check_mvp_point_error()
    check_small_x_errors()
    check_angle_deviation_table()
    check_impl_residuals()
    check_n_e_3_example()
    check_pi2_step()
    check_gpp_magnitude_and_stencil()
    check_retired_inflation()
    check_residual_factor_range()
    check_plateau_figures()
    check_stencil_and_display_figures()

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
