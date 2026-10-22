"""Guard for `decompmoe-skeleton` req-19's residual-bound claims.

`req-19` used to quote a per-width `4*eps` ratio series (`0.50x` at
`d_c = 16`, `1.00x` at `512`, `1.12x` at `1024`, ...). Measured, that series
was not co-reproducible under ANY single protocol -- `d_c = 16`'s value needs
at most two draws while `d_c = 512`'s needs at least ten draws of 1024 rows or
more, opposite corners of the (rows, draws) plane -- and its float32 entries
moved with the CPU's numeric capability. The only checker of those numbers,
`scripts/verify_residual_ratio_protocol.py`, had therefore never passed, and
because it was not in the gate, nobody noticed: the numbers carried no
enforcement at all while the Requirement claimed they were reconstructible.

The Requirement now states a DIMENSION-DEPENDENT bound and no measured value
at all, and this module is what checks that:

  * the numeric content of the Requirement is exactly the closed forms and the
    swept widths -- a whitelist, so a measured value cannot come back in any
    spelling (`1.12x`, `x1.12`, `1,12x`, `1.12 *`, `0.5x`, ...);
  * the normative bound has the required FORM, so an absurd bound (`<= 0`) or
    a resurrected gamma chain is caught;
  * the closed forms are what they claim to be, compared exactly;
  * the bound holds against a fresh measurement, using the epsilon PARSED OUT
    OF THE REQUIREMENT'S TEXT -- not a copy held here;
  * the accumulation term the Requirement names is strictly increasing in the
    width, which is what makes the guarantee per-width;
  * the domain excludes overflowing inputs, and the reason it must is real;
  * no OTHER Requirement of the capability quotes a per-width ratio either;
  * the measurement holds no transcribed expectation, and the test that
    consumes it holds no protocol literal of its own.

WHAT IS DELIBERATELY NOT HERE: a transcribed copy of the expected numbers.
That copy is what drifted. Every expectation below is either a closed form
recomputed from its definition, a token read out of the Requirement's text,
or a fresh measurement.

The spec text is read from the PENDING DELTA when one exists and from the
live spec otherwise, so the guard holds both before and after the change is
archived. This is the same resolution `tests/test_sphere_docstring_numeric_recompute.py`
uses for req-6.
"""
from __future__ import annotations

import ast
import importlib.util
import re
import sys
from pathlib import Path

import torch

from decompmoe import sphere

# --- the shared measurement -------------------------------------------------
#
# The script in `scripts/` is the CLI face of the measurement AND the single
# owner of protocol P, of the sampling, and of the reading of the
# Requirement's text. This module asserts against that one implementation
# rather than a second copy of it. Loaded via importlib rather than the
# import system, because `scripts/` is not on the pyproject-managed
# pythonpath (mirrors `tests/test_lint_ticket_annotation_form.py`).
_REPO_ROOT = Path(__file__).resolve().parent.parent
_SCRIPT_PATH = _REPO_ROOT / "scripts" / "verify_residual_ratio_protocol.py"
_spec = importlib.util.spec_from_file_location(
    "_verify_residual_ratio_protocol_under_test", _SCRIPT_PATH
)
assert _spec is not None and _spec.loader is not None, "Could not load script spec"
V = importlib.util.module_from_spec(_spec)
# The module MUST be registered in `sys.modules` before it is executed:
# `@dataclass` resolves the defining module through `sys.modules[cls.__module__]`
# while the class body is being created, and an unregistered module makes
# that lookup fail.
sys.modules[_spec.name] = V
_spec.loader.exec_module(V)
del _spec

# --- the Requirement's text -------------------------------------------------

#: A DECIMAL token: digits with a fractional part, or digits with an
#: exponent. Deliberately permissive about what may sit next to it -- a
#: measured ratio can be written `1.12x`, `x1.12`, `1,12x`, `1.120x` or
#: `1.12 *`, and every one of those must be caught.
_DECIMAL_TOKEN_RE = re.compile(r"\d+(?:[.,]\d+)+(?:[eE][+-]?\d+)?|\d+[eE][+-]?\d+")

