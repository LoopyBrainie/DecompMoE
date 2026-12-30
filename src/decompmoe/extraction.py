"""C-extraction 4-step pipeline + 4-phase centroid lifecycle driver.

This module materializes Req 5 (full pipeline) + Req 6 (no STE, fully
differentiable; centroid lifecycle: Phase 0 k-means → Phases 1–3 EMA →
Phase 4 projected SGD).

`extract_C` is the per-frame, stateless signature of the geometric routing
chain (Req 17): `(K, V) → C ∈ R^{B × N × d_c}`, no KV-cache side effect.
`K` is the post-RoPE key tensor (the value stored in the Llama KV Cache) in
training, Prefill and Decode alike (Req 5 / Req 16 / Req 17). `extract_C` is
fully differentiable in `(K, V)` and never detaches them internally; the
detach boundary for router losses belongs to the routing entry
(`BlockAdapter.forward_residual(x, K, V)`; Req 6).

`CentroidDriver` exposes the four-phase centroid update rule (k-means →
0.90 → 0.95 → 0.99 → projected SGD).

The module is import-side-effect-free: no autograd state, no global
registries, no `torch.utils.cpp_extension` / `triton` imports (Req 9/18).
"""

from __future__ import annotations

from enum import IntEnum
from typing import Final

import torch
from torch import Tensor

from decompmoe.sphere import spherical_l2_normalize

# ---------------------------------------------------------------------------
# 4-step C extraction pipeline (Req 5)
# ---------------------------------------------------------------------------


def extract_C(
    K: Tensor,
    V: Tensor,
    proj_W_K: Tensor,
    proj_W_V: Tensor,
    proj_b: Tensor,
    *,
    H_kv: int,
    d_c: int,
    eps: float = 1e-6,
) -> Tensor:
    """Stateless C extraction from (K, V) following the spec's 4-step pipeline.

    Step 1 — per-head projection:
        z^{l,h} = proj_W_K^{l,h} · k_t^{l,h} + proj_W_V^{l,h} · v_t^{l,h} + proj_b^{l,h}
    Step 2 — per-head spherical projection (ε-safety).
    Step 3 — cross-head mean with `1/H_kv` factor.
    Step 4 — final spherical projection (ε-safety).

    The three projection parameters are named `proj_W_K` / `proj_W_V` / `proj_b`
    to match the signature decompmoe-skeleton req-7 declares verbatim; the
    previous `W_K` / `W_V` / `b` spelling made a keyword call written to the
    spec raise `TypeError`.

    Frame: `K` is the **post-RoPE** key tensor (as stored in the KV Cache) in
    training, Prefill and Decode (Req 5 / Req 16 / Req 17).

    Differentiability: every step contributes a finite gradient; no
    Straight-Through Estimator is inserted between `z` and `C` (Req 6).
    `extract_C` MUST NOT detach `K` or `V`; the router-entry detach boundary
    lives in `BlockAdapter.forward_residual(x, K, V)`.

    Arithmetic frame (wayfinder req-5/13): production routing-chain callers
    MUST promote K, V and the projection parameters to float32 before step
    (1), run with autocast disabled (e.g. ``torch.autocast(enabled=False)``),
    and receive C in float32. This primitive remains dtype-transparent
    internally; the FP32 frame binds the call site/producer.
    """
    z = (
        torch.einsum("bhnd,hde->bhne", K, proj_W_K)
        + torch.einsum("bhnd,hde->bhne", V, proj_W_V)
    )
    z = z + proj_b.view(1, H_kv, 1, d_c)

    # Step 2: per-head spherical projection.
    z_unit = spherical_l2_normalize(z, eps=eps)

    # Step 3: cross-head mean (1/H_kv factor built in by `mean`).
    z_bar = z_unit.mean(dim=1)  # (B, N, d_c)

    # Step 4: final spherical projection.
    C = spherical_l2_normalize(z_bar, eps=eps)
    return C


# ---------------------------------------------------------------------------
# Centroid 4-phase lifecycle (Req 6)
# ---------------------------------------------------------------------------


class Phase(IntEnum):
    """Centroid lifecycle phase (Req 6 / A3-2)."""

    SEEDING = 0  # spherical k-means (no gradient)
    EMA_090 = 1  # α = 0.90
    EMA_095 = 2  # α = 0.95
    EMA_099 = 3  # α = 0.99
    PROJECTED_SGD = 4  # L2 retraction after SGD step


_EMA_ALPHA: Final[dict[int, float]] = {
    int(Phase.EMA_090): 0.90,
    int(Phase.EMA_095): 0.95,
    int(Phase.EMA_099): 0.99,
}


