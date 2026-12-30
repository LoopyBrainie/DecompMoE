"""Loss composition `L_CE + α·L_lb + λ(t)·L_sep` (Req 12).

Notation (A1-1):
    - `C_t^l` is per-token, per-layer territory signature (shape [..., d_c]).
    - `c_i^l` is per-expert, per-layer centroid (shape [N_e, d_c]).

Closed-form spec contract (wayfinder Req 12 + archived
`fix-openspec-doc-bugs` + `fix-spec-doc-oversights`):
    - α = 0.01 (Switch-style fixed weight on L_lb)
    - L_lb = N_e · Σ_i f_i.detach() · P_i
      where P_i = (1/T) · Σ_t p_i(C_t)
      gradient MUST flow through P_i (back into logit → (C, c_i, β))
      and be BLOCKED through f_i.detach()
    - L_sep = (‖CᵀC‖_F² − N_e) / (N_e · (N_e − 1))  (canonical Frobenius)
    - λ(t): phases 0–3 = 0; phase 4 = cosine ramp 0 → 0.001 over the first
      `r_ramp = 0.20` fraction of Phase 4, then 0.001 fixed

Gradient accumulation (wayfinder Req 12): under accumulation over G
micro-batches, f_i and P_i are global-batch statistics
`f̄_i = (1/G) Σ_b f_i^b`, `P̄_i = (1/G) Σ_b P_i^b`; per-micro-batch averaging
is forbidden (it differs by `N_e Σ_i Cov_b(f_i, P_i)`). Multi-layer
aggregation is the arithmetic mean over layers, `(1/L) Σ_l`, not a sum
(the `L = 4` sum would multiply the effective auxiliary weight by 4×).

Arithmetic frame (wayfinder Req 12/13): L_CE, L_lb, L_sep and their
reductions/statistics MUST execute in float32 (float64 only for explicitly
declared accumulations; BF16/FP16 reduction is forbidden); callers MUST
pass float32 tensors, under which L_total returns float32 loss parts. The
Python primitives remain dtype-transparent; BF16/FP16 outputs are call-site
contract violations.
"""
from __future__ import annotations

import dataclasses
import math
from typing import Final

import torch.nn.functional as F
from torch import Tensor

from decompmoe.schedule import _DEFAULT_TOTAL, phase_boundaries

ALPHA: Final[float] = 0.01
LAMBDA_MAX: Final[float] = 0.001
_LAMBDA_RAMP_FRACTION: Final[float] = 0.20


@dataclasses.dataclass
class LossParts:
    """Decomposition of the total loss into its components."""

    L_CE: Tensor
    L_lb_raw: Tensor
    L_sep_raw: Tensor
    L_lb: Tensor
    L_sep: Tensor
    L_total: Tensor


def compute_L_sep(c_centroids: Tensor) -> Tensor:
    """L_sep = (‖CᵀC‖_F² − N_e) / (N_e · (N_e − 1)).

    `c_centroids` is the per-expert centroid matrix, shape (N_e, d_c).
    Equivalent reformulation: `(2/(N_e(N_e−1))) · Σ_{i<j} (c_iᵀc_j)²`.
    Input must be 2-D ``(N_e, d_c)``; other ranks raise ``ValueError``.
    ``N_e < 2`` raises ``ValueError``: the closed-form denominator
    ``N_e(N_e - 1)`` vanishes, so the value is mathematically undefined.
    """
    if c_centroids.ndim != 2:
        raise ValueError(
            f"compute_L_sep: c_centroids must be 2-D (N_e, d_c); "
            f"got shape={tuple(c_centroids.shape)}"
        )
    N_e = c_centroids.shape[0]
    if N_e < 2:
        raise ValueError(
            f"compute_L_sep: N_e must be >= 2 because the closed-form "
            f"denominator N_e*(N_e-1) vanishes for N_e={N_e}; "
            f"got shape={tuple(c_centroids.shape)}"
        )
    G = c_centroids @ c_centroids.mT  # (N_e, N_e)
    fro_sq = (G * G).sum()
    return (fro_sq - N_e) / (N_e * (N_e - 1))


def _mean_over_leading_axes(x: Tensor) -> Tensor:
    """Return 1-D input unchanged, else mean over all leading axes."""
    if x.ndim <= 1:
        return x
    return x.mean(dim=tuple(range(x.ndim - 1)))


def _mean_over_layers(per_layer: Tensor) -> Tensor:
    """Arithmetic mean over layers (wayfinder Req 12; summing is forbidden).

    `per_layer` has shape `(L, ...)`; the reduction is over the layer axis 0.
    At `L = 4` a cross-layer sum would multiply the effective `α` / `λ(t)`
    auxiliary weight by 4× relative to this mean.
    """
    return per_layer.mean(dim=0)


