"""Build the `decompmoe-skeleton` req-6 delta from the live spec.

The delta is a FULL-TEXT replacement of the Requirement, so it is generated
mechanically from the current spec text rather than transcribed by hand: the
only differences are the two clauses this change corrects.

Run: `uv run python openspec/changes/2026-10-19-fix-ne2-plateau-attribution/evidence/build_delta.py`
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]

SPEC = ROOT / "openspec" / "specs" / "decompmoe-skeleton" / "spec.md"
OUT = (
    ROOT
    / "openspec"
    / "changes"
    / "2026-10-19-fix-ne2-plateau-attribution"
    / "specs"
    / "decompmoe-skeleton"
    / "spec.md"
)

# --- clause 1: the body-level residual bound ------------------------------
#
# The body says the implementation MUST bisect "on the equation (residual
# `< 1e-9` ...)". Measured, that holds for every N_e >= 3 (residual <=
# 2.91e-14) and is VIOLATED at N_e = 2, where 1/N_e = 0.5 is exactly the
# plateau value and the bisection bracket stops ~95 ulps below the plateau
# edge.

OLD_BODY = "via bisection on the equation (residual `< 1e-9`, holding in"

NEW_BODY = (
    "via bisection on the equation (residual `< 1e-9` for every `N_e >= 3` — "
    "measured `2.91e-14` at `N_e = 3` and `2.67e-15` at `N_e = 64` — while "
    "`N_e = 2` is the single EXCEPTION at `2.264347e-08`, see the `N_e = 2` "
    "clause below; holding in"
)

# --- clause 2: the N_e = 2 attribution ------------------------------------

OLD_NE2 = (
    "The `N_e = 2` case still looks accurate (`6.71e-9` **relative to `π/N_e`**, "
    "absolute `1.0537e-8`) only because bisection lands on the `x >= 1.0` "
    "early-return plateau at `π/2` — i.e. on the plateau disclosed in "
    "`canonical_voronoi_angle` — not because the quadrature is accurate there."
)

NEW_NE2 = (
    "The `N_e = 2` case looks accurate (`6.71e-9` **relative to `π/N_e`**, "
    "absolute `1.0537e-8`) for a reason that is NOT the early return: "
    "`1/N_e = 0.5` is EXACTLY the value `G(π/2) = 0.5` takes, so the "
    "defining equation has its root at `π/2` and the bisection converges "
    "there. ⚠️ It does **not** land ON the `x >= 1.0` early-return plateau. "
    "That plateau is the CLOSED interval `[b, π/2]` with `b = "
    "1.5707963162581846` (the largest float below `π/2` whose `math.sin` "
    "still rounds to exactly `1.0`), width `1.0536712e-08` rad = `2^(-53/2)` "
    "— the plateau disclosed in `canonical_voronoi_angle`. Measured, the "
    "`N_e = 2` answer is `1.5707963162581635`, which sits `2.1094237467877974e-14` "
    "rad (95 float ulps) BELOW `b`: there `math.sin` is `0.9999999999999999` "
    "— 2 ulps under `1.0`, NOT `1.0` — and `_cap_area` returns "
    "`0.49999997735653384`, NOT `0.5`. The cause is the bisection's own "
    "`break < 1e-13` bracket plus its midpoint return, so the residual at "
    "`N_e = 2` is `2.264347e-08` — the only `N_e` at which the `< 1e-9` "
    "bound above is violated, and it is a BRACKET artefact, not a "
    "quadrature error. The two quoted figures are also DISTINCT quantities: "
    "the absolute distance to `π/2` is `1.0536733e-08` whereas the plateau "
    "WIDTH is `1.0536712e-08`; they differ by exactly the `2.11e-14` "
    "overshoot, and neither is the other."
)


def main() -> int:
    text = SPEC.read_text(encoding="utf-8")
    start = text.find("### Requirement: Voronoi Self-Consistency Threshold")
    if start < 0:
        print("could not locate the Voronoi Self-Consistency Threshold block")
        return 1
    # Cut at the EARLIER of the next requirement heading and the next anchor.
    # The anchor of the following requirement sits BEFORE its heading, so
    # stopping only at the heading would drag it into this block -- and a
    # delta carrying the next requirement's anchor relocates that anchor at
    # sync time (the historical "archive swallows the next anchor" hazard).
    # Both archived reference deltas carry zero `<a id=` lines.
    end = min(
        (p for p in (text.find("### Requirement:", start + 10),
                     text.find('<a id="', start + 10)) if p != -1),
        default=-1,
    )
    if end < 0:
        print("could not find the end of the requirement block")
        return 1
    block = text[start:end].rstrip() + "\n"
    assert "<a id=" not in block, "the block must not carry an anchor"

    for name, old, new in (
        ("body residual bound", OLD_BODY, NEW_BODY),
        ("N_e = 2 attribution", OLD_NE2, NEW_NE2),
    ):
        if old not in block:
            print(f"anchor not found: {name}")
            return 1
        block = block.replace(old, new, 1)
        print(f"patched: {name}")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        "# Spec Delta\n\n## MODIFIED Requirements\n\n" + block, encoding="utf-8"
    )
    print(f"wrote {OUT.relative_to(ROOT)}  ({len(block)} chars of requirement text)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
