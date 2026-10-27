#!/usr/bin/env python3
"""Rebuild the pin->HEAD drift table used by `.audit/.../lists/*.md`'s `基线` field.

COPY of `openspec/changes/archive/2026-10-03-fix-a6-audit-ledger-accuracy-and-
rebaseline/evidence/build_pin_drift.py`, adapted by change
`2026-10-25-audit-reverification-ledger-and-ud-bucket-closure`:

  * the default head is this change's measurement head (`eda3d4e`) instead of
    the audit's freeze point -- the self-check baseline below stays frozen, so
    moving the default cannot turn the fidelity contract into a comparison
    against itself;
  * the repo root is found by `.git/` + `openspec/specs/` instead of
    `openspec/` + `.audit/`, because `.audit/` is gitignored (`.gitignore:37`)
    and absent from a fresh clone -- a tracked tool that only runs on the
    machine it was written on is not a deliverable;
  * an IN-REPO reference table (`--self-check-reference`) makes the fidelity
    contract executable here: the original `_pin_drift.json` lives on the audit
    author's machine, so `--self-check` can only report SKIPPED off it;
  * style brought up to the repository's current convention (f-strings,
    `open()`, explicit `raise AssertionError` instead of bare `assert`) -- the
    archived original predates it.

FIDELITY CONTRACT
-----------------
`--self-check` rebuilds the table for the audit's own freeze
(`pin=6593a06, head=188b9fb`) and asserts key-by-key equality with the original
`_pin_drift.json`. If the two disagree, STOP and explain -- never edit the
original table to match this generator.

`--self-check-reference` does the same against the committed reference table
(`pin=6593a06, head=95718cf`), which IS in this repository.

RECORDED SEMANTICS (reverse-engineered from the original table, then confirmed
hunk-by-hunk against `git diff -U0`):
  * one `git diff -U0 <pin> <head>` is parsed as a whole (default rename detection)
  * each `diff --git a/A b/B` header registers BOTH `A` and `B` as keys
  * each `@@ -a[,n] +b[,m] @@` yields the interval `[b, b + m - 1]`, clamped so
    `hi >= lo`  -->  a pure deletion (`m == 0`, `b == 0`) records `[0, 0]`, and
    `@@ -337 +340,0 @@` records `[340, 340]`
  * per-hunk intervals are NOT merged (adjacent `[166,167]` and `[168,168]` stay
    separate), and a file with no hunk at all records `[]`
  * scope is the unfiltered diff file set; `.audit/` is gitignored so it cannot
    appear

KEY ORDER IS NOT SIGNIFICANT. The self-check compares parsed objects, never raw
bytes, because the original's key order follows git's diff emission order rather
than any sort.

DISAGGREGATED VIEWS
-------------------
`drift` is deliberately LEGACY-COMPATIBLE (insertions folded in, deletions
clamped) so that the `基线` field keeps its existing definition -- the audit
decided NOT to redefine that 口径 this round. `inserted` and `modified` are the
disaggregated views, recorded as data for the next round's decision; they do
not change what gets written.
"""

import argparse
import json
import os
import re
import subprocess
import sys


def _repo_root(start):
    """Walk up until a directory holds both `.git/` and `openspec/specs/`.

    Depth-relative `../..` counting breaks when `openspec archive` moves this
    change one level deeper. Locate the root structurally instead.
    """
    path = os.path.abspath(start)
    while True:
        if (os.path.isdir(os.path.join(path, ".git"))
                and os.path.isdir(os.path.join(path, "openspec", "specs"))):
            return path
        parent = os.path.dirname(path)
        if parent == path:
            raise RuntimeError(f"repo root not found above {start}")
        path = parent


REPO = _repo_root(os.path.dirname(os.path.abspath(__file__)))

HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
DIFF_HEADER = re.compile(r"^diff --git a/(.+?) b/(.+)$")

AUDIT_PIN = "6593a06"
AUDIT_HEAD = "188b9fb"

#: The head this change measures at. The self-check baseline above stays frozen
#: at the audit's own freeze point -- moving it would turn the fidelity
#: contract into a comparison against itself.
DEFAULT_HEAD = "eda3d4e"

