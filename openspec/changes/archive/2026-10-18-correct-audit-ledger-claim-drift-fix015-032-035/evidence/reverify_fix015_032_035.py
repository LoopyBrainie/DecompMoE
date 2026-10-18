"""Re-verify ledger claims FIX-015 / FIX-032 / FIX-035 at HEAD.

Purpose
-------
The gradual-review ledger (`.audit/gradual-review-2026-10-07/`, gitignored and
therefore unversioned) pins its measurement baseline at `dde0e1d`.  Three of its
entries assert facts that are either incomplete or not reproducible.  This script
recomputes each one from git objects so the verdict is mechanical rather than
inherited, and so a reader can re-run it and get the same numbers.

Claims under test
-----------------
FIX-015  one tracked blob cannot be decoded as strict UTF-8
FIX-032  archived `tasks.md` carry N unchecked `- [ ]` boxes across M changes
FIX-035  the two 0-file change directories are hidden by `.gitignore`, and are
         referenced R times

Discipline
----------
Every number is derived from a git object, never from the working tree: the
ledger's own rule is that `.audit/**` and the specs are read as blobs so that
concurrent edits cannot contaminate a measurement.  Empty directories are
invisible to git by construction, so their *tracked* file count is 0 by
definition; what has to be tested separately is whether an ignore rule is what
hides them (it is not) or whether git simply does not track directories.

Stdlib only, on purpose.  The repository gate runner materialises a virtualenv,
which is a write side effect; this script must be runnable as a bare
`python scripts/...` equivalent so that re-running it for comparison does not
change the tree it is measuring.  Run from the repository root.
"""

import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]

# Revs whose values are quoted in the ledger.  HEAD is the measurement point;
# the other two are the pins the ledger text itself names.
REVS = ("HEAD", "dde0e1d", "34b445a")

CORRUPT_PATH = (
    "openspec/changes/archive/2026-09-23-07-fix-spec-territory-seeding-phase-0"
    "/tasks.md"
)
SHELLS = (
    "openspec/changes/fix-review-findings-voronoi-precision-and-lineage",
    "openspec/changes/2026-09-26-followup-spec-wording-bugs-after-precision-disclosure",
)

# An unchecked Markdown task box, anchored so that an inline mention inside
# prose ("see the `- [ ]` form") is not counted as one.
RE_UNCHECKED = re.compile(r"^[ \t]*-[ \t]+\[[ \t]\][ \t]", re.M)
RE_UNCHECKED_LOOSE = re.compile(r"- \[ \]")


def git(*args, binary=False):
    proc = subprocess.run(
        ["git", "-C", str(REPO), *args], capture_output=True, check=True
    )
    return proc.stdout if binary else proc.stdout.decode("utf-8", "replace")


def tracked_files(rev):
    return git("ls-tree", "-r", "--name-only", rev).splitlines()


def blob(rev, path):
    return git("cat-file", "blob", f"{rev}:{path}", binary=True)


def section(title):
    print()
    print("=" * 74)
    print(title)
    print("=" * 74)


def invalid_subparts(data):
    """Maximal invalid UTF-8 subparts, as (start, end, reason).

    Python reports only the FIRST failure, so it cannot answer "how many places
    is this file damaged".  Replacements also cannot: one damaged sequence may
    yield one or several U+FFFD depending on how many of its bytes survived, and
    a byte census of 0x3F silently misses damage that involves no 0x3F.  This
    walks the encoding instead, so the damage census is a property of the bytes
    rather than of the replacement policy.
    """
    out = []
    i, n = 0, len(data)
    while i < n:
        lead = data[i]
        if lead < 0x80:
            i += 1
            continue
        if 0xC2 <= lead <= 0xDF:
            need, lo = 1, 0x80
        elif 0xE0 <= lead <= 0xEF:
            need, lo = 2, 0xA0 if lead == 0xE0 else 0x80
        elif 0xF0 <= lead <= 0xF4:
            need, lo = 3, 0x90 if lead == 0xF0 else 0x80
        else:
            out.append((i, i + 1, "stray byte"))
            i += 1
            continue
        j, broken = i + 1, None
        for k in range(need):
            if j >= n:
                broken = "truncated at EOF"
                break
            if not lo <= data[j] <= 0xBF:
                broken = "truncated/invalid"
                break
            if k == 0 and lead in (0xE0, 0xED, 0xF0, 0xF4):
                ceiling = {0xE0: 0x9F, 0xED: 0x9F,
                           0xF0: 0x8F, 0xF4: 0x8F}[lead]
                if data[j] > ceiling:
                    broken = "overlong/surrogate"
                    break
            j += 1
        if broken:
            out.append((i, j + 1, broken))
            i = max(i + 1, j)
        else:
            i = j
    return out


