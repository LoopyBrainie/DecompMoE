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
    assert width == pytest.approx(PLATEAU_HALF_WIDTH, rel=1e-2)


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
    """`6.71e-9` is RELATIVE to pi/N_e; the distance to pi/2 is ABSOLUTE."""
    got = sphere.canonical_voronoi_angle(2, 16)
    absolute = abs(got - math.pi / 2)
    relative = absolute / (math.pi / 2)

    assert relative == pytest.approx(6.71e-9, rel=1e-3)
    assert absolute == pytest.approx(1.0537e-8, rel=1e-3)
    # The frames must not be interchangeable: they differ by 1/(pi/2).
    assert relative != pytest.approx(absolute, rel=1e-3)

    doc = _docstring("canonical_voronoi_angle")
    assert "6.7079e-09" in doc and "1.0537e-08" in doc


# --- the retired sign-change claim ----------------------------------------


def _true_gpp(theta: float, d_c: int = 16) -> float:
    a = (d_c - 1) / 2.0
    log_beta = math.lgamma(a) + math.lgamma(0.5) - math.lgamma(a + 0.5)
    return (d_c - 2) * math.sin(theta) ** (d_c - 3) * math.cos(theta) / math.exp(log_beta)


@pytest.mark.parametrize("h", [1e-2, 1e-3, 1e-4, 1e-5])
def test_no_sign_change_in_central_difference_gpp(h: float) -> None:
    """The basis for retiring the 'coarse stencil shows sign changes' claim.

    `G''` is strictly positive on `82 deg - 88 deg`, so a stencil that changes
    sign there is wrong. This helper does not, at any of the widths the
    docstring names -- which is why that sentence became HISTORY.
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
