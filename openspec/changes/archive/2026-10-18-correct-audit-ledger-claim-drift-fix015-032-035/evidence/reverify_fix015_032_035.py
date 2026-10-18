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


def _find_repo() -> Path:
    """Locate the repository root by walking up to a marker.

    Deliberately NOT `parents[N]`.  This file moved one directory deeper when
    its change was archived (`openspec/changes/<name>/` ->
    `openspec/changes/archive/<name>/`), which silently repointed a positional
    `parents[4]` from the repository root to `openspec/` and made the archived
    script fail on its first git call.  A positional derivation is only correct
    for the exact directory depth it was written at; a marker search is correct
    wherever the file ends up.  This is the same trap `00-provenance.md` §9
    records for lint-script copies.
    """
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / ".git").exists() and (parent / "openspec" / "specs").is_dir():
            return parent
    raise RuntimeError(f"repository root not found above {here}")


REPO = _find_repo()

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


def _git_bytes(*args) -> bytes:
    proc = subprocess.run(
        ["git", "-C", str(REPO), *args], capture_output=True, check=True
    )
    return proc.stdout


def git(*args) -> str:
    return _git_bytes(*args).decode("utf-8", "replace")


def tracked_files(rev: str) -> list[str]:
    return git("ls-tree", "-r", "--name-only", rev).splitlines()


def blob(rev: str, path: str) -> bytes:
    return _git_bytes("cat-file", "blob", f"{rev}:{path}")


def section(title):
    print()
    print("=" * 74)
    print(title)
    print("=" * 74)


# Byte sequences the repository corpus does NOT contain, so the corpus-level
# cross-check in main() cannot exercise these branches.  Expected counts are
# pinned per Unicode 15 Table 3-7 maximal-subpart semantics and were each
# confirmed against CPython's replacement count (the one exception, a legal
# U+FFFD, decodes to a real character rather than a replacement).
#
# Without this table the scanner is only correct on inputs that happen to occur
# here: measured, seven mutations to the lead-byte dispatch and to the reported
# range all left the verdict on the damaged file unchanged, because that file's
# leads are all E0..EF and the corpus contains no surrogate, no overlong and no
# C0/C1/F5..FF byte.  The corpus cross-check catches false positives on data
# that exists; only this table covers branches whose data does not exist.
SELFTEST = (
    (b"\xe0\xa0\x80", 0),          # legal U+0800
    (b"\xe0\x80\x80", 3),          # overlong: E0 requires A0..BF first
    (b"\xed\x9f\xbf", 0),          # legal U+D7FF
    (b"\xed\xa0\xbf", 3),          # surrogate: ED requires 80..9F first
    (b"\xf0\x90\x80\x80", 0),      # legal U+10000
    (b"\xf4\x8f\xbf\xbf", 0),      # legal U+10FFFF
    (b"\xf4\x90\x80\x80", 4),      # beyond U+10FFFF
    (b"\xc0\x80", 2),              # overlong two-byte form
    (b"\xf5\x80\x80\x80", 4),      # F5..FF never valid
    (b"\x80", 1),                  # stray continuation
    (b"\xe6\xae?", 1),         # third byte replaced by '?'
    (b"\xe6\xae", 1),              # same, truncated at EOF
    (b"\xef\xbf\xbd", 0),          # legal U+FFFD is a character, not damage
    (b"\xf0\x9f\x98\x80", 0),      # legal emoji
)


RANGE_CASES = (
    # (input, expected start, expected end) for the FIRST subpart.
    # Counts alone cannot catch a wrong `end`: the off-by-one reported the same
    # number of subparts with a range one byte too wide, and at EOF it reported
    # end == len+1.  The byte that makes a sequence ill-formed is precisely the
    # one that is NOT part of the subpart, so these ends stop short of it.
    (b"\xe6\xae?", 0, 2),          # the '?' is not part of the subpart
    (b"\xe6\xae", 0, 2),           # same shape, truncated at EOF: end == len
    (b"\xed\xa0\xbf", 0, 1),       # ED cannot take A0..BF; subpart is ED alone
    (b"\xe0\x80\x80", 0, 1),       # E0 cannot take 80..9F; subpart is E0 alone
    (b"\xf5\x80\x80\x80", 0, 1),   # F5 is never a lead
)


