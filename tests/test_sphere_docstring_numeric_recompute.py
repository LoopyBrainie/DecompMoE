"""Recompute the float64-closed numbers quoted in `decompmoe.sphere`'s docstrings.

The sphere docstrings carry a measured error table, a ULP-neighbour
attribution, a named plateau width, a two-frame residual split, and a long
tail of prose figures. Each is a quantitative claim that a reader cannot
check by eye, and prose carries no executable guard, so this module
re-derives them from the live source and fails if a literal drifts away from
what the code actually does.

Except for the figures listed as EXEMPT below (the recorded numbers of the
retired implementation, which cannot be recomputed), every quoted number is
accounted for: either by a guard here, or by the closure scan at the end of
this file, which requires every decimal literal in the docstrings' prose to
be classified.

The MEASUREMENT and the CRITERION live in `scripts/recompute_docstring_
numbers.py` and are consumed from there, not re-implemented here. The
criterion is an IDENTITY at the printed literal's own precision: a figure
quoted at N significant digits carries a rounding error of ~0.5 * 10^-N
relative, which is the same magnitude as a change in its own last digit, so
a tolerance band wide enough to admit the rounding also admits the typo.
(That is not a stylistic preference: `pytest.approx`'s DEFAULT `abs=1e-12`
is four orders of magnitude wider than the quantities involved, and it let a
figure that was wrong by a factor of nine pass unnoticed.)

Two frames must not be confused here. `d = I_x(a, b)` has sensitivity
~1/(2*sqrt(1-x)) near `x = 1`, so the exact binary value of a float argument
and its decimal `repr` differ by ~4e-17 and can differ by ~1e-12 in the
RESULT. The spec's wording is "at the identical float argument the
implementation consumed", so the reference is always `mpmath.mpf(x)`.
Using `repr(x)` manufactures a phantom error.
"""

from __future__ import annotations

import ast
import importlib.util
import inspect
import math
import re
import sys
from pathlib import Path

import mpmath
import pytest

from decompmoe import sphere

mpmath.mp.dps = 50

ROOT = Path(__file__).resolve().parents[1]
PENDING_DELTA = (
    ROOT
    / "openspec"
    / "changes"
    / "2026-10-19-fix-ne2-plateau-attribution"
    / "specs"
    / "decompmoe-skeleton"
    / "spec.md"
)
LIVE_SPEC = ROOT / "openspec" / "specs" / "decompmoe-skeleton" / "spec.md"

# --- the script under test -------------------------------------------------
#
# `scripts/recompute_docstring_numbers.py` owns the PARSING, the MEASUREMENT
# and the CRITERION for the figures it checks; this module asserts on them.
# Loaded via importlib rather than the import system, because `scripts/` is
# not on the pyproject-managed pythonpath (mirrors
# `tests/test_sphere_residual_ratio_protocol.py`).
_SCRIPT_PATH = ROOT / "scripts" / "recompute_docstring_numbers.py"
_spec = importlib.util.spec_from_file_location(
    "_recompute_docstring_numbers_under_test", _SCRIPT_PATH
)
assert _spec is not None and _spec.loader is not None, "Could not load script spec"
V = importlib.util.module_from_spec(_spec)
# The module MUST be registered in `sys.modules` before it is executed.
sys.modules[_spec.name] = V
_spec.loader.exec_module(V)
del _spec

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


def _capture_groups(pattern: str, text: str) -> tuple[str, ...]:
    """Every group of `pattern`, failing loudly if the text was reworded."""
    match = re.search(pattern, text)
    assert match is not None, f"text no longer matches {pattern!r}"
    return match.groups()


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
    """`abs`/`rel` are errors against mpmath at the SAME float argument.

    The comparison is an IDENTITY at the printed literal's own precision,
    not a tolerance band. The quantity lives at ~1e-16, and
    `pytest.approx`'s default `abs=1e-12` swallows every difference at that
    scale -- which is how a figure that was wrong by a factor of nine
    (`abs 1.22e-17` where the truth is `1.09e-16`) sat here passing for
    years. The band has to be narrower than the claim or it is not a guard.
    """
    measured_abs, measured_rel = V.error_columns_at(x, 7.5, 0.5)
    assert V.matches_at_printed_precision(measured_abs, claimed_abs), (
        f"the docstring's abs={claimed_abs!r} is not the measured "
        f"{measured_abs!r} at its own precision; measured against mpmath at "
        f"mpf(x) with x={x!r}"
    )
    assert V.matches_at_printed_precision(measured_rel, claimed_rel), (
        f"the docstring's rel={claimed_rel!r} is not the measured "
        f"{measured_rel!r} at its own precision; measured against mpmath at "
        f"mpf(x) with x={x!r}"
    )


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