#: An INTEGER token, on word boundaries. The boundaries are what keep
#: identifiers out: `eps32`, `float64` and `l2` (in `spherical_l2_normalize`)
#: are names, not numbers.
_INTEGER_TOKEN_RE = re.compile(r"\b\d+\b")

#: The numeric content the Requirement is allowed to have. Anything else is a
#: measured value, and a measured value without its sampling is exactly what
#: this change retires.
#:
#:   "0", "1", "2"      structural (the `1.0` compared against, the `1` in
#:                       `d_c - 1`, the `2` of `2^-52` and of `[1 - 2*eps, 1]`)
#:   "4"                the `4*eps` multiplier FAMILY named by the
#:                       reconstructibility Scenario -- a name, not a figure
#:   "52", "53"         the exponents of the two powers of two
#:   the widths         the swept width set, of which 16 is also the frozen
#:                       MVP width
#:   "1.0", "1e-6"      the quantity the bound is about; the function's
#:                       default epsilon
#:   the three literals the closed forms are written with
_ALLOWED_DECIMAL_TOKENS = frozenset(
    {
        "1.0",
        "1e-6",
        "2.220446049250313e-16",
        "1.1102230246251565e-16",
        "1.1920928955078125e-07",
    }
)

_ALLOWED_INTEGER_TOKENS = frozenset(
    {
        "0",
        "1",
        "2",
        "4",
        "52",
        "53",
    }
    | {str(width) for width in V.PROTOCOL_WIDTHS}
)

#: The normative bound, as the Requirement writes it: the quantity on the
#: left and the expression it is bounded by.
_BOUND_RE = re.compile(r"\|pow\(2\)\.sum\(-1\) − 1\.0\| ≤ ([^`]+)")

#: The expression the bound MUST carry.
_REQUIRED_BOUND_EXPRESSION = "d_c·eps"

#: The literals the retired series carried.
_RETIRED_LITERALS = (
    "4.4409e-16",
    "6.6613e-16",
    "measurement protocol P",
)


def _numeric_tokens(text: str) -> tuple[set[str], set[str]]:
    """The decimal and integer tokens in `text`.

    The decimals are removed before the integers are read, so that the digits
    of a decimal are not also counted as integers (`1.12` must not contribute
    a `1` and a `12` to the integer set).
    """
    decimals = set(_DECIMAL_TOKEN_RE.findall(text))
    integers = set(_INTEGER_TOKEN_RE.findall(_DECIMAL_TOKEN_RE.sub(" ", text)))
    return decimals, integers


def _req19_block() -> str:
    """The req-19 Requirement block, whichever file the text came from."""
    return V.req19_block()


def _capture(pattern: str, text: str) -> str:
    """Group 1 of `pattern`, failing loudly if the text was reworded."""
    match = re.search(pattern, text)
    assert match is not None, f"req-19 no longer matches {pattern!r}"
    return match.group(1)


# --- the text-level invariants ---------------------------------------------


def test_req19_quotes_no_measured_value() -> None:
    """Every number in the Requirement MUST be a closed form or a width.

    A whitelist, not a blacklist: the retired series was caught by a regex
    that matched one spelling of it (`1.12x`) and let five others through
    (`1.12 times`, `x1.12`, `1,12x`, `1.12 *`, `1.120x`), and a blacklist
    cannot enumerate the ways a number can be written. The Requirement's
    numeric content is small and known, so it is pinned exactly: a token
    outside the whitelist is a measured value, whatever it looks like.

    The decimals are checked in both directions -- a closed form the
    Requirement must carry cannot go missing either -- while the integers
    are checked one way, because the swept widths have their own check (the
    Requirement's width set against the measurement's).
    """
    decimals, integers = _numeric_tokens(_req19_block())
    unexpected = sorted(
        (decimals - _ALLOWED_DECIMAL_TOKENS)
        | (integers - _ALLOWED_INTEGER_TOKENS)
    )
    assert unexpected == [], (
        f"req-19 carries numeric token(s) {unexpected} that are not closed "
        f"forms or swept widths. A measured value has come back: it carries "
        f"no sampling, so it is not reproducible, and the Requirement's own "
        f"reconstructibility Scenario forbids quoting one without its "
        f"protocol"
    )
    missing = sorted(_ALLOWED_DECIMAL_TOKENS - decimals)
    assert missing == [], (
        f"req-19 no longer carries decimal token(s) {missing}; the whitelist "
        f"tracks the Requirement's closed forms in both directions, so a "
        f"removal is noticed too"
    )


