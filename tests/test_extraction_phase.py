"""Tests for `decompmoe.extraction.CentroidDriver` and `Phase` enum.

ST-05 / Req 6 — 4-phase centroid lifecycle driver.
"""
from __future__ import annotations

import torch

from decompmoe.extraction import CentroidDriver, Phase


def _one_hot_mask(n_tokens: int, n_experts: int) -> torch.Tensor:
    """Deterministic `(T, N_e)` one-hot soft assignment: token `t` -> expert `t % N_e`.

    AC-17: `mask` is a required positional argument (spec skeleton req-18), so
    every test below supplies one. The one-hot form is deliberate -- it lets
    each assertion derive the expected `m_i` by plain boolean indexing
    (`X[mask[:, e] > 0].mean(dim=0)`), which shares no code path with the
    driver's `(mask.T @ X) / n_i` weighted sum and so is a real check rather
    than a restatement.
    """
    idx = torch.arange(n_tokens) % n_experts
    mask = torch.zeros(n_tokens, n_experts)
    mask[torch.arange(n_tokens), idx] = 1.0
    return mask



def test_phase_enum_integers() -> None:
    """Phase enum integer codes must match spec (A3-2)."""
    assert int(Phase.SEEDING) == 0, f"actual={int(Phase.SEEDING)!r}"
    assert int(Phase.EMA_090) == 1, f"actual={int(Phase.EMA_090)!r}"
    assert int(Phase.EMA_095) == 2, f"actual={int(Phase.EMA_095)!r}"
    assert int(Phase.EMA_099) == 3, f"actual={int(Phase.EMA_099)!r}"
    assert int(Phase.PROJECTED_SGD) == 4, f"actual={int(Phase.PROJECTED_SGD)!r}"


def test_phase_seeding_no_grad() -> None:
    """Phase 0 (SEEDING) must NOT register gradient on centroids."""
    centroids = torch.nn.Parameter(torch.randn(16, 16))
    X = torch.randn(64, 16)
    out = CentroidDriver(Phase.SEEDING).step(
        centroids, X, _one_hot_mask(X.shape[0], centroids.shape[0])
    )
    # SEEDING returns a detached tensor — no grad_fn, no requires_grad
    assert not out.requires_grad, "SEEDING output must not require grad"
    assert out.grad_fn is None, "SEEDING output must have no grad_fn"
    # And consequently: no gradient can flow back into centroids
    assert centroids.grad is None, "SEEDING must not propagate gradient into centroids"


def test_phase_090_ema() -> None:
    """Phase 1 (EMA_090): `c_i^(t+1) = Normalize(0.90·c_i + 0.10·m_i) / ‖·‖₂`.

    Spec: skeleton "Centroid Four-Phase Lifecycle Driver" Phase 1 + Invariant 2
    (spherical re-projection). Without F.normalize after EMA combination,
    ``‖c_i‖₂`` drifts from 1.0 and breaks ``logit ∈ [−2β, 0]`` boundedness.
    """
    torch.manual_seed(0)
    centroids = torch.randn(4, 8)
    X = torch.randn(100, 8)
    N_e = centroids.shape[0]
    mask = _one_hot_mask(X.shape[0], N_e)
    out = CentroidDriver(Phase.EMA_090).step(centroids, X, mask)
    # AC-17: m_i is the per-expert masked mean, derived here by boolean
    # indexing. The pre-A-3 expectation used `X.mean(dim=0)` broadcast to
    # every centroid -- the exact substitution req-18 forbids.
    m = torch.stack([X[mask[:, e] > 0].mean(dim=0) for e in range(N_e)])
    expected = torch.nn.functional.normalize(0.90 * centroids + 0.10 * m, dim=-1)
    assert torch.allclose(out, expected, atol=1e-5, rtol=0.0), (
        f"actual max abs delta = {(out - expected).abs().max().item()!r}"
    )
    assert not torch.allclose(out[0], out[1], atol=1e-6, rtol=0.0), (
        f"actual=EMA output collapsed to a single point (territory collapse); "
        f"max|out[0]-out[1]| = "
        f"{(out[0] - out[1]).abs().max().item()!r}"
    )
    norms = out.norm(dim=-1)
    assert torch.allclose(norms, torch.ones_like(norms), atol=1e-6, rtol=0.0), (
        f"actual=norms {norms.tolist()!r} (req-18 Invariant 2 wants all 1.0)"
    )