def _plateau_edge_from_closed_form() -> float:
    """The plateau edge from the float64 rounding rule — not from a search.

    `math.sin(theta)` rounds to exactly `1.0` iff the EXACT sine is at least
    `1 - 2^-54` (the float below `1.0` is `1 - 2^-53`, and the midpoint
    rounds to even). With `delta = pi/2 - theta` and
    `cos(delta) = 1 - delta^2/2 + O(delta^4)`, that gives
    `delta^2/2 <= 2^-54`, i.e. `delta <= sqrt(2^-53)`, so the edge sits at
    `pi/2 - sqrt(2^-53)`.

    The closed form is accurate to about one ulp — `2.22e-16` on a `1.05e-08`
    quantity — so it locates the edge to within a couple of steps but does
    not land ON it. `_plateau_edge_definition` therefore refines it with
    `nextafter`.

    This replaces a bisection in the test on purpose. A search rule has an
    UPDATE DIRECTION that can be written backwards -- and a backwards one
    collapses onto a bracket bound while still printing a plausible number.
    Deriving the edge instead of searching for it removes that failure mode
    from the guard entirely; `scripts/recompute_docstring_numbers.py` keeps
    the bisection as the independent MEASUREMENT, and the two cross-check.
    """
    return math.pi / 2 - PLATEAU_HALF_WIDTH


def _plateau_edge_definition() -> float:
    """The largest float below pi/2 whose `_cap_area` is still exactly 0.5.

    Found by the DEFINITIONAL property rather than by a search: the plateau
    is the run of floats whose sine still rounds to `1.0`, and the closed
    form `_plateau_edge_from_closed_form` says where that run starts. The
    walk is bounded at a few steps, which is itself a check that the closed
    form is accurate; the definitional assertions are what no search rule
    can fake.
    """
    edge = _plateau_edge_from_closed_form()
    steps = 0
    while sphere._cap_area(edge, 16) != 0.5:
        edge = math.nextafter(edge, math.inf)
        steps += 1
        assert steps <= 4, (
            f"the closed form plateau edge needed {steps} nextafter steps; "
            f"it is supposed to be accurate to about one ulp"
        )
    assert edge < math.pi / 2, "the plateau edge must be below pi/2"
    below = math.nextafter(edge, 0.0)
    assert sphere._cap_area(edge, 16) == 0.5
    assert sphere._cap_area(below, 16) != 0.5
    return edge


def test_docstring_plateau_edge_satisfies_its_definition() -> None:
    """The disclosed `b` must be the largest float whose `_cap_area` is 0.5.

    This is the DEFINITIONAL property, so it holds no matter how `b` was
    found: no search rule can fake it.
    """
    quoted = float(_capture(r"b = ([\d.]+)", _docstring("canonical_voronoi_angle")))
    below = math.nextafter(quoted, 0.0)
    assert sphere._cap_area(quoted, 16) == 0.5
    assert sphere._cap_area(below, 16) != 0.5
    assert math.sin(quoted) == 1.0
    assert math.sin(below) != 1.0


def test_plateau_edge_matches_the_derived_closed_form() -> None:
    """`b` must be the float nearest `pi/2 - sqrt(2^-53)`.

    A tolerance of a couple of ulps absorbs the `2.22e-16` float grid near
    `pi/2` without letting a wrong edge through.
    """
    quoted = float(_capture(r"b = ([\d.]+)", _docstring("canonical_voronoi_angle")))
    derived = _plateau_edge_from_closed_form()
    assert quoted == pytest.approx(derived, rel=1e-15, abs=0)
    assert abs(quoted - derived) <= 2 * math.ulp(derived)


def test_plateau_width_equals_sqrt_2_pow_minus_53() -> None:
    quoted = float(_capture(r"b = ([\d.]+)", _docstring("canonical_voronoi_angle")))
    width = math.pi / 2 - quoted
    assert width == pytest.approx(PLATEAU_HALF_WIDTH, rel=1e-7, abs=1e-12)


def test_cap_area_is_exactly_half_iff_sine_is_exactly_one() -> None:
    """The equivalence the plateau's location rests on, checked both sides."""
    edge = _plateau_edge_definition()
    below = math.nextafter(edge, 0.0)
    assert sphere._cap_area(edge, 16) == 0.5
    assert sphere._cap_area(below, 16) != 0.5
    assert math.sin(edge) == 1.0
    assert math.sin(below) != 1.0


# --- the bisection contract ------------------------------------------------


def _replicate_cap_radius(area: float, signature_dim: int) -> float:
    """Re-implementation of `_cap_radius`'s DOCUMENTED algorithm.

    For `area <= 0.5` the contract is `[0, pi]`, comparing `_cap_area(mid)` to
    `area`, bisecting until `hi - lo < 1e-13`, and returning the bracket
    MIDPOINT. For `area > 0.5` it inverts the cancellation-free complement
    `half(mid) = 1 - area` on `[pi/2, pi]` with the same bracket and midpoint;
    `area == 1` returns `pi` exactly. This replication states that contract as
    executable code so the implementation can be checked against it -- a
    tolerance change, a midpoint-to-endpoint change, or a bracket change all
    fail here.

    It is a replication of a CONTRACT, not a copy of the implementation:
    the two are written independently, so a control-flow defect in one is
    not mirrored by the other. It deliberately shares `sphere._cap_area` and
    `sphere._betainc_regularized`, so it constrains only the bisection
    contract (bracket, tolerance, midpoint), not quadrature accuracy; the
    independent quadrature guards are the mpmath root tests and the numeric
    recomputation tests.
    """
    if not 0.0 <= area <= 1.0:
        raise ValueError("cap area must lie in [0, 1]")
    if area == 0.0:
        return 0.0
    if area == 1.0:
        return math.pi
    if area <= 0.5:
        lo, hi = 0.0, math.pi
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            if sphere._cap_area(mid, signature_dim) < area:
                lo = mid
            else:
                hi = mid
            if hi - lo < 1e-13:
                break
        return 0.5 * (lo + hi)
    target = 1.0 - area
    lo, hi = math.pi / 2.0, math.pi
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        half = 0.5 * sphere._betainc_regularized(
            math.sin(mid) ** 2, (signature_dim - 1) / 2.0, 0.5
        )
        if half > target:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-13:
            break
    return 0.5 * (lo + hi)


