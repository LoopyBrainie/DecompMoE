"""Contract guards for change `specify-expert-lifecycle-and-precision`.

Covers the `spec-code-readiness-2026-12-24` A-4 bucket rulings:

    A4-01  resurrection weight sync (std 1e-4), operational beta double-write
           to gamma on both slots, Phase-2 hard write vs gradient freeze,
           AdamW state clearing policy, `resurrect_expert` signature unchanged
    A4-02  SwiGLUExpert init N(0, 0.02^2), depth-scaling deferral, sigma_e^2
           definition protocol
    A4-03  routing-chain FP32 isolation, W_proj BF16 storage vs FP32 training
           compute, BF16-only AMP / no GradScaler, FP16 routing unsupported

NOTE (formalize-only scope, `CLAUDE.md` §7): weight sync / gamma writeback /
AdamW-state clearing and the routing-chain autocast context have no producer
in `src/`; tests below guard the spec-level closed forms, the existing
producer contracts, and the numeric primitives the spec relies on.
"""

from __future__ import annotations

import dataclasses
import inspect
import math
from pathlib import Path

import pytest
import torch

from decompmoe import (
    beta,
    config,
    experts,
    extraction,
    gating,
    loss,
    safeguards,
    schedule,
    sphere,
)

_ROOT = Path(__file__).resolve().parents[1]
_WAYFINDER = _ROOT / "openspec" / "specs" / "wayfinder" / "spec.md"
_SKELETON = _ROOT / "openspec" / "specs" / "decompmoe-skeleton" / "spec.md"


# ---------------------------------------------------------------------------
# A4-01 — weight perturbation scale / operational beta writeback / signature
# ---------------------------------------------------------------------------


def test_weight_perturb_std_is_1e_4_not_variance_1e_4() -> None:
    """Spec hand-off sampling guard: N(0, (1e-4)^2), i.e. std=1e-4, var=1e-8.

    No weight-sync producer exists in `src/` (formalize-only hand-off); this
    guards the Gaussian scale numerically alongside the spec text, not a
    production sync implementation.
    """
    torch.manual_seed(0)
    noise = torch.randn(200_000) * 1e-4
    assert float(noise.var(unbiased=False).item()) == pytest.approx(
        1e-8, abs=5e-10
    ), f"actual sample var={float(noise.var(unbiased=False).item())!r}"
    assert float(noise.std(unbiased=False).item()) == pytest.approx(
        1e-4, abs=3e-6
    ), f"actual sample std={float(noise.std(unbiased=False).item())!r}"
    wf = _WAYFINDER.read_text(encoding="utf-8")
    assert "std `10⁻⁴`, variance `10⁻⁸`" in wf
    assert "W_i ← W_{j*} + ξ_W" in wf
    assert "same rule and scale for all three matrices" in wf


def test_phase2_operational_beta_writeback_roundtrip() -> None:
    """t -> gamma via operational frame, checked against the real beta/schedule/API."""
    cfg = config.MVPConfig()
    step = 25_999
    assert schedule.phase_id(step) == 2
    cap = schedule.phase_beta_max(2, step)
    assert cap == pytest.approx(3.99985, abs=1e-9)
    for donor in (1.0, 2.0, cap):
        tau = max(1.0, 0.85 * donor)
        q = (tau - 0.1) / 31.9
        gamma = torch.logit(torch.tensor(q, dtype=torch.float32))
        beta_param = beta.inverse_temperature(gamma)
        assert float(beta_param.item()) == pytest.approx(tau, abs=1e-5)
        eff = torch.clamp(beta_param, min=1.0, max=cap)
        assert float(eff.item()) == pytest.approx(tau, abs=1e-5), (
            f"donor={donor}, tau={tau}, cap={cap}, eff={float(eff.item())!r}"
        )
        # The canonical wrapper applies the same pre-floor decay to both slots.
        torch.manual_seed(0)
        beta_vec = torch.full((cfg.N_e,), donor, dtype=torch.float32)
        c_centroids = torch.nn.functional.normalize(
            torch.randn(cfg.N_e, cfg.d_c), dim=-1
        )
        _, beta_new = safeguards.resurrect_expert(
            0, 5, beta_vec, c_centroids, cfg, eps_std=0.0
        )
        assert float(beta_new[0].item()) == pytest.approx(0.85 * donor, abs=1e-6)
        assert float(beta_new[5].item()) == pytest.approx(0.85 * donor, abs=1e-6)


