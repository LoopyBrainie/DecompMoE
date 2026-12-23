"""Tests for the spec text this change corrects: `tests/test_spec_citation_integrity.py`.

Each test asserts something a prose claim carries no executable guard for, so
nothing in the suite would otherwise catch the claim being reinstated.

THE EFFECTIVE TEXT. A pending change's delta supersedes the live spec for the
Requirements it modifies: until the delta is synced, the live spec still holds
the superseded wording. So the text under test is resolved as "the delta if the
change is still open, the live spec otherwise" -- which resolves either way,
before and after the archive. The same shape is used by
`tests/test_sphere_docstring_numeric_recompute.py::_effective_req6_text`.

THE NUMBERS. The provenance figures in `governance` req-gov-1 obligation 3 are
RECOMPUTED here at mpmath `dps=120`, not copied from the evidence script: a
guard that reads the same constant it is checking cannot notice the constant
being wrong. The comparison is by STRING, so a figure that was typed by hand
and a figure that was measured must be the same characters.
"""
from __future__ import annotations

import re
import subprocess
from functools import lru_cache
from pathlib import Path

import mpmath as mp

_REPO_ROOT = Path(__file__).resolve().parent.parent
_LIVE_ROOT = _REPO_ROOT / "openspec" / "specs"
_BETA_PY = _REPO_ROOT / "src" / "decompmoe" / "beta.py"

#: A block-level anchor element on a line of its own.
_ANCHOR = re.compile(r'^<a id="[^"]+"></a>$')

SKELETON_REQ10 = "### Requirement: Standard SwiGLU Expert With No Shared Branch"
WAYFINDER_REQ11 = "### Requirement: 4070 MVP Hyperparameter Set"
SKELETON_REQ6 = (
    "### Requirement: Voronoi Self-Consistency Threshold"
)
SKELETON_REQ20 = (
    "### Requirement: Beta Parameterization Operational Domain — D1 Module-Level Constants"
)
WAYFINDER_REQ5 = (
    "### Requirement: Spherical Normalized C Extraction"
)
WAYFINDER_REQ7 = (
    "### Requirement: Isotropic Squared-Chord Distance And Bounded Beta"
)
WAYFINDER_REQ24 = (
    "### Requirement: Beta Parameterization Space vs Operational Domain"
)
GOVERNANCE_REQ1 = (
    "### Requirement: Test Guard Precision for Closed-Form Numerical Claims"
)
GOVERNANCE_REQ13 = (
    "### Requirement: Default Relative Term In A Numerical Comparison "
    "Must Be Declared And Derived"
)
GOVERNANCE_REQ18 = (
    "### Requirement: Absolute Tolerance In A Numerical Comparison "
    "Must Be Derived And Declared"
)


def _cut(text: str, heading: str) -> str:
    """Cut one Requirement block out of a spec or a delta.

    The block runs to the EARLIER of the next Requirement heading and the next
    block-level anchor, so the following Requirement's anchor can never be
    dragged in.
    """
    lines = text.split("\n")
    if heading not in lines:
        raise AssertionError(f"the heading is not in the text: {heading}")
    start = lines.index(heading)
    end = len(lines)
    for i in range(start + 1, len(lines)):
        if (
            lines[i].startswith("### Requirement: ")
            or lines[i].startswith("## ")
            or _ANCHOR.match(lines[i].strip())
        ):
            end = i
            break
    return "\n".join(lines[start:end]).rstrip() + "\n"


def _effective_requirement(capability: str, heading: str) -> str:
    """The Requirement text in force: a pending delta supersedes the live spec."""
    delta = _delta_for(capability, heading)
    if delta is not None:
        return _cut(delta.read_text(encoding="utf-8"), heading)
    live = _LIVE_ROOT / capability / "spec.md"
    return _cut(live.read_text(encoding="utf-8"), heading)


