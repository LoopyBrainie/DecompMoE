"""Gate-level tests for `scripts/lint_ticket_drift.py`: the ticket-drift guard.

WHAT IS PINNED HERE
-------------------
The contracts come from the change `2026-10-25-add-ticket-drift-guard`:

  * `specs/governance/spec.md` — "a ticket value contradicting its bound
    Requirement is reported", "the check cannot pass vacuously",
    "the association key is derived, not registered";
  * `design.md` D7 — the "can go red" evidence is a SYNTHETIC fixture, never a
    live ticket (the audit's named drift families are all annotated already, so
    they cannot serve as live positives);
  * `design.md` D8 — the summary discloses the JUDGED POPULATION next to the
    violation count, so a zero violation count can never be read as coverage;
  * `design.md` D9 — the PUBLICATION MODE is a policy decision: a survey-only
    publication reports violations and exits 0; a blocking publication exits
    non-zero.

WHY EVERY TREE HERE IS SYNTHETIC
--------------------------------
The live ticket corpus and the live specs change with every change. A gate
test that reads them asserts something about the corpus today, not about the
gate. Every tree below is built under `tmp_path` from a synthetic Requirement
and synthetic tickets, so the assertions hold whatever the corpus does.

WHY THE EXIT CODE IS ASSERTED OVER BOTH PUBLICATION MODES
----------------------------------------------------------
The exit code is a function of TWO inputs: the violations found, and the mode
the gate is published in (D9). The repository currently publishes the
survey-only mode, in which a violation is reported but not fatal — so the
exit-1 path is unreachable from the command line as shipped. Pinning only the
survey mode would leave the exit-1 path untested (a mutation that deletes
`return 1` would survive); pinning only the blocking mode would assert a
publication the repository does not use. Both are therefore exercised, with
`MODE` — the gate's own publication switch, not its logic — varied between
them. The mode is restored by `monkeypatch` after each test.

CONVENTION
----------
The script under test is loaded via `importlib` rather than the import system,
so `scripts/` never becomes a `sys.path` entry of this test module; lint
scripts are infrastructure, not first-party code, and putting the directory on
the path would leak it into unrelated test collections. (The script arranges
its own imports at run time; that is the script's business.)
"""
from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
_GATE_SCRIPT = _REPO_ROOT / "scripts" / "lint_ticket_drift.py"

_spec = importlib.util.spec_from_file_location(
    "_lint_ticket_drift_under_test", _GATE_SCRIPT
)
assert _spec is not None and _spec.loader is not None, "Could not load gate script spec"
_gate = importlib.util.module_from_spec(_spec)

# The gate script inserts its own directory into `sys.path` to import
# `ticket_drift`; undo that so the session's import namespace stays clean.
_saved_sys_path = list(sys.path)
try:
    _spec.loader.exec_module(_gate)
finally:
    sys.path[:] = _saved_sys_path


# --- synthetic corpus ---------------------------------------------------------

#: A Requirement that states one value for one quantity and binds one ticket.
_SPEC_TEXT = """### Requirement: Beta Initialisation
<a id="req-beta"></a>

**Source:** `wayfinder/tickets/DRIFT-1.md`

The closed-form initial gate width MUST be `β_0 = 1.035060`.
"""

#: The ticket contradicts the Requirement: 1.0 is not in {1.035060} at four
#: significant digits, so this site is a drift.
_TICKET_DRIFTING = """# Drifting Fixture

- The initial gate width is `β_0 = 1.0` for the MVP.
"""

#: The ticket agrees with the Requirement: same value, no violation.
_TICKET_MATCHING = """# Matching Fixture

- The initial gate width is `β_0 = 1.035060` for the MVP.
"""

#: The ticket contradicts the Requirement but closes the violation the way the
#: spec prescribes: a canonical `(historical, ...)` supersede annotation naming
#: the Requirement. The annotation sits on the site's own line, so it is in the
#: site's block and exempts it.
_TICKET_ANNOTATED = """# Annotated Fixture

- The initial gate width is `β_0 = 1.0` for the MVP. (historical, β_0=1.0; superseded by spec req-beta Beta Initialisation (#req-beta))
"""

