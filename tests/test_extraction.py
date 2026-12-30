"""Tests for `decompmoe.extraction`: C-extraction 4-step pipeline (D-path).

ST-04 / Req 5 (full pipeline) + Req 6 (no STE, fully differentiable).
"""

from __future__ import annotations

import ast
import inspect
import textwrap
from pathlib import Path

import pytest
import torch

from decompmoe import extraction
from decompmoe.config import MVPConfig
from decompmoe.sphere import spherical_l2_normalize

# ---------------------------------------------------------------------------
# Implementation-side operator census (governance req-gov-1 Scenario
# "Closed-form per-head extraction MACs use bare ==" clause (3)).
#
# Clause (3) forbids deriving the MAC count from a helper that re-states the
# closed form (a tautology). It explicitly accepts `torch.profiler`, custom
# hooks, or `inspect.getsource` / AST analysis. We use AST: the profiler route
# is backend-dependent (CUDA kernel fusion can change observed MACs by 2x),
# which would defeat the zero-tolerance intent of the integer closed form.
#
# WHAT THIS CENSUS DOES AND DOES NOT DO — read before trusting it.
#
# It counts the OPERATORS `extract_C` executes, read from the real source. It
# does NOT compute the MAC magnitude: every magnitude factor in the spec's
# closed form (H_kv, d_k, d_c) is supplied by the caller, so a MAC number
# derived here would multiply a constant the test itself chose and would
# therefore agree with the spec no matter what the implementation did. The
# magnitude is the closed form's job — it is pinned as the spec literal
# `33_168` in `test_complexity_budget`.
#
# The census earns its place by being *sensitive*: dropping the cross-head
# mean, removing a projection, removing a normalization, or adding a fourth
# operator all change the counts and turn the assertions red. It is a guard on
# the implementation's SHAPE, not on its arithmetic.
#
# Known limitation: the walk is lexical over `extract_C`'s own body. Hoisting
# the projections into a module-level helper is a semantics-preserving refactor
# that this census will (correctly, but unhelpfully) report as "no projections".
# It is a structural guard, not a refactor-tolerant one.
# ---------------------------------------------------------------------------

_PROJECTION_OPS = frozenset({"einsum", "matmul", "bmm"})
_REDUCTION_OPS = frozenset({"mean"})
_RESHAPE_OPS = frozenset({"view", "reshape"})
_L2_OP = "spherical_l2_normalize"


def _call_name(node: ast.AST) -> str:
    """Dotted tail of a call target, e.g. `torch.einsum` -> `einsum`."""
    if not isinstance(node, ast.Call):
        return ""
    func = node.func
    if isinstance(func, ast.Attribute):
        return func.attr
    if isinstance(func, ast.Name):
        return func.id
    return ""


def _operands(node: ast.BinOp) -> list[ast.AST]:
    out: list[ast.AST] = []
    stack: list[ast.AST] = [node.left, node.right]
    while stack:
        cur = stack.pop()
        if isinstance(cur, ast.BinOp):
            stack.extend((cur.left, cur.right))
        else:
            out.append(cur)
    return out


def _is_parameter_reshape(node: ast.AST) -> bool:
    """True for a `.view(...)` / `.reshape(...)` of a parameter (not data)."""
    return _call_name(node) in _RESHAPE_OPS


def _census_extract_C() -> dict[str, int]:
    """Count the operators `extract_C` executes, read from its own source.

    Returns operator counts only — no MAC magnitude. See the module-level note
    for why the magnitude is deliberately not computed here.
    """
    source = textwrap.dedent(inspect.getsource(extraction.extract_C))
    tree = ast.parse(source)
    fn = next(
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.FunctionDef) and n.name == "extract_C"
    )

    census = {"projection": 0, "bias_add": 0, "l2_normalize": 0, "reduction": 0}

    for node in ast.walk(fn):
        # Operators anywhere in the body, including a tail `return`, so a
        # rewritten function cannot silently drop one.
        name = _call_name(node)
        if name in _PROJECTION_OPS:
            census["projection"] += 1
        elif name in _REDUCTION_OPS:
            census["reduction"] += 1
        elif name == _L2_OP:
            census["l2_normalize"] += 1

        # A bias addition is a `+` that has a parameter reshape on either side.
        if (
            isinstance(node, ast.BinOp)
            and isinstance(node.op, ast.Add)
            and any(_is_parameter_reshape(o) for o in _operands(node))
        ):
            census["bias_add"] += 1

    return census



