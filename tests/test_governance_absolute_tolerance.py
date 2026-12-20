"""Guards for `governance` req-gov-18 (absolute-tolerance derivation) — numeric claims.

The Requirement states three numeric facts that are checked here directly:
float32 resolution at `|x| = 1` is `eps = 2**-23 = 1.1920928955078125e-07`,
`abs=1e-10` sits `1192.09×` below it (`1.1920928955078125e-07 / 1e-10 =
1192.0928955078125`), and float64 resolution at `|x| = 1` is
`eps = 2**-52 = 2.220446049250313e-16`; the 4-decimal display half-unit is
`5e-5`.

Float comparisons use `pytest.approx(expected, abs=math.ulp(expected))` — the
float64 resolution at the expected value's own magnitude is the derived bound
of req-gov-18 (a); the bit-pattern identity is pinned structurally by `.hex()`
so the rounding frame is stated rather than assumed.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest

_SPEC = Path(__file__).resolve().parents[1] / "openspec" / "specs" / "governance" / "spec.md"
_REQ18_HEADING = "### Requirement: Absolute Tolerance In A Numerical Comparison Must Be Derived And Declared"


def test_float32_resolution_at_unit_magnitude_is_power_of_two() -> None:
    """req-gov-18: eps(float32) = 2**-23 = 1.1920928955078125e-07, spacing(1.0) equals it."""
    eps32 = float(np.finfo(np.float32).eps)
    expected = 2.0**-23
    assert eps32.hex() == "0x1.0000000000000p-23", f"actual={eps32.hex()}"
    assert eps32 == pytest.approx(expected, abs=math.ulp(expected)), f"actual={eps32!r}"
    spacing = float(np.spacing(np.float32(1.0)))
    assert spacing.hex() == eps32.hex(), f"actual={spacing.hex()}"


def test_absolute_tolerance_ratio_below_float32_resolution() -> None:
    """req-gov-18: eps32 / 1e-10 = 1192.0928955078125, displayed as `1192.09×`."""
    eps32 = float(np.finfo(np.float32).eps)
    ratio = eps32 / 1e-10
    expected = 1192.0928955078125
    assert ratio == pytest.approx(expected, abs=math.ulp(expected)), f"actual={ratio!r}"
    assert round(ratio, 4) == 1192.0929, f"actual={ratio!r}"
    assert round(ratio, 2) == 1192.09, f"actual={ratio!r}"


def test_float64_resolution_at_unit_magnitude_is_power_of_two() -> None:
    """req-gov-18: eps(float64) = 2**-52 = 2.220446049250313e-16, spacing(1.0) equals it."""
    eps64 = float(np.finfo(np.float64).eps)
    expected = 2.0**-52
    assert eps64.hex() == "0x1.0000000000000p-52", f"actual={eps64.hex()}"
    assert eps64 == pytest.approx(expected, abs=math.ulp(expected)), f"actual={eps64!r}"
    spacing = float(np.spacing(np.float64(1.0)))
    assert spacing.hex() == eps64.hex(), f"actual={spacing.hex()}"


def test_four_decimal_display_half_unit_is_5e_minus_5() -> None:
    """req-gov-18 (b): the half-unit of a 4-decimal display precision is 5e-5."""
    half_unit = 0.5 * 10**-4
    assert half_unit == pytest.approx(5e-5, abs=math.ulp(5e-5)), f"actual={half_unit!r}"
    # Inside the half-unit a perturbation stays on the literal; outside it moves off.
    inside = round(0.6131 + 0.4 * half_unit, 4)
    outside = round(0.6131 + 1.2 * half_unit, 4)
    assert inside == 0.6131, f"actual={inside!r}"
    assert outside == 0.6132, f"actual={outside!r}"


def test_req_gov_18_names_the_four_reproduced_literals() -> None:
    """The Requirement text carries exactly the literals these guards reproduce."""
    text = _SPEC.read_text(encoding="utf-8")
    start = text.index(_REQ18_HEADING)
    end = text.find("\n<a id=", start)
    block = text[start:] if end == -1 else text[start:end]
    for literal in (
        "1.1920928955078125e-7",
        "1192.09×",
        "1192.0928955078125",
        "2.220446049250313e-16",
        "5e-5",
    ):
        assert literal in block, f"actual missing literal: {literal!r}"
