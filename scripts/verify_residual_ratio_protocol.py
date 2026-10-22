"""Measure the normalisation residual and check `req-19`'s bound.

WHAT THIS SCRIPT IS. The CLI face of the SHARED measurement, and the single
owner of everything the `req-19` guard needs:

  * protocol P -- the sampling (seed, widths, draws, rows);
  * the measurement itself (`sweep`);
  * the reading of the Requirement's own text (`spec_literals`).

WHY EVERYTHING ELSE IS HERE AND NOT IN THE TESTS. There used to be two
unlinked copies of the protocol -- the constants in this script and the
literals in `tests/test_sphere.py` -- and nothing reconciled them: changing
`PROTOCOL_ROWS` here left the test measuring a different thing while both
kept passing. One implementation, one set of constants, one measurement.

WHY THE REQUIREMENT'S TEXT IS READ HERE. The bound this script checks is
`worst <= d_c * eps`, and `eps` is a literal the Requirement quotes. A check
that used this file's own copy of that literal would be a statement about
this file, not about the Requirement: rewriting the Requirement's `eps`
would leave the check green. So the epsilons are PARSED OUT of the text in
force, and this file holds no copy of them at all -- there is no float
constant anywhere in this module (the guard asserts that with an AST check).

WHAT WAS RETIRED, AND WHY IT IS NOT HERE. The Requirement used to quote a
`4*eps` ratio per width (`1.00x` at `d_c = 512`, `1.12x` at `1024`, ...).
Measured, no single measurement protocol produces that series: `d_c = 16`'s
quoted value needs at most two draws, while `d_c = 512`'s needs at least ten
draws of 1024 rows or more -- opposite corners of the (rows, draws) plane --
so the two figures are mutually inconsistent. The float32 entries were
worse: they move with the CPU's numeric capability
(`ATEN_CPU_CAPABILITY=default` reads `1.000x` / `1.875x` where `avx2` and
`avx512` read `1.125x` / `2.000x`), and the protocol said nothing about that
parameter. A figure that no protocol reproduces, and that changes with the
machine, is not a claim -- it is a sample.

The two `4*eps` claims this change first proposed as replacements were
retired in turn, for reasons the measurement itself shows:

  * "the `4*eps` envelope is VALID at `d_c = 16`" is a figure without a row
    count. Its margin is not robust: the observed worst at that width grows
    from `0.625x` of the envelope over 5120 rows to `0.750x` over 512000
    rows, and reaches the envelope itself over 25.6M rows. The Requirement's
    own reconstructibility Scenario forbids a quoted ratio without its
    sampling, and a claim whose margin collapses with sampling depth is
    exactly that.
  * "the `4*eps` envelope is EXCEEDED at `d_c = 4096`" is reduction-order
    dependent. Replacing `torch.linalg.norm` with the mathematically
    equivalent `sqrt((z*z).sum(-1))` -- also a norm, also correct -- drops
    that width to `0.750x` of the envelope and the witness is false. A
    negative claim ("the function does NOT satisfy this tighter bound")
    fails whenever the implementation improves.

What survives is the one claim with the right shape: `worst <= d_c * eps`,
a POSITIVE requirement on the implementation, which a better
implementation can only satisfy more comfortably, and which both norms
reproduce identically at every swept width with at least a 2.7x margin.

Run: `uv run python scripts/verify_residual_ratio_protocol.py`
"""
from __future__ import annotations

import importlib
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

# Imported via importlib rather than a top-level `from ... import` so the
# sys.path bootstrap above runs first without tripping E402 -- the same shape
# `scripts/recompute_docstring_numbers.py` uses.
sphere = importlib.import_module("decompmoe.sphere")

# --- protocol P (the sampling the guarding test uses) ----------------------
#
# The single copy. `tests/test_sphere.py` and the guard both read these
# constants from here rather than repeating them, so the protocol cannot
# drift between the measurement and the checks that read it.

PROTOCOL_SEED = 0
PROTOCOL_WIDTHS = (8, 16, 32, 128, 512, 1024, 4096, 16384)
PROTOCOL_DRAWS = 20
PROTOCOL_ROWS = 256

# --- where the req-19 text in force lives -----------------------------------

PENDING_DELTA = (
    ROOT
    / "openspec"
    / "changes"
    / "2026-10-22-fix-req19-parameterized-residual-bound"
    / "specs"
    / "decompmoe-skeleton"
    / "spec.md"
)
LIVE_SPEC = ROOT / "openspec" / "specs" / "decompmoe-skeleton" / "spec.md"