@pytest.mark.parametrize(
    "target",
    [
        0.5,
        0.25,
        1.0 / 16,
        1.0 / 64,
        0.03125,
        0.75,
        0.999,
        0.99999999999,
        math.nextafter(1.0, 0.0),
        1.0,
    ],
)
def test_cap_radius_matches_its_documented_algorithm(target: float) -> None:
    """The bisection's `break < 1e-13` bracket and midpoint return.

    Neither the tolerance nor the midpoint semantics is pinned anywhere in
    the pre-existing suite, so a mutation of either would pass silently --
    and the `d_c = 2` deviation figures the spec quotes depend on both.
    """
    assert sphere._cap_radius(target, 16) == _replicate_cap_radius(target, 16)


@pytest.mark.parametrize("target", [0.5, 1.0 / 16])
def test_cap_radius_returns_the_bracket_midpoint_not_an_endpoint(target: float) -> None:
    """`0.5 * (lo + hi)`, not `lo` and not `hi`.

    The midpoint is what makes the returned angle sit at most half a bracket
    from the root; an endpoint would double that error and silently change
    every deviation figure the spec quotes.
    """
    lo, hi = 0.0, math.pi
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if sphere._cap_area(mid, 16) < target:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-13:
            break
    returned = sphere._cap_radius(target, 16)
    assert returned == 0.5 * (lo + hi)
    assert returned != lo
    assert returned != hi
    # And it is within half the promised bracket of the midpoint it claims.
    assert abs(returned - 0.5 * (lo + hi)) <= 1e-13


def test_cap_radius_bracket_is_narrower_than_its_declared_tolerance() -> None:
    """`hi - lo < 1e-13` is a real bound, not a decorative literal.

    Measured on the final bracket, so a loosened tolerance shows up as a
    wider bracket rather than as a passing test.
    """
    for target in (0.5, 1.0 / 16):
        lo, hi = 0.0, math.pi
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            if sphere._cap_area(mid, 16) < target:
                lo = mid
            else:
                hi = mid
            if hi - lo < 1e-13:
                break
        assert hi - lo < 1e-13


# --- the spec text this session's change corrects --------------------------


def _effective_req6_text() -> str:
    """The req-6 text in force: a pending delta supersedes the live spec.

    The change `2026-10-19-fix-ne2-plateau-attribution` carries the corrected
    req-6 as a delta; until it is synced, the live spec still holds the
    superseded wording. Once the change is archived the delta moves away and
    the live spec carries the corrected text, so this resolves either way.
    """
    if PENDING_DELTA.exists():
        return PENDING_DELTA.read_text(encoding="utf-8")
    return LIVE_SPEC.read_text(encoding="utf-8")


def test_effective_req6_states_the_correct_n_e_2_attribution() -> None:
    """The spec must not claim `N_e = 2` lands on the early-return plateau.

    A prose claim carries no executable guard, so nothing in the suite would
    otherwise catch it being reinstated -- which is the whole reason the
    correction went through a change in the first place.
    """
    text = _effective_req6_text()
    assert "does **not** land ON the `x >= 1.0` early-return plateau" in text
    assert "independent of `N_e` for `N_e >= 4`" in text
    assert "identity **in the QUADRATURE**" in text
    # The superseded claims must be GONE, not merely supplemented.
    assert "only because bisection lands on the" not in text
    assert "`canonical_voronoi_angle(N_e, 2) == π/2` exactly" not in text
    assert "at every `N_e` measured" not in text


def _assert_quoted_as(value: str, measured: float, sig: int) -> None:
    """The quoted figure must BE the measured value at its own precision.
    A tolerance band cannot do this job: a figure quoted at 7 significant
    figures carries a rounding error of ~5e-8 relative, which is the SAME
    magnitude as a change in its own last digit -- so a band wide enough to
    admit the rounding also admits the typo. Comparing against the value
    ROUNDED to the quoted precision is exact instead, and it is the form
    governance req-gov-1's "对账方式依数值类型二分" asks for.
    """
    expected = float(f"{measured:.{sig}g}")
    assert V.matches_at_printed_precision(measured, value, sig), (
        f"quoted {value!r} is not the measured value {measured!r} rounded to "
        f"{sig} significant figures (which is {expected!r})"
    )


def _assert_printed_as(measured: float, printed: str) -> None:
    """The printed figure must BE the measurement at the PRINTED precision.

    A tolerance band cannot do this job. A figure quoted at N significant
    digits carries a rounding error of ~0.5 * 10^-N relative -- the SAME
    magnitude as a change in its own last digit -- so a band wide enough to
    admit the rounding also admits the typo. The script owns the criterion;
    this applies it to the figures that used to be compared with a band.
    """
    assert V.matches_at_printed_precision(measured, printed), (
        f"printed {printed!r} is not the measured {measured!r} rounded to the "
        f"precision the printed literal carries"
    )


