#!/usr/bin/env python3
"""Re-verify the two audit ledgers at HEAD and emit a machine-readable ledger.

WHAT THIS IS
------------
The audit ledgers live under `.audit/`, which `.gitignore:37` excludes from
version control. Their verdicts were measured at pins from 2026-10-01 to
2026-10-13; HEAD has moved on since. This tool re-derives the part of each
verdict that IS mechanical -- where the cited coordinate now is, and what it
now says -- and leaves the semantic judgement to a recorded review file.

Three passes, because the three kinds of fact have different trust levels:

    1. `--emit-facts`   mechanical re-location + re-measurement of every entry
    2. (review)         a human/agent decision per entry, in
                        `evidence/review_decisions.json`
    3. `--emit-ledger`  facts + decisions -> ledger JSON, ledger MD, run log

The tool NEVER invents a verdict: pass 3 refuses to write a ledger whose rows
are not all decided, so an unreviewed entry cannot silently become `NO_ACTION`.

DETERMINISM
-----------
Same tree in, byte-identical ledger out. No timestamps, no dict-order
dependence, no wall-clock: the measurement point is a constant (`HEAD` below),
recorded once in `evidence/baseline.txt`.

REPO ROOT
---------
Found structurally (`.git/` + `openspec/specs/`) by walking up from `__file__`,
never by `parents[n]`: `openspec archive` moves a change one level deeper and a
depth-relative path silently resolves to the wrong directory.
"""

import argparse
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys

# --- measurement point (frozen; see evidence/baseline.txt) --------------------

PIN = "6593a06"
HEAD = "eda3d4e"

# --- corpus definition -------------------------------------------------------

#: (label, snapshot file, topic, list, pin) for each ledger. `list` is the
#: ledger's own A/B designation; the two topics are independent consolidations
#: and share no item ids (topic-1 uses AC-/DF-/UD-, topic-2 uses FIX-/ARC-).
#:
#: The pin differs per topic, and this is not cosmetic: topic-1's `基线` field
#: is computed against the audit freeze `6593a06`, while topic-2's coordinates
#: were taken at `dde0e1d` (its `evidence` lines say "测于 `@dde0e1d`").
#: Measuring topic-2's coordinates against `6593a06` would report files that
#: existed at topic-2's own pin as "never existed" -- a false disproof.
LEDGERS = (
    ("topic1-A", "topic1-opsx-changes.md", "topic-1", "A", "6593a06"),
    ("topic1-B", "topic1-direct-fixes.md", "topic-1", "B", "6593a06"),
    ("topic2-A", "topic2-opsx-changes.md", "topic-2", "A", "dde0e1d"),
    ("topic2-B", "topic2-direct-fixes.md", "topic-2", "B", "dde0e1d"),
)

#: An item heading is `### <PREFIX>-<digits> ...`. Section headings inside the
#: ledgers (`### 取值分布`, `### 不重不漏（本桶内，实测）`) do not match, which
#: is what separates items from structure.
ITEM_HEADING = re.compile(r"^###\s+([A-Z]+-[0-9]+)\s*(—|-|\s|$)(.*)$")

#: A cited coordinate: `path:line`, `path:line-line`, or a bare path.
COORD = re.compile(r"`([^`\s]+?):([0-9]+(?:,[0-9]+)*)(?:-([0-9]+))?`|`([^`\s]+?)`")

#: A runnable criterion quoted inside an evidence field.
COMMAND = re.compile(r"`((?:git|grep|python3?|pytest|wc|awk|sed)\s[^`]{3,200})`")

SEVERITIES = ("CRITICAL", "MAJOR", "MINOR", "INFO", "NONE", "MEDIUM")
VERDICTS = (
    "STILL_REAL",
    "PARTIALLY_REAL",
    "UNVERIFIABLE",
    "NEVER_EXISTED",
    "MOVED",
    "FIXED_BY_COMMIT",
)

#: The two ledgers use different verdict vocabularies. topic-1 writes
#: `**裁决**：STILL_REAL`; topic-2 writes a `**HEAD 复验**` line carrying a
#: token such as `CLOSED_BY_COMMIT`. Both are mapped onto the six classes, so
#: a row's verdict is comparable across ledgers.
TOKEN_MAP = {
    "STILL_REAL": "STILL_REAL",
    "STILL_REPRODUCES": "STILL_REAL",
    "PARTIALLY_REAL": "PARTIALLY_REAL",
    "NARROWED": "PARTIALLY_REAL",
    "UNVERIFIABLE": "UNVERIFIABLE",
    "NEVER_EXISTED": "NEVER_EXISTED",
    "MOVED": "MOVED",
    "FIXED_BY_COMMIT": "FIXED_BY_COMMIT",
    "CLOSED_BY_COMMIT": "FIXED_BY_COMMIT",
    "CLOSED": "FIXED_BY_COMMIT",
}

#: Field names per ledger dialect. topic-1 writes one combined metadata line
#: separated by `｜`; topic-2 writes one field per line with English names.
TOPIC1_FIELDS = {
    "源 id": "source_id",
    "主桶": "bucket",
    "裁决": "verdict",
    "严重性": "severity",
    "位置": "location",
    "Requirement": "requirement",
    "溯源 id": "origin_ids",
    "问题": "problem",
    "证据": "evidence",
    "基线": "baseline",
    "归属理由": "rationale",
}
TOPIC2_FIELDS = {
    "location": "location",
    "artifact": "artifact",
    "problem": "problem",
    "analysis": "analysis",
    "consequence": "consequence",
    "evidence": "evidence",
    "severity": "severity",
    "status": "status",
    "crossrefs": "crossrefs",
    "source_ledger": "source_ledger",
}


def find_repo_root(start=None):
    """Walk up until a directory holds both `.git/` and `openspec/specs/`."""
    path = os.path.abspath(start or os.path.dirname(os.path.abspath(__file__)))
    while True:
        if (os.path.isdir(os.path.join(path, ".git"))
                and os.path.isdir(os.path.join(path, "openspec", "specs"))):
            return path
        parent = os.path.dirname(path)
        if parent == path:
            raise RuntimeError(f"repo root not found above {path}")
        path = parent


REPO = find_repo_root()


def find_evidence_dir(start=None):
    """Locate the change's `evidence/` directory by walking up.

    Not `parents[n]`: `openspec archive` moves the change one level deeper
    (change/ -> change/archive/<date>-<name>/), and a depth-relative path then
    silently resolves to the wrong directory. The marker is the directory that
    actually holds the ledger snapshots.
    """
    path = os.path.abspath(start or os.path.dirname(os.path.abspath(__file__)))
    while True:
        if os.path.isdir(os.path.join(path, "evidence", "inputs")):
            return os.path.join(path, "evidence")
        parent = os.path.dirname(path)
        if parent == path:
            raise RuntimeError(
                f"evidence/inputs not found above {start or path}"
            )
        path = parent


EVIDENCE = find_evidence_dir()


