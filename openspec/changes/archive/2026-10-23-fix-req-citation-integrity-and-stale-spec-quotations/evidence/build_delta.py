"""Build the three capability deltas from the live specs.

The deltas are FULL-TEXT replacements of the affected Requirements, so they are
generated mechanically from the current spec text rather than transcribed by
hand: a transcription of a 170-line Requirement is a place where a character
can differ without anyone noticing, and the difference would only surface at
archive time as a silently wrong live spec.

Every replacement is asserted to match EXACTLY ONCE in the whole live spec
before it is applied. A replacement that matches zero times is a stale edit
plan; one that matches twice is an ambiguous edit plan. Both abort the build
instead of rewriting the wrong occurrence.

The block is cut at the EARLIER of the next Requirement heading and the next
`<a id=` anchor, because the anchor of the following Requirement sits BEFORE
its heading: stopping only at the heading would drag that anchor into this
block, and a delta carrying the next Requirement's anchor relocates it at
sync time (the historical "archive swallows the next anchor" hazard).

TWO SOURCES, ONE EDIT PLAN
--------------------------
The delta is defined against the BASELINE commit, not against whatever the
live tree happens to contain: the baseline is immutable, so the delta is a
pure function of (baseline, edit plan) and stays byte-reproducible forever.
The live tree is what the gates scan, so the corrected text is ALSO written
into it (`--apply-live`), byte-identically to the delta's own text. That is
what lets the new lint pass during the apply phase instead of failing until
the archive: the archive precondition IS a green gate, so a change whose
corrections live only in a pending delta can never satisfy it.

The precedent is `2026-10-17-enforce-req-gov-6-cross-reference-citation`,
which added a citation lint and corrected the citations in the live peer
specs in the same apply, keeping the full gate green; its semantic contract
change travelled in the delta. Because the live text and the delta text are
byte-identical, the archive's sync is a no-op rather than a second edit.

Run:
    uv run python openspec/changes/2026-10-23-fix-req-citation-integrity-and-stale-spec-quotations/evidence/build_delta.py
    uv run python openspec/changes/2026-10-23-fix-req-citation-integrity-and-stale-spec-quotations/evidence/build_delta.py --apply-live

Re-running must reproduce the committed deltas byte-for-byte; the apply phase
asserts that.
"""

from __future__ import annotations

import re
import subprocess
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

# A block-level anchor element: an HTML anchor on a line of its own. A
# QUOTED anchor literal inside prose or a code span is not one, and must not
# end a Requirement block.
_ANCHOR_ELEMENT_RE = re.compile(r'^<a id="[^"]+"></a>$')

ROOT = Path(__file__).resolve().parents[4]
sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]

CHANGE = "2026-10-23-fix-req-citation-integrity-and-stale-spec-quotations"
SPECS = ROOT / "openspec" / "specs"
OUT_ROOT = ROOT / "openspec" / "changes" / CHANGE / "specs"

# The commit the delta is defined against. Recorded in `tasks.md` as the
# baseline; the delta must not drift when the live tree moves.
BASELINE_REV = "7b0e752"