def _fake_proj(
    B: int, H_kv: int, d_k: int, d_c: int
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """Make deterministic small projection parameters (per-head)."""
    torch.manual_seed(0)
    W_K = torch.randn(H_kv, d_k, d_c) * 0.1
    W_V = torch.randn(H_kv, d_k, d_c) * 0.1
    b = torch.randn(H_kv, d_c) * 0.1
    return W_K, W_V, b


# ---------------------------------------------------------------------------
# Step 1+2+3+4: output shape + on unit sphere (Req 5)
# ---------------------------------------------------------------------------


def test_pipeline_shape() -> None:
    """extract_C(K, V, W_K, W_V, b) returns [B, N, d_c] on the unit sphere."""
    torch.manual_seed(0)
    B, H_kv, N, d_k, d_c = 2, 8, 16, 128, 16
    K = torch.randn(B, H_kv, N, d_k)
    V = torch.randn(B, H_kv, N, d_k)
    W_K, W_V, b = _fake_proj(B, H_kv, d_k, d_c)
    C = extraction.extract_C(K, V, W_K, W_V, b, H_kv=H_kv, d_c=d_c)
    assert C.shape == (B, N, d_c), f"expected (B, N, d_c), got {C.shape}"
    norms_sq = C.pow(2).sum(dim=-1)
    assert torch.allclose(norms_sq, torch.ones_like(norms_sq), atol=1e-5, rtol=0.0), (
        "C must lie on the unit sphere (norm=1)"
    )


def test_aggregate_across_heads_awareness() -> None:
    """Cross-head mean uses 1/H_kv factor (GQA-aware)."""
    torch.manual_seed(0)
    B, H_kv, N, d_k, d_c = 1, 8, 4, 32, 16
    K = torch.randn(B, H_kv, N, d_k)
    V = torch.randn(B, H_kv, N, d_k)
    W_K, W_V, b = _fake_proj(B, H_kv, d_k, d_c)
    C = extraction.extract_C(K, V, W_K, W_V, b, H_kv=H_kv, d_c=d_c)

    # Manually replicate the pipeline
    z = (
        torch.einsum("bhnd,hde->bhne", K, W_K)
        + torch.einsum("bhnd,hde->bhne", V, W_V)
        + b.view(1, H_kv, 1, d_c)  # broadcast
    )
    z_per_head_unit = spherical_l2_normalize(z, eps=1e-6)
    z_bar = z_per_head_unit.mean(dim=1)  # 1/H_kv factor
    C_manual = spherical_l2_normalize(z_bar, eps=1e-6)
    # Loose tolerance: float32 accumulators across 4 ops.
    assert torch.allclose(C, C_manual, atol=1e-4, rtol=0.0), "Pipeline mismatch"


# ---------------------------------------------------------------------------
# Complexity budget (Req 5: O(H_kv · d_c · d_k) per token)
# ---------------------------------------------------------------------------


def test_complexity_budget() -> None:
    """Spec closed-form MACs verified + extract_C invariant (shape + sphere).

    Spec: skeleton "C Extraction Four-Step Pipeline", Scenario "Per-token
    MAC closed form" (pinned convention: 1 MAC = 1 multiply + 1 accumulate;
    FLOPs = 2·MACs). At MVP (H_kv=8, d_k=128, d_c=16):
    8·4112 + 8·16 + 8·16 + 16 = 33_168 per-token MACs exactly.
    Scaling: O(H_kv · d_k · d_c).

    What this test does:
      1. Closed-form MAC value at MVP: 33_168 exact (integer closed form),
         pinned as a spec literal so a change to the spec's decomposition turns
         this red.
      2. IMPLEMENTATION-SIDE operator census: `extract_C`'s own source is parsed
         with `ast` and the operators it executes are counted, so the 33_168
         claim is backed by the implementation rather than by a test-local
         helper that re-states the closed form (the tautology governance
         req-gov-1 clause (3) forbids). The census is deliberately NOT a MAC
         measurement — see the module-level note for why computing a magnitude
         here would be self-certifying.
      3. d_c-scaling: m2 == 2·m1 (every term in the closed form is linear
         in d_c, so doubling d_c doubles the total).
      4. d_k-scaling: m4 - m3 == 4·2·(64−32)·8 (the d_k step contribution).
      5. The `0.3%` routing-overhead allowance, whose denominator is the
         active-core slice, NOT `FLOPs_Routing` — see below.
      6. ACTUAL extract_C invocation: verifies the impl returns shape
         (B, N, d_c) and unit-sphere output (step-4 normalization).

    Why AST and not `torch.profiler`: the profiler route is backend-dependent
    (CUDA kernel fusion can change observed MACs by 2x), which would defeat the
    zero-tolerance intent of an integer closed form. req-gov-1 clause (3) lists
    `inspect.getsource` / AST analysis as an acceptable mechanism.

    THE CROSS-HEAD MEAN TERM (iv) — closed by change
    `2026-10-02-audit-a2-errata-and-spec-math-fixes`. An earlier revision of
    this test carried a "KNOWN SPEC GAP" note: the spec's closed form enumerated
    only (i) projection, (ii) per-head L2, (iii) final L2, and omitted the
    cross-head mean `z_unit.mean(dim=1)`, which is real arithmetic — reducing
    H_kv values per channel costs (H_kv−1) accumulates plus 1 scale by 1/H_kv per
    channel, i.e. `H_kv·d_c` MACs on this convention. That test therefore pinned
    the understated literal 33_040 and refused to invent a term the spec did not
    state, registering the shortfall as a hand-off. The spec now states term
    (iv), so the literal is 33_168 and the note is resolved. The census below
    already required `reduction == 1`, so the implementation never lacked the
    term — only the spec's arithmetic understated it.
    """
    cfg = MVPConfig()
    cfg_hkv, cfg_dk, cfg_dc = cfg.H_kv, cfg.d_k, cfg.d_c

    def macs(h_kv: int, d_k: int, d_c: int) -> int:
        # (i) projection + bias, (ii) per-head L2, (iii) cross-head mean,
        # (iv) final L2. Term (iii) is the one the old spec omitted.
        return (
            h_kv * (2 * d_k * d_c + d_c)
            + h_kv * d_c
            + h_kv * d_c
            + d_c
        )

    # (1) Implementation-side operator census — the tautology-free half.
    # Each mutation below turns exactly one of these red:
    #   drop the cross-head mean      -> reduction 1 -> 0
    #   drop a projection             -> projection 2 -> 1
    #   drop a normalization          -> l2_normalize 2 -> 1
    #   add a third projection        -> projection 2 -> 3
    #   drop the bias add             -> bias_add 1 -> 0
    census = _census_extract_C()
    assert census == {
        "projection": 2,
        "bias_add": 1,
        "l2_normalize": 2,
        "reduction": 1,
    }, f"actual={census} — extract_C's operator set no longer matches the " f"4-step pipeline the 33_168 closed form accounts for"

    # (2) Closed-form MAC value at MVP: 33_168 exact.
    expected = macs(cfg_hkv, cfg_dk, cfg_dc)
    assert expected == 33_168, f"actual={expected}"

    # (3) The `0.3%` routing-overhead allowance is denominated in the
    # active-core slice, NOT in `FLOPs_Routing`. Both ratios are pinned so a
    # future edit cannot quietly swap the denominator: the routing-relative
    # figure is 0.436% (which is NOT the allowance) while the allowance-
    # relevant figure is 0.1977% (which is).
    #
    # Every dimension is read from `cfg` rather than written as a literal, so
    # a drift in `MVPConfig` turns this red instead of silently leaving the
    # ratio pinned to a stale constant. NOTE: the spec fixes a closed form for
    # the active-core slice (`8·d_model² + k·6·d_model·d_ffn^Expert`) but NOT
    # for `FLOPs_Routing`, whose decomposition below is TEST-LOCAL — the spec
    # only requires it to be reported as a standalone line item.
    flops_routing = 4 * cfg_dc * cfg_hkv * cfg_dk + 2 * cfg.N_e * cfg_dc
    assert flops_routing == 66_048, f"actual={flops_routing}"
    assert 33_168 * 2 - flops_routing == 288, (
        f"actual={33_168 * 2 - flops_routing}"
    )
    # spec closed form, wayfinder req-19 "Active-Core FLOPs canonical formula"
    active_core = 8 * cfg.d_model**2 + cfg.k * 6 * cfg.d_model * cfg.d_ffn
    assert active_core == 33_554_432, f"actual={active_core}"
    assert (33_168 * 2 - flops_routing) / flops_routing == pytest.approx(
        0.004360, abs=1e-6
    ), (
        f"actual={(33_168 * 2 - flops_routing) / flops_routing}"
    )
    assert 33_168 * 2 / active_core == pytest.approx(0.001977, abs=1e-6), (
        f"actual={33_168 * 2 / active_core}; this is the figure the 0.3% "
        f"allowance is measured against, and it must stay under 0.003"
    )
    assert 33_168 * 2 / active_core < 0.003, (
        f"actual={33_168 * 2 / active_core}; the 0.3% routing-overhead "
        f"allowance would be breached"
    )

    # ACTUAL extraction call — must not degenerate if impl adds extra ops.
    torch.manual_seed(0)
    B, N = 1, 1
    K = torch.randn(B, cfg_hkv, N, cfg_dk)
    V = torch.randn(B, cfg_hkv, N, cfg_dk)
    W_K = torch.randn(cfg_hkv, cfg_dk, cfg_dc) * 0.1
    W_V = torch.randn(cfg_hkv, cfg_dk, cfg_dc) * 0.1
    b = torch.randn(cfg_hkv, cfg_dc) * 0.01
    C = extraction.extract_C(K, V, W_K, W_V, b, H_kv=cfg_hkv, d_c=cfg_dc)
    # Shape invariant (this is what the call MUST produce).
    assert C.shape == (B, N, cfg_dc)
    # Spherical invariant (step 4 normalization).
    assert torch.allclose(C.norm(dim=-1), torch.ones(B, N), atol=1e-5, rtol=0.0)

    # Scaling: doubling d_c doubles every term (each contains d_c linearly).
    m1 = macs(4, 64, 8)
    m2 = macs(4, 64, 16)
    assert m2 == 2 * m1

    # Linear-in-d_k: the DOMINANT term (H_kv·2·d_k·d_c) doubles, but the
    # `+ d_c` constant term does not scale with d_k. So m4 > 2·m3 only in
    # the limit d_k → ∞; for finite d_k the constant term biases the
    # ratio. We verify: (m4 - m3) == H_kv·2·d_k_step·d_c (the d_k
    # contribution alone).
    m3 = macs(4, 32, 8)
    m4 = macs(4, 64, 8)
    # Doubling d_k from 32 → 64 changes ONLY the (2·d_k·d_c) term:
    # delta = 4·2·(64−32)·8 = 2048
    d_k_step_contrib = 4 * 2 * (64 - 32) * 8
    assert (m4 - m3) == d_k_step_contrib, (
        f"d_k scaling: m4-m3={m4 - m3}, expected d_k step={d_k_step_contrib}"
    )


def test_full_differentiability() -> None:
    """All inputs to extract_C receive finite gradients (D-path).

    Closed-form guard (CLAUDE.md §6 last bullet): the original assertions
    only checked `p.grad is not None` + `torch.isfinite(p.grad).all()`.
    That admits a silent zero-gradient regression (a refactor that detaches
    one of the inputs before reaching `extract_C` would produce a `None`
    gradient — caught by `is not None` — but a more subtle bug that zeroes
    the gradient via e.g. accidentally detaching inside the function would
    produce a finite-but-zero `grad` tensor that slipped through both
    checks). The `grad.norm() > 1e-12` guard catches the silent-zero case
    explicitly.
    """
    torch.manual_seed(0)
    B, H_kv, N, d_k, d_c = 1, 4, 2, 8, 4
    K = torch.randn(B, H_kv, N, d_k, dtype=torch.double) * 0.1
    V = torch.randn(B, H_kv, N, d_k, dtype=torch.double) * 0.1
    W_K = torch.randn(H_kv, d_k, d_c, dtype=torch.double) * 0.1
    W_V = torch.randn(H_kv, d_k, d_c, dtype=torch.double) * 0.1
    b = torch.randn(H_kv, d_c, dtype=torch.double) * 0.1
    K.requires_grad_(True)
    V.requires_grad_(True)
    W_K.requires_grad_(True)
    W_V.requires_grad_(True)
    b.requires_grad_(True)
    C = extraction.extract_C(K, V, W_K, W_V, b, H_kv=H_kv, d_c=d_c, eps=1e-6)
    loss = C.sum()
    loss.backward()
    for name, p in [("K", K), ("V", V), ("W_K", W_K), ("W_V", W_V), ("b", b)]:
        assert p.grad is not None, f"{name} got no gradient"
        assert torch.isfinite(p.grad).all(), f"{name} gradient has NaN/Inf"
        # Silent zero-grad guard: any grad with norm ≤ 1e-12 is suspicious
        # (the test setup uses scale ~0.1 inputs so a non-zero gradient is
        # expected; a flat-zero grad means something detached inside the
        # pipeline).
        assert p.grad.norm().item() > 1e-12, (
            f"{name} gradient is silent zero (‖grad‖₂ = "
            f"{p.grad.norm().item():.3e} ≤ 1e-12); check for accidental "
            f".detach() or STE inside extract_C"
        )


def test_extract_C_gradcheck() -> None:
    """`torch.autograd.gradcheck` on `extract_C` — skeleton Scenario "Fully differentiable".

    Spec: decompmoe-skeleton — "**WHEN** `torch.autograd.gradcheck` is run on
    `extract_C` with random `K`, `V` and the projection parameters **THEN** the
    gradient check passes with ATOL `1e-5` and no NaN".

    `test_full_differentiability` above asserts gradients are present, finite
    and non-zero. Those are necessary but not sufficient: an implementation that
    detaches ONE path inside the pipeline still satisfies all three while
    returning a wrong Jacobian. Measured directly — inserting `.detach()` into
    the denominator of `spherical_l2_normalize` leaves every forward value
    bit-identical and every one of those three assertions green.

    `gradcheck` compares the analytic gradient against central finite
    differences, so it is the only assertion in the tree that detects a
    partially-detached pipeline.
    """
    torch.manual_seed(0)
    B, H_kv, N, d_k, d_c = 1, 2, 2, 4, 2
    K = (torch.randn(B, H_kv, N, d_k, dtype=torch.double) * 0.1).requires_grad_(True)
    V = (torch.randn(B, H_kv, N, d_k, dtype=torch.double) * 0.1).requires_grad_(True)
    W_K = (torch.randn(H_kv, d_k, d_c, dtype=torch.double) * 0.1).requires_grad_(True)
    W_V = (torch.randn(H_kv, d_k, d_c, dtype=torch.double) * 0.1).requires_grad_(True)
    b = (torch.randn(H_kv, d_c, dtype=torch.double) * 0.1).requires_grad_(True)

    def fn(K_: torch.Tensor, V_: torch.Tensor, W_K_: torch.Tensor, W_V_: torch.Tensor, b_: torch.Tensor) -> torch.Tensor:
        return extraction.extract_C(K_, V_, W_K_, W_V_, b_, H_kv=H_kv, d_c=d_c, eps=1e-6)

    assert torch.autograd.gradcheck(fn, (K, V, W_K, W_V, b), atol=1e-5), (
        "gradcheck on extract_C must pass at ATOL 1e-5 with no NaN "
        "(skeleton Scenario 'Fully differentiable')"
    )


def test_no_surrogate_in_codebase() -> None:
    """The whole `src/decompmoe/` package MUST NOT use Straight-Through Estimators.

    Spec: skeleton req-15 — "NO occurrence of StraightThroughEstimator or
    straight_through in src/decompmoe/". The scope is the whole package; the
    previous version only read `extraction.py` (AC-39), leaving the other 13
    modules unscanned.
    """
    package_dir = Path(extraction.__file__).parent
    sources = sorted(package_dir.rglob("*.py"))
    assert sources, f"no .py sources found in {package_dir}"
    for src_path in sources:
        text = src_path.read_text(encoding="utf-8")
        assert "StraightThroughEstimator" not in text, (
            f"{src_path.name} must not import or mention StraightThroughEstimator (Req 6: D-path)"
        )
        assert "straight_through" not in text.lower(), (
            f"{src_path.name} must not use straight-through estimators"
        )

    # Scope: the rule "no .detach() between z and C" applies ONLY to the
    # 4-step pipeline body, not to the centroid lifecycle (Phase 0 is allowed
    # to detach centroids by spec). We extract extract_C's source via inspect
    # and assert zero .detach() calls in it.
    import inspect as _inspect

    extract_c_src = _inspect.getsource(extraction.extract_C)
    assert ".detach(" not in extract_c_src, (
        "extract_C must have zero .detach() calls between z and C (Req 6: D-path)"
    )


# ---------------------------------------------------------------------------
# Signature sanity
# ---------------------------------------------------------------------------


def test_extract_C_signature() -> None:
    """extract_C signature must accept K, V, proj_W_K, proj_W_V, proj_b, H_kv, d_c, eps.

    The three projection parameters are named to match the signature
    `decompmoe-skeleton` req-7 declares verbatim. They used to be spelled
    `W_K` / `W_V` / `b`, which made a keyword call written to the spec
    raise `TypeError` -- the spec's declared signature was not executable.

    Also pins `eps` default value = 1e-6 per `decompmoe-skeleton Req 7 C Extraction Four-Step Pipeline (#req-7)` (extraction
    four-step pipeline precondition: `‖z‖₂ ≥ ε` for safe division). The
    tolerance `abs=1e-12` matches the spec closed-form precision per
    governance/spec.md req-gov-1 §2.
    """
    sig = inspect.signature(extraction.extract_C)
    names = set(sig.parameters.keys())
    assert {"K", "V", "proj_W_K", "proj_W_V", "proj_b"}.issubset(names), (
        f"extract_C projection params MUST match the req-7 declared signature "
        f"proj_W_K/proj_W_V/proj_b; got {sorted(names)!r}"
    )
    # The pre-rename spelling MUST be gone: a caller who adapts the old
    # names should get a TypeError, not a silent rebind.
    assert not ({"W_K", "W_V", "b"} & names), (
        f"stale pre-rename parameter names still present in {sorted(names)!r}"
    )
    assert "eps" in names
    assert "H_kv" in names
    assert "d_c" in names
    assert sig.parameters["eps"].default == pytest.approx(1e-6, abs=1e-12), (
        f"actual={sig.parameters["eps"].default!r}; " + (f"extract_C(eps=...) default MUST be 1e-6 per `decompmoe-skeleton Req 7 C Extraction Four-Step Pipeline (#req-7)`; "
        f"got {sig.parameters['eps'].default!r}")
    )


# ---------------------------------------------------------------------------
# CentroidDriver invariant tests (skeleton spec Req "Centroid Driver Semantic
# Invariants" — Issue ⑧ from fix-spec-doc-oversights hand-off contract).
# Each test name MUST match the spec Scenario name exactly so
# `grep test_empty_cell_preserves_centroid openspec/specs/decompmoe-skeleton/spec.md`
# anchors spec ↔ test contract.
# ---------------------------------------------------------------------------


def test_empty_cell_preserves_centroid() -> None:
    """Empty-cell invariant: `n_i = 0 ⇒ c_i^(t+1) == c_i^(t)` element-wise.

    Spec: skeleton "Centroid Driver Semantic Invariants" Scenario
    `test_empty_cell_preserves_centroid` (L341-343). The driver MUST NOT
    use `.clamp_min(epsilon)` as a denominator in the empty-cell branch;
    when `n_i = 0`, `m_i` must default to the previous centroid `c_i^(t-1)`
    so `c_i^(t+1) == c_i^(t)` element-wise within FP tolerance. The
    `.clamp_min(ε)` denominator ban is observed separately by
    `test_centroid_driver_masked_mean_sub_1e_6_band` and
    `test_centroid_driver_denominator_rejects_clamp_min`.
    """
    torch.manual_seed(0)
    from decompmoe.extraction import CentroidDriver, Phase

    N_e, d_c, T = 4, 3, 8
    centroids = torch.nn.functional.normalize(torch.randn(N_e, d_c), dim=-1)
    X = torch.randn(T, d_c)
    # Mask shape: (T, N_e) — token-to-expert soft assignment.
    # Force expert 0 to have ZERO assignment across all tokens (n_0 = 0).
    mask = torch.softmax(torch.randn(T, N_e), dim=-1)
    mask[:, 0] = 0.0

    out = CentroidDriver(Phase.EMA_090).step(centroids, X, mask=mask)

    # Expert 0 must be byte-exact preserved (machine-epsilon identity).
    # Two guards, not one: the `torch.equal` below asserts the identity
    # (Delta == 0); the assertion after it reconciles req-17's 1e-12 constant
    # directly, so editing that constant in the spec cannot leave every test
    # green (CLAUDE.md §6: a spec numeric claim MUST be directly reconciled).
    assert torch.equal(out[0], centroids[0]), (
        f"actual: expert 0 (n_0=0) must equal input bit-exactly; "
        f"max |out[0]-centroids[0]| = "
        f"{(out[0] - centroids[0]).abs().max().item():.3e}"
    )
    empty_delta = float((out[0] - centroids[0]).norm())
    assert empty_delta < 1e-12, (
        f"actual: expert 0 (n_0=0) moved ‖Δ‖₂={empty_delta!r}, exceeding the "
        f"1e-12 machine-epsilon identity of req-17"
    )
    # Experts with n_i > 0 may legitimately update via EMA — no constraint.
    # Verify only that they remain unit-norm (Issue ⑥ derivative check).
    norms = out.norm(dim=-1)
    assert torch.allclose(norms, torch.ones_like(norms), atol=1e-6, rtol=0.0)


def test_empty_cell_mean_selection_is_structural() -> None:
    """req-18: when `n_i = 0` the masked mean `m_i` MUST be `c_i^(t-1)`.

    The empty-cell passthrough in `CentroidDriver.step` makes that selection
    dead with respect to the OUTPUT — the passthrough returns `centroids`
    directly, so removing the `mean = torch.where(n_i > 0, mean_n, centroids)`
    line leaves every output assertion green (measured: mutating it to
    `mean = mean_n` passes the whole suite). The requirement is still normative
    — it is a spec-declared property of `m_i`, not of the returned tensor — so it
    is pinned structurally here, by the same AST-over-source technique
    `test_complexity_budget` already uses in this file.

    Without this guard, `req-18`'s clause is structurally unmeasurable: the
    defect it prevents (a `0/clamp_min(eps)` denominator producing a
    direction-randomized empty cell) would return silently.
    """
    import inspect
    import textwrap

    from decompmoe.extraction import CentroidDriver

    src = textwrap.dedent(inspect.getsource(CentroidDriver.step))
    tree = ast.parse(src)
    found = False
    for node in ast.walk(tree):
        # the empty-cell mean selection: where(n_i > 0, mean_n, centroids)
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "where"
        ):
            rendered = ast.unparse(node)
            if "n_i" in rendered and "mean_n" in rendered and "centroids" in rendered:
                found = True
                break
    assert found, (
        "actual: CentroidDriver.step no longer selects m_i = c_i^(t-1) for empty "
        "cells (req-18); the masked-mean clause became unmeasurable"
    )


