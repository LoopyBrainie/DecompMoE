"""Tests for `decompmoe.metrics`: 8 metrics + REALTIME/OFFLINE classification.

ST-12 / Req 19, 20.
"""

from __future__ import annotations

import ast
import inspect
import math
import pathlib

import pytest
import torch

from decompmoe import config
from decompmoe import loss as loss_mod
from decompmoe import metrics


def test_sep_formula_matches_loss() -> None:
    """metrics.L_sep(c) ≡ loss.compute_L_sep(c) under the same input."""
    torch.manual_seed(0)
    c = torch.nn.functional.normalize(torch.randn(16, 16), dim=-1)
    L_metrics = metrics.L_sep(c)
    L_loss = loss_mod.compute_L_sep(c)
    assert abs(L_metrics.item() - L_loss.item()) < 1e-6


def test_R_H_partition_of_unity_input() -> None:
    """R_H(p) lies in [0, 1] for any probability vector p."""
    torch.manual_seed(0)
    for N_e in (4, 16, 64):
        p = torch.softmax(torch.randn(N_e), dim=-1)
        r = metrics.R_H(p)
        assert 0.0 <= r.item() <= 1.0, f"R_H out of [0,1]: {r.item()}"


def test_R_H_one_hot_closed_form_is_exact_zero() -> None:
    """One-hot probability gives entropy 0 exactly under 0·log 0 = 0."""
    p = torch.zeros(16)
    p[0] = 1.0
    got = metrics.R_H(p)
    assert float(got) == 0.0, f"actual={float(got)!r}; expected exact 0.0"
    p64 = torch.zeros(16, dtype=torch.float64)
    p64[0] = 1.0
    assert float(metrics.R_H(p64)) == 0.0, (
        f"actual={float(metrics.R_H(p64))!r}; expected exact 0.0 for float64"
    )


def test_R_H_zero_mass_and_tiny_positive_are_distinguishable() -> None:
    """True zero mass is skipped; tiny positive mass contributes real entropy."""
    eps = 1e-20
    p = torch.full((16,), eps, dtype=torch.float64)
    p[0] = 1.0 - 15 * eps
    expected = -(
        sum(
            float(value) * math.log(float(value))
            for value in p
            if float(value) > 0.0
        )
        / math.log(16)
    )
    got = float(metrics.R_H(p))
    # float64 roundoff bound: 8·eps64·|expected| ≈ 4.4e-33; the old clamp_min
    # floor returned ~1.49e-10, far outside this bound.
    abs_tol = 8 * torch.finfo(torch.float64).eps * abs(expected)
    assert got == pytest.approx(expected, abs=abs_tol), (
        f"actual={got!r}; expected={expected!r}"
    )
    assert got > 0.0, f"actual={got!r}; tiny positive mass must contribute"
    one_hot = torch.zeros(16, dtype=torch.float64)
    one_hot[0] = 1.0
    assert float(metrics.R_H(one_hot)) < got, (
        f"one-hot={float(metrics.R_H(one_hot))!r} must be below {got!r}"
    )


def test_R_H_docstring_states_zero_term_convention() -> None:
    """R_H docstring must state the 0·log 0 = 0 convention and no floor."""
    doc = " ".join((metrics.R_H.__doc__ or "").split())
    assert "0·log 0 = 0" in doc, (
        f"actual={doc!r}; docstring must state the zero-term convention"
    )
    assert "clamp_min" not in doc, (
        "docstring must not advertise a clamp_min floor after the exact-zero repair"
    )


def test_S_load_closed_form_mvp() -> None:
    """S_load(f) = N_e · max_i f_i (wayfinder Req 20 closed form).

    Spec: S_load is `N_e · max_i f_i`, ranging from 1 at perfect
    uniformity to N_e at full collapse. The previous implementation
    used `‖f − 1/N‖₂` which violated the spec closed form.
    """
    N_e = 16
    # Uniform → S_load = 16 · (1/16) = 1.0
    f_uniform = torch.full((N_e,), 1.0 / N_e)
    assert abs(metrics.S_load(f_uniform).item() - 1.0) < 1e-6, (
        f"S_load(uniform) = {metrics.S_load(f_uniform).item()}, expected 1.0"
    )
    # Collapse (half on expert 0, half on expert 1) → S_load = 16 · 0.5 = 8.0
    f_collapsed = torch.zeros(N_e)
    f_collapsed[0] = 0.5
    f_collapsed[1] = 0.5
    assert abs(metrics.S_load(f_collapsed).item() - 8.0) < 1e-6, (
        f"S_load(half-collapse) = {metrics.S_load(f_collapsed).item()}, expected 8.0"
    )
    # Full collapse → S_load = 16 · 1 = 16.0
    f_full = torch.zeros(N_e)
    f_full[0] = 1.0
    assert abs(metrics.S_load(f_full).item() - 16.0) < 1e-6


def test_four_realtime_four_offline_classification() -> None:
    """REALTIME ∪ OFFLINE == 8 metric names; REALTIME has 4, OFFLINE has 4."""
    assert len(metrics.REALTIME) == 4, f"actual={len(metrics.REALTIME)!r}"
    assert len(metrics.OFFLINE) == 4, f"actual={len(metrics.OFFLINE)!r}"
    assert {"L_sep", "R_H", "S_load", "UR"} == metrics.REALTIME
    assert frozenset({"SP", "D_chord", "MCI", "CG"}) == metrics.OFFLINE
    assert {
        "L_sep",
        "R_H",
        "S_load",
        "UR",
        "SP",
        "D_chord",
        "MCI",
        "CG",
    } == metrics.REALTIME | metrics.OFFLINE


def test_active_flops_parity_per_arch() -> None:
    """flops_per_token(MOE) == flops_per_token(DENSE)."""
    from decompmoe.config import MVPConfig

    cfg = MVPConfig()
    moe = metrics.flops_per_token(cfg, arch="MOE")
    dense = metrics.flops_per_token(cfg, arch="DENSE")
    assert moe == dense


# ---------------------------------------------------------------------------
# Task 3.4 — offline closed forms (wayfinder ADDED Requirements)
# ---------------------------------------------------------------------------


def test_offline_uses_d_chord_name() -> None:
    """OFFLINE frozenset uses `D_chord` (renamed from D_c)."""
    assert frozenset({"SP", "D_chord", "MCI", "CG"}) == metrics.OFFLINE


def test_metrics_module_docstring_offline_names_match_exported_offline_set() -> None:
    """Module docstring's Offline line names == exported `OFFLINE` set.

    The spec requires the exported OFFLINE names to use `D_chord` (not the
    implementation alias `D_c`); a stale alias in the module docstring is the
    same drift as a stale constant. The docstring is a restatement of
    `metrics.OFFLINE`, so its Offline line must enumerate exactly that set.
    """
    doc = metrics.__doc__ or ""
    offline_line = next(
        (line for line in doc.splitlines() if line.strip().startswith("Offline:")),
        None,
    )
    assert offline_line is not None, (
        f"actual={doc!r}; expected an 'Offline:' line in the module docstring"
    )
    raw_names = offline_line.split("Offline:", 1)[1]
    doc_names = frozenset(
        part.strip().rstrip(".")
        for part in raw_names.split(",")
        if part.strip().rstrip(".")
    )
    assert doc_names == metrics.OFFLINE, (
        f"actual={sorted(doc_names)!r}; expected={sorted(metrics.OFFLINE)!r}"
    )