def test_resurrect_expert_signature_unchanged() -> None:
    """Q-C4-3=c: canonical API signature/return shape must stay unchanged."""
    sig = inspect.signature(safeguards.resurrect_expert)
    params = list(sig.parameters)
    assert params == [
        "i",
        "j_star",
        "β_per_expert",
        "c_centroids",
        "cfg",
        "eps_std",
    ], f"actual={params!r}"
    assert sig.parameters["eps_std"].default == 0.05
    assert sig.parameters["eps_std"].kind == inspect.Parameter.KEYWORD_ONLY


def test_phase2_gamma_freeze_and_per_expert_shape() -> None:
    """Phase 2 freezes gamma in gradient channel; gamma is per-expert (N_e,)."""
    cfg = config.MVPConfig()
    assert schedule.phase_step_frozen_names(2) == {"c_i", "gamma"}
    gamma = torch.randn(cfg.N_e, dtype=torch.float32, requires_grad=True)
    betas = beta.inverse_temperature(gamma)
    expected = 0.1 + 31.9 * torch.sigmoid(gamma)
    assert betas.shape == (cfg.N_e,), f"actual={tuple(betas.shape)}"
    assert betas.detach().tolist() == pytest.approx(
        expected.detach().tolist(), abs=1e-6
    ), "inverse_temperature(gamma) deviated from 0.1 + 31.9*sigma(gamma)"
    # A resurrected slot is unsaturated in Phase 3, so its gamma gradient is non-zero.
    tau = 0.85 * schedule.phase_beta_max(2, 25_999)
    gamma_val = math.log((tau - 0.1) / (31.9 - (tau - 0.1)))
    gamma_r = torch.tensor(gamma_val, dtype=torch.float32, requires_grad=True)
    b_r = beta.inverse_temperature(gamma_r)
    eff_r = torch.clamp(b_r, min=1.0, max=schedule.phase_beta_max(3, 26_000))
    assert eff_r.grad_fn is not None, (
        f"actual grad_fn={eff_r.grad_fn!r}; Phase-3 clamp severed the graph"
    )
    assert float(eff_r.item()) == pytest.approx(tau, abs=1e-5), (
        f"actual={float(eff_r.item())!r}; expected τ={tau!r}"
    )
    assert float(eff_r.item()) < schedule.phase_beta_max(3, 26_000), (
        f"actual={float(eff_r.item())!r}; resurrected slot must sit below cap"
    )
    eff_r.backward()
    sig = torch.sigmoid(gamma_r)
    expected_grad = 31.9 * sig * (1.0 - sig)
    assert gamma_r.grad is not None
    assert float(gamma_r.grad.item()) == pytest.approx(
        float(expected_grad.item()), abs=1e-4
    ), f"actual={float(gamma_r.grad.item())!r}; expected={float(expected_grad.item())!r}"
    # Saturated Phase-2 slot at γ=0: clamp kills the gamma gradient.
    g_sat = torch.tensor(0.0, dtype=torch.float32, requires_grad=True)
    b_sat = beta.inverse_temperature(g_sat)
    eff_sat = torch.clamp(b_sat, min=1.0, max=schedule.phase_beta_max(2, 25_999))
    eff_sat.backward()
    assert eff_sat.item() == pytest.approx(
        schedule.phase_beta_max(2, 25_999), abs=1e-6
    ), f"actual={float(eff_sat.item())!r}; expected cap"
    assert g_sat.grad is not None
    assert float(g_sat.grad.item()) == 0.0, (
        f"actual={float(g_sat.grad.item())!r}; Phase-2 clamp must saturate"
    )
    # Phase-3 entry reset normal slot is unsaturated: γ gradient is non-zero.
    gamma_p3 = torch.tensor(
        math.log(3.9 / 28.0), dtype=torch.float32, requires_grad=True
    )
    b_p3 = beta.inverse_temperature(gamma_p3)
    eff_p3 = torch.clamp(b_p3, min=1.0, max=schedule.phase_beta_max(3, 26_000))
    eff_p3.backward()
    assert eff_p3.item() == pytest.approx(4.0, abs=1e-5), (
        f"actual={float(eff_p3.item())!r}; expected β^eff=4.0 at entry cap"
    )
    assert gamma_p3.grad is not None
    assert float(gamma_p3.grad.item()) == pytest.approx(
        3.9 * 28.0 / 31.9, abs=1e-4
    ), f"actual={float(gamma_p3.grad.item())!r}; expected={(3.9 * 28.0 / 31.9)!r}"
    # Phase-4 reset point: d beta^eff / d gamma' = 240/31.
    g4 = torch.tensor(
        schedule.gamma_reset_for_phase4(16.0), dtype=torch.float32, requires_grad=True
    )
    b4 = beta.phase4_inverse_temperature(g4)
    b4.backward()
    assert g4.grad is not None
    assert float(g4.grad.item()) == pytest.approx(240.0 / 31.0, abs=1e-4), (
        f"actual={float(g4.grad.item())!r}; expected={(240.0 / 31.0)!r}"
    )


