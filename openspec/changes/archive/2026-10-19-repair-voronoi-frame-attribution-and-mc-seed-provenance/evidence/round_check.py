#!/usr/bin/env python3
"""Confirm the two quoted residuals are correctly-rounded 26-digit forms.

Context: change 2026-10-19-repair-voronoi-frame-attribution-and-mc-seed-provenance,
task 1.5.

This change corrects FRAME LABELS and ATTRIBUTION. It does not correct the
numbers `1.4635872379108090131680874e-17` (N_e=16) and
`1.9420345120803994000206689e-18` (N_e=64), and that claim needs its own
evidence: a spec that quotes a 26-significant-digit literal is entitled to say
so only if the literal is the correctly rounded 26-significant-digit form of
the exact value. If it were not, "the defect is presentation only" would be
false, and this change would be fixing the wrong thing.

So: evaluate the exact residual at 120 digits, round it to the spec's digit
count with `decimal.Decimal`, and compare STRINGS. String comparison is the
decisive test here -- `Decimal.__eq__` under a default context compares after
re-rounding to that context's precision, which can mask a last-digit
difference and once reported a false MISMATCH on this very check.

Run:  uv run python evidence/round_check.py
"""

from __future__ import annotations

from decimal import Decimal, localcontext
from typing import Any

from mpmath import betainc, mp, mpf

D_C = 16

# (N_e, the spec's literal, the literal's significant-digit count)
SPEC_LITERALS = (
    (16, "1.4635872379108090131680874e-17", 26),
    (64, "1.9420345120803994000206689e-18", 26),
)
DECIMAL_LITERAL = {16: "1.1735474259197175", 64: "1.0205068247837132"}

# `mpf` is mpmath's per-context FACTORY, not a class, so it cannot appear in a
# type expression. `Any` is the honest annotation for an mpf value; the repo's
# archived evidence scripts likewise leave them unannotated.


def residual_exact(theta: Any, n_experts: int) -> Any:
    a = mpf((D_C - 1) / 2)
    return mpf(0.5) * betainc(a, mpf("0.5"), mpf(0), mp.sin(theta) ** 2,
                             regularized=True) - mpf(1) / n_experts


def significant_digits(literal: str) -> int:
    mantissa = literal.split("e")[0]
    return sum(c.isdigit() for c in mantissa)


def main() -> int:
    mp.dps = 120
    all_ok = True

    for n_experts, spec_literal, digits in SPEC_LITERALS:
        assert significant_digits(spec_literal) == digits, (
            f"{spec_literal} does not carry {digits} significant digits"
        )
        exact = abs(residual_exact(mpf(DECIMAL_LITERAL[n_experts]), n_experts))

        # `str()` of an mpf renders the full value at the working precision
        # (120 digits here), which is far more than the 26 under test, so the
        # rounding below cannot be limited by the input's own precision.
        with localcontext() as ctx:
            ctx.prec = 80
            rounded = f"{+Decimal(str(exact)):.{digits - 1}e}"

        identical = rounded == spec_literal
        all_ok &= identical

        print(f"--- N_e = {n_experts} ---")
        print(f"  exact value     : {str(exact)[:52]}...")
        print(f"  spec literal    : {spec_literal}   "
              f"({digits} significant digits)")
        print(f"  correctly rnd   : {rounded}")
        print(f"  string-identical: {identical}")
        if not identical:
            # Report the first differing position rather than just False, so a
            # future reader can see how far off it is.
            for i, (a, b) in enumerate(zip(rounded, spec_literal, strict=False)):
                if a != b:
                    print(f"  first difference at position {i}: "
                          f"rounded {a!r} vs spec {b!r}")
                    break
        print()

    if all_ok:
        print("Both spec constants are correctly rounded at their stated digit")
        print("count, so the defect is FRAME LABEL and ATTRIBUTION only -- the")
        print("numbers themselves are sound.")
    else:
        print("At least one spec constant is NOT the correctly rounded form at")
        print("its stated digit count; the quoted value itself would be a defect.")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
