"""Tests for `decompmoe.experts`: SwiGLU expert + ExpertPool.

ST-08 / Req 9 (Standard SwiGLU) + Req 10 (no shared expert).
"""

from __future__ import annotations

import inspect
import re
from pathlib import Path

import pytest
import torch

from decompmoe import experts
from decompmoe.config import MVPConfig

_REPO_ROOT = Path(experts.__file__).resolve().parents[2]
_SRC_ROOT = Path(experts.__file__).resolve().parent

#: A line that carries an import statement. `from X import Y` needs the
#: `import` keyword after the module path, so an ordinary prose line is not
#: mistaken for a statement.
_RE_IMPORT_LINE = re.compile(r"^\s*(?:import\b|from\s+[\w.]+\s+import\b)")

#: The tokens the ban names. They are matched as BARE tokens, not as dotted
#: paths: `from torch.utils import cpp_extension` names the banned module
#: without spelling the dotted form, and a token-level match is what the
#: invariant it enforces is written against.
_BANNED_TOKENS = ("cpp_extension", "triton")


def test_swiglu_formula() -> None:
    torch.manual_seed(0)
    cfg = MVPConfig()
    expert = experts.SwiGLUExpert(cfg)
    x = torch.randn(4, cfg.d_model)
    y = expert(x)
    silu = torch.nn.functional.silu(x @ expert.W_g.T)
    out_ref = (silu * (x @ expert.W_u.T)) @ expert.W_d.T
    assert torch.allclose(y, out_ref, atol=1e-5, rtol=0.0)


def test_expert_param_count() -> None:
    cfg = MVPConfig()
    expert = experts.SwiGLUExpert(cfg)
    n_params = sum(p.numel() for p in expert.parameters())
    expected = 3 * cfg.d_model * cfg.d_ffn
    assert n_params == expected, f"expected {expected}, got {n_params}"


def test_no_c_injection() -> None:
    sig = inspect.signature(experts.SwiGLUExpert.forward)
    param_names = set(sig.parameters.keys())
    assert param_names == {"self", "x"}, (
        f"SwiGLUExpert.forward must take only (self, x); got {param_names}"
    )


def test_expert_pool_no_shared_branch() -> None:
    cfg = MVPConfig()
    pool = experts.ExpertPool(cfg)
    assert hasattr(pool, "experts")
    assert not hasattr(pool, "shared"), (
        "ExpertPool must NOT expose a `shared` attribute (A5-2 invariant)"
    )
    assert not hasattr(pool, "shared_expert")
    assert len(pool.experts) == cfg.N_e