def test_mci_uniform_token_distribution() -> None:
    """Uniform token distribution (each e_j repeated k times) → MCI == 1.0.

    Spec: wayfinder ADDED "MCI closed-form on uniform token distribution",
    abs=1e-12. Input is token signatures, uncentered second moment.
    """
    d_c, k = 16, 2
    T = torch.stack([torch.eye(d_c)[j] for j in range(d_c) for _ in range(k)])
    _mci = metrics.MCI(T).item()
    assert _mci == pytest.approx(1.0, abs=1e-12), f"actual={_mci!r}; " + (f"MCI(uniform) = {_mci}, expected 1.0")


def test_mci_rank1_token_distribution() -> None:
    """Rank-1 tokens (all C_t = e_1) → MCI == 1/d_c exactly.

    Spec: wayfinder ADDED "MCI closed-form on rank-1 token distribution".
    """
    d_c = 16
    T = torch.zeros(32, d_c)
    T[:, 0] = 1.0
    _mci = metrics.MCI(T).item()
    assert _mci == pytest.approx(1.0 / d_c, abs=1e-12), f"actual={_mci!r}; " + (f"MCI(rank-1) = {_mci}, expected 1/d_c = {1.0 / d_c}")


def test_mci_range_bound() -> None:
    """MCI ∈ [1/d_c, 1] for random token signatures."""
    torch.manual_seed(0)
    d_c = 16
    T = torch.nn.functional.normalize(torch.randn(256, d_c), dim=-1)
    mci = metrics.MCI(T).item()
    assert 1.0 / d_c - 1e-6 <= mci <= 1.0 + 1e-6


def test_mci_centered_covariance_upper_endpoint_unreachable() -> None:
    """Principle-form: `wayfinder Req 20 MCI row (#req-20-mci)` Reason claim 1 — centered-covariance reading has
    `(1/d_c, 1]` upper endpoint unreachable at |T| = d_c.

    Mathematical derivation (verbatim from design.md §"Centered covariance"):
    - M_centered = (1/|T|) Σ (C_t − μ)(C_t − μ)ᵀ
    - rank(M_centered) ≤ rank(C − μ) ≤ |T| − 1 (centering subtracts 1 dof)
    - At |T| = d_c: rank(M_centered) ≤ d_c − 1
    - For T = I_{d_c}: M_centered has eigenvalues {0 (multiplicity 1),
      1/d_c (multiplicity d_c − 1)}, so MCI_centered = 1/(d_c · Σ λ̃_j²) =
      1/(d_c · (d_c − 1) · (1/(d_c − 1))²) = (d_c − 1)/d_c, STRICTLY < 1.0.
    - This proves the centered-covariance reading cannot reach MCI = 1.0,
    which is exactly why `wayfinder Req 20 MCI row (#req-20-mci)` Reason supersedes it with uncentered second moment.

    Verifier F2 — principle-form guard for `wayfinder Req 20 MCI row (#req-20-mci)` Reason claim 1.
    This test computes MCI_centered MANUALLY (not via `metrics.MCI`, which
    uses uncentered) to directly demonstrate the upper endpoint bound.
    """
    d_c = 16
    # float64 frame: the rank statement is exact arithmetic, and in the torch-default
    # float32 frame the computed zero eigenvalue is round-off noise (9.313225746154785e-10,
    # above the derived zero tolerance); in float64 it is 1.2576745200831851e-17.
    T = torch.eye(d_c, dtype=torch.float64)
    # Compute μ and M_centered manually
    mu = T.mean(dim=0)
    centered = T - mu.unsqueeze(0)
    M_centered = (centered.T @ centered) / d_c  # (1/|T|) Σ (C_t − μ)(C_t − μ)ᵀ
    eigvals = torch.linalg.eigvalsh(M_centered)
    # Verify rank: at least one eigenvalue near 0, (d_c - 1) non-zero.
    # Float64 absolute tolerance derived per `governance` req-gov-18 (a):
    # symmetric eigensolver backward error gives |E|_2 <= k * eps64 * |M|_2,
    # with k = d_c = 16 (O(n) factor), eps64 = 2.220446049250313e-16, and
    # |M_centered|_2 = lambda_max = 1 / d_c = 0.0625 in closed form.
    # Hence zero_tol = d_c * eps64 * (1 / d_c) = eps64 ~= 2.2204e-16.
    # Measured zero eigenvalue 1.2577e-17 = 0.0566 * zero_tol; the smallest
    # non-zero eigenvalue 1 / d_c = 0.0625 is ~2.8e14 * zero_tol, so zero and
    # non-zero stay separated by 14 orders of magnitude.
    eps64 = torch.finfo(torch.float64).eps
    lam_max = 1.0 / d_c  # closed-form ||M_centered||_2 = 1 / d_c
    zero_tol = d_c * eps64 * lam_max  # k = d_c, |x| = ||M_centered||_2
    nonzero_count = int((eigvals > zero_tol).sum().item())
    assert nonzero_count == d_c - 1, (
        f"rank(M_centered) should be d_c − 1 = {d_c - 1} at |T| = d_c, got {nonzero_count} "
        f"(centering subtracts 1 dof, so rank ≤ |T| − 1)"
    )
    assert eigvals[0].item() == pytest.approx(0.0, abs=zero_tol), (
        f"actual={eigvals[0].item():.6e}, expected 0 within abs={zero_tol} "
        f"(expected near-zero smallest eigenvalue of M_centered)"
    )
    # Compute MCI_centered manually: 1 / (d_c · Σ λ̃_j²) where λ̃_j = λ_j / Σ_r λ_r
    total = eigvals.sum()
    lam_norm = eigvals / total
    mci_centered = 1.0 / (d_c * (lam_norm ** 2).sum())
    # Upper endpoint unreachable: mci_centered < 1.0 (strictly)
    assert mci_centered.item() == pytest.approx((d_c - 1) / d_c, abs=1e-6), (
        f"actual={mci_centered.item()!r}; " + (f"MCI_centered = {mci_centered.item()}, expected (d_c − 1)/d_c = {(d_c - 1) / d_c:.6f}")
    )
    assert mci_centered.item() < 1.0, (
        f"MCI_centered = {mci_centered.item()} must be strictly less than 1.0 "
        f"(upper endpoint unreachable for centered-covariance reading at |T| = d_c)"
    )


def test_mci_health_target_unreachable_below_floor() -> None:
    """Principle-form: the spec's `1/d_c` floor is attained by `metrics.MCI`, and
    the original `< 0.05` health target sits below it, so it is unreachable.

    `wayfinder Req 20 MCI row (#req-20-mci)` Reason claim 2 states the floor as a geometric constraint on the
    CV reading. The quantity actually implemented and measurable here is
    `metrics.MCI` (uncentered second moment), whose rank-1 floor is exactly
    `1/d_c`. Anchoring the claim on `MCI`'s real output — rather than on a
    self-computed `1.0/16` reciprocal, which can never fail — is what makes
    this falsifiable: if `MCI`'s floor drifted, this turns red.

    Two corrections made to the previous form of this test, both found in
    review:

    * The unreachable-health-target consequence is a statement about the FLOOR,
      not about a typical reading. It now asserts `health_target < mci_floor`
      (`0.05 < 0.0625`). The earlier `health_target < mci_empirical` form
      compared against a seed-dependent value on an isotropic sample, which
      would still pass if `MCI` were floored at 0.06.
    * The `MCI(rank-1) == 1/d_c` half is NOT re-asserted here: it is already
      covered by `test_mci_rank1_token_distribution` and
      `test_mci_uncentered_both_endpoints_attainable_principle`. A third copy
      guards nothing new.

    The spec's own `CV ≥ 1/d_c` claim remains UNGUARDED and is registered as a
    hand-off. The previous "empirical CV" block did not guard it: it computed
    the max chord distance from the empirical mean direction, which for an
    isotropic sample is ≈4σ ≈ 1.0 and is essentially independent of `d_c` —
    it has no mathematical connection to `1/d_c` and passed with 30.7x slack.
    Asserting it verbatim only made a wrong number look verified.
    """
    d_c = 16
    lower_bound = 1.0 / d_c
    health_target = 0.05

    # The floor, read from the implementation rather than recomputed.
    rank1 = torch.zeros(32, d_c)
    rank1[:, 0] = 1.0
    mci_floor = metrics.MCI(rank1).item()

    assert health_target < mci_floor, (
        f"actual health_target={health_target}, MCI rank-1 floor={mci_floor} — "
        f"the < {health_target} health target would be REACHABLE, contradicting "
        f"`wayfinder Req 20 MCI row (#req-20-mci)` Reason claim 2 (floor 1/d_c = {lower_bound})"
    )


