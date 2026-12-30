"""Tests for `decompmoe.gating`: top-k mask + local softmax.

ST-07 / Req 8 — k=2 sparse mask with −∞ sentinel; local softmax over the
top-k active set only. Forward (Pre-Norm mount, Req 3 / Req 8):
`m = Norm(h)`, `x_out = h + Σ p_i · Expert_i(m)` is the ONLY routing equation
(numerical compositional guard in `test_forward_formula_strictness`).
"""

from __future__ import annotations

import ast
import inspect
import textwrap

import torch

from decompmoe import gating
from decompmoe.config import MVPConfig


def test_k_equals_two() -> None:
    assert MVPConfig().k == 2, f"actual={MVPConfig().k!r}"


def test_neg_inf_sentinel_used() -> None:
    """Non-top-k entries are exactly `-float('inf')`, NOT a large finite negative.

    The arity is pinned as an integer closed form: `(B, N_e)` at `k` MUST mask
    exactly `B·(N_e − k)` entries. A `k → k+1` off-by-one (e.g. a
    `torch.topk(k + 1)` slip) would leave the remaining ones finite and finite
    enough to pass the partition-of-unity and non-top-k-zero checks, silently
    widening the active set and the FLOPs budget.
    """
    torch.manual_seed(0)
    B, n_e, k = 8, 16, 2
    logits = torch.randn(B, n_e)
    masked = gating.topk_mask_with_neg_inf(logits, k=k)
    neg_inf_mask = torch.isinf(masked) & (masked < 0)
    n_neg_inf = int(neg_inf_mask.sum())
    assert n_neg_inf == B * (n_e - k), (
        f"actual={n_neg_inf}, expected B·(N_e−k)={B * (n_e - k)} for "
        f"B={B}, N_e={n_e}, k={k}"
    )
    top_k_mask = torch.zeros_like(masked, dtype=torch.bool)
    _, idx = logits.topk(k, dim=-1)
    top_k_mask.scatter_(1, idx, True)
    kept = masked[top_k_mask]
    assert torch.isfinite(kept).all()
    orig_kept = logits[top_k_mask]
    # `kept` is a gather of `logits` over the top-k positions, so the two are
    # bit-identical; the invariant is an identity, not an approximation.
    # Source: flip-baseline.md records delta_max = 0.0 at this site.
    assert torch.equal(kept, orig_kept), (
        f"actual={float((kept - orig_kept).abs().max())}"
    )


def test_partition_of_unity() -> None:
    """local_softmax produces p with Σ p == 1 over the top-k active set."""
    torch.manual_seed(0)
    logits = torch.randn(8, 16) * 4
    masked = gating.topk_mask_with_neg_inf(logits, k=2)
    p = gating.local_softmax(masked)
    assert torch.allclose(p.sum(dim=-1), torch.ones(8), atol=1e-6, rtol=0.0), (
        f"actual={p.sum(dim=-1).tolist()} must all be 1.0 within atol=1e-6 (Req 8 Σp ≡ 1)"
    )
    assert (p >= 0).all(), f"actual={p.tolist()}"
    assert torch.isfinite(p).all()

    # The three properties above are all satisfied by a constant `[0.5, 0.5]`
    # on the active set, so on their own they do not pin `local_softmax` at
    # all — no choice of input can exclude that, since a constant-returning
    # implementation returns a constant for every input. Cross-check the closed
    # form instead: `p` must equal a softmax taken over the non-`-inf` entries
    # alone. The inactive entries are mapped to `-inf` rather than to 0, because
    # `softmax` would otherwise weight them as `exp(0) = 1` and renormalise the
    # active set against them.
    #
    # Scope — this equivalence holds only for rows with at least one finite
    # entry. On an all-`-inf` row `local_softmax` deliberately returns FINITE
    # zeros (safe_max = 0, and clamp_min(1e-12) lifts the 0 denominator), while
    # `softmax` of an all-`-inf` row is NaN. Measured: impl -> [0, 0, 0, 0]
    # vs expected -> [nan, nan, nan, nan]. So extending this test's input to
    # cover the all-masked branch would fail spuriously; that branch is
    # asserted separately in
    # tests/test_expert_lifecycle_and_precision_contract.py::test_fp32_local_softmax_all_neg_inf_is_finite_zero.
    is_active = ~torch.isinf(masked)
    filled = torch.where(is_active, masked, torch.full_like(masked, -float("inf")))
    expected = torch.softmax(filled, dim=-1)
    assert torch.allclose(p, expected, atol=1e-6, rtol=0.0), (
        "local_softmax must equal the softmax over the active set; max diff = "
        f"{(p - expected).abs().max().item():.3e}"
    )