def selftest() -> list[str]:
    """Return a list of failures; empty means the scanner matches the table."""
    out = []
    for raw, want in SELFTEST:
        got = len(invalid_subparts(raw))
        if got != want:
            out.append(f"{raw!r}: expected {want} subpart(s), got {got}")
        # The definitional anchor: a conforming decoder replaces exactly the
        # maximal subparts, so the two counts must agree.  `expected_replacements`
        # subtracts legally-encoded U+FFFD, which is a character rather than a
        # replacement and would otherwise break this for b"\xef\xbf\xbd".
        subs = invalid_subparts(raw)
        if len(subs) != expected_replacements(raw, subs):
            out.append(f"{raw!r}: subpart/replacement counts disagree")
    for raw, want_s, want_e in RANGE_CASES:
        subs = invalid_subparts(raw)
        got = (subs[0][0], subs[0][1]) if subs else None
        if got != (want_s, want_e):
            out.append(f"{raw!r}: first subpart range {got}, "
                       f"expected {(want_s, want_e)}")
    return out


def expected_replacements(data: bytes, subparts) -> int:
    """How many U+FFFD `decode('utf-8','replace')` yields as REPLACEMENTS.

    Counting U+FFFD in the decoded string is not the same number: an intact
    `EF BF BD` triple is a perfectly legal encoding of U+FFFD and decodes to a
    real character, not to a replacement.  Subtract those, so the cross-check
    below compares like with like.
    """
    total = data.decode("utf-8", "replace").count("�")
    damaged = set()
    for start, end, _ in subparts:
        damaged.update(range(start, end))
    literal = sum(
        1
        for i in range(len(data) - 2)
        if data[i:i + 3] == b"\xef\xbf\xbd"
        and not any(k in damaged for k in range(i, i + 3))
    )
    return total - literal


def invalid_subparts(data):
    """Maximal invalid UTF-8 subparts, as (start, end, reason).

    Python reports only the FIRST failure, so it cannot answer "how many places
    is this file damaged".  Replacements cannot either: one damaged sequence may
    yield one or several U+FFFD depending on how many of its bytes survived, and
    a byte census of 0x3F silently misses damage that involves no 0x3F.  This
    walks the encoding instead, so the damage census is a property of the bytes
    rather than of the replacement policy.

    Semantics are Unicode 15 Table 3-7 maximal subparts: consume every byte that
    is still a legal continuation of the current lead, and STOP before the first
    byte that is not.  The offending byte therefore belongs to whatever follows,
    not to the subpart -- `e6 ae 3f` is the subpart `e6 ae`, not `e6 ae 3f`.

    The defining property, asserted by the caller over every tracked blob, is
    that this returns exactly as many subparts as the input has U+FFFD under
    `decode('utf-8', 'replace')`.
    """
    out = []
    i, n = 0, len(data)
    while i < n:
        lead = data[i]
        if lead < 0x80:
            i += 1
            continue
        # (continuations required, first-byte range).  Only E0/ED/F0/F4 have a
        # first-byte range narrower than 80..BF; the remaining bytes of every
        # sequence are always 80..BF.
        if 0xC2 <= lead <= 0xDF:
            need, first = 1, (0x80, 0xBF)
        elif lead == 0xE0:
            need, first = 2, (0xA0, 0xBF)
        elif 0xE1 <= lead <= 0xEC or lead in (0xEE, 0xEF):
            need, first = 2, (0x80, 0xBF)
        elif lead == 0xED:
            need, first = 2, (0x80, 0x9F)   # excludes D800..DFFF surrogates
        elif lead == 0xF0:
            need, first = 3, (0x90, 0xBF)   # excludes overlong 80..8F
        elif 0xF1 <= lead <= 0xF3:
            need, first = 3, (0x80, 0xBF)
        elif lead == 0xF4:
            need, first = 3, (0x80, 0x8F)   # excludes > U+10FFFF
        else:
            # C0, C1, F5..FF and stray continuations are each a lone subpart.
            out.append((i, i + 1, "invalid lead byte"))
            i += 1
            continue
        j = i + 1
        broken = None
        for k in range(need):
            if j >= n:
                broken = "truncated at EOF"
                break
            byte = data[j]
            lo, hi = first if k == 0 else (0x80, 0xBF)
            if not lo <= byte <= hi:
                broken = ("invalid continuation range"
                          if not 0x80 <= byte <= 0xBF else "not a continuation")
                break
            j += 1
        if broken:
            out.append((i, j, broken))
        i = j
    return out