def test_mci_uncentered_both_endpoints_attainable_principle() -> None:
    """Principle-form: `wayfinder Req 20 MCI row (#req-20-mci)` Reason claim 3 — uncentered second moment allows BOTH
    endpoints of `MCI ∈ [1/d_c, 1]` to be attainable, unlike centered-covariance or CV.

    Mathematical derivation (verbatim from design.md §"Uncentered second moment"):
    - M_uncentered = (1/|T|) Σ C_t C_tᵀ
    - rank(M_uncentered) ≤ min(rank(C), d_c) ≤ min(|T|, d_c)
    - At |T| = d_c: rank(M_uncentered) ≤ d_c, achievable at full rank
    - Upper endpoint (uniform): M = I/d_c, λ̃ = (1/d_c, …, 1/d_c),
      Σ λ̃_j² = d_c · (1/d_c)² = 1/d_c, MCI = 1.0
    - Lower endpoint (rank-1): M = e_1 e_1ᵀ, λ̃ = (1, 0, …, 0),
      Σ λ̃_j² = 1, MCI = 1/d_c

    This is the principle-form version of `test_mci_uniform_token_distribution` +
    `test_mci_rank1_token_distribution`, framed explicitly as "both endpoints
    attainable" with the uncentered reading (the third L413 Reason claim).

    Verifier F2 — principle-form guard for `wayfinder Req 20 MCI row (#req-20-mci)` Reason claim 3.
    """
    d_c = 16
    # Upper endpoint (uniform basis vectors, |T| = d_c)
    T_uniform = torch.eye(d_c)
    mci_upper = metrics.MCI(T_uniform).item()
    assert mci_upper == pytest.approx(1.0, abs=1e-12), (
        f"actual={mci_upper!r}; " + (f"MCI(uniform) = {mci_upper} must equal 1.0 (upper endpoint, "
        f"verifies `wayfinder Req 20 MCI row (#req-20-mci)` Reason claim 3 upper endpoint attainability)")
    )
    # Lower endpoint (rank-1, |T| = d_c copies of e_1)
    T_rank1 = torch.zeros(d_c, d_c)
    T_rank1[:, 0] = 1.0
    mci_lower = metrics.MCI(T_rank1).item()
    assert mci_lower == pytest.approx(1.0 / d_c, abs=1e-12), (
        f"actual={mci_lower!r}; " + (f"MCI(rank-1) = {mci_lower} must equal 1/d_c = {1.0 / d_c} (lower endpoint, "
        f"verifies `wayfinder Req 20 MCI row (#req-20-mci)` Reason claim 3 lower endpoint attainability)")
    )
    # Both endpoints attainable within declared range [1/d_c, 1]
    assert 1.0 / d_c <= mci_lower and mci_upper <= 1.0 + 1e-12, (
        f"Both endpoints must be in [1/d_c, 1]: lower={mci_lower}, upper={mci_upper}"
    )


def test_cg_zero_gradient_invariance() -> None:
    """CG(zero_grad) == 0.0 exact within abs=1e-12."""
    g = torch.zeros(16)
    assert metrics.CG(g).item() == pytest.approx(0.0, abs=1e-12), (
        f"actual={metrics.CG(g).item()!r}"
    )


def test_cg_positive_homogeneity() -> None:
    """|CG(2g) − 2·CG(g)| < 1e-6."""
    torch.manual_seed(0)
    g = torch.randn(16)
    diff = abs(metrics.CG(2 * g).item() - 2 * metrics.CG(g).item())
    assert diff < 1e-6


def test_cg_l2_norm_closed_form() -> None:
    """CG(g) = ‖g‖₂ per `wayfinder Req 20 Eight Geometric Quantification Metrics (#req-20)` CG row — closed-form numerical verification.

    Audit finding CRIT-3: previous implementation `mean pairwise |g_i − g_j|`
    failed this closed-form test. Known-vector inputs verify L2 directly:
    - CG([3, 4]) == 5.0 (Pythagorean)
    - CG([1, 2, 3]) == √14 ≈ 3.7417
    - CG(zeros) == 0.0 (zero-gradient invariant)
    """
    import math

    g_2d = torch.tensor([3.0, 4.0])
    assert metrics.CG(g_2d).item() == pytest.approx(5.0, abs=1e-6), (
        f"actual={metrics.CG(g_2d).item()!r}"
    )

    g_3d = torch.tensor([1.0, 2.0, 3.0])
    assert metrics.CG(g_3d).item() == pytest.approx(math.sqrt(14.0), abs=1e-6), (
        f"actual={metrics.CG(g_3d).item()!r}"
    )

    g_zero = torch.zeros(8)
    assert metrics.CG(g_zero).item() == pytest.approx(0.0, abs=1e-12), (
        f"actual={metrics.CG(g_zero).item()!r}"
    )

    torch.manual_seed(0)
    g_rand = torch.randn(16)
    assert metrics.CG(g_rand).item() == pytest.approx(
        torch.linalg.norm(g_rand).item(), abs=1e-6
    ), f"actual={metrics.CG(g_rand).item()!r}"