def test_the_retired_literals_are_gone() -> None:
    """The superseded figures MUST be gone, not merely supplemented."""
    block = _req19_block()
    for literal in _RETIRED_LITERALS:
        assert literal not in block, (
            f"req-19 still carries the retired literal {literal!r}; it is "
            f"superseded and MUST be removed, not left in place alongside "
            f"the corrected wording"
        )


def test_the_normative_bound_has_the_required_form() -> None:
    """The bound MUST be `d_c*eps` -- an absurd bound MUST be caught.

    The earlier guard only checked the Requirement's widths and its closed
    forms, so it never looked at the bound itself: replacing the whole bound
    with `<= 0` left every test green. That is the difference between a
    guard that checks the Requirement and one that checks a copy of it.

    The bound also MUST NOT carry the `gamma_{d_c}` link. That link was
    justified by "a length-`d_c` sum of squares carries relative error
    `gamma_{d_c-1}`" -- which counts only the FINAL summation, while the
    computed quantity passes through the norm's own summation, the square
    root, the division, the squaring and the final summation. The link is
    not a theorem, and it is not even true empirically: over 25.6M rows the
    observed extreme at `d_c = 8` reaches `gamma_8` and exceeds it by one
    ulp.
    """
    block = _req19_block()
    expression = _capture(_BOUND_RE.pattern, block)
    assert expression == _REQUIRED_BOUND_EXPRESSION, (
        f"req-19's normative bound is `|pow(2).sum(-1) - 1.0| <= {expression}`; "
        f"it MUST be `<= {_REQUIRED_BOUND_EXPRESSION}`"
    )
    assert "γ" not in expression, (
        f"req-19's normative bound is bounded by `{expression}`, which "
        f"reintroduces the gamma link; gamma_(d_c-1) bounds the accumulation "
        f"term alone and not the residual, so it MUST NOT appear as the "
        f"bound's right-hand side"
    )


def test_the_spec_names_exactly_the_swept_width_set() -> None:
    """The width set the Requirement names MUST be the one that is swept.

    A quoted width absent from the sweep is an unverified claim, so the two
    sets are compared rather than trusted to stay in step.
    """
    named = tuple(
        int(part)
        for part in _capture(r"across `dim ∈ \{([\d, ]+)\}`", _req19_block()).split(",")
    )
    assert named == V.PROTOCOL_WIDTHS, (
        f"req-19 names the width set {named} but the measurement sweeps "
        f"{V.PROTOCOL_WIDTHS}; a width quoted in prose but absent from the "
        f"guard is an unverified claim"
    )


def test_the_requirement_names_the_frozen_mvp_width() -> None:
    """The MVP width the Requirement names MUST be the frozen one.

    Read out of the phrase that names it, with its value -- it is a claim
    with a number in it, so it is extracted rather than pattern-matched for
    presence.
    """
    mvp = int(_capture(r"At the frozen MVP width `d_c = (\d+)`", _req19_block()))
    assert mvp == 16, f"the MVP width is 16 by CLAUDE.md section 5, got {mvp}"
    assert mvp in V.PROTOCOL_WIDTHS, (
        f"the MVP width {mvp} is not swept, so the Requirement's bound at the "
        f"deployment width is an unverified claim"
    )


