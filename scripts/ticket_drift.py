#!/usr/bin/env python3
"""Ticket drift: compare a ticket's stated numeric values against the
Requirement the ticket is bound to.

WHAT THIS IS
------------
`wayfinder/tickets/**` are advisory: CLAUDE.md §8 (2026-08-21 裁决) keeps them
as a decision trail, NOT a source of truth, but req-gov-4 still imposes a
*monitoring* obligation on them, because a stale ticket can contaminate `src/`
and `tests/` through three channels (copied defaults, frozen assertions,
copy-pasted numbers). A human checking that obligation is a check nobody
performs; this module makes the numeric half of it mechanical.

The binding between a ticket and a Requirement is DERIVED, never registered
(governance req-gov-17, "the association key is derived, not registered"):

  * lineage  — a Requirement's top-level `**Source:**` field names its
    tickets in backticked reverse links; the first such link is the primary;
  * supersession — a ticket's `(historical, ...)` annotation names the
    Requirement that replaced the value it sits next to.

Both surfaces are parsed with the tokenizers the repository already enforces
(`lint_no_source_field_drift.py` for the Source field,
`lint_ticket_annotation_form.py` for the annotations), so the binding set and
the field form cannot disagree.

WHAT IT DOES NOT COVER
----------------------
Only the *quantity + numeric value* family of drift. Wording drift
("A6b-1 (4 阶段)" where the spec says five phases) and cross-reference drift
stay under req-gov-4's periodic monitoring duty. The vocabulary is declared in
req-gov-17's body, not here: extending it is a spec change, and this module
only executes the declaration (D4).

DETERMINISM
-----------
No clock, no network, no randomness. The same tree in, the same findings out.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lint_no_source_field_drift as _sfd
import lint_ticket_annotation_form as _taf


def _repo_root() -> Path:
    """The repository root, found structurally (never by depth counting)."""
    for parent in Path(__file__).resolve().parents:
        if (parent / ".git").exists() and (parent / "openspec" / "specs").is_dir():
            return parent
    return Path(__file__).resolve().parent.parent


REPO_ROOT = _repo_root()

# --- vocabulary ---------------------------------------------------------------

#: Fallback vocabulary. The LIVE source of truth is req-gov-17's body; this
#: tuple exists so the module can run without the spec (and so a test can
#: assert the two agree — see `tests/test_ticket_drift.py`).
DEFAULT_VOCABULARY: tuple[str, ...] = (
    "β_0", "β_min", "β_max", "β^eff", "γ_init", "γ'", "σ'", "N_e", "k", "L",
    "V", "H", "H_kv", "d_k", "d_c", "d_model", "d_ffn", "θ_Voronoi",
    "θ_{1/e}", "versine", "D_chord", "MCI", "CG", "SP", "n_i", "p_i", "w_i",
)

#: Spelling variants per canonical token. The two sides of the corpus do not
#: always spell the same quantity the same way (`θ_{1/e}` in the specs,
#: `θ_1/e` in some tickets), and a spelling difference must not read as a
#: value difference. A variant is the SAME quantity, not a new one.
VARIANTS: dict[str, tuple[str, ...]] = {
    "θ_{1/e}": ("θ_{1/e}", "θ_1/e", "θ1/e"),
    "β^eff": ("β^eff", "β^{eff}", "β_eff"),
    "γ'": ("γ'", "γ′"),
    "σ'": ("σ'", "σ′"),
    "β_0": ("β_0", "β₀"),
    "γ_init": ("γ_init", "γinit"),
}

#: The vocabulary as declared by req-gov-17's body.
#: The vocabulary declaration. It is delimited by the END OF ITS LINE, with a
#: terminating period optional: the declaration is a bullet line in the
#: corpus, and requiring the period made the loader reject a well-formed
#: declaration that simply ended with the line break. Line delimitation also
#: keeps the match from swallowing the prose that follows the bullet.
_VOCAB_DECL_RE = re.compile(
    r"the eligible tokens MUST be exactly\s+([^\n]+?)\.?(?:\n|$)"
)


def load_vocabulary(spec_text: str) -> tuple[str, ...]:
    """Extract the eligible-token list from req-gov-17's body.

    The declaration is the sentence "the eligible tokens MUST be exactly
    `a`, `b`, ... ". Backticked tokens are taken verbatim; a token written
    without backticks is taken as-is, so the parser tolerates either spelling
    of the declaration.

    Returns an empty tuple when the declaration is absent — the caller decides
    what an absent declaration means (never "no vocabulary, hence no drift").
    """
    match = _VOCAB_DECL_RE.search(spec_text)
    if not match:
        return ()
    raw = match.group(1)
    tokens = re.findall(r"`([^`]+)`", raw)
    if not tokens:
        tokens = [part.strip() for part in raw.split(",") if part.strip()]
    cleaned = (token.strip().rstrip(".,;") for token in tokens)
    return tuple(dict.fromkeys(token for token in cleaned if token))


def vocabulary_patterns(vocabulary: Sequence[str]) -> list[tuple[str, re.Pattern[str]]]:
    """Compile one boundary-aware pattern per canonical token.

    A token only matches when it is not glued to a word character, so `k` does
    not match inside `d_k` and `V` does not match inside `Voronoi`. The
    boundary is expressed per token: an underscore or letter is a word
    character, so `β_0` keeps its own `_0` and `N_e` keeps its own `_e`.
    """
    patterns = []
    for token in vocabulary:
        for spelling in VARIANTS.get(token, (token,)):
            escaped = re.escape(spelling)
            # The left boundary rejects a preceding word character, with the
            # exception of the token's own leading part (e.g. `β_0` after `β`).
            left = r"(?<![\w])"
            right = r"(?![\w])"
            patterns.append((token, re.compile(f"{left}{escaped}{right}")))
    return patterns


# --- requirements -------------------------------------------------------------

REQ_HEADING_RE = re.compile(r"^###\s+Requirement:\s*(.+?)\s*$")
ANCHOR_RE = re.compile(r'<a id="([^"]+)"></a>')


@dataclass(frozen=True)
class Requirement:
    """One Requirement of one capability, with its body text."""

    capability: str
    req_id: str
    title: str
    body: str
    line: int


def parse_requirements(spec_text: str, capability: str) -> list[Requirement]:
    """Parse every `### Requirement:` block of a spec file."""
    requirements: list[Requirement] = []
    lines = spec_text.split("\n")
    current_title: str | None = None
    current_line = 0
    body: list[str] = []
    anchor_id = ""
    #: An anchor seen BETWEEN requirements: the corpus uses BOTH layouts --
    #: `wayfinder` puts `<a id="req-N"></a>` on the line(s) ABOVE the
    #: `### Requirement:` heading, `governance` puts it right BELOW the
    #: heading. A pending anchor is claimed by the next heading, unless
    #: non-blank content intervenes (then it is a section anchor of the
    #: body it sits in, e.g. `req-20-mci` inside a table row).
    pending_anchor = ""
    for index, line in enumerate(lines, start=1):
        heading = REQ_HEADING_RE.match(line)
        if heading:
            if current_title is not None:
                requirements.append(
                    Requirement(capability, anchor_id, current_title,
                                "\n".join(body), current_line)
                )
            current_title = heading.group(1)
            current_line = index
            body = []
            # The anchor of a NEW Requirement is the one that follows its
            # heading (the repository's convention: the anchor sits on the
            # Requirement's first line, right below the heading).
            anchor_id = pending_anchor
            pending_anchor = ""
            continue
        anchor = ANCHOR_RE.search(line)
        if anchor:
            # A Requirement's OWN anchor is the FIRST anchor that follows
            # its heading, and only while the body is still empty. An anchor
            # that appears further down a body (e.g. `req-20-mci` sitting
            # inside a table row, or `req-20-source` above the Source field)
            # is a SECTION anchor of that body: it must not overwrite the
            # Requirement's own anchor, or the Requirement loses its
            # identity and every ticket bound to it stops resolving.
            if (current_title is not None and not anchor_id
                    and not any(entry.strip() for entry in body)):
                anchor_id = anchor.group(1)
            else:
                pending_anchor = anchor.group(1)
            continue
        if pending_anchor and line.strip():
            # Content between the anchor and the next heading: the anchor
            # belongs to the body it sits in, not to the next Requirement.
            pending_anchor = ""
        if current_title is not None:
            body.append(line)
    if current_title is not None:
        requirements.append(
            Requirement(capability, anchor_id, current_title,
                        "\n".join(body), current_line)
        )
    return requirements


def requirement_by_id(spec_texts: dict[str, str]) -> dict[str, Requirement]:
    """Index every Requirement of every capability by its anchor id.

    Anchor ids are per-capability (`req-1` exists in two capabilities), so the
    key is `<capability>/<anchor>`. A Requirement without an anchor is keyed by
    its capability and title, so it stays reachable instead of vanishing.
    """
    index: dict[str, Requirement] = {}
    for capability, text in spec_texts.items():
        for requirement in parse_requirements(text, capability):
            key = f"{capability}/{requirement.req_id}" if requirement.req_id else (
                f"{capability}/{requirement.title}"
            )
            index[key] = requirement
    return index


# --- association keys ---------------------------------------------------------

TICKET_REF_RE = re.compile(r"wayfinder/tickets/[A-Za-z0-9]+-[0-9A-Za-z]+\.md")
SOURCE_MARKER_RE = re.compile(r"^\s*(?:>\s*)?(?:\d+\.\s*)?\*\*Source:\*\*")
#: The supersession citation. The title is OPTIONAL: the corpus writes both
#: "superseded by spec req-11 4070 MVP Hyperparameter Set (#req-11)" and
#: "superseded by spec req-20-mci (#req-20-mci)". A title, when present, is
#: what disambiguates an anchor id that exists in more than one capability.
SUPERSEDE_RE = re.compile(
    r"superseded by spec\s+(?P<req>req-[0-9A-Za-z-]+)"
    r"(?:\s+(?P<title>[^()#]*?))?\s*\(\#(?P<anchor>req-[0-9A-Za-z-]+)\)"
)


@dataclass(frozen=True)
class Binding:
    """A ticket bound to a Requirement."""

    ticket: str
    capability: str
    req_id: str
    kind: str  # "lineage" | "supersession"
    primary: bool = False
    title: str = ""


def source_field_bodies(requirement_body: str) -> list[str]:
    """The bodies of every `**Source:**` field of a Requirement body."""
    bodies = []
    for line in requirement_body.split("\n"):
        marker = SOURCE_MARKER_RE.match(line)
        if marker:
            bodies.append(line[marker.end():].strip())
    return bodies


def parse_source_bindings(requirement: Requirement) -> list[Binding]:
    """The lineage bindings a Requirement's `**Source:**` field declares.

    Uses the repository's own Source-field tokenizer (`_split_top_level_items`
    and `_code_spans`), so the binding set is derived by the same rules that
    enforce the field's form — the two cannot drift apart.
    """
    bindings: list[Binding] = []
    seen: set[str] = set()
    for body in source_field_bodies(requirement.body):
        for item in _sfd._split_top_level_items(body):
            for span in _sfd._code_spans(item):
                reference = TICKET_REF_RE.search(span)
                if not reference:
                    continue
                ticket = reference.group(0)
                if ticket in seen:
                    continue
                seen.add(ticket)
                bindings.append(
                    Binding(ticket, requirement.capability, requirement.req_id,
                            "lineage", primary=not bindings)
                )
    return bindings


#: The clause of an annotation that names the value it supersedes: the text
#: between "(historical," and "superseded by". Context after that ("at N_e=16,
#: d_c=16") describes the configuration, not the superseded value.
SUBJECT_CLAUSE_RE = re.compile(
    r"\(historical,\s*(?P<subject>.*?)\s*;?\s*superseded by spec\b", re.DOTALL
)


@dataclass(frozen=True)
class Annotation:
    """A `(historical, ...)` supersede annotation in a ticket."""

    start: int
    end: int
    text: str
    line: int
    req_id: str
    title: str

    def subject_values(self, patterns: Sequence[tuple[str, re.Pattern[str]]]
                       ) -> list[Value]:
        """The value(s) the annotation claims to supersede.

        The subject clause is parsed with the same extractor, so a subject
        that NAMES its quantity yields a (quantity, value) pair; a subject
        that states only a bare number ("(historical, 52° estimate; ...)")
        yields the value alone, and the quantity is then taken from the site
        the annotation covers.
        """
        match = SUBJECT_CLAUSE_RE.search(self.text)
        clause = match.group("subject") if match else self.text
        values = extract_values(clause, patterns)
        if values:
            return values
        numbers = [
            (match.start(), match.end(), match.group(1))
            for match in NUMBER_RE.finditer(clause)
        ]
        bare = []
        for start, end, raw in numbers:
            value = _build_value("", raw, clause, start, end, self.line)
            if value is not None and value.comparable:
                bare.append(value)
        return bare


def parse_annotations(ticket_text: str) -> list[Annotation]:
    """Every supersede annotation in a ticket, with the Requirement it names.

    The annotation's own extent is found by the repository's annotation
    scanner (`lint_ticket_annotation_form.find_annotations`), so the span is
    balanced-paren correct and code-span aware.
    """
    annotations: list[Annotation] = []
    for start, end, raw in _taf.find_annotations(ticket_text):
        match = SUPERSEDE_RE.search(raw)
        if not match:
            continue
        line = ticket_text.count("\n", 0, start) + 1
        annotations.append(
            Annotation(start, end, raw, line, match.group("req"),
                       match.group("title").strip())
        )
    return annotations


def parse_supersession_bindings(ticket: str, ticket_text: str) -> list[Binding]:
    """The supersession bindings a ticket's annotations declare."""
    bindings = []
    for annotation in parse_annotations(ticket_text):
        bindings.append(
            Binding(ticket, "", annotation.req_id, "supersession", primary=False)
        )
    return bindings