def test_cg_n_eq_1_returns_magnitude() -> None:
    """CG n=1 boundary behavior per `wayfinder Req 20 (CG)` + ADDED Requirement "CG n=1 boundary behavior".

    Spec anchor: `openspec/specs/wayfinder/spec.md` Req 20 (CG)
    `CG = ‖∇_{W^{K, V, b}} L_total‖₂` (parent requirement) + ADDED Requirement
    "CG n=1 boundary behavior" (4 Scenarios: 1D positive / 1D negative /
    1D zero / multi-dim `numel()==1`). Audit review LOW 7 (CRIT-3 silent
    change at n=1 boundary): single-element inputs map to abs(value)
    directly via L2-norm definition (no special-case branch),
    dimension-agnostic because L2 norm depends only on `numel()`.
    """
    # 1D positive: spec Scenario "CG n=1 positive value"
    g_pos_1d = torch.tensor([5.0])
    actual_pos_1d = metrics.CG(g_pos_1d).item()
    assert actual_pos_1d == pytest.approx(5.0, abs=1e-15), f"actual={actual_pos_1d}"

    # 1D negative: spec Scenario "CG n=1 negative value"
    g_neg_1d = torch.tensor([-5.0])
    actual_neg_1d = metrics.CG(g_neg_1d).item()
    assert actual_neg_1d == pytest.approx(5.0, abs=1e-15), f"actual={actual_neg_1d}"

    # 1D zero: spec Scenario "CG n=1 zero value"
    g_zero_1d = torch.tensor([0.0])
    actual_zero_1d = metrics.CG(g_zero_1d).item()
    assert actual_zero_1d == pytest.approx(0.0, abs=1e-15), f"actual={actual_zero_1d}"

    # Multi-dim numel==1: spec Scenario "CG n=1 multi-dim numel==1"
    # L2 norm is dimension-agnostic when numel()==1; spec text allows
    # any rank so long as `g.numel() == 1`.
    g_pos_2d = torch.tensor([[5.0]])
    actual_pos_2d = metrics.CG(g_pos_2d).item()
    assert actual_pos_2d == pytest.approx(5.0, abs=1e-15), f"actual={actual_pos_2d}"

    g_neg_3d = torch.tensor([[[-5.0]]])
    actual_neg_3d = metrics.CG(g_neg_3d).item()
    assert actual_neg_3d == pytest.approx(5.0, abs=1e-15), f"actual={actual_neg_3d}"

    # L2-norm identity sanity check (per spec Requirement "CG n=1 boundary behavior"
    # anchor #req-35 "MUST satisfy the L2-norm identity" wording): documents the
    # FP-exact equality `actual == torch.linalg.norm(g).item()` for the L2-norm
    # reduce path. **Caveat: at numel=1 this sanity check does NOT actually
    # discriminate between L2-norm / abs(sum) / abs(max) implementations** —
    # all three coincidentally return `abs(value)` for single-element tensors
    # (L2=sqrt(g²)=|g|, abs(sum)=|g|, abs(max)=|g| for `g.numel()==1`). The actual
    # L2-vs-other-norms discriminator lives in the sibling test
    # `test_cg_l2_norm_closed_form` (req-20 coverage), where the
    # assertion `CG(torch.tensor([3.0, 4.0])) == pytest.approx(5.0)` is uniquely
    # satisfied by L2-norm (L1=7.0, abs(sum)=7.0, abs(max)=4.0 — only L2=5.0).
    # This bare `==` is FP-exact because `sqrt(g²)` is exact for `|g| ≤ 2^52` in
    # IEEE-754 binary64, so no `pytest.approx` is needed. Reuse `actual_pos_1d`
    # (computed at L326) instead of recomputing CG(g_pos_1d) here.
    assert actual_pos_1d == torch.linalg.norm(g_pos_1d).item(), (
        f"actual CG={actual_pos_1d}; L2 norm reduce path "
        f"torch.linalg.norm={torch.linalg.norm(g_pos_1d).item()}; "
        f"CG must reduce via L2 norm, not abs(.sum()) or abs(.max())"
    )


def test_sp_orthonormal_aligned_inputs() -> None:
    """C_t == c_{a(t)} for all t → SP == 1.0 within abs=1e-6."""
    N_e, d_c, T = 4, 8, 40
    centroids = torch.nn.functional.normalize(torch.randn(N_e, d_c), dim=-1)
    assign = torch.randint(0, N_e, (T,))
    C = centroids[assign]
    sp = metrics.SP(
        centroids, assign, C
    )  # spec: SP(centroids, assignments, signatures)
    assert sp.item() == pytest.approx(1.0, abs=1e-6), f"actual={sp.item()!r}"


def test_sp_60_degree_offset() -> None:
    """c_i^T C_t == cos 60° = 0.5 → SP == 0.5 within abs=1e-6."""
    d_c, T = 8, 10
    c0 = torch.nn.functional.normalize(torch.randn(d_c), dim=-1)
    # Rotate c0 by 60° in the plane spanned by c0 and an orthogonal vector u.
    r = torch.randn(d_c)
    u = torch.nn.functional.normalize(r - (r @ c0) * c0, dim=-1)
    C_t = math.cos(math.pi / 3) * c0 + math.sin(math.pi / 3) * u
    assignments = torch.zeros(T, dtype=torch.long)
    # One expert only; SP averages per-token alignment with assigned centroid.
    sp = metrics.SP(c0.unsqueeze(0), assignments, C_t.expand(T, d_c).contiguous())
    assert sp.item() == pytest.approx(0.5, abs=1e-6), f"actual={sp.item()!r}"


def test_sp_antipodal_aligned_inputs() -> None:
    """C_t == -c_{a(t)} for all t → SP == -1.0 within abs=1e-6.

    Spec: wayfinder ADDED "SP closed-form on antipodal-aligned inputs".
    Lower-bound closed-form witness symmetric to `test_sp_orthonormal_aligned_inputs`
    (upper bound = +1.0) and `test_sp_60_degree_offset` (middle = +0.5).
    Each per-expert purity SP_i = c_iᵀ(-c_i) = -1 by definition (‖-c_i‖₂ = 1).
    """
    N_e, d_c, T = 4, 8, 40
    centroids = torch.nn.functional.normalize(torch.randn(N_e, d_c), dim=-1)
    assign = torch.randint(0, N_e, (T,))
    C = -centroids[assign]  # antipode of assigned centroid for every token
    sp = metrics.SP(centroids, assign, C)
    assert sp.item() == pytest.approx(-1.0, abs=1e-6), f"actual={sp.item()!r}"


def test_sp_skips_empty_experts() -> None:
    """SP averages over non-empty experts only (‖T_i‖₁ > 0), not zeros."""
    N_e, d_c, T = 4, 8, 20
    centroids = torch.nn.functional.normalize(torch.randn(N_e, d_c), dim=-1)
    assign = torch.zeros(T, dtype=torch.long)  # experts 1..3 empty
    C = centroids[assign]  # perfectly aligned → SP == 1.0, not diluted by empties
    sp = metrics.SP(centroids, assign, C)
    assert sp.item() == pytest.approx(1.0, abs=1e-6), f"actual={sp.item()!r}"


def test_sp_range_containment() -> None:
    """−1 − 1e-6 ≤ SP ≤ 1 + 1e-6 (containment, NOT point equality)."""
    torch.manual_seed(0)
    N_e, d_c, T = 4, 8, 50
    centroids = torch.nn.functional.normalize(torch.randn(N_e, d_c), dim=-1)
    assign = torch.randint(0, N_e, (T,))
    C = torch.nn.functional.normalize(torch.randn(T, d_c), dim=-1)
    sp = metrics.SP(centroids, assign, C).item()
    assert -1.0 - 1e-6 <= sp <= 1.0 + 1e-6


def test_sp_empty_signature_set_returns_nan() -> None:
    """All-dead aggregate is UNDEFINED (``NaN``), never ``0.0`` — the ``|T| = 0`` entry.

    Spec: wayfinder `#req-20` "an empty signature set takes the same undefined
    path". With ``|T| = 0`` every per-expert count ``n_i`` is 0, so the surviving
    set ``{SP_i : ‖T_i‖₁ > 0}`` is empty and ``mean(∅)`` has no value.
    """
    torch.manual_seed(0)
    N_e, d_c = 4, 8
    centroids = torch.nn.functional.normalize(torch.randn(N_e, d_c), dim=-1)
    sp = metrics.SP(
        centroids, torch.empty(0, dtype=torch.long), torch.empty(0, d_c)
    )
    assert torch.isnan(sp), f"all-dead SP must be NaN, got {sp!r}"