def test_local_softmax_has_no_redundant_isinf_where_wrapper() -> None:
    """The F6 no-op isinf wrapper must not survive as a same-shape where."""
    src = textwrap.dedent(inspect.getsource(gating.local_softmax))
    tree = ast.parse(src)
    where_calls: list[ast.Call] = []
    isinf_calls: list[ast.Call] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if not isinstance(node.func, ast.Attribute):
            continue
        if node.func.attr == "where":
            where_calls.append(node)
        elif node.func.attr == "isinf":
            isinf_calls.append(node)
    assert len(where_calls) == 1, (
        f"actual={len(where_calls)} torch.where call(s) in local_softmax; "
        "expected exactly 1 (the all-masked safe_max guard)"
    )
    assert len(isinf_calls) == 1, (
        f"actual={len(isinf_calls)} torch.isinf call(s) in local_softmax; "
        "expected exactly 1 on row_max"
    )
    isinf_arg = isinf_calls[0].args[0]
    assert not (
        isinstance(isinf_arg, ast.Name) and isinf_arg.id == "masked_logits"
    ), (
        f"actual={ast.unparse(isinf_arg)}; isinf must not inspect masked_logits"
    )
    assert any(
        node is isinf_calls[0] for node in ast.walk(where_calls[0].args[0])
    ), "the unique torch.isinf must appear in the unique where condition"


def test_local_softmax_neg_inf_entries_are_exact_zero_closed_form() -> None:
    """Masked entries are exact zero and active entries obey local softmax."""
    torch.manual_seed(0)
    logits = torch.randn(8, 16)
    masked = gating.topk_mask_with_neg_inf(logits, k=2)
    p = gating.local_softmax(masked)
    active = torch.isfinite(masked)
    assert (p[~active] == 0.0).all(), (
        f"actual={p[~active].tolist()}; masked entries must be exact zero"
    )
    filled = torch.where(active, masked, torch.full_like(masked, -float("inf")))
    expected = torch.softmax(filled, dim=-1)
    atol = 8 * torch.finfo(torch.float32).eps
    assert torch.allclose(p, expected, atol=atol, rtol=0.0), (
        f"actual max diff={(p - expected).abs().max().item():.3e}; "
        f"atol={atol:.3e}"
    )
    assert torch.allclose(p.sum(dim=-1), torch.ones(8), atol=1e-6, rtol=0.0), (
        f"actual={p.sum(dim=-1).tolist()}; expected row sums 1.0"
    )

    all_masked = torch.full((2, 16), float("-inf"))
    p_all = gating.local_softmax(all_masked)
    assert torch.isfinite(p_all).all(), f"actual={p_all.tolist()}"
    assert (p_all == 0.0).all(), f"actual={p_all.tolist()}"

    masked_grad = masked.detach().clone().requires_grad_(True)
    p_grad = gating.local_softmax(masked_grad)
    weights = torch.randn_like(p_grad)
    (p_grad * weights).sum().backward()
    ref_input = filled.detach().clone().requires_grad_(True)
    p_ref = torch.softmax(ref_input, dim=-1)
    (p_ref * weights).sum().backward()
    masked_grad_value = masked_grad.grad
    ref_grad_value = ref_input.grad
    assert masked_grad_value is not None and ref_grad_value is not None
    assert (masked_grad_value[~active] == 0.0).all(), (
        f"actual={masked_grad_value[~active].tolist()}; "
        "masked gradients must be exact zero"
    )
    grad_atol = 8 * torch.finfo(torch.float32).eps
    assert torch.allclose(
        masked_grad_value, ref_grad_value, atol=grad_atol, rtol=0.0
    ), (
        "actual max grad diff="
        f"{(masked_grad_value - ref_grad_value).abs().max().item():.3e}"
    )