# --- blocks -------------------------------------------------------------------

LIST_ITEM_RE = re.compile(r"^(?P<indent>\s*)(?:[-*+]|\d+\.)\s+")


@dataclass(frozen=True)
class Block:
    """A run of consecutive lines that form one annotation scope."""

    start_line: int
    end_line: int
    kind: str  # "list" | "table" | "paragraph"


def compute_blocks(lines: Sequence[str]) -> list[Block]:
    """Group a ticket's lines into annotation blocks.

    The scope of an exemption is a BLOCK, not a line: the annotation form in
    use places the annotation inline, on the following line as an indented
    quote, or on the following table row. Three rules cover those placements:

      * a blank line ends a block;
      * a list item starts a new block, and an INDENTED following line
        continues it (the indented `> ` quote form);
      * consecutive table rows form one block (the table-row form).

    A less-indented or unindented line after a list item starts a new block,
    so a sibling bullet is not swept into the previous item's scope.
    """
    blocks: list[Block] = []
    current: Block | None = None
    content_indent = 0
    for number, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped:
            current = None
            continue
        indent = len(line) - len(line.lstrip())
        item = LIST_ITEM_RE.match(line)
        if stripped.startswith("|"):
            if current is not None and current.kind == "table" and current.end_line == number - 1:
                current = Block(current.start_line, number, "table")
                blocks[-1] = current
            else:
                current = Block(number, number, "table")
                blocks.append(current)
            continue
        if item:
            content_indent = len(item.group("indent")) + len(item.group(0).lstrip())
            current = Block(number, number, "list")
            blocks.append(current)
            continue
        if (current is not None and current.kind == "list"
                and current.end_line == number - 1 and indent >= content_indent):
            current = Block(current.start_line, number, "list")
            blocks[-1] = current
            continue
        if (current is not None and current.kind == "paragraph"
                and current.end_line == number - 1):
            current = Block(current.start_line, number, "paragraph")
            blocks[-1] = current
            continue
        current = Block(number, number, "paragraph")
        blocks.append(current)
    return blocks


