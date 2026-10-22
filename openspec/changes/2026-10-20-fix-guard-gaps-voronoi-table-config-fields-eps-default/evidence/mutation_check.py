#!/usr/bin/env python3
"""Mutation harness: prove each new guard DISCRIMINATES, not merely passes.

A guard that only ever goes green is not a guard. For each mutation this
harness

  1. reads the target file's original BYTES,
  2. applies a named textual mutation (each anchor must occur exactly once,
     so a drifted source fails loudly instead of silently skipping),
  3. runs the ONE pytest node that is supposed to catch the mutation,
  4. asserts the expected outcome — and, where the guard could plausibly
     fire for an incidental reason, asserts that the captured output carries
     the GUARD'S OWN message rather than some unrelated numeric mismatch,
  5. restores the original bytes in a `finally` block and verifies the
     restore byte-for-byte.

The harness exits non-zero if any expectation is violated, and leaves the
working tree exactly as it found it.

Usage:
    uv run python openspec/changes/2026-10-20-fix-guard-gaps-voronoi-table-config-fields-eps-default/evidence/mutation_check.py
    uv run python openspec/changes/2026-10-20-fix-guard-gaps-voronoi-table-config-fields-eps-default/evidence/mutation_check.py --only M1
"""

from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path
from typing import cast

ROOT = Path(__file__).resolve().parents[4]
SPHERE = ROOT / "src" / "decompmoe" / "sphere.py"
CONFIG = ROOT / "src" / "decompmoe" / "config.py"

_RETURN = "    return _cap_radius(1.0 / num_experts, signature_dim)\n"
_DEF = "def canonical_voronoi_angle(num_experts: int, signature_dim: int) -> float:"
_DOC_FIRST = '    """Closed-form Voronoi half-angle on S^{signature_dim \u2212 1}.'
_EPS_DEF = "def spherical_l2_normalize(z: Tensor, eps: float = 1e-6) -> Tensor:"
_VOCAB = "    vocab_size: int = 32000\n"


def _once(text: str, anchor: str) -> str:
    """Assert the anchor occurs exactly once, then return the text."""
    count = text.count(anchor)
    if count != 1:
        raise SystemExit(f"anchor must occur exactly once (found {count}): {anchor!r}")
    return text


def _m1(src: str) -> str:
    """A hard-coded fast-path table carrying the CORRECT values.

    This is the mutation the whole change exists for: the table is
    behaviourally indistinguishable from bisection (it meets the residual
    bound and the 6dp literals alike), so only a STRUCTURAL guard can catch
    it.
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


def _m2(src: str) -> str:
    """A 12th MVPConfig field, `beta_max`, which the spec forbids."""
    src = _once(src, _VOCAB)
    return src.replace(_VOCAB, _VOCAB + "    beta_max: float = 32.0\n")


def _m3(src: str) -> str:
    """`spherical_l2_normalize`'s default `eps` moved off the spec'd 1e-6."""
    src = _once(src, _EPS_DEF)
    return src.replace(_EPS_DEF, _EPS_DEF.replace("eps: float = 1e-6", "eps: float = 1e-5"))


def _m4(src: str) -> str:
    """The word `sqrt` in the DOCSTRING — a false positive for a raw scan.

    The hardened guard is scoped to the executable body, so this must stay
    GREEN. The harness additionally checks that the token really is present
    in the file, so the mutation is not vacuous.
    """
    src = _once(src, _DOC_FIRST)
    return src.replace(
        _DOC_FIRST,
        _DOC_FIRST[:-1] + " (the sqrt form is forbidden).",
    )


def _m5(src: str) -> str:
    """The forbidden shortcut adopted as the implementation's closed form."""
    src = _once(src, _RETURN)
    return src.replace(
        _RETURN,
        "    return math.atan(math.pi / (signature_dim ** 0.5))\n",
    )


def _m5b(src: str) -> str:
    """The forbidden construct present while the VALUE stays correct.

    `_m5` is caught by the test's FIRST axis (the 6dp literal), so it does
    not isolate the source axis. Here the returned value is unchanged and
    only the forbidden construct is introduced, so the source axis is the
    one that can fire — which is what proves the `** 0.5` spelling (the
    false negative of the old naive substring scan) is now caught.
    """
    src = _once(src, _RETURN)
    return src.replace(
        _RETURN,
        "    _shortcut = math.atan(math.pi / (signature_dim ** 0.5))\n" + _RETURN,
    )


