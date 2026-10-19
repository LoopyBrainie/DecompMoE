"""Recompute every float64-closed number quoted in `decompmoe.sphere`'s docstrings.

The sphere docstrings carry a measured error table, a ULP-neighbour
attribution, a named plateau width, and a two-frame residual split. Each is a
quantitative claim that a reader cannot check by eye, and prose carries no
executable guard, so this module re-derives them from the live source and
fails if a literal drifts away from what the code actually does.

Two frames must not be confused here. `d = I_x(a, b)` has sensitivity
~1/(2*sqrt(1-x)) near `x = 1`, so the exact binary value of a float argument
and its decimal `repr` differ by ~4e-17 and can differ by ~1e-12 in the
RESULT. The spec's wording is "at the identical float argument the
implementation consumed", so the reference is always `mpmath.mpf(x)`.
Using `repr(x)` manufactures a phantom error.
"""

from __future__ import annotations

import ast
import inspect
import math
import re

import mpmath
import pytest

from decompmoe import sphere

mpmath.mp.dps = 50

ULP53 = 2.0**-53
PLATEAU_HALF_WIDTH = math.sqrt(ULP53)

_TABLE_ROW = re.compile(
    r"(?P<label>\u03b8\s*=\s*(?P<deg>[\d.]+)\u00b0|1\s*-\s*1\s*ulp)"
    r"\s+x\s*=\s*(?P<x>\d*\.\d+)"
    r"(?:\s+abs\s+(?P<abs>\S+))?"
    r"(?:\s+rel\s+(?P<rel>\S+))?"
)


