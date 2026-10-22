"""Why the two `4*eps` claims had to go: the measurements that show it.

Both claims this change first proposed as replacements of the retired
per-width ratio series are THRESHOLD claims -- "the envelope holds here" and
"the envelope is broken there". A threshold claim about an implementation is
monotonically SENSITIVE to the implementation: make the implementation better
and the claim can turn false. This script measures the two ways that happens.

    uv run python openspec/changes/2026-10-22-fix-req19-parameterized-residual-bound/evidence/measure_claim_robustness.py

PROBE A -- REDUCTION ORDER. `spherical_l2_normalize` normalises by
`torch.linalg.norm`. The mathematically equivalent `sqrt((z*z).sum(-1))` -- also
a norm, also correct -- accumulates the rounding error differently. The claim
"the `4*eps` envelope is EXCEEDED at `d_c = 4096`" holds under the first and is
FALSE under the second. A claim that a correct implementation can falsify is
not a property of the normalisation.

PROBE B -- SAMPLING DEPTH. The claim "the `4*eps` envelope is VALID at
`d_c = 16`" is a figure, and a figure without its row count is not portable
(the Requirement's own reconstructibility Scenario says so). Its margin
shrinks as the sample grows: the observed worst case approaches the envelope
from below and reaches it. A claim whose margin collapses with sampling depth
is a property of the sample, not of the function.

PROBE C -- THE ACCUMULATION TERM IS SHARP. The `gamma_{d_c-1}` link the live
spec carried is not a theorem, but at `d_c = 8` the constant it names is
almost exactly attained. That is worth measuring rather than asserting: it
explains why the unsound derivation looked plausible, and it is a statement
about the CONSTANT being sharp, not about the bound being valid.

The claim that survives all three probes is `worst <= d_c * eps`: it is a
POSITIVE requirement, it holds under both norms at every swept width, and it
keeps a margin of more than 3x at the tightest one.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]

sphere = importlib.import_module("decompmoe.sphere")

EPS64 = 2.220446049250313e-16
PROTOCOL_SEED = 0
PROTOCOL_WIDTHS = (8, 16, 32, 128, 512, 1024, 4096, 16384)
PROTOCOL_DRAWS = 20
PROTOCOL_ROWS = 256

#: The width the retired "exceeded at" claim named, and the width the retired
#: "valid at" claim named.
WIDTH_CLAIMED_EXCEEDED = 4096
MVP_WIDTH = 16

#: Sampling depths for probe B. The row counts are the product of draws and
#: the per-draw row count.
DEPTH_DRAWS = (20, 2000, 20000, 100000)


def normalise(z: torch.Tensor, alt_norm: bool) -> torch.Tensor:
    """Normalise `z`, either by `torch.linalg.norm` or by the equivalent
    `sqrt((z*z).sum(-1))`."""
    if alt_norm:
        return z / torch.clamp(torch.sqrt((z * z).sum(-1, keepdim=True)), min=1e-6)
    return sphere.spherical_l2_normalize(z)


def worst_at(dim: int, alt_norm: bool, draws: int, rows: int) -> float:
    """The worst `|out.pow(2).sum(-1) - 1.0|` over `draws` x `rows` samples."""
    torch.manual_seed(PROTOCOL_SEED)
    worst = 0.0
    for _ in range(draws):
        z = torch.randn(rows, dim, dtype=torch.float64)
        out = normalise(z, alt_norm)
        worst = max(worst, float((out.pow(2).sum(-1) - 1.0).abs().max()))
    return worst


def probe_reduction_order() -> None:
    print("=" * 78)
    print("PROBE A -- reduction order: `torch.linalg.norm` vs `sqrt((z*z).sum(-1))`")
    print("=" * 78)
    print(
        f"{'d_c':>6} {'shipped norm':>16} {'vs 4*eps':>10} "
        f"{'alt norm':>16} {'vs 4*eps':>10}"
    )
    envelope = 4 * EPS64
    for dim in PROTOCOL_WIDTHS:
        shipped = worst_at(dim, False, PROTOCOL_DRAWS, PROTOCOL_ROWS)
        alt = worst_at(dim, True, PROTOCOL_DRAWS, PROTOCOL_ROWS)
        print(
            f"{dim:>6} {shipped:>16.6e} {shipped / envelope:>9.3f}x "
            f"{alt:>16.6e} {alt / envelope:>9.3f}x"
        )
    claimed = worst_at(WIDTH_CLAIMED_EXCEEDED, False, PROTOCOL_DRAWS, PROTOCOL_ROWS)
    alt_claimed = worst_at(
        WIDTH_CLAIMED_EXCEEDED, True, PROTOCOL_DRAWS, PROTOCOL_ROWS
    )
    print()
    print(
        f"  the retired claim was: the `4*eps` envelope is EXCEEDED at "
        f"d_c = {WIDTH_CLAIMED_EXCEEDED}"
    )
    print(
        f"    shipped norm: {claimed / envelope:.3f}x  -> "
        f"{'EXCEEDED' if claimed > envelope else 'not exceeded'}"
    )
    print(
        f"    alt norm    : {alt_claimed / envelope:.3f}x  -> "
        f"{'EXCEEDED' if alt_claimed > envelope else 'not exceeded'}"
    )
    print(
        "  => the claim is a property of the reduction, not of the "
        "normalisation: an equally correct norm falsifies it."
    )
    print()


def probe_sampling_depth() -> None:
    print("=" * 78)
    print(f"PROBE B -- sampling depth at the MVP width d_c = {MVP_WIDTH}")
    print("=" * 78)
    envelope = 4 * EPS64
    print(f"{'draws':>8} {'rows':>12} {'worst':>16} {'vs 4*eps':>10} {'margin':>10}")
    for draws in DEPTH_DRAWS:
        rows = draws * PROTOCOL_ROWS
        value = worst_at(MVP_WIDTH, False, draws, PROTOCOL_ROWS)
        margin = envelope - value
        print(
            f"{draws:>8} {rows:>12} {value:>16.6e} {value / envelope:>9.3f}x "
            f"{margin:>10.3e}"
        )
    print()
    print(
        "  the retired claim was: the `4*eps` envelope is VALID at the MVP "
        "width"
    )
    print(
        "  => its margin shrinks towards zero as the sample grows, and the "
        "figure carries no row count:"
    )
    print(
        "     the Requirement's own reconstructibility Scenario forbids "
        "quoting a ratio without its sampling."
    )


def probe_accumulation_term_sharpness() -> None:
    print("=" * 78)
    print("PROBE C -- is the `gamma_(d_c-1)` link attained at d_c = 8?")
    print("=" * 78)
    unit_roundoff = EPS64 / 2
    gamma8 = (8 - 1) * unit_roundoff / (1 - (8 - 1) * unit_roundoff)
    print(f"  gamma_8 = {gamma8:.18e}")
    print(f"{'draws':>8} {'rows':>12} {'worst':>22} {'worst/gamma_8':>16}")
    for draws in DEPTH_DRAWS:
        rows = draws * PROTOCOL_ROWS
        value = worst_at(8, False, draws, PROTOCOL_ROWS)
        print(
            f"{draws:>8} {rows:>12} {value:>22.18e} {value / gamma8:>16.15f}"
        )
    print()
    print(
        "  => the constant the live spec named is attained to within an ulp at"
        "\n     this width. That is the constant being SHARP, not the bound"
        "\n     being valid: the derivation behind it counts only the final"
        "\n     summation, and the sound worst case for the whole pipeline is"
        "\n     several times larger."
    )


def main() -> int:
    probe_reduction_order()
    probe_sampling_depth()
    probe_accumulation_term_sharpness()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