def test_dense_mask_makes_the_weighting_and_division_load_bearing() -> None:
    """A DENSE mask with unequal column totals exercises both parts of `m_i`.

    The one-hot fixture elsewhere makes `m_i` a plain subset mean, so a driver
    that mishandled the weights could still agree. Here the rows are normalised
    to sum to 1 (each token spreads its weight across experts) and the column
    totals are deliberately unequal, so (a) the weighted sum and (b) the
    division by `n_i` are both load-bearing.
    """
    torch.manual_seed(0)
    centroids = torch.randn(4, 8)
    X = torch.randn(30, 8)
    N_e = centroids.shape[0]
    # Every entry >= 1 so every column total `n_i` exceeds 1, which keeps the
    # driver's denominator equal to `n_i` and the expectation the plain masked
    # mean. (The `n_i < 1` band is where the denominator differs from
    # `clamp_min(1.0)`; it is a separate question from the axis/weighting
    # semantics this test is about, and
    # `test_centroid_driver_masked_mean_below_unit_soft_mass` covers it.)
    mask = torch.rand(30, N_e) + 1.0
    col_totals = mask.sum(dim=0)
    assert bool((col_totals > 1.0).all()), (
        f"actual=n_i must all exceed 1 for this fixture; got {col_totals.tolist()}"
    )
    assert not torch.allclose(
        col_totals, col_totals[0].expand_as(col_totals), atol=1e-6, rtol=0.0
    ), "actual=column totals are equal; the division by n_i is not load-bearing"

    out = CentroidDriver(Phase.EMA_090).step(centroids, X, mask)
    # m_i = sum_t mask[t, i] * X[t] / sum_t mask[t, i] -- the spec's formula,
    # evaluated with an explicit loop rather than the driver's matmul.
    m = torch.stack([
        (mask[:, e].unsqueeze(-1) * X).sum(dim=0) / mask[:, e].sum()
        for e in range(N_e)
    ])
    expected = torch.nn.functional.normalize(0.90 * centroids + 0.10 * m, dim=-1)
    assert torch.allclose(out, expected, atol=1e-5, rtol=0.0), (
        f"actual max abs delta = {(out - expected).abs().max().item()!r}"
    )
    # Skipping the division would give a different answer.
    undivided = mask.t() @ X
    assert not torch.allclose(m, undivided, atol=1e-6, rtol=0.0), (
        f"actual=the n_i division is not load-bearing for this fixture "
        f"(max|diff| = {(m - undivided).abs().max().item()!r})"
    )


def test_square_mask_detects_a_swapped_expert_axis() -> None:
    """With `T == N_e` a driver that swapped the mask axes would give a number.

    For a rectangular mask a swapped-axis driver raises a shape error, so the
    bug can only hide in the square case -- which is exactly the case this
    fixture covers. `m` reads `mask[:, e]` (experts on axis 1, per the spec's
    `(T, N_e)`); the swapped reading takes `mask[e, :]` (experts on axis 0).
    """
    torch.manual_seed(0)
    N_e, d_c, T = 4, 8, 4
    centroids = torch.randn(N_e, d_c)
    X = torch.randn(T, d_c)
    mask = torch.rand(T, N_e) + 1.0   # every n_i exceeds 1 -> denominator is n_i
    assert bool((mask.sum(dim=0) > 1.0).all()), (
        f"actual=n_i={mask.sum(dim=0).tolist()} must all exceed 1 for this fixture"
    )

    out = CentroidDriver(Phase.EMA_090).step(centroids, X, mask)
    m = (mask.t() @ X) / mask.sum(dim=0).unsqueeze(-1)         # experts on axis 1
    m_swapped = (mask @ X) / mask.sum(dim=1).unsqueeze(-1)    # experts on axis 0
    assert not torch.allclose(m, m_swapped, atol=1e-6, rtol=0.0), (
        f"actual=the two axis readings coincide "
        f"(max|diff| = {(m - m_swapped).abs().max().item()!r}); "
        f"this fixture cannot distinguish them"
    )
    expected = torch.nn.functional.normalize(0.90 * centroids + 0.10 * m, dim=-1)
    expected_swapped = torch.nn.functional.normalize(
        0.90 * centroids + 0.10 * m_swapped, dim=-1
    )
    assert torch.allclose(out, expected, atol=1e-5, rtol=0.0), (
        f"actual max abs delta = {(out - expected).abs().max().item()!r} "
        f"(expert axis is axis 1 per the spec's (T, N_e) layout)"
    )
    assert not torch.allclose(out, expected_swapped, atol=1e-5, rtol=0.0), (
        f"actual=the driver agrees with the SWAPPED expert axis; "
        f"max|diff| = {(out - expected_swapped).abs().max().item()!r}"
    )


