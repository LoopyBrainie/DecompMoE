"""Unit tests for `scripts/ticket_drift.py`: the ticket drift guard's library.

wayfinder req-gov-4 keeps `wayfinder/tickets/**` under a *monitoring* duty
(the tickets are advisory, but a stale one still contaminates `src/` and
`tests/`). Change `2026-10-25-add-ticket-drift-guard` turns the numeric half
of that duty into a machine check — design.md Decisions D1-D9 plus the
governance spec delta's Scenario list are the contracts pinned here.

Why these assertions are load-bearing
--------------------------------------
* A drift gate that cannot go red is worthless. Every "MUST report" case is
  pinned with a SYNTHETIC corpus whose ticket value and Requirement value
  contradict each other. Synthetic on purpose: the live ticket corpus changes,
  and a test that tracks it would flip for reasons unrelated to the rule under
  test (design.md D7 argues the same for the gate's own self-check fixture).
* A drift gate that reports MORE than it should is worse than one that stays
  silent, because every false positive teaches its readers to ignore it. So
  the exemption, comparability and equivalence tests are not "does it complain
  about X" but "does it stay silent about X, and for the documented reason".
* The disclosure tests pin the population the gate judged, because a zero
  violation count is unreadable without it (design.md D8).

The module under test is loaded through importlib rather than the import
system, so `scripts/` never becomes a sys.path entry of this test session
(only the module itself adds its own directory, which it needs in order to
reuse the two lint helpers that already own the `**Source:**` field and the
`(historical, ...)` annotation grammars). It is registered in `sys.modules`
before execution because `@dataclass` resolves its own module through
`sys.modules` while the class body is being created.

The synthetic Requirements are anchored `req-N` / `req-N-alt` — the
repository's own placeholder notation for "a Requirement number". The
placeholder is not decoration: the pointer lint (C4) resolves every
`req-<id>` it finds under `tests/`, and a fixture naming an id that exists
in no live capability would turn the live-tree pointer gate red. The
placeholder notation is recognised as notation, so the fixture stays
invisible to it.
"""
from __future__ import annotations

import importlib.util
import sys
from decimal import Decimal
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent
_MODULE_PATH = _REPO_ROOT / "scripts" / "ticket_drift.py"
_spec = importlib.util.spec_from_file_location(
    "_ticket_drift_under_test", _MODULE_PATH
)
assert _spec is not None and _spec.loader is not None, "Could not load module spec"
D = importlib.util.module_from_spec(_spec)
sys.modules["_ticket_drift_under_test"] = D
_spec.loader.exec_module(D)
del _spec

#: The compiled boundary-aware matcher set every value assertion goes through.
_PATTERNS = D.vocabulary_patterns(D.DEFAULT_VOCABULARY)


# --- synthetic corpus builders ------------------------------------------------


def _spec_text(anchor: str, title: str, body: str, *tickets: str) -> str:
    """A one-Requirement capability spec with a well-formed `**Source:**` field.

    The anchor sits on the line AFTER the heading — the layout
    `parse_requirements` reads. The live corpus writes its anchor ABOVE the
    heading instead, so this fixture pins the parser's own convention rather
    than the corpus layout. The `**Source:**` field lists its tickets as
    backtick-wrapped reverse links, primary first, exactly as
    `lint_no_source_field_drift` requires of the live corpus.
    """
    source = ", ".join(f"`wayfinder/tickets/{ticket}.md`" for ticket in tickets)
    return (
        f"### Requirement: {title}\n"
        f'<a id="{anchor}"></a>\n\n'
        f"{body}\n\n"
        f"**Source:** {source}\n"
    )


#: A Requirement whose body states the canonical Voronoi angle.
_SYNTH_SPEC = _spec_text(
    "req-N",
    "Synthetic Threshold",
    "The canonical value is θ_Voronoi ≈ 67.24° for the MVP width.",
    "T-1",
)

#: The same Requirement, but stating two values for one quantity — the case
#: design.md D2 exists for: a Requirement that tabulates several widths states
#: several values, and a single-value rule would make the comparison vacuous.
_SYNTH_SPEC_TWO_VALUES = _spec_text(
    "req-N",
    "Synthetic Threshold",
    "The canonical value is θ_Voronoi ≈ 67.24° for the narrow width and "
    "θ_Voronoi ≈ 58.47° for the wide width.",
    "T-1",
)

#: A Requirement stating the β_0 closed form.
_SYNTH_BETA_SPEC = _spec_text(
    "req-N-alt",
    "Beta Closed Form",
    "The closed form is β_0 ≈ 1.035060 for the MVP configuration.",
    "T-3",
)

