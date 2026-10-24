"""Census of whole-Requirement citations: the number the migration is measured against.

This tool exists so that the baseline a change gates on is an OUTPUT of a stated
predicate rather than somebody's arithmetic. It is NOT a gate: the filename does
not match `run_gates.py`'s `LINT_GLOB` ("lint_*.py"), so it is never discovered as
one.

Every binding decision is delegated to `scripts/lint_req_gov_6_citation.py` --
`binding_form` and `ambiguity_cause`. That delegation is the point. An earlier
version of this file carried its own copy of the rule, and the two disagreed on
exactly one site: a `**Source:**` line in `openspec/specs/wayfinder/spec.md`
(inside `req-35`) where a `<capability>/spec.md` path is a qualifier that only the
gate's `capability_from_path` sees. A census that disagrees with its own gate is
worse than either, because it silently moves the target the migration is then
held to.

Three defects in the underlying predicate were each found by running it rather
than reading it, and each moved the count by a factor:

  * an unaligned fragment accepted the nine-character substring "-Driven " of
    "Five-Phase Time-Driven Schedule" from inside "`beta^param`-driven traversal"
  * a single common noun ("Resurrection") certified a four-word heading
  * the capability qualifier was consulted only when the id was ABSENT from the
    owning capability -- the inverse of clause 3a, which requires the qualifier
    precisely when the id exists in more than one capability

Counting alone never surfaces any of them; a tool that reads like a definition
and behaves like a different one does.
"""
from __future__ import annotations

import contextlib
import importlib.util
import sys
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(_SCRIPTS_DIR))

import lint_req_gov_6_citation as L  # noqa: E402
from lint_no_line_pointers import (  # noqa: E402
    RE_REF_WORD,
    anchor_inventory,
    capability_of_spec,
    discover_paths,
    resolve_capability,
)

# The C7 / C8 / C9 checks live in `scripts/lint_req_citation_form.py`, and the
# census counts them through THAT script's own check functions: a second copy
# of the rules here could disagree with the gate that fails them, and a census
# that disagrees with its own gate silently moves the target the migration is
# held to. The module is loaded BY PATH, the way this repository's own lint
# tests load a script that is not an importable package member, because a
# bare `import` of a sibling script is a resolution the type checker cannot
# be relied on to see.
_FORM_SPEC = importlib.util.spec_from_file_location(
    "_lint_req_citation_form", _SCRIPTS_DIR / "lint_req_citation_form.py"
)
if _FORM_SPEC is None or _FORM_SPEC.loader is None:
    raise SystemExit("cannot load scripts/lint_req_citation_form.py")
F = importlib.util.module_from_spec(_FORM_SPEC)
_FORM_SPEC.loader.exec_module(F)


def main(root: Path) -> int:
    scanned, _excluded = discover_paths()
    specs = [p for p in scanned if capability_of_spec(p)]
    inventory = anchor_inventory(specs)
    headings = L.heading_table(specs)

    total = bound = skipped = ambiguous = 0
    unbound: list[tuple[str, int, str, str, str]] = []

    for p in specs:
        own = capability_of_spec(p)
        for line_no, line in enumerate(
            p.read_text(encoding="utf-8").splitlines(), 1
        ):
            for m in RE_REF_WORD.finditer(line):
                total += 1
                rid = f"req-{m.group(1)}"
                pos = m.start()

                # Clause 3a is judged independently of clause 1a: an anchor token
                # or a title fragment can bind the REFERENCE while saying nothing
                # about which capability owns the id. Counting ambiguity only
                # among unbound sites reports a clean tree exactly when migration
                # bound everything, which is the moment it matters least.
                if L.ambiguity_cause(rid, line, pos, own, inventory) is not None:
                    ambiguous += 1

                form = L.binding_form(rid, line, pos, own, inventory, headings)
                if form is not None:
                    bound += 1
                    continue

                # Not bound. Distinguish "no binding" from "no Requirement to
                # bind" the same way the gate does, so the two report one number.
                target = _resolvable_target(rid, line, pos, own, inventory)
                if target is None:
                    skipped += 1
                    continue

                unbound.append((own or "?", line_no, rid, "unbound",
                                line.strip()[:110]))

    # The three new check classes are counted over the SAME path set the gate
    # scans (`SCAN_ROOTS` x `SCAN_SUFFIX`), and through the gate's own
    # predicates, so the census and the gate cannot disagree about how many
    # there are. The census counts them; the gate fails them.
    c7 = F.check_c7(scanned)
    c8 = F.check_c8(scanned, inventory)
    c9 = F.check_c9(scanned)

    report = [
        f"total Req N references : {total}",
        f"bound                  : {bound}",
        f"UNBOUND                : {len(unbound)}",
        f"skipped (C4's domain)  : {skipped}",
        f"clause 3a ambiguities  : {ambiguous}  (C6, counted, NOT failed)",
        f"C7 non-permitted forms : {len(c7)}  (C7, counted, NOT failed)",
        f"C8 qualifier drops     : {len(c8)}  (C8, counted, NOT failed)",
        f"C9 stale source quote  : {len(c9)}  (C9, counted, NOT failed)",
        "",
    ]
    per_cap: dict[str, list[tuple[int, str, str, str]]] = {}
    for cap, line_no, rid, why, text in unbound:
        per_cap.setdefault(cap, []).append((line_no, rid, why, text))
    for cap in sorted(per_cap):
        report.append(f"--- {cap}: {len(per_cap[cap])} ---")
        for line_no, rid, why, text in per_cap[cap]:
            report.append(f"  L{line_no:<5} {rid:<9} {why:<10} {text}")
    _emit(report)
    return 0


def _emit(lines: list[str]) -> None:
    """Write the census report as one unit, preferring UTF-8.

    A GBK console cannot encode `²` (U+00B2). The default stdout encoding
    therefore raises `UnicodeEncodeError` partway through the report, so the
    process exits non-zero with the baseline numbers printed but the
    per-capability list truncated -- which every CI reads as a failure of the
    census itself, and which makes the count untrustworthy.

    The offending characters are the ones a cp936 codec lacks, not the
    set-minus sign a reader might guess: `²` (U+00B2) and `−` (U+2212) both
    fail, while `∧` (U+2227), `·` (U+00B7) and `…` (U+2026) all encode
    cleanly. Name the real one or the next reader debugs the wrong glyph.

    UTF-8 is the fix; `errors="replace"` is not. Replacing would mangle the
    text silently, trading a loud failure for a quiet wrong answer. The
    fallback exists only for a stream that refuses UTF-8 outright -- and it
    cannot be a pre-flight probe, because after `reconfigure` the stream
    reports `encoding == "utf-8"` and any probe would trivially succeed.
    The real signal is the write itself failing.
    """
    with contextlib.suppress(AttributeError, ValueError, OSError):
        sys.stdout.reconfigure(  # type: ignore[attr-defined]
            encoding="utf-8"
        )
    text = "\n".join(lines) + "\n"
    try:
        sys.stdout.write(text)
    except UnicodeEncodeError:
        sys.stdout.reconfigure(  # type: ignore[attr-defined]
            encoding="utf-8", errors="replace"
        )
        sys.stdout.write(text)


def _resolvable_target(rid: str, line: str, pos: int, own: str | None,
                       inventory: dict[str, set[str]]) -> str | None:
    """Which capability's Requirement this reference names, or None if none."""
    cap, outcome = resolve_capability(rid, line, pos, own, inventory)
    if outcome == "resolved" and cap is not None:
        return cap
    if own is not None and rid in inventory.get(own, set()):
        return own
    return None


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1] if len(sys.argv) > 1 else ".")))
