"""Contract tests for phase lifecycle + parameter groups (A-3: A3-02/A3-03).

Guards wayfinder req-3/6/7/13/14/24/26/27 and decompmoe-skeleton
req-12/13/20 (change `specify-phase-lifecycle-and-param-groups`).
"""

from __future__ import annotations

import inspect
import math
from pathlib import Path

import pytest
import torch

from decompmoe import beta, extraction, safeguards, schedule
from decompmoe.schedule import phase_step_frozen_names, should_reset_adam

_REPO = Path(__file__).resolve().parents[1]
_WAYFINDER = _REPO / "openspec" / "specs" / "wayfinder" / "spec.md"
_SKELETON = _REPO / "openspec" / "specs" / "decompmoe-skeleton" / "spec.md"


def test_phase_step_frozen_names_canonical_sets() -> None:
    """A3-03: canonical code names; old display names are gone."""
    assert phase_step_frozen_names(0) == set()
    assert phase_step_frozen_names(1) == {
        "c_i",
        "gamma",
        "proj_W_K",
        "proj_W_V",
        "proj_b",
    }
    assert phase_step_frozen_names(2) == {"c_i", "gamma"}
    assert phase_step_frozen_names(3) == {"c_i"}
    assert phase_step_frozen_names(4) == set()
    for phase in range(5):
        s = phase_step_frozen_names(phase)
        assert not ({"beta_i", "W_K", "W_V", "b"} & s), (
            f"stale display name leaked into phase={phase}: {s!r}"
        )


def _is_frozen(name: str, phase: int) -> bool:
    """Hand-off premise witness (no src consumer yet; rule binds downstream)."""
    leaf = name.rsplit(".", 1)[-1]
    return leaf in phase_step_frozen_names(phase)


def test_freeze_matching_is_exact_leaf_name_not_substring() -> None:
    """A3-03: exact leaf attr name via rsplit, never substring matching."""
    # Positive exact-leaf matches.
    assert _is_frozen("experts.0.proj_b", 1) is True
    assert _is_frozen("router.gamma", 1) is True
    assert _is_frozen("oracle.c_i", 1) is True
    # Negative: substring witnesses that would trip a naive `leaf in name` /
    # `"b" in name` implementation.
    assert "b" in "proj_b" and "b" in "beta_i"
    assert _is_frozen("router.beta_i", 1) is False
    assert _is_frozen("experts.0.bias", 1) is False
    assert _is_frozen("experts.0.embedding", 1) is False
    # Phase-2 unfreezes proj_*; gamma stays frozen.
    assert _is_frozen("router.proj_W_K", 2) is False
    assert _is_frozen("router.proj_W_V", 2) is False
    assert _is_frozen("router.proj_b", 2) is False
    assert _is_frozen("router.gamma", 2) is True
    # Phase-3 unfreezes gamma; only c_i stays frozen.
    assert _is_frozen("router.gamma", 3) is False
    assert _is_frozen("oracle.c_i", 3) is True


def test_should_reset_adam_boundary_and_gamma_only_scope_witness() -> None:
    """A3-02: `should_reset_adam` is exact; rest is a hand-off premise witness.

    No optimizer-reset producer exists in `src/` yet (formalize-only hand-off),
    so the slot-clearing half is a PyTorch premise witness, not a src guard.
    """
    for prev in range(5):
        for nxt in range(5):
            expected = (prev == 3) and (nxt == 4)
            assert should_reset_adam(prev, nxt) == expected, (
                f"actual={should_reset_adam(prev, nxt)!r} for ({prev}, {nxt})"
            )

    torch.manual_seed(0)
    p_gamma = torch.nn.Parameter(torch.tensor([0.3, -0.2], dtype=torch.double))
    p_expert = torch.nn.Parameter(torch.tensor([1.0], dtype=torch.double))
    opt = torch.optim.AdamW(
        [
            {"params": [p_gamma], "weight_decay": 0.0},
            {"params": [p_expert], "weight_decay": 0.1},
        ],
        lr=0.01,
    )
    (p_gamma.pow(2).sum() + p_expert.pow(2).sum()).backward()
    opt.step()
    assert set(opt.state[p_gamma]) >= {"step", "exp_avg", "exp_avg_sq"}
    assert set(opt.state[p_expert]) >= {"step", "exp_avg", "exp_avg_sq"}

    other_before = {
        k: (v.clone() if torch.is_tensor(v) else v)
        for k, v in opt.state[p_expert].items()
    }
    # Spec-mandated scope at the True boundary: clear only gamma's slots.
    for slot in ("exp_avg", "exp_avg_sq", "step"):
        opt.state[p_gamma].pop(slot, None)
    assert opt.state[p_gamma] == {}
    for k, v in other_before.items():
        after = opt.state[p_expert][k]
        assert torch.equal(after, v) if torch.is_tensor(v) else after == v


