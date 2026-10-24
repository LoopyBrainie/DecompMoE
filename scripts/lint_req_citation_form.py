#!/usr/bin/env python3
"""Lint gate: a citation must be a PERMITTED form, its qualifier must REACH
it, and a quoted source literal must match the file it names.

Background (change `2026-10-23-fix-req-citation-integrity-and-stale-spec-quotations`):

Three defects that the existing gates cannot see. All three shipped green.

  C7 — a NON-PERMITTED whole-Requirement form. `governance` req-gov-6
      clause 1 permits `Req N` / `req-N` / `#req-N` plus the Requirement
      title. The prose form `Requirement 11` is not one of them, and none of
      RE_REF_HASH / RE_REF_PLAIN / RE_REF_WORD matches it: it bound nothing,
      C5 never judged it, C4 never resolved it, and the prose still read as
      a citation. A form no check recognises is invisible to every check.

  C8 — a capability qualifier that does not REACH its reference. The span
      between them contains a boundary (an intervening `Req N`, a `;`), so
      `nearest_capability` drops the qualifier and the reference resolves
      against the enclosing capability — a capability the line never named.
      When a title fragment for that wrong target also sits on the line, the
      citation binds and reads as correct: the two errors cancel out, and
      the only trace is an ambiguity count nobody reads.

  C9 — a quoted source literal that has gone stale. A spec that names
      `beta.py::MAX_GRAD_PER_GAMMA_PHASE4` and then quotes the assignment
      keeps quoting it after the source is rewritten: the quoted FORM goes
      stale while the VALUE stays right, so nothing that reads the value can
      notice.

EVERY predicate here is delegated. `RE_REF_PROSE` and `discarded_qualifiers`
come from `lint_no_line_pointers`; the ambiguity inventory is
`anchor_inventory`; the binding rules stay C4's and C5's. This script adds no
second implementation of the reference rules, because the census
(`scripts/census_req_citations.py`) and this gate must not disagree about
what a reference is — a census that disagrees with its own gate is worse
than either of them, because it silently moves the target the migration is
held to.

The three checks are scoped to what the corpus actually contains (measured at
the baseline commit): C7 to the one non-permitted prose form, C8 to ids that
exist in more than one capability (a single owner needs no qualifier, so a
dropped one is harmless), and C9 to `Final`-annotated assignment literals
following a `*.py::SYMBOL` pointer. A wider rule would fire on test-name
references and prose quotations, and a false positive that has to be
excepted is a rule that gets switched off.
"""

from __future__ import annotations

import contextlib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lint_no_line_pointers import (  # noqa: E402
    RE_REF_PROSE,
    RE_REF_WORD,
    anchor_inventory,
    capability_of_spec,
    discarded_qualifiers,
    discover_paths,
    iter_lines,
    nearest_capability,
    resolve_capability,
)

_REPO_ROOT = Path(__file__).resolve().parent.parent

#: A code pointer to a module member: `beta.py::MAX_GRAD_PER_GAMMA_PHASE4`.
#:
#: The module part is deliberately narrower than a path: no `..` segment, so
#: the pointer cannot escape the repository, and no leading `/`. The path
#: separators are allowed so `decompmoe/beta.py` resolves too.
RE_SOURCE_POINTER = re.compile(
    r"`([A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*\.py)::([A-Za-z_][A-Za-z0-9_]*)`"
)

#: The quoted literal that follows such a pointer, e.g.
#: `MAX_GRAD_PER_GAMMA_PHASE4: Final[float] = 0.5 * 31.0`.
RE_FINAL_ASSIGNMENT = re.compile(
    r"^([A-Za-z_][A-Za-z0-9_]*)\s*:\s*Final\[[^\]]+\]\s*=\s*\S"
)

#: Where a pointer's module may live, most specific first.
MODULE_SEARCH_PATHS = (
    "src/decompmoe",
    "src",
    "tests",
    "",
)

#: The prefixes whose modules are SOURCE. A quotation of a source assignment
#: is what C9 is about; a pointer into `tests/` names a test, and a test
#: reference followed by a quoted constant is not a stale quotation.
SOURCE_PREFIXES = ("src/decompmoe", "src")


def _module_source(module: str) -> Path | None:
    """The file a `module.py` pointer names, if the repo has one."""
    for prefix in MODULE_SEARCH_PATHS:
        candidate = _REPO_ROOT / prefix / module if prefix else _REPO_ROOT / module
        if candidate.is_file():
            return candidate
    return None


def _is_source_module(path: Path) -> bool:
    """True when the resolved module lives under `src/`."""
    try:
        relative = path.resolve().relative_to((_REPO_ROOT / "src").resolve())
    except ValueError:
        return False
    return bool(relative.parts)