def test_centroid_driver_phase4_docstring_cites_skeleton_req18() -> None:
    """Phase-4 SGD closed form must cite skeleton Req 18, not Req 7."""
    step_src = textwrap.dedent(inspect.getsource(extraction.CentroidDriver.step))
    flat = " ".join(step_src.split())
    assert "Req 7 C Extraction Four-Step Pipeline" not in flat, (
        "step docstring still cites Req 7 for the Phase-4 SGD closed form"
    )
    assert "#req-7" not in flat, (
        "step docstring still carries the #req-7 anchor for Phase-4 SGD"
    )
    expected = (
        "decompmoe-skeleton Req 18 Centroid Four-Phase Lifecycle Driver — "
        "Phase-4 SGD Step Extension (#req-18)"
    )
    assert flat.count(expected) == 2, (
        f"actual={flat.count(expected)}; expected 2 req-18 citations in step"
    )
    extract_src = textwrap.dedent(inspect.getsource(extraction.extract_C))
    assert "decompmoe-skeleton req-7" in extract_src, (
        "extract_C's correct req-7 signature citation must be preserved"
    )

    spec_path = (
        Path(__file__).resolve().parent.parent
        / "openspec"
        / "specs"
        / "decompmoe-skeleton"
        / "spec.md"
    )
    spec_text = spec_path.read_text(encoding="utf-8")
    anchor = '<a id="req-18"></a>'
    start = spec_text.index(anchor)
    next_anchor = spec_text.find('<a id="req-', start + len(anchor))
    block = spec_text[start : next_anchor if next_anchor != -1 else len(spec_text)]
    assert (
        "### Requirement: Centroid Four-Phase Lifecycle Driver — "
        "Phase-4 SGD Step Extension" in block
    ), "req-18 heading in live skeleton spec does not match the cited title"
    assert "candidate_i = c_i − eta · grad_i" in block, (
        "req-18 body must contain the Phase-4 SGD closed form"
    )