def test_phase4_c_i_excluded_from_adamw_and_grad_cleared_after_driver_step() -> None:
    """A3-02: c_i is not in AdamW; zero_grad misses it; driver norm is 1.

    The post-step `c_i.grad = None` clearing has no training-loop producer in
    `src/` (hand-off); this test pins the PyTorch premise (zero_grad misses an
    unregistered parameter) and the driver's unit-norm projection.
    """
    torch.manual_seed(0)
    other = torch.nn.Parameter(torch.randn(3, dtype=torch.double))
    c_i = torch.nn.Parameter(torch.randn(2, 3, dtype=torch.double))
    c_i.requires_grad_(True)
    opt = torch.optim.AdamW([other], lr=0.01)
    assert all(p is not c_i for g in opt.param_groups for p in g["params"])

    loss = c_i.pow(2).sum()
    loss.backward()
    assert c_i.grad is not None and float(c_i.grad.abs().sum()) > 0.0
    opt.zero_grad()
    # zero_grad() only clears registered parameters; c_i.grad survives.
    assert c_i.grad is not None, "c_i is not in AdamW, so zero_grad must not clear it"

    centroids = torch.nn.functional.normalize(torch.randn(2, 3, dtype=torch.double), dim=-1)
    grad = torch.randn(2, 3, dtype=torch.double)
    driver = extraction.CentroidDriver(extraction.Phase.PROJECTED_SGD)
    out = driver.step(
        centroids,
        torch.zeros(4, 3, dtype=torch.double),
        torch.zeros(4, 2, dtype=torch.double),
        grad=grad,
        eta=0.1,
    )
    norms = out.norm(dim=-1)
    assert torch.allclose(norms, torch.ones_like(norms), atol=1e-6, rtol=0.0), (
        f"actual norms={norms.tolist()!r}"
    )
    # Post-step clearing (`c_i.grad = None`) is a downstream training-loop
    # hand-off; it is pinned by the live-spec text guard below, not simulated here.


def test_beta_effective_scalar_non_differentiable_and_inverse_temperature_vector() -> None:
    """A3-02 / Q-C3-4: scalar schedule helper vs differentiable per-expert vector."""
    sig = inspect.signature(schedule.beta_effective)
    assert list(sig.parameters) == ["gamma_p", "phase", "step", "total_steps"]
    assert sig.parameters["total_steps"].default == 100_000
    ann = sig.parameters["gamma_p"].annotation
    assert ann is float or ann == "float", f"actual annotation={ann!r}"

    g = torch.tensor(0.0, requires_grad=True)
    out = schedule.beta_effective(g, phase=2, step=6_000)  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
    assert out.requires_grad is False and out.grad_fn is None
    with pytest.raises(ValueError, match="only one element"):
        schedule.beta_effective(torch.zeros(16), phase=2, step=6_000)  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]

    torch.manual_seed(0)
    gamma = torch.linspace(-1.0, 1.0, 16, dtype=torch.double, requires_grad=True)
    betas = beta.inverse_temperature(gamma)
    assert betas.shape == (16,)
    # Independent closed-form computation using exp (not torch.sigmoid).
    expected = 0.1 + 31.9 / (1.0 + torch.exp(-gamma.detach()))
    assert torch.allclose(betas, expected, atol=1e-12, rtol=0.0), (
        f"actual={(betas - expected).abs().max().item()!r}"
    )
    betas.sum().backward()
    assert gamma.grad is not None
    s = torch.sigmoid(gamma.detach())
    expected_grad = 31.9 * s * (1.0 - s)
    assert torch.allclose(gamma.grad, expected_grad, atol=1e-12, rtol=0.0), (
        f"actual={(gamma.grad - expected_grad).abs().max().item()!r}"
    )


def test_rmsnorm_gain_named_witness() -> None:
    """A3-02: canonical `rmsnorm_gain` is load-bearing in the closed form."""
    eps = 1e-6
    h = torch.tensor([[3.0, 4.0]], dtype=torch.double)
    gain = torch.tensor([2.0, 0.5], dtype=torch.double)
    m = gain * h * torch.rsqrt(h.pow(2).mean(dim=-1, keepdim=True) + eps)
    denom = math.sqrt(12.5 + eps)
    expected = torch.tensor([[2.0 * 3.0 / denom, 0.5 * 4.0 / denom]], dtype=torch.double)
    assert torch.allclose(m, expected, atol=1e-12, rtol=0.0), (
        f"actual={m.tolist()!r} expected={expected.tolist()!r}"
    )


def test_step_order_ends_at_centroid_driver_step() -> None:
    """A3-02 skeleton req-12: STEP_ORDER last element aligns with driver step."""
    assert safeguards.STEP_ORDER == (
        "backward",
        "clip_grad_norm",
        "optimizer_step",
        "centroid_driver_step",
    )


def test_live_spec_text_carries_phase_lifecycle_and_param_group_clauses() -> None:
    """Text-drift guard only — NOT a §6.8 numerical obligation."""
    wf = _WAYFINDER.read_text(encoding="utf-8")
    for needle in [
        "rmsnorm_gain ⊙ x / sqrt",
        "**Canonical `gamma` shape and helper boundary**",
        "non-differentiable schedule-layer scalar helper",
        "per-expert vector `gamma ∈ R^{N_e}`",
        "CentroidDriver.step()",
        "`c_i.grad = None`",
        "only `gamma`'s AdamW state",
        "Excluded from AdamW (grad source only: `requires_grad=True`)",
        "**Parameter groups and weight-decay exemptions**",
        "no-decay group",
        "numeric values of `lr`, warmup, cosine schedule, and the `weight_decay` coefficient are intentionally NOT pinned",
        "**Hand-off note**",
        "**Frozen-name helper scope**",
    ]:
        assert needle in wf, f"actual=missing {needle!r} in wayfinder/spec.md"

    sk = _SKELETON.read_text(encoding="utf-8")
    for needle in [
        '`STEP_ORDER = ("backward", "clip_grad_norm", "optimizer_step", "centroid_driver_step")`',
        '`{"c_i", "gamma", "proj_W_K", "proj_W_V", "proj_b"}`',
        '`{"c_i", "gamma"}`',
        'name.rsplit(".", 1)[-1]',
        "substring matching",
        "`exp_avg`, `exp_avg_sq`, and `step`",
        "shape `(N_e,)`",
    ]:
        assert needle in sk, f"actual=missing {needle!r} in decompmoe-skeleton/spec.md"