#: The ticket names a quantity the Requirement never states, so the site is
#: INCOMPARABLE rather than judged: the judged population is 0 while the
#: violation count is also 0 — the case D8 says must not read as coverage.
_TICKET_UNCOMPARABLE = """# Uncomparable Fixture

- The initial gate scale is `γ_init = -3.5` for the MVP.
"""

#: A ticket that no `**Source:**` field names and that carries no annotation:
#: nothing binds it, so it must be disclosed as unbound, never silently
#: skipped.
_TICKET_UNBOUND = """# Orphan Fixture

- This ticket is bound to nothing at all: `β_0 = 1.0`.
"""


def _write_tree(root: Path, tickets: dict[str, str]) -> Path:
    """Materialise a synthetic repository tree and return its root.

    The gate reads exactly two directories: `openspec/specs/<capability>/spec.md`
    and `wayfinder/tickets/<ID>.md`. No other file is needed — in particular no
    `.git` and no live corpus — so the tree is fully self-contained.
    """
    (root / "openspec" / "specs" / "wayfinder").mkdir(parents=True)
    (root / "wayfinder" / "tickets").mkdir(parents=True)
    (root / "openspec" / "specs" / "wayfinder" / "spec.md").write_text(
        _SPEC_TEXT, encoding="utf-8"
    )
    for name, text in tickets.items():
        (root / "wayfinder" / "tickets" / name).write_text(text, encoding="utf-8")
    return root


def _run(capsys, *argv: str) -> tuple[int, str]:
    """Run the gate in-process; return its exit code and its stdout."""
    code = _gate.main(list(argv))
    captured = capsys.readouterr()
    return code, captured.out


def _run_in_mode(capsys, monkeypatch, mode: str, *argv: str) -> tuple[int, str]:
    """Run the gate as if it were published in `mode`.

    `MODE` is the gate's publication switch (D9), not its logic: it decides
    whether a violation is fatal. Varying it is how both halves of the
    exit-code contract can be asserted while the implementation stays untouched.
    """
    monkeypatch.setattr(_gate, "MODE", mode)
    return _run(capsys, *argv)


def _summary(capsys, monkeypatch, mode: str, tree: Path) -> dict:
    """The gate's machine-readable summary for `tree` in publication `mode`."""
    _code, out = _run_in_mode(capsys, monkeypatch, mode, "--json", "--root", str(tree))
    return json.loads(out)


# --- 1. the violating path ----------------------------------------------------


def test_violating_tree_is_reported_with_both_values(tmp_path, capsys):
    """A contradicting value is reported with everything the spec demands.

    The delta spec's Scenario "a ticket value contradicting its bound
    Requirement is reported" requires the ticket file, the site, the bound
    Requirement, the quantity and BOTH values to be reported. In the
    survey-only publication (D9) the report is non-fatal: the exit code is 0
    and the violation is disclosed.
    """
    tree = _write_tree(tmp_path, {"DRIFT-1.md": _TICKET_DRIFTING})

    code, out = _run(capsys, "--root", str(tree))

    assert code == 0, "survey-only publication reports violations without failing"
    assert "wayfinder/tickets/DRIFT-1.md" in out, "the ticket file must be named"
    assert "β_0" in out, "the quantity must be named"
    assert "1.0" in out, "the ticket's value must be shown"
    assert "1.035060" in out, "the bound Requirement's value must be shown"
    assert "wayfinder/req-beta" in out, "the bound Requirement must be named"
    assert re.search(r"violations\s*:\s*1\b", out), "the violation count must be 1"


def test_violating_tree_is_fatal_in_the_blocking_publication(tmp_path, capsys, monkeypatch):
    """In the blocking publication, the same tree exits non-zero (D9).

    This is the exit-1 path. It is unreachable from the command line as
    shipped — the repository publishes the survey-only mode — so it is pinned
    here by varying the publication switch; otherwise a mutation that deleted
    the `return 1` would survive the suite.
    """
    tree = _write_tree(tmp_path, {"DRIFT-1.md": _TICKET_DRIFTING})

    code, out = _run_in_mode(
        capsys, monkeypatch, "blocking", "--strict", "--root", str(tree)
    )

    assert code == 1, "a violation must be fatal in the blocking publication"
    assert "wayfinder/tickets/DRIFT-1.md" in out


