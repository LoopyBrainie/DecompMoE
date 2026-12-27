"""Contract guards for change `specify-router-block-and-grad-accum`.

Covers the `spec-code-readiness-2026-12-24` A-2 bucket rulings (Q-B2-1~5):

    A2-01  extract_C consumes the post-RoPE K (same in train / Prefill / Decode)
    A2-02  Pre-Norm mount formula `m = Norm(h)`, `x_out = h + Σ p_i·E_i(m)`
           and `BlockAdapter.forward_residual(x, K, V)` signature
    A2-03  detach boundary at the routing entry (not inside extract_C) and
           empty-expert dispatch skipped (`grad is None`, no zero-grad tensor)
    A2-04  global-batch gradient accumulation (weighted Cov identity) and
           per-optimizer-step EMA boundary (`0.99**32`)
    A2-05  mean-over-layers aggregation (`L = 4` sum = 4× mean)

NOTE (formalize-only scope, `CLAUDE.md` §7): `BlockAdapter.forward_residual`
and `GeometricRouter.route` have no producer in `src/`; tests below guard the
spec-level identities / protocol signatures and the existing `extract_C`
producer. The routing-entry detach / sparse-dispatch / accumulation-loop
implementations are deferred per the live-spec hand-off notes.
"""

from __future__ import annotations

import ast
import inspect
import math
import typing
from pathlib import Path

import pytest
import torch
from torch import Tensor

from decompmoe import config, contracts, extraction, gating, loss

_ROOT = Path(__file__).resolve().parents[1]
_WAYFINDER = _ROOT / "openspec" / "specs" / "wayfinder" / "spec.md"
_SKELETON = _ROOT / "openspec" / "specs" / "decompmoe-skeleton" / "spec.md"


# ---------------------------------------------------------------------------
# A2-02 — BlockAdapter.forward_residual(x, K, V)
# ---------------------------------------------------------------------------


def test_block_adapter_forward_residual_takes_x_k_v() -> None:
    sig = inspect.signature(contracts.BlockAdapter.forward_residual)
    params = list(sig.parameters)
    assert params == ["self", "x", "K", "V"], f"actual={params!r}"
    hints = typing.get_type_hints(contracts.BlockAdapter.forward_residual)
    assert hints["x"] is Tensor, f"actual={hints['x']!r}"
    assert hints["K"] is Tensor, f"actual={hints['K']!r}"
    assert hints["V"] is Tensor, f"actual={hints['V']!r}"
    assert hints["return"] is Tensor, f"actual={hints['return']!r}"


def test_block_adapter_forward_residual_contract_documents_entry_detach() -> None:
    """Entry contract (no producer exists yet — formalize-only deferral)."""
    doc = contracts.BlockAdapter.forward_residual.__doc__ or ""
    assert "K.detach(), V.detach()" in doc, f"actual={doc!r}"
    assert "Norm(h)" in doc, f"actual={doc!r}"


# ---------------------------------------------------------------------------
# A2-03 — extract_C has no internal detach; detached inputs isolate attention
# ---------------------------------------------------------------------------


def test_extract_C_body_has_no_detach_call() -> None:
    source = (_ROOT / "src" / "decompmoe" / "extraction.py").read_text(
        encoding="utf-8"
    )
    tree = ast.parse(source)
    fn = next(
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name == "extract_C"
    )
    detach_calls = [
        node
        for node in ast.walk(fn)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "detach"
    ]
    assert not detach_calls, (
        f"actual={len(detach_calls)} .detach() call(s) inside extract_C"
    )


def _extract_inputs() -> tuple[Tensor, Tensor, Tensor, Tensor, Tensor]:
    torch.manual_seed(0)
    B, H_kv, N, d_k, d_c = 1, 2, 2, 4, 4
    K = torch.randn(B, H_kv, N, d_k, dtype=torch.double).requires_grad_(True)
    V = torch.randn(B, H_kv, N, d_k, dtype=torch.double).requires_grad_(True)
    W_K = (torch.randn(H_kv, d_k, d_c, dtype=torch.double) * 0.1).requires_grad_(True)
    W_V = (torch.randn(H_kv, d_k, d_c, dtype=torch.double) * 0.1).requires_grad_(True)
    b = (torch.randn(H_kv, d_c, dtype=torch.double) * 0.1).requires_grad_(True)
    return K, V, W_K, W_V, b