def _literal_present(source: Path, literal: str) -> bool:
    """True when the source's CURRENT text contains the quoted assignment.

    The comparison is against the ASSIGNMENT LINE, with a trailing comment
    stripped, not against the whole file: a whole-file substring test accepts
    a stale quotation that happens to be a PREFIX of the current line. The
    source says `BETA_MIN: Final[float] = 0.15`; the stale quotation
    `BETA_MIN: Final[float] = 0.1` is a substring of it, and would pass a
    containment test while being wrong in the last character.

    Whitespace is normalised, because the quotation and the source line need
    not agree on runs of spaces; the raw line is accepted as well, so a
    literal that itself contains a `#` still matches.
    """
    normalised = " ".join(literal.split())
    for line in source.read_text(encoding="utf-8").splitlines():
        stripped = line.split("#", 1)[0].rstrip()
        for candidate in (line, stripped):
            if " ".join(candidate.split()) == normalised:
                return True
    return False


def _closed_code_span_mask(line: str) -> bytearray:
    """Mark the positions of `line` that lie inside a CLOSED code span.

    This is deliberately NOT `pointer_scan.code_span_mask`, and the difference
    is the point. C1's historical-marker exemption wants to OVER-mask: a
    token in backticks must not exempt a pointer, so an unterminated run
    swallows the rest of the line and a double-quoted run is masked too. A
    check that REPORTS wants the opposite, because over-masking turns a
    visible defect into an invisible one.

    So here: only a CLOSED backtick run masks; an unterminated run is literal
    text (CommonMark); and a double-quoted run is not a code span at all --
    which matters because a Python docstring opens with a run of three double
    quotes, and `src/**` and `tests/**` put their citations in docstrings.

    The shared mask keeps its own semantics untouched: C1's verdicts must not
    move because a new check needed a different policy.
    """
    mask = bytearray(len(line))
    n = len(line)
    i = 0
    while i < n:
        if line[i] != "`":
            i += 1
            continue
        j = i
        while j < n and line[j] == "`":
            j += 1
        run = j - i
        # A closing run of exactly the same length ends the span.
        k, close = j, -1
        while k < n:
            if line[k] == "`":
                m = k
                while m < n and line[m] == "`":
                    m += 1
                if m - k == run:
                    close = m
                    break
                k = m
            else:
                k += 1
        if close < 0:
            # An unmatched run is literal text: it marks nothing.
            i = j
            continue
        for position in range(i, close):
            mask[position] = 1
        i = close
    return mask


def check_c7(paths) -> list[tuple[Path, int, str, str]]:
    """A whole-Requirement reference written in a form clause 1a does not permit.

    A form inside a CLOSED code span is a QUOTATION of the form, not a
    citation of a Requirement. The distinction is not cosmetic: `governance`
    req-gov-6 clause 1a has to be able to WRITE DOWN the forbidden forms in
    order to forbid them, and a rule that flagged its own contract would make
    the corrected spec unlintable -- the defect would then be "fix the rule to
    fit the text", which is how a gate gets switched off.

    The mask is taken with `quotes=False` and `unterminated="literal"`, both
    of which are the OPPOSITE of C1's historical-marker exemption:

      * `quotes=False` -- a Python docstring opens with a run of three double
        quotes, so marking quoted runs would mask every docstring, and
        `src/**` and `tests/**` put their citations in docstrings.
      * `unterminated="literal"` -- an unmatched backtick is literal text
        (CommonMark), and an unclosed fence must not swallow the rest of the
        line. C1 wants the opposite: there, over-masking only risks a missed
        EXEMPTION, while here it would turn a visible defect invisible.

    `_closed_code_span_mask` implements exactly that policy, and leaves the
    shared mask's own semantics alone.
    """
    violations = []
    for path, line_no, line in iter_lines(paths):
        quoted = _closed_code_span_mask(line)
        for m in RE_REF_PROSE.finditer(line):
            if all(quoted[m.start() : m.end()]):
                continue
            violations.append(
                (
                    path,
                    line_no,
                    line.strip()[:120],
                    f"C7 non-permitted whole-Requirement reference form "
                    f"'{m.group(0).strip()}' — clause 1a permits "
                    "`Req N` / `req-N` / `#req-N` plus the Requirement title",
                )
            )
    return violations


def check_c8(paths, inventory) -> list[tuple[Path, int, str, str]]:
    """A capability qualifier that does not reach the reference it qualifies."""
    violations = []
    for path, line_no, line in iter_lines(paths):
        own = capability_of_spec(path)
        for m in RE_REF_WORD.finditer(line):
            rid = f"req-{m.group(1)}"
            pos = m.start()
            owners = [cap for cap, ids in inventory.items() if rid in ids]
            if len(owners) < 2:
                # A single owner needs no qualifier: a dropped one changes
                # nothing, so reporting it would be noise.
                continue
            # A qualifier that REACHED this reference settles it: the reader's
            # reading and the gate's agree, and any OTHER mention on the line
            # being discarded is irrelevant. The defect is a reference whose
            # ONLY qualifier was discarded while the line still names a
            # capability.
            if nearest_capability(line, pos, rid) is not None:
                continue
            dropped = discarded_qualifiers(line, pos, rid)
            if not dropped:
                continue
            cap, _outcome = resolve_capability(rid, line, pos, own, inventory)
            if cap is None or cap in dropped:
                # Either the reference resolved to nothing at all, or it
                # resolved to the very capability the line named -- in which
                # case the reader's reading and the gate's agree.
                #
                # The path-form qualifier (`openspec/specs/wayfinder/spec.md`)
                # needs no branch of its own: the capability a path names is
                # also the capability the path's own mention contributes, so
                # `cap in dropped` already covers it. An earlier draft had a
                # `capability_from_path` early-continue here, and a rule
                # mutation proved it unreachable: removing it changes no
                # verdict, on any input.
                continue
            violations.append(
                (
                    path,
                    line_no,
                    line.strip()[:120],
                    f"C8 the capability qualifier {dropped[0]!r} does not reach "
                    f"this reference — something between them ends its reach "
                    f"(an intervening reference or a clause boundary), so the "
                    f"reference resolved against {cap!r} instead",
                )
            )
    return violations