def test_no_other_requirement_quotes_a_per_width_ratio() -> None:
    """No OTHER Requirement of the capability may quote a per-width ratio.

    The retired series is req-19's, but the defect it embodies -- a measured
    figure written into the truth source without its sampling -- is not
    req-19's alone. This scans the live capability with req-19's own block
    excluded (req-19 is checked above, through the text in force, which is
    the pending delta while the change is unarchived).

    Two decimal places minimum: a measured ratio is written `1.00x`, while a
    single-decimal `0.5x` in prose is not a quoted measurement.
    """
    text = V.LIVE_SPEC.read_text(encoding="utf-8")
    lines = text.split("\n")
    start = next(
        i for i, line in enumerate(lines) if line.startswith(V.REQUIREMENT_HEADING)
    )
    end = next(
        i for i in range(start + 1, len(lines)) if lines[i].startswith("### Requirement:")
    )
    elsewhere = "\n".join(lines[:start] + lines[end:])
    found = re.findall(r"\d+\.\d{2,}[×x]", elsewhere)
    assert found == [], (
        f"another Requirement of the capability quotes a per-width measured "
        f"ratio {found}; the retired series' defect is not req-19's alone"
    )


def test_the_domain_excludes_overflowing_inputs() -> None:
    """The bound's domain MUST be a finite norm, and MUST have to be.

    The live Requirement scoped the Scenario to "any `z` with
    `||z||_2 >= eps`", and that is false: `z = [1e200, 1e200]` overflows to
    an infinite norm, `z / inf` is the zero vector, its squared sum is `0`,
    and `|S - 1| = 1.0` -- far outside any rounding bound. The domain is
    narrowed, and this checks both that the narrowing is stated and that the
    counterexample is real: a carve-out nobody needs is a hole, and a
    carve-out with no counterexample is unnecessary.
    """
    block = _req19_block()
    assert "ε ≤ ‖z‖₂ < ∞" in block, (
        "req-19 does not scope the bound to a finite norm; an input whose "
        "norm overflows to `inf` yields the zero vector and violates the "
        "bound by an unbounded margin"
    )

    literals = V.spec_literals()
    z = torch.tensor([1e200, 1e200], dtype=torch.float64)
    out = sphere.spherical_l2_normalize(z)
    deviation = float((out.pow(2).sum(-1) - 1.0).abs().max())
    bound = z.shape[-1] * literals.eps64
    assert deviation > bound, (
        f"the overflow case deviates by {deviation:.6e}, which is within the "
        f"bound {bound:.6e}; the finite-norm carve-out would be unnecessary "
        f"and the Requirement's domain statement would be over-narrow"
    )


# --- the closed forms -------------------------------------------------------


def test_the_closed_forms_are_accounted_exactly() -> None:
    """Every closed form the Requirement quotes MUST BE that closed form.

    Float closed forms are compared exactly, never within a tolerance band: a
    band wide enough to admit a rounding also admits a wrong digit, and the
    whole point of retiring the measured series is that the numbers left
    behind are exact by construction.
    """
    literals = V.spec_literals()

    assert literals.eps64 == 2.220446049250313e-16, f"eps literal is {literals.eps64!r}"
    assert literals.u64 == 1.1102230246251565e-16, f"u literal is {literals.u64!r}"
    assert literals.eps32 == 1.1920928955078125e-07, f"eps32 literal is {literals.eps32!r}"

    # The two are the roundoff and the machine epsilon, by definition:
    # `u` is the unit roundoff (2^-53), `eps` the machine epsilon (2^-52,
    # the spacing of floats at 1.0). They differ by exactly a factor of two.
    assert literals.u64 == 2.0**-53, f"u={literals.u64!r} is not the float64 unit roundoff"
    assert literals.eps64 == 2.0**-52, (
        f"eps={literals.eps64!r} is not the float64 machine epsilon"
    )
    assert literals.u64 == literals.eps64 / 2, (
        "the unit roundoff is half the machine epsilon"
    )
    assert literals.eps32 == 2.0**-23, (
        f"eps32={literals.eps32!r} is not the float32 machine epsilon"
    )