def test_effective_req6_numbers_match_the_implementation() -> None:
    """Each quoted figure must equal the value the code actually produces.

    This is the anchor the spec text had no guard for. The numbers are
    extracted CONTEXT-BOUND -- each one is pulled from the phrase that
    names its frame -- and compared against a fresh recomputation. A global
    presence check would not do: the same literal occurs more than once in
    the requirement, so a bare "is it somewhere in the text" test is
    satisfied by a correct copy elsewhere while the wrong one sits in the
    sentence that matters.
    """
    text = _effective_req6_text()
    got = sphere.canonical_voronoi_angle(2, 16)
    absolute = abs(got - math.pi / 2)
    residual = 0.5 - sphere._cap_area(got, 16)
    overshoot = 1.5707963162581846 - got

    quoted_residual = _capture(
        r"the residual at `N_e = 2` is `([\d.e+-]+)`", text
    )
    quoted_absolute, quoted_width = _capture_groups(
        r"the absolute distance to `π/2` is `([\d.e+-]+)` whereas the plateau "
        r"WIDTH is `([\d.e+-]+)`",
        text,
    )
    quoted_overshoot = _capture(r"sits `([\d.e+-]+)` rad \(95 float ulps", text)
    quoted_relative = _capture(r"`([\d.e+-]+)` \*\*relative to `π/N_e`\*\*", text)
    quoted_absolute_short = _capture(
        r"\*\*relative to `π/N_e`\*\*, absolute `([\d.e+-]+)`", text
    )

    _assert_quoted_as(quoted_residual, residual, 7)
    _assert_quoted_as(quoted_absolute, absolute, 8)
    _assert_quoted_as(quoted_overshoot, overshoot, 17)
    # The two "e-08" figures are DIFFERENT quantities; a swap must fail.
    assert float(quoted_absolute) != float(quoted_width)
    _assert_quoted_as(quoted_width, math.pi / 2 - 1.5707963162581846, 8)
    # `6.71e-9` carries THREE significant figures, `1.0537e-8` FIVE.
    _assert_quoted_as(quoted_relative, absolute / (math.pi / 2), 3)
    _assert_quoted_as(quoted_absolute_short, absolute, 5)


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

    quoted_relative = _capture(r"`([\d.e+-]+)`\s+RELATIVE", doc)
    quoted_absolute = _capture(r"ABSOLUTE counterpart `([\d.e+-]+)`", doc)

    # The precision the literals carry, not a band: the two figures are
    # quoted at five significant digits, and a band wide enough to admit
    # that rounding also admits a change in their last digit.
    _assert_printed_as(relative, quoted_relative)
    _assert_printed_as(absolute, quoted_absolute)
    # The coarser print of the same relative figure is pinned too: the
    # docstring quotes it twice, and the second copy must not drift.
    quoted_coarse = _capture(r"harmless `([\d.e+-]+)`", doc)
    _assert_printed_as(relative, quoted_coarse)
    # A frame swap must fail: the two differ by a factor of 1/(pi/2).
    assert float(quoted_relative) != pytest.approx(absolute, rel=1e-2, abs=1e-2 * absolute)
    assert float(quoted_absolute) != pytest.approx(relative, rel=1e-2, abs=1e-2 * relative)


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
    width = math.pi / 2 - _plateau_edge_definition()

    quoted_absolute = _capture(r"that `([\d.e+-]+)` is NOT the plateau", doc)
    quoted_width = _capture(r"width `([\d.e+-]+)`; the two differ", doc)

    # `abs=0` is load-bearing: pytest.approx's DEFAULT abs is 1e-12, which
    # would swallow every difference at this scale and make the "these two
    # must differ" comparison vacuously true. Same trap as governance
    # req-gov-1 obligation 1 records for integer closed forms.
    _assert_printed_as(absolute, quoted_absolute)
    _assert_printed_as(width, quoted_width)
    # A swap must fail. The ORDER carries the fact: the absolute distance is
    # the LARGER of the two, by exactly the bisection's overshoot. A signed
    # difference is used because an absolute one is invariant under a swap.
    assert float(quoted_absolute) > float(quoted_width)
    assert float(quoted_absolute) - float(quoted_width) == pytest.approx(
        2.11e-14, rel=0.3, abs=0
    )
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
    edge = _plateau_edge_definition()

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

    assert deficit_1 == pytest.approx(math.sqrt(ULP53) / b_half, rel=1e-6, abs=1e-12)
    # Not tighter: `eps^(1/2)/B` is the leading asymptotic term only, so the
    # ratio carries higher-order and quadrature error (~4e-9). It still pins
    # the law -- a wrong beta, a wrong exponent or a linear law all miss by
    # far more.
    assert deficit_2 / deficit_1 == pytest.approx(math.sqrt(2.0), rel=1e-6, abs=1e-6 * math.sqrt(2.0))

    doc = _docstring("canonical_voronoi_angle")
    quoted_b = _capture(r"`B = ([\d.]+)`", doc)
    quoted_1 = _capture(r"measured, `([\d.e+-]+)`\s+at 1 ulp", doc)
    quoted_2 = _capture(r"against `([\d.e+-]+)` at 2 ulps", doc)
    # The printed precision, not a band: `B` is quoted at three significant
    # digits and the two deficits at five, so a band wide enough to admit
    # that rounding also admits a change in their last digit.
    _assert_printed_as(b_half, quoted_b)
    _assert_printed_as(deficit_1, quoted_1)
    _assert_printed_as(deficit_2, quoted_2)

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
        assert stencil == pytest.approx(truth, rel=band, abs=band * truth), (
            f"stencil {stencil!r} against closed form {truth!r} at "
            f"{math.degrees(theta)} deg, h={h}"
        )


