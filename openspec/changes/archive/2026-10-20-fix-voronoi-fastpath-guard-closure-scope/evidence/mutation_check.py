#!/usr/bin/env python3
"""Mutation harness: prove the REBUILT guards DISCRIMINATE, not merely pass.

A guard that only ever goes green is not a guard. For each mutation this
harness

  1. reads the target file's original BYTES,
  2. applies a named textual mutation (each anchor must occur exactly once,
     so a drifted source fails loudly instead of silently skipping),
  3. runs the ONE pytest node that is supposed to catch the mutation,
  4. asserts the expected outcome — and asserts that the captured output
     carries the GUARD'S OWN message rather than some unrelated numeric
     mismatch (this is what makes a case an ISOLATION proof: the guard that
     is supposed to fire is the one that fires),
  5. restores the original bytes in a `finally` block and verifies the
     restore byte-for-byte.

The harness exits non-zero if any expectation is violated, and leaves the
working tree exactly as it found it.

Every case here corresponds to a mutation the adversarial review of
`2026-10-20-fix-guard-gaps-voronoi-table-config-fields-eps-default`
demonstrated SURVIVING the first implementation of the guards:

  N2  helper-local correct-valued table   (review's BLOCKER)
  N3  int-keyed table in a helper
  N4  `0.9076000000000001` — refuted angle plus float noise
  N5  `0.38012` — a different number whose text contains `0.380`
  N6  `10.380` — the refuted radius as a suffix
  N7  `_inv = math.atan` alias inside the function body
  N8  `from math import atan as _atan` — module-level import alias
  N9  `_inv = math.atan` — module-level assignment alias
  N10 `d_c ** 0.5` — the `**` spelling, with the value left correct

Usage:
    uv run python openspec/changes/2026-10-20-fix-voronoi-fastpath-guard-closure-scope/evidence/mutation_check.py
    uv run python openspec/changes/2026-10-20-fix-voronoi-fastpath-guard-closure-scope/evidence/mutation_check.py --only N2
"""

from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import cast

ROOT = Path(__file__).resolve().parents[4]
SPHERE = ROOT / "src" / "decompmoe" / "sphere.py"

_RETURN = "    return _cap_radius(1.0 / num_experts, signature_dim)\n"
_DEF = "def canonical_voronoi_angle(num_experts: int, signature_dim: int) -> float:"
_IMPORTS = "import math\n\nimport torch\n"

#: The guard messages each mutation must produce. A case only counts as an
#: isolation proof when the guard that is SUPPOSED to fire is the one that
#: fires — hence the needle check, not just a non-zero exit code.
NEEDLE_TABLE = "must have no hard-coded fast path"
NEEDLE_LITERAL = "must not contain the literal"
NEEDLE_SHORTCUT = "must solve by bisection on the defining equation"


def _once(text: str, anchor: str) -> str:
    """Assert the anchor occurs exactly once, then return the text."""
    count = text.count(anchor)
    if count != 1:
        raise SystemExit(f"anchor must occur exactly once (found {count}): {anchor!r}")
    return text


def _n1(src: str) -> str:
    """A module-level table with the CORRECT values + a fast-path return.

    Behaviourally indistinguishable from bisection, so only a STRUCTURAL
    guard can catch it.
    """
    src = _once(src, _DEF)
    src = _once(src, _RETURN)
    table = (
        "_T: dict[tuple[int, int], float] = {\n"
        "    (16, 16): 1.1735474259197175,\n"
        "    (64, 16): 1.0205068247837132,\n"
        "}\n\n\n"
    )
    src = src.replace(_DEF, table + _DEF)
    fast = (
        "    _key = (num_experts, signature_dim)\n"
        "    if _key in _T:\n"
        "        return _T[_key]\n"
    )
    return src.replace(_RETURN, fast + _RETURN)


def _n2(src: str) -> str:
    """The review's BLOCKER: the table lives in a HELPER, with correct values.

    The function delegates to it, so a guard scoped to the function's own
    body never sees the table — only a rule that follows the call closure
    can.
    """
    src = _once(src, _DEF)
    src = _once(src, _RETURN)
    helper = (
        "def _canonical_voronoi_fast(num_experts, signature_dim):\n"
        "    _FAST = {(16, 16): 1.1735474259197175, (64, 16): 1.0205068247837132}\n"
        "    return _FAST.get((num_experts, signature_dim))\n\n\n"
    )
    src = src.replace(_DEF, helper + _DEF)
    fast = (
        "    hit = _canonical_voronoi_fast(num_experts, signature_dim)\n"
        "    if hit is not None:\n"
        "        return hit\n"
    )
    return src.replace(_RETURN, fast + _RETURN)