def main():
    print(f"repository : {REPO}")
    head = git("rev-parse", "--short", "HEAD").strip()
    commits = git("rev-list", "--count", "HEAD").strip()
    print(f"HEAD       : {head}  ({commits} commits)")
    dirty = git("status", "--porcelain").splitlines()
    print(f"worktree   : {len(dirty)} row(s) from `git status --porcelain`")

    section("self-test: branches the repository corpus cannot reach")
    failures = selftest()
    print(f"count cases  : {len(SELFTEST)}")
    print(f"range cases  : {len(RANGE_CASES)}")
    print(f"failures     : {len(failures)}")
    for line in failures:
        print(f"  !! {line}")

    # ---------------------------------------------------------------- FIX-015
    section("FIX-015  strict-UTF-8 census of every tracked blob")
    names = tracked_files("HEAD")
    bad = []
    scanned: list[bytes] = []
    for name in names:
        raw = blob("HEAD", name)
        scanned.append(raw)
        try:
            raw.decode("utf-8")
        except UnicodeDecodeError:
            bad.append(name)
    print(f"tracked blobs scanned at HEAD : {len(names)}")
    print(f"strict-decode failures        : {len(bad)}")
    for name in bad:
        print(f"  -> {name}")

    # Cross-check the two independent instruments over the same blob set.  The
    # census above uses the standard decoder; `invalid_subparts` re-derives the
    # same verdict from the encoding rules.  They MUST agree on the blob set,
    # and the per-blob subpart count MUST equal that blob's U+FFFD count.
    # Holding two instruments over one corpus without reconciling them is how a
    # defective scanner survives review: the first version of this function
    # mis-reported every well-formed 4-byte sequence as damaged and no gate
    # noticed, because nothing ever asked the two to agree.
    disagree, subpart_mismatch = [], []
    for name, raw in zip(names, scanned, strict=True):
        subs = invalid_subparts(raw)
        if bool(subs) != (name in bad):
            disagree.append(name)
        if len(subs) != expected_replacements(raw, subs):
            subpart_mismatch.append(name)
    print(f"instruments disagree on blob set : {len(disagree)}")
    print(f"subpart count != replacement count: {len(subpart_mismatch)}")
    for name in disagree + subpart_mismatch:
        print(f"  !! {name}")

    section("FIX-015  the failing blob, measured")
    data = blob("HEAD", CORRUPT_PATH)
    oid = git("rev-parse", f"HEAD:{CORRUPT_PATH}").strip()
    print(f"path            : {CORRUPT_PATH}")
    print(f"blob OID        : {oid}")
    print(f"byte length     : {len(data)}")
    print(f"LF count        : {data.count(b'\n')}")
    print(f"CR count        : {data.count(b'\r')}")
    print(f"ends with LF    : {data.endswith(b'\n')}")
    print(f"splitlines      : {len(data.splitlines())}")
    try:
        data.decode("utf-8")
        print("strict decode   : OK  <-- claim would be refuted")
    except UnicodeDecodeError as exc:
        print(f"strict decode   : UnicodeDecodeError start={exc.start} "
              f"end={exc.end} reason={exc.reason!r}")

    # The ledger's location line names offset 32 only.  Count every damage site
    # instead.  Counting 0x3F bytes is NOT sufficient: the file also carries one
    # damage site with no 0x3F in it (a sequence truncated by end-of-file), so
    # the byte census and the damage census differ by one.  Scan for maximal
    # invalid subparts and classify each by what is actually wrong with it.
    subparts = invalid_subparts(data)
    qmark = {i for i, byte in enumerate(data) if byte == 0x3F}
    # A subpart is followed-by-a-substituted-continuation when the byte sitting
    # immediately after it is 0x3F -- i.e. that byte is where the sequence's next
    # continuation byte belonged.  It is NOT "inside" the subpart: maximal-subpart
    # semantics stop before a non-continuation, which is precisely what makes the
    # subpart ill-formed.
    substituted = [s for s, e, _ in subparts if e < len(data) and data[e] == 0x3F]
    truncated = [s for s, e, _ in subparts if not (e < len(data) and data[e] == 0x3F)]
    print(f"0x3F byte census          : {len(qmark)}")
    print(f"maximal invalid subparts  : {len(subparts)}")
    print(f"  followed by a 0x3F        : {len(substituted)}")
    print(f"  truncated at EOF         : {len(truncated)}")
    print(f"replacement cross-check  : "
          f"{expected_replacements(data, subparts)}")
    print("first 6 subparts (start, end, reason, bytes):")
    for start, end, reason in subparts[:6]:
        print(f"  ({start},{end}) {reason:<24} {data[start:end]!r}")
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
    #
    # The count is also SELF-REFERENTIAL: this change's own files name both
    # directories in order to document them, so every mention written here raises
    # the number reported here.  Measured once: HEAD gave 193 before this change
    # existed and 207 after, the whole delta being this change's own 14 mentions.
    # The row a reader wants is therefore the one excluding this change.
    change_dir = Path(__file__).resolve().parent.parent
    own = change_dir.relative_to(REPO).as_posix()
    for label, make in (("bare change name", lambda s: s.rsplit("/", 1)[-1]),
                        ("full path", lambda s: s)):
        for rev in REVS:
            row = []
            for shell in SHELLS:
                out = git("grep", "-o", "-F", make(shell), rev)
                row.append(len(out.splitlines()) if out else 0)
            print(f"{label:<18} {rev:<9} occurrences : {row}  sum={sum(row)}")
    print(f"(excluding this change's own directory: {own})")
    for label, make in (("bare change name", lambda s: s.rsplit("/", 1)[-1]),
                        ("full path", lambda s: s)):
        row = []
        for shell in SHELLS:
            out = git("grep", "-o", "-F", make(shell), "HEAD", "--", ".",
                      f":(exclude){own}")
            row.append(len(out.splitlines()) if out else 0)
        print(f"{label:<18} HEAD      occurrences : {row}  sum={sum(row)}"
              f"   <- self-excluded")

    section("CFL-012  tracked active (unarchived) changes")
    for rev in REVS:
        out = git("ls-tree", "-r", "--name-only", rev, "--", "openspec/changes")
        active = [n for n in out.splitlines()
                  if not n.startswith("openspec/changes/archive/")]
        # Only entries nested under a change directory name a change; a file
        # sitting directly in openspec/changes/ (README.md) is not a directory.
        dirs = sorted({n.split("/")[2] for n in active if n.count("/") >= 3})
        loose = [n for n in active if n.count("/") < 3]
        print(f"{rev:<9} files outside archive/ : {len(active)}")
        for d in dirs:
            print(f"             change: {d}")
        for f in loose:
            print(f"             loose file (not a change): {f}")

    print()
    print("=" * 74)
    print("Re-measurement complete.  Archive evidence files are left verbatim;")
    print("the supersede record carries these numbers instead.")
    print("=" * 74)
    return 0


if __name__ == "__main__":
    sys.exit(main())
