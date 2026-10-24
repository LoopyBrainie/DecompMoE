"""Rule-level mutation harness: every rule of C7 / C8 / C9 must be PINNED.

WHAT THIS IS. The spec-text mutation harness
(`evidence/mutation_check_citation_integrity.py`) injects the pre-change
FORMS and requires the guards to catch them. This one asks the other
question: does the test suite actually PIN each RULE, or does it merely
agree with the current implementation?

A rule that no test pins is a rule nobody can change without breaking
something, and nobody can check without knowing what it is. Both directions
are defects: a rule too loosely pinned (the suite is green whatever the rule
says) and a rule too tightly pinned (the suite is green only for one
implementation) are the same class of problem.

The method: mutate ONE rule in the lint, run the guard suite, and require it
to go RED. A mutant that survives is a rule the suite does not pin.

EQUIVALENT MUTANTS. One mutant here is provably equivalent and is listed as
such rather than "fixed": the C7 code-span exemption asks for the whole
match to be inside the span (`all`) instead of part of it (`any`). The two
cannot differ, because the match ("Requirement" + whitespace + "#" + digits)
contains no backtick, so no code span can begin or end inside it. An
equivalent mutant is not a gap in the pinning; it is a fact about the rule.

WHAT THIS IS NOT. It is not a gate: the file name does not match
`run_gates.py`'s `LINT_GLOB`, and it is not discovered as one. It is
evidence, and it mutates the lint scripts TEMPORARILY -- every mutation is
restored byte-for-byte, and the restoration is verified.

Run:
    uv run python openspec/changes/2026-10-23-fix-req-citation-integrity-and-stale-spec-quotations/evidence/mutation_check_lint_rules.py
"""

from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
LINT = ROOT / "scripts" / "lint_req_citation_form.py"
SHARED = ROOT / "scripts" / "lint_no_line_pointers.py"
SUITE = (
    "tests/test_lint_req_citation_form.py",
    "tests/test_spec_citation_integrity.py",
)

sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]


@dataclass(frozen=True)
class RuleMutant:
    """One rule, broken on purpose, and what breaking it must prove."""

    label: str
    path: Path
    old: str
    new: str
    #: True when the mutant is equivalent to the original: the suite cannot
    #: distinguish them, and the reason is recorded in the label.
    equivalent: bool = False
    #: True when every occurrence of `old` is replaced, not just the first.
    everywhere: bool = False


MUTANTS: tuple[RuleMutant, ...] = (
    RuleMutant(
        label="C8 drops the `cap in dropped` rule",
        path=LINT,
        old="if cap is None or cap in dropped:",
        new="if cap is None:",
    ),
    RuleMutant(
        label="C8 narrows the reach window to 20 characters",
        path=SHARED,
        old="window: int = 48",
        new="window: int = 20",
        everywhere=True,
    ),
    RuleMutant(
        label="C8 widens the reach window to 500 characters",
        path=SHARED,
        old="window: int = 48",
        new="window: int = 500",
        everywhere=True,
    ),
    RuleMutant(
        label="C8 drops the single-owner exemption",
        path=LINT,
        old="if len(owners) < 2:",
        new="if False:",
    ),
    RuleMutant(
        label="C8 drops the `not dropped` guard",
        path=LINT,
        old="if not dropped:\n                continue",
        new="if False:\n                continue",
    ),
    RuleMutant(
        label="C7 narrows back to the `Requirement N` form only",
        path=SHARED,
        old=r'RE_REF_PROSE = re.compile(r"\bRequirements?\s*#?\s*(\d+)\b", re.IGNORECASE)',
        new=r'RE_REF_PROSE = re.compile(r"\bRequirement\s+(\d+)\b", re.IGNORECASE)',
    ),
    RuleMutant(
        label="C7 also matches a `### Requirement:` heading",
        path=SHARED,
        old=r'RE_REF_PROSE = re.compile(r"\bRequirements?\s*#?\s*(\d+)\b", re.IGNORECASE)',
        new=r'RE_REF_PROSE = re.compile(r"\bRequirements?:?\s*#?\s*(\d+)\b", re.IGNORECASE)',
    ),
    RuleMutant(
        label="C7 drops the code-span exemption",
        path=LINT,
        old="if all(quoted[m.start() : m.end()]):\n                continue",
        new="if False:\n                continue",
    ),
    RuleMutant(
        label="C7 asks for part of the match to be quoted (any, not all)",
        path=LINT,
        old="if all(quoted[m.start() : m.end()]):",
        new="if any(quoted[m.start() : m.end()]):",
        equivalent=True,
    ),
    RuleMutant(
        label="C9 skips a pointer whose module does not exist",
        path=LINT,
        old="if source is None:\n                violations.append(",
        new="if source is None:\n                continue\n            if False:\n                violations.append(",
    ),
    RuleMutant(
        label="C9 drops the symbol-mismatch branch",
        path=LINT,
        old="if assignment.group(1) != symbol:",
        new="if False:",
    ),
    RuleMutant(
        label="C9 compares only the left-hand name",
        path=LINT,
        old='if not _literal_present(source, literal):',
        new='if assignment.group(1) not in source.read_text(encoding="utf-8"):',
    ),
    RuleMutant(
        label="C9 falls back to whole-file containment",
        path=LINT,
        old='    normalised = " ".join(literal.split())',
        new='    normalised = " ".join(literal.split())\n'
            '    if literal in source.read_text(encoding="utf-8"):\n'
            "        return True",
    ),
)


def _run_suite() -> bool:
    """Run the guard suite; True when it went RED."""
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", *SUITE, "-q", "--no-header", "-x"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return proc.returncode != 0


def main() -> int:
    print("rule mutation check: C7 / C8 / C9")
    print(f"  repo root: {ROOT}\n")

    # The baseline: with no mutation, the suite must be GREEN. Without this,
    # a red mutant could be blamed on a suite that was already red.
    if _run_suite():
        print("FAILED: the guard suite is already red before any mutation")
        return 1
    print("baseline: the guard suite is GREEN\n")

    failures: list[str] = []
    for index, mutant in enumerate(MUTANTS, 1):
        original = mutant.path.read_text(encoding="utf-8")
        if mutant.old not in original:
            failures.append(f"{mutant.label}: the anchor is not in the source")
            print(f"[{index}/{len(MUTANTS)}] {mutant.label}\n  ANCHOR NOT FOUND")
            continue
        replaced = (
            original.replace(mutant.old, mutant.new)
            if mutant.everywhere
            else original.replace(mutant.old, mutant.new, 1)
        )
        mutant.path.write_text(replaced, encoding="utf-8")
        try:
            red = _run_suite()
        finally:
            mutant.path.write_text(original, encoding="utf-8")
        restored = mutant.path.read_bytes() == original.encode("utf-8")
        if not restored:
            failures.append(f"{mutant.label}: the source was not restored")
        if mutant.equivalent:
            state = "EQUIVALENT (not a gap)" if not red else "DISTINGUISHABLE"
            print(f"[{index}/{len(MUTANTS)}] {mutant.label}\n  {state}")
            continue
        print(f"[{index}/{len(MUTANTS)}] {mutant.label}\n  {'KILLED' if red else 'SURVIVED'}")
        if not red:
            failures.append(f"{mutant.label}: the suite did not go red")

    print()
    if failures:
        print(f"FAILED: {len(failures)} problem(s)")
        for problem in failures:
            print(f"  - {problem}")
        return 1
    killed = sum(1 for m in MUTANTS if not m.equivalent)
    print(
        f"OK: {killed} rule mutant(s) killed, every mutant equivalent to the "
        "original by construction, and every source restored byte-identically."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