def test_centroid_driver_masked_mean_below_unit_soft_mass() -> None:
    """req-18: `m_i` is the masked mean even when the soft mass `n_i` < 1.

    `mask` is a SOFT assignment, so `n_i = mask.sum(dim=0)` is a real number
    and lies in (0, 1) for a dying expert — it is not a token count. A
    `clamp_min(1.0)` denominator is a no-op only for `n_i >= 1`; inside that
    band it under-scales `m_i` by the factor `n_i`, yielding neither the
    masked mean `Σ_t p_{t,i} x_t / Σ_t p_{t,i}` nor a guarded value. Because
    only the `(1-alpha)·m_i` term is scaled while `alpha·c_i` is not,
    `candidate` is not an overall rescaling and its direction genuinely
    changes — a unit-norm assertion cannot observe it.

    The fixture is deterministic, not seed-dependent: every entry is an exact
    binary fraction, so `n_0 = 0.125 + 0.25 = 0.375` lands in the band by
    construction. One fixture pins all three regimes that the denominator
    distinguishes — band (`n_0 < 1`), unchanged (`n_1 = 2.0`), and empty
    (`n_2 = 0`, bit-exact passthrough per req-16 Invariant 1).

    `test_dense_mask_makes_the_weighting_and_division_load_bearing` above
    deliberately sets every `n_i > 1` because "with `n_i` below 1 the clamp
    silently changes the result"; that comment records this gap as a separate
    question. This test is the answer.
    """
    torch.manual_seed(0)
    T, N_e, d_c = 4, 3, 5
    mask = torch.zeros(T, N_e)
    mask[0, 0] = 0.125                       # n_0 = 0.375 -> band
    mask[1, 0] = 0.25
    mask[0, 1] = 0.5                         # n_1 = 2.0    -> unchanged
    mask[1, 1] = 0.5
    mask[2, 1] = 1.0
    # n_2 = 0 -> empty cell; expert 2 must keep its previous centroid.

    n_i = mask.sum(dim=0)
    assert float(n_i[0]) == 0.375, (
        f"actual=fixture precondition: n_0 must be exactly 0.375, got {n_i[0]!r}"
    )
    assert float(n_i[1]) >= 1.0, (
        f"actual=fixture precondition: n_1 must be at least 1, got {n_i[1]!r}"
    )
    assert float(n_i[2]) == 0.0, (
        f"actual=fixture precondition: n_2 must be exactly 0, got {n_i[2]!r}"
    )

    centroids = torch.nn.functional.normalize(torch.randn(N_e, d_c), dim=-1)
    X = torch.randn(T, d_c)
    alpha = 0.90

    out = CentroidDriver(Phase.EMA_090).step(centroids, X, mask=mask)

    # Closed form written out per expert rather than reusing the driver's
    # `(mask.T @ X) / n_i` matmul, so this is a check and not a restatement.
    expected = torch.stack([
        (mask[:, e] @ X) / n_i[e] if float(n_i[e]) > 0.0 else centroids[e]
        for e in range(N_e)
    ])
    expected = torch.nn.functional.normalize(
        alpha * centroids + (1.0 - alpha) * expected, dim=-1
    )
    expected[2] = centroids[2]               # empty cell: bit-exact passthrough

    # The band expert is the whole point; assert it alone so the failure
    # message names the regime rather than a bare tensor delta.
    band_delta = (out[0] - expected[0]).abs().max().item()
    assert torch.allclose(out[0], expected[0], atol=1e-6, rtol=0.0), (
        f"actual: expert 0 (n_0 = 0.375) is not the masked mean "
        f"`Σ_t p_t,0 x_t / Σ_t p_t,0` (req-18); max|actual - closed form| = "
        f"{band_delta!r}. A clamp_min(1.0) denominator under-scales m_0 by the "
        f"factor n_0 = 0.375."
    )
    # The n_1 >= 1 regime must not move.
    assert torch.allclose(out[1], expected[1], atol=1e-6, rtol=0.0), (
        f"actual: expert 1 (n_1 = {float(n_i[1])}) diverged from the closed form; "
        f"max|actual - closed form| = "
        f"{(out[1] - expected[1]).abs().max().item()!r}"
    )
    assert torch.allclose(out, expected, atol=1e-6, rtol=0.0), (
        f"actual max abs delta = {(out - expected).abs().max().item()!r}"
    )
    # Empty cell stays bit-exact (req-16 Invariant 1).
    assert torch.equal(out[2], centroids[2]), (
        "actual: expert 2 (n_2 = 0) moved; Invariant 1 requires bit-exact "
        "preservation of the previous centroid"
    )