def test_centroid_driver_denominator_rejects_clamp_min() -> None:
    """req-18: the CentroidDriver denominator MUST NOT use clipped floors.

    The spec explicitly forbids a clamped-epsilon denominator inside the
    `(0, 1)` soft-mass band (`decompmoe-skeleton` Scenario `Sub-unit soft
    mass uses n_i as the denominator`): `n_i` itself must be the denominator
    wherever `n_i > 0`. This is a source-structure guard because a
    `clamp_min(1e-6)` mutation is invisible to the `n_i >= 1` fixtures, and
    the semantic ban covers all clamped-floor spellings (`clamp`, `clamp_min`,
    `maximum`, `minimum`), not just one method name. AST parsing ignores
    comments, so the explanatory prose in `CentroidDriver.step` does not
    trigger it.
    """
    from decompmoe.extraction import CentroidDriver

    src = textwrap.dedent(inspect.getsource(CentroidDriver.step))
    tree = ast.parse(src)
    forbidden = {"clamp", "clamp_min", "clamp_max", "maximum", "minimum"}
    clamp_calls = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if isinstance(node.func, ast.Attribute) and node.func.attr in forbidden:
            clamp_calls.append(ast.unparse(node))
        elif isinstance(node.func, ast.Name) and node.func.id in forbidden:
            clamp_calls.append(ast.unparse(node))
    assert clamp_calls == [], (
        f"actual={clamp_calls}; CentroidDriver.step's denominator MUST NOT use "
        "a clamped floor (spec forbids it; it under-scales m_i for 0 < n_i < 1)"
    )


