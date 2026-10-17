#!/usr/bin/env python3
"""Lint gate: `req-gov-6` clause 1a title binding (C5) and clause 3a ambiguity (C6).

C4 (`scripts/lint_no_line_pointers.py`) decides a reference on RESOLVABILITY alone:
`rid in inventory.get(cap, set())`. That accepts a reference to the wrong
Requirement whenever the id exists in the named capability, and it never looks at
whether the prose says which Requirement it means. Clause 1 already required "plus
the Requirement title"; nothing executed it.

This module adds the two missing checks and NOTHING else:

  C5  a whole-Requirement reference must bind its target by at least one of the
      three clause 1a forms, on the same line as the reference: a word-aligned
      title fragment spanning >= 2 heading words and >= 8 characters, an
      `#req-N` anchor token, or — when the id exists in more than one capability
      — a capability qualifier preceding the reference. Failing all three is a
      violation, and this is a HARD failure.

  C6  a reference to an id that exists in more than one capability, on a line
      that names no qualifying capability, is COUNTED AND CLASSIFIED, never
      failed. An under-specified reference is not a broken one; this is the same
      distinction C4 already draws, and it is why C6 cannot exit non-zero.

Both predicates reuse C4's id resolution rather than re-deriving it. A second id
parser would be a second opinion about what exists where, and the two would drift.
"""
from __future__ import annotations

import contextlib
import re
import sys
from pathlib import Path

from lint_no_line_pointers import (
    RE_ANCHOR,
    RE_HEADING,
    RE_REF_HASH,
    RE_REF_PLAIN,  # noqa: F401  — re-exported so C5 and C4 share one id surface
    RE_REF_WORD,
    anchor_inventory,
    capability_from_path,
    capability_of_spec,
    classify_ambiguous,
    collect_paths,
    discover_paths,
    iter_lines,
    nearest_capability,
    resolve_capability,
)

#: A title fragment must span at least this many characters ...
FRAGMENT_MIN_CHARS = 8
#: ... and at least this many complete heading words. Both constraints are
#: load-bearing. Without the first, the nine-character substring "-Driven " of
#: "Five-Phase Time-Driven Schedule" matches inside "`beta^param`-driven
#: traversal" and binds a reference that is not bound. Without the second, the
#: bare word "Resurrection" binds "Dead Expert Splitting Resurrection
#: Perturbation Per-Expert Contract" from a sentence that merely names the
#: mechanism. An unconstrained fragment set makes the count a function of how one
#: chooses to slice a heading instead of a function of the corpus.
FRAGMENT_MIN_WORDS = 2

_WORD = re.compile(r"[A-Za-z0-9]+")


def word_aligned_fragments(heading: str) -> list[str]:
    """Contiguous runs of >= FRAGMENT_MIN_WORDS complete words, >= MIN_CHARS chars.

    A run starts and ends on a word boundary, so a fragment can neither begin nor
    end mid-word. That is what makes "-Driven " unproducible as a fragment.

    Runs are SLICED OUT OF THE HEADING, not re-joined from tokenised words. The
    difference is not cosmetic: re-joining normalises `Five-Phase Time-Driven
    Schedule` to the word `Phase` and yields the fragment `Five Phase`, a string
    that appears in no prose that writes the heading verbatim. A tokeniser that
    drops punctuation therefore makes every hyphenated heading unbindable by its
    own title, which is a gate that passes on nothing.
    """
    spans = list(_WORD.finditer(heading))
    out: list[str] = []
    for i in range(len(spans)):
        for j in range(i + FRAGMENT_MIN_WORDS, len(spans) + 1):
            frag = heading[spans[i].start():spans[j - 1].end()]
            if len(frag) >= FRAGMENT_MIN_CHARS:
                out.append(frag)
    return out