def _delta_paths(capability: str) -> list[Path]:
    """Every delta that mentions this capability, newest first.

    The candidates are ordered CHRONOLOGICALLY, not by open/archived state:
    a Requirement is governed by the NEWEST delta that carries it. Ordering
    by state would let a STALE pending change shadow the live text: an open
    change from an earlier session whose delta was superseded by later
    changes must not win over the text that actually ships. A genuinely
    pending change still wins, because it is the newest one that touches
    the Requirement.
    """
    changes = _REPO_ROOT / "openspec" / "changes"
    roots = [
        path for path in changes.iterdir()
        if path.is_dir() and path.name != "archive"
    ] + [
        path for path in (changes / "archive").iterdir() if path.is_dir()
    ]
    candidates = [
        root / "specs" / capability / "spec.md"
        for root in sorted(roots, key=lambda path: path.name, reverse=True)
    ]
    present = [path for path in candidates if path.exists()]
    return sorted(present, key=_chronology, reverse=True)


@lru_cache(maxsize=None)
def _last_commit_ts(relative_path: str) -> int:
    """Unix time of the last commit touching a file; a huge value if untracked.

    An untracked file (a change archived but not yet committed) is the newest
    edit by definition, so it outranks every committed one.
    """
    out = subprocess.run(
        ["git", "log", "-1", "--format=%ct", "--", relative_path],
        cwd=_REPO_ROOT, capture_output=True, text=True, check=False,
    )
    text = out.stdout.strip()
    return int(text) if text.isdigit() else 1 << 62


def _chronology(path: Path) -> tuple[int, str]:
    """Sort key: last-commit time first, name as the tie-breaker.

    The name is a CREATION-date prefix, not a chronology: a change created on
    2026-10-19 and archived on 2026-12-24 keeps the 10-19 name, so name order
    would let an older archived delta shadow the text that actually ships
    (the `2026-10-29-...` delta outranking the freshly archived
    `2026-10-19-fix-ne2-plateau-attribution`). Commit time is the chronology.
    """
    return (_last_commit_ts(str(path.relative_to(_REPO_ROOT))), path.name)


def _delta_for(capability: str, heading: str) -> Path | None:
    """The newest delta that carries this Requirement, if any."""
    for path in _delta_paths(capability):
        if heading in path.read_text(encoding="utf-8").split("\n"):
            return path
    return None


def _heading_table(capability: str) -> dict[str, str]:
    """{anchor id: heading text} for one capability's live spec.

    The anchor is the line above the heading; the heading text is what a
    title fragment is compared against.
    """
    lines = (_LIVE_ROOT / capability / "spec.md").read_text(
        encoding="utf-8"
    ).split("\n")
    table: dict[str, str] = {}
    for index, line in enumerate(lines):
        if not line.startswith("### Requirement: ") or index == 0:
            continue
        # The anchor sits ABOVE the heading, with a blank line between them.
        for back in range(index - 1, -1, -1):
            if not lines[back].strip():
                continue
            match = re.match(r'^<a id="([^"]+)"></a>$', lines[back].strip())
            if match:
                table[match.group(1)] = line[len("### Requirement: ") :]
            break
    return table


def test_delta_and_live_spec_carry_the_same_text() -> None:
    """Every Requirement this change modifies must be identical in both.

    While the change is open, the guards read DIFFERENT surfaces: the lint
    reads the LIVE spec, and this file reads the DELTA. If the two disagree,
    the text that SHIPS -- the live spec -- can be wrong while every guard is
    green: the prose claims would be checked against text nobody ships.

    The delta is looked up in the open change directory and in the archive,
    so the assertion survives the archive, where it becomes the check that
    the sync applied the delta exactly.
    """
    checked = 0
    tracked = (
        ("decompmoe-skeleton", SKELETON_REQ10),
        ("decompmoe-skeleton", SKELETON_REQ6),
        ("decompmoe-skeleton", SKELETON_REQ20),
        ("wayfinder", WAYFINDER_REQ11),
        ("wayfinder", WAYFINDER_REQ7),
        ("wayfinder", WAYFINDER_REQ5),
        ("wayfinder", WAYFINDER_REQ24),
        ("governance", GOVERNANCE_REQ1),
        ("governance", GOVERNANCE_REQ13),
        ("governance", GOVERNANCE_REQ18),
        ("governance", "### Requirement: Cross-Reference Anchor Contract"),
    )
    for capability, heading in tracked:
        delta = _delta_for(capability, heading)
        if delta is None:
            continue
        live = _cut(
            (_LIVE_ROOT / capability / "spec.md").read_text(encoding="utf-8"),
            heading,
        )
        from_delta = _cut(delta.read_text(encoding="utf-8"), heading)
        assert from_delta == live, (
            f"{capability}: the delta and the live spec disagree about "
            f"{heading!r} — the live text is what ships, and the delta is "
            "what the guards read while the change is open"
        )
        checked += 1
    assert checked == len(tracked), (
        f"only {checked} of the {len(tracked)} tracked Requirements were "
        "compared — the delta lookup found nothing to compare"
    )