# --- the prose figures, measured by the script -----------------------------
#
# The figures below are quoted in PROSE rather than in a table, so a wrong
# one has no structure to betray it: there is no second column to disagree
# with it. They are adjudicated by `scripts/recompute_docstring_numbers.py`
# -- which owns the parsing, the measurement and the criterion -- and
# asserted here, so that a wrong figure turns the gate red instead of
# waiting for a reader to notice.
#
# Every test below asserts the NUMBER OF CLAIMS the script checked as well
# as their verdict. A claim function whose figure stopped parsing would
# otherwise produce zero records and pass silently, which is the same
# vacuity this module exists to remove.


def _assert_claims_hold(records: list[tuple[str, bool, str]], expected: int) -> None:
    """Every claim the script checked must hold, and there must be some."""
    assert len(records) == expected, (
        f"the script checked {len(records)} claim(s), expected {expected}; a "
        f"figure that is no longer parsed would be skipped silently otherwise"
    )
    for claim, ok, detail in records:
        assert ok, f"{claim}\n         {detail}"


def test_mvp_point_error_matches_the_recomputation() -> None:
    """The MVP point's absolute and relative error, recomputed."""
    _assert_claims_hold(V.run_claim(V.check_mvp_point_error), 2)


def test_small_x_errors_match_the_recomputation() -> None:
    """The three small-`x` errors, recomputed."""
    _assert_claims_hold(V.run_claim(V.check_small_x_errors), 3)


def test_angle_deviation_table_matches_the_recomputation() -> None:
    """The six angle-domain deviations, and the G residual beside them."""
    _assert_claims_hold(V.run_claim(V.check_angle_deviation_table), 7)


def test_impl_internal_residuals_match_the_recomputation() -> None:
    """The three impl-internal residuals, at `(16, 16)`, `(32, 16)`, `(64, 16)`."""
    _assert_claims_hold(V.run_claim(V.check_impl_residuals), 3)


def test_n_e_3_example_matches_the_recomputation() -> None:
    """`canonical_voronoi_angle(3, 16)` is the float the docstring prints."""
    _assert_claims_hold(V.run_claim(V.check_n_e_3_example), 1)


def test_pi2_step_figures_match_the_recomputation() -> None:
    """The `pi/2` early return, the value below it, and both steps."""
    _assert_claims_hold(V.run_claim(V.check_pi2_step), 5)


def test_gpp_magnitude_and_stencil_error_match_the_recomputation() -> None:
    """The `G''` range over 82-88 degrees, and the two stencil deviations."""
    _assert_claims_hold(V.run_claim(V.check_gpp_magnitude_and_stencil), 5)


def test_retired_inflation_figures_match_the_closed_form() -> None:
    """The retired implementation's error function, from its closed form.

    The implementation that produced those numbers is gone, but the error
    function it implemented is a closed form, so every figure quoted from it
    is still recomputable.
    """
    _assert_claims_hold(V.run_claim(V.check_retired_inflation), 11)


def test_residual_factor_range_matches_the_recomputation() -> None:
    """The "smaller by a factor of X-Y" range, recomputed."""
    _assert_claims_hold(V.run_claim(V.check_residual_factor_range), 2)


def test_plateau_figures_match_the_recomputation() -> None:
    """The plateau / `N_e = 2` literals, recomputed.

    The relations between them were guarded before; these are the LITERALS
    the docstring prints, which a wrong copy of the docstring would satisfy
    every relation of.
    """
    _assert_claims_hold(V.run_claim(V.check_plateau_figures), 5)


def test_stencil_and_display_figures_match_the_recomputation() -> None:
    """The stencil pair, the argument below pi/2, the step and the angle."""
    _assert_claims_hold(V.run_claim(V.check_stencil_and_display_figures), 5)


# --- the closure scan ------------------------------------------------------
#
# The guards above pin specific figures. This one closes the set: every
# decimal literal in `sphere.py`'s docstrings must be classified -- as
# MEASURED (and by which guard), as EXEMPT (with the reason it cannot be
# recomputed), or as STRUCTURAL (not a measurement claim at all). A figure
# that enters the docstrings without a classification is a figure nobody
# checked.
#
# Inline-code spans are INCLUDED. They hold the module's figures just as the
# prose does -- `2.2643e-08`, `1.5707963162581635`, `67.24` -- and a figure
# quoted in a code span is still a figure a reader copies. They also hold
# code values (parameters, tolerances, x arguments), which are classified
# STRUCTURAL below. Excluding the spans, as this scan used to, left every
# quoted figure outside the closure: 8 of them were pinned by no guard at
# all, and a new one would have slipped in unnoticed.