def baseline_spec_text(capability: str) -> str:
    """Return the spec text at the baseline commit.

    `git show` rather than a stored copy: a stored copy of a spec is a second
    version of the truth that nobody reviews, and the baseline commit is
    already pinned in the change's own artifacts.
    """
    rel = f"openspec/specs/{capability}/spec.md"
    proc = subprocess.run(
        ["git", "show", f"{BASELINE_REV}:{rel}"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if proc.returncode != 0:
        raise SystemExit(
            f"cannot read the baseline spec {rel} at {BASELINE_REV}: "
            f"{proc.stderr.strip()}"
        )
    return proc.stdout

# ---------------------------------------------------------------------------
# The measured facts the governance text must quote.
#
# Reproduced by `evidence/measure_residual_provenance.py` at mpmath dps=120:
#
#   direct |G(literal) - 1/N_e| reproduces the quoted residual to
#       2.5e-28 (N_e=16) / 8.3e-27 (N_e=64) relative;
#   the FIRST-ORDER map offset * G'(root), with the full-precision offsets,
#   reproduces it to 1.32e-14 / 3.80e-14 relative;
#   the ROUNDED offsets the spec quotes (+2.99649e-17 / -1.19596e-17)
#   reproduce it to only 1.27e-6 / 1.67e-6 relative.
#
# So the attribution ("the residual is set by the decimal literal's distance
# from the true root") is RIGHT and the word "exactly" is WRONG.
# ---------------------------------------------------------------------------

# --- A1: skeleton req-10, the mis-titled cross-reference parenthesis --------
OLD_SK10 = (
    "(Matches master `wayfinder` Req 9 / Req 21 (Frozen MVP Hyperparameter Set — "
    "D1 Geometric-Only Fields) verbatim.)"
)

NEW_SK10 = (
    "(Restates master `wayfinder` Req 9 Standard SwiGLU FFN Expert and "
    "`wayfinder` Req 21 No Shared Expert (Pure Geometric Routing); it is not a "
    "verbatim copy.)"
)

# --- A2: skeleton req-20, the stale quoted source literal ------------------
OLD_SK20 = "`MAX_GRAD_PER_GAMMA_PHASE4: Final[float] = 0.5 * 31.0`"

NEW_SK20 = (
    "`MAX_GRAD_PER_GAMMA_PHASE4: Final[float] = ANTIPODAL_INNER_EXTREME * "
    "_MAX_GRAD_BETA_PHASE4_INTERNAL`"
)

# --- A3: skeleton req-15, the kernel grep invariant's scope ----------------
OLD_SK15 = (
    "- NO import of `torch.utils.cpp_extension` or `triton` in `experts.py`"
)

NEW_SK15 = (
    "- NO `import`/`from` statement under `src/decompmoe/` names "
    "`torch.utils.cpp_extension` or `triton` (a line-scoped literal-token grep "
    "over import statements only, so a docstring that merely MENTIONS the "
    "token does not match — `extraction.py`'s module docstring names both "
    "tokens in prose; guarded by "
    "`tests/test_experts.py::test_no_custom_kernel_imports_repo_wide`)"
)

# --- A4: wayfinder req-11, the fourth assumption had no number -------------
OLD_WF11 = (
    "LayerNorm gains, `β_i`, `c_i` are excluded from the estimator "
    "(`MVPConfig` does not currently expose them as learnable parameters at "
    "MVP scale)."
)

NEW_WF11 = (
    "4. **No LayerNorm / `β_i` / `c_i` gains, and `W^O` NOT excluded** — "
    "LayerNorm gains, `β_i`, `c_i` are excluded from the estimator "
    "(`MVPConfig` does not currently expose them as learnable parameters at "
    "MVP scale)."
)

# --- A5a: governance req-gov-1, a non-permitted reference form --------------
OLD_G1_FORM = "declared in Requirement 11 of `wayfinder/spec.md`"

NEW_G1_FORM = "declared in `wayfinder` Req 11 4070 MVP Hyperparameter Set"

# --- A5b: governance req-gov-1, "maps those offsets to exactly" -------------
OLD_G1_EXACT = (
    "and multiplying by `G'(θ₀) = 0.4884332582187279` / "
    "`0.16238262698937345` maps those offsets to exactly the two quoted "
    "residuals."
)

NEW_G1_EXACT = (
    "and the two quoted residuals are the DIRECT evaluation "
    "`|G(literal) − 1/N_e|` at those exact decimals (reproduced to "
    "`2.5e-28` at N_e=16 and `8.3e-27` at N_e=64, relative, at mpmath "
    "`dps=120`). The FIRST-ORDER map `Δθ · G'(θ₀)` with `G'(θ₀) = "
    "0.4884332582187279` / `0.16238262698937345` reproduces them to `1.32e-14` "
    "and `3.80e-14` relative, and the ROUNDED offsets quoted above reproduce "
    "them only to `1.27e-6` and `1.67e-6` relative. The attribution to the "
    "literal's distance from the true root therefore HOLDS; the word "
    "“exactly” does not."
)

# --- A5c: governance req-gov-1, the stopping criterion the code does not use
OLD_G1_CRIT = (
    "The bisection stopping criterion `|G − 1/N_e| < 1e-13` is NOT the "
    "source: it admits `|Δθ| ≤ 1e-13/G'(θ₀)`, i.e. `2.04736e-13` rad at "
    "N_e=16 and `6.15829e-13` rad at N_e=64, hence residuals up to `1e-13` "
    "— four orders of magnitude above what is observed."
)

NEW_G1_CRIT = (
    "The bisection stopping criterion the implementation actually uses is NOT "
    "a residual criterion: `sphere.py::_cap_radius` stops on an ABSOLUTE `θ` "
    "bracket (`hi − lo < 1e-13`), which admits `|Δθ| ≤ 1e-13` rad and hence "
    "residuals up to `G'(θ₀)·1e-13` = `4.88e-14` at N_e=16 and `1.62e-14` at "
    "N_e=64 — three orders of magnitude above what is observed. (Had the "
    "criterion been the residual form `|G − 1/N_e| < 1e-13`, it would instead "
    "admit `|Δθ| ≤ 1e-13/G'(θ₀)`, i.e. `2.04736e-13` rad at N_e=16 and "
    "`6.15829e-13` rad at N_e=64, hence residuals up to `1e-13`; that form is "
    "NOT the code's.)"
)

# --- A6: governance req-gov-1, the second non-permitted reference form -----
OLD_G1_LABEL = (
    '(closed-form integer parameter claims from Requirement 11 "Closed-form '
    'parameter totals")'
)

NEW_G1_LABEL = (
    "(closed-form integer parameter claims from `wayfinder` Req 11 4070 MVP "
    'Hyperparameter Set, body label "Closed-form parameter totals")'
)

# --- A7a: governance req-gov-6 clause 1, the non-permitted forms ----------
G6_CLAUSE1_ANCHOR = "A reference that satisfies none of the three forms is a **C5 violation**."

G6_CLAUSE1_NEW = (
    "Any other whole-Requirement prose form — `Requirement 11`, "
    "`Requirement #11`, `the Requirement 11` — is NOT a permitted form: a "
    "whole-Requirement reference MUST be written in one of the forms above. "
    "Such a form MUST be reported (check C7) rather than silently ignored, "
    "because a form no check recognises is invisible to every check in this "
    "Requirement: it binds nothing, so C5 never judges it, and C4 never "
    "resolves it, while the prose still reads as a citation. The distinction "
    "that matters is between a form that is permitted but UNBOUND (a C5 "
    "failure) and a form that is not permitted AT ALL (a C7 failure); both "
    "are errors, and the second is invisible until a check can see the form. "
    "A form quoted inside a code span is a quotation OF the form, not a "
    "citation, and is not itself a C7 violation — otherwise this clause could "
    "not be written down at all, and a rule that condemns its own text is a "
    "rule that gets switched off.\n"
    "\n"
    "A capability qualifier reaches its reference only when nothing separates "
    "them: an intervening reference (e.g. `Req 9 / Req 21`) or a clause "
    "boundary (`;`) ends the qualifier's reach, and the reference then "
    "resolves against a capability the line did not name. A qualifier that is "
    "present but does not reach MUST be reported (check C8), because the "
    "resulting misresolution can bind to the wrong Requirement — and can "
    "bind by a title fragment that happens to sit on the same line, which "
    "reads as a correct citation.\n"
    "\n"
)


def _indent_paragraph(indent: str) -> str:
    """Re-indent an inserted paragraph to the block it joins."""
    return "\n".join(
        (indent + line) if line.strip() else line
        for line in G6_CLAUSE1_NEW.split("\n")
    )


# --- A7b: governance req-gov-6 clause 5, the new check classes ------------
G6_CLAUSE5_ANCHOR = (
    "| C6 (cross-capability ambiguity report, per clause 3a) | "
    "`scripts/lint_req_gov_6_citation.py` |"
)

G6_CLAUSE5_NEW = (
    "| C7 (reference form admissibility, per clause 1a) | "
    "`scripts/lint_req_citation_form.py` |\n"
    "| C8 (capability qualifier reach, per clause 1a) | "
    "`scripts/lint_req_citation_form.py` |\n"
    "| C9 (quoted source text freshness, per clause 4a) | "
    "`scripts/lint_req_citation_form.py` |"
)

# --- A8: governance req-gov-6 clause 4a, the C9 rule ---------------------
# The enforcement table names C9, but a table row is not a rule: without a
# clause, the contract promises a check whose rule a reader cannot find, and
# the code enforces something much narrower than the table's words.
G6_CLAUSE4_ANCHOR = (
    "`src/**`, or in `tests/**` MUST resolve to an anchor that exists in the "
    "named capability."
)

G6_CLAUSE4A_NEW = (
    "4a. **Quoted source text freshness.** A spec that quotes a source assignment MUST\n"
    "quote the file's CURRENT text. When a spec names a source symbol as\n"
    "`module.py::SYMBOL` and then quotes the assignment, the quotation MUST equal that\n"
    "assignment line in the named module, with any trailing comment stripped and runs of\n"
    "whitespace normalised; a quotation that is only a PREFIX of the current line is\n"
    "stale and MUST be reported (check C9), because a whole-file substring test accepts\n"
    "such a quotation. The named module MUST exist in this repository: a pointer whose\n"
    "module does not exist MUST be reported (check C9), because a renamed module would\n"
    "otherwise leave the quotation unchecked forever, with no report. A pointer into\n"
    "`tests/` names a test rather than a source assignment, and is outside this clause."
)

# --- A7c: governance req-gov-6, the Source field --------------------------
G6_SOURCE_PREFIX = "**Source:**"
G6_SOURCE_APPEND = (
    ", change `" + CHANGE + "` design.md (Decisions D1–D8)"
)


def _requirement_start(lines: list[str], heading: str) -> int:
    starts = [i for i, line in enumerate(lines) if line.rstrip() == heading]
    if not starts:
        raise SystemExit(f"could not locate the heading: {heading}")
    if len(starts) > 1:
        raise SystemExit(f"the heading is not unique: {heading}")
    return starts[0]


def cut_requirement(text: str, heading: str) -> str:
    """Return the Requirement block for `heading`, without its anchor.

    The block runs from the heading to the EARLIER of the next Requirement
    heading and the next block-level anchor, so the following Requirement's
    anchor can never be dragged into the delta.

    The search is LINE-anchored, and that is load-bearing rather than
    cosmetic: `governance` req-gov-6 quotes the literal `### Requirement:`
    inside a code span in its own body ("every `### Requirement:` heading MUST
    be immediately preceded by an HTML anchor element"). A substring search
    finds that quotation and cuts the block in half, silently dropping the
    Requirement's remaining scenarios from the delta. A heading is a line
    that STARTS with `### Requirement: `; an anchor is a line that IS an
    anchor element.
    """
    lines = text.split("\n")
    start = _requirement_start(lines, heading)

    end = len(lines)
    for i in range(start + 1, len(lines)):
        line = lines[i]
        stripped = line.strip()
        if line.startswith("### Requirement: ") or _ANCHOR_ELEMENT_RE.match(stripped):
            end = i
            break
    block = "\n".join(lines[start:end]).rstrip() + "\n"
    if _ANCHOR_ELEMENT_RE.search(block):
        raise SystemExit(f"the block carries an anchor: {heading}")
    return block


def cut_requirement_without_anchor(text: str, heading: str) -> str:
    """The same block, cut at the next heading ONLY.

    Used as an independent cross-check: the anchor-aware cut must equal this
    block minus any trailing anchor lines. If the two differ by more than the
    trailing anchor, the anchor-aware cut dropped Requirement content — which
    is the failure mode that would ship a delta missing its scenarios.
    """
    lines = text.split("\n")
    start = _requirement_start(lines, heading)
    end = len(lines)
    for i in range(start + 1, len(lines)):
        if lines[i].startswith("### Requirement: "):
            end = i
            break
    block = lines[start:end]
    # Strip the trailing blank lines AND the trailing anchor element(s) the
    # next Requirement contributes: the anchor sits BEFORE the next heading,
    # so a heading-only cut collects it and its surrounding blanks.
    while block and (
        not block[-1].strip() or _ANCHOR_ELEMENT_RE.match(block[-1].strip())
    ):
        block.pop()
    return "\n".join(block).rstrip() + "\n"


def replace_once(
    text: str, old: str, new: str | Callable[[str], str], label: str
) -> str:
    """Replace `old` with `new`, asserting the anchor matched exactly once.

    `new` may be a callable: it is then given the indentation of the line the
    anchor sits on, so an inserted block can inherit the indentation of the
    Requirement body it joins. That is load-bearing inside
    `governance` req-gov-6, whose body is an INDENTED block (three spaces):
    a paragraph or table row inserted at column 0 breaks out of the list the
    body belongs to, which splits the table in two and changes how the whole
    Requirement renders.
    """
    n = text.count(old)
    if n != 1:
        raise SystemExit(
            f"anchor for {label!r} matched {n} time(s) — "
            "a stale or ambiguous edit plan, refusing to guess"
        )
    print(f"  patched: {label}")
    if callable(new):
        pos = text.index(old)
        line_start = text.rfind("\n", 0, pos) + 1
        indent = text[line_start:pos]
        if indent.strip():
            indent = ""
        new = new(indent)
    return text.replace(old, new, 1)


def replace_line_once(
    block: str,
    startswith: str,
    build: Callable[[str, str], list[str]],
    label: str,
) -> str:
    """Replace the single line starting with `startswith` by `build`ed lines.

    The line-level form is required for insertions that go BEFORE their
    anchor: a substring replacement leaves the anchor's own indentation in
    front of whatever is inserted, so an inserted paragraph would inherit
    that prefix AND its own — six spaces where the surrounding block uses
    three. Rebuilding the line from its own indent keeps the block's shape.
    """
    lines = block.split("\n")
    hits = [i for i, line in enumerate(lines) if line.strip().startswith(startswith)]
    if len(hits) != 1:
        raise SystemExit(
            f"line anchor for {label!r} matched {len(hits)} line(s) — "
            "a stale or ambiguous edit plan, refusing to guess"
        )
    i = hits[0]
    indent = lines[i][: len(lines[i]) - len(lines[i].lstrip())]
    print(f"  patched: {label}")
    lines[i : i + 1] = build(indent, lines[i])
    return "\n".join(lines)


def replace_block(text: str, heading: str, new_block: str) -> str:
    """Splice `new_block` in place of the Requirement block headed `heading`.

    The block runs to the EARLIER of the next Requirement heading and the next
    block-level anchor, exactly as `cut_requirement` cuts it, so the following
    Requirement's anchor can never be dragged into the replacement. The blank
    lines that separated the block from that anchor are preserved.
    """
    lines = text.split("\n")
    start = _requirement_start(lines, heading)
    end = len(lines)
    for i in range(start + 1, len(lines)):
        line = lines[i]
        if line.startswith("### Requirement: ") or _ANCHOR_ELEMENT_RE.match(line.strip()):
            end = i
            break
    body = lines[start:end]
    blanks = 0
    while body and not body[-1].strip():
        body.pop()
        blanks += 1
    new_lines = new_block.rstrip("\n").split("\n") + [""] * blanks
    return "\n".join(lines[:start] + new_lines + lines[end:])


def apply_to_spec(
    capability: str,
    heading: str,
    edits: Sequence[tuple[str, str, str | Callable[[str], str]]],
    source: str | None = None,
) -> tuple[str, str]:
    """Cut one Requirement block out of a spec and apply its edits.

    Returns the block BEFORE and AFTER the edits. `source` defaults to the
    live spec; the delta is built from the BASELINE text instead, so that the
    delta stays reproducible after the live tree has been corrected.
    """
    text = baseline_spec_text(capability) if source is None else source
    block = cut_requirement(text, heading)
    reference = cut_requirement_without_anchor(text, heading)
    if block != reference:
        raise SystemExit(
            f"the anchor-aware cut and the heading-only cut disagree for "
            f"{heading!r} — the block would ship missing content"
        )
    original = block
    for label, old, new in edits:
        block = replace_once(block, old, new, label)
    return original, block


def write_live(
    capability: str, heading: str, original: str, patched: str
) -> bool:
    """Write the patched Requirement block into the live spec.

    The live block is spliced OUT by its boundaries (the heading and the next
    heading or anchor) and the patched block spliced IN, so the anchor line
    above it and the blank lines around it are untouched. Re-running is a
    no-op, and so is re-running after the edit plan itself grew a line: the
    live block is then NEITHER the original nor the patched one, and it is
    replaced anyway, because the block boundaries are what identify it.
    """
    spec = SPECS / capability / "spec.md"
    text = spec.read_text(encoding="utf-8")
    live_block = cut_requirement(text, heading)
    if live_block == patched:
        print(f"  live already patched: {heading}")
        return False
    if live_block != original:
        print(
            f"  live block differs from the baseline block for {heading!r} "
            f"— replacing it with the patched block anyway"
        )
    spec.write_text(
        replace_block(text, heading, patched), encoding="utf-8"
    )
    print(f"  live patched: {heading}")
    return True


def build_decompmoe_skeleton() -> list[tuple[str, str, str, str]]:
    """req-10 (cross-reference), req-15 (grep scope), req-20 (source literal)."""
    plan = [
        (
            "### Requirement: Standard SwiGLU Expert With No Shared Branch",
            [("req-10 cross-reference parenthesis", OLD_SK10, NEW_SK10)],
        ),
        (
            "### Requirement: Hard-Constraint Grep Invariants",
            [("req-15 kernel grep scope", OLD_SK15, NEW_SK15)],
        ),
        (
            "### Requirement: Beta Parameterization Operational Domain — "
            "D1 Module-Level Constants",
            [("req-20 quoted source literal", OLD_SK20, NEW_SK20)],
        ),
    ]
    pairs: list[tuple[str, str, str, str]] = []
    for heading, edits in plan:
        original, patched = apply_to_spec(
            "decompmoe-skeleton", heading, edits
        )
        pairs.append(("decompmoe-skeleton", heading, original, patched))
    return pairs


def build_wayfinder() -> list[tuple[str, str, str, str]]:
    """req-11: number the fourth assumption."""
    heading = "### Requirement: 4070 MVP Hyperparameter Set"
    original, patched = apply_to_spec(
        "wayfinder",
        heading,
        [("req-11 fourth assumption number", OLD_WF11, NEW_WF11)],
    )
    return [("wayfinder", heading, original, patched)]


def build_governance() -> list[tuple[str, str, str, str]]:
    """req-gov-1 (reference forms + provenance text), req-gov-6 (contract)."""
    gov1_heading = (
        "### Requirement: Test Guard Precision for Closed-Form Numerical Claims"
    )
    gov1_original, gov1 = apply_to_spec(
        "governance",
        gov1_heading,
        [
            ("req-gov-1 non-permitted reference form (body)", OLD_G1_FORM, NEW_G1_FORM),
            ("req-gov-1 non-permitted reference form (scenario)", OLD_G1_LABEL, NEW_G1_LABEL),
            ("req-gov-1 'exactly' provenance claim", OLD_G1_EXACT, NEW_G1_EXACT),
            ("req-gov-1 stopping criterion", OLD_G1_CRIT, NEW_G1_CRIT),
        ],
    )

    gov6_heading = "### Requirement: Cross-Reference Anchor Contract"
    gov6_original, gov6 = apply_to_spec(
        "governance",
        gov6_heading,
        [],
    )
    gov6 = replace_line_once(
        gov6,
        G6_CLAUSE1_ANCHOR,
        lambda indent, line: [
            indent + p for p in G6_CLAUSE1_NEW.rstrip("\n").split("\n")
        ]
        + [line],
        "req-gov-6 clause 1 non-permitted forms",
    )
    gov6 = replace_line_once(
        gov6,
        G6_CLAUSE5_ANCHOR,
        lambda indent, line: [line]
        + [indent + r for r in G6_CLAUSE5_NEW.strip("\n").split("\n")],
        "req-gov-6 clause 5 new check classes",
    )
    gov6 = replace_line_once(
        gov6,
        G6_CLAUSE4_ANCHOR,
        lambda indent, line: [line]
        + [indent + r for r in G6_CLAUSE4A_NEW.strip("\n").split("\n")],
        "req-gov-6 clause 4a quoted source text freshness",
    )
    # The Source field is one long line; append the change reference to it
    # rather than matching its tail (whose dash characters are easy to
    # mistype, and a mistyped tail is an edit that silently does nothing).
    lines = gov6.split("\n")
    hit = 0
    for i, line in enumerate(lines):
        if line.startswith(G6_SOURCE_PREFIX):
            lines[i] = line + G6_SOURCE_APPEND
            hit += 1
    if hit != 1:
        raise SystemExit(f"expected exactly one Source line in req-gov-6, found {hit}")
    print("  patched: req-gov-6 Source field")
    gov6 = "\n".join(lines)

    return [
        ("governance", gov1_heading, gov1_original, gov1),
        ("governance", gov6_heading, gov6_original, gov6),
    ]


def write(capability: str, body: str) -> None:
    out = OUT_ROOT / capability / "spec.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        "# Spec Delta\n\n## MODIFIED Requirements\n\n" + body, encoding="utf-8"
    )
    print(f"wrote {out.relative_to(ROOT)}  ({len(body)} chars)")


def main(argv: list[str]) -> int:
    apply_live = "--apply-live" in argv
    groups = [
        ("decompmoe-skeleton", build_decompmoe_skeleton()),
        ("wayfinder", build_wayfinder()),
        ("governance", build_governance()),
    ]
    for capability, pairs in groups:
        write(
            capability,
            "\n".join(patched for _cap, _heading, _original, patched in pairs),
        )
    if apply_live:
        print("applying the same text to the live specs:")
        for _capability, pairs in groups:
            for cap, heading, original, patched in pairs:
                write_live(cap, heading, original, patched)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