def test_sp_all_dead_assignments_returns_nan() -> None:
    """Surviving set empty ⇒ ``NaN``. 0.0 is forbidden: a live SP can be exactly 0.0.

    Spec: wayfinder `#req-20` "all-dead window makes the aggregated SP undefined"
    and "a live measurement of exactly 0.0 exists, so 0.0 is not available as a
    sentinel". ``0.0`` is the exact value a live measurement takes when the
    per-token alignment terms cancel, so returning it here would make an
    empty-surviving-set measurement indistinguishable from a real one.

    This construction is a *boundary* contract rather than the production
    scenario: every assignment index is out of ``[0, N_e)``, and the router can
    never emit such an index. The reachable empty-surviving-set entry is
    ``|T| = 0``, pinned by the sibling test above. Both reach the same ``NaN``
    through the same ``if not per_expert_means`` branch, which is why there is
    no separate ``|T| = 0`` early return to keep in step with this one.
    """
    torch.manual_seed(0)
    N_e, d_c, T = 4, 8, 6
    centroids = torch.nn.functional.normalize(torch.randn(N_e, d_c), dim=-1)
    C = torch.nn.functional.normalize(torch.randn(T, d_c), dim=-1)
    assign = torch.full((T,), N_e, dtype=torch.long)  # no index matches any expert
    sp = metrics.SP(centroids, assign, C)
    assert torch.isnan(sp), f"all-dead SP must be NaN, got {sp!r}"


def test_sp_all_dead_is_bit_distinguishable_from_live_zero() -> None:
    """All-dead ``NaN`` and a live ``SP = 0.0`` MUST NOT be bit-identical.

    Spec: wayfinder `#req-20` "all-dead sentinel is distinguishable from a live
    zero". This is the discriminating assertion the audit found missing: before
    the fix both paths returned ``metrics._ZERO``, so ``torch.equal`` was ``True``
    and both reprs were ``'tensor(0.)'``.

    The live witness is exact by construction: ``c_0^T C_t`` over tokens 0 and 1
    gives ``+0.6`` and ``−0.6``, and ``0.6f + (-0.6f) == 0.0`` holds in IEEE-754
    binary32, so ``SP_0 == SP_1 == 0.0`` and the aggregate is exactly ``0.0``.
    The bare ``==`` below is therefore FP-exact and intentional — an ``approx``
    would defeat the point, which is that the live value is *bit* zero.
    """
    centroids = torch.tensor([[1.0, 0.0], [0.0, 1.0]])
    C = torch.tensor(
        [
            [0.6, 0.8],
            [-0.6, 0.8],
            [0.8, 0.6],
            [0.8, -0.6],
        ]
    )
    assign = torch.tensor([0, 0, 1, 1], dtype=torch.long)

    live = metrics.SP(centroids, assign, C)
    assert live.item() == 0.0, f"actual={live.item()!r}; " + (f"live witness must be exactly 0.0, got {live!r}")
    # Premise check, not conclusion check: `live` really is the bit-zero tensor
    # the old `_ZERO` sentinel carried, so *that* sentinel is what would have made
    # the two paths indistinguishable. `torch.equal(dead, live)` cannot express
    # this — it is False whenever either operand is NaN, so it would stay green
    # for exactly the bug this test exists to catch.
    assert torch.equal(live, torch.zeros_like(live)), (
        f"live witness must be bit-identical to tensor(0.), got {live!r}"
    )

    dead = metrics.SP(centroids, torch.empty(0, dtype=torch.long), torch.empty(0, 2))
    assert torch.isnan(dead), f"all-dead SP must be NaN, got {dead!r}"


def test_sp_nan_sentinel_lies_outside_the_declared_range() -> None:
    """The ``NaN`` sentinel is outside ``SP ∈ [-1, 1]``; the bound is finite-only.

    Spec: wayfinder `#req-20` "the SP range bound is asserted only for finite
    results" and "NaN is not clamped into the range". The range Scenario's
    ``-1 - 1e-6 ≤ SP ≤ 1 + 1e-6`` is a statement about finite results only, so a
    ``NaN`` return must not be read as a range violation — and it must not be
    substituted with an in-range value either.
    """
    torch.manual_seed(0)
    N_e, d_c = 4, 8
    centroids = torch.nn.functional.normalize(torch.randn(N_e, d_c), dim=-1)
    sp = metrics.SP(
        centroids, torch.empty(0, dtype=torch.long), torch.empty(0, d_c)
    )
    assert math.isnan(sp.item()), f"expected NaN sentinel, got {sp!r}"
    # The finite-range assertion does not apply to NaN and is not violated by it.
    assert not (-1.0 - 1e-6 <= sp.item() <= 1.0 + 1e-6)
    # A finite SP still satisfies the same bound.
    T = 20
    assign = torch.randint(0, N_e, (T,))
    finite = metrics.SP(
        centroids, assign, torch.nn.functional.normalize(torch.randn(T, d_c), dim=-1)
    ).item()
    assert -1.0 - 1e-6 <= finite <= 1.0 + 1e-6


def test_d_chord_orthonormal_basis() -> None:
    """D_chord over an orthonormal basis == √2 exact within abs=1e-6."""
    d_c = 16
    B = torch.eye(d_c)
    val = metrics.D_chord(B).item()
    assert val == pytest.approx(math.sqrt(2.0), abs=1e-6), f"actual={val!r}"


def test_d_chord_versine_relationship() -> None:
    """D_chord(c_i, c_j) = √(2·versine θ) with versine θ = 1 − cos θ holds."""
    torch.manual_seed(0)
    a = torch.nn.functional.normalize(torch.randn(16), dim=-1)
    b = torch.nn.functional.normalize(torch.randn(16), dim=-1)
    expected = math.sqrt(2.0 * (1.0 - float(a @ b)))
    val2 = metrics.D_chord(torch.stack([a, b])).item()
    assert val2 == pytest.approx(expected, abs=1e-6), f"actual={val2!r}"


def test_log_int_cache_matches_runtime_and_amortizes() -> None:
    """`_log_int(n)` cached value must equal runtime log(float(n)) (Pi finding M2).

    Spec: R_H divides by `log(N_e)` (frozen N_e=16 in MVP). The cache
    amortizes the per-call tensor allocation while preserving the
    closed-form value exactly. Verifies:
    1. `_log_int(16)` equals the runtime computation AND equals `math.log(16)`
       exactly — the reference is computed in **float64** because
       `torch.tensor(float(n))` defaults to float32, which silently cost the
       normalisation constant ~2.7e-9 of relative precision.
    2. Repeated `_log_int(16)` does NOT grow `_LOG_CACHE` (cache hit).
    3. `R_H` numerical output matches the closed form with the same divisor.
    """
    # 1. Closed-form match: cache value == runtime value == math.log(n)
    runtime = float(torch.log(torch.tensor(16.0, dtype=torch.float64)))
    cached = metrics._log_int(16)
    assert cached == pytest.approx(runtime, abs=1e-12), (
        f"actual={cached}, expected runtime {runtime}"
    )
    assert cached == pytest.approx(math.log(16.0), abs=1e-12), (
        f"actual={cached}, expected math.log(16)={math.log(16.0)}"
    )

    # 2. Cache hit: repeated call does not grow the cache
    size_before = len(metrics._LOG_CACHE)
    metrics._log_int(16)
    assert len(metrics._LOG_CACHE) == size_before, (
        "_log_int must hit cache on repeat (no growth)"
    )

    # 3. R_H numerical output matches the closed form with the same divisor
    torch.manual_seed(0)
    p = torch.softmax(torch.randn(8, 16), dim=-1)
    p[:, -1] = 0.0
    p = p / p.sum(dim=-1, keepdim=True)
    r_h_optimized = metrics.R_H(p)
    terms = torch.where(p > 0, p * p.log(), torch.zeros_like(p))
    expected = -terms.sum(dim=-1) / runtime
    assert torch.allclose(r_h_optimized, expected, atol=1e-6, rtol=0.0), (
        f"actual={r_h_optimized}, expected {expected}"
    )


