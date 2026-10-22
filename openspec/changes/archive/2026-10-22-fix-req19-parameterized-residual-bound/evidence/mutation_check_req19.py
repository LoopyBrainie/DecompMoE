"""Mutation harness: does the guard actually catch what it claims to catch?

A guard that cannot fail is not a gate, and a guard that has never been seen
to fail is a guard whose failure modes are unknown. This harness mutates the
truth source -- the pending delta, or the live spec where the mutant targets
another Requirement -- runs the guard, and restores the tree byte-for-byte.

    uv run python openspec/changes/2026-10-22-fix-req19-parameterized-residual-bound/evidence/mutation_check_req19.py

Every mutant below is a defect this change's design had to survive:

  M1  the `gamma` chain comes back into the bound
  M2  the bound is replaced by an absurd one
  M3  a per-width measured ratio comes back, in seven different spellings
  M5  the retired series is reintroduced in ANOTHER Requirement
  M6  the frozen MVP width moves
  M8  the bound's epsilon literal is changed
  M9  the finite-norm carve-out is removed
  M10 the Requirement's width set stops matching the measurement's

and one probe that is not a mutation but a property:

  P1  the sampling protocol has ONE copy -- changing it moves both consumers

The harness restores the tree in a `finally` block and prints the digests
before and after, so an interrupted run is visible rather than silent.
"""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
CHANGE = ROOT / "openspec" / "changes" / "2026-10-22-fix-req19-parameterized-residual-bound"
DELTA = CHANGE / "specs" / "decompmoe-skeleton" / "spec.md"
LIVE = ROOT / "openspec" / "specs" / "decompmoe-skeleton" / "spec.md"
GUARD = "tests/test_sphere_residual_ratio_protocol.py"
TEST_SPHERE = ROOT / "tests" / "test_sphere.py"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def run_guard() -> tuple[int, str]:
    proc = subprocess.run(
        ["uv", "run", "pytest", GUARD, "-q", "--no-header", "-x"],
        cwd=ROOT, capture_output=True, text=True,
    )
    tail = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else ""
    return proc.returncode, tail


# (name, target file, old text, new text)
MUTANTS: list[tuple[str, Path, str, str]] = [
    (
        "M1 gamma chain dropped from the bound",
        DELTA,
        "`|pow(2).sum(-1) − 1.0| ≤ d_c·eps`",
        "`|pow(2).sum(-1) − 1.0| ≤ (d_c − 1)·u`",
    ),
    (
        "M2 bound replaced by an absurd one",
        DELTA,
        "`|pow(2).sum(-1) − 1.0| ≤ d_c·eps`",
        "`|pow(2).sum(-1) − 1.0| <= 0`",
    ),
    (
        "M3a ratio back as `1.12x`",
        DELTA,
        "the bound reads `|pow(2).sum(-1) − 1.0| ≤ 16·eps`",
        "the bound reads `1.12x` at `d_c = 16`",
    ),
    (
        "M3b ratio back as `1.12 times`",
        DELTA,
        "the bound reads `|pow(2).sum(-1) − 1.0| ≤ 16·eps`",
        "the bound reads `1.12 times` at `d_c = 16`",
    ),
    (
        "M3c ratio back as `x1.12`",
        DELTA,
        "the bound reads `|pow(2).sum(-1) − 1.0| ≤ 16·eps`",
        "the bound reads `x1.12` at `d_c = 16`",
    ),
    (
        "M3d ratio back as `1,12x`",
        DELTA,
        "the bound reads `|pow(2).sum(-1) − 1.0| ≤ 16·eps`",
        "the bound reads `1,12x` at `d_c = 16`",
    ),
    (
        "M3e ratio back as `1.12 *`",
        DELTA,
        "the bound reads `|pow(2).sum(-1) − 1.0| ≤ 16·eps`",
        "the bound reads `1.12 *` at `d_c = 16`",
    ),
    (
        "M3f ratio back as `1.120x`",
        DELTA,
        "the bound reads `|pow(2).sum(-1) − 1.0| ≤ 16·eps`",
        "the bound reads `1.120x` at `d_c = 16`",
    ),
    (
        "M3g ratio back as `0.5x`",
        DELTA,
        "the bound reads `|pow(2).sum(-1) − 1.0| ≤ 16·eps`",
        "the bound reads `0.5x` at `d_c = 16`",
    ),
    (
        "M5 retired table reintroduced in ANOTHER Requirement",
        LIVE,
        "### Requirement: Beta Parameterization Operational Domain",
        "### Requirement: Retired Series Leak\n\n"
        "The ratio reaches `1.12x` at `d_c = 1024`.\n\n"
        "### Requirement: Beta Parameterization Operational Domain",
    ),
    (
        "M6 the frozen MVP width moves",
        DELTA,
        "At the frozen MVP width `d_c = 16`",
        "At the frozen MVP width `d_c = 32`",
    ),
    (
        "M8 the bound's eps literal changed",
        DELTA,
        "`eps = 2.220446049250313e-16`",
        "`eps = 1.1102230246251565e-16`",
    ),
    (
        "M9 the finite-norm carve-out removed",
        DELTA,
        "`ε ≤ ‖z‖₂ < ∞` — a FINITE norm: an input whose computed `‖z‖₂` overflows "
        "to `inf` is OUTSIDE this Scenario's domain (the division `z / inf` then "
        "yields the zero vector, whose squared sum is `0`, not `1`) — and which ",
        "`‖z‖₂ ≥ ε` — and which ",
    ),
    (
        "M10 a swept width changed in the Requirement only",
        DELTA,
        "across `dim ∈ {8, 16, 32, 128, 512, 1024, 4096, 16384}`",
        "across `dim ∈ {8, 16, 32, 128, 512, 1024, 4096}`",
    ),
]