REQUIREMENT_HEADING = "### Requirement: Spherical L2 Normalization"

#: The Requirement's own literals, parsed out of the text in force.
_EPS_RE = re.compile(r"`eps = ([\d.e+-]+)`")
_U_RE = re.compile(r"`u = ([\d.e+-]+)`")
_EPS32_RE = re.compile(r"`eps32 = ([\d.e+-]+)`")
_MVP_WIDTH_RE = re.compile(r"At the frozen MVP width `d_c = (\d+)`")
_WIDTHS_RE = re.compile(r"across `dim ∈ \{([\d, ]+)\}`")


@dataclass(frozen=True)
class Cell:
    """One measured `(dtype, width)` cell of the sweep."""

    worst: float
    rows_not_bit_equal: int


@dataclass(frozen=True)
class Literals:
    """The closed forms the Requirement quotes, read out of its text."""

    eps64: float
    u64: float
    eps32: float
    mvp_width: int
    widths: tuple[int, ...]


def effective_req19_text() -> str:
    """The req-19 text in force: a pending delta supersedes the live spec.

    The change `2026-10-22-fix-req19-parameterized-residual-bound` carries the
    corrected req-19 as a delta; until it is synced, the live spec still holds
    the superseded wording. Once the change is archived the delta moves away
    and the live spec carries the corrected text, so this resolves either way.
    """
    if PENDING_DELTA.exists():
        return PENDING_DELTA.read_text(encoding="utf-8")
    return LIVE_SPEC.read_text(encoding="utf-8")


def req19_block() -> str:
    """The req-19 Requirement block, whichever file the text came from.

    Scoped to the Requirement so that a claim about req-19 cannot be
    satisfied by a matching literal elsewhere in the capability, and so that
    the block is the same shape in the delta (which ends at EOF) and in the
    live spec (which ends at the next Requirement's anchor).
    """
    lines = effective_req19_text().split("\n")
    start = next(
        i for i, line in enumerate(lines) if line.startswith(REQUIREMENT_HEADING)
    )
    end = len(lines)
    for i in range(start + 1, len(lines)):
        if lines[i].startswith("### Requirement: ") or lines[i].startswith("<a id="):
            end = i
            break
    return "\n".join(lines[start:end])


def spec_literals() -> Literals:
    """Read the Requirement's closed forms out of the text in force.

    Nothing here is a default that can drift: if the Requirement's text does
    not carry a literal, this raises rather than quietly substituting one.
    """
    block = req19_block()

    def capture(pattern: re.Pattern[str], what: str) -> str:
        match = pattern.search(block)
        if match is None:
            raise ValueError(
                f"req-19 no longer carries {what}; the Requirement's text was "
                f"reworded and the guard can no longer read its literals"
            )
        return match.group(1)

    widths = tuple(
        int(part)
        for part in capture(_WIDTHS_RE, "the swept width set").split(",")
    )
    return Literals(
        eps64=float(capture(_EPS_RE, "the float64 machine epsilon")),
        u64=float(capture(_U_RE, "the float64 unit roundoff")),
        eps32=float(capture(_EPS32_RE, "the float32 machine epsilon")),
        mvp_width=int(capture(_MVP_WIDTH_RE, "the frozen MVP width")),
        widths=widths,
    )


def eps_for(dtype: torch.dtype, literals: Literals) -> float:
    """The Requirement's epsilon for `dtype`, read from its text."""
    return literals.eps32 if dtype is torch.float32 else literals.eps64


def sweep() -> dict[tuple[torch.dtype, int], Cell]:
    """Measure every cell of protocol P, in protocol-P stream order.

    The dtype loop is outer and the width loop inner, so each cell's
    position in the shared random stream is fixed by that exact ordering:
    appending a width is safe, reordering one changes the neighbouring cells'
    readings.
    """
    torch.manual_seed(PROTOCOL_SEED)
    measured: dict[tuple[torch.dtype, int], Cell] = {}
    for dtype in (torch.float64, torch.float32):
        for dim in PROTOCOL_WIDTHS:
            worst = 0.0
            rows_not_bit_equal = 0
            for _ in range(PROTOCOL_DRAWS):
                z = torch.randn(PROTOCOL_ROWS, dim, dtype=dtype)
                out = sphere.spherical_l2_normalize(z)
                sums = out.pow(2).sum(-1)
                worst = max(worst, float((sums - 1.0).abs().max()))
                rows_not_bit_equal += int((sums != 1.0).sum())
            measured[(dtype, dim)] = Cell(worst, rows_not_bit_equal)
    return measured


