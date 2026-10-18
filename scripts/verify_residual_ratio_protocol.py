"""Recompute the `4*eps` residual ratios `req-19` quotes, under protocol P.

Protocol P is normative and is stated inline in the `req-19` Scenario that quotes
the ratios. This script is that Scenario's machine counterpart. It is NOT a gate
(`run_gates.py` discovers only `scripts/lint_*.py`), and it deliberately carries
no copy of the ratios -- it reads the expectation from `QUOTED` below, which a
reader must keep in step with the spec by hand.

Why this needs to exist at all
------------------------------
The ratio measured for a given width depends on that cell's POSITION IN A SHARED
RANDOM STREAM. Three defensible-looking ways to run the sweep give three
different numbers for the same cell:

  * sweeping `d_c = 16384` on its own
  * concatenating both dtypes into one stream instead of nesting dtype outside
  * appending or reordering a width in the tuple

So a reader who reproduces the sweep any other way concludes the spec is wrong,
when in fact they measured a different protocol. That is not a hypothetical: it
is how the `float32 d_c = 16384` figure in `req-19` came to disagree with the
guard, having been taken from a stream position the spec never recorded.

The widths below are swept to FIX stream position, not all to be quoted. Only the
widths in `QUOTED` are pinned; the rest are load-bearing in that removing one of
them would move every later cell.

Exit status is the check: non-zero if a quoted figure does not reproduce.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import torch

from decompmoe import sphere

# --- protocol P (must match the `req-19` Scenario and the guard test verbatim) --

PROTOCOL_SEED = 0
PROTOCOL_WIDTHS = (8, 16, 32, 128, 512, 1024, 4096, 16384)
PROTOCOL_DRAWS = 20
PROTOCOL_ROWS = 256

# --- the figures `req-19` quotes ------------------------------------------------

# Keyed by (dtype, width). `req-19` states the float64 series to two decimals and
# the float32 exceedance as a first-crossing plus a value at 16384; the entries
# below are transcribed from it, not derived here.
#
# The `(float64, 16)` entry pins the MVP width's worst observed residual. That
# cell is swept anyway -- it is the second width in `PROTOCOL_WIDTHS` -- but until
# it was pinned here the Requirement quoted an absolute value (`4.4409e-16`) that
# no check reproduced. A figure no check reproduces is a figure that can drift.
QUOTED: dict[tuple[torch.dtype, int], float] = {
    (torch.float64, 16): 0.50,
    (torch.float64, 512): 1.00,
    (torch.float64, 1024): 1.12,
    (torch.float64, 4096): 1.75,
    (torch.float64, 16384): 3.00,
    (torch.float32, 4096): 1.125,
    (torch.float32, 16384): 2.00,
}

# `req-19` renders the float64 series at two decimals, so `1.12` stands for a
# measured 1.125 -- truncation, not rounding. Half a unit in the last quoted
# place is therefore the tightest tolerance that does not reject a correct
# measurement, and anything beyond it is a genuine disagreement.
QUOTED_TOL = 0.005 + 1e-9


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
    mismatched: list[str] = []

    for dtype in (torch.float64, torch.float32):
        eps = torch.finfo(dtype).eps
        envelope = 4 * eps
        for dim in PROTOCOL_WIDTHS:
            worst = measured[(dtype, dim)]
            ratio = worst / envelope
            quoted = QUOTED.get((dtype, dim))
            print(
                f"{str(dtype):18} d_c={dim:<6} worst={worst:.6e}  "
                f"ratio_vs_4eps={ratio:.3f}x"
                + (f"  quoted={quoted:.3f}x" if quoted is not None else "  (swept only)")
            )
            if quoted is None:
                continue
            if abs(ratio - quoted) > QUOTED_TOL:
                mismatched.append(
                    f"{dtype} d_c={dim}: spec quotes {quoted:.3f}x, protocol P "
                    f"measures {ratio:.3f}x"
                )

    print()
    if mismatched:
        print(f"FAIL: {len(mismatched)} quoted figure(s) do not reproduce")
        for m in mismatched:
            print(f"  {m}")
        return 1
    print(f"OK: all {len(QUOTED)} quoted figure(s) reproduce under protocol P")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