def test_extract_C_keeps_k_v_differentiable_when_called_directly() -> None:
    K, V, W_K, W_V, b = _extract_inputs()
    C = extraction.extract_C(K, V, W_K, W_V, b, H_kv=2, d_c=4, eps=1e-6)
    C.sum().backward()

    for name, p in [("K", K), ("V", V), ("W_K", W_K), ("W_V", W_V), ("b", b)]:
        grad = p.grad
        assert grad is not None, f"{name} grad is None"
        norm = float(grad.norm().item())
        assert norm > 1e-12, f"{name} actual={norm!r} (silent zero gradient)"


def test_detached_inputs_isolate_attention_kv_and_keep_router_grads() -> None:
    """Semantics of the required detached-input contract (wayfinder Req 6).

    The routing-entry producer (`BlockAdapter.forward_residual`) is not
    implemented in this formalize-only skeleton (spec hand-off note); this
    test verifies the `extract_C` side: detached `K`/`V` inputs receive no
    gradient while router projection parameters still do.
    """
    K, V, W_K, W_V, b = _extract_inputs()
    C = extraction.extract_C(
        K.detach(), V.detach(), W_K, W_V, b, H_kv=2, d_c=4, eps=1e-6
    )
    C.sum().backward()

    assert K.grad is None, f"actual={K.grad!r} (attention K leaked gradient)"
    assert V.grad is None, f"actual={V.grad!r} (attention V leaked gradient)"
    for name, p in [("W_K", W_K), ("W_V", W_V), ("b", b)]:
        assert p.grad is not None, f"router {name} grad is None"
        norm = float(p.grad.norm().item())
        assert norm > 1e-12, (
            f"router {name} actual={norm!r} (must still get gradient)"
        )


# ---------------------------------------------------------------------------
# A2-02 — RMSNorm closed form and Pre-Norm forward formula
# ---------------------------------------------------------------------------


def test_rms_norm_closed_form_and_pre_norm_forward_formula() -> None:
    eps = 1e-6
    h = torch.tensor([[3.0, 4.0]], dtype=torch.double)
    mean_sq = float(h.pow(2).mean(dim=-1, keepdim=True).item())
    assert mean_sq == pytest.approx(12.5, abs=1e-12), f"actual={mean_sq!r}"

    # Norm (wayfinder Req 3): RMSNorm(x) = rmsnorm_gain ⊙ x / sqrt(mean(x²) + ε), gain = 1.
    m = h * torch.rsqrt(h.pow(2).mean(dim=-1, keepdim=True) + eps)
    expected_m0 = 3.0 / math.sqrt(12.5 + eps)
    expected_m1 = 4.0 / math.sqrt(12.5 + eps)
    expected_m = torch.tensor([[expected_m0, expected_m1]], dtype=torch.double)
    assert torch.allclose(m, expected_m, atol=1e-12, rtol=0.0), (
        f"actual max diff={(m - expected_m).abs().max().item()!r}"
    )
    norm_sq = float(m.pow(2).sum().item())
    expected_norm_sq = 2 * 12.5 / (12.5 + eps)
    assert norm_sq == pytest.approx(expected_norm_sq, abs=1e-12), (
        f"actual={norm_sq!r}, expected={expected_norm_sq!r}"
    )

    # Stub experts: E_0(x) = x, E_1(x) = 0; equal logits → p = [0.5, 0.5].
    logits = torch.zeros(1, 2, dtype=torch.double)
    masked = gating.topk_mask_with_neg_inf(logits, k=2)
    p = gating.local_softmax(masked)
    expected_p = torch.full((1, 2), 0.5, dtype=torch.double)
    assert torch.allclose(p, expected_p, atol=1e-12, rtol=0.0), (
        f"actual={p.tolist()!r}"
    )

    expert_outputs = torch.stack([m, torch.zeros_like(m)], dim=0)  # (2, 1, 2)
    x_out = h + torch.einsum("tn,ntd->td", p, expert_outputs)
    expected = torch.tensor(
        [[3.0 + 0.5 * expected_m0, 4.0 + 0.5 * expected_m1]],
        dtype=torch.double,
    )
    assert torch.allclose(x_out, expected, atol=1e-12, rtol=0.0), (
        f"actual max diff={(x_out - expected).abs().max().item()!r}"
    )

    # Pre-Norm is load-bearing: feeding h instead of m changes the result.
    wrong = h + 0.5 * h
    gap = float((x_out - wrong).abs().max().item())
    assert gap > 1e-3, f"actual norm gap={gap!r}"