def test_centroid_driver_empty_cell_denominator_gradient_is_finite() -> None:
    """Implementation-pinned guard: empty-cell denominator stays finite in backward.

    `decompmoe-skeleton req-18` requires the forward empty-cell fallback and
    forbids clamp_min(ε); bare `denom = n_i` masks the forward 0/0 with
    `torch.where` but leaves the division backward NaN when n_i = 0.
    """
    torch.manual_seed(0)
    from decompmoe.extraction import CentroidDriver, Phase

    N_e, d_c, T = 2, 3, 2
    centroids = torch.nn.functional.normalize(torch.randn(N_e, d_c), dim=-1)
    X = torch.randn(T, d_c, requires_grad=True)
    mask = torch.zeros(T, N_e)
    mask[:, 0] = 1.0
    empty = [i for i in range(N_e) if float(mask[:, i].sum()) == 0.0]
    assert empty == [1], f"actual={empty}; fixture requires one empty expert"

    out = CentroidDriver(Phase.EMA_090).step(centroids, X, mask=mask)
    assert torch.isfinite(out).all(), f"actual={out!r}; forward must be finite"
    assert torch.equal(out[1], centroids[1]), (
        f"actual={out[1]!r}; empty cell must preserve previous centroid"
    )
    (grad_X,) = torch.autograd.grad(out.sum(), (X,), allow_unused=False)
    assert torch.isfinite(grad_X).all(), (
        f"actual={grad_X!r}; empty-cell denominator must keep backward finite "
        "(bare denom=n_i gives 0/0 NaN)"
    )


def test_spherical_norm_is_strictly_one() -> None:
    """After every CentroidDriver.step in Phases 1-4, `max_i |‖c_i‖₂ − 1.0| < 3e-7`.

    Spec: skeleton req-16 Invariant 2 and req-17 Scenario
    `test_spherical_norm_is_strictly_one`. The bound is stated in **float32** at
    the **frozen MVP width `d_c = 16`** (CLAUDE.md §5), where the float32 unit
    roundoff is `eps32 = 1.1920928955078125e-07` -- so a bare
    `normalize(normalize(x))` round-trip already carries `1.00 x eps32`. The
    prior `10⁻⁷` sat *below* that, making it unsatisfiable by the identity
    itself; this test used to pass only because its single fixture happened to
    land underneath the bound.

    So this test **scans** instead of sampling once: passing is evidence that the
    frame admits the deviation, not that one draw got lucky. Measured worst case
    over the scan is `1.7881393432617188e-07` (1.5 x eps32) -- a stable limit,
    since 400 and 3000 draws return the same value.

    The `3e-7` bound is an empirical envelope at `d_c = 16` and MUST NOT be
    generalised to other widths; skeleton req-19 derives the dimension-dependent
    bound and records the identical warning.
    """
    torch.manual_seed(0)
    from decompmoe.extraction import CentroidDriver, Phase

    eps32 = 1.1920928955078125e-07
    bound = 3e-7
    N_e, d_c, T = 16, 16, 32
    phases = (Phase.EMA_090, Phase.EMA_095, Phase.EMA_099, Phase.PROJECTED_SGD)
    assert (N_e, d_c) == (16, 16), f"actual=({N_e}, {d_c}); frozen MVP per CLAUDE.md §5"

    worst = 0.0
    worst_at: tuple[int, str] | None = None
    for draw in range(300):
        centroids = torch.nn.functional.normalize(
            torch.randn(N_e, d_c, dtype=torch.float32), dim=-1
        )
        X = torch.randn(T, d_c, dtype=torch.float32)
        mask = torch.softmax(torch.randn(T, N_e, dtype=torch.float32), dim=-1)
        for phase in phases:
            out = CentroidDriver(phase).step(centroids, X, mask=mask)
            dev = (out.norm(dim=-1) - 1.0).abs().max().item()
            if dev > worst:
                worst = dev
                worst_at = (draw, phase.name)

    assert worst < bound, (
        f"actual={worst!r} at draw/phase {worst_at}; float32 at d_c = 16 admits "
        f"up to {bound} (worst measured 1.7881393432617188e-07 = 1.5 x eps32). "
        f"The prior 10^-7 sits below the round-trip error of the identity itself "
        f"({eps32!r}) and was therefore unsatisfiable."
    )
    # Frame is load-bearing: the identity's own round-trip error is eps32, so a
    # scan that never reached it would mean the frame is not being probed. Stated
    # against `eps32` rather than a round `1e-7` because the claim is about this
    # frame's own roundoff scale, not about a chosen decimal.
    assert worst > eps32, (
        f"actual={worst!r}; the scan never reached the float32 unit roundoff "
        f"({eps32!r}) that defines this frame, so it is not probing the frame "
        f"the bound is scoped to"
    )


