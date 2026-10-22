"""Measure the protocol-P residual sweep and print the evidence table.

THIS SCRIPT IS FROZEN AND SELF-CONTAINED, deliberately. It is the
reproducible RECORD of the measurements that justified this change, and a
record only stays a record if re-running it reproduces the captured outputs
byte-for-byte. It therefore keeps its own copy of protocol P rather than
importing the live one: if it imported `scripts/verify_residual_ratio_protocol.py`,
then a later change to the live protocol would silently rewrite the history
this change is archived with. The live protocol has its own single source
(the script under `scripts/`); this file is the frozen copy of the one that
was used.

WHAT THE TABLE IS. The `vs 4*eps` column is the RECORD of the retired
per-width ratio series. Nothing is claimed about those ratios -- they are
here to document why the series was retired, and the two rows marked
"(retired series)" are the entries that were machine-dependent:

  * the float32 rows MOVE with the CPU's numeric capability
    (`ATEN_CPU_CAPABILITY=default` reads `1.000x` / `1.875x` where `avx2`
    and `avx512` read `1.125x` / `2.000x`), and the protocol said nothing
    about that parameter, so the figure was not reconstructible off the
    measuring machine;
  * no single protocol produces the whole series -- `d_c = 16`'s entry needs
    at most two draws while `d_c = 512`'s needs at least ten draws of 1024
    rows or more, opposite corners of the (rows, draws) plane.

WHAT IS CLAIMED. One thing only: the dimension-dependent bound
`worst <= d_c * eps` holds at every swept width, in both dtypes, under every
CPU numeric capability. That is the claim `req-19` keeps, and it is the one
the guard in `tests/` enforces against the Requirement's own text.

Run (three times, one per CPU capability, to show the retained bound is
capability-independent while the retired float32 ratios are not):

    ATEN_CPU_CAPABILITY=default uv run python openspec/changes/2026-10-22-fix-req19-parameterized-residual-bound/evidence/measure_residual_protocol.py
    ATEN_CPU_CAPABILITY=avx2    uv run python openspec/changes/2026-10-22-fix-req19-parameterized-residual-bound/evidence/measure_residual_protocol.py
    ATEN_CPU_CAPABILITY=avx512  uv run python openspec/changes/2026-10-22-fix-req19-parameterized-residual-bound/evidence/measure_residual_protocol.py

The three captured outputs in this directory are `measure_default.txt`,
`measure_avx2.txt` and `measure_avx512.txt`.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]

# `decompmoe` is imported via importlib rather than a top-level
# `from ... import` so the sys.path bootstrap above runs first without
# tripping E402 — the same shape `scripts/recompute_docstring_numbers.py` uses.
sphere = importlib.import_module("decompmoe.sphere")

# --- protocol P (frozen: see the module docstring) -------------------------

PROTOCOL_SEED = 0
PROTOCOL_WIDTHS = (8, 16, 32, 128, 512, 1024, 4096, 16384)
PROTOCOL_DRAWS = 20
PROTOCOL_ROWS = 256

MVP_WIDTH = 16
WIDTH_WITNESSED_EXCEEDED = 4096


def sweep() -> dict[tuple[torch.dtype, int], float]:
    """Worst `|out.pow(2).sum(-1) - 1.0|` per cell, in protocol-P stream order."""
    torch.manual_seed(PROTOCOL_SEED)
    worst: dict[tuple[torch.dtype, int], float] = {}
    for dtype in (torch.float64, torch.float32):
        for dim in PROTOCOL_WIDTHS:
            cell = 0.0
            for _ in range(PROTOCOL_DRAWS):
                z = torch.randn(PROTOCOL_ROWS, dim, dtype=dtype)
                out = sphere.spherical_l2_normalize(z)
                cell = max(cell, float((out.pow(2).sum(-1) - 1.0).abs().max()))
            worst[(dtype, dim)] = cell
    return worst


def main() -> int:
    measured = sweep()
    print(f"torch {torch.__version__}  cpu capability {torch._C._get_cpu_capability()}")
    print(
        f"protocol P: seed={PROTOCOL_SEED}, dtype outer float64->float32, "
        f"widths inner {PROTOCOL_WIDTHS}, {PROTOCOL_DRAWS} draws x "
        f"{PROTOCOL_ROWS} rows, aggregation max |out.pow(2).sum(-1) - 1.0|"
    )
    print()
    print(
        "the `vs 4*eps` column and the rows marked `(retired series)` are the "
        "RECORD of the\nper-width ratio series this change retires; no claim "
        "is made about them."
    )
    print()
    header = (
        f"{'dtype':18} {'d_c':>6} {'worst':>14} {'vs 4*eps':>9} "
        f"{'vs d_c*eps':>12} {'4*eps envelope':>15} {'d_c*eps bound':>14}"
    )
    print(header)
    print("-" * len(header))

    failures: list[str] = []
    for dtype in (torch.float64, torch.float32):
        eps = torch.finfo(dtype).eps
        for dim in PROTOCOL_WIDTHS:
            worst = measured[(dtype, dim)]
            envelope = 4 * eps
            bound = dim * eps
            note = ""
            if dim == MVP_WIDTH:
                note = "MVP 4*eps (retired series)"
            if dim == WIDTH_WITNESSED_EXCEEDED and dtype is torch.float64:
                note = "4*eps exceeded here (retired series)"
            if worst > bound:
                failures.append(
                    f"{dtype} d_c={dim}: worst {worst:.6e} exceeds the "
                    f"dimension-dependent bound d_c*eps = {bound:.6e}"
                )
            print(
                f"{str(dtype):18} {dim:>6} {worst:>14.6e} {worst / envelope:>8.3f}x "
                f"{worst / bound:>11.3f}x {envelope:>15.6e} {bound:>14.6e}"
                + (f"  <- {note}" if note else "")
            )

    print()
    if failures:
        print(f"FAIL: {len(failures)} claim(s) not reproduced")
        for f in failures:
            print(f"  - {f}")
        return 1
    print(
        "OK: the dimension-dependent bound d_c*eps holds at every swept width "
        "in both dtypes"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