# ---------------------------------------------------------------------------
# A2-04 — global-batch gradient accumulation removes the Cov(f, P) bias
# ---------------------------------------------------------------------------


def test_global_batch_accumulation_identity_removes_covariance_bias() -> None:
    N_e = 3
    f = torch.tensor(
        [
            [0.8, 0.2, 0.0],
            [0.2, 0.8, 0.0],
            [0.5, 0.5, 0.0],
            [0.0, 0.5, 0.5],
        ],
        dtype=torch.double,
    )
    P = torch.tensor(
        [
            [0.9, 0.1, 0.0],
            [0.1, 0.9, 0.0],
            [0.5, 0.5, 0.0],
            [0.0, 0.4, 0.6],
        ],
        dtype=torch.double,
    )
    G = f.shape[0]
    w = torch.full((G,), 1.0 / G, dtype=torch.double)  # equal-length frame

    per_micro = float(
        (w * (N_e * (f * P).sum(dim=1))).sum().item()
    )
    f_bar = (w[:, None] * f).sum(dim=0)
    P_bar = (w[:, None] * P).sum(dim=0)
    global_batch = float((N_e * (f_bar * P_bar).sum()).item())
    cov_term = float(
        (N_e * (w[:, None] * (f - f_bar) * (P - P_bar)).sum(dim=0)).sum().item()
    )

    assert per_micro - global_batch == pytest.approx(cov_term, abs=1e-12), (
        f"actual diff={per_micro - global_batch!r}, cov={cov_term!r}"
    )
    assert abs(cov_term) > 1e-6, (
        f"actual cov={cov_term!r} (witness must be non-trivial)"
    )


def test_weighted_global_batch_accumulation_identity_unequal_lengths() -> None:
    N_e = 2
    f = torch.tensor([[1.0, 0.0], [0.0, 1.0]], dtype=torch.double)
    P = torch.tensor([[1.0, 0.0], [0.0, 1.0]], dtype=torch.double)
    T = torch.tensor([1.0, 3.0], dtype=torch.double)
    w = T / T.sum()
    assert w.tolist() == pytest.approx([0.25, 0.75], abs=1e-12), (
        f"actual={w.tolist()!r}"
    )

    per_micro_weighted = float((w * (N_e * (f * P).sum(dim=1))).sum().item())
    f_bar = (w[:, None] * f).sum(dim=0)
    P_bar = (w[:, None] * P).sum(dim=0)
    global_batch = float((N_e * (f_bar * P_bar).sum()).item())
    cov_w = float(
        (N_e * (w[:, None] * (f - f_bar) * (P - P_bar)).sum(dim=0)).sum().item()
    )

    assert per_micro_weighted == pytest.approx(2.0, abs=1e-12), (
        f"actual={per_micro_weighted!r}"
    )
    assert global_batch == pytest.approx(1.25, abs=1e-12), (
        f"actual={global_batch!r}"
    )
    assert per_micro_weighted - global_batch == pytest.approx(0.75, abs=1e-12), (
        f"actual={per_micro_weighted - global_batch!r}"
    )
    assert per_micro_weighted - global_batch == pytest.approx(cov_w, abs=1e-12), (
        f"actual diff={per_micro_weighted - global_batch!r}, cov_w={cov_w!r}"
    )


def test_per_micro_batch_ema_collapse_closed_form() -> None:
    collapsed = 0.99 ** 32
    assert collapsed == pytest.approx(0.72498, abs=1e-5), f"actual={collapsed!r}"
    assert round(collapsed, 5) == pytest.approx(0.72498, abs=1e-12), (
        f"actual={round(collapsed, 5)!r}"
    )


# ---------------------------------------------------------------------------
# A2-05 — mean over layers (L = 4 sum is 4× mean)
# ---------------------------------------------------------------------------