ORIGINAL_TABLE = (
    "C:/Users/LamKo/.claude/projects/D--myProject-DecompMoE/"
    "a553f54e-8635-46b2-a435-55d871698d88/audit/_pin_drift.json"
)

#: An IN-REPO reference table, tracked by
#: archive/2026-10-03-fix-a6-audit-ledger-accuracy-and-rebaseline/evidence/.
#: The original table above lives on the audit author's machine and cannot be
#: read here, so `--self-check` can only report SKIPPED on this machine; this
#: table makes the same fidelity contract executable against a committed
#: artifact instead of an off-machine path.
REFERENCE_HEAD = "95718cfa0b7e417935d2fbdd873eb7fec06ebb9b"
REFERENCE_TABLE = (
    "openspec/changes/archive/2026-10-03-fix-a6-audit-ledger-accuracy-and-"
    "rebaseline/evidence/pin_drift_95718cf.json"
)


def _read_json(path):
    """Read a JSON artifact, turning a missing or malformed file into a
    message that names the file instead of a bare OSError/ValueError."""
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except OSError as exc:
        raise RuntimeError(f"cannot read {path}: {exc}") from exc
    except ValueError as exc:
        raise RuntimeError(f"{path} is not valid JSON: {exc}") from exc


def _write_json(path, table):
    """Write a JSON artifact with LF endings (the repository's own whitespace
    gate rejects CRLF), reporting a write failure in terms of the path."""
    try:
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(table, ensure_ascii=False, indent=1, sort_keys=True))
            handle.write("\n")
    except OSError as exc:
        raise RuntimeError(f"cannot write {path}: {exc}") from exc


def git(*args):
    out = subprocess.run(
        ["git"] + list(args), cwd=REPO, capture_output=True, check=True
    )
    return out.stdout.decode("utf-8", "replace")


def _count(group):
    """Parse a hunk count. The regex guarantees digits, so a failure here means
    the diff format changed under us -- say so instead of raising `ValueError`
    from deep inside the parser."""
    if group is None:
        return 1
    try:
        return int(group)
    except ValueError as exc:
        raise ValueError(f"unparsable hunk count {group!r}") from exc


def build(pin, head):
    """Return {pin, head, commits, drift, inserted, modified}."""
    diff = git("diff", "-U0", pin, head)
    drift = {}
    inserted = {}
    modified = {}

    def key(path):
        for table in (drift, inserted, modified):
            if path not in table:
                table[path] = []

    current = []
    for line in diff.splitlines():
        header = DIFF_HEADER.match(line)
        if header:
            old_path, new_path = header.group(1), header.group(2)
            # a rename contributes both sides; an ordinary file contributes its
            # single path once (appending twice would duplicate every interval)
            current = [old_path] if old_path == new_path else [old_path, new_path]
            for path in current:
                key(path)
            continue
        hunk = HUNK.match(line)
        if hunk and current:
            new_start = int(hunk.group(3))
            old_count = _count(hunk.group(2))
            new_count = _count(hunk.group(4))
            lo = new_start
            hi = max(new_start + new_count - 1, new_start)
            pure_insert = old_count == 0
            pure_delete = new_count == 0
            for path in current:
                # legacy-compatible: every hunk contributes, clamped
                drift[path].append([lo, hi])
                if pure_insert:
                    inserted[path].append([lo, hi])
                elif not pure_delete:
                    modified[path].append([lo, hi])

    def normalise(table):
        return {k: sorted(v) for k, v in sorted(table.items())}

    # newest-first, abbreviated -- matches the original table's `commits` field
    commits = git("rev-list", "--abbrev-commit", f"{pin}..{head}").split()
    return {
        "pin": pin,
        "head": head,
        "commits": commits,
        "drift": normalise(drift),
        "inserted": normalise(inserted),
        "modified": normalise(modified),
    }