def block_of_line(blocks: Sequence[Block], line: int) -> Block | None:
    """The block containing `line` (1-based)."""
    for block in blocks:
        if block.start_line <= line <= block.end_line:
            return block
    return None


# --- values -------------------------------------------------------------------

NUMBER_RE = re.compile(r"(?<![\w.])([-\u2212]?\d[\d_]*(?:\.\d[\d_]*)?)(?![\w.])")
SCIENTIFIC_RE = re.compile(r"^([-\u2212]?\d+(?:\.\d+)?)[eE]([+-]?\d+)")
UNIT_RE = re.compile(r"^([A-Za-z\u00b0%\u00b5\u03a9]+)")
RANGE_AFTER_RE = re.compile(r"^\s*(?:[-\u2013\u2014]|\.\.|to|\u81f3)\s*[\d(]")
#: A ramp ("4 \u2192 16") states two endpoints, not one value.
RAMP_AFTER_RE = re.compile(r"^\s*[\u2192\u2190]\s*[\d(]")
INEQUALITY_BEFORE_RE = re.compile(
    r"(?:[<>\u2264\u2265\u2260]|less than|greater than|\u4e0d\u8d85\u8fc7|\u4e0d\u4f4e\u4e8e)\s*$"
)
INEQUALITY_AFTER_RE = re.compile(r"^\s*[<>\u2264\u2265\u2260]")
ENUM_AFTER_RE = re.compile(r"^\s*(?:\u3001|,|;)\s*[\d]")
FRACTION_AFTER_RE = re.compile(r"^\s*/\s*[\d(]")
#: A value may sit next to its quantity with only these connectors in between.
#: Without this, prose mentions ("Top-k \u2192 ?", "Gate \u2192 ?") would attach
#: whatever number happens to be on the line to the quantity.
#: A number belongs to a quantity when ONLY connectors separate them, where
#: the connectors may include ONE parenthesised argument list -- the form
#: `\u03b8_Voronoi(N_e=16, d_c=16) \u2248 67.24\u00b0` uses, where the quantity
#: is followed by its own arguments before the value. Nothing else may
#: intervene: prose ("L \u00b7 3", "N_e=64, Total ~1.076B", a table cell
#: boundary) breaks the link, because a number that merely FOLLOWS a quantity
#: in a sentence is not that quantity's value.
#: The text that may sit between a quantity token and its value. It is an
#: ASSIGNMENT connector only: "=", ":", "\uff1a", "\u4e3a", "\u662f" and the
#: approximation signs. A bare "-" is NOT a connector: in "S^{d_c-1}" the "1"
#: is an EXPONENT, not the value of d_c, and reading it as one turns an
#: exponent into a drift finding.
CONNECTOR_RE = re.compile(
    r"[\s=\u2248~:\uff1a\u4e3a\u662f\u2192\u2190]*"
    r"(?:\([^()]*\))?"
    r"[\s=\u2248~:\uff1a\u4e3a\u662f\u2192\u2190]*"
)