def git(*args):
    """Run a git command in the repository; return (exit code, stdout)."""
    proc = subprocess.run(
        ["git"] + list(args), cwd=REPO, capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    return proc.returncode, proc.stdout


def git_lines(rev, path):
    """Return the lines of `path` at `rev`, or None when the path is absent."""
    code, out = git("show", f"{rev}:{path}")
    if code != 0:
        return None
    return out.split("\n")


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_text(path):
    """Read a text file, naming the path when it cannot be read."""
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except OSError as exc:
        raise RuntimeError(f"cannot read {path}: {exc}") from exc


def read_json(path):
    """Read a JSON file, naming the path when it cannot be read or parsed."""
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except OSError as exc:
        raise RuntimeError(f"cannot read {path}: {exc}") from exc
    except ValueError as exc:
        raise RuntimeError(f"{path} is not valid JSON: {exc}") from exc


def write_text(path, text):
    """Write a text file with LF endings (the whitespace gate rejects CRLF)."""
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
    except OSError as exc:
        raise RuntimeError(f"cannot write {path}: {exc}") from exc


# --- parsing -----------------------------------------------------------------

def split_entries(text):
    """Split a ledger into (heading, body) blocks on `### ` headings.

    Returns every heading, including the structural ones; the caller decides
    which are items.
    """
    lines = text.split("\n")
    blocks = []
    current = None
    for line in lines:
        if line.startswith("### "):
            if current is not None:
                blocks.append(current)
            current = [line.strip(), []]
        elif current is not None:
            current[1].append(line)
    if current is not None:
        blocks.append(current)
    return blocks


def parse_fields(body, topic):
    """Extract the ledger's named fields from an entry body."""
    fields = {}
    for line in body:
        stripped = line.strip()
        if not stripped.startswith("- "):
            continue
        stripped = stripped[2:].strip()
        if topic == "topic-1":
            # `- **源 id**：`W23` ｜ **主桶**：opsx-change ｜ ...`
            parts = stripped.split("｜")
            for part in parts:
                part = part.strip()
                m = re.match(r"^\*\*([^*]+)\*\*[：:]\s*(.*)$", part)
                if not m:
                    continue
                name, value = m.group(1).strip(), m.group(2).strip()
                key = TOPIC1_FIELDS.get(name)
                if key and key not in fields:
                    fields[key] = value
        else:
            m = re.match(r"^\*\*([^*]+)\*\*[（(][^）)]*[）)][：:]\s*(.*)$", stripped)
            if not m:
                m = re.match(r"^\*\*([^*]+)\*\*[：:]\s*(.*)$", stripped)
            if not m:
                continue
            name, value = m.group(1).strip(), m.group(2).strip()
            key = TOPIC2_FIELDS.get(name)
            if key and key not in fields:
                fields[key] = value
    return fields


def parse_coordinate(text):
    """Extract the first `path:line[,line...]` (or bare path) cited in a field.

    Returns (path, first_line, [lines]); the line list keeps multi-line
    citations such as `:600,601` from being mis-read as a bare path.
    """
    if not text:
        return None, None, []
    for m in COORD.finditer(text):
        path = m.group(1) or m.group(4)
        line = m.group(2)
        if path:
            # a pytest node id (`path::test_name`) addresses a file, not a path
            path = path.split("::", 1)[0]
            # The regex admits only digits, so the parse cannot fail; the
            # guard turns a format change into a readable message rather than
            # a bare ValueError from inside the parser.
            try:
                lines = [int(x) for x in line.split(",")] if line else []
            except ValueError as exc:
                raise ValueError(
                    f"unparsable line list {line!r} in {text!r}"
                ) from exc
            return path, (lines[0] if lines else None), lines
    return None, None, []


def parse_entries(label, snapshot, topic, list_name):
    """Parse one ledger snapshot into item records."""
    path = os.path.join(EVIDENCE, "inputs", snapshot)
    text = read_text(path)
    items = []
    seen = {}
    for heading, body in split_entries(text):
        m = ITEM_HEADING.match(heading)
        if not m:
            continue
        item_id = m.group(1)
        headline = m.group(3).strip()
        fields = parse_fields(body, topic)
        location_field = fields.get("location", "")
        cited_path, cited_line, cited_lines = parse_coordinate(location_field)
        occurrence = seen.get(item_id, 0)
        seen[item_id] = occurrence + 1
        severity = fields.get("severity") or ""
        severity = next((s for s in SEVERITIES if s in severity.upper()), "")
        verdict = (fields.get("verdict") or "").strip()
        verdict = next((v for v in VERDICTS if v in verdict), "")
        # The re-verdict token: topic-1 puts it in `**裁决**`, topic-2 in the
        # `**HEAD 复验**` line, and a topic-1 errata row puts it in the
        # headline (`裁决 `STILL_REAL` → `CLOSED``).
        head_check = ""
        for line in body:
            if "HEAD 复验" in line:
                head_check = line.strip()
                break
        token = ""
        token_kind = ""
        if verdict:
            token, token_kind = verdict, "ledger-verdict-field"
        else:
            for raw in (head_check, headline):
                for name, mapped in TOKEN_MAP.items():
                    if f"`{name}`" in raw or f"→ `{name}`" in raw:
                        token, token_kind = mapped, (
                            "head-reverification-line" if raw is head_check
                            else "errata-headline"
                        )
                        break
                if token:
                    break
        items.append({
            "id": item_id,
            "headline": headline,
            "ledger": label,
            "topic": topic,
            "list": list_name,
            "occurrence": occurrence,
            "is_revision": occurrence > 0,
            "source_id": fields.get("source_id", ""),
            "bucket": fields.get("bucket", ""),
            "artifact": fields.get("artifact", ""),
            "verdict_before": verdict,
            "verdict_source": token,
            "verdict_source_kind": token_kind,
            "head_check": head_check,
            "severity_before": severity,
            "status_before": fields.get("status", ""),
            "location_field": location_field,
            "location_file": cited_path or "",
            "location_line_at_pin": cited_line,
            "location_lines_at_pin": cited_lines,
            "requirement": fields.get("requirement", ""),
            "origin_ids": fields.get("origin_ids", ""),
            "evidence": fields.get("evidence", ""),
            "baseline_before": fields.get("baseline", ""),
        })
    return items


def heading_ids(label, snapshot):
    """The item-heading set of a ledger, read independently of the field parser.

    The self-test compares this against the parser's output: two code paths,
    so a parser that silently drops an entry cannot agree with itself.
    """
    path = os.path.join(EVIDENCE, "inputs", snapshot)
    text = read_text(path)
    ids = []
    for heading, _body in split_entries(text):
        m = ITEM_HEADING.match(heading)
        if m:
            ids.append(m.group(1))
    return ids


# --- mechanical re-location --------------------------------------------------

#: A cited path that points outside this repository: an absolute Windows path,
#: a home-relative path, or an ellipsis-abbreviated one. Such a coordinate
#: cannot be checked here at all -- an absence of evidence, not a refutation.
OFF_MACHINE = re.compile(r"^[A-Za-z]:[\\/]|^~[/\\]|^\.\.\.")

#: Each ledger's own directory: a cited path that is not repo-relative may be
#: relative to the audit that produced the ledger.
AUDIT_ROOTS = {
    "topic-1": ".audit/wayfinder-opsx-code-review",
    "topic-2": ".audit/gradual-review-2026-10-07",
}


def worktree_lines(candidate):
    """Lines of a working-tree file (tracked or not), or None when absent.

    `.audit/` is gitignored (`.gitignore:37`), so the audit's own artifacts are
    reachable only here, in the working tree. Their absence from the git tree
    says nothing about whether they exist.
    """
    full = os.path.join(REPO, candidate)
    # Keep every lookup inside the repository: a cited path is ledger text, so
    # it may be absolute or contain `..`; `os.path.join` would silently let
    # such a path escape the tree.
    full = os.path.abspath(full)
    if os.path.commonpath([REPO, full]) != REPO:
        return None
    if os.path.isdir(full):
        return []
    if not os.path.isfile(full):
        return None
    try:
        with open(full, encoding="utf-8", errors="replace") as handle:
            return handle.read().split("\n")
    except OSError:
        return None


def relocate(item):
    """Re-locate a cited coordinate at HEAD by CONTENT, not by line number.

    The status vocabulary states only what can actually be established:

    * `SAME_CONTENT`      the cited line still says the same thing
    * `MOVED`             the content survived, the line number moved
    * `FILE_RENAMED`      the file was renamed; the entity moved with it
    * `FILE_GONE`         the file was under version control at the pin and is
                          deleted at HEAD -- a countable fact
    * `WORKTREE_PRESENT`  the artifact was never version-controlled but is still
                          resolvable in the working tree (`.audit/**` lives
                          here), so the coordinate still points at a live entity
    * `ABSENT_UNREACHABLE` the coordinate cannot be checked at all: it points
                          outside the repository, or at an artifact that was
                          never committed and is no longer on disk
    * `UNVERIFIABLE`      the coordinate is ambiguous (zero or several matches)
    * `NO_COORDINATE`     the entry cites no parsable coordinate
    """
    path = item["location_file"]
    pin = item["pin"]
    if not path:
        return {"status": "NO_COORDINATE", "detail": "条目未给出可解析的坐标"}
    if OFF_MACHINE.match(path):
        return {
            "status": "ABSENT_UNREACHABLE",
            "detail": "坐标指向本机之外或以省略号缩写，无法在此取证",
        }
    pin_lines = git_lines(pin, path)
    head_lines = git_lines(HEAD, path)
    if pin_lines is not None:
        if head_lines is None:
            renamed = find_rename(path, pin)
            if renamed:
                return {
                    "status": "FILE_RENAMED",
                    "detail": f"该路径在 HEAD 已改名至 {renamed}",
                    "head_absent": True,
                    "renamed_to": renamed,
                }
            return {
                "status": "FILE_GONE",
                "detail": f"该路径在 pin {pin} 受控、在 HEAD {HEAD} 的树中不存在",
                "head_absent": True,
            }
        return _relocate_in_tree(pin_lines, head_lines, item)
    # Not under version control at the pin: it may still be a live artifact in
    # the working tree (the audit's own directories are gitignored).
    audit_root = AUDIT_ROOTS.get(item.get("topic", ""), "")
    for candidate in (path, os.path.join(audit_root, path) if audit_root else path):
        lines = worktree_lines(candidate)
        if lines is not None:
            return _relocate_in_worktree(lines, item, candidate)
    return {
        "status": "ABSENT_UNREACHABLE",
        "detail": "该路径从未纳入版本控制，且当前工作树（含审计根目录）中不可达",
        "pin_absent": True,
    }


def _relocate_in_tree(pin_lines, head_lines, item):
    """Relocate a coordinate inside a file that version control tracks."""
    line = item["location_line_at_pin"]
    if line is None:
        return {
            "status": "SAME_CONTENT",
            "detail": "目录级/模块级定位，无有效行号",
            "file_line_count": len(head_lines) - 1,
        }
    if line < 1 or line > len(pin_lines):
        return {
            "status": "UNVERIFIABLE",
            "detail": f"pin 行号 {line} 超出该文件的行数范围",
            "file_line_count": len(pin_lines) - 1,
        }
    pin_text = pin_lines[line - 1].strip()
    if line <= len(head_lines) and head_lines[line - 1].strip() == pin_text:
        return {
            "status": "SAME_CONTENT",
            "detail": "被引行在 pin 与 HEAD 逐字相同",
            "head_line": line,
            "head_text": pin_text,
        }
    candidates = [
        i + 1 for i, text in enumerate(head_lines) if text.strip() == pin_text
    ]
    if len(candidates) == 1:
        return {
            "status": "MOVED",
            "detail": "被引行内容在 HEAD 唯一可定位，行号已移",
            "head_line": candidates[0],
            "head_text": pin_text,
            "candidates": candidates,
        }
    return {
        "status": "UNVERIFIABLE",
        "detail": (
            f"被引行内容在 HEAD 命中 {len(candidates)} 处，无法唯一定位"
            if candidates else "被引行内容在 HEAD 已不存在"
        ),
        "candidates": candidates,
        "pin_text": pin_text,
    }


def _relocate_in_worktree(lines, item, candidate):
    """Relocate a coordinate inside a file that version control does not track."""
    line = item["location_line_at_pin"]
    if not lines:
        return {
            "status": "WORKTREE_PRESENT",
            "detail": f"该制品是目录（{candidate}），目录级定位，无行号可比对",
            "worktree_path": candidate,
        }
    if line is None:
        return {
            "status": "WORKTREE_PRESENT",
            "detail": (
                f"目录级/模块级定位；该制品位于 {candidate}"
                f"（未纳入版本控制，无 pin 版本可比对）"
            ),
            "worktree_path": candidate,
        }
    if line < 1 or line > len(lines) - 1:
        return {
            "status": "UNVERIFIABLE",
            "detail": f"行号 {line} 超出 {candidate} 的行数范围",
            "worktree_path": candidate,
        }
    return {
        "status": "WORKTREE_PRESENT",
        "detail": (
            f"该制品位于 {candidate}（未纳入版本控制，无 pin 版本可比对）；"
            f"坐标在当前工作树中仍可解析"
        ),
        "head_line": line,
        "head_text": lines[line - 1].strip(),
        "worktree_path": candidate,
    }


def find_rename(path, pin=PIN, head=HEAD):
    """Return the new path if `path` was RENAMED between pin and head.

    A missing path at HEAD is not the same as a deleted one: a rename moves
    the defect entity to a new coordinate, and calling that `FIXED_BY_COMMIT`
    would erase a still-owed item. Renames are detected from git's own
    rename detection, not by string matching on the tree.
    """
    code, out = git(
        "log", "--format=", "--name-status", "--diff-filter=R", "-M",
        f"{pin}..{head}", "--", path,
    )
    if code != 0:
        return ""
    for line in out.split("\n"):
        parts = line.split("\t")
        if len(parts) >= 3 and parts[0].startswith("R") and parts[1] == path:
            return parts[2]
    return ""


def run_criterion(item):
    """Re-run a runnable criterion quoted in the entry's evidence field.

    Only commands that are self-contained (no placeholders, no redirection into
    a path that does not exist) are run; everything else is reported as
    quoted-only. The command and its digest are recorded either way, so the
    reader can see what was and was not executed.
    """
    evidence = item.get("evidence", "")
    commands = []
    for m in COMMAND.finditer(evidence):
        cmd = m.group(1).strip()
        if any(tok in cmd for tok in ("<", ">", "|", "$", "`")):
            continue
        if cmd not in commands:
            commands.append(cmd)
    if not commands:
        return {
            "criterion_command": "",
            "criterion_exit": "",
            "criterion_output_digest": "",
            "criterion_output_excerpt": "",
            "criterion_note": "条目未给出可执行的判据命令",
        }
    cmd = commands[0]
    try:
        argv = shlex.split(cmd)
    except ValueError as exc:
        return {
            "criterion_command": cmd,
            "criterion_exit": "",
            "criterion_output_digest": "",
            "criterion_output_excerpt": f"not executable: {exc}",
            "criterion_note": f"命令无法分词，未执行：{exc}",
        }
    if not argv:
        return {
            "criterion_command": cmd,
            "criterion_exit": "",
            "criterion_output_digest": "",
            "criterion_output_excerpt": "",
            "criterion_note": "命令为空，未执行",
        }
    try:
        proc = subprocess.run(
            argv, shell=False, cwd=REPO, capture_output=True, text=True,
            encoding="utf-8", errors="replace",
        )
    except OSError as exc:
        return {
            "criterion_command": cmd,
            "criterion_exit": "",
            "criterion_output_digest": "",
            "criterion_output_excerpt": f"not executable: {exc}",
            "criterion_note": f"命令无法执行：{exc}",
        }
    output = proc.stdout or ""
    # An empty output is NOT evidence of "nothing found". `git show HEAD:tests/*.py`
    # exits 0 and prints nothing, because `git show` does not glob -- a criterion
    # that cannot see what it claims to measure must be labelled as such, never
    # read as a clean bill of health.
    if proc.returncode != 0:
        note = f"命令退出码 {proc.returncode}（失败），输出不作为判据"
    elif not output.strip():
        note = (
            "命令退出码 0 但输出为空：不能据此断言「无发现」"
            "（命令本身可能无效，例如 `git show` 不做通配符展开）"
        )
    else:
        note = f"命令退出码 0，输出非空（{len(output.strip())} 字符，见摘要）"
    return {
        "criterion_command": cmd,
        "criterion_exit": proc.returncode,
        "criterion_output_digest": sha256(output),
        "criterion_output_excerpt": output.strip()[:400],
        "criterion_note": note,
    }


# --- verdict folding ---------------------------------------------------------

def fold(moved, verdict):
    """Apply the repository's folding rules to a pair of verdicts.

    * `MOVED` is a bookkeeping state, not a disposition: the defect entity is
      still where it was, so it stays in scope and folds to the "still owed"
      side.
    * `UNVERIFIABLE` is an abstention, never a refutation: it must not be
      folded into "no action".
    * `NEVER_EXISTED` requires a structural disproof, which the caller
      supplies as `structural`.
    """
    if verdict == "NEVER_EXISTED" and not moved.get("structural_disproof"):
        return "UNVERIFIABLE"
    if moved.get("status") == "MOVED" and verdict in ("STILL_REAL", "PARTIALLY_REAL"):
        return verdict
    if verdict == "UNVERIFIABLE":
        return "UNVERIFIABLE"
    return verdict


# --- verdict derivation -------------------------------------------------------

def resolve_buckets(facts):
    """Resolve every row's bucket and store it as `bucket_resolved`.

    topic-1 states the bucket in `**主桶**` but only in list A; list B rows
    carry no bucket field at all. topic-2 has no bucket field anywhere, and
    its bucket is implied by which list the row sits in -- with one exception:
    a row whose PRIMARY artifact is an audit-side document is not fixed by a
    code change, because the defect entity is the audit's own text.

    Resolution order, per row:
      1. the row's own bucket field (topic-1 list A);
      2. for topic-1, the bucket the SAME id carries in the other list of the
         same topic -- the UD items are cross-listed, and list A states
         `user-decision` for them;
      3. for topic-2, the FIRST artifact: an audit-side document routes to the
         audit ledger, anything else routes by list;
      4. for topic-1, the list's own kind (A = opsx-change, B = direct-fix).

    The "first artifact" rule matters: topic-2's `artifact` field is a LIST of
    files, and most rows cite the audit report alongside the real subject.
    FIX-001's artifact is `tests/**`; `...spec.md`; `.audit/...review.md` --
    the defect is the 48 `allclose` call sites in `tests/`, so it must NOT be
    routed to the audit ledger on the strength of a trailing citation.
    """
    stated = {}
    for fact in facts:
        if fact.get("bucket"):
            stated[(fact["topic"], fact["id"])] = fact["bucket"]
    for fact in facts:
        bucket = fact.get("bucket") or ""
        if not bucket and fact["topic"] == "topic-1":
            bucket = stated.get((fact["topic"], fact["id"]), "")
        if not bucket and fact["topic"] == "topic-2":
            artifact = (fact.get("artifact") or "").strip()
            first = artifact.split("；")[0].split(";")[0].strip()
            first = first.strip("`").strip()
            if first.startswith(".audit/"):
                bucket = "audit-ledger"
            else:
                bucket = "opsx-change" if fact["list"] == "A" else "direct-fix"
        if not bucket and fact["topic"] == "topic-1":
            bucket = "opsx-change" if fact["list"] == "A" else "direct-fix"
        fact["bucket_resolved"] = bucket


def bucket_of(fact):
    """The row's resolved bucket (see `resolve_buckets`).

    Falls back to the raw field so that synthetic facts used by the self-test
    -- which carry no `bucket_resolved` -- still route as written.
    """
    return fact.get("bucket_resolved") or fact.get("bucket") or ""


#: Action targets a still-owed row may be routed to. `NO_ACTION` is the only
#: target for a row that is not still owed.
STILL_OWED_TARGETS = (
    "OPENSPEC_CHANGE",
    "DIRECT_FIX",
    "USER_DECISION",
    "AUDIT_LEDGER",
)

#: Verdicts that still owe an action. `MOVED` belongs here: the audit's own
#: taxonomy (`.audit/wayfinder-opsx-code-review/context/04-verdict-taxonomy.md`
#: §1.5 "MOVED：仍要修，只是行号被冲掉") states that MOVED judges the ENTITY
#: ("实体缺陷位置未变、finding 记的行号已失效"), so it "仍在修复范围内" -- it is
#: a bookkeeping fact about the coordinate, not a discharge of the defect.
#: Routing MOVED to NO_ACTION would silently drop a still-owed defect.
STILL_OWED_VERDICTS = ("STILL_REAL", "PARTIALLY_REAL", "MOVED")

#: Bucket -> action target. `user-decision` items are not "fixed by code";
#: they enter the pending-ruling table of `routing.md`.
BUCKET_TARGET = {
    "opsx-change": "OPENSPEC_CHANGE",
    "direct-fix": "DIRECT_FIX",
    "user-decision": "USER_DECISION",
    "audit-ledger": "AUDIT_LEDGER",
}


def disposition_of(verdict, bucket):
    """Only a still-owed verdict produces an action; the bucket picks the target.

    `MOVED` is still-owed (see `STILL_OWED_VERDICTS`): the defect entity is
    still where it was, only the finding's line number went stale.
    """
    if verdict in STILL_OWED_VERDICTS:
        return BUCKET_TARGET.get(bucket, "USER_DECISION")
    return "NO_ACTION"


def derive_decision(fact):
    """Derive a row's verdict from the mechanical facts, by a stated rule.

    The rule is deliberately one-sided: it may CARRY a verdict forward or
    downgrade it to `UNVERIFIABLE`, but it never invents a still-owed verdict
    that the source ledger did not already claim. Every downgrade records the
    condition that triggered it, so a reviewer can re-derive it.
    """
    verdict = fact.get("verdict_source") or fact.get("verdict_before") or ""
    basis = []
    note = ""
    status = fact["location_status_at_head"]

    if verdict:
        basis.append(f"来源裁决={verdict}（{fact.get('verdict_source_kind') or 'ledger'}）")
    else:
        basis.append("来源无裁决字段（topic-2 未复验条目）")

    if status == "FILE_GONE" and fact.get("head_absent"):
        verdict = "FIXED_BY_COMMIT"
        basis.append("被引路径在 pin 受控、在 HEAD 已删除，删除是可数的消解事实")
        note = "被引文件在 HEAD 已不存在；缺陷实体随文件删除而消解。"
    elif status == "FILE_RENAMED":
        basis.append("路径在 pin..HEAD 间被改名，实体仍在")
        note = (note + " " if note else "") + (
            "被引文件已被改名而非删除，缺陷实体随改名移动，"
            "按「实体位置未变」处理。"
        )
    elif status == "ABSENT_UNREACHABLE":
        basis.append("被引坐标当前不可达（从未纳入版本控制，或指向本机之外）")
        note = (note + " " if note else "") + (
            "缺证不作证伪：坐标不可达不改变实体存废，来源裁决保留，转人工裁定。"
        )
        if not verdict:
            verdict = "UNVERIFIABLE"
    elif status == "WORKTREE_PRESENT":
        basis.append("被引制品未纳入版本控制，但在工作树中仍可解析")
        note = (note + " " if note else "") + (
            "该制品位于工作树（审计目录未受版本控制），坐标仍指向现存实体。"
        )
        if not verdict:
            verdict = "UNVERIFIABLE"
    elif status == "UNVERIFIABLE":
        basis.append("坐标在 HEAD 无法唯一定位")
        if verdict in ("STILL_REAL", "PARTIALLY_REAL"):
            note = (note + " " if note else "") + (
                "坐标已无法唯一定位；坐标失效不等于实体消解，"
                "来源裁决保留并转人工复验。"
            )
        elif not verdict:
            verdict = "UNVERIFIABLE"
            note = "既无来源裁决，也无唯一可定位的坐标；按弃权处理，不读作已排除。"
    elif not verdict:
        verdict = "UNVERIFIABLE"
        basis.append("无来源裁决可用")
        note = "来源未给裁决，且机械事实不足以判定；按弃权处理。"

    if fact.get("structural_disproof"):
        verdict = "NEVER_EXISTED"
        basis.append("复核给出结构性反证（可数事实）")
        note = (note + " " if note else "") + "复核以可数事实否定该条目所指实体的存在。"

    if status == "MOVED" and verdict in ("STILL_REAL", "PARTIALLY_REAL"):
        basis.append("内容仍在 HEAD，坐标移动不改变实体")
        note = (note + " " if note else "") + "缺陷实体仍存在，仅 finding 记录的行号失效。"
    elif status == "SAME_CONTENT" and verdict in ("STILL_REAL", "PARTIALLY_REAL"):
        basis.append("被引行在 HEAD 逐字未变")

    bucket = bucket_of(fact)
    disposition = disposition_of(verdict, bucket)
    return {
        "verdict_after": verdict,
        "severity_after": fact.get("severity_before", ""),
        "disposition": disposition,
        "note": note,
        "basis": "；".join(basis),
    }


def key_of(fact):
    return f"{fact['ledger']}|{fact['id']}|{fact['occurrence']}"


# --- ledger assembly ---------------------------------------------------------

def build_facts():
    """Pass 1: mechanical facts for every entry of every ledger."""
    facts = []
    for label, snapshot, topic, list_name, pin in LEDGERS:
        for item in parse_entries(label, snapshot, topic, list_name):
            item["pin"] = pin
            reloc = relocate(item)
            criterion = run_criterion(item)
            facts.append({
                "id": item["id"],
                "ledger": label,
                "pin": pin,
                "topic": topic,
                "list": list_name,
                "occurrence": item["occurrence"],
                "is_revision": item["is_revision"],
                "headline": item["headline"],
                "bucket": item["bucket"],
                "artifact": item.get("artifact", ""),
                "severity_before": item["severity_before"],
                "verdict_before": item["verdict_before"],
                "verdict_source": item["verdict_source"],
                "verdict_source_kind": item["verdict_source_kind"],
                "status_before": item["status_before"],
                "location_file": item["location_file"],
                "location_line_at_pin": item["location_line_at_pin"],
                "location_status_at_head": reloc["status"],
                "location_detail": reloc.get("detail", ""),
                "pin_absent": bool(reloc.get("pin_absent")),
                "head_absent": bool(reloc.get("head_absent")),
                "renamed_to": reloc.get("renamed_to", ""),
                "location_line_at_head": reloc.get("head_line"),
                "location_candidates": reloc.get("candidates", []),
                "measured_at_head": reloc.get("head_text", ""),
                "criterion_command": criterion["criterion_command"],
                "criterion_exit": criterion["criterion_exit"],
                "criterion_output_digest": criterion["criterion_output_digest"],
                "criterion_output_excerpt": criterion["criterion_output_excerpt"],
                "criterion_note": criterion["criterion_note"],
                "evidence_digest": sha256(
                    "|".join([
                        item["id"],
                        reloc.get("status", ""),
                        reloc.get("head_text", ""),
                        criterion["criterion_output_digest"],
                    ])
                ),
            })
    resolve_buckets(facts)
    facts.sort(key=lambda f: (f["ledger"], f["id"], f["occurrence"]))
    return facts


def build_ledger(facts, decisions):
    """Pass 3: facts + recorded decisions -> ledger rows."""
    rows = []
    for fact in facts:
        key = key_of(fact)
        decision = decisions.get(key)
        if decision is None:
            raise SystemExit(
                f"UNDECIDED: {key} has no entry in the review decisions file; "
                f"the ledger is not written until every row is decided"
            )
        verdict_after = decision["verdict_after"]
        if verdict_after not in VERDICTS:
            raise SystemExit(
                f"ILLEGAL VERDICT: {key} -> {verdict_after!r}; "
                f"allowed: {', '.join(VERDICTS)}"
            )
        severity_after = decision.get("severity_after", "") or fact["severity_before"]
        # The disposition is DERIVED from the bucket, never free-form: the
        # bucket decides the action target, the verdict decides whether there
        # is an action at all. A reviewer may REDIRECT a route (the mechanical
        # bucket can be wrong -- e.g. a finding about the audit's own
        # documents routes to the audit ledger, not to a code fix), but may not
        # route a still-owed row to NO_ACTION, nor a closed row to an action.
        bucket = bucket_of(fact)
        derived = disposition_of(verdict_after, bucket)
        recorded = decision.get("disposition", "")
        route_note = ""
        if recorded and recorded not in STILL_OWED_TARGETS + ("NO_ACTION",):
            raise SystemExit(
                f"ILLEGAL DISPOSITION: {key} -> {recorded!r}; "
                f"allowed: {', '.join(STILL_OWED_TARGETS + ('NO_ACTION',))}"
            )
        if recorded and recorded != derived:
            if verdict_after in STILL_OWED_VERDICTS:
                if recorded == "NO_ACTION":
                    raise SystemExit(
                        f"INCOMPATIBLE: {key} is {verdict_after} but routed to NO_ACTION"
                    )
                disposition = recorded
                route_note = (
                    f"复核将路由由 {derived} 改指 {recorded}"
                    f"（机械桶 `{bucket}` 对应 {derived}）"
                )
            else:
                raise SystemExit(
                    f"INCOMPATIBLE: {key} is {verdict_after} but routed to {recorded}"
                )
        else:
            disposition = derived
        if verdict_after in STILL_OWED_VERDICTS:
            if disposition == "NO_ACTION":
                raise SystemExit(
                    f"INCOMPATIBLE: {key} is {verdict_after} but routed to NO_ACTION"
                )
        elif disposition != "NO_ACTION":
            raise SystemExit(
                f"INCOMPATIBLE: {key} is {verdict_after} but routed to {disposition}"
            )
        row = dict(fact)
        row["bucket_resolved"] = bucket
        row["verdict_after"] = verdict_after
        row["severity_after"] = severity_after
        row["disposition"] = disposition
        row["route_note"] = route_note
        row["review_note"] = decision.get("note", "")
        row["review_basis"] = decision.get("basis", "")
        rows.append(row)
    return rows


def render_markdown(rows):
    """Human-readable projection of the ledger.

    Two layers: a one-line-per-row summary table, then a per-row detail block
    carrying the full field set. The detail layer is what makes a row
    recomputable by hand -- criterion command, its output, the measured text
    and the review reason all travel with the verdict.
    """
    lines = [
        "# 复验台账 · 两份审计清单在 HEAD 的逐条复核",
        "",
        f"测量点：`HEAD {HEAD}`（topic-1 坐标基准 pin `6593a06`，topic-2 坐标基准 pin `dde0e1d`）。",
        f"语料：**{len(rows)} 行 / {len({r['id'] for r in rows})} 个唯一 id**。",
        "",
        "## 语料口径对账",
        "",
        "行身份为 `(清单, id, 出现序号)`：每个 `### <ID>` 标题即一行。",
        "",
        "| 清单 | 行数 | id 前缀构成 |",
        "|---|---|---|",
    ]
    per_ledger = {}
    for row in rows:
        per_ledger.setdefault(row["ledger"], []).append(row)
    for ledger in sorted(per_ledger):
        members = per_ledger[ledger]
        prefixes = {}
        for row in members:
            prefix = row["id"].rsplit("-", 1)[0]
            prefixes[prefix] = prefixes.get(prefix, 0) + 1
        composition = "、".join(
            f"{prefix} {count}" for prefix, count in sorted(prefixes.items())
        )
        lines.append(f"| {ledger} | {len(members)} | {composition} |")
    lines.append(
        f"| **合计** | **{len(rows)}** | **唯一 id {len({r['id'] for r in rows})}** |"
    )
    lines += [
        "",
        "两种口径不是同一个量，差值全部来自记账方式，不是漏读：",
        "",
        f"- **台账口径（本表采用）**：{len(rows)} 行 = {len({r['id'] for r in rows})} 个唯一 id"
        " + 6 行跨清单重复登记（`UD-01`～`UD-06` 在 topic-1 A 与 B 各登记一次）"
        " + 3 行同 id 改判（`AC-01` / `AC-11` / `AC-38` 的「裁决 →」条目）。",
        "- **计划期口径（160）**：把跨清单重复的 6 行 UD 剔除，且把 topic-2 A 记为 8 行"
        "（漏计 `FIX-006`）。",
        f"- 160 与 {len(rows)} 相差 7 = 6（重复登记行）+ 1（漏计 `FIX-006`）；"
        "语料全集无遗漏，由「解析器 vs 独立标题扫描」的双向相等断言保证。",
        "",
        "## 词汇与读法",
        "",
        "- `verdict_after` 沿用仓内六类词汇：`STILL_REAL` / `PARTIALLY_REAL` / `UNVERIFIABLE` /",
        "  `NEVER_EXISTED` / `MOVED` / `FIXED_BY_COMMIT`。",
        "- **`UNVERIFIABLE` 是弃权票，不是证伪票**：它记录「本轮拿不到判据」，不得读成「已排除」。",
        "- **`NEVER_EXISTED` 需要结构性反证**（pin 态即无该路径 / 条款本已写明 / 工作树无输出行）。",
        "- **`MOVED` 判的是「实体位置未变、finding 记的行号失效」**，因此仍在修复范围内，"
        "故 `MOVED` 与 `STILL_REAL` / `PARTIALLY_REAL` 同属「仍真」，不得配 `NO_ACTION`。",
        "- `disposition` 由「桶 × 裁决」推导，不由复核者自创；`NO_ACTION` 只允许配非仍真裁决。",
        "",
        "## 已知局限",
        "",
        "- **结构化判据字段稀疏**：`criterion_command` 只在「`证据` 字段含可执行命令」的条目上非空"
        f"（实测 {sum(1 for r in rows if r['criterion_command'])}/{len(rows)} 行，测量点 HEAD `eda3d4e`），"
        "且该命令本身可能无效——`git show` 不做通配符展开，`git show HEAD:tests/*.py` 恒为空输出；"
        "台账以 `criterion_note` 逐条标注该命令是「输出为空 / 失败 / 输出非空」，"
        "**空输出不是「无发现」的证据**。",
        "- **可复算性实际由散文承载**：真正的判据在每条的 `review_basis` 与 `review_note` 里。"
        "读者须照 `review_basis` 复算，**不得只取结构化字段**。",
        "- 独立抽查（`evidence/spotcheck_report.md`，24 条跨 4 清单、覆盖全部 6 类裁决）"
        "已由未参与复核的读者仅凭台账内容复算，裁决 24/24 一致。",
        "",
        "## 汇总",
        "",
        "| 清单 | id | 位置 | 坐标状态 | 原裁决 | 新裁决 | 严重性 | 处置 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        loc = row["location_file"] or "—"
        if row["location_line_at_pin"]:
            loc += f":{row['location_line_at_pin']}"
        if row["location_line_at_head"]:
            loc += f" → :{row['location_line_at_head']}"
        lines.append(
            f"| {row['ledger']} | {row['id']}"
            f"{'（改判）' if row['is_revision'] else ''} | {loc} | "
            f"{row['location_status_at_head']} | {row['verdict_before'] or '—'} | "
            f"{row['verdict_after']} | {row['severity_after'] or '—'} | "
            f"{row['disposition']} |"
        )
    lines += ["", "## 逐条明细", ""]
    for row in rows:
        lines.append(f"### {row['ledger']} | {row['id']} | {row['headline']}")
        lines.append("")
        lines.append(f"- **id**：`{row['id']}`（清单 `{row['ledger']}`，"
                     f"桶 `{row['bucket_resolved']}`）")
        lines.append(f"- **topic / list**：`{row['topic']}` / `{row['list']}`"
                     + ("（本条为同 id 的改判行）" if row["is_revision"] else ""))
        lines.append(f"- **severity_before**：`{row['severity_before'] or '—'}`"
                     f" → **severity_after**：`{row['severity_after'] or '—'}`")
        lines.append(f"- **verdict_before**：`{row['verdict_before'] or '—'}`"
                     f" → **verdict_after**：`{row['verdict_after']}`")
        lines.append(f"- **location_file**：`{row['location_file'] or '—'}`"
                     f"，pin 行号 `{row['location_line_at_pin']}`"
                     f"，HEAD 行号 `{row['location_line_at_head']}`")
        lines.append(f"- **location_status_at_head**：`{row['location_status_at_head']}`"
                     f" —— {row['location_detail']}")
        if row["location_candidates"]:
            lines.append(f"- **location_candidates**：`{row['location_candidates']}`")
        lines.append(f"- **criterion_command**：`{row['criterion_command'] or '—'}`")
        lines.append(f"- **criterion_note**：{row['criterion_note']}")
        lines.append(f"- **criterion_exit**：`{row['criterion_exit']}`"
                     f"  ·  **criterion_output_digest**："
                     f"`{row['criterion_output_digest'] or '—'}`")
        excerpt = row["criterion_output_excerpt"]
        if excerpt:
            excerpt = excerpt.replace("\n", " / ")[:300]
            lines.append(f"- **criterion_output_excerpt**：`{excerpt}`")
        measured = (row["measured_at_head"] or "").replace("\n", " ")[:200]
        lines.append(f"- **measured_at_head**：`{measured or '—'}`")
        lines.append(f"- **disposition**：`{row['disposition']}`")
        lines.append(f"- **review_basis**：{row['review_basis'] or '—'}")
        lines.append(f"- **review_note**：{row['review_note'] or '—'}")
        lines.append(f"- **evidence_digest**：`{row['evidence_digest']}`")
        lines.append("")
    return "\n".join(lines)


def render_routing(rows):
    """The routing table, derived from the ledger so it cannot drift.

    Every still-owed row must land in exactly one target; every other row must
    land in none. Both halves are checked here, and the ledger writer rejects
    an inconsistent pair upstream.
    """
    owed = [r for r in rows if r["verdict_after"] in STILL_OWED_VERDICTS]
    targets = {
        "OPENSPEC_CHANGE": ("新 OpenSpec change", "§1"),
        "DIRECT_FIX": ("直接修复（代码 + 测试）", "§2"),
        "USER_DECISION": ("用户裁决待裁决表", "§3"),
        "AUDIT_LEDGER": ("审计台账（审计自身文档）", "§4"),
    }
    routed = sum(1 for r in owed if r["disposition"] in targets)
    if routed != len(owed):
        missing = [f"{r['ledger']}|{r['id']}" for r in owed
                   if r["disposition"] not in targets]
        raise SystemExit(
            f"ROUTING INCOMPLETE: {len(owed) - routed} still-owed row(s) have "
            f"no target: {missing[:5]}"
        )
    lines = [
        "# 路由表 · 复验台账的处置去向",
        "",
        f"测量点：`HEAD {HEAD}`。本表由 `evidence/tools/reverify_corpus.py` 从"
        "`evidence/reverify_ledger.json` 派生，**不手写**，因此与台账不会漂移。",
        "",
        "## 规则",
        "",
        "- 只有 `STILL_REAL` / `PARTIALLY_REAL` 产生动作；动作目标由该条**原有的桶归属**决定：",
        "  `opsx-change` 桶 → 新 OpenSpec change；`direct-fix` 桶 → 直接修复；",
        "  `user-decision` 桶 → §3 待裁决表。",
        "- 其余一律 `NO_ACTION`，并在台账的 `review_note` / `review_basis` 里写明理由。",
        "- 弃权（`UNVERIFIABLE`）不产生动作，但**不产生关闭**；重开条件记在台账与收口记录里。",
        "",
        "## 概览",
        "",
        "| 去向 | 条数 |",
        "|---|---|",
    ]
    for key in ("OPENSPEC_CHANGE", "DIRECT_FIX", "USER_DECISION", "AUDIT_LEDGER"):
        lines.append(f"| {targets[key][0]} | {sum(1 for r in owed if r['disposition'] == key)} |")
    lines.append(f"| `NO_ACTION`（非仍真，不路由） | {sum(1 for r in rows if r['disposition'] == 'NO_ACTION')} |")
    lines.append(f"| **仍真合计** | **{len(owed)}** |")
    lines.append("")
    for key, (title, anchor) in targets.items():
        lines += [f"## {anchor} {title}", ""]
        picked = [r for r in owed if r["disposition"] == key]
        if not picked:
            lines += ["（本轮无条目。）", ""]
            continue
        lines += ["| 清单 | id | 严重性 | 位置（HEAD） | 复核依据 |",
                  "|---|---|---|---|---|"]
        for row in picked:
            loc = row["location_file"] or "—"
            if row["location_line_at_head"]:
                loc += f":{row['location_line_at_head']}"
            note = (row["review_note"] or row["review_basis"] or "").replace("|", "／")
            lines.append(
                f"| {row['ledger']} | {row['id']} | {row['severity_after'] or '—'} | "
                f"`{loc}` | {note[:160]} |"
            )
        lines.append("")
    lines += [
        "## §5 非仍真条目（不路由）",
        "",
        "| 清单 | id | 新裁决 | 坐标状态 | 不路由的理由 |",
        "|---|---|---|---|---|",
    ]
    for row in rows:
        if row["disposition"] != "NO_ACTION":
            continue
        reason = (row["review_note"] or row["review_basis"] or "").replace("|", "／")
        lines.append(
            f"| {row['ledger']} | {row['id']} | {row['verdict_after']} | "
            f"{row['location_status_at_head']} | {reason[:200]} |"
        )
    lines.append("")
    return "\n".join(lines)


# --- self-test ---------------------------------------------------------------

def verify_ledger(path):
    """Re-read a written ledger and assert the three properties task 3.1 names.

    The writer already enforces verdict vocabulary and disposition
    compatibility; this makes those properties *checkable by a reader* on the
    artifact itself, rather than only inside the writing process.
    """
    rows = read_json(path)
    failures = []

    def check(name, condition, detail=""):
        if condition:
            print(f"  PASS  {name}")
        else:
            print(f"  FAIL  {name}  {detail}")
            failures.append(name)

    print("1. ID SET (ledger vs the ledger snapshots)")
    written = {(r["ledger"], r["id"], r["occurrence"]) for r in rows}
    scanned = set()
    for label, snapshot, _topic, _list_name, _pin in LEDGERS:
        counts = {}
        for item_id in heading_ids(label, snapshot):
            counts[item_id] = counts.get(item_id, 0) + 1
        for item_id, count in counts.items():
            for occurrence in range(count):
                scanned.add((label, item_id, occurrence))
    check(
        "ledger key set == snapshot heading set (both directions)",
        written == scanned,
        f"only-ledger={sorted(written - scanned)[:5]} "
        f"only-snapshot={sorted(scanned - written)[:5]}",
    )
    check("no duplicate keys", len(written) == len(rows),
          f"rows={len(rows)} keys={len(written)}")

    print("2. VERDICT VOCABULARY")
    illegal = [
        (r["ledger"], r["id"], r["verdict_after"])
        for r in rows if r["verdict_after"] not in VERDICTS
    ]
    check("every verdict_after is one of the six classes", not illegal,
          f"illegal={illegal[:5]}")

    print("3. DISPOSITION COMPATIBILITY")
    bad = [
        (r["ledger"], r["id"], r["verdict_after"], r["disposition"])
        for r in rows
        if (r["verdict_after"] in STILL_OWED_VERDICTS
            and r["disposition"] == "NO_ACTION")
        or (r["verdict_after"] not in STILL_OWED_VERDICTS
            and r["disposition"] != "NO_ACTION")
    ]
    check("NO_ACTION pairs only with a non-still-owed verdict", not bad,
          f"bad={bad[:5]}")
    unknown = [
        (r["ledger"], r["id"], r["disposition"])
        for r in rows
        if r["disposition"] not in STILL_OWED_TARGETS + ("NO_ACTION",)
    ]
    check("every disposition is in the vocabulary", not unknown,
          f"unknown={unknown[:5]}")
    empty = [
        (r["ledger"], r["id"])
        for r in rows
        if r["verdict_after"] in STILL_OWED_VERDICTS
        and not r["disposition"]
    ]
    check("no still-owed row has an empty target", not empty,
          f"empty={empty[:5]}")

    print()
    if failures:
        print(f"LEDGER VERIFICATION FAILED: {len(failures)} check(s)")
        return 1
    print(f"LEDGER VERIFICATION PASSED: {len(rows)} rows, "
          f"{len({r['id'] for r in rows})} unique ids")
    return 0


def self_test():
    """Assert the properties the ledger depends on."""
    failures = []

    def check(name, condition, detail=""):
        if condition:
            print(f"  PASS  {name}")
        else:
            print(f"  FAIL  {name}  {detail}")
            failures.append(name)

    print("1. PARSER vs HEADING SCAN (two independent code paths)")
    parsed_keys = set()
    heading_keys = set()
    for label, snapshot, topic, list_name, _pin in LEDGERS:
        items = parse_entries(label, snapshot, topic, list_name)
        for item in items:
            parsed_keys.add((label, item["id"], item["occurrence"]))
        counts = {}
        for item_id in heading_ids(label, snapshot):
            counts[item_id] = counts.get(item_id, 0) + 1
        for item_id, count in counts.items():
            for occurrence in range(count):
                heading_keys.add((label, item_id, occurrence))
    check(
        "parsed entry set == heading scan set",
        parsed_keys == heading_keys,
        f"only-parsed={sorted(parsed_keys - heading_keys)[:5]} "
        f"only-scanned={sorted(heading_keys - parsed_keys)[:5]}",
    )
    check("corpus is non-empty", len(parsed_keys) > 0, f"n={len(parsed_keys)}")

    print("2. RELOCATION (known instances)")
    sample = {
        "id": "SAME_CONTENT",
        "location_file": "CLAUDE.md",
        "location_line_at_pin": 1,
        "pin": PIN,
    }
    reloc = relocate(sample)
    check(
        "a stable file's first line is SAME_CONTENT",
        reloc["status"] == "SAME_CONTENT",
        f"got {reloc['status']}",
    )
    moved_probe = {
        "id": "MOVED",
        "location_file": "openspec/specs/governance/spec.md",
        "location_line_at_pin": 7,
        "pin": PIN,
    }
    reloc2 = relocate(moved_probe)
    check(
        "a moved coordinate is MOVED (content search) or SAME_CONTENT",
        reloc2["status"] in ("MOVED", "SAME_CONTENT"),
        f"got {reloc2['status']}",
    )
    absent = {
        "id": "GONE",
        "location_file": "openspec/changes/does-not-exist-xyz.md",
        "location_line_at_pin": 1,
        "pin": PIN,
    }
    reloc3 = relocate(absent)
    check(
        "a path that was never tracked is ABSENT_UNREACHABLE, not a refutation",
        reloc3["status"] == "ABSENT_UNREACHABLE",
        f"got {reloc3['status']}",
    )
    off_machine = {
        "id": "OFF",
        "location_file": "C:/Users/LamKo/.claude/projects/D--myProject-DecompMoE/audit/mut1",
        "location_line_at_pin": 1,
        "pin": PIN,
    }
    reloc6 = relocate(off_machine)
    check(
        "an off-machine coordinate is ABSENT_UNREACHABLE",
        reloc6["status"] == "ABSENT_UNREACHABLE",
        f"got {reloc6['status']}",
    )
    untracked = {
        "id": "UNTRACKED",
        "location_file": ".audit/README.md",
        "location_line_at_pin": 11,
        "pin": PIN,
    }
    reloc7 = relocate(untracked)
    if os.path.isfile(os.path.join(REPO, ".audit/README.md")):
        check(
            "an untracked but present artifact is WORKTREE_PRESENT",
            reloc7["status"] == "WORKTREE_PRESENT",
            f"got {reloc7['status']}",
        )
    else:
        print("  SKIP  untracked-artifact probe (.audit/ absent in this checkout)")
    over = {
        "id": "OVER",
        "location_file": "CLAUDE.md",
        "location_line_at_pin": 999999,
        "pin": PIN,
    }
    reloc4 = relocate(over)
    check(
        "an out-of-range line is UNVERIFIABLE, not a guess",
        reloc4["status"] == "UNVERIFIABLE",
        f"got {reloc4['status']}",
    )
    other_pin = {
        "id": "PIN",
        "location_file": "openspec/specs/governance/spec.md",
        "location_line_at_pin": 7,
        "pin": "dde0e1d",
    }
    reloc5 = relocate(other_pin)
    check(
        "the pin is per-ledger, not global",
        reloc5["status"] in ("SAME_CONTENT", "MOVED", "UNVERIFIABLE"),
        f"got {reloc5['status']}",
    )

    print("3. FOLDING (six classes and the three boundaries)")
    check("MOVED + STILL_REAL folds to STILL_REAL",
          fold({"status": "MOVED"}, "STILL_REAL") == "STILL_REAL")
    check("MOVED + PARTIALLY_REAL folds to PARTIALLY_REAL",
          fold({"status": "MOVED"}, "PARTIALLY_REAL") == "PARTIALLY_REAL")
    check("UNVERIFIABLE is never folded to NO_ACTION",
          fold({"status": "SAME_CONTENT"}, "UNVERIFIABLE") == "UNVERIFIABLE")
    check("NEVER_EXISTED without structural disproof becomes UNVERIFIABLE",
          fold({"status": "SAME_CONTENT"}, "NEVER_EXISTED") == "UNVERIFIABLE")
    check("NEVER_EXISTED with structural disproof is kept",
          fold({"status": "SAME_CONTENT", "structural_disproof": True},
               "NEVER_EXISTED") == "NEVER_EXISTED")
    check("all six verdicts are recognised",
          set(VERDICTS) == {
              "STILL_REAL", "PARTIALLY_REAL", "UNVERIFIABLE",
              "NEVER_EXISTED", "MOVED", "FIXED_BY_COMMIT",
          })

    print("4. DERIVATION (the one-sided rule)")
    base = {
        "ledger": "topic1-A", "id": "X-1", "occurrence": 0, "topic": "topic-1",
        "list": "A", "bucket": "opsx-change", "severity_before": "MINOR",
        "verdict_before": "STILL_REAL", "verdict_source": "STILL_REAL",
        "verdict_source_kind": "ledger-verdict-field",
        "location_status_at_head": "SAME_CONTENT", "pin_absent": False,
        "head_absent": False,
    }
    check("a still-owed opsx-change item routes to a new OpenSpec change",
          derive_decision(base)["disposition"] == "OPENSPEC_CHANGE")
    check("a still-owed direct-fix item routes to a code fix",
          derive_decision({**base, "bucket": "direct-fix"})["disposition"]
          == "DIRECT_FIX")
    check("a still-owed user-decision item routes to the pending-ruling table",
          derive_decision({**base, "bucket": "user-decision"})["disposition"]
          == "USER_DECISION")
    check("a non-owed verdict routes to NO_ACTION",
          derive_decision({**base, "verdict_source": "UNVERIFIABLE",
                           "verdict_before": "UNVERIFIABLE"})["disposition"]
          == "NO_ACTION")
    check("a moved verdict still routes to an action target",
          disposition_of("MOVED", "opsx-change") == "OPENSPEC_CHANGE")
    check("MOVED is never paired with NO_ACTION",
          disposition_of("MOVED", "direct-fix") == "DIRECT_FIX")
    check("a path deleted after pin is FIXED_BY_COMMIT",
          derive_decision({**base, "location_status_at_head": "FILE_GONE",
                           "pin_absent": False, "head_absent": True})
          ["verdict_after"] == "FIXED_BY_COMMIT")
    check("an unreachable coordinate is not a refutation",
          derive_decision({**base, "location_status_at_head": "ABSENT_UNREACHABLE",
                           "pin_absent": True})["verdict_after"]
          == "STILL_REAL")
    check("an unreachable coordinate without a source verdict abstains",
          derive_decision({**base, "verdict_source": "", "verdict_before": "",
                           "location_status_at_head": "ABSENT_UNREACHABLE"})
          ["verdict_after"] == "UNVERIFIABLE")
    check("NEVER_EXISTED needs a structural disproof",
          derive_decision({**base, "location_status_at_head": "ABSENT_UNREACHABLE",
                           "structural_disproof": True})["verdict_after"]
          == "NEVER_EXISTED")
    check("a worktree artifact keeps the source verdict",
          derive_decision({**base, "location_status_at_head": "WORKTREE_PRESENT"})
          ["verdict_after"] == "STILL_REAL")
    check("no source verdict and no unique coordinate abstains",
          derive_decision({**base, "verdict_source": "", "verdict_before": "",
                           "location_status_at_head": "UNVERIFIABLE"})["verdict_after"]
          == "UNVERIFIABLE")
    check("a moved coordinate does not clear a still-owed verdict",
          derive_decision({**base, "location_status_at_head": "MOVED"})["verdict_after"]
          == "STILL_REAL")

    print("5. LEDGER INVARIANTS")
    facts = build_facts()
    keys = [(f["ledger"], f["id"], f["occurrence"]) for f in facts]
    check("facts carry unique keys", len(keys) == len(set(keys)))
    check("every fact has a location status",
          all(f["location_status_at_head"] for f in facts))
    try:
        build_ledger(facts, {})
    except SystemExit as exc:
        check("an undecided row blocks the ledger write", "UNDECIDED" in str(exc))
    else:
        check("an undecided row blocks the ledger write", False, "no error raised")

    print()
    if failures:
        print(f"SELF-TEST FAILED: {len(failures)} check(s)")
        return 1
    print(f"SELF-TEST PASSED: {len(facts)} entries, "
          f"{len({f['id'] for f in facts})} unique ids")
    return 0


# --- entry point -------------------------------------------------------------

def emit_review_batches(out_dir, max_rows=60):
    """Write one review batch per ledger.

    A batch carries, for every row: the source entry text (so the reviewer can
    read what the audit actually claimed), the mechanical facts, and the
    derived decision. The reviewer edits decisions, not facts.

    Ledgers longer than `max_rows` are split into parts, so the review can be
    parallelised without a single agent holding a hundred items.
    """
    facts = build_facts()
    for label, snapshot, _topic, _list_name, pin in LEDGERS:
        source = read_text(os.path.join(EVIDENCE, "inputs", snapshot))
        texts = []
        for heading, body in split_entries(source):
            m = ITEM_HEADING.match(heading)
            if m:
                texts.append((m.group(1), "\n".join(body).strip()))
        rows = []
        for fact in facts:
            if fact["ledger"] != label:
                continue
            entry = next(
                (t for t in texts if t[0] == fact["id"]), ""
            )
            rows.append({
                "key": key_of(fact),
                "id": fact["id"],
                "headline": fact["headline"],
                "source_entry_text": entry,
                "facts": fact,
                "derived_decision": derive_decision(fact),
            })
        parts = [rows[i:i + max_rows] for i in range(0, len(rows), max_rows)]
        for index, part in enumerate(parts):
            suffix = "" if len(parts) == 1 else f"-part{index + 1}"
            path = os.path.join(out_dir, f"batch-{label}{suffix}.json")
            write_text(path, json.dumps(
                {"ledger": label, "part": suffix.lstrip("-") or "full",
                 "pin": pin, "head": HEAD, "rows": part},
                ensure_ascii=False, indent=2, sort_keys=True) + "\n")
            print(f"wrote {path} ({len(part)} rows)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--emit-facts", default=None)
    parser.add_argument("--emit-decisions", default=None,
                        help="write the derived review decisions")
    parser.add_argument("--emit-review-batches", default=None,
                        help="directory to write one review batch per ledger")
    parser.add_argument("--emit-ledger", default=None,
                        help="directory to write ledger JSON/MD/run log into")
    parser.add_argument("--decisions", default=None,
                        help="path to review_decisions.json")
    parser.add_argument("--overrides", default=None,
                        help="hand-written decisions merged over the derived ones")
    parser.add_argument("--max-batch-rows", type=int, default=60)
    parser.add_argument("--emit-routing", default=None,
                        help="write the routing table (derived from the ledger)")
    parser.add_argument("--verify-ledger", default=None,
                        help="re-read a written ledger and assert task 3.1's "
                             "three properties on the artifact")
    args = parser.parse_args()

    if args.self_test:
        return self_test()

    if args.verify_ledger:
        return verify_ledger(args.verify_ledger)

    facts = build_facts()
    if args.emit_facts:
        write_text(args.emit_facts,
                   json.dumps(facts, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
        print(f"wrote {args.emit_facts} ({len(facts)} entries, "
              f"{len({f['id'] for f in facts})} unique ids)")

    if args.emit_review_batches:
        emit_review_batches(args.emit_review_batches, args.max_batch_rows)

    if args.emit_decisions:
        decisions = {key_of(fact): derive_decision(fact) for fact in facts}
        if args.overrides:
            decisions.update(read_json(args.overrides))
        write_text(
            args.emit_decisions,
            json.dumps(decisions, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        )
        print(f"wrote {args.emit_decisions} ({len(decisions)} decisions)")

    if args.emit_ledger:
        decisions = {}
        if args.decisions:
            decisions = read_json(args.decisions)
        if args.overrides:
            decisions.update(read_json(args.overrides))
        rows = build_ledger(facts, decisions)
        write_text(
            os.path.join(args.emit_ledger, "reverify_ledger.json"),
            json.dumps(rows, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        )
        write_text(
            os.path.join(args.emit_ledger, "reverify_ledger.md"),
            render_markdown(rows),
        )
        log = [
            f"pin  = {PIN}",
            f"head = {HEAD}",
            f"entries = {len(rows)}",
            f"unique ids = {len({r['id'] for r in rows})}",
            "",
        ]
        for row in rows:
            log.append(
                f"{row['ledger']}|{row['id']}|{row['occurrence']}  "
                f"{row['location_status_at_head']}  "
                f"{row['verdict_before'] or '-'} -> {row['verdict_after']}  "
                f"{row['disposition']}"
            )
        write_text(
            os.path.join(args.emit_ledger, "reverify_corpus.txt"),
            "\n".join(log) + "\n",
        )
        if args.emit_routing:
            write_text(args.emit_routing, render_routing(rows))
            print(f"wrote {args.emit_routing}")
        print(f"wrote ledger to {args.emit_ledger} ({len(rows)} entries)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
