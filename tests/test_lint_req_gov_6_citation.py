"""Tests for `scripts/lint_req_gov_6_citation`: clause 1a title binding (C5), clause 3a ambiguity (C6).

Governance `req-gov-6` "Cross-Reference Anchor Contract".

The two predicates are exercised directly, against a hand-built id inventory and
heading table. They are NOT exercised through `check()` on temporary spec files,
because `capability_of_spec` resolves a path relative to the repository root by
design -- C4 must not scan arbitrary paths, so a fixture outside this repo is not
a peer spec and every check over it passes vacuously. `check()` itself is
covered end-to-end by `test_live_peer_specs_have_zero_unbound_references`, which
runs against the real tree.

The near-misses are the load-bearing half. A citation lint tuned until the live
tree goes green proves nothing unless it is also shown to reject the bindings that
merely LOOK like bindings. Three of these rules were widened or narrowed only after
a binding of the rejected shape was demonstrated to produce a false green:

  * a substring starting mid-word (`-Driven `) accepted `Req 14`
  * a single common noun (`Resurrection`) certified a four-word heading
  * a capability qualifier that fired only when the id was ABSENT from the
    owning capability -- the inverse of clause 3a

The file name starts with `tests/test_lint_`, a prefix in
`pointer_scan.SELF_EXCLUDE`, so the deliberately unbound strings below are not
scanned by the real gate.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
_LINT_PATH = _REPO_ROOT / "scripts" / "lint_req_gov_6_citation.py"

# The script under test does `from lint_no_line_pointers import ...`, so
# `scripts/` must be importable while it executes. Put it on the path, execute,
# remove it again: leaving it there would let later collections import a lint
# module as first-party code.
_sys_path_added = str(_REPO_ROOT / "scripts")
sys.path.insert(0, _sys_path_added)
try:
    _spec = importlib.util.spec_from_file_location(
        "_lint_req_gov_6_citation_under_test", _LINT_PATH
    )
    assert _spec is not None and _spec.loader is not None
    L = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(L)
    del _spec
finally:
    sys.path.remove(_sys_path_added)


# req-7 is deliberately owned by BOTH capabilities: it is the shared id the live
# tree actually has (wayfinder and decompmoe-skeleton both mint req-1..req-23).
INVENTORY: dict[str, set[str]] = {
    "wayfinder": {"req-7", "req-8", "req-14", "req-20", "req-32"},
    "decompmoe-skeleton": {"req-7", "req-9"},
}

HEADINGS: dict[str, dict[str, str]] = {
    "wayfinder": {
        "req-7": "Isotropic Squared-Chord Distance And Bounded Beta",
        "req-8": "Top-K Sparse Mask With Local Softmax Gating",
        "req-14": "Five-Phase Time-Driven Schedule",
        "req-20": "Eight Geometric Quantification Metrics",
        "req-32": "Dead Expert Splitting Resurrection Perturbation Per-Expert Contract",
    },
    "decompmoe-skeleton": {
        "req-7": "Spherical Re-Projection And Zero-Vector Invariant",
        "req-9": "Standard SwiGLU Expert With No Shared Branch",
    },
}


def form(line: str, own: str = "wayfinder", rid: str = "req-7") -> str | None:
    """`binding_form` for the first `Req N` occurrence on `line`."""
    pos = line.index("Req ")
    return L.binding_form(rid, line, pos, own, INVENTORY, HEADINGS)


# ---------------------------------------------------------------------------
# C5 -- binding forms that must be ACCEPTED
# ---------------------------------------------------------------------------

def test_c5_title_fragment_binds_a_reference() -> None:
    assert form("The bound in Req 7 Isotropic Squared-Chord Distance And Bounded Beta holds.") == "fragment"


def test_c5_anchor_token_binds_a_reference() -> None:
    assert form("The bound in Req 7 is stated at #req-7 verbatim.") == "anchor"


def test_c5_capability_qualifier_binds_an_ambiguous_id() -> None:
    """req-7 is owned by both capabilities; `wayfinder` before the ref disambiguates."""
    assert form("See `wayfinder` Req 7 for the canonical statement.") == "qualifier"


def test_c5_own_capability_resolves_a_non_ambiguous_id() -> None:
    """req-8 lives only in wayfinder, so no qualifier is needed to reach it."""
    assert form("The mask is defined by Req 8 Top-K Sparse Mask With Local Softmax Gating.", rid="req-8") == "fragment"


# ---------------------------------------------------------------------------
# C5 -- bindings that must be REJECTED (the kill-check)
# ---------------------------------------------------------------------------

def test_c5_unbound_reference_fails() -> None:
    """Kill-check: a bare `Req 7` with no binding of any form."""
    assert form("The bound in Req 7 holds.") is None


def test_c5_qualifier_after_the_reference_does_not_bind() -> None:
    """A capability word AFTER the reference qualifies nothing.

    This is ambiguity cause A4. If a trailing `wayfinder` bound every reference on
    the line, the qualifier form would bind by proximity and clause 1a's "before
    the reference" would be decorative.
    """
    assert form("See Req 7, which wayfinder also defines.") is None


def test_c5_mid_word_fragment_does_not_bind() -> None:
    """`-Driven ` starts inside the heading word `Driven`, so it is not a fragment.

    The live corpus contains this exact shape: those nine characters of
    `Five-Phase Time-Driven Schedule` occur inside `` `beta^param`-driven
    traversal `` on a line citing `Req 14`. Accepting it reported an unbound
    reference as bound.
    """
    assert form("The bound in Req 14 holds under `beta^param`-driven traversal.", rid="req-14") is None


def test_c5_single_word_fragment_does_not_bind() -> None:
    """One common noun is not a binding form, however long it is.

    `Resurrection` is twelve characters. Letting it alone certify a four-word
    heading let a sentence that merely named the mechanism bind a Requirement it
    never cited. The line below carries that word and nothing else of the
    heading; the companion test shows that a genuine two-word run of the same
    heading on the same line still binds, so the rule is the word count and not
    a refusal to bind this Requirement.
    """
    assert form("The Resurrection pathway (Req 32) perturbs a clone.", rid="req-32") is None
    assert form(
        "The Dead Expert Splitting Resurrection pathway (Req 32) perturbs a clone.",
        rid="req-32",
    ) == "fragment"


def test_c5_two_word_run_shorter_than_eight_chars_does_not_bind() -> None:
    head = {cap: dict(h) for cap, h in HEADINGS.items()}
    head["wayfinder"]["req-7"] = "CG Type Guard"
    pos = "See Req 7 now.".index("Req ")
    assert L.binding_form("req-7", "See Req 7 now.", pos, "wayfinder", INVENTORY, head) is None


def test_c5_fragment_of_another_heading_does_not_bind() -> None:
    """The fragment must be a run of the TARGET's heading, not of any heading."""
    assert form("The bound in Req 8 is stated in Isotropic Squared-Chord Distance And Bounded Beta.", rid="req-8") is None