# --- the cross-capability reference (skeleton req-10) -----------------------


def test_req10_cross_capability_reference_carries_the_target_titles() -> None:
    """The reference must name what it points at, not a neighbour's title.

    The superseded parenthesis named `Req 21` with req-11's title, so the
    citation read as correct while pointing at the wrong Requirement.
    """
    text = _effective_requirement("decompmoe-skeleton", SKELETON_REQ10)
    assert "Matches master `wayfinder` Req 9 / Req 21" not in text
    assert (
        "`wayfinder` Req 9 Standard SwiGLU FFN Expert" in text
    ), "req-9 must carry its own title"
    assert (
        "`wayfinder` Req 21 No Shared Expert (Pure Geometric Routing)" in text
    ), "req-21 must carry its own title, not req-11's"


def test_req10_the_superseded_parenthesis_is_gone() -> None:
    """The old wording must be absent, not merely supplemented."""
    text = _effective_requirement("decompmoe-skeleton", SKELETON_REQ10)
    assert "Frozen MVP Hyperparameter Set — D1 Geometric-Only Fields" not in text
    assert "it is not a verbatim copy" in text


def test_req10_every_reference_has_an_adjacent_qualifier() -> None:
    """The qualifier must REACH the reference, not merely appear on the line.

    The superseded line put one `wayfinder` in front of two references, and
    the intervening `Req 9` ended its reach: `Req 21` then resolved against
    the enclosing capability, a capability the line never named.
    """
    text = _effective_requirement("decompmoe-skeleton", SKELETON_REQ10)
    references = list(re.finditer(r"\bReq (\d+)\b", text))
    assert references, "the Requirement cites no Requirement at all"
    for match in references:
        before = text[: match.start()].rstrip()
        assert before.endswith("`wayfinder`"), (
            f"the reference 'Req {match.group(1)}' is not preceded by an "
            f"adjacent capability qualifier; the text before it ends with "
            f"{before[-40:]!r}"
        )


def _words(text: str) -> list[str]:
    """The text's words, punctuation discarded."""
    return re.findall(r"[^\W_]+", text, re.UNICODE)


def _contains_word_run(fragment: str, title: str) -> bool:
    """True when the fragment carries clause 1a's title fragment.

    Clause 1a: a word-aligned contiguous run of at least TWO words of the
    target Requirement's heading text, spanning at least 8 characters. The
    run need not be the whole heading -- "No Shared Expert" is a fragment of
    "No Shared Expert (Pure Geometric Routing)" -- and trailing prose after
    the run ("… FFN Expert and") does not break it, which is why the
    comparison is on words rather than on substrings.
    """
    title_words = _words(title)
    fragment_words = _words(fragment)
    if len(title_words) < 2:
        return False
    for start in range(len(fragment_words)):
        for length in range(2, len(title_words) + 1):
            run = fragment_words[start : start + length]
            if len(run) != length:
                break
            span = " ".join(run)
            if len(span) < 8:
                continue
            for title_start in range(len(title_words) - length + 1):
                if title_words[title_start : title_start + length] == run:
                    return True
    return False