def _apply_resurrection_state_policy(
    state: dict, i: int, j_star: int
) -> dict:
    """Test-level oracle for the spec hand-off optimizer-state policy."""
    for suffix in ("W_g", "W_u", "W_d"):
        state.pop(f"experts.{i}.{suffix}", None)
    gamma_state = state.get("gamma")
    if gamma_state is not None:
        for key in ("exp_avg", "exp_avg_sq"):
            if key in gamma_state:
                gamma_state[key][i] = 0
                gamma_state[key][j_star] = 0
    return state


def test_adamw_state_clearing_policy_handoff() -> None:
    """Hand-off: expert i whole-tensor clear; gamma slices [i]/[j*] only."""
    wf = _WAYFINDER.read_text(encoding="utf-8")
    assert "clear the entire optimizer state" in wf
    assert "expert `i`'s three weight tensors" in wf
    assert "zero only the `exp_avg` and `exp_avg_sq` slices at `[i]` and `[j*]`" in wf
    assert "no-op in Phase 2" in wf
    assert "without copying donor state" in wf

    state = {
        "experts.0.W_g": {"exp_avg": torch.ones(2), "step": torch.tensor(1)},
        "experts.0.W_u": {"exp_avg": torch.ones(2), "step": torch.tensor(1)},
        "experts.0.W_d": {"exp_avg": torch.ones(2), "step": torch.tensor(1)},
        "experts.1.W_g": {"exp_avg": torch.ones(2), "step": torch.tensor(1)},
        "gamma": {
            "exp_avg": torch.ones(16),
            "exp_avg_sq": torch.ones(16),
            "step": torch.tensor(5),
        },
        "other": {"exp_avg": torch.ones(3)},
    }
    state = _apply_resurrection_state_policy(state, 0, 5)
    for suffix in ("W_g", "W_u", "W_d"):
        assert f"experts.0.{suffix}" not in state
    assert "experts.1.W_g" in state and torch.equal(
        state["experts.1.W_g"]["exp_avg"], torch.ones(2)
    )
    assert torch.equal(state["gamma"]["exp_avg"][[0, 5]], torch.zeros(2))
    assert int(state["gamma"]["exp_avg"][1].item()) == 1
    assert torch.equal(state["gamma"]["exp_avg_sq"][[0, 5]], torch.zeros(2))
    assert int(state["gamma"]["step"].item()) == 5
    assert torch.equal(state["other"]["exp_avg"], torch.ones(3))
    # Phase 2 may have no gamma optimizer state at all: policy is a no-op.
    state2 = {"experts.0.W_g": {"exp_avg": torch.ones(2)}}
    _apply_resurrection_state_policy(state2, 0, 5)
    assert "experts.0.W_g" not in state2 and "gamma" not in state2