def _docstring(name: str) -> str:
    """The live docstring of `name`, read from the module's parsed source."""
    tree = ast.parse(inspect.getsource(sphere))
    holders = (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
    for node in ast.walk(tree):
        if not isinstance(node, holders):
            continue
        label = getattr(node, "name", "<module>")
        if label == name:
            doc = ast.get_docstring(node, clean=False)
            if doc is not None:
                # U+2212 MINUS SIGN, not ASCII '-': the table's `1 - 1 ulp`
                # row is written with it, so patterns must see a hyphen.
                return doc.replace("\u2212", "-")
    raise AssertionError(f"docstring for {name!r} not found")


def _capture(pattern: str, text: str) -> str:
    """Group 1 of `pattern`, failing loudly if the docstring was reworded."""
    match = re.search(pattern, text)
    assert match is not None, f"docstring no longer matches {pattern!r}"
    return match.group(1)


def _cap_area_at_x(x: float, d_c: int = 16) -> float:
    return 0.5 * sphere._betainc_regularized(x, (d_c - 1) / 2.0, 0.5)


def _table_rows() -> list[re.Match[str]]:
    return list(_TABLE_ROW.finditer(_docstring("_betainc_regularized")))


# --- the measured error table ---------------------------------------------


def test_error_table_is_not_empty() -> None:
    """A reworded table must fail loudly, not silently skip every case.

    Deleting the rows makes pytest report an empty parameter set -- a SKIP,
    not a failure -- and both parametrized guards vanish without anything ever
    going red.
    """
    rows = _table_rows()
    assert rows, "the measured-error table is gone from the docstring"
    assert [m for m in rows if m.group("deg") is not None], "no theta rows left"
    assert [m for m in rows if m.group("deg") is None], "no 1-ulp row left"


@pytest.mark.parametrize(
    ("label", "deg", "x"),
    [
        (m.group("label"), float(m.group("deg")), float(m.group("x")))
        for m in _table_rows()
        if m.group("deg") is not None
    ],
    ids=[f"theta={float(m.group('deg'))}" for m in _table_rows() if m.group("deg")],
)
def test_table_angle_label_pairs_with_its_own_sin2(label: str, deg: float, x: float) -> None:
    """Each row's `x` MUST be `sin^2` of its own printed angle.

    Float64 is closed here, so this is a bare `==`, not an approx.
    """
    assert x == math.sin(math.radians(deg)) ** 2


def test_table_last_row_is_the_one_ulp_neighbour() -> None:
    row = next(m for m in _table_rows() if m.group("deg") is None)
    assert float(row.group("x")) == math.nextafter(1.0, 0.0)


@pytest.mark.parametrize(
    ("x", "claimed_abs", "claimed_rel"),
    [
        (float(m.group("x")), m.group("abs"), m.group("rel"))
        for m in _table_rows()
        if m.group("abs") is not None
    ],
    ids=["x=" + m.group("x") for m in _table_rows() if m.group("abs") is not None],
)
def test_table_abs_rel_columns_match_high_precision_reference(
    x: float, claimed_abs: str, claimed_rel: str
) -> None:
    """`abs`/`rel` are errors against mpmath at the SAME float argument."""
    impl = sphere._betainc_regularized(x, 7.5, 0.5)
    exact = mpmath.betainc(mpmath.mpf("7.5"), mpmath.mpf("0.5"), 0, mpmath.mpf(x), regularized=True)
    measured_abs = float(abs(mpmath.mpf(impl) - exact))
    measured_rel = float(abs(mpmath.mpf(impl) - exact) / exact)
    assert measured_abs == pytest.approx(float(claimed_abs), rel=5e-3)
    assert measured_rel == pytest.approx(float(claimed_rel), rel=5e-3)


# --- the ULP-neighbour attribution ----------------------------------------


def test_quoted_one_ulp_value_is_the_one_ulp_neighbour() -> None:
    """The docstring's '1-ulp neighbour' figure must be the 1-ulp point."""
    doc = _docstring("canonical_voronoi_angle")
    quoted = float(_capture(r"1-ulp neighbour the\s+helper returns `([\d.]+)`", doc))
    assert quoted == _cap_area_at_x(math.nextafter(1.0, 0.0))


def test_the_neither_of_the_two_figure_is_the_two_ulp_point() -> None:
    """The figure the docstring disclaims must still be the 2-ulp point."""
    doc = _docstring("canonical_voronoi_angle")
    disclaimed = float(_capture(r"figure `([\d.]+)` belongs to NEITHER", doc))
    two_ulp = math.nextafter(math.nextafter(1.0, 0.0), 0.0)
    assert disclaimed == _cap_area_at_x(two_ulp)
    # And it must NOT be the 1-ulp point -- that is the whole point of the note.
    assert disclaimed != _cap_area_at_x(math.nextafter(1.0, 0.0))


# --- the named plateau -----------------------------------------------------


def _bisect_plateau_edge() -> float:
    """Largest float below pi/2 whose `_cap_area` is still exactly 0.5.

    `_cap_area` returns exactly 0.5 iff `math.sin(theta) == 1.0`, so the
    predicate is TRUE on `[b, pi/2]`. A FALSE midpoint therefore sits BELOW
    `b` and `b` is above it -> `lo = mid`; a TRUE midpoint sits at or above
    `b` -> `hi = mid`. Inverting those collapses the search onto `lo`.
    """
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


def test_docstring_plateau_edge_is_measured_not_asserted() -> None:
    """The disclosed `b` must be the float the bisection actually finds."""
    quoted = float(_capture(r"b = ([\d.]+)", _docstring("canonical_voronoi_angle")))
    assert quoted == _bisect_plateau_edge()


def test_plateau_width_equals_sqrt_2_pow_minus_53() -> None:
    width = math.pi / 2 - _bisect_plateau_edge()
    assert width == pytest.approx(PLATEAU_HALF_WIDTH, rel=1e-7)


def test_cap_area_is_exactly_half_iff_sine_is_exactly_one() -> None:
    """The equivalence the plateau's location rests on, checked both sides."""
    edge = _bisect_plateau_edge()
    below = math.nextafter(edge, 0.0)
    assert sphere._cap_area(edge, 16) == 0.5
    assert sphere._cap_area(below, 16) != 0.5
    assert math.sin(edge) == 1.0
    assert math.sin(below) != 1.0


# --- the N_e = 2 two-frame residual ---------------------------------------


def test_n_e_2_returns_one_constant_for_every_signature_dim() -> None:
    values = {sphere.canonical_voronoi_angle(2, d) for d in (2, 4, 16, 32, 64)}
    assert len(values) == 1


def test_n_e_2_relative_and_absolute_frames_are_distinct_figures() -> None:
    """The frame WORD must decide which quantity the digit denotes.

    A bare presence check on the digits would let the two frames be swapped
    with a green suite -- the exact defect class this file exists to remove.
    """
    doc = _docstring("canonical_voronoi_angle")
    got = sphere.canonical_voronoi_angle(2, 16)
    absolute = abs(got - math.pi / 2)
    relative = absolute / (math.pi / 2)

    quoted_relative = float(_capture(r"`([\d.e+-]+)`\s+RELATIVE", doc))
    quoted_absolute = float(_capture(r"ABSOLUTE counterpart `([\d.e+-]+)`", doc))

    assert quoted_relative == pytest.approx(relative, rel=1e-4)
    assert quoted_absolute == pytest.approx(absolute, rel=1e-3)
    # A frame swap must fail: the two differ by a factor of 1/(pi/2).
    assert quoted_relative != pytest.approx(absolute, rel=1e-2)
    assert quoted_absolute != pytest.approx(relative, rel=1e-2)


def test_absolute_distance_and_plateau_width_are_distinct_figures() -> None:
    """The two `1.0536...e-08` figures name DIFFERENT quantities.

    The absolute distance from the `N_e = 2` answer to `pi/2` and the WIDTH of
    the plateau differ by the bisection's overshoot, `2.11e-14`. The docstring
    states both, and a swap between them would silently re-assert the claim
    that the answer lands on the plateau -- so each is pinned to the quantity
    it actually denotes.
    """
    doc = _docstring("canonical_voronoi_angle")
    got = sphere.canonical_voronoi_angle(2, 16)
    absolute = abs(got - math.pi / 2)
    width = math.pi / 2 - _bisect_plateau_edge()

    quoted_absolute = float(_capture(r"that `([\d.e+-]+)` is NOT the plateau", doc))
    quoted_width = float(_capture(r"width `([\d.e+-]+)`; the two differ", doc))

    # `abs=0` is load-bearing: pytest.approx's DEFAULT abs is 1e-12, which
    # would swallow every difference at this scale and make the "these two
    # must differ" comparison vacuously true. Same trap as governance
    # req-gov-1 obligation 1 records for integer closed forms.
    assert quoted_absolute == pytest.approx(absolute, rel=1e-6, abs=0)
    assert quoted_width == pytest.approx(width, rel=1e-6, abs=0)
    # A swap must fail. The ORDER carries the fact: the absolute distance is
    # the LARGER of the two, by exactly the bisection's overshoot. A signed
    # difference is used because an absolute one is invariant under a swap.
    assert quoted_absolute > quoted_width
    assert quoted_absolute - quoted_width == pytest.approx(2.11e-14, rel=0.3, abs=0)
    assert absolute - width == pytest.approx(2.11e-14, rel=1e-2, abs=0)


def test_n_e_2_ulp_labels_match_the_quantity_they_qualify() -> None:
    """`sin(theta)` is ONE ulp under `1.0`; `x = sin^2(theta)` is TWO.

    Both live in the `[0.5, 1)` binade, whose ulp is `2^-53`. Quoting the
    two-ulp figure on the sine value would misattribute the label.
    """
    got = sphere.canonical_voronoi_angle(2, 16)
    sine = math.sin(got)
    x = sine * sine

    assert 1.0 - sine == 2.0**-53
    assert 1.0 - x == 2.0**-52
    assert math.nextafter(1.0, 0.0) == sine
    two_ulp_x = math.nextafter(math.nextafter(1.0, 0.0), 0.0)
    assert x == two_ulp_x

    doc = _docstring("canonical_voronoi_angle")
    assert "`1 - 2^-53`, ONE ulp below `1.0`" in doc
    assert "`1 - 2^-52`, TWO ulps" in doc


def test_n_e_2_does_not_land_on_the_plateau() -> None:
    """`N_e = 2` stops ~95 ulps BELOW the plateau edge, not on it.

    The bisection answers `break < 1e-13`, not "the first theta mapping to
    0.5", so the return sits at a 2-ulp argument where `_cap_area` is NOT 0.5.
    Claiming otherwise makes the residual a consequence of the early return
    instead of the bracket.
    """
    got = sphere.canonical_voronoi_angle(2, 16)
    edge = _bisect_plateau_edge()

    assert got < edge, "the N_e = 2 answer must sit below the plateau edge"
    assert math.sin(got) != 1.0
    assert sphere._cap_area(got, 16) != 0.5
    # It is the same 2-ulp point the docstring disclaims.
    two_ulp = math.nextafter(math.nextafter(1.0, 0.0), 0.0)
    assert sphere._cap_area(got, 16) == _cap_area_at_x(two_ulp)


def test_deficit_below_the_plateau_follows_the_stated_scaling_law() -> None:
    """`eps^(1/2)/B(half, 7.5)` and the `2^(1/2)` frame gap are load-bearing.

    Both figures appear in prose, so without these they could be falsified
    freely; the law is what makes them true in the first place.
    """
    b_half = float(mpmath.beta(mpmath.mpf("0.5"), mpmath.mpf("7.5")))
    one = math.nextafter(1.0, 0.0)
    two = math.nextafter(one, 0.0)
    deficit_1 = 0.5 - _cap_area_at_x(one)
    deficit_2 = 0.5 - _cap_area_at_x(two)

    assert deficit_1 == pytest.approx(math.sqrt(ULP53) / b_half, rel=1e-6)
    # Not tighter: `eps^(1/2)/B` is the leading asymptotic term only, so the
    # ratio carries higher-order and quadrature error (~4e-9). It still pins
    # the law -- a wrong beta, a wrong exponent or a linear law all miss by
    # far more.
    assert deficit_2 / deficit_1 == pytest.approx(math.sqrt(2.0), rel=1e-6)

    doc = _docstring("canonical_voronoi_angle")
    quoted_b = float(_capture(r"`B = ([\d.]+)`", doc))
    quoted_1 = float(_capture(r"measured, `([\d.e+-]+)`\s+at 1 ulp", doc))
    quoted_2 = float(_capture(r"against `([\d.e+-]+)` at 2 ulps", doc))
    assert quoted_b == pytest.approx(b_half, abs=5e-4)
    assert quoted_1 == pytest.approx(deficit_1, rel=1e-4)
    assert quoted_2 == pytest.approx(deficit_2, rel=1e-4)


# --- the retired sign-change claim ----------------------------------------


def _true_gpp(theta: float, d_c: int = 16) -> float:
    a = (d_c - 1) / 2.0
    log_beta = math.lgamma(a) + math.lgamma(0.5) - math.lgamma(a + 0.5)
    return (d_c - 2) * math.sin(theta) ** (d_c - 3) * math.cos(theta) / math.exp(log_beta)


# Per-width bands, ~5x the measured worst deviation: wide enough to survive a
# different libm, far too tight to hide a wrong beta parameter.
_GPP_BAND = {1e-2: 2e-3, 1e-3: 5e-5, 1e-4: 5e-6, 1e-5: 5e-4}


@pytest.mark.parametrize(("h", "band"), sorted(_GPP_BAND.items()))
def test_central_difference_gpp_matches_the_closed_form(h: float, band: float) -> None:
    """Sign alone cannot see a wrong beta parameter; magnitude can.

    `G''` is positive on `82 deg - 88 deg` for ANY signature dimension, so a
    pure sign test passes even when `_cap_area` integrates with the wrong
    `a`. Comparing the stencil against the closed form pins the whole law --
    the "stencil agrees with the closed form" discipline the docstring prose
    already invokes elsewhere. The zero-flip result is what retired the
    sign-change claim.
    """
    lo, hi = math.radians(82.0), math.radians(88.0)
    n = 61
    for i in range(n):
        theta = lo + (hi - lo) * i / (n - 1)
        stencil = (
            sphere._cap_area(theta + h, 16)
            - 2 * sphere._cap_area(theta, 16)
            + sphere._cap_area(theta - h, 16)
        ) / (h * h)
        truth = _true_gpp(theta)
        assert truth > 0.0
        assert stencil > 0.0, f"sign change at {math.degrees(theta)} deg, h={h}"
        assert stencil == pytest.approx(truth, rel=band), (
            f"stencil {stencil!r} against closed form {truth!r} at "
            f"{math.degrees(theta)} deg, h={h}"
        )