def test_near_zero_candidate_fallback() -> None:
    """Near-zero candidate fallback: `‖u_i‖₂ < 1e-9 ⇒ c_i^(t+1) == c_i^(t)`.

    Spec: skeleton req-16 "Centroid Driver Semantic Invariants" Scenario
    `test_near_zero_candidate_fallback`, Invariant #3 (`decompmoe-skeleton` req-16).
    When the unnormalized EMA candidate `u_i = α·c + (1−α)·mean` has
    `‖u_i‖₂ < 1e-9` (degenerate isotropic collapse), the driver MUST fall back
    to the previous centroid `c_i^(t)` to prevent NaN and preserve spherical
    boundedness.

    **Construction (float64) — why this test runs in float64, measured.** To reach
    the `1e-9` branch the two EMA terms must cancel: `mean = -9·c` gives
    `candidate = 0.9·c + 0.1·(-9·c)`. The cancellation's residual is
    seed-dependent (see the measured table below), and in float32 that residual
    frequently sits ABOVE the `1e-9` threshold, so the branch fires only for a
    small fraction of seeds — measured 608/5000 = 12.16% at d_c=3 (570 of those
    exactly 0.0). In float64 the residual is always ~1e-16, ~7 orders of
    magnitude below `1e-9`, so the branch is robustly exercised for every seed.
    Recompute: fp64 eps = 2.220446e-16; the `0.9·c + 0.1·(-9·c)` blend leaves
    ~1e-16 (a few ulp). Honest warning for future implementers: in float32 this
    EMA near-zero branch fires only ~12% of the time, so it is close to dead
    code at runtime; the one real reachable degenerate path is the empty cell
    (n_i = 0, handled by `test_empty_cell_preserves_centroid`). Spec basis:
    decompmoe-skeleton req-16 Invariant #3.
    """
    torch.manual_seed(0)
    from decompmoe.extraction import CentroidDriver, Phase

    N_e, d_c, T = 4, 3, 8
    dtype = torch.double  # see docstring: fp32 cannot reach the 1e-9 branch
    alpha = 0.90

    centroids = torch.nn.functional.normalize(torch.randn(N_e, d_c, dtype=dtype), dim=-1)
    X = torch.randn(T, d_c, dtype=dtype)
    mask = torch.zeros(T, N_e, dtype=dtype)
    mask[0:2, 0] = 1.0
    mask[2:4, 1] = 1.0
    mask[4:6, 2] = 1.0
    mask[6:8, 3] = 1.0

    # Expert 0 is the FALLBACK row: its assigned features are `−9·c_0`, so
    # `mean_0 = −9·c_0` and `candidate_0 = 0.9·c_0 + 0.1·(−9·c_0) ≈ 0`.
    X[0:2] = -9.0 * centroids[0]

    # Expert 3 is the THRESHOLD-PINNING row: its candidate norm is driven to
    # ~1e-8, i.e. just ABOVE the spec threshold 1e-9 but far below 1e-3. Under
    # the correct threshold 1e-9 the row does NOT take the fallback and must
    # follow the EMA closed form; under a mutated threshold (1e-9 -> 1e-3) it
    # WOULD take the fallback and return the previous centroid. Because
    # `normalize(1e-8·u) = u` and `u` is chosen non-parallel to `c_3`, the two
    # outcomes are distinguishable — so this row makes the spec constant `1e-9`
    # itself (not just "the branch can fire") falsifiable under mutation.
    v3 = torch.randn(d_c, dtype=dtype)
    u3 = v3 - (v3 @ centroids[3]) * centroids[3]  # Gram-Schmidt: u3 ⟂ c_3
    u3 = u3 / u3.norm()
    X[6:8] = -9.0 * centroids[3] + 1e-7 * u3      # candidate_3 ≈ 1e-8·u_3

    out = CentroidDriver(Phase.EMA_090).step(centroids, X, mask=mask)

    # No NaN in output (the degenerate near-zero candidate must not leak a NaN).
    assert torch.isfinite(out).all(), "CentroidDriver output must be finite"

    # Fallback row (expert 0): the guard returns the previous centroid BIT-EXACTLY.
    # The invariant is an equality, not an approximation, so `torch.equal` is the
    # matching comparator (not `allclose` with any tolerance).
    assert torch.equal(out[0], centroids[0]), (
        f"actual: fallback row must equal prev centroid bit-exactly; "
        f"got max |out[0]-centroids[0]| = "
        f"{(out[0] - centroids[0]).abs().max().item():.3e}"
    )

    # Healthy / non-fallback rows (experts 1..3): closed form
    # `normalize(α·c + (1−α)·mean)` with an fp64-ulp-derived absolute tolerance
    # and an EXPLICIT relative term (rtol=0.0), so no unstated default relative
    # tolerance participates. The 1e-12 absolute tolerance is ~5e3x the fp64
    # rounding floor of the blend+normalize (~2e-16 measured) and far below any
    # semantic deviation. Expert 3 additionally pins the 1e-9 threshold from
    # above (see its construction above).
    atol_healthy = 1e-12
    for i in range(1, N_e):
        n_i = mask[:, i].sum()
        mean_i = (mask[:, i].unsqueeze(-1) * X).sum(dim=0) / n_i
        expected_i = torch.nn.functional.normalize(
            alpha * centroids[i] + (1.0 - alpha) * mean_i, dim=-1
        )
        assert torch.allclose(out[i], expected_i, atol=atol_healthy, rtol=0.0), (
            f"actual: healthy expert {i} max |out-normalize(alpha*c+(1-alpha)*mean)| = "
            f"{(out[i] - expected_i).abs().max().item():.3e}"
        )

    # All rows remain on the unit sphere (Invariant 2). Fallback rows are the
    # previous (unit) centroid; healthy rows are `normalize(...)`.
    norms = out.norm(dim=-1)
    assert torch.allclose(norms, torch.ones_like(norms), atol=atol_healthy, rtol=0.0), (
        f"actual: all rows unit-norm; max |‖c‖-1| = "
        f"{(norms - 1).abs().max().item():.3e}"
    )


def test_near_zero_candidate_fallback_ema_pins_threshold_from_below() -> None:
    """decompmoe-skeleton req-16 Invariant #3: fallback threshold is 1e-9.

    Two experts straddle the threshold: candidate 0 ~0.9e-9 must fall back
    bit-exactly to c_0; candidate 1 ~1.1e-9 must normalize. This pins both
    sides within ±10% of the spec constant.
    """
    torch.manual_seed(0)
    from decompmoe.extraction import CentroidDriver, Phase

    N_e, d_c, T = 2, 4, 4
    dtype = torch.double
    alpha = 0.90
    centroids = torch.nn.functional.normalize(
        torch.randn(N_e, d_c, dtype=dtype), dim=-1
    )
    mask = torch.zeros(T, N_e, dtype=dtype)
    mask[0:2, 0] = 1.0
    mask[2:4, 1] = 1.0

    def perp(v: torch.Tensor) -> torch.Tensor:
        w = torch.randn(d_c, dtype=dtype)
        w = w - (w @ v) * v
        return w / w.norm()

    u0, u1 = perp(centroids[0]), perp(centroids[1])
    X = torch.randn(T, d_c, dtype=dtype)
    X[0:2] = -9.0 * centroids[0] + 9e-9 * u0
    X[2:4] = -9.0 * centroids[1] + 1.1e-8 * u1
    mean0 = (mask[:, 0].unsqueeze(-1) * X).sum(dim=0) / mask[:, 0].sum()
    mean1 = (mask[:, 1].unsqueeze(-1) * X).sum(dim=0) / mask[:, 1].sum()
    cand0 = alpha * centroids[0] + (1.0 - alpha) * mean0
    cand1 = alpha * centroids[1] + (1.0 - alpha) * mean1
    norm0, norm1 = float(cand0.norm()), float(cand1.norm())
    assert 5e-10 < norm0 < 1e-9, (
        f"actual={norm0!r}; fallback row must lie just below 1e-9"
    )
    assert 1e-9 < norm1 < 2e-9, (
        f"actual={norm1!r}; normalize row must lie just above 1e-9"
    )
    assert not torch.equal(
        torch.nn.functional.normalize(cand1, dim=-1), centroids[1]
    ), (
        f"actual={cand1!r}; fixture must distinguish normalize from fallback"
    )

    out = CentroidDriver(Phase.EMA_090).step(centroids, X, mask=mask)
    assert torch.isfinite(out).all(), f"actual={out!r}; output must be finite"
    assert torch.equal(out[0], centroids[0]), (
        f"actual={(out[0] - centroids[0]).abs().max().item()!r}; "
        "candidate norm < 1e-9 must preserve the previous centroid bit-exactly"
    )
    expected1 = torch.nn.functional.normalize(cand1, dim=-1)
    assert torch.allclose(out[1], expected1, atol=1e-12, rtol=0.0), (
        f"actual_max_delta={(out[1] - expected1).abs().max().item()!r}; "
        "candidate norm > 1e-9 must follow normalize(candidate)"
    )