def bound_violations(
    measured: dict[tuple[torch.dtype, int], Cell] | None = None,
    literals: Literals | None = None,
) -> list[str]:
    """Return one message per violated bound; an empty list means all hold.

    The bound is the Requirement's own: `worst <= d_c * eps`, with `eps`
    parsed out of the Requirement's text. Nothing else is checked here --
    the closed-form consistency of the Requirement's constants is a separate
    question, answered by `growth_term_violations`.
    """
    if measured is None:
        measured = sweep()
    if literals is None:
        literals = spec_literals()
    violations: list[str] = []

    for dtype in (torch.float64, torch.float32):
        eps = eps_for(dtype, literals)
        for dim in literals.widths:
            cell = measured[(dtype, dim)]
            bound = dim * eps
            if cell.worst > bound:
                violations.append(
                    f"{dtype} d_c={dim}: worst {cell.worst:.6e} exceeds the "
                    f"dimension-dependent bound d_c*eps = {bound:.6e}"
                )
    return violations


def growth_term_violations(literals: Literals | None = None) -> list[str]:
    """Check the Requirement's closed forms against each other, exactly.

    Two claims, both about constants rather than about a measurement:

    1. the accumulation term `gamma_{d_c-1}` is strictly increasing in
       `d_c` -- this is what makes the Requirement's guarantee a per-width
       one, and the Requirement says so;
    2. `gamma_{d_c-1} <= d_c * eps` -- the accumulation term the Requirement
       names is dominated by the bound it states.

    Note what is NOT checked, and why: the Requirement does NOT claim the
    residual is bounded by `gamma_{d_c-1}`. The normalisation pipeline
    accumulates rounding error from the norm's own summation, the square
    root, the division, the squaring and the final summation, so
    `gamma_{d_c-1}` -- which bounds the LAST of those alone -- is not an
    upper bound for the residual, and the Requirement says so explicitly.
    """
    if literals is None:
        literals = spec_literals()
    violations: list[str] = []

    def gamma(dim: int, unit_roundoff: float) -> float:
        return (dim - 1) * unit_roundoff / (1 - (dim - 1) * unit_roundoff)

    for dtype, eps in (("float64", literals.eps64), ("float32", literals.eps32)):
        unit_roundoff = eps / 2
        previous = 0.0
        for dim in literals.widths:
            current = gamma(dim, unit_roundoff)
            if current <= previous:
                violations.append(
                    f"{dtype} d_c={dim}: the accumulation term "
                    f"gamma_(d_c-1) = {current:.6e} does not exceed its value "
                    f"at the previous width ({previous:.6e}); the Requirement "
                    f"states that term is strictly increasing in d_c"
                )
            if current > dim * eps:
                violations.append(
                    f"{dtype} d_c={dim}: the accumulation term "
                    f"gamma_(d_c-1) = {current:.6e} exceeds the Requirement's "
                    f"bound d_c*eps = {dim * eps:.6e}"
                )
            previous = current
    return violations


def main() -> int:
    literals = spec_literals()
    measured = sweep()

    print(f"torch {torch.__version__}  cpu capability {torch._C._get_cpu_capability()}")
    print(
        f"protocol P: seed={PROTOCOL_SEED}, dtype outer float64->float32, "
        f"widths inner {PROTOCOL_WIDTHS}, {PROTOCOL_DRAWS} draws x "
        f"{PROTOCOL_ROWS} rows, aggregation max |out.pow(2).sum(-1) - 1.0|"
    )
    print()
    print("OBSERVATIONS -- the sweep is a report, not a specification claim:")
    header = f"{'dtype':18} {'d_c':>6} {'worst':>14} {'vs d_c*eps':>12} {'d_c*eps bound':>14}"
    print(header)
    print("-" * len(header))

    for dtype in (torch.float64, torch.float32):
        eps = eps_for(dtype, literals)
        for dim in PROTOCOL_WIDTHS:
            cell = measured[(dtype, dim)]
            bound = dim * eps
            print(
                f"{str(dtype):18} {dim:>6} {cell.worst:>14.6e} "
                f"{cell.worst / bound:>11.3f}x {bound:>14.6e}"
            )

    violations = bound_violations(measured, literals) + growth_term_violations(literals)
    print()
    if violations:
        print(f"FAIL: {len(violations)} bound(s) not reproduced")
        for v in violations:
            print(f"  - {v}")
        return 1
    print(
        "OK: the dimension-dependent bound d_c*eps holds at every swept width "
        "in both dtypes, and the Requirement's accumulation term is strictly "
        "increasing in the width"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