def test_mean_over_layers_aggregation_not_sum() -> None:
    cfg = config.MVPConfig()
    assert cfg.L == 4, f"actual={cfg.L!r}"

    # Hand-computed witness at N_e = 2, d_c = 2: for c_1 = e_1 and
    # c_2 = (cos θ, sin θ), L_sep = cos²θ, so the four layers give
    # 1, 1/4, 0, 1/4 → sum = 1.5, mean = 0.375.
    angles = [0.0, math.pi / 3, math.pi / 2, 2 * math.pi / 3]
    per_layer = torch.stack(
        [
            loss.compute_L_sep(
                torch.tensor(
                    [[1.0, 0.0], [math.cos(theta), math.sin(theta)]],
                    dtype=torch.double,
                )
            )
            for theta in angles
        ]
    )
    assert per_layer.tolist() == pytest.approx(
        [1.0, 0.25, 0.0, 0.25], abs=1e-12
    ), f"actual={per_layer.tolist()!r}"

    mean = loss._mean_over_layers(per_layer)
    total = per_layer.sum()
    assert float(mean) == pytest.approx(0.375, abs=1e-12), (
        f"actual={float(mean)!r}"
    )
    assert float(total) == pytest.approx(1.5, abs=1e-12), (
        f"actual={float(total)!r}"
    )
    alpha = loss.ALPHA
    assert alpha == pytest.approx(0.01, abs=1e-12), f"actual={alpha!r}"
    assert alpha * total == pytest.approx(4 * alpha * mean, abs=1e-12), (
        f"actual={float(alpha * total)!r}"
    )


# ---------------------------------------------------------------------------
# A2-03 — empty-expert dispatch skipped: grad is None vs zero-grad drift
# ---------------------------------------------------------------------------


def test_empty_expert_adamw_drift_requires_skipping_empty_shards() -> None:
    lr, wd = 0.01, 0.1
    # Zero gradient tensor: AdamW decoupled weight decay still applies.
    w_zero = torch.nn.Parameter(torch.tensor([1.0], dtype=torch.double))
    opt_zero = torch.optim.AdamW([w_zero], lr=lr, weight_decay=wd)
    w_zero.grad = torch.zeros_like(w_zero)
    opt_zero.step()
    drift = float(w_zero.item() - 1.0)
    expected = 1.0 - lr * wd
    assert w_zero.item() == pytest.approx(expected, abs=1e-12), (
        f"actual={w_zero.item()!r}, expected={expected!r}"
    )
    assert drift != 0.0, f"actual drift={drift!r} (zero grad must still decay)"

    # grad is None: the untouched expert stays bit-identical.
    w_none = torch.nn.Parameter(torch.tensor([1.0], dtype=torch.double))
    opt_none = torch.optim.AdamW([w_none], lr=lr, weight_decay=wd)
    w_none.grad = None
    opt_none.step()
    assert torch.equal(w_none.detach(), torch.tensor([1.0], dtype=torch.double)), (
        f"actual={w_none.item()!r} (grad is None must leave weight unchanged)"
    )


# ---------------------------------------------------------------------------
# Live spec text-drift guard (NOT a §6.8 numerical obligation)
# ---------------------------------------------------------------------------


def test_live_spec_text_carries_router_block_and_grad_accum_contract_clauses() -> None:
    """Text-drift guard only — NOT a §6.8 numerical obligation.

    Numeric claims are guarded by the numeric tests above; this test only
    keeps the contract clauses from being silently dropped from the live spec.
    """
    wf = _WAYFINDER.read_text(encoding="utf-8")
    for needle in [
        "**Key input frame (post-RoPE)**",
        "`k_t^{post} = R_t · k_t^{pre}`",
        "**Pre-Norm mount topology**",
        "ffn_norm",
        "moe_norm",
        "RMSNorm(x) = rmsnorm_gain ⊙ x / sqrt((1/d_model) · Σ_j x_j² + ε)",
        "m = Norm(h)",
        "**Router-Entry Detach Boundary",
        "K.detach(), V.detach()",
        "**Empty-expert dispatch**",
        "Cov^w_b(f_i, P_i)",
        "(1/L) · Σ_{l=1}^{L} L_lb^l",
    ]:
        assert needle in wf, f"actual=missing {needle!r} in wayfinder/spec.md"

    sk = _SKELETON.read_text(encoding="utf-8")
    for needle in [
        "forward_residual(self, x: Tensor, K: Tensor, V: Tensor) -> Tensor",
        "post-RoPE",
        "m = Norm(h)",
        "grad is None",
        "global-batch",
        "(1/L) · Σ_l L_lb^l",
        "**Hand-off note**",
    ]:
        assert needle in sk, f"actual=missing {needle!r} in decompmoe-skeleton/spec.md"