def test_centroid_driver_masked_mean_sub_1e_6_band() -> None:
    """req-18: `m_i` is the masked mean inside the sub-`1e-6` soft-mass band.

    Spec: skeleton "Centroid Driver Semantic Invariants" + Scenario
    `Sub-unit soft mass uses n_i as the denominator`.
    The `(0, 1)` band already has a witness at `n_0 = 0.375`; this test pins
    the lower band `0 < n_i < 1e-6`, where `n_i.clamp_min(1e-6)` is NOT a
    no-op and under-scales `m_i` by the factor `n_i / 1e-6`. The fixture uses
    the exact binary fraction `p = 2**-21 = 4.76837158203125e-07`, so `n_0`
    lies in the band by construction, independent of any seed.
    """
    torch.manual_seed(0)
    T, N_e, d_c = 4, 3, 5
    mask = torch.zeros(T, N_e)
    mask[0, 0] = 2.0**-21                    # n_0 = 4.768e-07 -> sub-1e-6 band
    mask[0, 1] = 0.5                         # n_1 = 2.0    -> unchanged
    mask[1, 1] = 0.5
    mask[2, 1] = 1.0
    # n_2 = 0 -> empty cell; expert 2 keeps its previous centroid.

    n_i = mask.sum(dim=0)
    assert float(n_i[0]) == 2.0**-21, (
        f"actual=fixture precondition: n_0 must be exactly 2**-21, got {n_i[0]!r}"
    )
    assert float(n_i[1]) >= 1.0, (
        f"actual=fixture precondition: n_1 must be at least 1, got {n_i[1]!r}"
    )
    assert float(n_i[2]) == 0.0, (
        f"actual=fixture precondition: n_2 must be exactly 0, got {n_i[2]!r}"
    )

    centroids = torch.nn.functional.normalize(torch.randn(N_e, d_c), dim=-1)
    X = torch.randn(T, d_c)
    alpha = 0.90

    out = CentroidDriver(Phase.EMA_090).step(centroids, X, mask=mask)

    # Closed form written out per expert (same structure as the sibling test).
    mean0 = (mask[:, 0].unsqueeze(-1) * X).sum(dim=0) / n_i[0]
    expected0 = torch.nn.functional.normalize(
        alpha * centroids[0] + (1.0 - alpha) * mean0, dim=-1
    )
    delta0 = float((out[0] - expected0).abs().max())
    assert torch.allclose(out[0], expected0, atol=1e-6, rtol=0.0), (
        f"actual={delta0!r} (max|out[0] - closed form|); expert 0 "
        f"(n_0 = 2**-21) is not the masked mean "
        f"`Σ_t p_t,0 x_t / Σ_t p_t,0` (req-18). A clamp_min(1e-6) denominator "
        f"under-scales m_0 by the factor n_0 / 1e-6 = "
        f"{float(n_i[0]) / 1e-6!r}."
    )
    assert torch.equal(out[2], centroids[2]), (
        f"actual={out[2]!r}; expert 2 (n_2 = 0) moved; Invariant 1 requires "
        "bit-exact preservation of the previous centroid"
    )