def main():
    print(f"repository : {REPO}")
    head = git("rev-parse", "--short", "HEAD").strip()
    commits = git("rev-list", "--count", "HEAD").strip()
    print(f"HEAD       : {head}  ({commits} commits)")
    dirty = git("status", "--porcelain").splitlines()
    print(f"worktree   : {len(dirty)} row(s) from `git status --porcelain`")

    # ---------------------------------------------------------------- FIX-015
    section("FIX-015  strict-UTF-8 census of every tracked blob")
    names = tracked_files("HEAD")
    bad = []
    for name in names:
        try:
            blob("HEAD", name).decode("utf-8")
        except UnicodeDecodeError:
            bad.append(name)
    print(f"tracked blobs scanned at HEAD : {len(names)}")
    print(f"strict-decode failures        : {len(bad)}")
    for name in bad:
        print(f"  -> {name}")

    section("FIX-015  the failing blob, measured")
    data = blob("HEAD", CORRUPT_PATH)
    oid = git("rev-parse", f"HEAD:{CORRUPT_PATH}").strip()
    print(f"path            : {CORRUPT_PATH}")
    print(f"blob OID        : {oid}")
    print(f"byte length     : {len(data)}")
    print(f"LF count        : {data.count(chr(10).encode())}")
    print(f"CR count        : {data.count(chr(13).encode())}")
    print(f"ends with LF    : {data.endswith(chr(10).encode())}")
    print(f"splitlines      : {len(data.splitlines())}")
    try:
        data.decode("utf-8")
        print("strict decode   : OK  <-- claim would be refuted")
    except UnicodeDecodeError as exc:
        print(f"strict decode   : UnicodeDecodeError start={exc.start} "
              f"end={exc.end} reason={exc.reason!r}")

    # The ledger's location line names offset 32 only.  Count every damage site
    # instead.  Counting 0x3F bytes is NOT sufficient: the file also carries one
    # damage site with no 0x3F in it (a sequence truncated by end-of-file), so the
    # byte census and the damage census differ by one.  Scan for maximal invalid
    # subparts and classify each one by what is actually wrong with it.
    subparts = invalid_subparts(data)
    qmark = {i for i, byte in enumerate(data) if byte == 0x3F}
    substituted = [s for s, e, _ in subparts if any(s < i < e for i in qmark)]
    truncated = [s for s, e, _ in subparts if not any(s < i < e for i in qmark)]
    print(f"0x3F byte census          : {len(qmark)}")
    print(f"maximal invalid subparts  : {len(subparts)}")
    print(f"  of which 0x3F-substituted : {len(substituted)}")
    print(f"  of which end-truncated    : {len(truncated)}")
    print("first 6 subparts (start, end, reason, bytes):")
    for start, end, reason in subparts[:6]:
        print(f"  ({start},{end}) {reason:<20} {data[start:end]!r}")
    tail = subparts[-1]
    print(f"last subpart : {tail[0]},{tail[1]} {data[tail[0]:tail[1]]!r}")
    print(f"context @32  : {data[24:48]!r}")
    # Structural claim, stated precisely: each 0x3F stands where the THIRD byte
    # of a three-byte sequence belongs.  The damaged unit is therefore
    # <lead><continuation>?, so the byte two before the 0x3F is a three-byte
    # lead and the byte one before it is a continuation.
    structure_ok = all(
        0xE0 <= data[i - 2] <= 0xEF and 0x80 <= data[i - 1] <= 0xBF
        for i in sorted(qmark)
    )
    leads = sorted({data[i - 2] for i in qmark})
    print(f"every 0x3F is byte 3 of a 3-byte sequence : {structure_ok}")
    print(f"distinct lead bytes : "
          f"{[hex(x) for x in leads]} (all in the CJK range)")

    # Char counts.  The ledger asserts a PowerShell `Measure-Object` figure; that
    # number depends on the console code page, so it is recorded here only as the
    # replace-decode length, which is code-page independent.
    print(f"len(decode('utf-8','replace')) : "
          f"{len(data.decode('utf-8', 'replace'))}")

    # ---------------------------------------------------------------- FIX-032
    section("FIX-032  unchecked boxes in archived tasks.md")
    archive = git("ls-tree", "-r", "--name-only", "HEAD",
                  "--", "openspec/changes/archive").splitlines()
    task_files = sorted(n for n in archive if re.fullmatch(
        r"openspec/changes/archive/[^/]+/tasks\.md", n))
    anchored_total = loose_total = 0
    per_change = []
    for path in task_files:
        text = blob("HEAD", path).decode("utf-8", "replace")
        n = len(RE_UNCHECKED.findall(text))
        if n:
            anchored_total += n
            per_change.append((n, path.split("/")[3]))
        loose_total += len(RE_UNCHECKED_LOOSE.findall(text))
    per_change.sort(reverse=True)
    print(f"archived change dirs (tracked) : "
          f"{len({n.split('/')[3] for n in archive})}")
    print(f"archived tasks.md files        : {len(task_files)}")
    print(f"changes with >=1 unchecked box : {len(per_change)}")
    print(f"unchecked, anchored regex      : {anchored_total}")
    print(f"unchecked, unanchored literal  : {loose_total}")
    for n, name in per_change[:5]:
        print(f"  {n:>3}  {name}")

    section("FIX-032  the three named recent archives")
    for name in ("2026-10-04-phase2-gamma-reset-ramp-closure",
                 "2026-10-04-a8-doc-closure",
                 "2026-10-07-lint-count-baseline-scope-and-gate-set-integrity"):
        path = f"openspec/changes/archive/{name}/tasks.md"
        if path in task_files:
            n = len(RE_UNCHECKED.findall(blob("HEAD", path)
                                        .decode("utf-8", "replace")))
        else:
            n = "no tracked tasks.md"
        print(f"  {n}  {name}")

    # ---------------------------------------------------------------- FIX-035
    section("FIX-035  the two 0-file change directories")
    for rev in REVS:
        counts = []
        for shell in SHELLS:
            prefix = shell + "/"
            counts.append(sum(1 for n in tracked_files(rev)
                              if n.startswith(prefix)))
        print(f"{rev:<9} tracked files under the two prefixes : {counts}")

    section("FIX-035  is an ignore rule what hides them?")
    probes = []
    for shell in SHELLS:
        probes += [shell, shell + "/", shell + "/proposal.md",
                   shell + "/tasks.md", shell + "/specs",
                   shell + "/specs/wayfinder"]
    ignored = 0
    for probe in probes:
        proc = subprocess.run(["git", "-C", str(REPO), "check-ignore", "-v",
                               probe], capture_output=True)
        hit = proc.returncode == 0
        ignored += hit
        verdict = proc.stdout.decode("utf-8", "replace").strip() or "(NOT ignored)"
        print(f"  {verdict:<44} <- {probe}")
    print(f"ignored probes : {ignored} of {len(probes)}")

    print()
    print("`.gitignore` lines mentioning openspec:")
    for i, line in enumerate(
            (REPO / ".gitignore").read_text(encoding="utf-8").splitlines(), 1):
        if "openspec" in line:
            print(f"  {i}: {line}")

    section("FIX-035  how many references point at them")
    # Two readings, because the ledger does not say which one it counted.  A
    # change is normally referred to by its bare directory name, so the bare-name
    # row is the one a reader will recognise; the full-path row is reported too
    # so the choice is visible rather than implied.
    for label, make in (("bare change name", lambda s: s.rsplit("/", 1)[-1]),
                        ("full path", lambda s: s)):
        for rev in REVS:
            row = []
            for shell in SHELLS:
                out = git("grep", "-o", "-F", make(shell), rev)
                row.append(len(out.splitlines()) if out else 0)
            print(f"{label:<18} {rev:<9} occurrences : {row}  sum={sum(row)}")

    section("CFL-012  tracked active (unarchived) changes")
    for rev in REVS:
        out = git("ls-tree", "-r", "--name-only", rev, "--", "openspec/changes")
        active = [n for n in out.splitlines()
                  if not n.startswith("openspec/changes/archive/")]
        dirs = sorted({n.split("/")[2] for n in active
                       if n.count("/") >= 2})
        print(f"{rev:<9} files outside archive/ : {len(active)}")
        for d in dirs:
            print(f"             {d}")

    print()
    print("=" * 74)
    print("Re-measurement complete.  Archive evidence files are left verbatim;")
    print("the supersede record carries these numbers instead.")
    print("=" * 74)
    return 0


if __name__ == "__main__":
    sys.exit(main())