def test_near_zero_candidate_fallback_phase4() -> None:
    """Phase 4 applies the same near-zero fallback as the EMA branch.

    Spec: skeleton "Centroid Driver Semantic Invariants" invariant #4 —
    Phase 4 step must apply `torch.where(‖c‖ < 1e-9, prev_c, normalize(c))`.
    Feed centroids with ‖c‖₂ < 1e-9: output preserves prev + no NaN.
    """
    torch.manual_seed(0)
    from decompmoe.extraction import CentroidDriver, Phase

    N_e, d_c = 4, 8
    centroids = torch.nn.functional.normalize(torch.randn(N_e, d_c), dim=-1)
    centroids[2] = 0.0  # degenerate: ‖c₂‖ < 1e-9
    X = torch.randn(16, d_c)

    mask = torch.zeros(X.shape[0], centroids.shape[0])
    out = CentroidDriver(Phase.PROJECTED_SGD).step(centroids, X, mask)
    assert torch.isfinite(out).all(), "Phase 4 output must be finite (no NaN)"
    # Degenerate row preserved as-is (prev centroid), NOT divided by ~0.
    # Source: flip-baseline.md records delta_max = 0.0 at this site, so the
    # invariant is a bit-exact identity rather than a tolerance.
    assert torch.equal(out[2], centroids[2]), (
        f"actual={float((out[2] - centroids[2]).abs().max())}"
    )
    # Healthy rows retracted onto the unit sphere.
    norms = out.norm(dim=-1)
    healthy = torch.cat([norms[:2], norms[3:]])
    assert (healthy - 1.0).abs().max().item() < 1e-5


def test_near_zero_candidate_fallback_phase4_pins_threshold_from_below() -> None:
    """decompmoe-skeleton req-18 Invariant #4: Phase-4 candidate threshold 1e-9.

    Expert 0 candidate norm ~0.9e-9 must fall back to c_0; expert 1 candidate
    norm ~1.1e-9 (> 1e-9) must normalize. Together they pin the threshold
    within ±10% of the spec constant on both sides.
    """
    torch.manual_seed(0)
    from decompmoe.extraction import CentroidDriver, Phase

    N_e, d_c = 4, 8
    dtype = torch.double
    centroids = torch.nn.functional.normalize(
        torch.randn(N_e, d_c, dtype=dtype), dim=-1
    )
    c0, c1 = centroids[0], centroids[1]

    def perp(v: torch.Tensor) -> torch.Tensor:
        w = torch.randn(d_c, dtype=dtype)
        w = w - (w @ v) * v
        return w / w.norm()

    u0, u1 = perp(c0), perp(c1)
    eta = 0.5
    grad = torch.zeros(N_e, d_c, dtype=dtype)
    grad[0] = 2.0 * c0 - 1.8e-9 * u0
    grad[1] = 2.0 * c1 - 2.2e-9 * u1
    cand0 = c0 - eta * grad[0]
    cand1 = c1 - eta * grad[1]
    assert 5e-10 < float(cand0.norm()) < 1e-9, (
        f"actual={float(cand0.norm())!r}; row 0 must lie just below 1e-9"
    )
    assert 1e-9 < float(cand1.norm()) < 2e-9, (
        f"actual={float(cand1.norm())!r}; row 1 must lie just above 1e-9"
    )

    mask = torch.full((1, N_e), 1.0 / N_e, dtype=dtype)
    out = CentroidDriver(Phase.PROJECTED_SGD).step(
        centroids, torch.zeros(1, d_c, dtype=dtype), mask, grad=grad, eta=eta
    )
    assert torch.equal(out[0], c0), (
        f"actual={(out[0] - c0).abs().max().item()!r}; row 0 candidate norm "
        "< 1e-9 must fall back bit-exactly"
    )
    expected1 = torch.nn.functional.normalize(cand1, dim=-1)
    assert torch.allclose(out[1], expected1, atol=1e-12, rtol=0.0), (
        f"actual_max_delta={(out[1] - expected1).abs().max().item()!r}; "
        "row 1 candidate norm > 1e-9 must follow normalize(candidate)"
    )


# ---------------------------------------------------------------------------
# Phase-4 closed-form SGD step (skeleton spec Req "Centroid Four-Phase
# Lifecycle Driver" + Scenario "Phase-4 SGD-1-step closed form" + "Phase-4
# SGD with near-zero candidate falls back to c_i^(t)").
# ---------------------------------------------------------------------------


def test_phase_4_sgd_1_step_closed_form() -> None:
    """Phase-4 SGD-1-step closed form: `c_i^(t+1) = (c_i − η·grad_i)/‖·‖₂`.

    Spec: skeleton "Centroid Four-Phase Lifecycle Driver" Phase 4 + Scenario
    `Phase-4 SGD-1-step closed form`. Given unit-norm centroids, a known
    gradient (scaled so `‖grad_i‖₂ = 0.05`), and `eta = 1e-2`, the returned
    centroids MUST equal `(centroids − eta · grad) / ‖·‖₂` within
    `abs=1e-7`. Also verifies the spherical re-projection invariant
    `‖c_i^(t+1)‖₂ == 1.0` within `abs=1e-7`.
    """
    torch.manual_seed(0)
    from decompmoe.extraction import CentroidDriver, Phase

    N_e, d_c = 4, 8
    centroids = torch.nn.functional.normalize(torch.randn(N_e, d_c), dim=-1)
    raw = torch.full((N_e, d_c), 1.0 / (d_c ** 0.5))
    grad = raw / torch.linalg.norm(raw, dim=-1, keepdim=True) * 0.05
    # Precondition guard: spec WHEN clause requires ‖grad_i‖₂ = 0.05 for all i.
    assert torch.allclose(
        torch.linalg.norm(grad, dim=-1),
        torch.full((N_e,), 0.05),
        atol=1e-7, rtol=0.0,
    ), "test setup precondition violated: ‖grad_i‖₂ must equal 0.05"
    eta = 1e-2
    out = CentroidDriver(Phase.PROJECTED_SGD).step(
        centroids, torch.zeros(1, d_c), torch.zeros(1, N_e), grad=grad, eta=eta
    )
    expected = torch.nn.functional.normalize(centroids - eta * grad, dim=-1)
    assert torch.allclose(out, expected, atol=1e-7, rtol=0.0), (
        f"Phase-4 SGD step must equal (c_i − η·g_i)/‖·‖₂; "
        f"got {out}, expected {expected}"
    )
    norms = out.norm(dim=-1)
    assert torch.allclose(norms, torch.ones_like(norms), atol=1e-7, rtol=0.0)