# ---------------------------------------------------------------------------
# CG type guard (skeleton spec Req "Eight Metrics And Classification"
# Scenario `CG raises TypeError on non-floating-point input`).
# ---------------------------------------------------------------------------


def test_cg_raises_type_error_on_int_tensor() -> None:
    """CG(int_tensor) raises TypeError per spec Scenario.

    Spec: skeleton "Eight Metrics And Classification" Scenario
    `CG raises TypeError on non-floating-point input`. Integer tensors
    are caller bugs — silently coercing to zero norm would defeat the
    stability-probe purpose of CG.
    """
    int_tensor = torch.zeros(8, dtype=torch.int32)
    with pytest.raises(TypeError, match="CG requires a floating-point"):
        metrics.CG(int_tensor)


def test_cg_raises_type_error_on_bool_tensor() -> None:
    """CG(bool_tensor) raises TypeError per spec Scenario."""
    bool_tensor = torch.zeros(8, dtype=torch.bool)
    with pytest.raises(TypeError, match="CG requires a floating-point"):
        metrics.CG(bool_tensor)


def test_cg_raises_type_error_on_non_tensor() -> None:
    """CG(non-Tensor) raises TypeError per spec Scenario.

    Tests `list`, `np.ndarray`, and `None` as non-Tensor inputs.
    """
    import numpy as np
    for non_tensor in ([1.0] * 8, np.zeros(8), None):
        with pytest.raises(TypeError, match="CG requires a floating-point"):
            metrics.CG(non_tensor)  # ty: ignore[invalid-argument-type]


def test_cg_raises_type_error_on_additional_integer_dtypes() -> None:
    """CG raises TypeError on additional integer dtypes (int8/int16/int64, uint8).

    Spec: skeleton "Eight Metrics And Classification" Scenario
    `CG raises TypeError on non-floating-point input`. The original
    int32 + bool test covers the most common cases; this test extends
    coverage to the rest of the integer dtype family (`torch.int8`,
    `torch.int16`, `torch.int64`, `torch.uint8`) which all have
    `dtype.is_floating_point == False` and MUST also be rejected.
    """
    for dtype in (torch.int8, torch.int16, torch.int64, torch.uint8):
        tensor = torch.zeros(8, dtype=dtype)
        with pytest.raises(TypeError, match="CG requires a floating-point"):
            metrics.CG(tensor)


def test_cg_raises_type_error_on_complex_dtype() -> None:
    """CG raises TypeError on complex tensors (complex64/complex128).

    Spec: skeleton "Eight Metrics And Classification" Scenario
    `CG raises TypeError on non-floating-point input`. Complex dtypes
    have `dtype.is_floating_point == False` in PyTorch (they are the
    `complex` family, not the `floating-point` family). The spec contract
    `CG = ‖∇_{W^{K, V, b}} L_total‖₂` requires REAL floating-point gradients
    (the L2 norm is real-valued); complex inputs would silently coerce and
    yield a real-valued output that is semantically wrong. Must reject.
    """
    for dtype in (torch.complex64, torch.complex128):
        tensor = torch.zeros(8, dtype=dtype)
        with pytest.raises(TypeError, match="CG requires a floating-point"):
            metrics.CG(tensor)
# ---------------------------------------------------------------------------
# Req 19: the 1:1 parity assertion covers only the reparameterizable entries,
# and the representable-baseline set is pinned so the deferral note stays honest
# (change 2026-10-02-audit-a2-errata-and-spec-math-fixes; F6 / F8)
#
# The Scenario used to claim "every MoE entry equals the Dense baseline's
# per-token active FLOPs", which is wider than the parity formula's own object
# range: it is defined for a given (N_e, k, d_model, d_ffn^Expert) via
# `d_ffn^Dense ≡ k · d_ffn^Expert`, and cannot be asserted for external QLoRA /
# GMoE checkpoints. The Scenario is now scoped accordingly, and the deferred
# entries are declared in the Requirement body.
#
# These two tests are the enforcement: the parity pin, and an AST guard that
# fails if `flops_per_token` ever admits a third arch — which would silently
# make the Requirement's deferral annotation stale.
# ---------------------------------------------------------------------------

# the arch discriminators this test expects the impl to compare against
_EXPECTED_ARCH_LITERALS = {"MOE", "DENSE"}


def _arch_literals_of(node: ast.AST) -> set[str]:
    """String literals that `node` compares for equality with `==`.

    Deliberately NOT "every string in the body": the `raise` in
    `flops_per_token` embeds `'MOE' or 'DENSE'` inside an f-string message, so
    a naive Constant walk would pick up message fragments that are not
    discriminators at all.
    """
    out: set[str] = set()
    for sub in ast.walk(node):
        if not isinstance(sub, ast.Compare):
            continue
        for op, comparator in zip(sub.ops, sub.comparators):
            if (
                isinstance(op, ast.Eq)
                and isinstance(comparator, ast.Constant)
                and isinstance(comparator.value, str)
            ):
                out.add(comparator.value)
    return out


def test_flops_per_token_admits_only_moe_and_dense() -> None:
    """Guard the Req 19 deferral: `flops_per_token` admits exactly MOE / DENSE.

    If a future change adds a third arch, the Requirement's "the other four
    baselines are deferred / zero representation" note becomes false, and this
    test turns red so the spec is updated in the same change.
    """
    # (0) MINIMAL SMOKE TEST of the extractor before trusting it on the real
    # source — a counter that silently reports an empty set would make the
    # assertion below vacuously true.
    smoke = ast.parse(
        "def probe(arch):\n"
        "    if arch == 'ALPHA':\n"
        "        return 1\n"
        "    if arch == 'BETA':\n"
        "        return 2\n"
        "    raise ValueError(f\"unknown {arch!r} (ALPHA or BETA)\")\n"
    )
    smoke_fn = next(
        n for n in ast.walk(smoke) if isinstance(n, ast.FunctionDef)
    )
    smoke_got = _arch_literals_of(smoke_fn)
    assert smoke_got == {"ALPHA", "BETA"}, (
        f"actual={sorted(smoke_got)}; the extractor must return the equality "
        f"operands only and must NOT pick up the f-string message fragments"
    )

    # (1) the real source
    src = pathlib.Path(config.__file__).read_text(encoding="utf-8")
    tree = ast.parse(src)
    fn = next(
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.FunctionDef) and n.name == "flops_per_token"
    )
    got = _arch_literals_of(fn)
    assert got == _EXPECTED_ARCH_LITERALS, (
        f"actual={sorted(got)}; flops_per_token must admit exactly "
        f"{sorted(_EXPECTED_ARCH_LITERALS)}. A third arch means Req 19's "
        f"deferral note for the QLoRA / GMoE / Random-* baselines is stale"
    )


def test_active_flops_parity_reparameterization_closed_form() -> None:
    """Parity holds exactly for the entries admitting `d_ffn^Dense ≡ k·d_ffn^Expert`."""
    cfg = config.MVPConfig()
    d_ffn_dense = 4096
    k, d_ffn_expert = 2, 2048

    # MVP: the one entry the Requirement can pin exactly
    assert d_ffn_dense == k * d_ffn_expert, (
        f"actual={d_ffn_dense} vs {k}*{d_ffn_expert}={k * d_ffn_expert}; "
        f"MVP parity is the identity d_ffn^Dense = k·d_ffn^Expert"
    )

    # Mixtral reproduction (N_e=8, k=2): parity REQUIRES a re-densified
    # baseline, it does not hold against a stock d_ffn.
    mixtral_d_ffn = 14_336
    assert k * mixtral_d_ffn == 28_672, (
        f"actual={k * mixtral_d_ffn}; a Mixtral-shaped MoE is at parity only "
        f"with a Dense baseline re-densified to 28_672, not with a stock one"
    )
    assert 28_672 != d_ffn_dense, (
        "premise broken: if the re-densified Mixtral width equalled the MVP "
        "Dense width, the two entries would be indistinguishable here"
    )

    # the active-core FLOPs really do match under that reparameterization
    moe = 8 * cfg.d_model**2 + k * 6 * cfg.d_model * d_ffn_expert
    dense = 8 * cfg.d_model**2 + 6 * cfg.d_model * d_ffn_dense
    assert moe == dense == 33_554_432, f"actual_moe={moe}, actual_dense={dense}"


