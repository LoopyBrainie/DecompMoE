"""Isotropic squared-chord distance + logit composition (Req 7).

This module materializes the geometric distance metric:
    d(C, c_i) = 1 − Cᵀc_i                ∈ [0, 2]
    logit(C, c_i, β) = β · (Cᵀc_i − 1)  ∈ [−2β, 0]

The `logit` function explicitly excludes a learnable per-expert scalar weight
`w_i` (A4-2 / CLAUDE.md §6 invariant).
"""
from __future__ import annotations

import torch
from torch import Tensor


def squared_chord(C: Tensor, c_i: Tensor) -> Tensor:
    """Isotropic squared-chord distance: d = 1 − Cᵀc_i.

    Inputs are expected to be unit-norm (callers should use `spherical_l2_normalize`
    if needed). Output range: [0, 2] for unit-norm inputs.
    """
    return 1.0 - (C * c_i).sum(dim=-1)


def logit(C: Tensor, c_i: Tensor, beta: float | Tensor) -> Tensor:
    """Geometric logit: β · (Cᵀc_i − 1).

    Output range: [−2β, 0] for unit-norm inputs.

    Shapes: `C` has trailing axis `d_c` with arbitrary leading batch/token
    dims; `c_i` is either a single centroid `(d_c,)` or a centroid matrix
    `(N_e, d_c)`. For `(..., d_c) × (N_e, d_c)`, the result has shape
    `(..., N_e)`, pairing every token/batch position with every expert.

    Note: `w_i` is intentionally absent — A4-2 decision / `CLAUDE.md` §6
    invariant. The mixing weight is the softmax probability `p_i`; no
    learnable per-expert scalar weight participates in the logit
    (`wayfinder` `#req-7`).
    """
    if c_i.ndim >= 2:
        inner = torch.matmul(C, c_i.mT)
    else:
        inner = torch.matmul(C, c_i)
    return beta * (inner - 1.0)


__all__ = ["squared_chord", "logit"]