def _n3(src: str) -> str:
    """An INT-keyed table in a helper — the `(N_e, d_c)` shape is absent.

    A shape-anchored rule keyed on the `(N_e, d_c)` 2-tuple cannot see it;
    the single-return and constant-key rules must.
    """
    src = _once(src, _DEF)
    src = _once(src, _RETURN)
    helper = (
        "def _canonical_voronoi_fast(num_experts, signature_dim):\n"
        "    _FAST = {16: 1.1735474259197175, 64: 1.0205068247837132}\n"
        "    return _FAST.get(num_experts)\n\n\n"
    )
    src = src.replace(_DEF, helper + _DEF)
    fast = (
        "    hit = _canonical_voronoi_fast(num_experts, signature_dim)\n"
        "    if hit is not None:\n"
        "        return hit\n"
    )
    return src.replace(_RETURN, fast + _RETURN)


def _n4(src: str) -> str:
    """`0.9076000000000001` — the refuted angle plus float noise.

    A boundary-exact matcher misses it; the Scenario's prescribed raw grep
    must not.
    """
    src = _once(src, _RETURN)
    return src.replace(_RETURN, _RETURN + "    _x = 0.9076000000000001\n")


def _n5(src: str) -> str:
    """`0.38012` — a DIFFERENT number whose text contains `0.380`.

    The Scenario prescribes a grep, and a grep is a substring match, so
    this MUST be a hit. The case pins that consequence explicitly: the
    guard is the spec's check verbatim, not a value-level refinement.
    """
    src = _once(src, _RETURN)
    return src.replace(_RETURN, _RETURN + "    _x = 0.38012\n")


def _n6(src: str) -> str:
    """`10.380` — the refuted radius as a SUFFIX of another number."""
    src = _once(src, _RETURN)
    return src.replace(_RETURN, _RETURN + "    _x = 10.380\n")


def _n7(src: str) -> str:
    """`_inv = math.atan` inside the function body — an alias, not a call.

    The old source axis only looked at `Call.func`, so the alias slipped
    through; the returned value is untouched, which is what makes this an
    isolation proof for the SOURCE axis.
    """
    src = _once(src, _RETURN)
    return src.replace(
        _RETURN,
        "    _inv = math.atan\n    _dead = _inv(math.pi / 16)\n" + _RETURN,
    )


def _n8(src: str) -> str:
    """`from math import atan as _atan` — a module-level IMPORT alias.

    The function body sees only the local name `_atan`, so this can only be
    caught by a rule that looks at the module's imports.
    """
    src = _once(src, _IMPORTS)
    src = _once(src, _RETURN)
    src = src.replace(_IMPORTS, "import math\nfrom math import atan as _atan\n\nimport torch\n")
    return src.replace(_RETURN, "    _dead = _atan(math.pi / 16)\n" + _RETURN)


def _n9(src: str) -> str:
    """`_inv = math.atan` at MODULE level — an assignment alias."""
    src = _once(src, _DEF)
    src = _once(src, _RETURN)
    src = src.replace(_DEF, "_inv = math.atan\n\n\n" + _DEF)
    return src.replace(_RETURN, "    _dead = _inv(math.pi / 16)\n" + _RETURN)


def _n10(src: str) -> str:
    """`d_c ** 0.5` — the `**` spelling, with the returned value left correct."""
    src = _once(src, _RETURN)
    return src.replace(
        _RETURN,
        "    _shortcut = math.atan(math.pi / (signature_dim ** 0.5))\n" + _RETURN,
    )


def _n11(src: str) -> str:
    """No mutation at all — the baseline the other mutations are read against."""
    return src