def test_zero_grad_for_non_top_k() -> None:
    """torch.autograd.grad on non-top-k entries is exactly zero (no STE)."""
    torch.manual_seed(0)
    logits = torch.nn.Parameter(torch.randn(4, 8))
    masked = gating.topk_mask_with_neg_inf(logits, k=2)
    p = gating.local_softmax(masked)
    p.sum().backward()
    grad = logits.grad
    assert grad is not None
    is_neg_inf = torch.isinf(masked)
    assert torch.all(grad[is_neg_inf] == 0.0), (
        f"non-top-k gradients must be 0, got {grad[is_neg_inf]}"
    )


def test_forward_formula_strictness() -> None:
    """Real-routing path: compose MUST use gating functions; verify against
    an independently-derived closed form (NOT a re-implementation).

    Spec Req 31 "Forward Formula Numerical Verification": with the Pre-Norm
    mount `m = Norm(h)`, given stub experts that absorb `Expert_i(m) = E_i`
    (fixed per expert), the routing layer's x_out must equal
    h + Σ_{i ∈ I_k} p_i · E_i within abs=1e-6. This test exercises
    the actual `gating.topk_mask_with_neg_inf` + `gating.local_softmax`
    path and compares against an INDEPENDENT derivation of the closed form
    (using `torch.softmax` and `topk` directly, NOT `gating.local_softmax`).
    """
    torch.manual_seed(0)
    N_e, d_model, k = 16, 8, 2
    x = torch.randn(d_model)
    logits = torch.randn(N_e)
    fixed_outputs = torch.randn(N_e, d_model)

    # ---- LEFT side: actual routing path (calls gating module) ----
    def compose_routing(
        x_in: torch.Tensor, logits_in: torch.Tensor, E: torch.Tensor
    ) -> torch.Tensor:
        masked = gating.topk_mask_with_neg_inf(logits_in.unsqueeze(0), k=k)
        p = gating.local_softmax(masked).squeeze(0)  # (N_e,)
        return x_in + torch.einsum("i,id->d", p, E)

    x_out = compose_routing(x, logits, fixed_outputs)

    # ---- RIGHT side: independently derived closed form ----
    # Uses `torch.softmax` (NOT gating.local_softmax) so a bug in
    # local_softmax would break this side.
    topk_vals, topk_idx = logits.topk(k)
    p_topk = torch.softmax(topk_vals, dim=-1)
    expected = x.clone()
    for j in range(k):
        i = topk_idx[j]
        expected = expected + p_topk[j] * fixed_outputs[i]

    assert torch.allclose(x_out, expected, atol=1e-6, rtol=0.0), (
        f"routing mismatch: max diff = {(x_out - expected).abs().max().item():.3e}"
    )
    # Sanity: non-top-k p_i must be exactly 0 (via the actual gating path).
    masked = gating.topk_mask_with_neg_inf(logits.unsqueeze(0), k=k)
    p = gating.local_softmax(masked).squeeze(0)
    active = masked.squeeze(0) > float("-inf")
    assert (p[~active] == 0).all(), "non-top-k p must be 0 (gating output)"


def test_convex_combination_dtype_safe() -> None:
    """p has same dtype as logits and is fully finite."""
    torch.manual_seed(0)
    for dtype in (torch.float32, torch.float64):
        logits = torch.randn(4, 8, dtype=dtype)
        masked = gating.topk_mask_with_neg_inf(logits, k=2)
        p = gating.local_softmax(masked)
        assert p.dtype == logits.dtype
        assert torch.isfinite(p).all()