_TICKET_PATH = "wayfinder/tickets/T-1.md"
_BETA_TICKET_PATH = "wayfinder/tickets/T-3.md"


def _values(text: str) -> list[tuple[str, str, str, bool]]:
    """`(token, number, unit, comparable)` for every pair extracted from `text`."""
    return [
        (value.token, str(value.number), value.unit, value.comparable)
        for value in D.extract_values(text, _PATTERNS)
    ]


# --- 1. association key extraction --------------------------------------------


def test_parse_requirements_attributes_each_anchor_to_its_own_requirement() -> None:
    """Each Requirement keeps the anchor that follows its heading.

    The load-bearing half is the SECOND assertion: an anchor that belongs to
    the following Requirement must not leak backwards into the previous one,
    because the derived binding set is keyed by that id. If the two were
    entangled, a ticket bound through one Requirement would silently be
    compared against another Requirement's value set.
    """
    text = (
        "### Requirement: First\n"
        '<a id="req-N"></a>\n\n'
        "The first body states N_e=16 for the MVP configuration.\n\n"
        "**Source:** `wayfinder/tickets/T-1.md`\n"
        "\n"
        "### Requirement: Second\n"
        '<a id="req-N-alt"></a>\n\n'
        "The second body states k=2 for the MVP configuration.\n\n"
        "**Source:** `wayfinder/tickets/T-2.md`\n"
    )
    requirements = D.parse_requirements(text, "synth")
    assert [r.title for r in requirements] == ["First", "Second"]
    assert [r.req_id for r in requirements] == ["req-N", "req-N-alt"]
    assert [r.capability for r in requirements] == ["synth", "synth"]


def test_parse_requirements_keeps_an_anchorless_requirement_reachable() -> None:
    """A Requirement without an anchor is keyed by title instead of vanishing.

    The index must not drop it: a Requirement whose id is missing still carries
    a `**Source:**` field, and a dropped Requirement would silently drop the
    lineage binding that field declares.
    """
    text = (
        "### Requirement: Anchorless\n\n"
        "The body states L=4 for the MVP configuration.\n\n"
        "**Source:** `wayfinder/tickets/T-3.md`\n"
    )
    requirements = D.parse_requirements(text, "synth")
    assert [r.req_id for r in requirements] == [""]
    index = D.requirement_by_id({"synth": text})
    assert "synth/Anchorless" in index


def test_parse_source_bindings_marks_the_first_ticket_as_primary() -> None:
    """The first reverse link of the `**Source:**` field is the primary one.

    This is the lineage half of the derived association key (design.md D1):
    the field's first ticket is the Requirement's primary reverse link, and
    every further ticket is a secondary lineage binding.
    """
    text = _spec_text(
        "req-N",
        "Synthetic Threshold",
        "The canonical value is θ_Voronoi ≈ 67.24° for the MVP width.",
        "T-1",
        "T-2",
    )
    requirement = D.parse_requirements(text, "synth")[0]
    bindings = D.parse_source_bindings(requirement)
    assert [b.ticket for b in bindings] == [
        "wayfinder/tickets/T-1.md",
        "wayfinder/tickets/T-2.md",
    ]
    assert [b.primary for b in bindings] == [True, False]
    assert all(b.kind == "lineage" for b in bindings)
    assert all(b.capability == "synth" for b in bindings)
    assert all(b.req_id == "req-N" for b in bindings)


def test_parse_annotations_extracts_the_superseded_requirement_and_its_title() -> None:
    """A `(historical, ...)` annotation names the Requirement that replaced it.

    The title is carried as well, because a supersession binding names only an
    anchor id, and the anchor id alone is ambiguous across capabilities.
    """
    ticket = (
        "- θ_Voronoi ≈ 52°\n"
        "  > (historical, θ_Voronoi≈52°; superseded by spec req-N "
        "Synthetic Threshold (#req-N))\n"
    )
    annotations = D.parse_annotations(ticket)
    assert len(annotations) == 1
    assert annotations[0].req_id == "req-N"
    assert annotations[0].title == "Synthetic Threshold"
    assert annotations[0].line == 2


def test_parse_annotations_ignores_a_historical_marker_that_names_no_requirement() -> None:
    """A `(historical, ...)` marker without a supersession clause binds nothing.

    design.md D1 binds a ticket through an annotation only when the annotation
    names a Requirement; a marker that names none is prose and must not create
    a binding pointing at nothing.
    """
    ticket = "- θ_Voronoi ≈ 52° (historical, the old 52° reading)\n"
    assert D.parse_annotations(ticket) == []