@dataclass(frozen=True)
class Value:
    """A number found next to a quantity token."""

    token: str
    number: Decimal
    unit: str
    raw: str
    line: int
    comparable: bool
    reason: str = ""


def _decimal(text: str) -> Decimal | None:
    try:
        return Decimal(text)
    except InvalidOperation:
        return None


def extract_values(text: str,
                   patterns: Sequence[tuple[str, re.Pattern[str]]],
                   line_offset: int = 0) -> list[Value]:
    """Every quantity-value pair stated in `text`.

    A number belongs to a quantity when the two are joined by connectors only
    (see `CONNECTOR_RE`); each quantity takes the FIRST such number. The unit
    of comparison is the LINE: a markdown line is one claim, so a number on
    another line never becomes this line's quantity's value.

    A number stated as a range, an inequality, an enumeration or a fraction is
    NOT comparable: comparing those as bare numbers would invent violations
    the text never claims.
    """
    values: list[Value] = []
    for line_no, unit in _lines(text, line_offset):
        occurrences: list[tuple[int, int, str]] = []
        for token, pattern in patterns:
            for match in pattern.finditer(unit):
                occurrences.append((match.start(), match.end(), token))
        if not occurrences:
            continue
        occurrences.sort()
        numbers = [
            (match.start(), match.end(), match.group(1))
            for match in NUMBER_RE.finditer(unit)
        ]
        if not numbers:
            continue
        for _start, end, token in occurrences:
            for number_start, number_end, raw in numbers:
                if number_start < end:
                    continue
                if not CONNECTOR_RE.fullmatch(unit[end:number_start]):
                    continue
                value = _build_value(token, raw, unit, number_start, number_end,
                                     line_no)
                if value is not None:
                    values.append(value)
                break
    return values