MUTATIONS: list[dict[str, object]] = [
    {
        "id": "N1",
        "target": SPHERE,
        "apply": _n1,
        "node": "tests/test_sphere.py::test_canonical_voronoi_angle_has_no_constant_return_path",
        "expect": "fail",
        "needle": NEEDLE_TABLE,
        "why": "a module-level correct-valued table must be caught structurally",
    },
    {
        "id": "N2",
        "target": SPHERE,
        "apply": _n2,
        "node": "tests/test_sphere.py::test_canonical_voronoi_angle_has_no_constant_return_path",
        "expect": "fail",
        "needle": NEEDLE_TABLE,
        "why": "the review's BLOCKER: a HELPER-owned table must be caught too",
    },
    {
        "id": "N3",
        "target": SPHERE,
        "apply": _n3,
        "node": "tests/test_sphere.py::test_canonical_voronoi_angle_has_no_constant_return_path",
        "expect": "fail",
        "needle": NEEDLE_TABLE,
        "why": "an int-keyed table has no (N_e, d_c) shape and must still be caught",
    },
    {
        "id": "N4",
        "target": SPHERE,
        "apply": _n4,
        "node": "tests/test_sphere.py::test_no_hardcoded_table_values",
        "expect": "fail",
        "needle": NEEDLE_LITERAL,
        "why": "the refuted angle plus float noise must be caught by the raw grep",
    },
    {
        "id": "N5",
        "target": SPHERE,
        "apply": _n5,
        "node": "tests/test_sphere.py::test_no_hardcoded_table_values",
        "expect": "fail",
        "needle": NEEDLE_LITERAL,
        "why": "a grep is a substring match: 0.38012 is a hit by construction",
    },
    {
        "id": "N6",
        "target": SPHERE,
        "apply": _n6,
        "node": "tests/test_sphere.py::test_no_hardcoded_table_values",
        "expect": "fail",
        "needle": NEEDLE_LITERAL,
        "why": "the refuted radius as a suffix must be caught by the raw grep",
    },
    {
        "id": "N7",
        "target": SPHERE,
        "apply": _n7,
        "node": "tests/test_sphere.py::test_canonical_voronoi_angle_not_arctan_shortcut",
        "expect": "fail",
        "needle": NEEDLE_SHORTCUT,
        "why": "an alias inside the body must be caught by the SOURCE axis",
    },
    {
        "id": "N8",
        "target": SPHERE,
        "apply": _n8,
        "node": "tests/test_sphere.py::test_canonical_voronoi_angle_not_arctan_shortcut",
        "expect": "fail",
        "needle": NEEDLE_SHORTCUT,
        "why": "a module-level import alias must be caught",
    },
    {
        "id": "N9",
        "target": SPHERE,
        "apply": _n9,
        "node": "tests/test_sphere.py::test_canonical_voronoi_angle_not_arctan_shortcut",
        "expect": "fail",
        "needle": NEEDLE_SHORTCUT,
        "why": "a module-level assignment alias must be caught",
    },
    {
        "id": "N10",
        "target": SPHERE,
        "apply": _n10,
        "node": "tests/test_sphere.py::test_canonical_voronoi_angle_not_arctan_shortcut",
        "expect": "fail",
        "needle": NEEDLE_SHORTCUT,
        "why": "the `** 0.5` spelling must be caught, with the value left correct",
    },
    {
        "id": "N11",
        "target": SPHERE,
        "apply": _n11,
        "node": [
            "tests/test_sphere.py::test_no_hardcoded_table_values",
            "tests/test_sphere.py::test_canonical_voronoi_angle_has_no_constant_return_path",
            "tests/test_sphere.py::test_spherical_l2_normalize_default_eps_is_1e_6",
            "tests/test_sphere.py::test_canonical_voronoi_angle_not_arctan_shortcut",
        ],
        "expect": "pass",
        "needle": None,
        "why": "the unmutated baseline: all four guards must be green",
    },
]


def _run(nodes: str | list[str]) -> tuple[int, str]:
    ids = [nodes] if isinstance(nodes, str) else list(nodes)
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", *ids, "-q", "--no-header", "-p", "no:cacheprovider"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc.returncode, proc.stdout + proc.stderr


def _check(mutation: dict[str, object]) -> tuple[bool, str]:
    mid = str(mutation["id"])
    target = Path(cast("str", mutation["target"]))
    original = target.read_bytes()
    digest = hashlib.sha256(original).hexdigest()[:12]
    try:
        mutated = cast(Callable[[str], str], mutation["apply"])(original.decode("utf-8"))
        target.write_text(mutated, encoding="utf-8")
        code, output = _run(cast("str | list[str]", mutation["node"]))
        expect = str(mutation["expect"])
        needle = mutation["needle"]
        if expect == "fail":
            if code == 0:
                return False, f"{mid}: {mutation['node']} PASSED but must FAIL"
            if needle and str(needle) not in output:
                return False, (
                    f"{mid}: failed, but not with the guard's own message ({needle!r}); "
                    f"it was caught by some other assertion"
                )
            return True, f"{mid}: expect-fail OK (guard message {needle!r} present)"
        if code != 0:
            return False, f"{mid}: {mutation['node']} FAILED but must PASS:\n{output[-1500:]}"
        return True, f"{mid}: expect-pass OK"
    finally:
        target.write_bytes(original)
        restored = hashlib.sha256(target.read_bytes()).hexdigest()[:12]
        if restored != digest:
            raise SystemExit(f"{mid}: restore mismatch ({digest} -> {restored})")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", help="run a single mutation id (N1..N11)")
    args = parser.parse_args()

    failures = 0
    total = 0
    for mutation in MUTATIONS:
        if args.only and mutation["id"] != args.only:
            continue
        total += 1
        ok, message = _check(mutation)
        print(f"{'PASS' if ok else 'FAIL'} {message}")
        if not ok:
            failures += 1
    if args.only:
        print(f"--- {args.only}: {total - failures}/{total} expectation(s) met")
    else:
        print(f"--- {total - failures}/{total} expectation(s) met")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
