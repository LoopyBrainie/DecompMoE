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
    "still rounds to exactly `1.0`), width `1.0536712e-08` rad ≈ `2^(-53/2)` "
    "(the two agree to `1.7e-8` relative, the gap being the `2.22e-16` float "
    "grid near `π/2`) — the plateau disclosed in `canonical_voronoi_angle`. "
    "Measured, the `N_e = 2` answer is `1.5707963162581635`, which sits "
    "`2.1094237467877974e-14` rad (95 float ulps in the `[1, 2)` binade) BELOW "
    "`b`: there `math.sin` is `0.9999999999999999` — `1 - 2^-53`, ONE ulp "
    "under `1.0`, NOT `1.0` — while `x = sin^2` is `0.9999999999999998` — "
    "`1 - 2^-52`, TWO ulps under `1.0` — so `_cap_area` is evaluated at the "
    "2-ulp argument and returns `0.49999997735653384`, NOT `0.5`. The cause is "
    "the bisection's own `break < 1e-13` bracket plus its midpoint return, so "
    "the residual at `N_e = 2` is `2.264347e-08` **at `signature_dim = 16`** — "
    "the only `N_e` at which the `< 1e-9` bound above is violated, and it is a "
    "BRACKET artefact, not a quadrature error. That residual is NOT a constant "
    "of `N_e`: it grows with `signature_dim` (measured `4.743187e-09` at "
    "`signature_dim = 2`, `1.517820e-08` at `8`, `3.283290e-08` at `32`, "
    "`4.699776e-08` at `64`), so it MUST be quoted with its `signature_dim` "
    "attached. The two quoted figures are also DISTINCT quantities: "
    "the absolute distance to `π/2` is `1.0536733e-08` whereas the plateau "
    "WIDTH is `1.0536712e-08`; they differ by exactly the `2.11e-14` "
    "overshoot, and neither is the other."
)


# --- clause 3: the d_c = 2 root claim (A1) ---------------------------------
#
# "in particular `canonical_voronoi_angle(N_e, 2) == π/2` exactly" has a FREE
# `N_e`, so it reads as "for any N_e the result is π/2" — but the root is
# π/N_e, which is π/2 only at N_e = 2. It also names a FUNCTION, and the
# function returns a float: `canonical_voronoi_angle(N_e, 2)` never equals
# π/2 exactly (measured 1.053673e-08 away at N_e = 2).

OLD_A1 = "in particular `canonical_voronoi_angle(N_e, 2) == π/2` exactly"

NEW_A1 = (
    "in particular `canonical_voronoi_angle(N_e, 2)` targets `π/N_e`, which is "
    "`π/2` only at `N_e = 2`; the root is `π/2` in EXACT REAL ARITHMETIC only, "
    "and the IMPLEMENTATION returns a bisection approximation to it, never the "
    "exact root (measured deviation below)"
)

# --- clause 4: the "independent of N_e" deviation claim (A2) ----------------
#
# The claim "independent of N_e (≈ 4.46e-14 at every N_e measured)" holds
# only for N_e >= 4. It is 1.509903e-14 at N_e = 3 and 1.053673e-08 at
# N_e = 2 — the very case the surrounding sentence is about.

OLD_A2 = (
    "deviates from `π/N_e` by an amount **independent of `N_e`** (`≈ 4.46e-14` "
    "absolute at every `N_e` measured), because bisection converges on an "
    "absolute `θ` bracket (`break < 1e-13`);"
)

NEW_A2 = (
    "deviates from `π/N_e` by an amount **independent of `N_e` for `N_e >= 4`** "
    "(`4.463097e-14` absolute at `N_e = 4 / 8 / 16` and `4.464484e-14` at "
    "`N_e = 32 / 64 / 128`, measured), because bisection converges on an "
    "absolute `θ` bracket (`break < 1e-13`) — but that constancy does **not** "
    "extend to `N_e = 3` (`1.509903e-14`) nor to `N_e = 2` (`1.0536733e-08`), "
    "the latter being the `N_e = 2` case above, whose answer is set by the "
    "plateau bracket rather than by the `break < 1e-13` tolerance;"
)

# --- clause 5: scope the "attain that identity" claim (A9) -----------------

OLD_A9 = "the implementation DOES attain that identity. `_betainc_regu"

NEW_A9 = (
    "the implementation DOES attain that identity **in the QUADRATURE** — the "
    "returned float is a bisection approximation to the root, not the root "
    "itself (see the deviation figures above). `_betainc_regu"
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
        ("d_c = 2 root claim", OLD_A1, NEW_A1),
        ("N_e-independent deviation claim", OLD_A2, NEW_A2),
        ("attain-that-identity scope", OLD_A9, NEW_A9),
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