def _build_value(token: str, raw: str, unit_text: str, start: int, end: int,
                 line_no: int) -> Value | None:
    """Turn one located number into a `Value`, judging comparability."""
    tail = unit_text[end:]
    scientific = SCIENTIFIC_RE.match(raw)
    number = _decimal(raw)
    if scientific:
        number = _decimal(scientific.group(0))
    if number is None:
        return None
    unit_match = UNIT_RE.match(tail)
    unit = unit_match.group(1) if unit_match else ""
    comparable = True
    reason = ""
    if FRACTION_AFTER_RE.match(tail):
        comparable, reason = False, "\u5206\u6570\u5f62\u5f0f\uff0c\u4e0d\u6309\u88f8\u6570\u6bd4\u8f83"
    elif RANGE_AFTER_RE.match(tail) or RAMP_AFTER_RE.match(tail):
        comparable, reason = False, "\u533a\u95f4\u5f62\u5f0f\uff0c\u4e0d\u6309\u88f8\u6570\u6bd4\u8f83"
    elif INEQUALITY_BEFORE_RE.search(unit_text[:start]) or INEQUALITY_AFTER_RE.match(tail):
        comparable, reason = False, "\u4e0d\u7b49\u5f0f\u5f62\u5f0f\uff0c\u4e0d\u6309\u88f8\u6570\u6bd4\u8f83"
    elif ENUM_AFTER_RE.match(tail):
        comparable, reason = False, "\u679a\u4e3e\u5f62\u5f0f\uff0c\u4e0d\u6309\u88f8\u6570\u6bd4\u8f83"
    return Value(token, number, unit, raw, line_no, comparable, reason)