class CentroidDriver:
    """Per-layer centroid lifecycle driver."""

    def __init__(self, phase: Phase) -> None:
        self.phase = phase

    def step(
        self,
        centroids: Tensor,
        X: Tensor,
        mask: Tensor,
        *,
        grad: Tensor | None = None,
        eta: float = 1e-2,
    ) -> Tensor:
        """Apply the centroid update rule for `self.phase`.

        `mask` is a **required positional parameter** and has no default
        (spec skeleton req-18: `step(centroids, X, mask, *, grad=None,
        eta=1e-2)`). The per-expert masked means `m_i` are undefined without
        it; the previous `mask: Tensor | None = None` default let a caller
        silently get `X.mean(dim=0)` broadcast to every centroid, which drove
        all `N_e` territories to a single point (`‖mean(X)‖` decayed by
        1–3 orders of magnitude over 5999 steps and the terminal mean
        pairwise cosine was `+1.000000`). A missing mask is rejected, never
        substituted.

        Phase 0 (SEEDING):        no-op (returns centroids detached — actual
                                  k-means is owned by training-time caller).
        Phase 1–3 (EMA_xxx):      centroids ← α · centroids + (1 − α) · mean(X|mask)
        Phase 4 (PROJECTED_SGD):  When `grad is not None`, the closed-form
                                  step `c_i ← (c_i − eta · grad_i) / ‖·‖₂`
                                  (`decompmoe-skeleton Req 18 Centroid Four-Phase Lifecycle Driver — Phase-4 SGD Step Extension (#req-18)`) is applied with re-projection
                                  + Invariant #4 near-zero fallback. When
                                  `grad is None`, legacy L2 retraction
                                  `centroids / ‖centroids‖₂` is preserved
                                  (backward-compat for callers predating
                                  the SGD step).

        Caller contract (wayfinder Req 13/27): `c_i` is excluded from the
        AdamW parameter group in every phase (Phase 4 `requires_grad=True`
        is only the gradient source for this driver step). Because
        `optimizer.zero_grad()` only clears registered parameters, the
        caller MUST explicitly set `c_i.grad = None` after this Phase-4
        `step(...)` returns.

        Arithmetic frame (wayfinder req-13): the driver operates in float32;
        BF16/FP16 stored inputs must be promoted before the update, and
        routing-chain updates must not run under reduced-precision autocast.
        """
        if mask is None:
            raise TypeError(
                "CentroidDriver.step requires an explicit per-expert `mask` "
                "(spec skeleton req-18: step(centroids, X, mask, *, grad=None, "
                "eta=1e-2)). Per-expert masked means m_i are undefined without "
                "it, and substituting a whole-batch mean broadcasts one vector "
                "to every centroid and collapses all territories to one point."
            )
        if self.phase == Phase.SEEDING:
            return centroids.detach()

        if int(self.phase) in _EMA_ALPHA:
            alpha = _EMA_ALPHA[int(self.phase)]
            # mask: (T, N_e) — soft assignment per token. There is no
            # `mask is None` fallback by construction: `mask` is a required
            # parameter, so this path always computes true per-expert means.
            # Empty-cell invariant (skeleton spec "Centroid Driver Semantic
            # Invariants" + Invariant 1): when n_i = 0, m_i must default
            # to the previous centroid c_i^(t-1) — NOT a direction-randomized
            # 0/clamp_min(eps).
            #
            # `mask` is a SOFT assignment (see above), so n_i = Σ_t p_{t,i} is
            # a real number that lies in (0, 1) for a dying expert. The
            # denominator is therefore n_i itself wherever n_i > 0, with
            # `torch.where` — not `clamp_min` — supplying the empty-cell guard:
            #   (a) a `clamp_min(1.0)` denominator under-scales m_i by the
            #       factor n_i inside (0, 1), producing neither the masked mean
            #       of skeleton req-18 nor a guarded value. Only (1-alpha)·m_i
            #       is scaled while alpha·c_i is not, so `candidate` is not an
            #       overall rescaling and a unit-norm assertion cannot see it.
            #   (b) the guard must hold in the BACKWARD pass as well: bare
            #       `weighted / n_i` is 0/0 at n_i = 0, and division's backward
            #       (grad/n_i and -grad·weighted/n_i²) is NaN there even when a
            #       `torch.where` masks the forward value.
            # For n_i >= 1 and for n_i == 0 this denominator is bit-identical
            # to `n_i.clamp_min(1.0)`; it differs only inside (0, 1).
            weights = mask
            n_i = weights.sum(dim=0)
            weighted = weights.T @ X  # zero when n_i = 0
            denom = torch.where(n_i > 0, n_i, torch.ones_like(n_i))
            mean_n = weighted / denom.unsqueeze(-1)
            mean = torch.where(n_i.unsqueeze(-1) > 0, mean_n, centroids)
            # Spherical re-projection invariant (Invariant 2): every EMA step
            # MUST enforce ‖c_i^(t+1)‖₂ ≡ 1.0. Near-zero candidate fallback
            # (‖candidate‖₂ < 1e-9): preserve the previous centroid to
            # prevent NaN and maintain spherical boundedness.
            candidate = alpha * centroids + (1.0 - alpha) * mean
            norm = candidate.norm(dim=-1, keepdim=True)
            use_old = norm < 1e-9
            out = torch.where(
                use_old, centroids, torch.nn.functional.normalize(candidate, dim=-1)
            )
            # Empty-cell passthrough (skeleton req-16 "Centroid Driver Semantic
            # Invariants" Invariant 1: n_i = 0 ⇒ c_i^(t+1) == c_i^(t) element-wise).
            # For an empty cell `mean` is already `centroids`, so `candidate` is
            # mathematically `centroids`, but `alpha*c + (1-alpha)*c` is NOT
            # bit-exact in float32 (alpha = 0.9 and 1-alpha = 0.1 are not
            # representable) and `normalize` adds further rounding. Returning
            # `centroids` directly for those rows makes the invariant bit-exact.
            return torch.where((n_i == 0).unsqueeze(-1), centroids, out)

        if self.phase == Phase.PROJECTED_SGD:
            # Phase-4 closed form (`decompmoe-skeleton Req 18 Centroid Four-Phase Lifecycle Driver — Phase-4 SGD Step Extension (#req-18)`): when `grad` is supplied,
            # apply `candidate = centroids - eta * grad`, then L2-retract
            # to the unit sphere. When `grad is None`, fall back to the
            # legacy L2 retraction of the input centroids (preserves the
            # pre-SGD-step contract for callers that do not provide grad).
            # Near-zero candidate fallback (Invariant #4, same pattern as
            # the EMA branch): preserve prev centroid when
            # ‖candidate‖₂ < 1e-9 instead of dividing a degenerate row
            # by ~0.
            candidate = centroids - eta * grad if grad is not None else centroids
            norm = candidate.norm(dim=-1, keepdim=True)
            use_old = norm < 1e-9
            return torch.where(
                use_old,
                centroids,
                torch.nn.functional.normalize(candidate, dim=-1),
            )

        raise ValueError(f"Unknown phase={self.phase!r}")


