"""Mutation harness for the citation-integrity guards.

WHAT THIS IS. A guard that passes proves nothing unless it is also shown to
FAIL on the text it was written for. This script injects each pre-change form
into the live spec AND into the pending delta (both, because the guards read
different surfaces: the lint reads the live spec, the spec guard reads the
delta when one is open), requires the corresponding guard to turn red, and
then restores the files byte-for-byte.

The strings are NOT copied here. They come from `evidence/build_delta.py`,
which holds the edit plan that produced the delta, so a mutant cannot drift
away from the text it is meant to reinstate: if the plan changes, the mutant
changes with it.

THE SIX MUTANTS. Each one is a defect this change removes:

  1. req-10's old parenthesis -- the qualifier that never reached `Req 21`;
  2. req-20's old literal -- the quoted source text that went stale;
  3. req-11's unnumbered fourth assumption;
  4. req-gov-1's "maps those offsets to exactly the two quoted residuals";
  5. req-gov-1's residual-criterion stopping criterion;
  6. req-gov-1's non-permitted reference form (both sites).

WHICH GUARD CATCHES WHAT. The lint (C7/C8/C9) only sees the FORM of a
citation and the freshness of a quoted literal, so mutants 1, 2 and 6 turn
it red; mutants 3, 4 and 5 are claims no lint can judge, and the spec guard
(`tests/test_spec_citation_integrity.py`) is their only guard. A mutant
caught by no guard is a defect with no machine check -- which is the state
this change exists to end.

Run:
    uv run python openspec/changes/2026-10-23-fix-req-citation-integrity-and-stale-spec-quotations/evidence/mutation_check_citation_integrity.py
"""

from __future__ import annotations

import hashlib
import importlib.util
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
CHANGE = "2026-10-23-fix-req-citation-integrity-and-stale-spec-quotations"
CHANGE_ROOT = ROOT / "openspec" / "changes" / CHANGE

sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]

# The edit plan, loaded by path: the strings that define the mutants live
# there, and a second copy of them would be a second thing to keep in sync.
_PLAN_SPEC = importlib.util.spec_from_file_location(
    "_build_delta_plan", CHANGE_ROOT / "evidence" / "build_delta.py"
)
assert _PLAN_SPEC is not None and _PLAN_SPEC.loader is not None
_PLAN = importlib.util.module_from_spec(_PLAN_SPEC)
_PLAN_SPEC.loader.exec_module(_PLAN)
del _PLAN_SPEC

LINT = ROOT / "scripts" / "lint_req_citation_form.py"
SPEC_GUARD = ROOT / "tests" / "test_spec_citation_integrity.py"


@dataclass(frozen=True)
class Mutant:
    """One pre-change form, and the guard that must reject it."""

    name: str
    capability: str
    #: The text in the tree now (the corrected form).
    current: str
    #: The text to reinstate (the pre-change form).
    pre_change: str
    #: The guards that must turn red. Every mutant lists at least one.
    guards: tuple[str, ...]


MUTANTS: tuple[Mutant, ...] = (
    Mutant(
        name="req-10: the qualifier that never reached `Req 21`",
        capability="decompmoe-skeleton",
        current=_PLAN.NEW_SK10,
        pre_change=_PLAN.OLD_SK10,
        guards=("lint", "spec_guard"),
    ),
    Mutant(
        name="req-20: the stale quoted source literal",
        capability="decompmoe-skeleton",
        current=_PLAN.NEW_SK20,
        pre_change=_PLAN.OLD_SK20,
        guards=("lint", "spec_guard"),
    ),
    Mutant(
        name="req-11: the unnumbered fourth assumption",
        capability="wayfinder",
        current=_PLAN.NEW_WF11,
        pre_change=_PLAN.OLD_WF11,
        guards=("spec_guard",),
    ),
    Mutant(
        name='req-gov-1: "maps those offsets to exactly the two quoted residuals"',
        capability="governance",
        current=_PLAN.NEW_G1_EXACT,
        pre_change=_PLAN.OLD_G1_EXACT,
        guards=("spec_guard",),
    ),
    Mutant(
        name="req-gov-1: the residual-criterion stopping criterion",
        capability="governance",
        current=_PLAN.NEW_G1_CRIT,
        pre_change=_PLAN.OLD_G1_CRIT,
        guards=("spec_guard",),
    ),
    Mutant(
        name="req-gov-1: the non-permitted reference form (both sites)",
        capability="governance",
        current=_PLAN.NEW_G1_FORM,
        pre_change=_PLAN.OLD_G1_FORM,
        guards=("lint", "spec_guard"),
    ),
)