def _lines(text: str, line_offset: int = 0) -> Iterator[tuple[int, str]]:
    """Yield (1-based line number, line text); a line is one claim."""
    for offset, raw in enumerate(text.split("\n"), start=1):
        yield line_offset + offset, raw


# --- equivalence --------------------------------------------------------------

SIG_DIGITS = 4


def round_sig(value: Decimal, digits: int = SIG_DIGITS) -> Decimal:
    """Round to `digits` significant digits, half-to-even."""
    if value == 0:
        return Decimal(0)
    exponent = value.adjusted()
    quantum = Decimal(1).scaleb(exponent - digits + 1)
    return value.quantize(quantum, rounding=ROUND_HALF_EVEN)


def equivalent(left: Decimal, right: Decimal,
                digits: int = SIG_DIGITS) -> bool:
    """Two numbers are equivalent when equal at four significant digits.

    The repository's narrative-precision convention (wayfinder req-7's
    `σ'(−3.5)` Scenario: "4 sig figs to align with `β_0 ≈ 1.035`").
    """
    return round_sig(left, digits) == round_sig(right, digits)


def value_matches(site: Value, candidate: Value) -> bool:
    """Whether a Requirement's value can be compared with the site's value."""
    if not site.comparable or not candidate.comparable:
        return False
    if site.unit != candidate.unit:
        return False
    return equivalent(site.number, candidate.number)


# --- findings -----------------------------------------------------------------

@dataclass(frozen=True)
class Finding:
    """One reported problem."""

    kind: str  # "drift" | "stale-annotation"
    ticket: str
    line: int
    site: str
    requirement: str
    quantity: str
    ticket_value: str
    requirement_values: str
    detail: str


@dataclass
class Report:
    """The outcome of one comparison run."""

    findings: list[Finding]
    judged: int = 0
    compared_pairs: int = 0
    sites: int = 0
    exempt_sites: int = 0
    incomparable_sites: int = 0
    unbound_tickets: list[str] = field(default_factory=list)
    vocabulary: tuple[str, ...] = ()

    @property
    def violations(self) -> int:
        return len(self.findings)


# --- the check ----------------------------------------------------------------

def collect_bindings(spec_texts: dict[str, str], tickets: dict[str, str]
                     ) -> tuple[list[Binding], list[str]]:
    """Derive the binding set and the unbound ticket list.

    Returns the bindings and the tickets that neither surface binds.
    """
    bindings: list[Binding] = []
    for capability, text in spec_texts.items():
        for requirement in parse_requirements(text, capability):
            bindings.extend(parse_source_bindings(requirement))
    bound: set[str] = set()
    for ticket, text in tickets.items():
        for annotation in parse_annotations(text):
            bindings.append(
                Binding(ticket, "", annotation.req_id, "supersession", False,
                        annotation.title)
            )
            bound.add(ticket)
    for binding in bindings:
        bound.add(binding.ticket)
    unbound = sorted(set(tickets) - bound)
    return bindings, unbound


def requirement_index(spec_texts: dict[str, str]
                      ) -> tuple[dict[str, Requirement], dict[str, list[Requirement]]]:
    """Index Requirements by `<capability>/<anchor>` and by bare anchor id.

    A supersession annotation names only the anchor id (`#req-11`), not the
    capability, so the bare-id index is what resolves those references; when
    an anchor id exists in more than one capability, every candidate is kept
    and the comparison is run against each.
    """
    by_qualified: dict[str, Requirement] = {}
    by_bare: dict[str, list[Requirement]] = {}
    for capability, text in spec_texts.items():
        for requirement in parse_requirements(text, capability):
            if requirement.req_id:
                by_qualified[f"{capability}/{requirement.req_id}"] = requirement
                by_bare.setdefault(requirement.req_id, []).append(requirement)
            else:
                by_qualified[f"{capability}/{requirement.title}"] = requirement
    return by_qualified, by_bare


def _requirement_values(requirement: Requirement,
                         patterns: Sequence[tuple[str, re.Pattern[str]]]
                         ) -> dict[str, list[Value]]:
    """The value set a Requirement states per quantity."""
    values: dict[str, list[Value]] = {}
    for value in extract_values(requirement.body, patterns):
        values.setdefault(value.token, []).append(value)
    return values