def territory_seeding(
    C_batch: Tensor,
    N_e: int,
    *,
    d_c: int,
) -> Tensor:
    """Canonical Phase 0 K-Means contract — deferred to training-time caller.

    Spec (wayfinder req-6 "C Extraction Differentiability And Centroid
    Lifecycle", Phase 0 sub-clause + new Requirement req-10 "Territory
    Seeding Deferred Contract"): the Spherical K-Means initialization
    `c_i^(t+1) = KMeans(C)` is **deferred to the training-time caller**.
    MVP scope per CLAUDE.md §7 places training execution out-of-scope, so
    this function is a thin contract placeholder that satisfies req-2
    "Formal Symbols And Code Naming" identifier-map membership
    (`territory_seeding` MUST be a codebase identifier) without
    implementing the actual K-Means.

    Spherical K-Means mathematical precondition: `C_batch ∈ (S^{d_c-1})^T`
    (unit-sphere points — `‖C_batch[t]‖₂ ≡ 1.0` for all `t`). This
    function does NOT perform runtime unit-sphere validation in MVP
    (deferred state); future active implementation MUST enforce it.

    Returns
    -------
    Tensor of shape (N_e, d_c)
        The K-Means centroids. **Never returned in MVP** — this function
        unconditionally raises NotImplementedError.

    Raises
    ------
    NotImplementedError
        Always. The verbatim message references spec req-2 + req-6 + req-10
        so future callers receive a self-locating error pointing to the
        deferred contract clauses.
    """
    raise NotImplementedError(
        f"territory_seeding: Phase 0 Spherical K-Means initialization is "
        f"deferred to the training-time caller per wayfinder spec req-2 "
        f"(identifier map), req-6 (Phase 0 sub-clause), and req-10 "
        f"(Territory Seeding Deferred Contract). Inputs were "
        f"C_batch.shape={tuple(C_batch.shape)}, N_e={N_e}, d_c={d_c}. "
        f"Drivers and inference-time callers MUST NOT invoke this "
        f"function; use CentroidDriver(Phase.SEEDING).step(centroids, X, "
        f"mask) for the no-op Phase 0 contract."
    )


__all__ = [
    "extract_C",
    "Phase",
    "CentroidDriver",
    "territory_seeding",
]