def _m6(src: str) -> str:
    """No mutation at all — the baseline the other mutations are read against."""
    return src


MUTATIONS: list[dict[str, object]] = [
    {
        "id": "M1",
        "target": SPHERE,
        "apply": _m1,
        "node": "tests/test_sphere.py::test_canonical_voronoi_angle_has_no_constant_return_path",
        "expect": "fail",
        "needle": "must have no hard-coded fast path",
        "why": "a correct-valued renamed table must be caught structurally",
    },
    {
        "id": "M2",
        "target": CONFIG,
        "apply": _m2,
        "node": "tests/test_config.py::test_mvp_field_set_is_exactly_the_geometric_constants_plus_beta_initial",
        "expect": "fail",
        "needle": "beta_max",
        "why": "the spec forbids beta_max as an MVPConfig field",
    },
    {
        "id": "M3",
        "target": SPHERE,
        "apply": _m3,
        "node": "tests/test_sphere.py::test_spherical_l2_normalize_default_eps_is_1e_6",
        "expect": "fail",
        "needle": "default MUST be 1e-6",
        "why": "req-19 says the default eps SHALL equal 1e-6",
    },
    {
        "id": "M4",
        "target": SPHERE,
        "apply": _m4,
        "node": "tests/test_sphere.py::test_canonical_voronoi_angle_not_arctan_shortcut",
        "expect": "pass",
        "needle": None,
        "why": "prose in the docstring must not trip the AST-scoped source guard",
    },
    {
        "id": "M5",
        "target": SPHERE,
        "apply": _m5,
        "node": "tests/test_sphere.py::test_canonical_voronoi_angle_not_arctan_shortcut",
        "expect": "fail",
        "needle": None,
        "why": "the forbidden substitution must make the arctan guard fail",
    },
    {
        "id": "M5b",
        "target": SPHERE,
        "apply": _m5b,
        "node": "tests/test_sphere.py::test_canonical_voronoi_angle_not_arctan_shortcut",
        "expect": "fail",
        "needle": "executable body",
        "why": "the `** 0.5` spelling must be caught by the SOURCE axis, with the value left correct",
    },
    {
        "id": "M6",
        "target": SPHERE,
        "apply": _m6,
        "node": [
            "tests/test_sphere.py::test_no_hardcoded_table_values",
            "tests/test_sphere.py::test_canonical_voronoi_angle_has_no_constant_return_path",
            "tests/test_sphere.py::test_spherical_l2_normalize_default_eps_is_1e_6",
            "tests/test_sphere.py::test_canonical_voronoi_angle_not_arctan_shortcut",
            "tests/test_config.py::test_mvp_field_set_is_exactly_the_geometric_constants_plus_beta_initial",
        ],
        "expect": "pass",
        "needle": None,
        "why": "the unmutated baseline: all five guards must be green",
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
    target = Path(mutation["target"])  # type: ignore[arg-type]
    original = target.read_bytes()
    digest = hashlib.sha256(original).hexdigest()[:12]
    try:
        mutated = mutation["apply"](original.decode("utf-8"))  # type: ignore[operator]
        if mid == "M4" and "sqrt" not in mutated:
            return False, "M4 did not actually place the token in the docstring"
        target.write_text(mutated, encoding="utf-8")
        code, output = _run(cast("str | list[str]", mutation["node"]))
        expect = str(mutation["expect"])
        needle = mutation["needle"]
        if expect == "fail":
            if code == 0:
                return False, f"{mid}: {mutation['node']} PASSED but must FAIL"
            if needle and str(needle) not in output:
                return False, f"{mid}: failed, but not with the guard's own message ({needle!r})"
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
    parser.add_argument("--only", help="run a single mutation id (M1..M5)")
    args = parser.parse_args()

    failures = 0
    for mutation in MUTATIONS:
        if args.only and mutation["id"] != args.only:
            continue
        ok, message = _check(mutation)
        print(f"{'PASS' if ok else 'FAIL'} {message}")
        if not ok:
            failures += 1
    if args.only:
        print(f"--- {args.only}: {1 - failures}/{1} expectation(s) met")
    else:
        print(f"--- {len(MUTATIONS) - failures}/{len(MUTATIONS)} expectation(s) met")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