def run_check(spec_texts: dict[str, str], tickets: dict[str, str],
              vocabulary: Sequence[str] | None = None) -> Report:
    """Compare every bound ticket against the Requirements it is bound to."""
    vocab = tuple(vocabulary) if vocabulary is not None else DEFAULT_VOCABULARY
    patterns = vocabulary_patterns(vocab)
    bindings, unbound = collect_bindings(spec_texts, tickets)
    by_qualified, by_bare = requirement_index(spec_texts)

    findings: list[Finding] = []
    judged = 0
    compared_pairs = 0
    sites_total = 0
    exempt_sites = 0
    incomparable_sites = 0

    # Requirement value sets, computed once per Requirement.
    requirement_values: dict[str, dict[str, list[Value]]] = {}
    for key, requirement in by_qualified.items():
        requirement_values[key] = _requirement_values(requirement, patterns)

    for ticket, text in sorted(tickets.items()):
        lines = text.split("\n")
        blocks = compute_blocks(lines)
        annotations = parse_annotations(text)
        # The annotation's own text is a CITATION, not a claim: "superseded by
        # ... at N_e=16, d_c=16" states what the Requirement says, so its
        # numbers are not the ticket's claims and must not become sites.
        site_values = extract_values(_mask_annotations(text, annotations),
                                     patterns)
        sites_total += len(site_values)

        # Which annotation covers which site: same block, and the annotation
        # names the site's quantity.
        covering: dict[int, list[Annotation]] = {}
        for value in site_values:
            block = block_of_line(blocks, value.line)
            if block is None:
                continue
            # EXEMPTION is block-scoped (D5): any annotation in the site's
            # block covers the site. The stale-annotation check is NOT
            # block-scoped -- it judges the annotation's own subject value,
            # so an annotation that merely MENTIONS another quantity as
            # context does not put that quantity's site on trial.
            matched = [
                annotation
                for annotation in annotations
                if block.start_line <= annotation.line <= block.end_line
            ]
            if matched:
                covering[id(value)] = matched
                exempt_sites += 1
                continue

        ticket_bindings = [b for b in bindings if b.ticket == ticket]
        for value in site_values:
            if id(value) in covering:
                continue
            if not value.comparable:
                incomparable_sites += 1
                continue
            # The value set is the UNION over every Requirement the ticket is
            # bound to: a value that any bound Requirement states is not a
            # drift. Reporting once per bound Requirement instead would count
            # the same site several times and read as several defects.
            union: list[Value] = []
            checked: list[str] = []
            for binding in ticket_bindings:
                for requirement in _resolve_requirements(binding, by_qualified,
                                                          by_bare):
                    key = f"{requirement.capability}/{requirement.req_id}"
                    values = requirement_values.get(key, {}).get(value.token, [])
                    if not values:
                        continue
                    checked.append(key)
                    union.extend(values)
            if not union:
                incomparable_sites += 1
                continue
            judged += 1
            comparable_union = [c for c in union if c.comparable]
            union_units = {c.unit for c in comparable_union}
            if union_units and value.unit not in union_units:
                # A value whose unit the Requirement never uses cannot be
                # compared with it: comparing bare numbers across units
                # would invent violations. 异单位 ⇒ 不可比, not a drift.
                incomparable_sites += 1
                judged -= 1
                continue
            same_unit = [c for c in comparable_union if c.unit == value.unit]
            if not any(value_matches(value, candidate) for candidate in same_unit):
                compared_pairs += 1
                findings.append(
                    Finding(
                        "drift", ticket, value.line,
                        value.raw,
                        ", ".join(sorted(set(checked))),
                        value.token, str(value.number),
                        ", ".join(sorted({str(c.number) for c in union})),
                        f"值 {value.number} 不在绑定 Requirement 的值集内",
                    )
                )

        # Stale annotations: an annotation that names a Requirement which does
        # NOT contradict the site it covers.
        for annotation in annotations:
            named = _annotation_names(annotation, None)
            subjects = [
                subject for subject in annotation.subject_values(patterns)
                if subject.comparable
            ]
            if not subjects:
                continue
            targets = _resolve_requirements(
                Binding(ticket, "", annotation.req_id, "supersession", False,
                        annotation.title),
                by_qualified, by_bare,
            )
            if not targets:
                continue
            reported: set[str] = set()
            for subject in subjects:
                for value in site_values:
                    block = block_of_line(blocks, value.line)
                    if block is None:
                        continue
                    if not (block.start_line <= annotation.line <= block.end_line):
                        continue
                    if not value.comparable:
                        continue
                    if not value_matches(value, subject):
                        continue
                    quantity = subject.token or value.token
                    if quantity in reported:
                        continue
                    stated = False
                    agrees = False
                    for requirement in targets:
                        values = requirement_values.get(
                            f"{requirement.capability}/{requirement.req_id}", {}
                        ).get(quantity, [])
                        comparable = [candidate for candidate in values
                                      if candidate.comparable]
                        if not comparable:
                            continue
                        stated = True
                        # The Requirement AGREES with the site when it states
                        # the site's own value: then the site was never stale
                        # and the annotation pointing at that Requirement is
                        # misdirected.
                        if any(value_matches(value, candidate)
                               for candidate in comparable):
                            agrees = True
                    if not stated or not agrees:
                        continue
                    reported.add(quantity)
                    findings.append(
                        Finding(
                            "stale-annotation", ticket, annotation.line,
                            annotation.text[:60], annotation.req_id,
                            named if named else quantity,
                            str(value.number), "",
                            "标注所指 Requirement 与该站点不矛盾，标注陈旧",
                        )
                    )
    return Report(
        findings=findings,
        judged=judged,
        compared_pairs=compared_pairs,
        sites=sites_total,
        exempt_sites=exempt_sites,
        incomparable_sites=incomparable_sites,
        unbound_tickets=unbound,
        vocabulary=vocab,
    )