def test_req10_title_fragments_belong_to_the_requirement_they_name() -> None:
    """A title fragment must belong to the Requirement the reference names.

    The superseded parenthesis gave `Req 21` req-11's title, so the citation
    read as correct while pointing at the wrong Requirement. Pinning the
    current strings would detect that one typo; pinning the RULE detects any
    mis-titling, which is the defect class.
    """
    text = _effective_requirement("decompmoe-skeleton", SKELETON_REQ10)
    fragments = list(
        re.finditer(r"`(\w[\w-]*)` Req (\d+) ([^`(]+)", text)
    )
    assert fragments, "the Requirement cites no cross-capability Requirement"
    for match in fragments:
        capability = match.group(1)
        rid = f"req-{match.group(2)}"
        fragment = match.group(3).strip()
        title = _heading_table(capability).get(rid)
        assert title is not None, (
            f"{capability} has no {rid}, so the reference cannot be titled"
        )
        assert _contains_word_run(fragment, title), (
            f"the fragment {fragment!r} following {rid} does not contain "
            f"{rid}'s heading words ({title!r})"
        )


# --- the quoted source literal (skeleton req-20) ----------------------------


def test_req20_quoted_source_literal_is_the_current_source_text() -> None:
    """The quotation must be the file's CURRENT text, re-read at test time.

    The superseded quotation (`0.5 * 31.0`) kept the right VALUE after the
    source was rewritten, so nothing that reads the value could notice: only
    a comparison against the file itself can.
    """
    text = _effective_requirement("decompmoe-skeleton", SKELETON_REQ20)
    match = re.search(
        r"`(MAX_GRAD_PER_GAMMA_PHASE4: Final\[float\] = [^`]+)`", text
    )
    assert match is not None, "req-20 quotes no `Final` assignment"
    source = _BETA_PY.read_text(encoding="utf-8")
    assert match.group(1) in source, (
        f"the quoted literal {match.group(1)!r} does not occur in "
        f"{_BETA_PY.name} — the quote is stale"
    )


def test_req20_the_superseded_literal_is_gone() -> None:
    text = _effective_requirement("decompmoe-skeleton", SKELETON_REQ20)
    assert "MAX_GRAD_PER_GAMMA_PHASE4: Final[float] = 0.5 * 31.0" not in text


# --- the numbered assumption (wayfinder req-11) -----------------------------


def test_req11_the_fourth_assumption_is_numbered() -> None:
    """Three numbered assumptions and an unnumbered fourth is a defect.

    A reader counting the list sees three; the fourth assumption is then
    invisible as an assumption.
    """
    text = _effective_requirement("wayfinder", WAYFINDER_REQ11)
    start = text.index("**Parameter-count accounting")
    end = text.index("**Closed-form parameter totals**")
    assumptions = text[start:end]
    numbers = [int(m.group(1)) for m in re.finditer(r"^(\d)\. \*\*", assumptions, re.M)]
    assert numbers == [1, 2, 3, 4], (
        f"the assumptions are numbered {numbers}, not 1..4"
    )
    assert (
        "4. **No LayerNorm / `β_i` / `c_i` gains, and `W^O` NOT excluded**"
        in assumptions
    )


def test_req11_the_fourth_assumption_states_the_wo_inclusion() -> None:
    """The fourth assumption must say that `W^O` is NOT excluded."""
    text = _effective_requirement("wayfinder", WAYFINDER_REQ11)
    assert "**`W^O` is NOT excluded**" in text


# --- the governance obligation (governance req-gov-1) -----------------------


def test_req_gov_1_has_no_non_permitted_reference_form() -> None:
    """`Requirement N` is not one of clause 1's permitted forms.

    It binds nothing, so C5 never judges it; C4 never resolves it; and the
    prose still reads as a citation.
    """
    text = _effective_requirement("governance", GOVERNANCE_REQ1)
    assert not re.search(r"\bRequirement\s+\d+\b", text), (
        "req-gov-1 still uses a non-permitted whole-Requirement form"
    )


def test_req_gov_1_cites_the_wayfinder_requirement_by_title() -> None:
    """The replacement must be a permitted form, with the title."""
    text = _effective_requirement("governance", GOVERNANCE_REQ1)
    assert "`wayfinder` Req 11 4070 MVP Hyperparameter Set" in text


def test_req_gov_1_does_not_claim_the_offsets_reproduce_exactly() -> None:
    """The attribution is right; the word "exactly" is not.

    Multiplying the literal's distance from the true root by `G'(θ₀)`
    reproduces the quoted residuals to ~1e-14 relative, not exactly: the
    first-order map drops the higher-order term.
    """
    text = _effective_requirement("governance", GOVERNANCE_REQ1)
    assert "maps those offsets to exactly the two quoted residuals" not in text
    assert "the word “exactly” does not" in text