def test_survey_publication_does_not_block_even_with_strict(tmp_path, capsys):
    """`--strict` cannot promote a survey-only publication to a blocking one.

    D9 fixes the publication mode before the survey runs: when the survey says
    the value comparison is not reliable on the current corpus, the gate is
    published survey-only and a violation is reported rather than fatal. This
    test makes that coupling explicit instead of leaving a reader to infer it
    from a zero exit code.
    """
    tree = _write_tree(tmp_path, {"DRIFT-1.md": _TICKET_DRIFTING})

    code, out = _run(capsys, "--strict", "--root", str(tree))

    assert code == 0
    assert "survey-only" in out, "the summary must say the violations are not fatal"
    assert re.search(r"violations\s*:\s*1\b", out), "the violation is still disclosed"


# --- 2. the clean path --------------------------------------------------------


def test_clean_tree_with_a_matching_value_exits_zero_in_both_publications(
    tmp_path, capsys, monkeypatch
):
    """A ticket that agrees with its Requirement is not a violation."""
    tree = _write_tree(tmp_path, {"DRIFT-1.md": _TICKET_MATCHING})

    survey_code, survey_out = _run(capsys, "--root", str(tree))
    blocking_code, _ = _run_in_mode(
        capsys, monkeypatch, "blocking", "--strict", "--root", str(tree)
    )

    assert survey_code == 0
    assert blocking_code == 0
    assert re.search(r"violations\s*:\s*0\b", survey_out)


def test_clean_tree_closed_by_a_canonical_annotation_exits_zero_in_both_publications(
    tmp_path, capsys, monkeypatch
):
    """A violating value annotated as historical is exempt, not a violation.

    The spec's Scenario "a drift violation is closed by an annotation, not by
    a silent edit" makes the annotation the closing mechanism. The exemption
    must be visible in the summary (the site leaves the judged population and
    lands in the exempt count) — a zero violation count achieved by never
    looking at the site would be a different, and dishonest, result.
    """
    tree = _write_tree(tmp_path, {"DRIFT-1.md": _TICKET_ANNOTATED})

    survey_code, survey_out = _run(capsys, "--root", str(tree))
    blocking_code, _ = _run_in_mode(
        capsys, monkeypatch, "blocking", "--strict", "--root", str(tree)
    )

    assert survey_code == 0
    assert blocking_code == 0
    assert re.search(r"violations\s*:\s*0\b", survey_out)
    assert re.search(
        r"sites\s*/\s*exempt\s*/\s*n-a\s*:\s*1\s*/\s*1\s*/\s*0\b", survey_out
    ), "the annotated site must be counted as exempt, not merely unreported"


# --- 3. the synthetic fixture (D7) --------------------------------------------


def test_fixture_self_check_reports_one_drift_and_passes(capsys):
    """D7: the "can go red" evidence is a synthetic fixture, and it works.

    The gate ships its own contradicting ticket/Requirement pair. Running it
    must find that pair — one drift finding — and the self-check must succeed
    (exit 0), because a failing self-check means the gate CANNOT go red.
    """
    code, out = _run(capsys, "--fixture")

    assert code == 0, "the fixture self-check must pass when the gate can go red"
    assert "CAN go red" in out

    # The disclosed count is 1 ...
    assert re.search(r"\(\s*1\s+finding\(s\)\s*\)", out), out

    # ... and it is recomputable from the gate's own fixture constants, so the
    # message cannot drift away from what the check actually produced.
    report = _gate._td.run_check(
        {"fixture": _gate.FIXTURE_SPEC},
        {"wayfinder/tickets/FIXTURE-1.md": _gate.FIXTURE_TICKET},
        _gate._td.DEFAULT_VOCABULARY,
    )
    drifts = [finding for finding in report.findings if finding.kind == "drift"]
    assert len(drifts) == 1
    assert drifts[0].quantity == "β_0"