# ---------------------------------------------------------------------------
# A4-02 — initialization distribution and sigma_e^2
# ---------------------------------------------------------------------------


def test_swiglu_init_std_is_0_02() -> None:
    """Fixed-seed sample moments of W_g/W_u/W_d match N(0, 0.02^2)."""
    torch.manual_seed(0)
    expert = experts.SwiGLUExpert(config.MVPConfig())
    for name, w in (("W_g", expert.W_g), ("W_u", expert.W_u), ("W_d", expert.W_d)):
        mean = float(w.mean().item())
        std = float(w.std().item())
        assert mean == pytest.approx(0.0, abs=2e-4), f"{name} mean={mean!r}"
        assert std == pytest.approx(0.02, abs=2e-4), f"{name} std={std!r}"


def test_sigma_e_squared_numerical_witness_and_depth_deferral() -> None:
    """Numerical witness: conditional variance matches the sigma_e^2 closed form."""
    small = dataclasses.replace(config.MVPConfig(), d_model=8, d_ffn=16)
    m = torch.ones(small.d_model, dtype=torch.float32)  # RMS = 1, ||m||^2 = d_model
    with torch.no_grad():
        samples = []
        for seed in range(1000):
            torch.manual_seed(seed)
            e = experts.SwiGLUExpert(small)
            samples.append(e(m))
        outs = torch.stack(samples)
        var_hat = float(outs.var(dim=0, unbiased=False).mean())
    torch.manual_seed(123)
    sigma = 0.02
    z = torch.randn(1_000_000) * sigma * math.sqrt(float(m.pow(2).sum()))
    e_silu2 = float(torch.nn.functional.silu(z).pow(2).mean())
    theory = (
        small.d_ffn * (sigma ** 4) * float(m.pow(2).sum()) * e_silu2
    )
    assert var_hat == pytest.approx(theory, abs=0.08 * theory), (
        f"var_hat={var_hat!r}, theory={theory!r}"
    )
    # Depth scaling is explicitly deferred: 0.02/sqrt(2L) is NOT the init std.
    cfg = config.MVPConfig()
    depth_std = 0.02 / math.sqrt(2 * cfg.L)
    assert depth_std == pytest.approx(0.007071067811865475, abs=1e-12)
    torch.manual_seed(0)
    measured_std = float(experts.SwiGLUExpert(cfg).W_g.std().item())
    assert abs(measured_std - 0.02) < abs(measured_std - depth_std), (
        f"measured_std={measured_std!r} is closer to depth-scaled {depth_std!r} "
        f"than to frozen-MVP 0.02"
    )
    wf = _WAYFINDER.read_text(encoding="utf-8")
    sk = _SKELETON.read_text(encoding="utf-8")
    assert "σ_e² := max_{m ∈ M_pre} Var_{W_i}[Expert_i(m) | m]" in wf
    assert "canonical Pre-Norm input frame" in wf
    assert "not an independent tunable constant" in wf
    assert "0.02/√(2L)" in wf and "No depth-dependent" in wf
    assert "0.02/√(2L)" in sk and "deferral" in sk


# ---------------------------------------------------------------------------
# A4-03 — FP32 routing frame / BF16-only AMP / local_softmax all -inf
# ---------------------------------------------------------------------------