_LITERAL = re.compile(
    r"(?<![\w.])(\d+\.\d+(?:[eE][+-]?\d+)?|\d+[eE][+-]?\d+)(?![\w.])"
)

_MEASURED = "measured"
_EXEMPT = "exempt"
_STRUCTURAL = "structural"

#: literal -> (kind, the guard that pins it, or -- for an exemption -- the
#: reason it cannot be recomputed).
_LITERAL_CLASSIFICATION: dict[str, tuple[str, str]] = {
    # -- the error table's angle labels and its x column ------------------
    "60.0": (_MEASURED, "test_table_angle_label_pairs_with_its_own_sin2"),
    "82.6036": (_MEASURED, "test_table_angle_label_pairs_with_its_own_sin2"),
    "89.999": (_MEASURED, "test_table_angle_label_pairs_with_its_own_sin2"),
    "89.99999": (_MEASURED, "test_table_angle_label_pairs_with_its_own_sin2"),
    "0.7499999999999999": (_MEASURED, "test_table_angle_label_pairs_with_its_own_sin2"),
    "0.9834277406156522": (_MEASURED, "test_table_angle_label_pairs_with_its_own_sin2"),
    "0.9999999996953826": (_MEASURED, "test_table_angle_label_pairs_with_its_own_sin2"),
    "0.9999999999999696": (_MEASURED, "test_table_angle_label_pairs_with_its_own_sin2"),
    "0.9999999999999999": (_MEASURED, "test_table_angle_label_pairs_with_its_own_sin2"),
    # -- the same table's abs/rel columns ---------------------------------
    "1.09e-16": (_MEASURED, "test_table_abs_rel_columns_match_high_precision_reference"),
    "2.67e-15": (_MEASURED, "test_table_abs_rel_columns_match_high_precision_reference"),
    "3.58e-16": (_MEASURED, "test_table_abs_rel_columns_match_high_precision_reference"),
    "5.45e-16": (_MEASURED, "test_table_abs_rel_columns_match_high_precision_reference"),
    "5.75e-16": (_MEASURED, "test_table_abs_rel_columns_match_high_precision_reference"),
    "5.98e-16": (_MEASURED, "test_table_abs_rel_columns_match_high_precision_reference"),
    "6.45e-16": (_MEASURED, "test_table_abs_rel_columns_match_high_precision_reference"),
    # -- the angle-domain deviation table ---------------------------------
    "2.45e-14": (_MEASURED, "test_angle_deviation_table_matches_the_recomputation"),
    "3.54e-14": (_MEASURED, "test_angle_deviation_table_matches_the_recomputation"),
    "3.74e-14": (_MEASURED, "test_angle_deviation_table_matches_the_recomputation"),
    "4.13e-14": (_MEASURED, "test_angle_deviation_table_matches_the_recomputation"),
    "4.46e-14": (_MEASURED, "test_angle_deviation_table_matches_the_recomputation"),
    "6.10e-16": (_MEASURED, "test_angle_deviation_table_matches_the_recomputation"),
    # -- the pi/2 step ----------------------------------------------------
    "0.5": (_MEASURED, "test_pi2_step_figures_match_the_recomputation"),
    "0.4999998481030135": (_MEASURED, "test_pi2_step_figures_match_the_recomputation"),
    # -- the factor between the angle deviation and the G residual --------
    "1.4": (_MEASURED, "test_residual_factor_range_matches_the_recomputation"),
    "3.9": (_MEASURED, "test_residual_factor_range_matches_the_recomputation"),
    # -- the MVP point and the small-x errors -----------------------------
    "0.8503215893859075": (_MEASURED, "test_mvp_point_error_matches_the_recomputation"),
    "3.04e-16": (_MEASURED, "test_mvp_point_error_matches_the_recomputation"),
    "2.43e-15": (_MEASURED, "test_mvp_point_error_matches_the_recomputation"),
    "0.02": (_MEASURED, "test_small_x_errors_match_the_recomputation"),
    "0.001": (_MEASURED, "test_small_x_errors_match_the_recomputation"),
    "4.53e-17": (_MEASURED, "test_small_x_errors_match_the_recomputation"),
    "9.42e-18": (_MEASURED, "test_small_x_errors_match_the_recomputation"),
    "3.54e-20": (_MEASURED, "test_small_x_errors_match_the_recomputation"),
    # -- the impl-internal residuals and the G residual beside them --------
    "1.74e-14": (_MEASURED, "test_impl_internal_residuals_match_the_recomputation"),
    "6.47e-15": (_MEASURED, "test_impl_internal_residuals_match_the_recomputation"),
    "1.73e-14": (_MEASURED, "test_angle_deviation_table_matches_the_recomputation"),
    "1.4578378442369877": (_MEASURED, "test_n_e_3_example_matches_the_recomputation"),
    # -- the pi/2 step, the argument below it and the continuity display --
    "1.518970e-07": (_MEASURED, "test_pi2_step_figures_match_the_recomputation"),
    "1.519577e-07": (_MEASURED, "test_pi2_step_figures_match_the_recomputation"),
    "0.99999999999999": (_MEASURED, "test_stencil_and_display_figures_match_the_recomputation"),
    "1.5e-07": (_MEASURED, "test_stencil_and_display_figures_match_the_recomputation"),
    "67.24": (_MEASURED, "test_stencil_and_display_figures_match_the_recomputation"),
    # -- the stencil pair and the G'' range --------------------------------
    "2.4567876": (_MEASURED, "test_stencil_and_display_figures_match_the_recomputation"),
    "2.4567878": (_MEASURED, "test_stencil_and_display_figures_match_the_recomputation"),
    "7.2e-8": (_MEASURED, "test_gpp_magnitude_and_stencil_error_match_the_recomputation"),
    "0.74": (_MEASURED, "test_gpp_magnitude_and_stencil_error_match_the_recomputation"),
    "2.61": (_MEASURED, "test_gpp_magnitude_and_stencil_error_match_the_recomputation"),
    "2.6e-6": (_MEASURED, "test_gpp_magnitude_and_stencil_error_match_the_recomputation"),
    # -- the retired implementation's closed-form inflation ----------------
    "24.3416": (_MEASURED, "test_retired_inflation_figures_match_the_closed_form"),
    "31.4300": (_MEASURED, "test_retired_inflation_figures_match_the_closed_form"),
    "30.0000": (_MEASURED, "test_retired_inflation_figures_match_the_closed_form"),
    "17.0586": (_MEASURED, "test_retired_inflation_figures_match_the_closed_form"),
    "8.7253": (_MEASURED, "test_retired_inflation_figures_match_the_closed_form"),
    "31.5863380965": (_MEASURED, "test_retired_inflation_figures_match_the_closed_form"),
    "38.9424412690": (_MEASURED, "test_retired_inflation_figures_match_the_closed_form"),
    "0.29": (_MEASURED, "test_retired_inflation_figures_match_the_closed_form"),
    "7.07": (_MEASURED, "test_retired_inflation_figures_match_the_closed_form"),
    "62.5445": (_MEASURED, "test_retired_inflation_figures_match_the_closed_form"),
    # -- the plateau and the N_e = 2 frame ---------------------------------
    "1.5707963162581846": (_MEASURED, "test_docstring_plateau_edge_satisfies_its_definition"),
    "1.0536712e-08": (_MEASURED, "test_absolute_distance_and_plateau_width_are_distinct_figures"),
    "1.053673e-08": (_MEASURED, "test_absolute_distance_and_plateau_width_are_distinct_figures"),
    "1.0537e-08": (_MEASURED, "test_n_e_2_relative_and_absolute_frames_are_distinct_figures"),
    "6.7079e-09": (_MEASURED, "test_n_e_2_relative_and_absolute_frames_are_distinct_figures"),
    "6.71e-09": (_MEASURED, "test_n_e_2_relative_and_absolute_frames_are_distinct_figures"),
    "0.658": (_MEASURED, "test_deficit_below_the_plateau_follows_the_stated_scaling_law"),
    "1.6011e-08": (_MEASURED, "test_deficit_below_the_plateau_follows_the_stated_scaling_law"),
    "2.2643e-08": (_MEASURED, "test_deficit_below_the_plateau_follows_the_stated_scaling_law"),
    "0.4999999839886515": (_MEASURED, "test_quoted_one_ulp_value_is_the_one_ulp_neighbour"),
    "0.49999997735653384": (_MEASURED, "test_the_neither_of_the_two_figure_is_the_two_ulp_point"),
    "1.5707963162581635": (_MEASURED, "test_plateau_figures_match_the_recomputation"),
    "0.9999999999999998": (_MEASURED, "test_plateau_figures_match_the_recomputation"),
    "1.7e-8": (_MEASURED, "test_plateau_figures_match_the_recomputation"),
    "2.11e-14": (_MEASURED, "test_plateau_figures_match_the_recomputation"),
    "2.22e-16": (_MEASURED, "test_plateau_figures_match_the_recomputation"),
    # -- code values, not measurement claims ------------------------------
    "1.0": (_STRUCTURAL, "the exact-arithmetic endpoint the plateau is defined against"),
    "7.5": (_STRUCTURAL, "the beta parameter (d_c - 1)/2 the quadrature consumes"),
    "0.0625": (_STRUCTURAL, "1/16, the MVP cell-area target"),
    "81.3148": (_STRUCTURAL, "a stencil angle, an input rather than a result"),
    "83.7313": (_STRUCTURAL, "a stencil angle, an input rather than a result"),
    "1e-2": (_STRUCTURAL, "a stencil width, an input rather than a result"),
    "1e-3": (_STRUCTURAL, "a stencil width, an input rather than a result"),
    "1e-4": (_STRUCTURAL, "a stencil width, an input rather than a result"),
    "1e-5": (_STRUCTURAL, "a stencil width, an input rather than a result"),
    "1e-7": (_STRUCTURAL, "the offset the pi/2 step is taken at"),
    "1e-8": (_STRUCTURAL, "the smallest x the small-x errors are measured at"),
    "1e-9": (_STRUCTURAL, "the residual bound the spec states, not a measurement here"),
    "1e-12": (_STRUCTURAL, "the panel-agreement tolerance the helper declares"),
    "1e-13": (_STRUCTURAL, "the bisection bracket the helper declares"),
    "1.00147e-03": (
        _STRUCTURAL,
        "tests/test_sphere.py::_VORONOI_MC_WITNESS_TOL_DEG owns this value",
    ),
    "13.7": (
        _STRUCTURAL,
        "tests/test_sphere.py::_VORONOI_MC_WITNESS_TOL_DEG's multiplier",
    ),
    # -- recorded numbers of the retired implementation -------------------
    "115.6651": (
        _EXEMPT,
        "the retired implementation's own answer, whose code is gone",
    ),
    "0.0071": (
        _EXEMPT,
        "the superseded Monte-Carlo derivation this docstring records",
    ),
    "27.2": (
        _EXEMPT,
        "a ratio against a retired scan's spread, which is itself retired",
    ),
    "6.5": (
        _EXEMPT,
        "the cell-area margin, derived from a retired scan's largest cell",
    ),
    "1.461e-5": (_EXEMPT, "a retired scan's standard error"),
    "1.5331e-05": (_EXEMPT, "a retired scan's cross-seed standard deviation"),
    "3.6779e-05": (_EXEMPT, "a retired scan's spread over its seeds"),
    "2.4817e-5": (_EXEMPT, "a retired scan's true gap at one point"),
    "2.2667e-5": (_EXEMPT, "a retired scan's true gap at one point"),
    "6.4561e-5": (_EXEMPT, "a retired scan's true gap at the equal-area point"),
    "7.39e-09": (_EXEMPT, "a pre-fix deviation of the retired implementation"),
    "4.29e-05": (_EXEMPT, "a pre-fix deviation of the retired implementation"),
    "7.870852e-02": (_EXEMPT, "the pre-fix step at pi/2"),
    "18.68": (_EXEMPT, "the pre-fix step's share of the left limit"),
    "0.00e+00": (_EXEMPT, "a claim this docstring has already retracted"),
    "8.29e-07": (_EXEMPT, "the pre-fix single-panel error at the MVP"),
    "1.57e-01": (_EXEMPT, "the pre-fix single-panel error as x -> 1"),
    "82.6": (_EXEMPT, "the retired 'convexity boundary' artefact"),
    # -- not a measurement claim ------------------------------------------
    "1e-6": (
        _STRUCTURAL,
        "tests/test_sphere.py::test_spherical_l2_normalize_default_eps_is_1e_6",
    ),
    # -- recorded numbers of the retired implementation -------------------
    "0.077": (
        _EXEMPT,
        (
            "the Monte-Carlo largest cell area of a centroid set the docstring "
            "does not name, so it cannot be regenerated"
        ),
    ),
    "1.8e6": (
        _EXEMPT,
        (
            "the retired analysis' scan size; the peak it found IS measured, "
            "from the closed form that describes it"
        ),
    ),
    "6.633": (
        _EXEMPT,
        "a recorded figure of the retired implementation's error at the MVP",
    ),
}


