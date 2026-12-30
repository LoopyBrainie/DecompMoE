"""8 geometric metrics + REALTIME/OFFLINE classification (Req 20).

Realtime (every step): L_sep, R_H, S_load, UR.
Offline:               SP, D_chord, MCI, CG.
"""

from __future__ import annotations

from typing import Final, Literal

import torch
from torch import Tensor

from decompmoe.config import MVPConfig
from decompmoe.loss import compute_L_sep as _compute_L_sep_internal

REALTIME: Final[frozenset[str]] = frozenset({"L_sep", "R_H", "S_load", "UR"})

OFFLINE: Final[frozenset[str]] = frozenset({"SP", "D_chord", "MCI", "CG"})

# Cached `log(float(n))` for R_H entropy normalization. Input `n` is bounded
# by `N_e` (number of experts — MVP frozen at 16), so the dict stays small.
# Amortizes one tensor alloc per training step (Pi finding M2).
_LOG_CACHE: dict[int, float] = {}


def _log_int(n: int) -> float:
    """Cached `log(float(n))` over the lifetime of the metrics module."""
    cached = _LOG_CACHE.get(n)
    if cached is None:
        cached = float(torch.log(torch.tensor(float(n), dtype=torch.float64)))
        _LOG_CACHE[n] = cached
    return cached


def L_sep(c_centroids: Tensor) -> Tensor:
    """Centroid orthogonality loss (cross-equal to `loss.compute_L_sep`)."""
    return _compute_L_sep_internal(c_centroids)


def R_H(p: Tensor) -> Tensor:
    """Normalized entropy of routing distribution over N_e experts.

    R_H(p) = -Σ p_i log(p_i) / log(N_e) ∈ [0, 1].

    Uses the convention `0·log 0 = 0`: zero-probability terms contribute exactly
    zero and no probability floor is applied, so a one-hot distribution returns
    0.0 exactly. `n < 2` is rejected because the normalization `log(N_e)` is
    `0` for `n = 1` and undefined (`-∞`) for `n = 0`.
    """
    n = p.shape[-1]
    if n < 2:
        # Spec Req 20: R_H ∈ [0, 1] is only defined for n ≥ 2 (normalization
        # requires log n > 0). n = 1 gives log(1) = 0 (0/0), while n = 0
        # gives log(0) = -inf (undefined); raise explicitly so callers don't
        # silently propagate invalid output downstream.
        raise ValueError(
            f"R_H: n must be >= 2 for valid entropy normalization, got n={n}"
        )
    nonpositive = p <= 0
    safe = torch.where(nonpositive, torch.ones_like(p), p)
    terms = torch.where(nonpositive, torch.zeros_like(p), p * safe.log())
    entropy = -terms.sum(dim=-1)
    return entropy / _log_int(n)


def S_load(f_per_expert: Tensor) -> Tensor:
    """Load skew across N_e experts: `S_load = N_e · max_i f_i`.

    Spec (wayfinder Req 20 + archived `fix-openspec-doc-bugs`): S_load
    equals `N_e · max_i f_i`. Range: `1` at perfect uniformity (each
    expert receives `1/N_e`), `N_e` at full collapse to a single expert.
    """
    return f_per_expert.shape[-1] * f_per_expert.max(dim=-1).values


# Private, NOT exported: req-1 pins the public surface at the 77-name union, so
# exposing the window as a public symbol would push it to 78 -- exactly the
# un-deduplicated per-module sum req-1 forbids as the expected total.
_UR_WINDOW_STEPS: Final[int] = 100


def UR(f_per_expert_history) -> Tensor:
    """Utilization rate over the most recent `_UR_WINDOW_STEPS` (= 100) steps.

    Spec (wayfinder Req 20): `UR = (1/N_e) · Σ_i I[f_i > 0]` over the most
    recent `W = 100` steps. Accepts either a single-step tensor `(N_e,)` or a
    history list/stack of recent `f_per_expert` tensors.

    **Axis semantics.** The leading axis is the TIME axis: for a list it is the
    list index, for a tensor it is axis 0. Only the most recent
    `_UR_WINDOW_STEPS` entries of that axis are reduced, so a 200-step history
    and its trailing 100 steps give the same answer. A 2-D `(B, N_e)` input is
    therefore read as a `B`-step history, NOT as a `(B, N_e)` batch — this is
    deliberate and is the only reading consistent with the `(N_e,)` single-step
    case being the `T = 1` special case of the same rule.

    **Only 1-D and 2-D inputs are accepted.** A tensor of `ndim ≥ 3` (e.g. the
    `(B, N, N_e)` batched routing tensor, whose leading axis is the *batch* axis
    and whose `B × N` elements are tokens, not steps) has no time axis at all.
    Slicing its axis 0 would silently discard whole batch rows while reporting a
    scalar, so it is rejected instead — the caller MUST reduce over tokens
    first and pass `(T, N_e)`.
    """
    if isinstance(f_per_expert_history, list):
        if len(f_per_expert_history) == 0:
            return torch.zeros(())
        stacked = torch.stack(f_per_expert_history[-_UR_WINDOW_STEPS:], dim=0)
    else:
        stacked = f_per_expert_history
    ndim = stacked.dim()
    if ndim == 0:
        raise ValueError(
            f"UR: a 0-dim input carries no time axis and no expert axis; "
            f"actual shape={tuple(stacked.shape)}"
        )
    if ndim >= 3:
        raise ValueError(
            f"UR: only (N_e,) and (T, N_e) inputs are accepted; a {ndim}-dim "
            f"input has no step axis (its leading axis is the batch axis, and "
            f"reducing it would silently drop rows) — reduce over tokens first "
            f"and pass (T, N_e); actual shape={tuple(stacked.shape)}"
        )
    if ndim == 2:
        # slice the time axis; a (T, N_e) input is a T-step history
        stacked = stacked[-_UR_WINDOW_STEPS:]
    if ndim == 1:
        return (stacked > 0).float().mean()
    any_active = (stacked > 0).any(dim=0)  # (N_e,)
    return any_active.float().mean()


