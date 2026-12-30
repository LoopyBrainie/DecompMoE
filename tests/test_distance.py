"""Tests for `decompmoe.distance`: squared-chord + logit composition.

ST-06 / Req 7 — distance d(C, c_i) = 1 − Cᵀc_i ∈ [0, 2]; logit = β·(Cᵀc − 1).
"""
from __future__ import annotations

import inspect
import re
from pathlib import Path

import pytest
import torch

from decompmoe import distance


def test_distance_range() -> None:
    """d(C, c_i) ∈ [0, 2] for C, c_i on the unit sphere (1000-sample property test)."""
    torch.manual_seed(0)
    d_c = 16
    N = 1000
    C = torch.randn(N, d_c)
    c = torch.randn(d_c)
    C_unit = torch.nn.functional.normalize(C, dim=-1)
    c_unit = torch.nn.functional.normalize(c, dim=-1)
    d = distance.squared_chord(C_unit, c_unit)
    assert d.min().item() >= -1e-5, f"actual={d.min().item()} < 0"
    assert d.max().item() <= 2.0 + 1e-5, f"actual={d.max().item()} > 2"


def test_distance_zero_at_align() -> None:
    """d(c_i, c_i) == 0."""
    torch.manual_seed(0)
    c = torch.nn.functional.normalize(torch.randn(16), dim=-1)
    d = distance.squared_chord(c, c)
    assert d.item() == pytest.approx(0.0, abs=1e-5), f"actual={d.item()}"


def test_distance_two_at_antipode() -> None:
    """d(c, −c) == 2 (d_c = 2)."""
    c = torch.tensor([1.0, 0.0])
    c_neg = torch.tensor([-1.0, 0.0])
    d = distance.squared_chord(c, c_neg)
    assert d.item() == pytest.approx(2.0, abs=1e-5), f"actual={d.item()}"


def test_logit_zero_at_aligned() -> None:
    """logit(c_i, c_i, β) == 0."""
    torch.manual_seed(0)
    c = torch.nn.functional.normalize(torch.randn(16), dim=-1)
    out = distance.logit(c, c, beta=4.0)
    assert out.item() == pytest.approx(0.0, abs=1e-5), f"actual={out.item()}"


def test_logit_no_w_i() -> None:
    """logit signature MUST NOT contain a parameter named w_i (A4-2 invariant).

    The signature-level check is the canonical hard invariant. Docstrings may
    reference `w_i` for design context (A4-2 rationale); the executable body
    uses AST-based extraction to verify no `w_i` symbol participates.
    """
    import ast as _ast
    sig = inspect.signature(distance.logit)
    param_names = set(sig.parameters.keys())
    assert "w_i" not in param_names, (
        f"distance.logit must not have a 'w_i' parameter (got {param_names})"
    )
    # AST parse: collect all Name references in the function body; assert no `w_i`.
    src = inspect.getsource(distance.logit)
    tree = _ast.parse(src)
    fn = tree.body[0]
    for node in _ast.walk(fn):
        if isinstance(node, _ast.Name) and node.id == "w_i":
            raise AssertionError(
                "distance.logit body uses 'w_i' as a name (A4-2 / CLAUDE.md §6)"
            )


def test_logit_docstring_w_i_exclusion_contract() -> None:
    """`logit`'s docstring must state the A4-2 exclusion without a phantom pointer.

    `wayfinder` `#req-7`: no learnable per-expert scalar weight `w_i`
    participates in `logit = β·(Cᵀc_i − 1)` in any formulation — including
    "reserved" form — and the mixing weight for top-k routing IS the softmax
    probability `p_i`. This module is itself the `#req-7` implementation, so
    "decided elsewhere (Req 7)" names a location that does not exist; the
    rationale is the A4-2 decision / `CLAUDE.md` §6 invariant, stated here.
    """
    doc = " ".join((inspect.getdoc(distance.logit) or "").split())
    assert doc, "actual=logit has no docstring"
    assert "w_i" in doc, "actual=docstring no longer records the w_i exclusion"
    assert "decided elsewhere" not in doc, (
        f"actual=docstring points at a phantom cross-module location: {doc!r}"
    )
    assert not re.search(r"w_i[^.]*\breserved\b", doc), (
        f"actual=docstring uses the 'w_i is reserved' form req-7 forbids: {doc!r}"
    )
    assert "p_i" in doc and "softmax" in doc, (
        f"actual=docstring does not bind p_i to the softmax mixing weight: {doc!r}"
    )
    assert "A4-2" in doc, "actual=docstring no longer cites the A4-2 decision"
    assert "CLAUDE.md" in doc, "actual=docstring no longer cites CLAUDE.md §6"