def test_R_H_n_less_than_two_raises_value_error() -> None:
    """Implementation-pinned degenerate branch: `R_H` raises for `n < 2`.

    No per-branch spec clause pins the exception; the `[0, 1]` range is only
    defined for `n >= 2` because normalisation needs `log(n) > 0`. This test
    pins the current contract (ValueError with the documented message).
    """
    with pytest.raises(ValueError, match=r"R_H: n must be >= 2"):
        metrics.R_H(torch.tensor([1.0]))
    with pytest.raises(ValueError, match=r"R_H: n must be >= 2"):
        metrics.R_H(torch.empty(0))
    valid = metrics.R_H(torch.tensor([0.5, 0.5])).item()
    assert valid == pytest.approx(1.0, abs=1e-6), (
        f"actual={valid!r}; R_H([0.5, 0.5]) must be 1.0, proving the raise is "
        "specific to the degenerate dimension"
    )


@pytest.mark.parametrize(
    "c",
    [
        torch.tensor([[1.0, 0.0]]),
        torch.empty(0, 2),
        torch.tensor([[1.0, 0.0]], dtype=torch.float64),
    ],
)
def test_D_chord_fewer_than_two_centroids_returns_nan(c: torch.Tensor) -> None:
    """Implementation-pinned degenerate branch: `N_e < 2` returns a fresh NaN.

    The spec leaves this branch silent; the NaN convention follows `SP`'s
    undefined-aggregate sentinel rather than the `R_H`/`MCI` invalid-input
    `ValueError` precedent. The closed form has denominator `N_e(N_e - 1)`, so
    the pairwise mean over an empty pair set is undefined. A legal live
    measurement can be bit-exact `0.0` (two coincident unit centroids), so
    `0.0` cannot encode undefinedness.
    """
    torch.manual_seed(0)
    r = metrics.D_chord(c)
    assert torch.isnan(r), (
        f"actual={r!r}; D_chord with N_e={c.shape[0]} must return NaN sentinel"
    )
    assert r.ndim == 0, f"actual ndim={r.ndim}; expected scalar"
    assert r.dtype == c.dtype, (
        f"actual dtype={r.dtype}; expected input dtype={c.dtype}"
    )
    assert not torch.isfinite(r), f"actual={r!r}; NaN must be non-finite"
    assert r.item() != 0.0, f"actual={r.item()!r}; undefined must not equal 0.0"


def test_D_chord_undefined_sentinel_is_distinguishable_from_live_zero() -> None:
    """Implementation-pinned sentinel: undefined `D_chord` differs from live 0.

    The spec leaves the degenerate branch silent; the NaN convention follows
    `SP`'s undefined-aggregate sentinel. Coincident unit centroids yield
    `sqrt(2 * (1 - 1)) == 0.0` exactly. The undefined `N_e < 2` state must
    therefore lie outside the finite range, not reuse that legal output.
    """
    torch.manual_seed(0)
    live = metrics.D_chord(torch.tensor([[1.0, 0.0], [1.0, 0.0]]))
    assert live.item() == 0.0, (
        f"actual={live.item()!r}; coincident centroids must be bit-exact zero"
    )
    assert torch.isfinite(live), f"actual={live!r}; live zero must be finite"
    assert torch.equal(live, torch.zeros_like(live)), (
        f"live witness must be bit-identical to tensor(0.), got {live!r}"
    )

    dead1 = metrics.D_chord(torch.tensor([[1.0, 0.0]]))
    dead0 = metrics.D_chord(torch.empty(0, 2))
    for dead in (dead1, dead0):
        assert torch.isnan(dead), f"expected NaN sentinel, got {dead!r}"
        assert not torch.isfinite(dead), f"expected non-finite NaN, got {dead!r}"
    assert dead1.item() != live.item(), (
        f"undefined={dead1.item()!r} must differ from live={live.item()!r}"
    )


def test_D_chord_undefined_return_is_not_shared_mutable_state() -> None:
    """Implementation-pinned branch: each undefined `D_chord` owns fresh storage."""
    torch.manual_seed(0)
    c = torch.tensor([[1.0, 0.0]])
    a = metrics.D_chord(c)
    b = metrics.D_chord(c)
    assert a is not b, "two undefined returns must not be the same tensor object"
    assert a.data_ptr() != b.data_ptr(), (
        "two undefined returns must not share storage"
    )
    a.zero_()
    assert torch.isnan(metrics.D_chord(c)), (
        "in-place mutation of one return must not corrupt later calls"
    )
    assert torch.isnan(b), (
        "in-place mutation of one return must not corrupt a sibling return"
    )


def test_MCI_zero_tokens_raises_value_error() -> None:
    """Implementation-pinned degenerate branch: `MCI` raises for `T_n <= 0`.

    The valid control `MCI(torch.eye(4))` is the spec Scenario "MCI closed-form
    on uniform token distribution" (`|T| = d_c`), which pins the value 1.0 at
    `abs=1e-12`.
    """
    with pytest.raises(ValueError, match=r"MCI: degenerate input \(T_n=0\)"):
        metrics.MCI(torch.empty(0, 4))
    valid = metrics.MCI(torch.eye(4)).item()
    assert valid == pytest.approx(1.0, abs=1e-12), (
        f"actual={valid!r}; MCI(identity tokens) must be 1.0, proving the raise "
        "is specific to the degenerate token count"
    )


def test_MCI_non_floating_input_raises_type_error() -> None:
    """Implementation-pinned degenerate branch: MCI rejects non-float input.

    The dtype guard maintains the floating-point premise of the
    C_t ∈ S^{d_c-1} input contract (CLAUDE.md §9 invariant 1); removing it
    lets int input return a value.
    """
    with pytest.raises(TypeError, match="must be floating-point"):
        metrics.MCI(torch.ones(4, 3, dtype=torch.int64))
    valid = metrics.MCI(torch.eye(4)).item()
    assert valid == pytest.approx(1.0, abs=1e-12), (
        f"actual={valid!r}; control MCI(eye(4)) must be 1.0"
    )


def test_MCI_all_zero_second_moment_raises_value_error() -> None:
    """Implementation-pinned degenerate branch: MCI rejects all-zero second moment.

    The total eigenvalue sum is zero, so normalized eigenvalues would be 0/0;
    the implementation's ValueError branch fires instead of returning NaN
    (no spec clause pins this exception).
    """
    with pytest.raises(ValueError, match="all eigenvalues are zero"):
        metrics.MCI(torch.zeros(4, 3))
    valid = metrics.MCI(torch.eye(4)).item()
    assert valid == pytest.approx(1.0, abs=1e-12), (
        f"actual={valid!r}; control MCI(eye(4)) must be 1.0"
    )