def test_the_accumulation_term_grows_with_the_width() -> None:
    """The Requirement's growth term MUST be strictly increasing in `d_c`.

    This is the machine check behind the Requirement's own reason for
    stating a per-width guarantee: the relative-error term that governs a
    `d_c`-term accumulation grows with the number of terms, so a guarantee
    accounting for it cannot be a fixed multiplier. The check is exact -- no
    tolerance band, because the terms are far apart at every width.
    """
    violations = V.growth_term_violations()
    assert violations == [], (
        f"the Requirement's accumulation term does not behave as the text "
        f"states: {violations}"
    )


# --- the measurement --------------------------------------------------------


def test_the_bound_holds_under_a_fresh_measurement() -> None:
    """A fresh re-measurement MUST satisfy the Requirement's bound.

    The epsilon used here is the one PARSED OUT OF THE REQUIREMENT'S TEXT,
    not a copy held by the measurement: a check against a copy is a
    statement about the copy, and rewriting the Requirement's `eps` would
    leave it green.
    """
    violations = V.bound_violations()
    assert violations == [], (
        "the requirement's residual-bound claim does not hold under a fresh "
        f"measurement: {violations}"
    )


def test_the_shared_measurement_carries_no_transcribed_expectations() -> None:
    """The measurement MUST NOT hold a transcribed copy of the expectations.

    That copy is what drifted: it was a second, hand-maintained source of
    truth for numbers the Requirement also quoted, and nothing reconciled the
    two. The measurement now checks inequalities it derives itself and reads
    the Requirement's constants out of the Requirement, so there is nothing
    left to keep in step -- and this asserts the absence structurally, by
    AST: the module holds no float constant at all.
    """
    tree = ast.parse(_SCRIPT_PATH.read_text(encoding="utf-8"))
    floats = sorted(
        {
            node.value
            for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, float)
        }
    )
    assert set(floats) <= {0.0, 1.0}, (
        f"the shared measurement holds float constant(s) {floats}; it must "
        f"derive its constants from the Requirement's text instead of "
        f"carrying a copy of them. Only 0.0 (the identity of a maximum) and "
        f"1.0 (the unit norm the residual is measured against) are structural"
    )


def test_the_residual_bound_test_consumes_the_shared_measurement() -> None:
    """The bound test MUST NOT carry a protocol literal of its own.

    The sampling used to exist in two unlinked copies -- the constants in the
    measurement script and the literals in `tests/test_sphere.py` -- and
    nothing reconciled them: changing the script's row count left the test
    measuring a different thing while both kept passing.

    The test must therefore CALL the shared measurement and hold no numeric
    constant that could be a protocol parameter. Zero and one are allowed:
    they are the comparison target and a count, not sampling parameters.
    """
    source = (_REPO_ROOT / "tests" / "test_sphere.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    function = next(
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef)
        and node.name == "test_spherical_l2_normalize_residual_dimension_dependent_bound"
    )
    calls_sweep = any(
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "sweep"
        for node in ast.walk(function)
    )
    assert calls_sweep, (
        "the residual-bound test does not call the shared measurement's "
        "`sweep()`; it must consume the one implementation rather than "
        "re-implement the sampling"
    )
    constants = sorted(
        {
            node.value
            for node in ast.walk(function)
            if isinstance(node, ast.Constant)
            and isinstance(node.value, (int, float))
            and not isinstance(node.value, bool)
        }
    )
    assert set(constants) <= {0, 1}, (
        f"the residual-bound test holds numeric constant(s) {constants}; a "
        f"protocol parameter (a width, a draw count, a row count, a seed) "
        f"held here can drift away from the shared measurement without "
        f"anything noticing"
    )