def test_phase_4_sgd_near_zero_candidate_fallback() -> None:
    """Phase-4 SGD with near-zero candidate falls back to `c_i^(t)`.

    Spec: skeleton "Centroid Four-Phase Lifecycle Driver" + Scenario
    `Phase-4 SGD with near-zero candidate falls back to c_i^(t)`.
    The fixture is structural, not a floating-point coincidence: `eta = 0.5`
    and `grad[0] = 2.0 · centroids[0]` are powers of two, so
    `eta · grad[0] = c_0` bit-exactly and `centroid_0 − eta · grad_0 =
    0.0` for every seed (measured 200/200 seeds; the old `eta = 1e-2`
    construction triggered in only 59/200 seeds).
    """
    torch.manual_seed(0)
    from decompmoe.extraction import CentroidDriver, Phase

    N_e, d_c = 4, 8
    centroids = torch.nn.functional.normalize(torch.randn(N_e, d_c), dim=-1)
    eta = 0.5
    grad = torch.zeros(N_e, d_c)
    grad[0] = 2.0 * centroids[0]
    candidate0 = centroids[0] - eta * grad[0]
    assert torch.equal(candidate0, torch.zeros_like(candidate0)), (
        f"actual={float(candidate0.abs().max())!r} (max|Δ|); construction must "
        "be bit-exact zero"
    )
    out = CentroidDriver(Phase.PROJECTED_SGD).step(
        centroids, torch.zeros(1, d_c), torch.zeros(1, N_e), grad=grad, eta=eta
    )
    assert torch.equal(out[0], centroids[0]), (
        f"actual={(out[0] - centroids[0]).abs().max().item()!r} (max|Δ|); "
        "Invariant #4 fallback: c_0^(t+1) == c_0^(t) when candidate norm < 1e-9"
    )
    # Healthy rows (grad=0) MUST pass through normalize unchanged:
    # candidate = centroids[i] − 0 = centroids[i], then
    # normalize(c_0) = c_0 (already unit-norm), so out[i.. == centroids[i].
    assert torch.allclose(out[1:], centroids[1:], atol=1e-7, rtol=0.0), (
        "Healthy rows in mixed-batch fallback must equal input centroids"
    )
    # Spherical re-projection invariant holds for all rows (healthy + fallback).
    norms = out.norm(dim=-1)
    assert torch.allclose(norms, torch.ones_like(norms), atol=1e-7, rtol=0.0)
    assert torch.isfinite(out).all(), "no NaN in centroid tensor"


def test_phase_4_grad_none_preserves_legacy_l2_retraction() -> None:
    """Phase-4 with `grad=None` preserves the legacy L2-retraction semantics.

    Spec: skeleton "Centroid Four-Phase Lifecycle Driver" + Scenario
    `Phase-4 with grad=None preserves the legacy L2-retraction semantics`.
    When `grad is None`, `c_i^(t+1) == centroids[i] / ‖centroids[i]‖₂`
    element-wise (legacy pre-SGD-step contract for callers that do not
    provide a gradient).
    """
    torch.manual_seed(0)
    from decompmoe.extraction import CentroidDriver, Phase

    N_e, d_c = 4, 8
    # Use NON-unit centroids so that L2 retraction is a non-trivial operation;
    # unit-norm centroids would make `normalize()` a no-op and the test
    # would pass even if `grad=None` semantics were silently broken.
    centroids = torch.randn(N_e, d_c) * 5.0  # ‖c_i‖₂ varies per row
    # Default grad=None, eta=1e-2 — legacy L2 retraction contract.
    mask = torch.zeros(1, centroids.shape[0])
    out = CentroidDriver(Phase.PROJECTED_SGD).step(
        centroids, torch.zeros(1, d_c), mask
    )
    expected = torch.nn.functional.normalize(centroids, dim=-1)
    assert torch.allclose(out, expected, atol=1e-7, rtol=0.0), (
        f"Phase-4 with grad=None must equal centroids/‖centroids‖₂; "
        f"got {out}, expected {expected}"
    )
    # Spherical re-projection invariant: ‖c_i^(t+1)‖₂ == 1.
    norms = out.norm(dim=-1)
    assert torch.allclose(norms, torch.ones_like(norms), atol=1e-7, rtol=0.0)


def test_territory_seeding_raises_not_implemented_with_spec_citation() -> None:
    """territory_seeding is a deferred Phase 0 contract (spec req-2 + req-6 + req-10).

    MVP scope (CLAUDE.md §7) places training execution out-of-scope, so the
    function unconditionally raises NotImplementedError with a verbatim
    pointer to the spec clauses. This test guards the contract.

    Spherical K-Means mathematical precondition per spec req-10: input points
    must lie on the unit sphere `S^{d_c-1}`. Test feeds L2-normalized points
    to honor the precondition (the function does not validate in MVP).
    """
    torch.manual_seed(0)
    C_batch = torch.randn(64, 16)  # 64 random 16-d points
    # Spherical precondition: L2-normalize to S^{d_c-1}.
    C_batch = C_batch / C_batch.norm(dim=-1, keepdim=True)
    N_e = 16
    d_c = 16

    # Verbatim 4-token contract. Capture actual message per governance req-gov-1
    # + CLAUDE.md §6 第 7 条 ("失败信息必带 f"actual={...}" 内嵌值").
    with pytest.raises(NotImplementedError) as exc_info:
        extraction.territory_seeding(C_batch, N_e, d_c=d_c)
    msg = str(exc_info.value)
    for token in ("Phase 0", "deferred to the training-time caller", "req-2", "req-6"):
        assert token in msg, (
            f"territory_seeding must cite {token!r} in NotImplementedError; "
            f"actual={msg!r}"
        )

    # Signature contract: parameter names + kinds + keyword-only d_c enforced.
    sig = inspect.signature(extraction.territory_seeding)
    assert list(sig.parameters) == ["C_batch", "N_e", "d_c"]
    assert sig.parameters["C_batch"].kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
    assert sig.parameters["N_e"].kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
    assert sig.parameters["d_c"].kind is inspect.Parameter.KEYWORD_ONLY

    # Type annotation contract (per spec req-10 verbatim signature).
    # `from __future__ import annotations` is in effect, so inspect.signature
    # returns annotation strings, not the type objects themselves.
    assert sig.parameters["C_batch"].annotation == "Tensor"
    assert sig.parameters["N_e"].annotation == "int"
    assert sig.parameters["d_c"].annotation == "int"
    assert sig.return_annotation == "Tensor"

    # __all__ export contract (satisfies req-2 identifier-map MUST-be-in-codebase).
    assert "territory_seeding" in extraction.__all__

    # Import-side-effect contract (spec Scenario 2 second AND clause): named
    # import resolves without ImportError and yields the same function object.
    from decompmoe.extraction import territory_seeding as imported_fn
    assert imported_fn is extraction.territory_seeding
    assert callable(imported_fn)

    # Spherical K-Means precondition guard: input points lie on S^{d_c-1}.
    norms = C_batch.norm(dim=-1)
    assert torch.allclose(norms, torch.ones_like(norms), atol=1e-6, rtol=0.0), (
        f"test premise broken: C_batch must be L2-normalized; "
        f"actual norms min={norms.min().item()!r}, max={norms.max().item()!r}"
    )
