"""Tests for `scripts/lint_req_citation_form`: C7 form, C8 qualifier reach, C9 source freshness.

Governance `req-gov-6` "Cross-Reference Anchor Contract", clauses 1 and 1a.

Each check is exercised against the PRE-CHANGE text it was written for. A check
that only ever sees a clean tree proves nothing: it may be reporting nothing
because it detects nothing. The pre-change lines below are the exact strings
the change removed, so a fixture that stops being rejected is a fixture that
stopped testing the rule.

Two of the three checks are text-shaped (C7 reads a line, C9 reads a line and
the file it names), so a temporary file is a faithful fixture. C8 is different:
it fires only when the reference RESOLVED against a capability the line did not
name, which means the ENCLOSING capability has to own the id -- and
`capability_of_spec` resolves a path relative to the repository root by
design, so a fixture outside this repo is not a peer spec and resolves to
nothing. The enclosing capability is therefore supplied explicitly through
`monkeypatch`, which is the one thing a fixture cannot carry on its own.

The file name starts with `tests/test_lint_`, a prefix in
`pointer_scan.SELF_EXCLUDE`, so the deliberately non-permitted strings below
are not scanned by the real gate.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent
_LINT_PATH = _REPO_ROOT / "scripts" / "lint_req_citation_form.py"

# The script under test does `from lint_no_line_pointers import ...`, so
# `scripts/` must be importable while it executes. Put it on the path, execute,
# remove it again: leaving it there would let later collections import a lint
# module as first-party code.
#
# The removal takes EVERY copy of the path, not just the one this block
# added: the module under test inserts the same directory itself while it
# executes, so removing a single entry would leave the module's behind and
# the claim above would be false.
_sys_path_added = str(_REPO_ROOT / "scripts")
sys.path.insert(0, _sys_path_added)
try:
    _spec = importlib.util.spec_from_file_location(
        "_lint_req_citation_form_under_test", _LINT_PATH
    )
    assert _spec is not None and _spec.loader is not None
    F = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(F)
    del _spec

    # The shared surface module, loaded by path for the same reason: the
    # scripts directory is not a package and is not on the import path.
    _shared_spec = importlib.util.spec_from_file_location(
        "_lint_no_line_pointers_under_test",
        _REPO_ROOT / "scripts" / "lint_no_line_pointers.py",
    )
    assert _shared_spec is not None and _shared_spec.loader is not None
    P = importlib.util.module_from_spec(_shared_spec)
    _shared_spec.loader.exec_module(P)
    del _shared_spec
finally:
    while _sys_path_added in sys.path:
        sys.path.remove(_sys_path_added)


# --- the pre-change text, verbatim -----------------------------------------

#: `governance` req-gov-1, the body form. `Requirement 11` is not one of the
#: permitted forms in clause 1, so nothing binds it, nothing resolves it, and
#: the prose still reads as a citation.
PRE_C7_BODY = (
    "The claim is declared in Requirement 11 of `wayfinder/spec.md` and MUST "
    "be guarded to the same precision."
)

#: `governance` req-gov-1, the Scenario form.
PRE_C7_SCENARIO = (
    '- **WHEN** a test verifies any of `P_total == 452_329_984` '
    '(closed-form integer parameter claims from Requirement 11 "Closed-form '
    'parameter totals")'
)

#: The corrected form: a permitted reference (`Req N`) plus the title, with the
#: capability qualifier that clause 3a requires for a shared id.
POST_C7_BODY = (
    "The claim is declared in `wayfinder` Req 11 4070 MVP Hyperparameter Set "
    "and MUST be guarded to the same precision."
)

#: `decompmoe-skeleton` req-10, the parenthesis whose `wayfinder` qualifier
#: never reached `Req 21`: the intervening `Req 9` ended its reach.
PRE_C8 = (
    "(Matches master `wayfinder` Req 9 / Req 21 (Frozen MVP Hyperparameter Set "
    "— D1 Geometric-Only Fields) verbatim.)"
)

#: The corrected parenthesis: each reference carries its own adjacent
#: qualifier, so each resolves against the capability the line named.
POST_C8 = (
    "(Restates master `wayfinder` Req 9 Standard SwiGLU FFN Expert and "
    "`wayfinder` Req 21 No Shared Expert (Pure Geometric Routing); it is not a "
    "verbatim copy.)"
)

#: `decompmoe-skeleton` req-20, the quoted source literal that went stale:
#: the source was rewritten, the quotation was not. The literal FOLLOWS the
#: pointer, which is the shape the live spec uses.
PRE_C9 = (
    "The module SHALL export the Phase 4 worst case (canonical export per "
    "`beta.py::MAX_GRAD_PER_GAMMA_PHASE4` `MAX_GRAD_PER_GAMMA_PHASE4: "
    "Final[float] = 0.5 * 31.0`)."
)

#: The current literal, read from `src/decompmoe/beta.py`.
POST_C9 = (
    "The module SHALL export the Phase 4 worst case (canonical export per "
    "`beta.py::MAX_GRAD_PER_GAMMA_PHASE4` `MAX_GRAD_PER_GAMMA_PHASE4: "
    "Final[float] = ANTIPODAL_INNER_EXTREME * "
    "_MAX_GRAD_BETA_PHASE4_INTERNAL`)."
)

#: `req-9` and `req-21` are owned by BOTH capabilities in the live tree, so a
#: reference to either needs a qualifier (clause 3a).
AMBIGUOUS_INVENTORY: dict[str, set[str]] = {
    "wayfinder": {"req-9", "req-21"},
    "decompmoe-skeleton": {"req-9", "req-21"},
}

#: An id owned by exactly one capability needs no qualifier, so a dropped one
#: changes nothing and must not be reported.
SINGLE_OWNER_INVENTORY: dict[str, set[str]] = {
    "wayfinder": {"req-21"},
    "decompmoe-skeleton": {"req-9"},
}


def _write(tmp_path: Path, name: str, text: str) -> Path:
    path = tmp_path / name
    path.write_text(text + "\n", encoding="utf-8")
    return path


# --- C7 ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [PRE_C7_BODY, PRE_C7_SCENARIO],
    ids=["body", "scenario"],
)
def test_c7_rejects_the_pre_change_prose_form(tmp_path: Path, text: str) -> None:
    """The form the change removed must be reported, not silently ignored."""
    path = _write(tmp_path, "spec.md", text)
    violations = F.check_c7([path])
    assert len(violations) == 1, (
        "the non-permitted whole-Requirement form was not reported"
    )
    assert "Requirement 11" in violations[0][3]


def test_c7_rejects_each_form_the_contract_enumerates(
    tmp_path: Path,
) -> None:
    """Every form clause 1a forbids must be reported.

    The contract names three shapes -- `Requirement 11`, `Requirement #11` and
    `the Requirement 11` -- and a check that covers only the one the author
    happened to write down leaves the others invisible to every check.
    """
    forms = (
        "Requirement 11",
        "Requirement #11",
        "the Requirement 11",
        "Requirements 11",
    )
    for form in forms:
        path = _write(tmp_path, "spec.md", f"Declared in {form} of the peer spec.")
        violations = F.check_c7([path])
        assert len(violations) == 1, (
            f"the non-permitted form {form!r} was not reported"
        )
        message = violations[0][3]
        assert "non-permitted whole-Requirement reference form" in message
        assert "11" in message


def test_c7_accepts_the_permitted_form(tmp_path: Path) -> None:
    """The corrected reference binds and must not be reported."""
    path = _write(tmp_path, "spec.md", POST_C7_BODY)
    assert F.check_c7([path]) == []


def test_c7_ignores_a_form_quoted_in_a_code_span(tmp_path: Path) -> None:
    """A form quoted inside a code span is a quotation OF the form.

    The contract that forbids the forms has to be able to write them down; a
    rule that condemned its own text would be a rule that gets switched off.
    """
    text = (
        "Any other whole-Requirement prose form — `Requirement 11`, "
        "`Requirement #11`, `the Requirement 11` — is NOT a permitted form."
    )
    path = _write(tmp_path, "spec.md", text)
    assert F.check_c7([path]) == []


def test_c7_rejects_a_prose_citation_inside_a_python_docstring(
    tmp_path: Path,
) -> None:
    """A docstring is not an exemption.

    `src/**` and `tests/**` put their citations in docstrings, and a Python
    docstring opens with a run of three double quotes: a mask that treated
    quoted runs as quotations would hide every one of them.
    """
    text = '"""Module docstring that cites Requirement 11 in prose."""'
    path = _write(tmp_path, "module.py", text)
    assert len(F.check_c7([path])) == 1


def test_c7_rejects_a_citation_after_an_unterminated_backtick(
    tmp_path: Path,
) -> None:
    """An unmatched backtick is literal text, not a code span.

    CommonMark reads an unmatched backtick as a literal character. A mask
    that swallowed the rest of the line would turn a visible defect into an
    invisible one -- the wrong direction for a check that REPORTS.
    """
    path = _write(tmp_path, "spec.md", "see `beta.py and Requirement 11 here")
    assert len(F.check_c7([path])) == 1


def test_c7_does_not_mistake_a_requirement_heading(tmp_path: Path) -> None:
    """A `### Requirement:` heading is a heading, not a citation.

    The colon is what keeps it out of the prose form: after `Requirement`
    comes a colon, not whitespace-then-digits.
    """
    text = (
        "### Requirement: 4070 MVP Hyperparameter Set\n"
        "\n"
        "The system MUST adopt `d_model = 1024`.\n"
    )
    path = _write(tmp_path, "spec.md", text)
    assert F.check_c7([path]) == []


def test_c7_rejects_a_lowercase_prose_form(tmp_path: Path) -> None:
    """`requirement 11` is the same defect; the rule is case-insensitive."""
    path = _write(tmp_path, "spec.md", "See requirement 11 of the peer spec.")
    assert len(F.check_c7([path])) == 1


# --- C8 ---------------------------------------------------------------------


def test_c8_rejects_a_qualifier_that_does_not_reach(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The qualifier is present, and it does not reach its reference."""
    path = _write(tmp_path, "spec.md", PRE_C8)
    monkeypatch.setattr(
        F, "capability_of_spec", lambda _p: "decompmoe-skeleton"
    )
    violations = F.check_c8([path], AMBIGUOUS_INVENTORY)
    assert len(violations) == 1, (
        "a dropped capability qualifier was not reported"
    )
    assert "does not reach" in violations[0][3]