def _normalise_title(title: str) -> str:
    """A title reduced to comparable characters."""
    return re.sub(r"[^0-9a-z\u4e00-\u9fff]+", "", title.lower())


def _resolve_requirements(binding: Binding, by_qualified: dict[str, Requirement],
                           by_bare: dict[str, list[Requirement]]
                           ) -> list[Requirement]:
    """The Requirements a binding points at.

    Anchor ids are per-capability: `req-11` names different Requirements in
    different capabilities. A lineage binding carries its capability, so it
    resolves exactly. A supersession binding names only the anchor id, so it
    is disambiguated by the TITLE the annotation carries ("superseded by spec
    req-11 4070 MVP Hyperparameter Set"); when no candidate's title matches,
    every candidate is kept and the comparison is run against each.
    """
    if binding.kind == "lineage":
        key = f"{binding.capability}/{binding.req_id}"
        requirement = by_qualified.get(key)
        return [requirement] if requirement else []
    candidates = list(by_bare.get(binding.req_id, []))
    if binding.title:
        wanted = _normalise_title(binding.title)
        matching = [
            requirement for requirement in candidates
            if wanted and _normalise_title(requirement.title) == wanted
        ]
        if matching:
            return matching
    return candidates


def _mask_annotations(text: str, annotations: Sequence[Annotation]) -> str:
    """The ticket text with every annotation's span blanked out.

    The span is replaced by spaces so that character offsets and line
    structure are preserved: a line number computed on the masked text is
    the line number in the original file.
    """
    if not annotations:
        return text
    characters = list(text)
    for annotation in annotations:
        for index in range(annotation.start, min(annotation.end, len(characters))):
            if characters[index] != "\n":
                characters[index] = " "
    return "".join(characters)


def _annotation_names(annotation: Annotation, token: str | None) -> str:
    """The canonical quantity an annotation names, or "" when it names none.

    `token=None` asks "does the annotation name ANY quantity?", which the
    stale-annotation report uses to name the drift family.
    """
    patterns = vocabulary_patterns(DEFAULT_VOCABULARY)
    for canonical, pattern in patterns:
        if token is not None and canonical != token:
            continue
        if pattern.search(annotation.text):
            return canonical
    return ""


# --- file discovery -----------------------------------------------------------

TICKET_DIR = "wayfinder/tickets"
SPEC_GLOB = "openspec/specs/*/spec.md"


def read_specs(root: Path = REPO_ROOT) -> dict[str, str]:
    """The live spec texts, keyed by capability name."""
    specs = {}
    for path in sorted(root.glob(SPEC_GLOB)):
        specs[path.parent.name] = path.read_text(encoding="utf-8")
    return specs


def read_tickets(root: Path = REPO_ROOT) -> dict[str, str]:
    """The live ticket texts, keyed by repo-relative path."""
    tickets = {}
    directory = root / TICKET_DIR
    if not directory.is_dir():
        return tickets
    for path in sorted(directory.glob("*.md")):
        tickets[f"{TICKET_DIR}/{path.name}"] = path.read_text(encoding="utf-8")
    return tickets


def live_vocabulary(specs: dict[str, str] | None = None) -> tuple[str, ...]:
    """The vocabulary declared by the live governance spec, if any."""
    specs = specs if specs is not None else read_specs()
    text = specs.get("governance", "")
    declared = load_vocabulary(text)
    return declared or DEFAULT_VOCABULARY