# --- 2. quantity-value extraction ---------------------------------------------


def test_extract_values_pairs_a_quantity_with_the_number_beside_it() -> None:
    """`N_e=16` is one claim, and it yields one `(N_e, 16)` pair."""
    assert _values("N_e=16") == [("N_e", "16", "", True)]


def test_extract_values_does_not_pair_a_number_separated_from_its_quantity() -> None:
    """A number that merely FOLLOWS a quantity in prose is not its value.

    The pairing window is the connector set (equality, approximation, one
    parenthesised argument list); anything else — a comma, a clause, other
    words — breaks the link, so `N_e ... , 16 ...` yields no pair at all.
    """
    text = "N_e is configured per deployment, 16 in the reference run"
    assert "16" in text
    assert _values(text) == []


def test_extract_values_ignores_a_number_that_has_no_quantity() -> None:
    """`Total 452M` names no quantity in the vocabulary, so it is not a site."""
    assert _values("Total 452M parameters") == []


def test_extract_values_pairs_the_value_after_a_parenthesised_argument_list() -> None:
    """`θ_Voronoi(16,16) ≈ 67.24°` is one claim about θ_Voronoi.

    The quantity carries its own arguments before the value; the argument
    list is part of the connector window, so the value that follows it is the
    quantity's value and not one of the arguments.
    """
    assert _values("θ_Voronoi(16,16) ≈ 67.24°") == [("θ_Voronoi", "67.24", "°", True)]


# --- 3. equivalence ------------------------------------------------------------


def test_equivalent_accepts_two_values_that_agree_at_four_significant_digits() -> None:
    """`1.035` and `1.035060` are the same number at the repository's precision.

    Four significant digits is the narrative-precision convention design.md D3
    adopts; the closed form is stated with more digits than the ticket does.
    """
    assert D.round_sig(Decimal("1.035")) == Decimal("1.035")
    assert D.round_sig(Decimal("1.035060")) == Decimal("1.035")
    assert D.equivalent(Decimal("1.035"), Decimal("1.035060")) is True


def test_equivalent_rejects_one_point_zero_against_one_point_zero_three_five() -> None:
    """`1.0` and `1.035060` are different numbers at any precision.

    This is the pair design.md D3 names: the audit's two drift families are
    separated by exactly this comparison.
    """
    assert D.round_sig(Decimal("1.0")) == Decimal("1.000")
    assert D.equivalent(Decimal("1.0"), Decimal("1.035060")) is False


def test_equivalent_boundary_is_decided_by_the_fifth_significant_digit() -> None:
    """`1.0234` and `1.0235` differ at the fifth digit, so they differ here.

    Rounding to four significant digits turns them into `1.023` and `1.024`
    (half-to-even), which is why the boundary sits exactly on the digit the
    convention keeps — a tolerance one notch wider would merge them.
    """
    assert D.round_sig(Decimal("1.0234")) == Decimal("1.023")
    assert D.round_sig(Decimal("1.0235")) == Decimal("1.024")
    assert D.equivalent(Decimal("1.0234"), Decimal("1.0235")) is False


# --- 4. non-comparable forms ---------------------------------------------------


def test_value_stated_as_a_range_is_not_comparable() -> None:
    """A range is not one value; comparing it as a bare number invents a claim."""
    assert _values("k = 1.0–2.0") == [("k", "1.0", "", False)]


def test_value_stated_with_an_inequality_is_not_comparable() -> None:
    """An inequality bounds a value, it does not state one."""
    assert _values("k = 2 ≤ 4") == [("k", "2", "", False)]


def test_inequality_between_quantity_and_value_never_forms_a_comparable_pair() -> None:
    """`β_max ≤ 32` must not become a comparable bare number.

    The inequality operator is not a connector, so the quantity and the bound
    are never paired: the value cannot reach the comparison at all, and
    therefore cannot be compared as if the text had stated `β_max = 32`.
    """
    assert [v for v in D.extract_values("β_max ≤ 32", _PATTERNS) if v.comparable] == []


def test_value_stated_as_an_enumeration_is_not_comparable() -> None:
    """`1, 2, 3` is a list of candidates, not one value."""
    assert _values("k = 1, 2, 3") == [("k", "1", "", False)]


def test_value_stated_as_a_ramp_is_not_comparable() -> None:
    """A ramp states two endpoints; the arrow is not a value separator."""
    assert _values("N_e = 4 → 16") == [("N_e", "4", "", False)]