def test_no_custom_kernel_imports_repo_wide() -> None:
    """No module under `src/decompmoe/` may import a custom kernel.

    The invariant is `decompmoe-skeleton` req-15's, and it is scoped to the
    `src/decompmoe/` PACKAGE (`CLAUDE.md` §6 states the ban repo-wide; this
    Requirement states the guard's scope, and the guard covers exactly the
    package). The scan is LINE-scoped and covers import statements only, so a
    docstring that merely MENTIONS the token is not an import:
    `extraction.py`'s module docstring names both tokens in prose, and a
    token-level whole-package grep would report the file that documents the
    ban as the file that breaks it.

    The import-line pattern needs the `import` keyword after the module path,
    so an ordinary prose line ("from the module's docstring ...") is not
    mistaken for a statement. A multi-line import still puts the module name
    on its first line, which is the line this pattern matches.
    """
    offenders = []
    for path in sorted(_SRC_ROOT.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        for line in text.splitlines():
            if not _RE_IMPORT_LINE.match(line):
                continue
            lowered = line.lower()
            if any(token.lower() in lowered for token in _BANNED_TOKENS):
                offenders.append(
                    f"{path.relative_to(_REPO_ROOT)}: {line.strip()}"
                )
    assert not offenders, (
        "no import statement under src/decompmoe/ may name a custom kernel "
        "(torch.utils.cpp_extension / triton):\n" + "\n".join(offenders)
    )


def test_isomorphic_to_llama_ffn() -> None:
    torch.manual_seed(0)
    cfg = MVPConfig()
    expert = experts.SwiGLUExpert(cfg)
    x = torch.randn(2, cfg.d_model)
    y = expert(x)
    ref_lin_g = torch.nn.Linear(cfg.d_model, cfg.d_ffn, bias=False)
    ref_lin_u = torch.nn.Linear(cfg.d_model, cfg.d_ffn, bias=False)
    ref_lin_d = torch.nn.Linear(cfg.d_ffn, cfg.d_model, bias=False)
    with torch.no_grad():
        ref_lin_g.weight.copy_(expert.W_g)
        ref_lin_u.weight.copy_(expert.W_u)
        ref_lin_d.weight.copy_(expert.W_d)
    y_ref = ref_lin_d(torch.nn.functional.silu(ref_lin_g(x)) * ref_lin_u(x))
    assert torch.allclose(y, y_ref, atol=1e-5, rtol=0.0)


def test_swiglu_expert_3d_input_shape_and_gradient_finiteness() -> None:
    """3-D `[B, N, d_model]` input: leading axes are token axes, not feature axes.

    Mathematical principle: `SwiGLUExpert.forward` is a last-axis linear map
    (W_g, W_u in R^{d_ffn x d_model}, W_d in R^{d_model x d_ffn}) composed with
    pointwise SiLU and elementwise product, so it commutes with flattening the
    leading axes:

        Expert(x.reshape(-1, d_model)) == Expert(x).reshape(-1, d_model).

    The float32 comparison uses `pytest.approx(0.0, abs=1e-5)`; the residual is
    GEMM tile/reassociation noise O(eps32 * sqrt(d_ffn) * |y|) ~ 1e-6, not a
    mathematical difference. Because all operations are smooth/finite, the
    backward pass must produce finite gradients for both x and all weights.
    """
    torch.manual_seed(0)
    cfg = MVPConfig()
    expert = experts.SwiGLUExpert(cfg)
    B, N = 2, 3
    x = torch.randn(B, N, cfg.d_model, requires_grad=True)
    y = expert(x)
    assert tuple(y.shape) == (B, N, cfg.d_model), f"actual={tuple(y.shape)}"

    with torch.no_grad():
        y_flat = expert(x.detach().reshape(-1, cfg.d_model))
    err = float((y.detach().reshape(-1, cfg.d_model) - y_flat).abs().max())
    assert err == pytest.approx(0.0, abs=1e-5), (
        f"actual={err!r}; 3-D forward must commute with leading-axis flattening"
    )

    y.sum().backward()
    assert x.grad is not None, "actual=x.grad is None"
    n_bad_x = int((~torch.isfinite(x.grad)).sum())
    assert n_bad_x == 0, f"actual={n_bad_x} non-finite entries in x.grad"
    missing = [n for n, p in expert.named_parameters() if p.grad is None]
    bad = [
        n
        for n, p in expert.named_parameters()
        if p.grad is not None and not bool(torch.isfinite(p.grad).all())
    ]
    assert not missing, f"actual=parameters with grad is None: {missing}"
    assert not bad, f"actual=parameters with non-finite grad: {bad}"


def test_swiglu_expert_empty_shard_shape_and_gradient_finiteness() -> None:
    """`[0, d_model]` shard: exact empty-sum zero derivatives on the module.

    Mathematical principle: with zero tokens the output rows are empty, so
    `y.shape == (0, d_model)` and each parameter gradient is a sum over an
    empty index set, i.e. the EXACT zero matrix (`torch.equal(p.grad,
    zeros_like(p.grad))`, no tolerance).

    Boundary: this calls `SwiGLUExpert.forward` directly and does NOT test
    sparse dispatch. `wayfinder` `#req-8` and `decompmoe-skeleton` req-9
    require a dispatcher to SKIP an empty shard so its parameters keep
    `grad is None` (AdamW decoupled weight decay would otherwise move them);
    no `route()` producer exists in `src/` (`CLAUDE.md` section 7), and that
    dispatch contract is A2-03 (list A), out of this bucket.
    """
    torch.manual_seed(0)
    cfg = MVPConfig()
    expert = experts.SwiGLUExpert(cfg)
    x = torch.empty(0, cfg.d_model, requires_grad=True)
    y = expert(x)
    assert tuple(y.shape) == (0, cfg.d_model), f"actual={tuple(y.shape)}"
    assert y.numel() == 0, f"actual={y.numel()}"

    y.sum().backward()
    assert x.grad is not None, "actual=x.grad is None"
    assert tuple(x.grad.shape) == (0, cfg.d_model), f"actual={tuple(x.grad.shape)}"
    for name, p in expert.named_parameters():
        if p.grad is None:
            continue
        assert torch.equal(p.grad, torch.zeros_like(p.grad)), (
            f"actual={name}.grad is not the exact empty-sum zero matrix; "
            f"max_abs={float(p.grad.abs().max())!r}"
        )


# ---------------------------------------------------------------------------
# Task 3.5 / 3.14 — ExpertPool is an nn.Module with ModuleList (spec:
# skeleton "Standard SwiGLU Expert With No Shared Branch")
# ---------------------------------------------------------------------------


def test_expert_pool_is_nn_module() -> None:
    """ExpertPool(MVPConfig()) is nn.Module with experts: nn.ModuleList."""
    pool = experts.ExpertPool(MVPConfig())
    assert isinstance(pool, torch.nn.Module)
    assert isinstance(pool.experts, torch.nn.ModuleList)


def test_expert_pool_param_count() -> None:
    """sum(p.numel()) == N_e · 3 · d_model · d_ffn == 100_663_296 exact."""
    cfg = MVPConfig()
    pool = experts.ExpertPool(cfg)
    total = sum(p.numel() for p in pool.parameters())
    expected = cfg.N_e * 3 * cfg.d_model * cfg.d_ffn
    assert total == expected, f"actual={total}"
    assert total == 100_663_296, f"actual={total}"


def test_expert_pool_source_contains_modulelist() -> None:
    """禁止性约束：`inspect.getsource(ExpertPool)` mentions nn.Module + nn.ModuleList."""
    src = inspect.getsource(experts.ExpertPool)
    assert "nn.Module" in src
    assert "nn.ModuleList" in src