def _docstring_literals() -> set[str]:
    """Every decimal literal in `sphere.py`'s docstrings, prose and code spans.

    The code spans are NOT stripped: they hold the module's figures just as
    the prose does, and a figure quoted in a code span is still a figure a
    reader copies. What they also hold -- parameters, tolerances, x
    arguments -- is classified STRUCTURAL in the table below.
    """
    tree = ast.parse(inspect.getsource(sphere))
    literals: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(
            node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
        ):
            continue
        doc = ast.get_docstring(node, clean=True)
        if doc is None:
            continue
        literals.update(_LITERAL.findall(doc.replace("\u2212", "-")))
    return literals


def _guard_names(path: Path) -> set[str]:
    """The names of the test functions defined in `path`."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return {
        node.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def test_every_literal_in_the_docstrings_is_classified() -> None:
    """No figure may enter the docstrings without being accounted for.

    The guards above pin specific figures; this closes the set, so a figure
    added later cannot slip in unchecked -- in the prose OR in a code span.
    """
    found = _docstring_literals()
    unclassified = sorted(found - set(_LITERAL_CLASSIFICATION))
    assert not unclassified, (
        f"these decimal literals appear in the docstrings but are not "
        f"classified in _LITERAL_CLASSIFICATION: {unclassified}. Every quoted "
        f"number must be measured (and guarded), exempted (with the reason), "
        f"or classified as structural."
    )
    stale = sorted(set(_LITERAL_CLASSIFICATION) - found)
    assert not stale, (
        f"these literals are classified but no longer appear in the docstrings: "
        f"{stale}. The classification table must track the docstrings "
        f"rather than accumulate them."
    )


def test_every_classified_literal_names_a_guard_that_exists() -> None:
    """A classification that names a guard nobody wrote is a fiction.

    A MEASURED literal must name the guard that pins it. An EXEMPT or a
    STRUCTURAL one names what it is instead -- a reason it cannot be
    recomputed, or the code value it is -- so the table must say something
    about it either way.
    """
    local = _guard_names(Path(__file__))
    other = _guard_names(ROOT / "tests" / "test_sphere.py")
    for literal, (kind, owner) in sorted(_LITERAL_CLASSIFICATION.items()):
        if kind in (_EXEMPT, _STRUCTURAL):
            assert owner, f"the {kind} classification of {literal!r} must say why"
            continue
        guard = owner.split("::")[-1]
        assert guard in local or guard in other, (
            f"{literal!r} is classified as {kind} by {owner!r}, but no guard "
            f"with that name exists"
        )