def heading_table(specs: list[Path]) -> dict[str, dict[str, str]]:
    """``{capability: {anchor_id: heading text}}`` for Requirement-introducing anchors.

    Anchors that introduce no `### Requirement:` heading — block anchors like
    `#req-20-mci` — are deliberately absent: clause 1a's fragment form compares
    against the heading text, and a block anchor has none.
    """
    table: dict[str, dict[str, str]] = {}
    for path in specs:
        cap = capability_of_spec(path)
        if cap is None:
            continue
        entries = table.setdefault(cap, {})
        pending: str | None = None
        for line in path.read_text(encoding="utf-8").splitlines():
            m = RE_ANCHOR.search(line)
            if m:
                pending = m.group(1).lower()
                continue
            if RE_HEADING.match(line):
                if pending is not None:
                    entries[pending] = line.split(":", 1)[1].strip()
                pending = None
    return table


def _qualifying_capability(rid: str, line: str, pos: int) -> str | None:
    """The capability a qualifier on this line names, using C4's own precedence.

    Mirrors `resolve_capability`'s first two tiers — path, then adjacent word —
    without the own-capability fallback. Clause 3a asks a narrower question than
    C4 does: not "where does this id live" but "does this line say WHICH
    capability, given that the id is in more than one".
    """
    by_path = capability_from_path(line, pos, rid)
    if by_path is not None:
        return by_path
    return nearest_capability(line, pos, rid)


def ambiguity_cause(rid: str, line: str, pos: int, own: str | None,
                    inventory: dict[str, set[str]]) -> str | None:
    """Clause 3a: the classified cause when `rid` is ambiguous and unqualified.

    Returns None when the id is owned by a single capability, or when a
    capability qualifier on the line says which one. Independent of clause 1a
    binding on purpose: an anchor token or a title fragment can bind the
    REFERENCE while saying nothing about which capability owns the id.
    """
    owners = [c for c, ids in inventory.items() if rid in ids]
    if len(owners) <= 1:
        return None
    if _qualifying_capability(rid, line, pos) is not None:
        return None
    return classify_ambiguous(line, pos, rid, own, inventory)


def binding_form(rid: str, line: str, pos: int, own: str | None,
                 inventory: dict[str, set[str]],
                 headings: dict[str, dict[str, str]]) -> str | None:
    """Which clause 1a form binds `rid` at `pos`, or None if none does.

    The single source of truth for "is this reference bound". C5 in this module
    and the census in ``census_req_citations.py`` both call it, so a reference
    cannot be one thing to the gate and another to the tool that measured the
    baseline the gate is checked against. An earlier pair of implementations
    disagreed on exactly one site — `wayfinder` L608, where a
    `<capability>/spec.md` path is a qualifier and only `capability_from_path`
    sees that — and a census that disagrees with its own gate is worse than
    either, because it moves the target the migration is checked against.
    """
    if any(h.lower() == rid for h in RE_REF_HASH.findall(line)):
        return "anchor"

    owners = [c for c, ids in inventory.items() if rid in ids]
    qualifier = _qualifying_capability(rid, line, pos)
    if len(owners) > 1 and qualifier is not None and rid in inventory.get(qualifier, set()):
        return "qualifier"

    cap_res, outcome = resolve_capability(rid, line, pos, own, inventory)
    if outcome == "resolved" and cap_res is not None:
        target = cap_res
    elif own is not None and rid in inventory.get(own, set()):
        target = own
    else:
        # `placeholder` (req-N) and `unresolved` ids are C4's domain. C5 judges
        # whether a real Requirement was bound; a reference that names no
        # Requirement at all is already C4's failure.
        return None

    title = headings.get(target, {}).get(rid, "")
    if any(frag in line for frag in word_aligned_fragments(title)):
        return "fragment"
    return None