def test_logit_grad_norm_equals_beta_on_the_sphere() -> None:
    """‖∂logit/∂C‖₂ == β for unit C and unit c — the bound is attained, not slack.

    Closed form: `logit = β·(Cᵀc − 1)` is linear in `C`, so `∂logit/∂C = βc`
    exactly and `‖∂logit/∂C‖₂ = β·‖c‖₂ = β`. `C` enters the chain directly, so
    the differentiation MUST be taken on the sphere point itself — feeding
    `C / ‖C‖` into `logit` would differentiate the *composition* with the
    projection (whose Jacobian is `β·(I − ûûᵀ)·c`, norm ≤ β but typically
    ~β/3), which is a different quantity from the one the spec bounds.

    The declared worst case (`β = β_max`, orthogonal unit `C` and `c`) is
    pinned separately with the orthogonal construction in
    `tests/test_beta.py::test_grad_C_bound`; this test covers the *general*
    unit-sphere case that the Scenario only samples at one point. Tolerance is
    the spec Scenario's own `abs=1e-4` (float32 autograd round-off on the
    32-magnitude product measures ~3.8e-6).
    """
    from decompmoe.beta import MAX_GRAD_PER_C

    torch.manual_seed(0)
    d_c = 16
    for _ in range(5):
        C = torch.nn.Parameter(
            torch.nn.functional.normalize(torch.randn(d_c), dim=-1)
        )
        c = torch.nn.functional.normalize(torch.randn(d_c), dim=-1)
        out = distance.logit(C, c, beta=MAX_GRAD_PER_C)
        grad_norm = torch.autograd.grad(out, C, create_graph=False)[0].norm().item()
        assert grad_norm == pytest.approx(MAX_GRAD_PER_C, abs=1e-4), (
            f"actual={grad_norm}, expected β=MAX_GRAD_PER_C={MAX_GRAD_PER_C} "
            f"for unit C and unit c"
        )


def test_logit_batched_signatures_2d_centroids_closed_form() -> None:
    """logit supports (B, N, d_c) × (N_e, d_c) → (B, N, N_e) bilinear contraction."""
    torch.manual_seed(0)
    d_c, B, N, N_e, beta = 16, 2, 3, 4, 4.0
    C = torch.nn.functional.normalize(torch.randn(B, N, d_c), dim=-1)
    c_i = torch.nn.functional.normalize(torch.randn(N_e, d_c), dim=-1)
    out = distance.logit(C, c_i, beta)
    assert out.shape == (B, N, N_e), f"actual shape={tuple(out.shape)}; expected {(B, N, N_e)}"
    expected = beta * (torch.einsum("bnd,ed->bne", C, c_i) - 1.0)
    assert out.flatten().tolist() == pytest.approx(expected.flatten().tolist(), abs=1e-6)


def test_logit_batched_signatures_matches_pairwise_scalar_calls() -> None:
    """Batched logit must equal the scalar β(C_tᵀc_i − 1) definition pairwise."""
    torch.manual_seed(0)
    d_c, B, N, N_e, beta = 8, 2, 2, 3, 3.0
    C = torch.nn.functional.normalize(torch.randn(B, N, d_c), dim=-1)
    c_i = torch.nn.functional.normalize(torch.randn(N_e, d_c), dim=-1)
    out = distance.logit(C, c_i, beta)
    assert out.shape == (B, N, N_e), f"actual shape={tuple(out.shape)}; expected {(B, N, N_e)}"
    for b in range(B):
        for n in range(N):
            for e in range(N_e):
                scalar = distance.logit(C[b, n], c_i[e], beta)
                assert out[b, n, e].item() == pytest.approx(scalar.item(), abs=1e-6), (
                    f"actual={out[b, n, e].item()!r}; scalar={scalar.item()!r} at {(b, n, e)}"
                )
