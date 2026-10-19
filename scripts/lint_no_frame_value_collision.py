#!/usr/bin/env python3
"""Lint gate: one measured value must not be credited to two reference frames.

Background (change 2026-10-19-repair-voronoi-frame-attribution-and-mc-seed-provenance):

`openspec/specs/governance/spec.md` req-gov-1 obligation 4 labels two values with
two reference frames -- `impl-internal reference` and `true closed-form
reference` -- and quoted `1.4635872379108090131680874e-17` under BOTH, while
also asserting the frames "coincide exactly". Measured, they do not: the
impl-internal value at the same θ is `9.71445146547012e-17` (N_e=16) and
`3.469446951953614e-17` (N_e=64). One number, two frames, and a coincidence
claim the measured arithmetic does not support. At both evaluation points
`float64` of the literal differs from the exact decimal -- by `-1.09259e-16`
(N_e=16) and `+4.00235e-17` (N_e=64), measured as `Decimal(float(lit))`
against `Decimal(lit_text)`, NOT inferred from Python's shortest-round-trip
`repr`, which displays an equality that does not exist. That is a measured
property of these two points, not a general claim about 16-significant-digit
decimals: a decimal that is float64-representable at that width (e.g.
`1.500000000000000`) coincides exactly.

This is defect class **C6** in `governance` req-gov-5: a single measured value
presented under two different reference frames.

The rule, and why each of its three parts is load-bearing
----------------------------------------------------------

1. **A frame label is a BOLDED span naming a reference.** Derived structurally
   from the file being scanned, NOT from a list of known label names: a
   hand-written label table rots the moment a Requirement invents a new frame,
   and it would report green on exactly the defect it exists to catch. The
   corpus census behind this lint found four bolded spans containing
   "reference" that are NOT frames (`spec-referenced test literals`,
   `` `LOOPS.md` reference binding ``, the C6 class heading itself,
   `Permitted reference forms.`); part 2 is what separates them.

2. **The labelled quantity is what the frame YIELDS, not where it was
   evaluated.** Both frame lines name the SAME evaluation point
   (`1.1735474259197175`) and the SAME bound (`1e-9`). Those are shared by
   construction and reporting them would make this lint permanently red on a
   correct tree -- a gate that cannot pass is not a gate. Anchoring on the
   verb that introduces the quantity separates "evaluated at X" from "yields
   Y", and it is the semantics that C6 is about: the number a frame is
   CREDITED with.

3. **Only literals at or above 15 significant digits are compared.** A stated
   bound like `1e-9` (one significant digit) is a threshold both frames are
   checked against, not a measurement either frame produced. The 15-digit floor
   is where a measurement claim and a stated bound separate in this corpus;
   the impl frame's own values sit at 15 and 16 digits, so the floor is
   directly below the shortest real measurement rather than above it.

Scope is deliberately narrow. This lint covers the frame-collision shape this
repository actually produced; it is NOT a general audit of reference-frame
annotation, and it does not attempt to judge whether an attribution clause is
true -- only whether one number is shared across two labels. The attribution
defect in `decompmoe-skeleton` req-6 is a different predicate and is fixed by
text, not by this lint.

`openspec/changes/archive/**` is out of scope by `governance` req-gov-5's
"Archive copies are not retro-edited" Scenario: an archived copy of the
pre-fix text is the historical record of what a past change did, and the
retained occurrences are registered in req-gov-1's Source field instead.

Run as a pre-commit gate or in CI:
    python scripts/lint_no_frame_value_collision.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SPECS_DIR = REPO_ROOT / "openspec" / "specs"

# Part 1: a bolded span naming a reference. Case-insensitive; the span may
# carry a suffix ("true closed-form reference (mpmath, ...)").
FRAME_LABEL = re.compile(r"\*\*(?P<label>[^*]*?reference[^*]*?)\*\*", re.IGNORECASE)

# Part 2: the verb introducing the labelled quantity. Its first occurrence on
# the line bounds the scan; everything before it describes WHERE the frame was
# evaluated, which two frames legitimately share.
YIELD_VERB = "yields"

# A number, not a version, a date, or an identifier fragment. The lookarounds
# reject `1.0205068247837132` being re-matched inside a longer token and reject
# `dps=60`'s neighbours; scientific and plain decimal forms both count.
NUMERIC = re.compile(r"(?<![\w.])(\d+\.\d+(?:[eE][+-]?\d+)?|\d+[eE][+-]?\d+)(?![\w.])")

# Part 3: see the module docstring.
MIN_SIGNIFICANT_DIGITS = 15

ARCHIVE_MARKER = "archive"


def significant_digits(literal: str) -> int:
    """Digits in the mantissa. `1e-9` is 1; `9.71445146547012e-17` is 15."""
    mantissa = literal.lstrip("+-").split("e")[0].split("E")[0]
    return sum(ch.isdigit() for ch in mantissa)


def scan(spec_path: Path) -> dict[str, list[tuple[str, int, str]]]:
    """-> {literal: [(label, lineno, spec relpath)]} for high-precision values."""
    found: dict[str, list[tuple[str, int, str]]] = {}
    relpath = spec_path.relative_to(REPO_ROOT).as_posix()
    for lineno, line in enumerate(
        spec_path.read_text(encoding="utf-8").splitlines(), 1
    ):
        match = FRAME_LABEL.search(line)
        if not match:
            continue
        tail = line[match.end():]
        if YIELD_VERB not in tail:
            continue
        quantified = tail.split(YIELD_VERB, 1)[1]
        for literal in NUMERIC.findall(quantified):
            if significant_digits(literal) >= MIN_SIGNIFICANT_DIGITS:
                found.setdefault(literal, []).append(
                    (match.group("label").strip(), lineno, relpath))
    return found


def main() -> int:
    violations: list[tuple[str, list[tuple[str, int, str]]]] = []
    for spec_path in sorted(SPECS_DIR.glob("*/spec.md")):
        # req-gov-5 excludes archived copies; this glob cannot reach them
        # anyway, and the guard states the intent rather than relying on it.
        if ARCHIVE_MARKER in spec_path.parts:
            continue
        for literal, sites in sorted(scan(spec_path).items()):
            labels = {label for label, _, _ in sites}
            if len(labels) > 1:
                violations.append((literal, sites))

    if not violations:
        print(
            "lint_no_frame_value_collision: OK (no high-precision value is "
            "credited to two reference frames)"
        )
        return 0

    print(f"lint_no_frame_value_collision: {len(violations)} C6 violation(s)")
    print()
    for literal, sites in violations:
        print(f"  value {literal} is credited to {len({s[0] for s in sites})} "
              f"different reference frames:")
        for label, lineno, relpath in sites:
            print(f"    {relpath}:{lineno}: {label}")
    print()
    print("C6 -- a single measured value presented under two different")
    print("reference frames. Re-measure each labelled path at the evaluation")
    print("point it names and give each its OWN value; a divergence is a defect")
    print("signal, not a matter of which one to quote. See")
    print("`governance` req-gov-5 defect class C6, and change")
    print("2026-10-19-repair-voronoi-frame-attribution-and-mc-seed-provenance")
    print("evidence/measure_frames.py for the recomputation entry point.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