def check(specs: list[Path]) -> tuple[list[tuple[Path, int, str, str]], dict[str, int]]:
    """Run C5 and C6 over the peer specs.

    Returns ``(c5_violations, summary)``. `summary` carries the judged total and
    the C6 breakdown so the report can never show a failure count without the
    denominator it was taken from.
    """
    inventory = anchor_inventory(specs)
    headings = heading_table(specs)

    violations: list[tuple[Path, int, str, str]] = []
    judged = 0
    bound = 0
    ambiguous = 0
    causes: dict[str, int] = {}
    forms: dict[str, int] = {"anchor": 0, "qualifier": 0, "fragment": 0}
    skipped = 0

    for path in specs:
        own = capability_of_spec(path)
        for _p, line_no, line in iter_lines([path]):
            for m in RE_REF_WORD.finditer(line):
                rid = f"req-{m.group(1)}"
                pos = m.start()
                judged += 1

                # --- clause 3a: an ambiguous id MUST carry a qualifier ---------
                # Judged independently of C5. An anchor token or a title fragment
                # can bind the REFERENCE while saying nothing about which
                # capability owns the id, so counting C6 only among unbound sites
                # would report a clean tree the moment migration bound everything
                # -- which is precisely when clause 3a still has something to say.
                cause = ambiguity_cause(rid, line, pos, own, inventory)
                if cause is not None:
                    ambiguous += 1
                    causes[cause] = causes.get(cause, 0) + 1

                form = binding_form(rid, line, pos, own, inventory, headings)
                if form is not None:
                    bound += 1
                    forms[form] += 1
                    continue

                # Not bound. Separate "no binding" from "no Requirement to bind":
                # an unresolvable id is C4's failure, and counting it as a C5
                # failure would inflate the denominator the summary reports.
                cap_res, outcome = resolve_capability(rid, line, pos, own, inventory)
                if outcome == "resolved" and cap_res is not None:
                    target: str = cap_res
                elif own is not None and rid in inventory.get(own, set()):
                    target = own
                else:
                    skipped += 1
                    continue

                violations.append((
                    path,
                    line_no,
                    line.strip()[:110],
                    f"C5 reference 'Req {m.group(1)}' is not bound to any "
                    f"Requirement of {target!r} (no title fragment, no anchor "
                    f"token, no capability qualifier)",
                ))

    summary = {
        "judged": judged,
        "bound": bound,
        "unbound": judged - bound - skipped,
        "skipped": skipped,
        "ambiguous": ambiguous,
        "form_anchor": forms["anchor"],
        "form_qualifier": forms["qualifier"],
        "form_fragment": forms["fragment"],
    }
    for key, n in sorted(causes.items()):
        summary[f"cause_{key}"] = n
    return violations, summary


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, ValueError):
            stream.reconfigure(encoding="utf-8", errors="replace")

    args = list(sys.argv[1:] if argv is None else argv)
    paths = collect_paths(args) if args else discover_paths()[0]
    specs = [p for p in paths if capability_of_spec(p)]

    if not specs:
        print("lint_req_gov_6_citation: ABORT — no capability spec file was "
              "recognised, so C5/C6 would pass vacuously.")
        return 1

    violations, s = check(specs)

    print("req-gov-6 C5 (title binding) / C6 (cross-capability ambiguity)")
    print(f"  judged    : {s['judged']} whole-Requirement reference(s)")
    print(f"  bound     : {s['bound']}  (anchor {s['form_anchor']}, "
          f"qualifier {s['form_qualifier']}, fragment {s['form_fragment']})")
    print(f"  unbound   : {s['unbound']}  <- C5 failures")
    print(f"  ambiguous : {s['ambiguous']}  <- C6, counted, NOT failed")
    causes = {k[len("cause_"):]: v for k, v in s.items() if k.startswith("cause_")}
    if causes:
        print("  ambiguous causes: " + ", ".join(f"{k}={v}" for k, v in sorted(causes.items())))
    if s["skipped"]:
        print(f"  skipped   : {s['skipped']} (placeholder / unresolvable id — C4's domain)")

    for path, line_no, text, msg in violations:
        rel = path.as_posix()
        print(f"\n  {rel}:{line_no}\n    {text}\n    -> {msg}")

    if violations:
        print(f"\nFAIL  C5 unbound whole-Requirement reference(s): "
              f"{len(violations)}")
        return 1
    print("\nPASS  every judged reference binds its Requirement and every "
          "ambiguous id was reported")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