def check_c9(paths) -> list[tuple[Path, int, str, str]]:
    """A quoted source literal that no longer matches the file it names.

    Three decisions, each of which the review of this change forced into the
    open:

    1. The quotation must be the CURRENT text of the assignment, compared
       against the source's LINE rather than the file as a whole (a whole-file
       substring test accepts a stale quotation that is a PREFIX of the
       current line).
    2. The pointer must name a module under `src/`. A pointer into `tests/`
       names a test; a test reference followed by a quoted constant is not a
       stale quotation, and reporting it would be the false positive the
       narrowing was written to avoid.
    3. A pointer whose module does not exist is REPORTED, not skipped: a
       renamed module would otherwise make this check blind to that citation
       forever, with no report and no note.
    """
    violations = []
    for path, line_no, line in iter_lines(paths):
        for m in RE_SOURCE_POINTER.finditer(line):
            module, symbol = m.group(1), m.group(2)
            literal_match = re.match(r"\s*`([^`\n]+)`", line[m.end():])
            if literal_match is None:
                continue
            literal = literal_match.group(1)
            assignment = RE_FINAL_ASSIGNMENT.match(literal)
            if assignment is None:
                continue
            source = _module_source(module)
            if source is None:
                violations.append(
                    (
                        path,
                        line_no,
                        line.strip()[:120],
                        f"C9 the pointer names {module}, which is not a module "
                        f"of this repository — the quotation of "
                        f"{assignment.group(1)!r} cannot be checked against a "
                        "file that does not exist",
                    )
                )
                continue
            if not _is_source_module(source):
                # A test pointer is not a source quotation.
                continue
            if assignment.group(1) != symbol:
                violations.append(
                    (
                        path,
                        line_no,
                        line.strip()[:120],
                        f"C9 the quoted source literal names "
                        f"{assignment.group(1)!r} but the pointer names "
                        f"{symbol!r}",
                    )
                )
                continue
            if not _literal_present(source, literal):
                violations.append(
                    (
                        path,
                        line_no,
                        line.strip()[:120],
                        f"C9 the quoted source literal {literal!r} does not "
                        f"occur in {module} — the quote is stale",
                    )
                )
    return violations


def all_violations(paths) -> tuple[list[tuple[Path, int, str, str]], dict]:
    """Run C7, C8 and C9; return the violations and the per-check counts."""
    specs = [p for p in paths if capability_of_spec(p)]
    inventory = anchor_inventory(specs)
    c7 = check_c7(paths)
    c8 = check_c8(paths, inventory)
    c9 = check_c9(paths)
    counts = {"C7": len(c7), "C8": len(c8), "C9": len(c9)}
    return c7 + c8 + c9, counts


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, ValueError):
            stream.reconfigure(  # type: ignore[attr-defined]
                encoding="utf-8", errors="replace"
            )

    args = list(sys.argv[1:] if argv is None else argv)
    if args:
        paths = [Path(a) for a in args]
    else:
        paths, _excluded = discover_paths()
    specs = [p for p in paths if capability_of_spec(p)]

    if not specs:
        print("lint_req_citation_form: ABORT — no capability spec file was "
              "recognised, so C7/C8/C9 would pass vacuously.")
        return 1

    violations, counts = all_violations(paths)

    print("req-gov-6 C7 (reference form) / C8 (qualifier reach) / "
          "C9 (quoted source freshness)")
    print(f"  scanned: {len(paths)} file(s)")
    print(f"  C7 non-permitted forms   : {counts['C7']}")
    print(f"  C8 qualifier drops       : {counts['C8']}")
    print(f"  C9 stale source literals : {counts['C9']}")

    for path, line_no, text, msg in violations:
        rel = path.as_posix()
        print(f"\n  {rel}:{line_no}\n    {text}\n    -> {msg}")

    if violations:
        print(f"\nFAIL  {len(violations)} violation(s) found")
        return 1
    print("\nPASS  every citation is a permitted form, every qualifier reaches "
          "its reference, every quoted source literal matches its file")
    return 0


if __name__ == "__main__":
    sys.exit(main())