def test_c8_accepts_a_qualifier_that_reaches(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Each reference carries its own adjacent qualifier."""
    path = _write(tmp_path, "spec.md", POST_C8)
    monkeypatch.setattr(
        F, "capability_of_spec", lambda _p: "decompmoe-skeleton"
    )
    assert F.check_c8([path], AMBIGUOUS_INVENTORY) == []


def test_c8_accepts_a_dropped_qualifier_that_is_the_resolved_capability(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A dropped mention of the RESOLVED capability is not a defect.

    The line named `decompmoe-skeleton` and the reference resolves against
    `decompmoe-skeleton`; the qualifier did not reach, but the reader's
    reading and the gate's still agree, so there is nothing to report. Drop
    the `cap in dropped` rule and this line becomes a violation.

    The discarded mention is close enough to be INSIDE the reach window -- the
    rule under test is `cap in dropped`, not the window.
    """
    text = (
        "The `decompmoe-skeleton` Req 9 xxxxxxxxxxxxxxxx "
        "Req 21 No Shared Expert (Pure Geometric Routing)"
    )
    path = _write(tmp_path, "spec.md", text)
    monkeypatch.setattr(
        F, "capability_of_spec", lambda _p: "decompmoe-skeleton"
    )
    assert F.check_c8([path], AMBIGUOUS_INVENTORY) == []


def test_c8_reports_a_dropped_qualifier_inside_the_reach_window(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A dropped qualifier that is INSIDE the window is a defect.

    The filler puts the discarded mention 38 characters before the
    reference: inside the 48-character window, so it is seen and dropped, and
    far enough from the reference that the reader would not read it as
    qualifying it. Narrow the window and the mention falls outside it, the
    drop is not seen, and the defect stops being reported.

    The dropped mention is a DIFFERENT capability from the one the reference
    resolves against -- otherwise the `cap in dropped` rule would settle the
    verdict and the window would not be what decides it.
    """
    text = (
        "The `wayfinder` Req 9 xxxxxxxxxxxxxxxxxxxx "
        "Req 21 No Shared Expert (Pure Geometric Routing)"
    )
    path = _write(tmp_path, "spec.md", text)
    monkeypatch.setattr(
        F, "capability_of_spec", lambda _p: "decompmoe-skeleton"
    )
    violations = F.check_c8([path], AMBIGUOUS_INVENTORY)
    assert len(violations) == 1, (
        "a dropped qualifier inside the reach window was not reported"
    )


def test_c8_ignores_a_single_owner(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An id with one owner needs no qualifier, so a dropped one is noise.

    The fixture is built so that the single-owner exemption is the ONLY rule
    that can produce this verdict: `req-21` is owned by `decompmoe-skeleton`
    alone, the `wayfinder` mention IS dropped (an intervening reference ends
    its reach), and the reference resolves against the enclosing capability.
    Drop the single-owner rule and this line becomes a violation.
    """
    path = _write(tmp_path, "spec.md", PRE_C8)
    monkeypatch.setattr(
        F, "capability_of_spec", lambda _p: "decompmoe-skeleton"
    )
    inventory = {
        "decompmoe-skeleton": {"req-9", "req-21"},
        "wayfinder": {"req-9"},
    }
    assert F.check_c8([path], inventory) == []


def test_c8_reports_a_qualifier_dropped_by_a_clause_boundary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A `;` ends a qualifier's reach, exactly as an intervening reference does."""
    text = (
        "The master `wayfinder` Req 9 Standard SwiGLU FFN Expert; Req 21 "
        "No Shared Expert (Pure Geometric Routing)"
    )
    path = _write(tmp_path, "spec.md", text)
    monkeypatch.setattr(
        F, "capability_of_spec", lambda _p: "decompmoe-skeleton"
    )
    violations = F.check_c8([path], AMBIGUOUS_INVENTORY)
    assert len(violations) == 1, (
        "a qualifier ended by a clause boundary was not reported"
    )


def test_c8_accepts_a_path_form_qualifier(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A capability named by an adjacent PATH is a qualifier too.

    The path form is a different branch from the word form, and a rule that
    only knew the word form would report a correct citation.
    """
    text = (
        "Restates `openspec/specs/wayfinder/spec.md` req-9 Standard SwiGLU "
        "FFN Expert and req-21 No Shared Expert (Pure Geometric Routing)."
    )
    path = _write(tmp_path, "spec.md", text)
    monkeypatch.setattr(
        F, "capability_of_spec", lambda _p: "decompmoe-skeleton"
    )
    assert F.check_c8([path], AMBIGUOUS_INVENTORY) == []


def test_c8_ignores_a_qualifier_beyond_the_reach_window(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A qualifier further away than the window cannot be dropped.

    The window is what decides how far a qualifier reaches. Widen it and this
    line would start being reported; narrow it and the line above would stop
    being reported. Both directions are pinned, because the constant is the
    rule.
    """
    filler = "x" * 60
    text = f"The master `wayfinder` {filler} Req 9 Standard SwiGLU FFN Expert"
    path = _write(tmp_path, "spec.md", text)
    monkeypatch.setattr(
        F, "capability_of_spec", lambda _p: "decompmoe-skeleton"
    )
    assert F.check_c8([path], AMBIGUOUS_INVENTORY) == []


def test_c8_ignores_a_line_with_no_qualifier_at_all(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A reference that names no capability is C6's ambiguity report, not C8."""
    text = "The value is restated in Req 21 (Frozen MVP Hyperparameter Set)."
    path = _write(tmp_path, "spec.md", text)
    monkeypatch.setattr(
        F, "capability_of_spec", lambda _p: "decompmoe-skeleton"
    )
    assert F.check_c8([path], AMBIGUOUS_INVENTORY) == []


# --- C9 ---------------------------------------------------------------------


def test_c9_rejects_a_stale_quoted_literal(tmp_path: Path) -> None:
    """The quoted literal no longer occurs in the file it names."""
    path = _write(tmp_path, "spec.md", PRE_C9)
    violations = F.check_c9([path])
    assert len(violations) == 1, (
        "a stale quoted source literal was not reported"
    )
    assert "stale" in violations[0][3]


def test_c9_rejects_a_stale_prefix_of_the_current_line(tmp_path: Path) -> None:
    """A quotation that is only a PREFIX of the current line is stale.

    The source says `BETA_MIN: Final[float] = 0.15`; the quotation
    `BETA_MIN: Final[float] = 0.1` is a substring of it, so a whole-file
    containment test accepts a quotation that is wrong in its last character.
    """
    source = tmp_path / "beta.py"
    source.write_text(
        "BETA_MIN: Final[float] = 0.15  # the floor\n", encoding="utf-8"
    )
    assert F._literal_present(source, "BETA_MIN: Final[float] = 0.1") is False
    assert F._literal_present(source, "BETA_MIN: Final[float] = 0.15") is True


def test_c9_rejects_a_pointer_to_a_module_that_does_not_exist(
    tmp_path: Path,
) -> None:
    """An unresolvable module is reported, not skipped.

    A renamed module would otherwise leave the quotation unchecked forever,
    with no report and no note.
    """
    text = (
        "The module SHALL export the Phase 4 worst case (canonical export per "
        "`nosuch.py::MAX_GRAD_PER_GAMMA_PHASE4` `MAX_GRAD_PER_GAMMA_PHASE4: "
        "Final[float] = 0.5 * 31.0`)."
    )
    path = _write(tmp_path, "spec.md", text)
    violations = F.check_c9([path])
    assert len(violations) == 1
    assert "not a module" in violations[0][3]


def test_c9_ignores_a_pointer_into_tests(tmp_path: Path) -> None:
    """A pointer into `tests/` names a test, not a source assignment.

    A test reference followed by a quoted constant is not a stale quotation,
    and reporting it would be the false positive the narrowing was written to
    avoid.
    """
    text = (
        "checked by `tests/test_sphere.py::test_voronoi_residual` "
        "`MAX_GRAD_PER_GAMMA_PHASE4: Final[float] = 0.5`"
    )
    path = _write(tmp_path, "spec.md", text)
    assert F.check_c9([path]) == []


def test_c9_rejects_a_pointer_that_escapes_the_repository(
    tmp_path: Path,
) -> None:
    """A pointer may not name a path outside the tree.

    The pointer is REPORTED (clause 4a: a pointer whose module does not exist
    must be reported), and the file it names is never read: a gate that reads
    outside the repository is a gate whose verdict depends on the filesystem
    outside it.
    """
    text = (
        "canonical export per `../../etc/x.py::SOME_CONSTANT` "
        "`SOME_CONSTANT: Final[float] = 1.0`"
    )
    path = _write(tmp_path, "spec.md", text)
    assert F._module_source("../../etc/x.py") is None, (
        "a pointer naming a path outside the repository resolved to a file"
    )
    violations = F.check_c9([path])
    assert len(violations) == 1
    assert "not a module" in violations[0][3]


def test_c9_accepts_the_current_literal(tmp_path: Path) -> None:
    """The literal as it currently stands in `src/decompmoe/beta.py`."""
    path = _write(tmp_path, "spec.md", POST_C9)
    assert F.check_c9([path]) == []


def test_c9_ignores_a_pointer_without_a_quoted_literal(
    tmp_path: Path,
) -> None:
    """A bare `module.py::SYMBOL` pointer carries no literal to go stale."""
    text = "The constant lives in `beta.py::MAX_GRAD_PER_GAMMA_PHASE4`."
    path = _write(tmp_path, "spec.md", text)
    assert F.check_c9([path]) == []


def test_c9_rejects_a_literal_naming_another_symbol(tmp_path: Path) -> None:
    """The quoted assignment must be the symbol the pointer names."""
    text = (
        "The module SHALL export the Phase 4 worst case (canonical export per "
        "`beta.py::MAX_GRAD_PER_GAMMA_PHASE4` `MAX_GRAD_PER_C: "
        "Final[float] = 32.0`)."
    )
    path = _write(tmp_path, "spec.md", text)
    violations = F.check_c9([path])
    assert len(violations) == 1
    assert "names" in violations[0][3]


# --- the live tree ----------------------------------------------------------


def test_live_tree_has_zero_citation_form_violations() -> None:
    """End to end: the corrected tree carries no C7, C8 or C9 violation."""
    paths = F.discover_paths()[0]
    specs = [p for p in paths if F.capability_of_spec(p)]
    assert paths, "the scan surface is empty — a clean verdict would be vacuous"
    assert len(specs) == 3, (
        f"the scan surface covers {len(specs)} peer spec(s), not 3"
    )
    violations, counts = F.all_violations(paths)
    assert violations == [], (
        "the live tree carries citation-form violations:\n"
        + "\n".join(f"{v[0]}:{v[1]}: {v[3]}" for v in violations)
    )
    assert counts == {"C7": 0, "C8": 0, "C9": 0}


def test_live_tree_scan_surface_matches_the_gate() -> None:
    """The lint must scan the gate's surface, not a narrower one of its own.

    A lint that scanned fewer files would report a clean tree for the wrong
    reason: the violations it was written for would simply not be in scope.
    The shared surface module is loaded separately here, so the assertion is
    about the CONTRACT (same surface) rather than about one function object.
    """
    scanned = F.discover_paths()[0]
    assert scanned == P.discover_paths()[0]
    # And the surface really does reach the three peer specs and the source
    # tree, which is what C7, C8 and C9 read.
    for capability in ("wayfinder", "decompmoe-skeleton", "governance"):
        assert any(
            p.name == "spec.md" and p.parent.name == capability
            for p in scanned
        ), f"the scan surface does not reach the {capability} spec"
    assert any(p.suffix == ".py" and "src" in p.parts for p in scanned), (
        "the scan surface does not reach the source tree"
    )