def test_req_gov_1_states_the_actual_stopping_criterion() -> None:
    """The implementation stops on an ABSOLUTE θ bracket, not on a residual.

    `sphere.py::_cap_radius` breaks on `hi − lo < 1e-13` in θ; describing that
    as a residual criterion admits a bound three orders of magnitude wider
    than the one the code actually has.
    """
    text = _effective_requirement("governance", GOVERNANCE_REQ1)
    assert "stops on an ABSOLUTE `θ` bracket (`hi − lo < 1e-13`)" in text
    assert "that form is NOT the code's" in text
    assert (
        "The bisection stopping criterion `|G − 1/N_e| < 1e-13` is NOT the "
        "source" not in text
    )


# --- the provenance numbers, recomputed -------------------------------------

_A = mp.mpf(7.5)  # (d_c - 1) / 2 at d_c = 16
_BRACKET_TOL = mp.mpf("1e-13")

#: The claims the obligation quotes, with the figures it derives from them.
CLAIMS = (
    {
        "N_e": 16,
        "literal": "1.1735474259197175",
        "root": "1.173547425919717470035061837345",
        "residual": "1.4635872379108090131680874e-17",
        "gp": "0.4884332582187279",
        "rounded_offset": "+2.99649e-17",
        "direct_rel": "2.5e-28",
        "linear_rel": "1.32e-14",
        "rounded_rel": "1.27e-6",
        "bracket_bound": "4.88e-14",
    },
    {
        "N_e": 64,
        "literal": "1.0205068247837132",
        "root": "1.020506824783713211959619991906",
        "residual": "1.9420345120803994000206689e-18",
        "gp": "0.16238262698937345",
        "rounded_offset": "−1.19596e-17",
        "direct_rel": "8.3e-27",
        "linear_rel": "3.80e-14",
        "rounded_rel": "1.67e-6",
        "bracket_bound": "1.62e-14",
    },
)


def _cap_area(theta):
    """`G(θ) = ½ · I_{sin²θ}(7.5, ½)` — the 4-argument regularized form.

    The 3-argument form returns the COMPLEMENT `1 − I_x` and MUST NOT be used.
    """
    x = mp.sin(theta) ** 2
    return mp.mpf(1) / 2 * mp.betainc(_A, mp.mpf(1) / 2, 0, x, regularized=True)


def _sci(value, digits: int) -> str:
    """Scientific form with `digits` significant digits, as the spec writes it.

    Python's `%e` writes a two-digit exponent (`1.27e-06`); the spec writes the
    exponent without its leading zero (`1.27e-6`).
    """
    text = f"{float(value):.{digits - 1}e}"
    mantissa, _, exponent = text.partition("e")
    negative = exponent.startswith("-")
    digits_part = exponent.lstrip("+-").lstrip("0") or "0"
    return f"{mantissa}e{'-' if negative else ''}{digits_part}"


def _parse_signed(text: str):
    """Parse a number the spec wrote with a Unicode minus sign (U+2212)."""
    return mp.mpf(text.replace("\u2212", "-"))