def test_fp32_local_softmax_all_neg_inf_is_finite_zero() -> None:
    masked = torch.full((1, 4), float("-inf"), dtype=torch.float32)
    p = gating.local_softmax(masked)
    assert p.dtype == torch.float32
    assert torch.isfinite(p).all()
    assert torch.equal(p, torch.zeros_like(p))


def test_fp32_sphere_bound_vs_bf16_violation() -> None:
    torch.manual_seed(0)
    z32 = torch.randn(4096, 16, dtype=torch.float32)
    out32 = sphere.spherical_l2_normalize(z32)
    res32 = float((out32.norm(dim=-1) - 1.0).abs().max())
    assert res32 <= 3e-7, f"fp32 residual {res32!r} exceeds 3e-7 frame"
    zbf = z32.to(torch.bfloat16)
    outbf = sphere.spherical_l2_normalize(zbf)
    resbf = float((outbf.float().norm(dim=-1) - 1.0).abs().max())
    assert resbf > 3e-7, f"bf16 residual {resbf!r} unexpectedly within fp32 frame"


def test_extract_C_fp32_frame_dtype_and_residual() -> None:
    """FP32 routing-chain frame: cast BF16 stored tensors to FP32 before extract_C."""
    cfg = config.MVPConfig()
    eps32 = float(torch.finfo(torch.float32).eps)
    bound = cfg.d_c * eps32
    for seed in range(3):
        torch.manual_seed(seed)
        B, N = 2, 8
        K = torch.randn(B, cfg.H_kv, N, cfg.d_k, dtype=torch.bfloat16).float()
        V = torch.randn(B, cfg.H_kv, N, cfg.d_k, dtype=torch.bfloat16).float()
        W_K = (torch.randn(cfg.H_kv, cfg.d_k, cfg.d_c) * 0.1).to(torch.bfloat16).float()
        W_V = (torch.randn(cfg.H_kv, cfg.d_k, cfg.d_c) * 0.1).to(torch.bfloat16).float()
        b = (torch.randn(cfg.H_kv, cfg.d_c) * 0.01).to(torch.bfloat16).float()
        C = extraction.extract_C(K, V, W_K, W_V, b, H_kv=cfg.H_kv, d_c=cfg.d_c)
        assert C.dtype == torch.float32
        assert torch.isfinite(C).all()
        res = float((C.pow(2).sum(dim=-1) - 1.0).abs().max())
        assert res <= bound, (
            f"seed={seed}: squared residual {res!r} exceeds d_c*eps32={bound!r}"
        )


def test_amp_policy_and_no_scaler_in_spec_and_nan_ladder() -> None:
    assert safeguards.nan_ladder(1) == ("skip", 1.0, False)
    assert safeguards.nan_ladder(3) == ("div_lr_10", 0.1, False)
    assert safeguards.nan_ladder(10) == ("halt", 1.0, True)
    wf = _WAYFINDER.read_text(encoding="utf-8")
    sk = _SKELETON.read_text(encoding="utf-8")
    for text in (wf, sk):
        assert "BF16 AMP" in text
        assert "`GradScaler` MUST NOT be used" in text
    assert "FP16 routing is NOT supported" in wf
    assert "FP16 gating is NOT supported" in sk
    assert "torch.autocast(enabled=False)" in wf
    assert "routing-chain FP32 isolation" in wf
    assert "inference/storage" in wf and "64.25 KiB" in wf
    assert "W_proj" in wf and "FP32 master" in wf
    # Gating/loss/driver primitives are dtype-transparent; callers cast to FP32.
    assert "remain dtype-transparent" in wf
    p = torch.ones(2, 4, dtype=torch.float32)
    f = torch.ones(2, 4, dtype=torch.float32)
    out = loss.L_total(
        torch.randn(2, 4, 8), torch.zeros(2, 4, dtype=torch.long),
        f, p, torch.eye(4)[:4], phase=1, step=0, cfg=config.MVPConfig()
    )
    assert out.L_total.dtype == torch.float32