def SP(centroids: Tensor, assignments: Tensor, signatures: Tensor) -> Tensor:
    """Specialization purity (offline).

    Spec signature: ``SP(centroids, assignments, signatures)``.
    Per-expert purity ``SP_i = mean_{t: a(t)=i} c_iᵀ C_t``; overall
    ``SP = mean({SP_i : ‖T_i‖₁ > 0})`` — empty experts are SKIPPED,
    not reported as 0. Closed forms: aligned inputs → 1.0;
    60° offset → 0.5. Range containment: [−1 − 1e-6, 1 + 1e-6].

    All-dead aggregate is UNDEFINED, not zero. ``mean`` over an empty
    surviving set has no value, so the aggregated ``SP`` is returned as
    ``NaN`` — never as ``0.0``, which is the exact value a legitimate live
    measurement can take (per-token alignment terms can cancel exactly).
    ``NaN`` therefore lies OUTSIDE the declared range and must not be read
    as a range violation; it must not be clamped or aggregated downstream.

    Inputs are centroids ``(N_e, d_c)``, 1-D per-token assignments ``(T,)``,
    and signatures ``(T, d_c)`` with matching token and ``d_c`` axes.
    ``(T, k)`` multi-label assignments and rank/shape mismatches raise
    ``ValueError`` because they do not induce a single-expert partition
    ``a(t)``.
    """
    if centroids.ndim != 2:
        raise ValueError(
            f"SP: centroids must be 2-D (N_e, d_c); got shape={tuple(centroids.shape)}"
        )
    if assignments.ndim != 1:
        raise ValueError(
            f"SP: assignments must be 1-D per-token expert indices (T,); "
            f"(T, k) multi-label assignments have no single-expert partition a(t); "
            f"got shape={tuple(assignments.shape)}"
        )
    if signatures.ndim != 2:
        raise ValueError(
            f"SP: signatures must be 2-D (T, d_c); got shape={tuple(signatures.shape)}"
        )
    if assignments.shape[0] != signatures.shape[0]:
        raise ValueError(
            f"SP: assignments length {assignments.shape[0]} must match signatures "
            f"token axis {signatures.shape[0]}"
        )
    if centroids.shape[-1] != signatures.shape[-1]:
        raise ValueError(
            f"SP: centroids d_c={centroids.shape[-1]} must match signatures "
            f"d_c={signatures.shape[-1]}"
        )
    C_t = signatures
    # Undefined-sentinel dtype follows the promotion the live path would use.
    out_dtype = torch.promote_types(centroids.dtype, signatures.dtype)
    N_e = centroids.shape[0]
    per_expert_means: list[Tensor] = []
    for i in range(N_e):
        member = assignments == i
        n_i_val = int(
            member.sum().item()
        )
        if n_i_val == 0:
            continue  # skip empty expert (‖T_i‖₁ == 0)
        align = (C_t[member] * centroids[i].unsqueeze(0)).sum(dim=-1)
        per_expert_means.append(align.mean())
    if not per_expert_means:
        # Surviving set empty ⇒ aggregated SP is undefined; 0.0 is forbidden
        # because a live measurement can cancel to exactly 0.0 (see docstring).
        return torch.full((), float("nan"), dtype=out_dtype)
    return torch.stack(per_expert_means).mean()


def D_chord(c_centroids: Tensor) -> Tensor:
    """Mean pairwise spherical chord distance over distinct centroid pairs.

    Spec: D_chord(c_i, c_j) = √(2 · versine θ_ij) with versine θ = 1 − cos θ,
    i.e. √(2·(1 − cᵢᵀcⱼ)). Orthonormal basis → √2 exact. O(N_e²).

    Undefined aggregate for ``N_e < 2``: the closed form has denominator
    ``N_e(N_e - 1)``, so an empty pair set has no mean. The spec leaves this
    degenerate branch silent; the implementation follows ``SP``'s
    undefined-aggregate ``NaN`` sentinel rather than the ``R_H``/``MCI``
    invalid-input ``ValueError`` precedent, because ``N_e = 1`` is a
    shape-valid input whose pair set is merely empty. Returns a fresh ``NaN``
    scalar sentinel: a legitimate live measurement can be bit-exact ``0.0``
    (for example two coincident unit centroids), so ``0.0`` must not encode
    undefinedness. ``NaN`` lies outside the finite range and must not be
    clamped or read as a range violation.
    """
    N_e = c_centroids.shape[0]
    if N_e < 2:
        out_dtype = (
            c_centroids.dtype
            if c_centroids.is_floating_point()
            else torch.get_default_dtype()
        )
        return torch.full(
            (), float("nan"), dtype=out_dtype, device=c_centroids.device
        )
    sims = c_centroids @ c_centroids.T
    iu = torch.triu_indices(N_e, N_e, offset=1)
    pair_sims = sims[iu[0], iu[1]]
    pair_chord = torch.sqrt((2.0 * (1.0 - pair_sims)).clamp_min(0.0))
    return pair_chord.mean()


