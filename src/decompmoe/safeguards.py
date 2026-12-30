"""Numerical safeguards (Req 13) — 5 helpers + STEP_ORDER constant.

Standard training step:
    STEP_ORDER = ('backward', 'clip_grad_norm', 'optimizer_step', 'centroid_driver_step')

STEP_ORDER describes ONE optimizer step: under gradient accumulation over G
micro-batches, `backward` spans all G micro-batch backward passes while
`clip_grad_norm`, `optimizer.step()`, `CentroidDriver.step()` and the EMA
updates each execute once per optimizer step (wayfinder Req 13). The final
stage is aligned with `CentroidDriver.step()`: in Phase 4 it is
`CentroidDriver(PROJECTED_SGD).step(...)` (Projected SGD + L2 re-projection),
and afterwards the caller explicitly sets `c_i.grad = None` because `c_i` is
not registered in AdamW and `optimizer.zero_grad()` does not clear it.
Per-micro-batch EMA is forbidden: at G = 32 it collapses the Phase 3 `0.99`
inertia to `0.99**32`.

Five safeguards (A6a-2):
    1. Global gradient clipping at threshold 1.0.
    2. NaN detection & escalation ladder (1 → skip, 3 → div_lr_10, 10 → halt).
    3. Dead-expert splitting/resurrection (Phase 2 only; `rate_limit_steps = 1000`
       is a per-call deferral gate: `Δ < rate_limit_steps` returns `set()`,
       otherwise every expert meeting the per-step trigger is returned — no
       per-window quota of one). A resurrection event combines centroid clone+perturb,
       expert-weight clone+perturb (std 1e-4), operational-beta writeback to
       both slots, and AdamW-state clearing; the weight/gamma/optimizer part
       is a downstream training-loop hand-off (no ExpertPool / optimizer
       container exists in src/).
    4. β saturation guard (warning at 30.4 = 0.95·β_max; LR halve at 28.8 = 0.90·β_max).
    5. Loss spike defense (LR × 0.8 when phase ≥ 3 and L_task > 2.5·EMA(L_task)).

AMP boundary: only BF16 AMP is supported (no GradScaler); routing-chain
tensors are FP32 (wayfinder req-13).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, Literal

import torch
from torch import Tensor

from decompmoe.beta import BETA_MAX
from decompmoe.sphere import spherical_l2_normalize

if TYPE_CHECKING:
    # Imported for the type checker only: `MVPConfig` is a frozen dataclass
    # that a caller hands in, and the annotation is a string so nothing is
    # resolved at runtime. A runtime import would add an edge from this
    # module to `decompmoe.config` for no benefit.
    from decompmoe.config import MVPConfig

# Saturation thresholds (Req 13 / A6a-2)
BETA_SATURATION_WARN: Final[float] = 0.95 * BETA_MAX  # 30.4
BETA_SATURATION_HALVE: Final[float] = 0.90 * BETA_MAX  # 28.8

# Dead-expert resurrection parameters (wayfinder Req 13 / archived spec).
# Threshold is parameterized by N_e (= 1/(2·N_e)); at MVP N_e=16 this
# evaluates to 1/32. Previously hardcoded to 1/128 (N_e=64 legacy).
DEAD_EXPERT_CONSEC_STEPS: Final[int] = 200
RESURRECTION_RATE_LIMIT_STEPS: Final[int] = 1000


def _dead_expert_threshold(N_e: int) -> float:
    """Return the dead-expert threshold `1 / (2·N_e)` for the given N_e."""
    return 1.0 / (2.0 * N_e)


# Loss-spike defense (A6a-2)
LOSS_SPIKE_RATIO: Final[float] = 2.5
LOSS_SPIKE_LR_SCALE: Final[float] = 0.8

STEP_ORDER: Final[tuple[str, ...]] = (
    "backward",
    "clip_grad_norm",
    "optimizer_step",
    "centroid_driver_step",
)


NaNAction = Literal["skip", "div_lr_10", "halt"]


def clip_global_grad_norm_(params, max_norm: float = 1.0) -> float:
    """Clip gradients in-place to global L2 norm ≤ `max_norm`. Returns the pre-clip norm."""
    pre_norm = torch.nn.utils.clip_grad_norm_(params, max_norm=max_norm)
    # `torch.nn.utils.clip_grad_norm_` always returns `total_norm` as a 0-dim
    # tensor, so the `pre_norm.dim() == 0` test that used to guard this call was
    # unconditionally true and its `else` branch was unreachable — and would
    # have raised `ValueError` had it ever been reached, since `float()` of a
    # multi-element tensor fails.
    return float(pre_norm)


def nan_ladder(consecutive_nan: int) -> tuple[NaNAction, float, bool]:
    """NaN escalation ladder per A6a-2."""
    if consecutive_nan >= 10:
        return ("halt", 1.0, True)
    if consecutive_nan >= 3:
        return ("div_lr_10", 0.1, False)
    if consecutive_nan >= 1:
        return ("skip", 1.0, False)
    return ("skip", 1.0, False)


def should_resurrect(
    f_history: list[list[float]],
    current_step: int,
    last_resurrection_step: int,
    *,
    N_e: int,
    consec: int = DEAD_EXPERT_CONSEC_STEPS,
    rate_limit_steps: int = RESURRECTION_RATE_LIMIT_STEPS,
    threshold: float | None = None,
) -> set[int]:
    """Return set of expert indices that need resurrection.

    An expert `i` qualifies when `f_i < threshold` for `consec` consecutive
    steps. The rate limit is a **per-call deferral gate** (`Δ := current_step −
    last_resurrection_step`): `Δ < rate_limit_steps` returns `set()`, while
    `Δ >= rate_limit_steps` returns **every expert** satisfying the per-step
    trigger in this call (wayfinder Req 13 Numerical Safeguards (#req-13)
    scope correction; there is no per-window quota of one).

    Spec (wayfinder Req 13): the threshold is parameterized by N_e as
    `1 / (2·N_e)`; at MVP N_e=16 this evaluates to 1/32. Pass an explicit
    `threshold` to override (e.g. for testing the rate-limit edge cases
    without changing N_e).
    """
    if threshold is None:
        threshold = _dead_expert_threshold(N_e)
    if current_step - last_resurrection_step < rate_limit_steps:
        return set()
    if len(f_history) < consec:
        return set()
    recent = f_history[-consec:]
    flagged = set()
    for i in range(N_e):
        if all(snap[i] < threshold for snap in recent):
            flagged.add(i)
    return flagged


def resurrection_perturb_distribution(
    f_per_expert: Tensor,
    target_idx: int,
    eps_std: float = 0.05,
    *,
    dim: int | None = None,
) -> Tensor:
    """Per-expert clone perturbation: `ε ~ N(0, eps_std²·I)`.

    Spec (wayfinder ADDED "Resurrection Perturbation Per-Expert Contract"):
    returns a SINGLE-expert tensor of shape `(d_c,)` or `(d_model·d_ffn,)`
    — NOT a per-expert `(N_e,)` tensor. `target_idx` selects the expert
    being resurrected (kept for contract compatibility); `dim` MUST be
    passed explicitly (signature `(d_c,)` at MVP). No default — passing
    `dim=None` raises `TypeError` to prevent silent use of
    `f_per_expert.shape[-1] == N_e` (which would violate the per-expert
    contract by returning an `(N_e,)` perturbation).

    The leading positional `f_per_expert` is the canonical per-expert
    routing-frequency tensor — its **trailing axis** MUST equal `N_e`,
    with leading dims arbitrary (e.g. `(N_e,)`, `(T, N_e)`,
    `(B, N, N_e)`). The trailing-axis = `N_e` contract is enforced by
    the **canonical call site `resurrect_expert`**, which anchors the
    check on the spec constant `cfg.N_e` and raises `ValueError` when
    `f_per_expert.shape[-1] != cfg.N_e`; this primitive performs only
    the cheap `ndim ≥ 1` sanity guard so a 0-D scalar cannot reach the
    perturbation. The value itself is not consumed by the perturbation
    (the perturbation is a fresh Gaussian sample independent of the
    routing distribution); the parameter exists for caller symmetry
    with `resurrect_expert`'s single-event contract (spec `wayfinder`
    Req 32, anchor `<a id="req-32">`).

    The returned perturbation inherits `f_per_expert`'s `device` and `dtype`,
    so `c_centroids[j_star] + ε` stays on the centroid tensor's device and
    floating frame.

    The layer-2 anchor is `cfg.N_e`, NOT the input's own
    `β_per_expert.shape[0]`: the wrapper assigns
    `f_per_expert = β_per_expert.detach()`, so a
    `f_per_expert.shape[-1] == β_per_expert.shape[0]` self-check is
    identically true for any 1-D tensor and would silently admit a
    wrong-length `β`. That vacuous form was an earlier draft, replaced
    by commit `0b2202e` with the `cfg.N_e` anchor; it is recorded here
    only as superseded history, never as a live contract.
    """
    del target_idx  # contract signature only; perturbation is one vector
    # Layer-1 sanity guard: 0-D scalar/empty tensor cannot reach the
    # perturbation. The layer-2 trailing-axis = N_e contract is enforced
    # at the canonical call site (`resurrect_expert`) which holds both
    # β_per_expert and f_per_expert — this primitive is intentionally
    # MVPConfig-free for testability and direct-call ergonomic use.
    if f_per_expert.ndim < 1:
        raise ValueError(
            f"f_per_expert must have ndim ≥ 1 (trailing axis is N_e); "
            f"got ndim={f_per_expert.ndim}, shape={tuple(f_per_expert.shape)}"
        )
    if dim is None:
        raise TypeError(
            "resurrection_perturb_distribution requires explicit `dim` "
            "(spec Req 28: shape (d_c,) or (d_model·d_ffn,) per single "
            "expert — not the implicit (N_e,) derived from "
            "`f_per_expert.shape[-1]`)."
        )
    if not isinstance(dim, int):
        dim = int(dim)
    return (
        torch.randn(dim, device=f_per_expert.device, dtype=f_per_expert.dtype)
        * eps_std
    )


RESURRECTION_BETA_DECAY: Final[float] = 0.85


def apply_resurrection_beta_decay(β_per_expert: Tensor, j_star: int, i: int) -> Tensor:
    """Same-event β mutation on resurrection (returns a NEW tensor).

    Spec: β_i ← 0.85·β_{j*} AND β_{j*} ← 0.85·β_{j*} as part of the same
    event. The donor value is read BEFORE either write (immutability:
    input tensor is never mutated).

    The numeric β vector is parameterisation-agnostic: in the Phase-2
    resurrection hand-off the caller passes the operational per-expert
    β^eff vector, so the returned both-slot value is the pre-floor target
    0.85·β^eff_{j*}; the downstream loop applies t = max(1.0, returned) and
    writes γ_i = γ_{j*} = logit((t − 0.1)/31.9) (wayfinder req-13/32).
    """
    donor = β_per_expert[j_star].item()
    if not isinstance(donor, float):
        donor = float(donor)
    out = β_per_expert.clone()
    out[j_star] = RESURRECTION_BETA_DECAY * donor
    out[i] = RESURRECTION_BETA_DECAY * donor
    return out


def resurrect_expert(
    i: int,
    j_star: int,
    β_per_expert: Tensor,
    c_centroids: Tensor,
    cfg: MVPConfig,
    *,
    eps_std: float = 0.05,
) -> tuple[Tensor, Tensor]:
    """Single-event resurrection: clone-and-perturb + β decay in same call stack.

    Spec (wayfinder Req 32, anchor `<a id="req-32">`):
    the perturbation and the `β_i ← 0.85·β_{j*}` AND `β_{j*} ← 0.85·β_{j*}`
    mutation MUST execute as part of the same resurrection event. This
    wrapper is the canonical single-event API; callers MUST use it instead
    of calling the two primitives independently. The wrapper's linear code
    path is a synchronous function composition (no `await`/`yield`/`spawn`)
    — the two primitive calls happen in the same Python call stack.

    Returns `(c_perturbed, β_per_expert_new)`:
    - `c_perturbed`: shape `(cfg.d_c,)` and on the unit sphere,
      `c_perturbed = spherical_l2_normalize(c_centroids[j_star] + ε)` where
      `ε = resurrection_perturb_distribution(f_per_expert, j_star,
      eps_std=eps_std, dim=cfg.d_c)`. The **first positional argument of the
      primitive is `f_per_expert`** — the wrapper's own
      `f_per_expert = β_per_expert.detach()` — and `dim` is the
      **keyword-only, required** `cfg.d_c` (the primitive raises `TypeError`
      when `dim=None`; its value is not consumed, it only fixes the output
      length of the per-expert perturbation).
    - `β_per_expert_new`: cloned tensor with
      `β[i] ← 0.85·β[j_star].item()` AND `β[j_star] ← 0.85·β[j_star].item()`
      applied (donor read BEFORE either write, per immutability).

    The clone source is row `j_star` (**the donor**), not row `i`: `i` is
    the dead expert whose own centroid is exactly the degenerate quantity
    this event exists to replace, and cloning it would return a perturbed
    copy of the state being repaired. This mirrors the β double-write,
    which likewise reads its pre-write value from `β_per_expert[j_star]`.

    `c_centroids` is a **required per-call argument** (shape `(N_e, d_c)`,
    unit-norm rows), not a field of `MVPConfig`: the donor differs on every
    resurrection event, whereas `MVPConfig` is frozen configuration. Its
    absence would make Req 28's "perturb the single cloned expert"
    unsatisfiable — which is why the previous form, returning the bare `ε`
    as the new centroid, was wrong: `ε ~ N(0, eps_std²·I)` has
    `E‖ε‖₂ = eps_std·√2·Γ((d_c+1)/2)/Γ(d_c/2) ≈ 0.196901` at
    `d_c = 16, eps_std = 0.05` (the RMS `eps_std·sqrt(d_c) = 0.2` is an
    upper bound on the mean, not the mean), so
    assigning it to `c_i` broke `‖c_i‖₂ = 1` before any other invariant
    could be checked, and placed the revived expert in a direction
    orthogonal to its donor (`E[cos] ≈ 0`, `90.02°`).

    Preconditions: `0 ≤ i, j_star < β_per_expert.shape[0]`; `i ≠ j_star`
    (spec scenario); `c_centroids.shape == (cfg.N_e, cfg.d_c)`;
    `cfg` MUST be `MVPConfig`.

    Phase-2 operational hand-off (wayfinder req-13/32): pass the current
    per-expert operational `β^eff` vector as `β_per_expert`; the returned
    `β_per_expert_new` carries pre-floor `0.85·β^eff_{j*}` in both slots.
    The downstream training loop must, in the same event before the next
    forward/optimizer step, (i) sync `W_g/W_u/W_d` for expert i from donor
    j_star with independent N(0, (1e-4)²) noise (same rule all matrices),
    (ii) apply `t = max(1.0, returned[j_star])` to both slots and write
    `γ_i = γ_{j*} = logit((t − 0.1)/31.9)` on the per-expert (N_e,) gamma
    vector (phase-2 gradient-channel freeze does not block this hard
    write), and (iii) clear expert-i weight AdamW state (exp_avg/exp_avg_sq/
    step) and zero gamma state slices [i]/[j*] if state exists. The
    canonical wrapper signature and return shape are unchanged; no
    ExpertPool / optimizer container exists in `src/` (hand-off).
    """
    from decompmoe.config import MVPConfig  # local import to avoid cycle
    if not isinstance(cfg, MVPConfig):
        raise TypeError(f"cfg must be MVPConfig; got {type(cfg).__name__}")
    if i == j_star:
        raise ValueError(
            f"resurrect_expert requires i ≠ j_star (donor != receiver); "
            f"got i={i}, j_star={j_star}"
        )
    N = β_per_expert.shape[0]
    if not (0 <= i < N and 0 <= j_star < N):
        raise IndexError(
            f"resurrect_expert indices out of range: i={i}, j_star={j_star}, "
            f"β_per_expert.shape[0]={N}"
        )
    # Layer-2 trailing-axis = N_e contract (spec `wayfinder` Req 28 / Req 32,
    # anchors `<a id="req-28">` / `<a id="req-32">`; `cfg.N_e` anchor
    # introduced by commit `0b2202e`):
    # `β_per_expert ∈ R^{N_e}` — canonical 1-D, length exactly `cfg.N_e`.
    # The wrapper holds both `β_per_expert` and `f_per_expert`, so we can
    # pair them and verify the per-expert axis agrees against the SPEC
    # constant `cfg.N_e`, NOT against the input's own shape[0] (which would
    # be a vacuous self-check for any 1-D tensor — shape[-1] == shape[0]).
    # The primitive alone cannot perform this check because it doesn't
    # have N_e context; the wrapper is the natural enforcement point.
    f_per_expert = β_per_expert.detach()
    if f_per_expert.shape[-1] != cfg.N_e:
        raise ValueError(
            f"f_per_expert trailing axis must equal N_e (= cfg.N_e "
            f"= {cfg.N_e}); got f_per_expert.shape={tuple(f_per_expert.shape)}"
        )
    # Clone source is the DONOR row `j_star` (spec wayfinder Req 32): `c_centroids`
    # MUST be the full `(N_e, d_c)` centroid matrix so that row `j_star` is
    # addressable and so that a wrong-shaped matrix cannot silently broadcast
    # (a `(d_c,)` row vector would make `c_centroids[j_star]` a scalar).
    if c_centroids.shape != (cfg.N_e, cfg.d_c):
        raise ValueError(
            f"c_centroids must have shape (N_e, d_c) = ({cfg.N_e}, {cfg.d_c}); "
            f"got {tuple(c_centroids.shape)}"
        )
    # Pass the (detached) β_per_expert as the leading positional arg of
    # the perturbation primitive — this satisfies the spec's "f_per_expert
    # leading positional argument" contract while reusing the data we
    # already have on hand. The primitive's layer-1 ndim ≥ 1 guard
    # accepts any tensor with a trailing axis (including 1-D (N_e,) and
    # 3-D (B, N, N_e)); the layer-2 pair-check above is the canonical
    # N_e verification.
    ε = resurrection_perturb_distribution(
        f_per_expert, j_star, eps_std=eps_std, dim=cfg.d_c
    )
    # Req 28's "perturb the single cloned expert": perturb the DONOR's
    # centroid, then renormalize back onto S^{d_c−1}. Returning the bare ε
    # (the pre-A-3 behaviour) violated both the unit-norm invariant and the
    # donor-proximity intent.
    c_perturbed = spherical_l2_normalize(c_centroids[j_star] + ε)
    β_per_expert_new = apply_resurrection_beta_decay(β_per_expert, j_star, i)
    return c_perturbed, β_per_expert_new


def beta_saturation_warning(β_per_expert: Tensor) -> bool:
    """True iff any single `β_i > 30.4` (95% of β_max)."""
    return bool((β_per_expert > BETA_SATURATION_WARN).any().item())


def beta_saturation_global_halve(β_per_expert: Tensor) -> bool:
    """True iff more than 50% of `β_i > 28.8` (90% of β_max)."""
    n = β_per_expert.numel()
    return bool((β_per_expert > BETA_SATURATION_HALVE).sum().item() > n / 2)


def loss_spike_defense(
    L_task: float, L_task_ema: float, phase: int, ratio: float = LOSS_SPIKE_RATIO
) -> bool:
    """True iff phase ≥ 3 and `L_task > ratio · L_task_ema`."""
    if phase < 3:
        return False
    return L_task > ratio * L_task_ema


__all__ = [
    "STEP_ORDER",
    "BETA_SATURATION_WARN",
    "BETA_SATURATION_HALVE",
    "DEAD_EXPERT_CONSEC_STEPS",
    "RESURRECTION_RATE_LIMIT_STEPS",
    "LOSS_SPIKE_RATIO",
    "LOSS_SPIKE_LR_SCALE",
    "clip_global_grad_norm_",
    "nan_ladder",
    "should_resurrect",
    "resurrection_perturb_distribution",
    "apply_resurrection_beta_decay",
    "resurrect_expert",
    "beta_saturation_warning",
    "beta_saturation_global_halve",
    "loss_spike_defense",
]
