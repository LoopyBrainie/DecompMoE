"""Recount whole-Requirement citations under the corrected clause 1a predicate.

Two corrections over the plan's first draft.

1. The title-fragment form is WORD-ALIGNED and spans at least TWO heading words.
   "A contiguous substring of at least 8 characters of the heading" admits fragments that start
   mid-word: the nine-character substring "-Driven " of the heading "Five-Phase Time-Driven
   Schedule" occurs inside "`beta^param`-driven traversal" on the same line as a `Req 14`
   reference, so an unbound reference is reported bound. It also admits a single common noun as
   a complete binding: "Resurrection" alone would certify the heading "Dead Expert Splitting
   Resurrection Perturbation Per-Expert Contract". A fragment must therefore be a contiguous run
   of at least two complete words of the heading, starting and ending on word boundaries.

2. The capability-qualifier form is consulted for AMBIGUOUS ids, which is what clause 1a
   form (c) and clause 3a actually say. The first version of this tool resolved
   own-capability first and only then looked for a qualifier, so an ambiguous id that
   happens to exist in the owning capability was never qualifier-checked -- the inverse
   of clause 3a. That over-counted by 19 sites on the live tree.

Not a gate: the filename does not match run_gates.py's LINT_GLOB ("lint_*.py"), so it is
never discovered as one. It exists so that the census this change gates on is a function
of the corpus rather than of somebody's arithmetic.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

RE_ANCHOR = re.compile(r'<a id="([^"]+)"')
RE_HEADING = re.compile(r"^### Requirement:")
RE_REF_HASH = re.compile(r"#(req-[A-Za-z0-9_-]+)", re.IGNORECASE)
RE_REF_WORD = re.compile(r"\bReq\.?\s*(\d+)\b")

CAPABILITY_WORDS = (
    ("decompmoe-skeleton", "decompmoe-skeleton"),
    ("skeleton", "decompmoe-skeleton"),
    ("wayfinder", "wayfinder"),
    ("governance", "governance"),
)

FRAGMENT_MIN_CHARS = 8
FRAGMENT_MIN_WORDS = 2


def capability_of_spec(path: Path) -> str | None:
    parts = path.parts
    if len(parts) >= 4 and parts[-3] == "specs":
        return parts[-2]
    return None


def word_aligned_fragments(heading: str) -> list[str]:
    """Every contiguous run of >= 2 complete words of `heading`, length >= 8 chars.

    A run starts and ends on a word boundary, so "-Driven " is not producible,
    and it spans at least two words, so a single common noun cannot bind a
    reference on its own. "Resurrection" alone must not certify
    "Dead Expert Splitting Resurrection Perturbation Per-Expert Contract";
    "Perturbation Per-Expert" does.
    """
    words = re.findall(r"[A-Za-z0-9]+", heading)
    out: list[str] = []
    for i in range(len(words)):
        for j in range(i + FRAGMENT_MIN_WORDS, len(words) + 1):
            frag = " ".join(words[i:j])
            if len(frag) >= FRAGMENT_MIN_CHARS:
                out.append(frag)
    return out


def parse_requirements(path: Path) -> list[tuple[str, str, int]]:
    """(id, heading_text, start_line) for each Requirement in one spec."""
    lines = path.read_text(encoding="utf-8").splitlines()
    reqs: list[tuple[str, str, int]] = []
    pending_id: str | None = None
    for i, line in enumerate(lines, 1):
        m = RE_ANCHOR.search(line)
        if m:
            pending_id = m.group(1)
            continue
        if RE_HEADING.match(line):
            title = line.split(":", 1)[1].strip()
            if pending_id is not None:
                reqs.append((pending_id.lower(), title, i))
                pending_id = None
    return reqs


def capability_qualifier_before(line: str, pos: int, own: str | None,
                                inventory: dict[str, set[str]], window: int = 48) -> str | None:
    """Resolve a capability named before the reference on the same line."""
    lo = max(0, pos - window)
    prefix = line[lo:pos].lower()
    best: tuple[int, str] | None = None
    for word, cap in CAPABILITY_WORDS:
        idx = prefix.rfind(word)
        if idx < 0:
            continue
        if cap == own:
            continue
        dist = pos - (lo + idx + len(word))
        if best is None or dist < best[0]:
            best = (dist, cap)
    if best is None:
        return None
    return best[1]


def main(root: Path) -> int:
    spec_dir = root / "openspec" / "specs"
    specs = sorted(spec_dir.glob("*/spec.md"))
    parsed = {p: parse_requirements(p) for p in specs}
    inventory: dict[str, set[str]] = {
        capability_of_spec(p): {rid for rid, _, _ in reqs}
        for p, reqs in parsed.items()
    }
    headings: dict[tuple[str, str], str] = {}
    for p, reqs in parsed.items():
        cap = capability_of_spec(p)
        for rid, title, _ in reqs:
            headings[(cap, rid)] = title

    total = bound = ambiguous_reported = 0
    by_form = {"anchor": 0, "qualifier": 0, "fragment": 0}
    unbound: list[tuple[str, int, str, str, str]] = []

    for p in specs:
        cap = capability_of_spec(p)
        lines = p.read_text(encoding="utf-8").splitlines()
        for line_no, line in enumerate(lines, 1):
            for m in RE_REF_WORD.finditer(line):
                total += 1
                rid = f"req-{m.group(1)}"
                pos = m.start()

                # form (b): an #req-N anchor token anywhere on the line
                if any(h.lower() == rid for h in RE_REF_HASH.findall(line)):
                    bound += 1
                    by_form["anchor"] += 1
                    continue

                is_ambiguous = sum(1 for c in inventory if rid in inventory[c]) > 1
                qual = capability_qualifier_before(line, pos, cap, inventory)
                qual_ok = qual is not None and rid in inventory.get(qual, set())

                # form (c): clause 1a binds an AMBIGUOUS id by a capability
                # qualifier preceding it. Clause 3a is the reason: where one id
                # exists in more than one capability, the reference must say which.
                if is_ambiguous and qual_ok:
                    bound += 1
                    by_form["qualifier"] += 1
                    continue

                if is_ambiguous:
                    ambiguous_reported += 1

                own_has = cap is not None and rid in inventory.get(cap, set())
                if own_has:
                    target_cap = cap
                elif qual_ok:
                    target_cap = qual
                else:
                    unbound.append((cap or "?", line_no, rid, "unresolved",
                                    line.strip()[:110]))
                    continue

                # form (a): word-aligned title fragment
                title = headings.get((target_cap or "", rid), "")
                hit = next((f for f in word_aligned_fragments(title) if f in line), None)
                if hit is not None:
                    bound += 1
                    by_form["fragment"] += 1
                    continue

                unbound.append((cap or "?", line_no, rid, "unbound", line.strip()[:110]))

    print(f"total Req N references : {total}")
    print(f"bound                  : {bound}")
    print(f"  by #req-N anchor     : {by_form['anchor']}")
    print(f"  by capability qual   : {by_form['qualifier']}")
    print(f"  by title fragment    : {by_form['fragment']}")
    print(f"clause 3a ambiguities reported (C6, non-fatal) : {ambiguous_reported}")
    print(f"UNBOUND                : {len(unbound)}")
    print()
    per_cap: dict[str, list[tuple[int, str, str, str]]] = {}
    for cap, line_no, rid, why, text in unbound:
        per_cap.setdefault(cap, []).append((line_no, rid, why, text))
    for cap in sorted(per_cap):
        print(f"--- {cap}: {len(per_cap[cap])} ---")
        for line_no, rid, why, text in per_cap[cap]:
            print(f"  L{line_no:<5} {rid:<9} {why:<10} {text}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1] if len(sys.argv) > 1 else ".")))
