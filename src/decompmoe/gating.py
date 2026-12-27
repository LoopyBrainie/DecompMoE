"""Top-k sparse mask + local softmax gating (Req 8).

This module materializes the routing chain's gating function:
    1. `topk_mask_with_neg_inf(logits, k)`: keep top-k logits; mask the rest
       with -inf (NOT a large finite negative).
    2. `local_softmax(masked_logits)`: exponentiate over the non-(-inf) entries
       only; normalize so Σ p_i = 1 over the active set.

The forward equation (Pre-Norm mount, Req 3 / Req 8) is:
    m = Norm(h)
    x_out = h + Σ_{i ∈ I_k} p_i · Expert_i(m)
which is the ONLY routing equation in this module (numerical compositional
guard in `tests/test_gating.py::test_forward_formula_strictness`).
Sparse dispatch skips experts with no assigned tokens (`grad is None`); an
empty shard is never dispatched (wayfinder Req 8).

Arithmetic frame (wayfinder Req 8/13): routing-chain callers MUST run gating
in float32; FP16 gating is unsupported because exp(-64) and clamp_min(1e-12)
can underflow. In the float32 frame an all-(-inf) row returns a finite
all-zero distribution. The Python primitives remain dtype-transparent;
callers MUST promote inputs to float32 before calling them.
"""
from __future__ import annotations

import torch
from torch import Tensor

_NEG_INF: float = float("-inf")


def topk_mask_with_neg_inf(logits: Tensor, k: int) -> Tensor:
    """Mask all entries except the top-k per row with -inf."""
    topk_idx = logits.topk(k, dim=-1).indices  # (B, k)
    keep = torch.zeros_like(logits, dtype=torch.bool)
    keep.scatter_(-1, topk_idx, True)
    masked = torch.where(keep, logits, torch.full_like(logits, _NEG_INF))
    return masked


def local_softmax(masked_logits: Tensor) -> Tensor:
    """Local softmax over the non-(-inf) entries per row.

    Output: non-negative tensor of the same shape as `masked_logits`,
    with Σ p_i = 1 over the active set per row (and p_i = 0 for masked).
    """
    # F6: this used to be a `torch.where(isinf(x) & (x < 0), full_like(-inf), x)`
    # wrapper, which is a no-op -- the masked entries it "replaced" were already
    # -inf, and the replacement was -inf. It is gone; the max below is over the
    # raw `masked_logits`.
    row_max = masked_logits.max(dim=-1, keepdim=True).values
    # All-masked row guard: such a row maxes out at -inf, which would make every
    # shifted entry -inf and the row's softmax 0/0. Map that one value to 0 so
    # the row comes out as an all-zero (finite) distribution instead of NaN.
    safe_max = torch.where(
        torch.isinf(row_max), torch.zeros_like(row_max), row_max
    )
    shifted = masked_logits - safe_max
    exp_logits = torch.exp(shifted)
    exp_logits = torch.where(
        torch.isinf(masked_logits) & (masked_logits < 0),
        torch.zeros_like(exp_logits),
        exp_logits,
    )
    denom = exp_logits.sum(dim=-1, keepdim=True).clamp_min(1e-12)
    return exp_logits / denom


# The single canonical routing equation (numerical compositional guard in
# `tests/test_gating.py::test_forward_formula_strictness`):
#
#     m = Norm(h)
#     x_out = h + Σ_{i ∈ I_k} p_i · Expert_i(m)
#
# The actual routing computation lives in `experts.py` and downstream
# `GeometricRouter.route()` implementations; this module only emits `p`.


__all__ = ["topk_mask_with_neg_inf", "local_softmax"]