# --- 4. the summary discloses the judged population (D8) -----------------------


def test_summary_discloses_judged_population_and_violation_count(
    tmp_path, capsys, monkeypatch
):
    """D8: the summary carries BOTH the judged population and the count.

    A reader who sees "0 violations" must be able to ask "0 out of how many
    comparisons?" — so both numbers have to be present, and they have to be
    numbers rather than prose.
    """
    tree = _write_tree(tmp_path, {"DRIFT-1.md": _TICKET_DRIFTING})

    summary = _summary(capsys, monkeypatch, "survey", tree)

    assert "judged_population" in summary
    assert "violations" in summary
    assert isinstance(summary["judged_population"], int)
    assert isinstance(summary["violations"], int)
    assert summary["judged_population"] == 1
    assert summary["violations"] == 1


def test_zero_judged_population_is_stated_as_zero_not_omitted(
    tmp_path, capsys, monkeypatch
):
    """D8: zero violations must not read as coverage.

    When nothing could be compared, the summary writes 0 for the judged
    population — in the machine-readable form AND in the human-readable form.
    A reader who only reads the human summary must be able to see that the
    corpus was not covered.
    """
    tree = _write_tree(tmp_path, {"DRIFT-1.md": _TICKET_UNCOMPARABLE})

    summary = _summary(capsys, monkeypatch, "survey", tree)
    assert summary["judged_population"] == 0
    assert summary["violations"] == 0

    _code, out = _run(capsys, "--root", str(tree))
    assert re.search(r"judged population\s*:\s*0\b", out), out
    assert re.search(r"violations\s*:\s*0\b", out), out


# --- 5. unbound tickets are disclosed ------------------------------------------


def test_unbound_ticket_is_disclosed_not_silently_skipped(tmp_path, capsys, monkeypatch):
    """A ticket neither bound nor annotated must appear in the summary.

    The spec's Scenario "the association key is derived, not registered"
    requires an unbound ticket to be reported as unbound and explicitly forbids
    skipping it silently.
    """
    tree = _write_tree(
        tmp_path,
        {"DRIFT-1.md": _TICKET_DRIFTING, "ORPHAN-1.md": _TICKET_UNBOUND},
    )

    summary = _summary(capsys, monkeypatch, "survey", tree)
    assert "wayfinder/tickets/ORPHAN-1.md" in summary["unbound_tickets"]

    _code, out = _run(capsys, "--root", str(tree))
    assert "wayfinder/tickets/ORPHAN-1.md" in out


# --- 6. the publication mode is self-described --------------------------------


def test_summary_states_the_publication_mode(tmp_path, capsys, monkeypatch):
    """A reader must not have to guess what a zero exit code means.

    The gate can exit 0 because there is no drift, or because it is published
    survey-only and does not block. Those are different states, and the summary
    says which one applies.
    """
    tree = _write_tree(tmp_path, {"DRIFT-1.md": _TICKET_DRIFTING})

    _code, out = _run(capsys, "--root", str(tree))
    assert "mode" in out
    assert _gate.MODE in out, "the current publication mode must be stated"

    summary = _summary(capsys, monkeypatch, "survey", tree)
    assert summary["mode"] == "survey"
    assert summary["blocking"] is False


# --- the gate as a process -----------------------------------------------------


def test_process_exit_code_matches_the_published_mode(tmp_path):
    """The real process exit code is the one the summary describes.

    `main()` returns the exit code, and the script exits with it; running the
    script as a process is what proves the two are the same number.
    """
    tree = _write_tree(tmp_path, {"DRIFT-1.md": _TICKET_DRIFTING})

    completed = subprocess.run(
        [sys.executable, str(_GATE_SCRIPT), "--root", str(tree)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0, "survey-only publication does not fail"
    assert "wayfinder/tickets/DRIFT-1.md" in completed.stdout