def assert_schema(table):
    """Structure is asserted, never eyeballed."""
    if set(table) != {"pin", "head", "commits", "drift", "inserted", "modified"}:
        raise AssertionError(f"unexpected top-level keys: {sorted(table)!r}")
    if not isinstance(table["commits"], list):
        raise AssertionError("commits is not a list")
    for name in ("drift", "inserted", "modified"):
        for path, intervals in table[name].items():
            if not (isinstance(path, str) and path):
                raise AssertionError(f"bad path in {name}: {path!r}")
            for interval in intervals:
                if not (
                    isinstance(interval, list)
                    and len(interval) == 2
                    and all(isinstance(v, int) for v in interval)
                ):
                    raise AssertionError(f"bad interval in {name}: {interval!r}")
                if interval[1] < interval[0]:
                    raise AssertionError(f"inverted interval {interval!r}")


def _compare(original, mine):
    """Return the list of differences between two tables, key by key."""
    problems = []
    if original.get("pin") != mine["pin"]:
        problems.append(f"pin: original={original.get('pin')!r} mine={mine['pin']!r}")
    if original.get("head") != mine["head"]:
        problems.append(f"head: original={original.get('head')!r} mine={mine['head']!r}")
    if list(original.get("commits", [])) != mine["commits"]:
        problems.append(
            f"commits differ: original={len(original.get('commits', []))} "
            f"mine={len(mine['commits'])}"
        )
    for name in ("drift", "inserted", "modified"):
        o_table = original.get(name, {})
        m_table = mine[name]
        for path in sorted(set(o_table) | set(m_table)):
            want = [list(v) for v in o_table.get(path, [])]
            got = m_table.get(path)
            if got is None:
                problems.append(f"{name}[{path}]: missing in mine (original={want!r})")
            elif [list(v) for v in want] != [list(v) for v in got]:
                problems.append(f"{name}[{path}]: original={want!r} mine={got!r}")
    return problems


def self_check():
    """Fidelity against the audit's original table (off-machine)."""
    if not os.path.exists(ORIGINAL_TABLE):
        print(f"SELF-CHECK SKIPPED: original table not found at {ORIGINAL_TABLE}")
        return 0
    original = _read_json(ORIGINAL_TABLE)
    mine = build(AUDIT_PIN, AUDIT_HEAD)
    assert_schema(mine)

    problems = _compare(original, mine)
    if problems:
        print(f"SELF-CHECK FAILED: {len(problems)} problem(s)")
        for line in problems[:40]:
            print(f"  {line}")
        return 1
    print(
        "SELF-CHECK PASSED: drift identical to the original table "
        f"({len(mine['drift'])} files, "
        f"{sum(len(v) for v in mine['drift'].values())} intervals)"
    )
    return 0


def reference_check():
    """Fidelity against the IN-REPO reference table (executable here)."""
    path = os.path.join(REPO, REFERENCE_TABLE)
    if not os.path.exists(path):
        print(f"REFERENCE CHECK SKIPPED: {REFERENCE_TABLE} not found")
        return 0
    original = _read_json(path)
    mine = build(AUDIT_PIN, REFERENCE_HEAD)
    assert_schema(mine)

    problems = _compare(original, mine)
    if problems:
        print(f"REFERENCE CHECK FAILED: {len(problems)} problem(s)")
        for line in problems[:40]:
            print(f"  {line}")
        return 1
    print(
        "REFERENCE CHECK PASSED: rebuild is key-by-key identical to the "
        f"committed reference table ({REFERENCE_TABLE})"
    )
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pin", default=AUDIT_PIN)
    parser.add_argument("--head", default=DEFAULT_HEAD)
    parser.add_argument("--out", default=None)
    parser.add_argument("--self-check", action="store_true")
    parser.add_argument("--self-check-reference", action="store_true")
    args = parser.parse_args()

    if args.self_check:
        return self_check()

    if args.self_check_reference:
        return reference_check()

    head = args.head
    print(f"pin  = {args.pin}")
    print(f"head = {head}")
    table = build(args.pin, head)
    assert_schema(table)
    out = args.out or os.path.join(
        os.path.dirname(__file__), f"pin_drift_{head[:7]}.json"
    )
    _write_json(out, table)
    inserted_files = sum(1 for v in table["inserted"].values() if v)
    print(f"wrote {out}")
    print(
        f"  files={len(table['drift'])}  "
        f"drift_intervals={sum(len(v) for v in table['drift'].values())}  "
        f"inserted_intervals={sum(len(v) for v in table['inserted'].values())} "
        f"(in {inserted_files} files)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
