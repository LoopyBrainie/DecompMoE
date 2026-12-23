"""Guards that recompute the `ln(15/16)` numeric claims out of the spec text.

A-3 / F-05: the gate could block structural violations but no guard read the
`ln(15/16)` literals from the live spec and recomputed them. These guards take
the numbers from `openspec/specs/**` text and recompute them, so editing the
literal in both delta and live cannot pass silently.

Spec locations:
* `wayfinder` `#req-26`: `γ' = ln(15/16) ≈ −0.0645385...` (3 occurrences)
* `decompmoe-skeleton` `#req-20`: the 7-decimal display (2 occurrences), the
  impl-frame reading `−0.064538521137571081` = `math.log(15) − math.log(16)`
  (2 occurrences), the exact value `−0.06453852113757117167292391568`
  (2 occurrences) and the 5-decimal display `−0.06454` (2 occurrences).
"""

from __future__ import annotations

import math
import re
from pathlib import Path

import pytest
from mpmath import mp

from decompmoe import schedule

_ROOT = Path(__file__).resolve().parents[1]
_WAYFINDER = _ROOT / "openspec" / "specs" / "wayfinder" / "spec.md"
_SKELETON = _ROOT / "openspec" / "specs" / "decompmoe-skeleton" / "spec.md"

_MINUS = "\u2212"
_DISPLAY_7 = re.compile(_MINUS + r"0\.0645385(?!\d)")
_DISPLAY_5 = re.compile(r"[-\u2212]0\.06454(?!\d)")
_IMPL_18 = re.compile(_MINUS + r"0\.064538521137571081")
_EXACT_29 = re.compile(_MINUS + r"0\.06453852113757117167292391568")


def _ascii(text: str) -> str:
    return text.replace(_MINUS, "-")


def test_wayfinder_ln_15_16_display_literals_recompute() -> None:
    """All 3 `ln(15/16) ≈ −0.0645385...` sites equal `math.log(15/16)` to 7 dp."""
    text = _WAYFINDER.read_text(encoding="utf-8")
    hits = _DISPLAY_7.findall(text)
    assert len(hits) == 3, (
        f"actual={len(hits)}; wayfinder carries 3 `ln(15/16) ≈ −0.0645385` sites"
    )
    derived = f"{math.log(15 / 16):.7f}"
    for hit in hits:
        assert _ascii(hit) == derived, f"actual={hit!r}; derived={derived!r}"


def test_skeleton_display_literals_and_impl_frame_recompute() -> None:
    """The skeleton's 7-decimal display and both impl-frame literals recompute."""
    text = _SKELETON.read_text(encoding="utf-8")
    hits7 = _DISPLAY_7.findall(text)
    assert len(hits7) == 2, (
        f"actual={len(hits7)}; skeleton carries 2 seven-decimal display sites"
    )
    derived7 = f"{math.log(15 / 16):.7f}"
    for hit in hits7:
        assert _ascii(hit) == derived7, f"actual={hit!r}; derived={derived7!r}"

    impl = _IMPL_18.findall(text)
    assert len(impl) == 2, (
        f"actual={len(impl)}; skeleton carries 2 impl-frame literals"
    )
    derived_impl = f"{math.log(15) - math.log(16):.18f}"
    for hit in impl:
        assert _ascii(hit) == derived_impl, (
            f"actual={hit!r}; derived={derived_impl!r}"
        )
    assert math.log(15 / 16) != float(_ascii(impl[0])), (
        f"actual={math.log(15 / 16)!r}; the impl frame and the exact frame are distinct floats"
    )


def test_skeleton_exact_value_literals_recompute() -> None:
    """Both exact-value literals are the `ln(15/16)` high-precision prefix."""
    text = _SKELETON.read_text(encoding="utf-8")
    hits = _EXACT_29.findall(text)
    assert len(hits) == 2, (
        f"actual={len(hits)}; skeleton carries 2 exact-value literals"
    )
    with mp.workdps(80):
        derived = mp.nstr(mp.log(mp.mpf(15) / 16), 30)
    for hit in hits:
        assert derived.startswith(_ascii(hit)), (
            f"actual={hit!r}; derived={derived!r}"
        )


def test_five_decimal_display_literals_recompute() -> None:
    """All 4 `−0.06454` display literals equal the 5dp round of the reset value."""
    way = _WAYFINDER.read_text(encoding="utf-8")
    skel = _SKELETON.read_text(encoding="utf-8")
    hits = _DISPLAY_5.findall(way) + _DISPLAY_5.findall(skel)
    assert len(hits) == 4, (
        f"actual={len(hits)}; expected 2 + 2 five-decimal display literals"
    )
    value = schedule.gamma_reset_for_phase4(16.0)
    for hit in hits:
        literal = float(_ascii(hit))
        assert round(value, 5) == literal, (
            f"actual={round(value, 5)!r}; spec literal={literal!r}"
        )
        assert value == pytest.approx(literal, abs=5e-6), (
            f"actual={value!r}; spec literal={literal!r} half-unit abs=5e-6"
        )