def MCI(token_signatures: Tensor) -> Tensor:
    """MCI = 1 / (d_c · Σ λ̃_j²) on the uncentered second moment of tokens.

    Spec (wayfinder ADDED Requirements): input is TOKEN SIGNATURES
    (not centroids); M = (1/|T|) Σ_t C_t C_tᵀ; λ̃_j = λ_j / Σ_r λ_r.
    The input must be 2-D ``(|T|, d_c)``; 3-D batch tensors and other ranks
    raise ``ValueError``. Closed forms: uniform token distribution → 1.0;
    rank-1 → 1/d_c. Range: [1/d_c, 1].
    """
    # Dtype guard: per spec §9 关键不变量 1 (C_t ∈ S^{d_c−1}), input must be
    # floating-point (norm/dot product operations are not defined on int/bool).
    if not token_signatures.is_floating_point():
        raise TypeError(
            f"MCI: input must be floating-point Tensor (spec §9 关键不变量 1: "
            f"token signatures lie on unit sphere S^{{d_c-1}}); got dtype={token_signatures.dtype}"
        )
    if token_signatures.ndim != 2:
        raise ValueError(
            f"MCI: token_signatures must be 2-D (|T|, d_c); got ndim={token_signatures.ndim}, "
            f"shape={tuple(token_signatures.shape)}"
        )
    d_c = token_signatures.shape[-1]
    T_n = token_signatures.shape[0]
    if T_n <= 0:
        raise ValueError(f"MCI: degenerate input (T_n={T_n})")
    T_n_f = float(T_n)
    M_mat = token_signatures.mT @ token_signatures / T_n_f
    eigvals = torch.linalg.eigvalsh(M_mat).clamp_min(0.0)
    total = eigvals.sum()
    if float(total.item()) <= 0.0:
        raise ValueError("degenerate second moment: all eigenvalues are zero")
    lam_norm = eigvals / total
    return 1.0 / (d_c * (lam_norm**2).sum())


def CG(grad: Tensor) -> Tensor:
    """Gradient L2 norm debug metric (offline; per `wayfinder Req 20 Eight Geometric Quantification Metrics (#req-20)` CG row).

    CG(g) = ‖g‖₂ — zero-gradient invariant (CG(0) == 0) and positively
    homogeneous (CG(α·g) = |α|·CG(g)). Caller MUST select only W^K, W^V,
    and b gradients — per-layer: H_kv·(2·d_k·d_c + d_c) floats. With the
    MVP config (H_kv=8, d_k=128, d_c=16, L=4 layers), this is
    4 · 8 · (2·128·16 + 16) = **131_584 floats per decoder step**. Passing
    unrelated gradients yields a numerically valid but semantically wrong
    CG. Debug-only stability probe; MUST NOT enter quality acceptance.

    Type guard (per skeleton "Eight Metrics And Classification"
    Scenario `CG raises TypeError on non-floating-point input`):
    `grad` MUST be a floating-point `torch.Tensor`; non-Tensor inputs
    (e.g. `list`, `np.ndarray`, `None`) and non-floating-point dtypes
    (`int`, `bool`, etc.) raise `TypeError` referencing the closed form.
    """
    if not (isinstance(grad, Tensor) and grad.dtype.is_floating_point):
        raise TypeError(
            f"CG requires a floating-point torch.Tensor input per spec "
            f"Requirement 'Eight Metrics And Classification' "
            f"(CG = ‖∇_{{W^K, V, b}} L_total‖₂); "
            f"got {type(grad).__name__} with "
            f"dtype={getattr(grad, 'dtype', None)}"
        )
    if grad.numel() == 0:
        return grad.new_zeros(())
    return torch.linalg.norm(grad)


ArchKind = Literal["MOE", "DENSE"]


def flops_per_token(cfg: MVPConfig, arch: ArchKind = "MOE") -> int:
    """Return per-token active forward FLOPs. Mirrors `config.flops_per_token`."""
    from decompmoe.config import flops_per_token as _cfg_flops

    return _cfg_flops(cfg, arch=arch)


__all__ = [
    "CG",
    "MCI",
    "OFFLINE",
    "REALTIME",
    "R_H",
    "SP",
    "UR",
    "D_chord",
    "L_sep",
    "S_load",
    "flops_per_token",
]