def test_c5_placeholder_id_is_c4_domain_not_c5() -> None:
    """`req-N` names no Requirement, so C5 must skip it rather than fail on it.

    `governance` req-gov-6 uses `req-N` and `req-N-slug` as its own permitted
    notation; a lint that reported them would make the contract violate itself.
    """
    pos = "A bare req-N placeholder names none.".index("req-N")
    assert L.binding_form("req-7", "A bare req-N placeholder names none.", pos,
                          "wayfinder", INVENTORY, HEADINGS) is None


# ---------------------------------------------------------------------------
# C6 -- ambiguity is reported, never failed, and is independent of C5
# ---------------------------------------------------------------------------

def test_c6_counts_an_unqualified_ambiguous_id() -> None:
    assert L.ambiguity_cause("req-7", "See Req 7 for the definition.", 4,
                             "decompmoe-skeleton", INVENTORY) is not None


def test_c6_silent_when_a_qualifier_precedes_the_reference() -> None:
    assert L.ambiguity_cause("req-7", "See `wayfinder` Req 7 for it.", 15,
                             "decompmoe-skeleton", INVENTORY) is None


def test_c6_silent_for_an_id_owned_by_one_capability() -> None:
    assert L.ambiguity_cause("req-8", "See Req 8 for it.", 4,
                             "decompmoe-skeleton", INVENTORY) is None


def test_c6_reports_a_reference_that_is_bound_but_unqualified() -> None:
    """Binding and qualifying are different obligations, and both are judged.

    The reference is bound by an anchor token, so C5 is satisfied. It still names
    an id owned by two capabilities and says nothing about which, so clause 3a
    has something to report. Counting C6 only among unbound sites would report a
    clean tree exactly when migration bound everything.
    """
    line = "See #req-7 for the definition."
    assert L.ambiguity_cause("req-7", line, 4, "decompmoe-skeleton", INVENTORY) is not None


def test_c6_classifies_a_trailing_capability_name_as_a4() -> None:
    cause = L.ambiguity_cause("req-7", "See Req 7, which wayfinder also defines.", 4,
                              "decompmoe-skeleton", INVENTORY)
    assert cause == "A4"


# ---------------------------------------------------------------------------
# The fragment builder itself
# ---------------------------------------------------------------------------

def test_word_aligned_fragments_require_two_whole_words() -> None:
    frags = L.word_aligned_fragments("Five-Phase Time-Driven Schedule")
    assert "Five-Phase Time" in frags
    assert "Time-Driven Schedule" in frags
    # Neither a single word nor a slice that begins mid-word.
    assert "Schedule" not in frags
    assert not any(f.startswith("-Driven") for f in frags)


def test_word_aligned_fragments_preserve_heading_punctuation() -> None:
    """A fragment is a slice of the heading, so `Five-Phase Time` keeps its hyphen.

    Re-joining tokenised words would yield `Five Phase`, a string no prose writes
    when it writes the heading verbatim -- which would leave every hyphenated
    heading unbindable by its own title, a gate that passes on nothing.
    """
    frags = L.word_aligned_fragments("Five-Phase Time-Driven Schedule")
    assert "Five Phase" not in frags


def test_word_aligned_fragments_respect_the_char_floor() -> None:
    """A two-word run shorter than 8 characters is not a binding form.

    `CG Type` is seven characters and cannot bind; the longer runs of the same
    heading still can. The floor is per fragment, not per heading.
    """
    frags = L.word_aligned_fragments("CG Type Guard")
    assert "CG Type" not in frags
    assert "Type Guard" in frags


# ---------------------------------------------------------------------------
# The live tree, end to end
# ---------------------------------------------------------------------------

def test_live_peer_specs_have_zero_unbound_references() -> None:
    """Kill-check on the repository itself: C5 must be zero after migration."""
    # `capability_of_spec` and `discover_paths` are already in L's namespace --
    # it imports both from `lint_no_line_pointers` -- so reaching through L keeps
    # one notion of "what is a peer spec" rather than adding a second import.
    specs = [p for p in L.discover_paths()[0] if L.capability_of_spec(p)]
    assert specs, "no peer spec discovered; the assertions below would pass vacuously"

    violations, s = L.check(specs)
    assert violations == [], [v[3] for v in violations]
    assert s["unbound"] == 0
    # The denominator travels with the result: a zero that cannot say what it
    # measured is not evidence.
    assert s["judged"] > 0
    assert s["bound"] + s["unbound"] + s["skipped"] == s["judged"]