def test_value_stated_as_a_fraction_is_not_comparable() -> None:
    """`1/128` is a ratio, not the bare number 1."""
    assert _values("k = 1/128") == [("k", "1", "", False)]


def test_incomparable_site_never_enters_the_violation_set() -> None:
    """A non-comparable site is counted, but never reported as a drift.

    The Requirement states `k = 2` and the ticket states a range: had the
    range been compared as a bare number, the gate would have invented a
    contradiction the ticket never claims.
    """
    spec = _spec_text(
        "req-N-k",
        "Sparse Top K",
        "The sparse mask keeps k = 2 experts per token.",
        "T-4",
    )
    report = D.run_check({"synth": spec}, {"wayfinder/tickets/T-4.md": "- k = 1.0–2.0\n"})
    assert report.findings == []
    assert report.violations == 0
    assert report.sites == 1
    assert report.incomparable_sites == 1
    assert report.judged == 0


# --- 5. block-scoped exemption --------------------------------------------------


def test_run_check_exempts_a_site_whose_annotation_shares_its_line() -> None:
    """Inline annotation: the site is in the annotation's block, so exempt."""
    ticket = (
        "- θ_Voronoi ≈ 52° (historical, θ_Voronoi≈52°; superseded by spec "
        "req-N Synthetic Threshold (#req-N))\n"
    )
    report = D.run_check({"synth": _SYNTH_SPEC}, {_TICKET_PATH: ticket})
    assert report.findings == []
    assert report.exempt_sites == 1
    assert report.sites == 1


def test_run_check_exempts_a_site_whose_annotation_is_on_the_next_line() -> None:
    """The quoted annotation form: the exemption follows the BLOCK, not the line.

    design.md D5 records that the corpus places the annotation on the line
    below the value it supersedes; a line-scoped exemption would report a
    correctly annotated site as a drift.
    """
    ticket = (
        "- θ_Voronoi ≈ 52°\n"
        "  > (historical, θ_Voronoi≈52°; superseded by spec req-N "
        "Synthetic Threshold (#req-N))\n"
    )
    report = D.run_check({"synth": _SYNTH_SPEC}, {_TICKET_PATH: ticket})
    assert report.findings == []
    assert report.exempt_sites == 1
    assert report.sites == 1


def test_run_check_exempts_a_site_whose_annotation_is_on_the_next_table_row() -> None:
    """The table-row form: consecutive table rows are one block."""
    ticket = (
        "| 项目 | 数值 |\n"
        "| --- | --- |\n"
        "| θ_Voronoi ≈ 52° | 陈旧值 |\n"
        "| 备注 | (historical, θ_Voronoi≈52°; superseded by spec req-N "
        "Synthetic Threshold (#req-N)) |\n"
    )
    report = D.run_check({"synth": _SYNTH_SPEC}, {_TICKET_PATH: ticket})
    assert report.findings == []
    assert report.exempt_sites == 1
    assert report.sites == 1


# --- 6. stale annotations --------------------------------------------------------


def test_run_check_reports_a_stale_annotation_naming_an_agreeing_requirement() -> None:
    """An annotation pointing at a Requirement that AGREES with its site is stale.

    The annotation says "this value was superseded by req-N-alt", but req-N-alt
    states the very same value — so the supersession is misdirected and the
    gate must say so (the governance delta's "an annotated site is exempt and
    a misdirected annotation is reported" Scenario).
    """
    ticket = (
        "- β_0 ≈ 1.035 (historical, β_0≈1.035; superseded by spec req-N-alt "
        "Beta Closed Form (#req-N-alt))\n"
    )
    report = D.run_check({"synth": _SYNTH_BETA_SPEC}, {_BETA_TICKET_PATH: ticket})
    assert [f.kind for f in report.findings] == ["stale-annotation"]
    finding = report.findings[0]
    assert finding.ticket == _BETA_TICKET_PATH
    assert finding.requirement == "req-N-alt"
    assert finding.quantity == "β_0"
    assert finding.ticket_value == "1.035"


def test_run_check_does_not_report_an_annotation_naming_a_contradicting_requirement() -> None:
    """An annotation pointing at a contradicting Requirement is NOT stale.

    Here the annotation is doing its job: the ticket says 1.0, the bound
    Requirement says 1.035060, and the annotation names that Requirement as
    the superseding one. Reporting it would be a false positive.
    """
    ticket = (
        "- β_0 ≈ 1.0 (historical, β_0≈1.0; superseded by spec req-N-alt "
        "Beta Closed Form (#req-N-alt))\n"
    )
    report = D.run_check({"synth": _SYNTH_BETA_SPEC}, {_BETA_TICKET_PATH: ticket})
    assert report.findings == []
    assert report.exempt_sites == 1
    assert report.sites == 1


