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

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import lint_req_gov_6_citation as L
from lint_no_line_pointers import (
    RE_REF_WORD,
    anchor_inventory,
    capability_of_spec,
    discover_paths,
    resolve_capability,
)


def main(root: Path) -> int:
    specs = [p for p in discover_paths()[0] if capability_of_spec(p)]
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

    print(f"total Req N references : {total}")
    print(f"bound                  : {bound}")
    print(f"UNBOUND                : {len(unbound)}")
    print(f"skipped (C4's domain)  : {skipped}")
    print(f"clause 3a ambiguities  : {ambiguous}  (C6, counted, NOT failed)")
    print()
    per_cap: dict[str, list[tuple[int, str, str, str]]] = {}
    for cap, line_no, rid, why, text in unbound:
        per_cap.setdefault(cap, []).append((line_no, rid, why, text))
    for cap in sorted(per_cap):
        print(f"--- {cap}: {len(per_cap[cap])} ---")
        for line_no, rid, why, text in per_cap[cap]:
            print(f"  L{line_no:<5} {rid:<9} {why:<10} {text}")
    return 0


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