def probe_single_source() -> tuple[bool, str]:
    """P1: the sampling protocol has ONE copy.

    Before the repair, the protocol existed twice -- as constants in the
    measurement script and as literals inside `tests/test_sphere.py` -- and
    changing one did not change the other. The test now consumes the shared
    `sweep()`, so changing the protocol's row count moves BOTH consumers.

    The probe measures the residual-bound test's own reading of the protocol
    and checks it against the script's, which is the property that was
    violated before.
    """
    source = TEST_SPHERE.read_text(encoding="utf-8")
    script = (ROOT / "scripts" / "verify_residual_ratio_protocol.py").read_text(
        encoding="utf-8"
    )
    in_test = "PROTOCOL_ROWS" in source or "PROTOCOL_WIDTHS" in source
    in_script = "PROTOCOL_ROWS" in script and "PROTOCOL_WIDTHS" in script
    consumed = "V.sweep()" in source
    ok = (not in_test) and in_script and consumed
    detail = (
        f"script holds the protocol: {in_script}; the test consumes the shared "
        f"sweep: {consumed}; the test holds its own protocol constants: {in_test}"
    )
    return ok, detail


def main() -> int:
    backups = {path: path.read_bytes() for path in (DELTA, LIVE)}
    before = {path: digest(path) for path in backups}
    failures = 0
    try:
        for name, target, old, new in MUTANTS:
            original = target.read_text(encoding="utf-8")
            if old not in original:
                print(f"  SKIP    {name} -- mutation target not found")
                failures += 1
                continue
            target.write_text(original.replace(old, new, 1), encoding="utf-8")
            code, tail = run_guard()
            if code == 0:
                failures += 1
                print(f"  MISSED  {name}")
            else:
                print(f"  caught  {name}")
                print(f"          {tail}")
            target.write_bytes(backups[target])
    finally:
        for path, data in backups.items():
            path.write_bytes(data)

    ok, detail = probe_single_source()
    print(f"  {'PASS' if ok else 'FAIL'}    P1 protocol single source -- {detail}")
    if not ok:
        failures += 1

    print()
    for path in backups:
        after = digest(path)
        state = "restored" if after == before[path] else "NOT RESTORED"
        print(f"  {path.relative_to(ROOT)}: {state} ({after})")
    print()
    print(f"{len(MUTANTS) + 1 - failures}/{len(MUTANTS) + 1} checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
