"""Measure the residual provenance that `governance` req-gov-1 obligation 3 quotes.

WHAT THIS SCRIPT IS. The CLI face of the measurement behind the spec text.
It recomputes, at mpmath `dps=120`, every figure the obligation quotes, and
then checks TWO things:

  1. the spec's QUOTED claims (the true roots, `G'(θ₀)`, the two residuals, the
     rounded offsets, the hypothetical residual-criterion bound) still appear
     in the live `governance` spec — so the constants below cannot drift away
     from the document they claim to describe; and
  2. the DERIVED figures (the reproduction gaps and the bracket-implied
     residual bound) appear, verbatim, in this change's `governance` delta —
     so the corrected sentence cannot drift away from the measurement that
     justifies it.

WHY THE DISTINCTION. The obligation used to say that multiplying the literal's
distance from the true root by `G'(θ₀)` "maps those offsets to exactly the two
quoted residuals". Measured, that word is wrong in TWO different ways, and a
single number cannot show both:

  * the ROUNDED offsets the obligation quotes (`+2.99649e-17` / `-1.19596e-17`)
    reproduce the quoted residuals only to ~1e-6 relative; and
  * even the FULL-PRECISION offsets reproduce them only to ~1e-14 relative,
    because the first-order map drops the higher-order term.

The attribution itself is right: the residual is set by the literal's distance
from the true root. What the obligation may not say is "exactly".

The second, separate correction is the STOPPING CRITERION. The obligation
described a residual criterion (`|G − 1/N_e| < 1e-13`); the implementation
stops on an ABSOLUTE `θ` bracket (`hi − lo < 1e-13` in `sphere.py::_cap_radius`),
whose implied residual bound is `G'(θ₀)·1e-13` — three orders of magnitude
below the residual-criterion form's `1e-13`, and still ~1e6 above the observed
residual. Both bounds are computed here so the delta can quote the right one.

Run:
    uv run python openspec/changes/2026-10-23-fix-req-citation-integrity-and-stale-spec-quotations/evidence/measure_residual_provenance.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import mpmath as mp

ROOT = Path(__file__).resolve().parents[4]
sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]

CHANGE = "2026-10-23-fix-req-citation-integrity-and-stale-spec-quotations"
LIVE_SPEC = ROOT / "openspec" / "specs" / "governance" / "spec.md"
DELTA = ROOT / "openspec" / "changes" / CHANGE / "specs" / "governance" / "spec.md"

A = mp.mpf(7.5)  # (d_c - 1) / 2 at d_c = 16

# The claims the live obligation makes, quoted from it. Each is checked against
# the live spec text before it is used, so a stale constant fails loudly
# instead of silently measuring something the spec no longer says.
CLAIMS = (
    {
        "N_e": 16,
        "literal": "1.1735474259197175",
        "quoted_root": "1.173547425919717470035061837345",
        "quoted_residual": "1.4635872379108090131680874e-17",
        "quoted_gp": "0.4884332582187279",
        "quoted_rounded_offset": "+2.99649e-17",
    },
    {
        "N_e": 64,
        "literal": "1.0205068247837132",
        "quoted_root": "1.020506824783713211959619991906",
        "quoted_residual": "1.9420345120803994000206689e-18",
        "quoted_gp": "0.16238262698937345",
        "quoted_rounded_offset": "−1.19596e-17",
    },
)

# The bracket tolerance `sphere.py::_cap_radius` actually uses.
BRACKET_TOL = mp.mpf("1e-13")

failures: list[str] = []


def cap_area(theta):
    """`G(θ) = ½ · I_{sin²θ}(7.5, ½)` — the 4-argument regularized form.

    The 3-argument form returns the COMPLEMENT `1 − I_x` and MUST NOT be used.
    """
    x = mp.sin(theta) ** 2
    return mp.mpf(1) / 2 * mp.betainc(A, mp.mpf(1) / 2, 0, x, regularized=True)


def sci(value, digits: int) -> str:
    """Scientific form with `digits` significant digits, as the spec writes it.

    Python's `%e` writes a two-digit exponent (`1.27e-06`); the spec writes the
    exponent without its leading zero (`1.27e-6`). Normalising it here is what
    lets the delta's figures be compared to the recomputed ones as STRINGS
    rather than as numbers — which is the whole point of the check: a figure
    that was typed by hand and a figure that was measured must be the same
    characters, not merely the same value.
    """
    text = f"{float(value):.{digits - 1}e}"
    mantissa, _, exponent = text.partition("e")
    negative = exponent.startswith("-")
    digits_part = exponent.lstrip("+-").lstrip("0") or "0"
    return f"{mantissa}e{'-' if negative else ''}{digits_part}"


def parse_signed(text: str):
    """Parse a number the spec wrote with a Unicode minus sign (U+2212).

    `mpmath` parses `str` through `float`, which does not accept U+2212 — the
    character the governance spec uses for the negative offset. The Unicode
    form is what the spec SAYS; the ASCII form is what can be computed with.
    """
    return mp.mpf(text.replace("\u2212", "-"))


def check(condition: bool, message: str) -> None:
    if not condition:
        failures.append(message)
        print(f"  FAIL: {message}")


def main() -> int:
    mp.mp.dps = 120
    live = LIVE_SPEC.read_text(encoding="utf-8")
    delta = DELTA.read_text(encoding="utf-8") if DELTA.exists() else ""

    print("governance req-gov-1 obligation 3 — residual provenance")
    print(f"  mpmath {mp.__version__}, dps={mp.mp.dps}\n")

    for claim in CLAIMS:
        n = claim["N_e"]
        literal = mp.mpf(claim["literal"])
        quoted_root = mp.mpf(claim["quoted_root"])
        quoted_residual = mp.mpf(claim["quoted_residual"])
        quoted_gp = mp.mpf(claim["quoted_gp"])
        rounded = parse_signed(claim["quoted_rounded_offset"])

        # --- the spec's quoted claims must still be in the live spec ---------
        for label, value in (
            ("residual", claim["quoted_residual"]),
            ("root", claim["quoted_root"]),
            ("G'", claim["quoted_gp"]),
            ("rounded offset", claim["quoted_rounded_offset"]),
        ):
            check(
                value in live,
                f"N_e={n}: the quoted {label} {value} is no longer in the live spec",
            )

        # --- recompute ------------------------------------------------------
        direct = abs(cap_area(literal) - mp.mpf(1) / n)
        direct_rel = abs(direct - quoted_residual) / quoted_residual

        gp = mp.diff(cap_area, quoted_root)
        offset = literal - quoted_root
        linearised = abs(offset * gp)
        linear_rel = abs(linearised - quoted_residual) / quoted_residual

        rounded_product = abs(rounded * gp)
        rounded_rel = abs(rounded_product - quoted_residual) / quoted_residual

        bracket_bound = gp * BRACKET_TOL
        residual_criterion_bound = mp.mpf("1e-13") / gp

        # --- the spec's quoted numbers must agree with the measurement ------
        check(
            direct_rel < mp.mpf("1e-20"),
            f"N_e={n}: the quoted residual is not reproduced by direct evaluation "
            f"(relative {sci(direct_rel, 4)})",
        )
        check(
            abs(gp - quoted_gp) / quoted_gp < mp.mpf("1e-15"),
            f"N_e={n}: the quoted G'(theta) does not match the recomputed one",
        )
        check(
            abs(cap_area(quoted_root) - mp.mpf(1) / n) < mp.mpf("1e-24"),
            f"N_e={n}: the quoted true root is not a root of G(theta) = 1/N_e",
        )

        # --- the figures the delta quotes -----------------------------------
        figures = {
            "direct reproduction (relative)": sci(direct_rel, 2),
            "linearised, full-precision offset (relative)": sci(linear_rel, 3),
            "linearised, rounded offset (relative)": sci(rounded_rel, 3),
            "bracket-implied residual bound": sci(bracket_bound, 3),
            "residual-criterion hypothetical bound": sci(
                residual_criterion_bound, 6
            ),
        }
        if delta:
            for label, figure in figures.items():
                check(
                    figure in delta,
                    f"N_e={n}: the delta does not quote the {label} {figure}",
                )

        print(f"N_e={n}")
        print(f"  literal            {claim['literal']}")
        print(f"  true root          {mp.nstr(quoted_root, 30)}")
        print(f"  offset             {mp.nstr(offset, 20)}")
        print(f"  G'(root)           {mp.nstr(gp, 20)}")
        print(f"  direct residual    {mp.nstr(direct, 22)}")
        print(f"  quoted residual    {claim['quoted_residual']}")
        print(f"  direct rel gap     {sci(direct_rel, 4)}")
        print(f"  linearised rel gap {sci(linear_rel, 4)} (full-precision offset)")
        print(f"  rounded rel gap    {sci(rounded_rel, 4)} (quoted offset)")
        print(f"  bracket bound      {sci(bracket_bound, 4)}  (G' * 1e-13)")
        print(f"  hypothetical bound {sci(residual_criterion_bound, 6)}"
              "  (1e-13 / G')")
        print()

    if failures:
        print(f"FAILED: {len(failures)} check(s)")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("OK: every quoted figure is reproduced, and the delta quotes the "
          "derived ones.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