# --- 7. vocabulary ---------------------------------------------------------------


_REQ_GOV_17_DECLARATION = (
    "### Requirement: Synthetic Vocabulary Declaration\n"
    '<a id="req-N-vocab"></a>\n\n'
    "When the check determines which quantity tokens are eligible for comparison\n"
    "the eligible tokens MUST be exactly `β_0`, `β_min`, `β_max`, `β^eff`, "
    "`γ_init`, `γ'`, `σ'`, `N_e`, `k`, `L`, `V`, `H`, `H_kv`, `d_k`, `d_c`, "
    "`d_model`, `d_ffn`, `θ_Voronoi`, `θ_{1/e}`, `versine`, `D_chord`, `MCI`, "
    "`CG`, `SP`, `n_i`, `p_i`, `w_i`.\n"
)

#: The 27 eligible tokens, spelled out here so the code-side fallback is
#: pinned by a literal rather than by a reference to itself.
_EXPECTED_VOCABULARY = (
    "β_0", "β_min", "β_max", "β^eff", "γ_init", "γ'", "σ'", "N_e", "k", "L",
    "V", "H", "H_kv", "d_k", "d_c", "d_model", "d_ffn", "θ_Voronoi",
    "θ_{1/e}", "versine", "D_chord", "MCI", "CG", "SP", "n_i", "p_i", "w_i",
)

_LIVE_GOVERNANCE_SPEC = _REPO_ROOT / "openspec" / "specs" / "governance" / "spec.md"
_LIVE_GOVERNANCE_TEXT = (
    _LIVE_GOVERNANCE_SPEC.read_text(encoding="utf-8")
    if _LIVE_GOVERNANCE_SPEC.exists()
    else ""
)
#: The declaration is detected by its SENTENCE rather than by the governance
#: Requirement's anchor id: that anchor does not exist in the live spec until
#: this change is archived, and a `req-<digits>` literal would then be an
#: unresolvable cross-reference for the pointer lint (C4). The sentence is what
#: `load_vocabulary` reads anyway.
_VOCAB_DECLARATION_SENTENCE = "the eligible tokens MUST be exactly"
_LIVE_DECLARES_VOCABULARY = (
    _VOCAB_DECLARATION_SENTENCE in _LIVE_GOVERNANCE_TEXT
    and D.load_vocabulary(_LIVE_GOVERNANCE_TEXT) != ()
)


def test_load_vocabulary_extracts_the_declared_tokens_from_req_gov_17_text() -> None:
    """The vocabulary is READ from the Requirement body, not hard-coded.

    design.md D4: the eligible-token list lives in the governance vocabulary
    Requirement's body and the code only executes the declaration. This test
    pins the reading half.
    """
    declared = D.load_vocabulary(_REQ_GOV_17_DECLARATION)
    assert declared == D.DEFAULT_VOCABULARY
    assert len(declared) == 27


def test_default_vocabulary_lists_the_twenty_seven_eligible_tokens() -> None:
    """The code-side fallback agrees with the declared list, token for token.

    The fallback exists so the module runs without the spec; if it drifted
    from the declaration, a run with no spec would compare a different set of
    quantities than a run with one — the same drift the gate exists to catch.
    """
    assert len(D.DEFAULT_VOCABULARY) == 27
    assert D.DEFAULT_VOCABULARY == _EXPECTED_VOCABULARY


@pytest.mark.skipif(
    not _LIVE_DECLARES_VOCABULARY,
    reason="live governance spec does not yet carry the vocabulary declaration",
)
def test_live_governance_spec_declares_the_same_vocabulary_as_the_code() -> None:
    """Once the governance vocabulary Requirement is archived, the live spec
    and the code must declare the same tokens."""
    assert D.load_vocabulary(_LIVE_GOVERNANCE_TEXT) == D.DEFAULT_VOCABULARY


# --- 8. run_check's disclosure ----------------------------------------------------