def test_empty_cell_falls_back_to_the_previous_centroid() -> None:
    """req-18 Invariant 1: when `n_i = 0`, `m_i` MUST be the previous `c_i^(t-1)`.

    A zero column would otherwise make the weighted sum `0/0`; the driver
    guards the denominator with `torch.where` and then selects the mean via a
    second `torch.where`, so the fallback must be visible as "this expert did
    not move" rather than "this expert collapsed to zero".
    """
    torch.manual_seed(0)
    N_e, d_c = 4, 8
    centroids = torch.nn.functional.normalize(torch.randn(N_e, d_c), dim=-1)
    X = torch.randn(20, d_c)
    mask = torch.zeros(20, N_e)
    mask[:, 0] = 1.0                      # only expert 0 receives any token
    assert int(mask.sum(dim=0).max()) == 20, "actual=test fixture precondition"
    empty = [e for e in range(N_e) if float(mask[:, e].sum()) == 0.0]
    assert empty == [1, 2, 3], f"actual=expected experts 1,2,3 empty, got {empty}"

    out = CentroidDriver(Phase.EMA_090).step(centroids, X, mask)
    for e in empty:
        # req-17 Scenario: ‖c^(t+1) − c^(t)‖₂ < 1e-12 (machine-epsilon identity).
        # The spec constant is pinned here directly — `torch.equal` in
        # `test_empty_cell_preserves_centroid` guards the identity (Delta == 0),
        # which is strictly stronger but does not state the 1e-12 bound, so this
        # site reconciles the number itself.
        empty_delta = float((out[e] - centroids[e]).norm())
        assert empty_delta < 1e-12, (
            f"actual=expert {e} moved ‖Δ‖₂={empty_delta!r} despite n_i = 0, "
            f"which exceeds the 1e-12 machine-epsilon identity of req-17"
        )
    # expert 0 DID receive tokens, so it must have moved
    assert not torch.allclose(out[0], centroids[0], atol=1e-6, rtol=0.0), (
        "actual=expert 0 did not move despite receiving every token"
    )


def test_phase_095_to_099_ema_coefficients() -> None:
    """Phase 2 (α=0.95) and Phase 3 (α=0.99) apply distinct smoothing + re-project."""
    torch.manual_seed(0)
    centroids = torch.randn(4, 8)
    X = torch.randn(100, 8)
    N_e = centroids.shape[0]
    mask = _one_hot_mask(X.shape[0], N_e)
    out_095 = CentroidDriver(Phase.EMA_095).step(centroids, X, mask)
    out_099 = CentroidDriver(Phase.EMA_099).step(centroids, X, mask)
    m = torch.stack([X[mask[:, e] > 0].mean(dim=0) for e in range(N_e)])
    expected_095 = torch.nn.functional.normalize(0.95 * centroids + 0.05 * m, dim=-1)
    expected_099 = torch.nn.functional.normalize(0.99 * centroids + 0.01 * m, dim=-1)
    assert torch.allclose(out_095, expected_095, atol=1e-5, rtol=0.0)
    assert torch.allclose(out_099, expected_099, atol=1e-5, rtol=0.0)
    assert torch.allclose(out_095.norm(dim=-1), torch.ones(4), atol=1e-6, rtol=0.0)
    assert torch.allclose(out_099.norm(dim=-1), torch.ones(4), atol=1e-6, rtol=0.0)


def test_phase_4_projected_sgd() -> None:
    """Phase 4 retracts centroids to the unit sphere."""
    torch.manual_seed(0)
    centroids = torch.randn(4, 8) * 5.0
    out = CentroidDriver(Phase.PROJECTED_SGD).step(
        centroids, torch.zeros(1, 8), _one_hot_mask(1, centroids.shape[0])
    )
    norms = out.norm(dim=-1)
    assert torch.allclose(norms, torch.ones_like(norms), atol=1e-5, rtol=0.0), (
        f"Phase 4 must produce unit-norm centroids; got norms {norms}"
    )


def test_phase_transition_swaps_rule() -> None:
    """Transitioning from EMA_090 to EMA_099 changes the α value, not the math."""
    torch.manual_seed(0)
    centroids = torch.randn(4, 8)
    X = torch.randn(50, 8)
    N_e = centroids.shape[0]
    mask = _one_hot_mask(X.shape[0], N_e)
    m = torch.stack([X[mask[:, e] > 0].mean(dim=0) for e in range(N_e)])
    out_090 = CentroidDriver(Phase.EMA_090).step(centroids, X, mask)
    out_099 = CentroidDriver(Phase.EMA_099).step(centroids, X, mask)
    assert not torch.allclose(out_090, out_099, atol=1e-6, rtol=0.0)
    expected_090 = torch.nn.functional.normalize(0.90 * centroids + 0.10 * m, dim=-1)
    expected_099 = torch.nn.functional.normalize(0.99 * centroids + 0.01 * m, dim=-1)
    assert torch.allclose(out_090, expected_090, atol=1e-5, rtol=0.0)
    assert torch.allclose(out_099, expected_099, atol=1e-5, rtol=0.0)


def test_dead_expert_protection_signature() -> None:
    """`CentroidDriver` and `Phase` are the canonical API surface for ST-05."""
    import decompmoe.extraction as ext_module
    assert hasattr(ext_module, "CentroidDriver")
    assert hasattr(ext_module, "Phase")