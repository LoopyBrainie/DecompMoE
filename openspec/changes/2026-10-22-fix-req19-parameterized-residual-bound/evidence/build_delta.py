"""Build the `decompmoe-skeleton` req-19 delta from the live spec.

The delta is a FULL-TEXT replacement of the Requirement, so it is generated
mechanically from the current spec text rather than transcribed by hand: the
only differences are the two regions this change rewrites.

Run: `uv run python openspec/changes/2026-10-22-fix-req19-parameterized-residual-bound/evidence/build_delta.py`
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
    / "2026-10-22-fix-req19-parameterized-residual-bound"
    / "specs"
    / "decompmoe-skeleton"
    / "spec.md"
)

REQUIREMENT_HEADING = "### Requirement: Spherical L2 Normalization"
THEN_PREFIX = '- **THEN** **the Scenario heading\'s "equals 1.0" is a DISPLAY FORM'
WHEN_PREFIX = "- **WHEN** `spherical_l2_normalize(z)` is called"
OLD_SCENARIO_HEADING = "#### Scenario: A quoted residual ratio is reconstructible"

# --- region 1: the Scenario-1 THEN clause ----------------------------------
#
# Six edits, all in one line, plus one on the WHEN line above it. Each is a
# FRAGMENT replacement anchored in the live spec's text, so the parts of the
# Requirement this change does not touch stay byte-identical to the live spec
# by construction -- the delta cannot silently drift away from it.
#
#   (a) THE BOUND loses its `gamma` link. The live text claimed
#       `|pow(2).sum(-1) - 1.0| <= gamma_{d_c} := (d_c-1)*u/(1-(d_c-1)*u)`,
#       justified by "a length-d_c sum of squares carries relative error
#       gamma_{d_c-1}". That justification counts only the FINAL summation.
#       The computed quantity passes through five rounding stages -- the
#       norm's own summation, the square root, the division, the squaring and
#       the final summation -- so the sound worst case is several times
#       gamma_{d_c-1}, and the link is not a theorem. It is not even true
#       empirically: over 25.6M rows the observed extreme at d_c = 8 REACHES
#       gamma_8 and exceeds it by one ulp. The link is dropped; the bound
#       that survives is `d_c*eps`, which the guard checks against a fresh
#       measurement.
#   (b) `u` is DEFINED and `eps` is relabelled from "unit roundoff" to
#       "machine epsilon" -- 2.220446049250313e-16 IS 2^-52, the spacing of
#       floats at 1.0; the unit roundoff is 2^-53. The VALUE of eps does not
#       change, so `<= d_c*eps` does not change.
#   (c) the growth JUSTIFICATION is rewritten. The live text concluded from
#       gamma's growth that "any claim of the form `<= C*eps` for a fixed `C`
#       is false for large `d_c`" -- a statement about the FUNCTION, which is
#       false: an equally correct norm (`sqrt((z*z).sum(-1))`) keeps its
#       residual flat across the swept widths. What survives is a statement
#       about the REQUIREMENT: it claims no fixed multiplier, because the
#       accumulation term it names grows with d_c. The text now also says
#       explicitly that `d_c*eps` is NOT a restatement of gamma_{d_c-1} --
#       that is the sentence which stops the dropped link from being read
#       back in.
#   (d) the two `4*eps` claims are RETIRED, together with the per-width
#       ratio series. Both are figures without a sampling, which the
#       Requirement's own reconstructibility Scenario forbids; the MVP one
#       also loses its margin as the sample grows (0.625x of the envelope
#       over 5120 rows, 0.750x over 512000, the envelope itself over 25.6M),
#       and the "exceeded at d_c = 4096" one is reduction-order dependent
#       (the alternative norm drops that width to 0.750x and the witness
#       becomes false). What replaces them is the MVP width's own CLOSED
#       FORM: `d_c = 16` reads `<= 16*eps`, which is a closed form and not a
#       measurement.
#   (e) the GUARD sentence names both guards, because the text is now
#       checked against a fresh measurement as well as scanned.
#   (f) the protocol-P paragraph is REMOVED: after (d) this Requirement
#       quotes no measured value, so there is no protocol for it to carry.
#       The sampling moves to the guard, which is where the sampling belongs.
#
# The WHEN clause is narrowed as well: the live text scoped the Scenario to
# "any `z` with `||z||_2 >= eps`", and that is false -- `z = [1e200, 1e200]`
# overflows to an infinite norm, `z / inf` is the zero vector, and its
# squared sum is 0, so `|S - 1| = 1.0`, far outside any rounding bound. The
# domain is narrowed to a FINITE norm.

OLD_BOUND = (
    "`|pow(2).sum(-1) − 1.0| ≤ γ_{d_c} := (d_c − 1)·u / (1 − (d_c − 1)·u) "
    "≤ d_c·eps`"
)

NEW_BOUND = "`|pow(2).sum(-1) − 1.0| ≤ d_c·eps`"

OLD_THEN = (
    "where `eps = 2.220446049250313e-16` is the float64 unit roundoff and `d_c` "
    "is the last-dimension width"
)

NEW_THEN = (
    "where `eps = 2.220446049250313e-16` is the float64 machine epsilon "
    "(`2^-52`, the spacing of floats at `1.0`), `u = 1.1102230246251565e-16` "
    "is the float64 unit roundoff (`2^-53`), and `d_c` is the last-dimension "
    "width"
)

OLD_GROWTH = (
    "**the bound is DIMENSION-DEPENDENT and no dimension-independent constant "
    "bound exists**: a length-`d_c` sum of squares carries relative error "
    "`γ_{d_c−1}`, so any claim of the form `≤ C·eps` for a fixed `C` is false "
    "for large `d_c`."
)

NEW_GROWTH = (
    "**the bound is DIMENSION-DEPENDENT and this Requirement claims NO fixed "
    "multiplier**: the relative-error term that governs a `d_c`-term "
    "accumulation is `γ_{d_c−1} := (d_c − 1)·u / (1 − (d_c − 1)·u)`, and that "
    "term is strictly increasing in `d_c`, so a guarantee accounting for it "
    "is a per-width guarantee. `d_c·eps` is a guarantee ON THE MEASURED "
    "RESIDUAL; it is **not** a restatement of `γ_{d_c−1}`, which bounds the "
    "accumulation term alone and not the normalisation pipeline as a whole — "
    "the pipeline accumulates rounding error at the norm's own summation, the "
    "square root, the division, the squaring and the final summation, so no "
    "single one of those terms bounds the residual."
)

OLD_WHEN = (
    "- **WHEN** `spherical_l2_normalize(z)` is called for any `z` with `‖z‖₂ ≥ ε` "
    "(which subsumes the prior `‖z‖₂ ≥ 1 − ε` regime — the formula's relevant "
    "threshold is `ε`, not `1 − ε`)"
)

NEW_WHEN = (
    "- **WHEN** `spherical_l2_normalize(z)` is called for any `z` with "
    "`ε ≤ ‖z‖₂ < ∞` — a FINITE norm: an input whose computed `‖z‖₂` overflows "
    "to `inf` is OUTSIDE this Scenario's domain (the division `z / inf` then "
    "yields the zero vector, whose squared sum is `0`, not `1`) — and which "
    "subsumes the prior `‖z‖₂ ≥ 1 − ε` regime (the formula's relevant threshold "
    "is `ε`, not `1 − ε`)"
)

OLD_MVP = (
    "At the frozen MVP width `d_c = 16` the tight empirical envelope is "
    "`4·eps ≈ 8.88e-16` with worst observed `4.4409e-16`, but that 4-ulp "
    "constant is **valid only in the small-`d_c` regime and MUST NOT be "
    "generalised**: measured against `4·eps` the ratio reaches `1.00×` at "
    "`d_c = 512`, `1.12×` at `d_c = 1024`, `1.75×` at `d_c = 4096` and `3.00×` "
    "at `d_c = 16384` (float64; float32 first exceeds at `d_c = 4096` and "
    "reaches `2.00×` at `d_c = 16384`). Roughly half of all rows do not compare "
    "bit-equal to `1.0`, so this Scenario MUST NOT be restated as a bare `==`."
)

NEW_MVP = (
    "At the frozen MVP width `d_c = 16` the bound reads "
    "`|pow(2).sum(-1) − 1.0| ≤ 16·eps`. The bound above is per-dtype, with "
    "`eps` that dtype's machine epsilon (float32: `d_c·eps32`, "
    "`eps32 = 1.1920928955078125e-07`). Not every row compares bit-equal to "
    "`1.0`, so this Scenario MUST NOT be restated as a bare `==`."
)

OLD_GUARD = (
    "`tests/test_sphere.py::test_spherical_l2_normalize_residual_dimension_dependent_bound` "
    "guards the dimension-dependent bound across `dim ∈ {8, 16, 32, 128, 512, "
    "1024, 4096, 16384}` in both float64 and float32 and separately pins the "
    "4-ulp envelope at the MVP width."
)

NEW_GUARD = (
    "`tests/test_sphere.py::test_spherical_l2_normalize_residual_dimension_dependent_bound` "
    "guards the dimension-dependent bound across `dim ∈ {8, 16, 32, 128, 512, "
    "1024, 4096, 16384}` in both float64 and float32, and "
    "`tests/test_sphere_residual_ratio_protocol.py` checks this Requirement's "
    "text against a fresh measurement."
)

# The protocol-P paragraph: from its opening bold marker to the end of the
# sentence. It is deleted whole.
PROTOCOL_P_START = (
    "**Every `4·eps` ratio quoted in this Scenario is stated under measurement "
    "protocol P"
)
PROTOCOL_P_END = (
    "so adding or reordering widths changes the other cells' readings."
)

# --- region 2: the reconstructibility Scenario ------------------------------
#
# The Scenario NAME is NOT changed: a MODIFIED block is matched against the
# live spec scenario-by-scenario, so renaming one reads as "omits scenario X"
# plus "adds scenario Y" and the archive would refuse the delta. The scope is
# broadened through the WHEN clause instead.
#
# Two more MUSTs are added:
#   (a) the protocol must pin EVERY machine-dependent parameter the
#       measurement's arithmetic depends on -- the dtype, and the CPU numeric
#       capability where the summation order depends on it. The retired
#       float32 ratios moved with that capability and the protocol said
#       nothing about it, so the figure was not reconstructible off the
#       measuring machine.
#   (b) the quoted VALUE must be compared, by a machine check, against a fresh
#       re-measurement. A guard that only establishes that the width appears
#       in a scan set does not discharge this: a width can be scanned while
#       the figure quoted for it is wrong. That is exactly the hole the
#       retired ratio series fell through.

NEW_SCENARIO_HEADING = (
    "#### Scenario: A quoted residual ratio is reconstructible from this "
    "Scenario alone"
)

NEW_SCENARIO_WHEN = (
    "- **WHEN** this Requirement quotes a measured value (a multiplier of "
    "`4·eps`, or of `d_c·eps`, or an absolute residual, at a named width and "
    "dtype) as evidence for a bound"
)

NEW_SCENARIO_LINES = [
    NEW_SCENARIO_WHEN,
    "- **THEN** the Scenario that quotes it MUST state, inline: the sampling "
    "distribution, the width, the number of rows per draw, the number of draws, "
    "the RNG seed and where it is applied, the width ordering, the aggregation "
    "statistic, and **every machine-dependent parameter the measurement's "
    "arithmetic depends on** — in particular the dtype and, where the summation "
    "order depends on it, the CPU numeric capability. A protocol that omits a "
    "parameter the measurement depends on is not a protocol, and the figure it "
    "governs is not reconstructible off that machine",
    "- **AND** the aggregation MUST be an **extreme-value** statistic whose "
    "expectation is monotone non-decreasing in the number of sampled rows. A "
    "ratio quoted without its row count is therefore not portable: a smaller "
    "sample yields a systematically smaller worst case, and comparing two such "
    "ratios across different protocols is a category error rather than a "
    "disagreement",
    "- **AND** every width this Requirement quotes MUST appear in the scanned "
    "width set of the guarding test, so no quoted width is asserted without a "
    "machine check behind it. A width quoted in prose but absent from the "
    "guard is an **unverified claim** and MUST be either added to the guard or "
    "explicitly labelled as not reproduced",
    "- **AND** the quoted **value** MUST be compared, by a machine check, "
    "against a fresh re-measurement under that protocol; a guard that only "
    "establishes that the width appears in a scan set does **NOT** discharge "
    "this clause, because a width can be scanned while the figure quoted for "
    "it is wrong",
    "- **AND** the guard test MUST NOT be the sole carrier of the protocol; the "
    "Scenario quoting the figure MUST carry it, so a reader can reconstruct "
    "the ratio without reading test source",
]


def main() -> int:
    text = SPEC.read_text(encoding="utf-8")
    lines = text.split("\n")

    # --- locate the req-19 block ------------------------------------------
    start = next(
        i
        for i, line in enumerate(lines)
        if line.startswith(REQUIREMENT_HEADING)
    )
    end = next(
        i
        for i in range(start + 1, len(lines))
        if lines[i].startswith("### Requirement:")
    )
    block = lines[start:end]
    # The Requirement block ends at the `---` separator and the next
    # Requirement's anchor; neither belongs in a delta.
    while block and not block[-1].strip():
        block.pop()
    while block and (
        block[-1].startswith("---") or block[-1].startswith("<a id=")
    ):
        block.pop()
        while block and not block[-1].strip():
            block.pop()

    # --- region 1: the Scenario-1 WHEN clause ------------------------------
    #
    # The domain is narrowed to a FINITE norm. The live text scoped the
    # Scenario to "any `z` with `||z||_2 >= eps`", and that is false:
    # `z = [1e200, 1e200]` overflows to an infinite norm, `z / inf` is the
    # zero vector, its squared sum is 0, and `|S - 1| = 1.0` -- far outside
    # any rounding bound.
    when_idx = next(
        i for i, line in enumerate(block) if line.startswith(WHEN_PREFIX)
    )
    when = block[when_idx]
    if OLD_WHEN not in when:
        raise SystemExit(f"expected fragment not found in the WHEN clause:\n{OLD_WHEN}")
    block[when_idx] = when.replace(OLD_WHEN, NEW_WHEN)

    # --- region 1: the Scenario-1 THEN clause ------------------------------
    then_idx = next(
        i for i, line in enumerate(block) if line.startswith(THEN_PREFIX)
    )
    then = block[then_idx]

    for old, new in (
        (OLD_BOUND, NEW_BOUND),
        (OLD_THEN, NEW_THEN),
        (OLD_GROWTH, NEW_GROWTH),
        (OLD_MVP, NEW_MVP),
        (OLD_GUARD, NEW_GUARD),
    ):
        if old not in then:
            raise SystemExit(f"expected fragment not found in the THEN clause:\n{old}")
        then = then.replace(old, new)

    if PROTOCOL_P_START not in then or PROTOCOL_P_END not in then:
        raise SystemExit("protocol-P paragraph markers not found in the THEN clause")
    head, _, tail = then.partition(PROTOCOL_P_START)
    _, _, after = tail.partition(PROTOCOL_P_END)
    then = (head + after).rstrip()
    block[then_idx] = then

    # --- region 2: the reconstructibility Scenario -------------------------
    scen_idx = next(
        i for i, line in enumerate(block) if line.startswith(OLD_SCENARIO_HEADING)
    )
    tail_start = scen_idx + 1
    while tail_start < len(block) and not block[tail_start].strip():
        tail_start += 1
    tail_end = tail_start
    while tail_end < len(block) and block[tail_end].startswith("- "):
        tail_end += 1
    block[scen_idx:tail_end] = [NEW_SCENARIO_HEADING, ""] + NEW_SCENARIO_LINES

    out = "# Spec Delta\n\n## MODIFIED Requirements\n\n" + "\n".join(block) + "\n"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(out, encoding="utf-8")

    print(f"wrote {OUT.relative_to(ROOT)}")
    print(f"  requirement block: {len(block)} lines")
    print(f"  protocol-P paragraph present: {PROTOCOL_P_START in out}")
    print(f"  retired literals present: "
          f"{[s for s in ('4.4409e-16', '1.00×', '1.12×', '1.75×', '3.00×', '2.00×') if s in out]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