def _live_spec(capability: str) -> Path:
    return ROOT / "openspec" / "specs" / capability / "spec.md"


def _delta(capability: str) -> Path:
    return CHANGE_ROOT / "specs" / capability / "spec.md"


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _run_guard(guard: str) -> tuple[bool, str]:
    """Run one guard; return whether it turned RED, and its output."""
    if guard == "lint":
        proc = subprocess.run(
            [sys.executable, str(LINT)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
    elif guard == "spec_guard":
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", str(SPEC_GUARD), "-q"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
    else:
        raise SystemExit(f"unknown guard: {guard}")
    return proc.returncode != 0, (proc.stdout or "") + (proc.stderr or "")


def _inject(mutant: Mutant) -> list[tuple[Path, bytes]]:
    """Reinject the pre-change form in the live spec and in the delta.

    Returns the original bytes of every file it touched, for the restore.
    """
    saved: list[tuple[Path, bytes]] = []
    for path in (_live_spec(mutant.capability), _delta(mutant.capability)):
        original = path.read_bytes()
        text = original.decode("utf-8")
        hits = text.count(mutant.current)
        if hits != 1:
            raise SystemExit(
                f"{path.relative_to(ROOT)}: the current form of mutant "
                f"{mutant.name!r} occurs {hits} time(s) — a stale mutation plan"
            )
        path.write_text(text.replace(mutant.current, mutant.pre_change, 1),
                        encoding="utf-8")
        saved.append((path, original))
    return saved


def _restore(saved: list[tuple[Path, bytes]]) -> None:
    for path, original in saved:
        path.write_bytes(original)


def main() -> int:
    print("mutation check: citation integrity")
    print(f"  repo root: {ROOT}\n")

    # The baseline: with nothing injected, both guards must be GREEN. Without
    # this, a red mutant could be blamed on a tree that was already red.
    print("baseline (nothing injected):")
    baseline_ok = True
    for guard in ("lint", "spec_guard"):
        red, output = _run_guard(guard)
        print(f"  {guard}: {'RED' if red else 'GREEN'}")
        if red:
            baseline_ok = False
            print(output[-2000:])
    if not baseline_ok:
        print("\nFAILED: a guard is already red before any mutation — the "
              "mutations would prove nothing.")
        return 1

    failures: list[str] = []
    for index, mutant in enumerate(MUTANTS, 1):
        print(f"\n[{index}/{len(MUTANTS)}] {mutant.name}")
        saved = _inject(mutant)
        try:
            for guard in mutant.guards:
                red, output = _run_guard(guard)
                print(f"  {guard}: {'RED (caught)' if red else 'GREEN (MISSED)'}")
                if not red:
                    failures.append(f"{mutant.name}: {guard} did not turn red")
                    print(output[-2000:])
        finally:
            _restore(saved)
        # The restore must be byte-identical, not merely "close enough".
        for path, original in saved:
            if path.read_bytes() != original:
                failures.append(
                    f"{mutant.name}: {path.relative_to(ROOT)} was not restored "
                    "byte-identically"
                )
                print(f"  RESTORE MISMATCH: {path.relative_to(ROOT)}")
        print(f"  restored: {', '.join(str(p.relative_to(ROOT)) for p, _ in saved)}")

    print()
    if failures:
        print(f"FAILED: {len(failures)} problem(s)")
        for problem in failures:
            print(f"  - {problem}")
        return 1
    print(
        f"OK: all {len(MUTANTS)} mutants were caught, and every file was "
        "restored byte-identically."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