def test_CG_empty_gradient_returns_zero() -> None:
    """Implementation-pinned degenerate branch: `CG` returns scalar zero.

    `torch.linalg.norm` of an empty gradient is also 0.0, so this test pins
    the current branch output (0-d scalar zero) rather than discriminating the
    early return from the fallback expression.
    """
    r = metrics.CG(torch.empty(0))
    assert r.item() == pytest.approx(0.0, abs=1e-12), (
        f"actual={r.item()!r}; CG(empty gradient) must return 0.0"
    )
    assert r.ndim == 0, f"actual ndim={r.ndim}; expected scalar"
    assert torch.isfinite(r), f"actual={r!r}; expected finite"


def test_ur_empty_history_return_is_not_shared_mutable_state() -> None:
    """`UR([])` must return fresh storage, never a module-level tensor."""
    torch.manual_seed(0)
    a = metrics.UR([])
    b = metrics.UR([])
    assert a is not b, "two empty-history UR returns must not be the same object"
    assert a.data_ptr() != b.data_ptr(), (
        "two empty-history UR returns must not share storage"
    )
    assert a.ndim == 0, f"actual ndim={a.ndim}; expected scalar"
    assert float(a) == 0.0, f"actual={float(a)!r}; UR([]) must be zero"
    assert b.item() == 0.0, f"actual={b.item()!r}; UR([]) must be zero"

    a.add_(7.0)
    assert float(metrics.UR([])) == 0.0, "mutating one return must not poison later UR"
    assert float(metrics.CG(torch.empty(0))) == 0.0, (
        "mutating one UR return must not poison CG"
    )
    cg = metrics.CG(torch.empty(0))
    cg.add_(5.0)
    assert float(metrics.UR([])) == 0.0, "mutating a CG return must not poison UR"
    assert float(metrics.CG(torch.empty(0))) == 0.0, (
        "mutating a CG return must not poison later CG"
    )


def test_cg_empty_gradient_return_is_not_shared_mutable_state() -> None:
    """`CG(empty)` returns fresh scalar storage and preserves input dtype."""
    torch.manual_seed(0)
    a = metrics.CG(torch.empty(0))
    b = metrics.CG(torch.empty(0))
    assert a is not b, "two empty-gradient CG returns must not be the same object"
    assert a.data_ptr() != b.data_ptr(), (
        "two empty-gradient CG returns must not share storage"
    )
    assert a.ndim == 0, f"actual ndim={a.ndim}; expected scalar"
    assert a.item() == 0.0, f"actual={a.item()!r}; CG(empty) must be zero"

    r64 = metrics.CG(torch.empty(0, dtype=torch.float64))
    assert r64.dtype == torch.float64, (
        f"actual dtype={r64.dtype}; CG(empty float64) must preserve dtype"
    )
    assert r64.ndim == 0, f"actual ndim={r64.ndim}; expected scalar"
    assert r64.item() == 0.0, f"actual={r64.item()!r}; CG(empty float64) must be zero"

    a.add_(5.0)
    assert float(metrics.CG(torch.empty(0))) == 0.0, (
        "mutating one CG return must not poison later CG"
    )
    assert float(metrics.UR([])) == 0.0, "mutating a CG return must not poison UR"


def test_SP_2d_assignments_raise_value_error() -> None:
    """SP requires per-token single-expert assignments (T,), not (T, k)."""
    torch.manual_seed(0)
    centroids = torch.eye(2, 4)
    assignments = torch.tensor([[0, 1], [1, 0]], dtype=torch.long)
    signatures = torch.eye(2, 4)
    with pytest.raises(ValueError, match="SP"):
        metrics.SP(centroids, assignments, signatures)
    valid = metrics.SP(centroids, torch.tensor([0, 1]), signatures).item()
    assert valid == pytest.approx(1.0, abs=1e-6), (
        f"actual={valid!r}; SP on valid single-expert assignments must be 1.0"
    )


def test_SP_signatures_rank_mismatch_raise_value_error() -> None:
    """SP requires 1-D assignments pairing with 2-D (T, d_c) signatures."""
    torch.manual_seed(0)
    centroids = torch.eye(2, 4)
    assignments = torch.tensor([0, 1])
    signatures = torch.zeros(2, 2, 4)
    with pytest.raises(ValueError, match="SP"):
        metrics.SP(centroids, assignments, signatures)


def test_MCI_3d_batch_signatures_raise_value_error() -> None:
    """MCI accepts 2-D (|T|, d_c) signatures; batch input must fail explicitly."""
    torch.manual_seed(0)
    signatures = torch.randn(2, 4, 16)
    with pytest.raises(ValueError, match="MCI"):
        metrics.MCI(signatures)
    valid = metrics.MCI(torch.eye(4)).item()
    assert valid == pytest.approx(1.0, abs=1e-12), (
        f"actual={valid!r}; MCI(identity) closed form must stay 1.0"
    )


def test_SP_rejects_centroids_rank_mismatch() -> None:
    """SP centroids must be a 2-D (N_e, d_c) centroid matrix."""
    torch.manual_seed(0)
    centroids = torch.eye(4)[0]
    assignments = torch.tensor([0])
    signatures = torch.eye(1, 4)
    with pytest.raises(ValueError, match="SP"):
        metrics.SP(centroids, assignments, signatures)


def test_SP_rejects_token_axis_mismatch() -> None:
    """SP assignments and signatures must cover the same token axis."""
    torch.manual_seed(0)
    centroids = torch.eye(2, 4)
    assignments = torch.tensor([0, 1, 0])
    signatures = torch.eye(2, 4)
    with pytest.raises(ValueError, match="SP"):
        metrics.SP(centroids, assignments, signatures)


def test_SP_rejects_signature_dim_mismatch() -> None:
    """SP centroids and signatures must share the d_c trailing axis."""
    torch.manual_seed(0)
    centroids = torch.eye(2, 4)
    assignments = torch.tensor([0, 1])
    signatures = torch.eye(2, 2)
    with pytest.raises(ValueError, match="SP"):
        metrics.SP(centroids, assignments, signatures)


@pytest.mark.parametrize("shape", [(), (4,)])
def test_MCI_rejects_non_2d_signatures(shape: tuple[int, ...]) -> None:
    """MCI rejects 0-D and 1-D signatures; only 2-D (|T|, d_c) is defined."""
    torch.manual_seed(0)
    signatures = torch.ones(shape)
    with pytest.raises(ValueError, match="MCI"):
        metrics.MCI(signatures)
    valid = metrics.MCI(torch.eye(4)).item()
    assert valid == pytest.approx(1.0, abs=1e-12), (
        f"actual={valid!r}; MCI(identity) closed form must stay 1.0"
    )


def test_MCI_second_moment_uses_mT_without_deprecated_T_attribute() -> None:
    """MCI must use .mT (2-D transpose) and preserve the second-moment closed forms."""
    torch.manual_seed(0)
    fn = inspect.getsource(metrics.MCI)
    tree = ast.parse(fn)
    attrs = {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    assert "T" not in attrs, f"MCI still uses deprecated high-rank .T attribute: {attrs}"
    assert "mT" in attrs, f"MCI must use .mT for the 2-D transpose: {attrs}"
    d_c = 4
    uniform = metrics.MCI(torch.eye(d_c)).item()
    assert uniform == pytest.approx(1.0, abs=1e-12), (
        f"actual={uniform!r}; uniform token distribution must give MCI=1.0"
    )
    rank1 = torch.zeros(8, d_c)
    rank1[:, 0] = 1.0
    lower = metrics.MCI(rank1).item()
    assert lower == pytest.approx(1.0 / d_c, abs=1e-12), (
        f"actual={lower!r}; rank-1 second moment must give 1/d_c={1.0 / d_c}"
    )