def test_residual_provenance_figures_are_reproduced_on_the_spot() -> None:
    """Every derived figure the obligation quotes must be recomputed here.

    The figures are compared as STRINGS: a figure that was typed by hand and
    a figure that was measured must be the same characters, not merely the
    same value.
    """
    mp.mp.dps = 120
    text = _effective_requirement("governance", GOVERNANCE_REQ1)
    for claim in CLAIMS:
        n = claim["N_e"]
        literal = mp.mpf(claim["literal"])
        root = mp.mpf(claim["root"])
        residual = mp.mpf(claim["residual"])
        rounded = _parse_signed(claim["rounded_offset"])  # ty: ignore[invalid-argument-type]

        direct = abs(_cap_area(literal) - mp.mpf(1) / n)
        direct_rel = abs(direct - residual) / residual

        gp = mp.diff(_cap_area, root)
        linearised = abs((literal - root) * gp)
        linear_rel = abs(linearised - residual) / residual

        rounded_rel = abs(abs(rounded * gp) - residual) / residual
        bracket_bound = gp * _BRACKET_TOL

        assert _sci(direct_rel, 2) == claim["direct_rel"], (
            f"N_e={n}: the direct reproduction gap is {_sci(direct_rel, 2)}, "
            f"not {claim['direct_rel']}"
        )
        assert _sci(linear_rel, 3) == claim["linear_rel"], (
            f"N_e={n}: the full-precision linearisation gap is "
            f"{_sci(linear_rel, 3)}, not {claim['linear_rel']}"
        )
        assert _sci(rounded_rel, 3) == claim["rounded_rel"], (
            f"N_e={n}: the rounded-offset gap is {_sci(rounded_rel, 3)}, not "
            f"{claim['rounded_rel']}"
        )
        assert _sci(bracket_bound, 3) == claim["bracket_bound"], (
            f"N_e={n}: the bracket-implied residual bound is "
            f"{_sci(bracket_bound, 3)}, not {claim['bracket_bound']}"
        )

        # And the obligation must quote exactly those figures.
        for figure in (
            claim["direct_rel"],
            claim["linear_rel"],
            claim["rounded_rel"],
            claim["bracket_bound"],
        ):
            assert figure in text, (
                f"N_e={n}: the obligation does not quote {figure}"
            )

        # The figures the DERIVED ones are computed FROM must be quoted too:
        # a derived figure that is right but whose inputs were retyped is a
        # different claim, and nothing else would notice.
        for figure in (
            claim["literal"],
            claim["root"],
            claim["residual"],
            claim["gp"],
            claim["rounded_offset"],
        ):
            assert figure in text, (  # ty: ignore[unsupported-operator]
                f"N_e={n}: the obligation does not quote {figure}"
            )


def test_residual_provenance_figures_are_not_inverted() -> None:
    """The full-precision offset must reproduce better than the rounded one.

    This is the measurement that decided the wording: the rounded offsets
    reproduce the quoted residuals to ~1e-6 and the full-precision ones to
    ~1e-14. If the two were the same, the "exactly" claim would have been
    about rounding rather than about the first-order map.
    """
    mp.mp.dps = 120
    for claim in CLAIMS:
        n = claim["N_e"]
        literal = mp.mpf(claim["literal"])
        root = mp.mpf(claim["root"])
        residual = mp.mpf(claim["residual"])
        rounded = _parse_signed(claim["rounded_offset"])  # ty: ignore[invalid-argument-type]
        gp = mp.diff(_cap_area, root)

        linear_rel = abs(abs((literal - root) * gp) - residual) / residual
        rounded_rel = abs(abs(rounded * gp) - residual) / residual
        assert linear_rel < rounded_rel, (
            f"N_e={n}: the full-precision offset must reproduce the residual "
            f"better than the rounded one ({_sci(linear_rel, 3)} vs "
            f"{_sci(rounded_rel, 3)})"
        )


#: A bare line-number token: `L` + 2+ digits that is not part of a path or a
#: symbol and not one of the technical label forms `governance` defines.
#: `scripts/pointer_scan.py::scan_line` reports a bare `L` token only when it
#: sits next to a capability word, so a dangling `per L` pointer passes
#: `lint_no_line_pointers` (exit 0) and drifts again at the next edit —
#: exactly what happened to the two pointers in wayfinder req-7.
_BARE_LINE_TOKEN = re.compile(r"(?<![0-9A-Za-z_./-])L\d{2,}(?![\w-])")