def _lambda_at(phase: int, step: int, total_steps: int = _DEFAULT_TOTAL) -> float:
    """Staged λ(t) schedule (Req 12).

    Phases 0–3 return 0.0: `c_i.requires_grad` is False there and the
    separation term has no trainable-parameter gradient path. Phase 4 ramps
    from 0 to LAMBDA_MAX over the first `_LAMBDA_RAMP_FRACTION` of the
    Phase-4 window and then holds LAMBDA_MAX. `total_steps` is honoured the
    same way `schedule.phase_id` and `schedule.phase_beta_max` honour it, so a
    non-100K run does not ramp λ over the 100K window while every other
    consumer rescales.
    """
    if phase != 4:
        return 0.0
    if total_steps < 2:
        raise ValueError(
            f"_lambda_at: total_steps={total_steps} must be >= 2 to define a "
            "positive Phase-4 window"
        )
    bounds = phase_boundaries(total_steps)
    t_start = bounds[3]
    t_end = bounds[4]
    ramp_steps = _LAMBDA_RAMP_FRACTION * (t_end - t_start)
    progress = max(0.0, min(1.0, (step - t_start) / ramp_steps))
    return 0.5 * (1.0 - math.cos(math.pi * progress)) * LAMBDA_MAX


def L_total(
    task_logits: Tensor,
    targets: Tensor,
    f_per_expert: Tensor,
    p_per_expert: Tensor,
    c_centroids: Tensor,
    phase: int,
    step: int,
    *,
    cfg=None,
    total_steps: int = _DEFAULT_TOTAL,
) -> LossParts:
    """Total loss: `L_CE + α·L_lb + λ(t)·L_sep`.

    Args:
        task_logits:    (B, N, V) — task vocabulary logits.
        targets:        (B, N)    — token targets.
        f_per_expert:   (N_e,), (T, N_e), or (B, N, N_e) — hard routing
                        fraction per expert. 1-D is treated as already
                        averaged; 2-D/3-D are averaged over their leading
                        axes. Detached for L_lb.
        p_per_expert:   (N_e,), (T, N_e), or (B, N, N_e) — soft routing
                        probability per expert (per-token differentiable).
                        1-D is treated as already averaged; 2-D/3-D are
                        averaged over their leading axes. Required for the
                        spec-mandated L_lb closed form (f.detach · P).
                        Ranks outside 1/2/3 or a trailing-axis mismatch with
                        `f_per_expert` raise `ValueError`.
        c_centroids:    (N_e, d_c) — per-expert centroids.
        phase:          int (0..4) — current schedule phase.
        step:           int — global training step.
        cfg:            optional MVPConfig. Supplies the spec-mandated
                        `N_e` in the `L_lb` closed form
                        (`L_lb = N_e · Σ_i f_i.detach() · P_i`); when
                        omitted, `N_e` falls back to the routing-tensor
                        width `f_per_expert.shape[-1]`.
        total_steps:    total training-step budget. Threaded into the λ(t)
                        schedule exactly as `schedule.phase_id` and
                        `schedule.phase_beta_max` consume it, so a non-100K
                        run rescales λ and the phase boundaries together.

    Returns:
        LossParts dataclass with each component.
    """
    if f_per_expert.ndim not in (1, 2, 3):
        raise ValueError(
            f"L_total: f_per_expert must be 1-D, 2-D, or 3-D with trailing "
            f"expert axis N_e; got ndim={f_per_expert.ndim}, "
            f"shape={tuple(f_per_expert.shape)}"
        )
    if p_per_expert.ndim not in (1, 2, 3):
        raise ValueError(
            f"L_total: p_per_expert must be 1-D, 2-D, or 3-D with trailing "
            f"expert axis N_e; got ndim={p_per_expert.ndim}, "
            f"shape={tuple(p_per_expert.shape)}"
        )
    if f_per_expert.shape[-1] != p_per_expert.shape[-1]:
        raise ValueError(
            f"L_total: f_per_expert trailing axis {f_per_expert.shape[-1]} must "
            f"match p_per_expert trailing axis {p_per_expert.shape[-1]}"
        )
    L_CE = F.cross_entropy(
        task_logits.reshape(-1, task_logits.shape[-1]),
        targets.reshape(-1),
    )

    # L_lb closed form (wayfinder Req 12 + archived spec):
    #   L_lb = N_e · Σ_i f_i.detach() · P_i
    # where P_i = (1/T) · Σ_t p_i(C_t) (mean over tokens of the per-expert
    # soft probability). We average over the leading token/batch axes too to
    # match the scalar L_CE convention; 1-D inputs are already averaged.
    f_det = f_per_expert.detach()
    P_mean = _mean_over_leading_axes(p_per_expert)  # (N_e,)
    # `N_e` in the spec closed form is the model-wide constant, so it is read
    # from cfg whenever the caller supplies one; the routing-tensor width is
    # only the cfg-free fallback (they coincide under the `N_e` invariant).
    N_e = cfg.N_e if cfg is not None else f_per_expert.shape[-1]
    L_lb_raw = (_mean_over_leading_axes(f_det) * P_mean).sum() * N_e
    L_lb = ALPHA * L_lb_raw

    L_sep_raw = compute_L_sep(c_centroids)
    lam = _lambda_at(phase, step, total_steps)
    L_sep = lam * L_sep_raw

    L_total_t = L_CE + L_lb + L_sep
    return LossParts(
        L_CE=L_CE,
        L_lb_raw=L_lb_raw,
        L_sep_raw=L_sep_raw,
        L_lb=L_lb,
        L_sep=L_sep,
        L_total=L_total_t,
    )


__all__ = ["ALPHA", "LAMBDA_MAX", "LossParts", "compute_L_sep", "L_total"]