def test_run_check_reports_the_ticket_site_the_requirement_and_both_values() -> None:
    """A contradicting value is reported with everything needed to triage it.

    The governance delta's "a ticket value contradicting its bound Requirement
    is reported" Scenario names the fields: ticket file, site, bound
    Requirement, quantity, and both values.
    """
    report = D.run_check(
        {"synth": _SYNTH_SPEC}, {_TICKET_PATH: "- θ_Voronoi ≈ 52°\n"}
    )
    assert report.violations == 1
    finding = report.findings[0]
    assert finding.kind == "drift"
    assert finding.ticket == _TICKET_PATH
    assert finding.quantity == "θ_Voronoi"
    assert finding.requirement == "synth/req-N"
    assert finding.ticket_value == "52"
    assert finding.requirement_values == "67.24"


def test_run_check_accepts_a_ticket_value_that_matches_any_stated_value() -> None:
    """Comparison is by value-set membership, not by "the Requirement's one value".

    The Requirement states two widths, hence two values of θ_Voronoi. A
    ticket value matching either of them is not drift (design.md D2).
    """
    report = D.run_check(
        {"synth": _SYNTH_SPEC_TWO_VALUES},
        {_TICKET_PATH: "- θ_Voronoi ≈ 58.47°\n"},
    )
    assert report.findings == []
    assert report.judged == 1
    assert report.sites == 1


def test_run_check_discloses_the_judged_population_and_the_unbound_tickets() -> None:
    """The summary discloses what was judged, what was exempt, and what was unbound.

    design.md D8: a zero violation count must not be readable as coverage. The
    unbound ticket is listed rather than silently skipped — it is neither
    compared (no binding) nor hidden (absent from the summary).
    """
    tickets = {
        _TICKET_PATH: "- θ_Voronoi ≈ 52°\n",
        "wayfinder/tickets/WF-9.md": "- θ_Voronoi ≈ 52°\n",
    }
    report = D.run_check({"synth": _SYNTH_SPEC}, tickets)
    assert report.sites == 2
    assert report.judged == 1
    assert report.exempt_sites == 0
    # The unbound ticket's site is visible in the population but cannot be
    # judged (no bound Requirement states its quantity), so it lands in the
    # incomparable bucket instead of the judged one.
    assert report.incomparable_sites == 1
    assert report.unbound_tickets == ["wayfinder/tickets/WF-9.md"]
    assert report.violations == 1
    assert [f.ticket for f in report.findings] == [_TICKET_PATH]


def test_a_value_in_a_unit_the_requirement_never_uses_is_incomparable() -> None:
    """异单位 ⇒ 不可比，不是漂移。

    The Requirement states the angle in degrees; the ticket states the same
    number in radians. Comparing bare numbers across units would invent a
    violation, so the pair must be recorded as incomparable and the site
    must NOT enter the violation set (task 2.3).
    """
    spec = (
        "### Requirement: Fixture Angle\n"
        '<a id="req-N"></a>\n'
        "\n"
        "**Source:** `wayfinder/tickets/FIXTURE-9.md`\n"
        "\n"
        "The angle MUST be `θ_Voronoi = 67.24°`.\n"
    )
    ticket = (
        "# Fixture\n"
        "\n"
        "- The angle is `θ_Voronoi = 67.24 rad`.\n"
    )
    report = D.run_check(
        {"fixture": spec},
        {"wayfinder/tickets/FIXTURE-9.md": ticket},
        D.DEFAULT_VOCABULARY,
    )
    assert report.violations == 0
    assert [finding.kind for finding in report.findings] == []
    assert report.incomparable_sites >= 1


def test_an_annotation_whose_subject_is_in_another_unit_covers_nothing() -> None:
    """异单位的主语不构成 stale 判定依据。

    The annotation's subject value is stated in radians while the site is in
    degrees: the two are not the same claim, so the annotation must not be
    matched against the site. Without the unit check the subject would match
    numerically and the annotation would be reported as stale.
    """
    spec = (
        "### Requirement: Fixture Angle Again\n"
        '<a id="req-N"></a>\n'
        "\n"
        "**Source:** `wayfinder/tickets/FIXTURE-10.md`\n"
        "\n"
        "The angle MUST be `θ_Voronoi = 67.24°`.\n"
    )
    ticket = (
        "# Fixture\n"
        "\n"
        "- The angle is `θ_Voronoi = 67.24°`.\n"
        "  *(historical, θ_Voronoi = 67.24 rad; superseded by spec "
        "req-N (#req-N))*\n"
    )
    report = D.run_check(
        {"fixture": spec},
        {"wayfinder/tickets/FIXTURE-10.md": ticket},
        D.DEFAULT_VOCABULARY,
    )
    assert [finding.kind for finding in report.findings] == []