def _pointer_scan():
    """The shared pointer detector, loaded the way `tests/test_pointer_scan.py`
    loads it (a module built by `module_from_spec` must be registered in
    `sys.modules` before `exec_module`)."""
    import importlib.util
    import sys

    if "pointer_scan" in sys.modules:
        return sys.modules["pointer_scan"]
    path = _REPO_ROOT / "scripts" / "pointer_scan.py"
    spec = importlib.util.spec_from_file_location("pointer_scan", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["pointer_scan"] = module
    spec.loader.exec_module(module)
    return module


def test_no_bare_line_pointer_in_wayfinder_req7() -> None:
    """wayfinder req-7: a cross-reference is identified by its Requirement
    anchor, never by a raw line number (`governance` req-gov-6 clause 5).

    CROSS-REFERENCE CONTRACT guard, not a numeric closed-form guard: the
    numeric guards for req-7 live in `tests/test_beta.py` and
    `tests/test_distance.py`.

    Reads the EFFECTIVE requirement text (a pending delta supersedes the live
    spec) and exempts a locator only through the shared detector's per-site
    `pointer_scan._exempt` — never through a whole-line marker skip.
    """
    # Positive and negative controls: the regex must fire on the pre-fix
    # token and must not fire on the technical labels or on 2-digit forms it
    # is expected to catch.
    # The tokens are assembled from parts so this guard does not itself
    # trip `lint_no_line_pointers` (the detector scans `tests/`).
    line_prefix = "L"
    bad = "narrative `≈ 1.035` per " + line_prefix + "130); the assertion"
    assert [m.group(0) for m in _BARE_LINE_TOKEN.finditer(bad)] == [
        line_prefix + "130"
    ]
    labels = "`L2-normalization`, `L2_norm(c_i)`, `L4-postmean`"
    assert _BARE_LINE_TOKEN.findall(labels) == []
    assert _BARE_LINE_TOKEN.findall("per " + line_prefix + "24") == [
        line_prefix + "24"
    ]

    ps = _pointer_scan()
    text = _effective_requirement("wayfinder", WAYFINDER_REQ7)
    offenders: list[tuple[int, str]] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        sites = ps.scan_line("wayfinder/spec.md", lineno, line)
        spans = [s.pos for s in sites if s.pos[0] >= 0]
        for m in _BARE_LINE_TOKEN.finditer(line):
            if any(
                m.start() >= s.pos[0] and m.end() <= s.pos[1]
                for s in sites
                if s.pos[0] >= 0
            ):
                continue
            if ps._exempt(line, m.start(), m.end(), spans):
                continue
            offenders.append((lineno, m.group(0)))
    assert offenders == [], f"actual={offenders}"


def _carries_absolute_only_exemption(text: str) -> bool:
    """Detector: does this text contain the pre-fix standalone exemption sentence?"""
    return (
        "A comparator whose relative term defaults to absent (an absolute-only "
        "form) is not constrained by this Requirement."
    ) in text


def test_req_gov_13_no_longer_exempts_absolute_only_comparators() -> None:
    """`governance` req-gov-13 must not exempt absolute-only comparators: it redirects to req-gov-18.

    FIX-020 residual: the old closing sentence made the absolute-tolerance
    class unconstrained. The detector is run on a synthetic positive sample
    first (a detector that cannot fire is not a check, req-gov-7), then on the
    effective Requirement text.
    """
    synthetic = (
        "A comparator whose relative term defaults to absent (an absolute-only "
        "form) is not constrained by this Requirement."
    )
    assert _carries_absolute_only_exemption(synthetic), f"actual={synthetic!r}"
    assert not _carries_absolute_only_exemption(""), "actual=empty text must not fire"

    req13 = _effective_requirement("governance", GOVERNANCE_REQ13)
    assert not _carries_absolute_only_exemption(req13), f"actual={req13[:200]!r}"
    assert (
        "it is constrained by req-gov-18 (absolute-tolerance derivation) instead"
        in req13
    ), f"actual={req13[200:600]!r}"
    assert (
        "the assertion MUST NOT be counted as satisfying this Requirement; "
        "its absolute tolerance is judged under req-gov-18 instead"
    ) in req13, "actual=req-gov-13 lacks the absolute-only redirect Scenario"

    req18 = _effective_requirement("governance", GOVERNANCE_REQ18)
    assert "`k·eps·|x|` for an integer `k ≥ 1`" in req18, f"actual={req18[:300]!r}"
    assert "An absolute-only comparator is not exempt via req-gov-13" in req18, (
        f"actual={req18[:300]!r}"
    )
    assert "a tolerance below the dtype's resolution MUST NOT stand as a precision claim" in req18, (
        f"actual={req18[:300]!r}"
    )
