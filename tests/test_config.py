"""Tests for `decompmoe.config`: MVPConfig + compute_total_and_active + flops_per_token.

ST-01 / Req 1, 2, 11, 19 (form factor / FLOPs parity).

These tests are written FIRST (TDD Red) — they intentionally fail at import time
because `decompmoe.config` does not exist yet. The GREEN step implements the
module to make these pass.
"""

from __future__ import annotations

import dataclasses

import pytest

import decompmoe
from decompmoe import config

# ---------------------------------------------------------------------------
# MVPConfig field defaults (Req 11: 4070 MVP hyperparameters)
# ---------------------------------------------------------------------------


def test_mvp_locked_constants() -> None:
    """MVPConfig() must return the locked 4070 MVP hyperparameter set."""
    cfg = config.MVPConfig()
    assert cfg.d_model == 1024, f"actual={cfg.d_model!r}"
    assert cfg.N_e == 16, f"actual={cfg.N_e!r}"
    assert cfg.k == 2, f"actual={cfg.k!r}"
    assert cfg.d_ffn == 2048, f"actual={cfg.d_ffn!r}"
    assert cfg.L == 4, f"actual={cfg.L!r}"
    # Extended geometry constants required by extraction/distance
    assert cfg.d_ffn_dense == 4096, f"actual={cfg.d_ffn_dense!r}"
    assert cfg.d_c == 16, f"actual={cfg.d_c!r}"
    assert cfg.H_kv == 8, f"actual={cfg.H_kv!r}"
    assert cfg.d_k == 128, f"actual={cfg.d_k!r}"


def test_mvp_field_set_is_exactly_the_geometric_constants_plus_beta_initial() -> None:
    """`MVPConfig` carries exactly the geometric constants plus `beta_initial`.

    Spec: decompmoe-skeleton Req 21 "Frozen MVP Hyperparameter Set — D1
    Geometric-Only Fields", Scenario "MVPConfig field set is exactly the
    geometric constants plus β_initial": the field-name set must equal
    exactly the 11 names below, and "`β_min` and `β_max` are NOT MVPConfig
    fields" — they live as `Final[float]` in `decompmoe/beta.py`.

    The Scenario prescribes the enumeration form, so this test uses it:
    `[f.name for f in dataclasses.fields(MVPConfig)]`. The previous guard
    was a single-name blacklist, which is weaker in two ways: it admitted
    every OTHER field (adding the spec-forbidden `beta_max` kept the whole
    suite green), and being a substring test over the field-name mapping it
    did not even reject the field name `centroids` that it was written to
    exclude. Exact set equality subsumes both.
    """
    names = {f.name for f in dataclasses.fields(config.MVPConfig)}
    assert names == {
        "d_model",
        "N_e",
        "k",
        "d_ffn",
        "L",
        "d_ffn_dense",
        "d_c",
        "H_kv",
        "d_k",
        "beta_initial",
        "vocab_size",
    }, f"actual={sorted(names)}"


def test_mvp_is_frozen() -> None:
    """Mutating any field of MVPConfig must raise FrozenInstanceError."""
    cfg = config.MVPConfig()
    with pytest.raises(dataclasses.FrozenInstanceError):
        cfg.d_model = 2048  # type: ignore[misc]  # ty: ignore[invalid-assignment]
    with pytest.raises(dataclasses.FrozenInstanceError):
        cfg.N_e = 32  # type: ignore[misc]  # ty: ignore[invalid-assignment]


# ---------------------------------------------------------------------------
# Total / active parameter estimator (Req 11: 452M / 100M)
# ---------------------------------------------------------------------------


def test_total_param_estimate() -> None:
    """compute_total_and_active returns the spec EXACT totals.

    Spec: wayfinder "4070 MVP Hyperparameter Set", Scenario
    "Closed-form parameter totals": total ≈ 452_329_984,
    active ≈ 100_008_448, P_router/layer ≈ 32_896 (the router term
    previously misclassified as rounding), all guarded via
    `pytest.approx(value, abs=...)`（浮点闭式）或精确 `==`（整数闭式）per §6 第 8 条.
    """
    cfg = config.MVPConfig()
    total, active = config.compute_total_and_active(cfg)

    assert total == 452_329_984, f"actual={total}"
    assert active == 100_008_448, f"actual={active}"
    # Router per layer: H_kv · (2·d_k·d_c + d_c) = 8 · (2·128·16 + 16) = 32_896
    router_per_layer = config._router_params_per_layer(cfg)
    assert router_per_layer == 32_896, f"actual={router_per_layer}"


def test_flops_per_layer_exact_33554432() -> None:
    """Per-layer MoE FLOPs == 33_554_432 exact.

    Spec: wayfinder "4070 MVP Hyperparameter Set", Scenario
    "Closed-form parameter totals": L × (4·2·d_model² + k·3·2·d_model·d_ffn)
    with SwiGLU counting 3 matrices (g, u, d).
    """
    cfg = config.MVPConfig()
    per_layer = 4 * 2 * cfg.d_model**2 + cfg.k * 3 * 2 * cfg.d_model * cfg.d_ffn
    flops_actual = config.flops_per_token(cfg, "MOE")

    # 结构恒等: 实现输出 == 闭式 L × per_layer
    assert flops_actual == cfg.L * per_layer, (
        f"impl={flops_actual} vs closed={cfg.L * per_layer}"
    )
    # 闭式锚: per_layer 变量 == 2^25 (SwiGLU 3-matrix closed form)
    assert per_layer == 33_554_432, f"actual={per_layer}"
    # 实现直钉常量: 实现输出 == 134_217_728 = 4 × 2^25 (MoE active forward FLOPs/token)
    assert flops_actual == 134_217_728, f"actual={flops_actual}"


def test_flops_total_exact_134217728() -> None:
    """Total MoE active FLOPs per token == 134_217_728 exact (spec closed form)."""
    flops_actual = config.flops_per_token(config.MVPConfig(), "MOE")
    assert flops_actual == 134_217_728, f"actual={flops_actual}"


def test_flops_routing_closed_form_66048() -> None:
    """`wayfinder Req 19 Six Baseline Set On 4070 MVP (#req-19)`: `FLOPs_Routing^(l) = 4·d_c·H_kv·d_k + 2·N_e·d_c == 66_048` per layer.

    Integer closed form → bare `==` per `governance/spec.md` req-gov-1 §1
    (never `pytest.approx(..., abs=0)`, whose `rel=1e-12` default would scale
    with magnitude and defeat the 钉值零容差 intent).

    These spec literals previously had NO guarding test at all.
    """
    cfg = config.MVPConfig()
    H_kv, d_k, d_c, N_e = cfg.H_kv, cfg.d_k, cfg.d_c, cfg.N_e
    projection = 4 * d_c * H_kv * d_k  # 65_536
    gating = 2 * N_e * d_c  # 512
    flops_routing = projection + gating
    assert projection == 65_536, f"actual={projection}"
    assert gating == 512, f"actual={gating}"
    assert flops_routing == 66_048, f"actual={flops_routing}"
    # L = 4 layers → 264_192 FLOPs/token (integer closed form → bare ==).
    assert cfg.L * flops_routing == 264_192, f"actual={cfg.L * flops_routing}"


def test_flops_routing_ratio_within_allowance() -> None:
    """wayfinder Req 19 Six Baseline Set On 4070 MVP (`#req-19`): routing ratio ≈ 0.001968 → ≈ 0.20%, within the 0.3% allowance.

    Float closed form (involves division) → `pytest.approx(abs=...)` per
    `governance/spec.md` req-gov-1 §2.
    """
    cfg = config.MVPConfig()
    flops_routing = 4 * cfg.d_c * cfg.H_kv * cfg.d_k + 2 * cfg.N_e * cfg.d_c
    core = 33_554_432  # FLOPs_MoE,core^(l) per `wayfinder Req 19 Six Baseline Set On 4070 MVP (#req-19)`
    ratio = flops_routing / core
    assert ratio == pytest.approx(0.001968, abs=1e-6), f"actual={ratio}"
    assert ratio == pytest.approx(0.0020, abs=1e-4), f"actual={ratio} (≈0.20%)"
    assert ratio < 0.003, f"actual={ratio} exceeds the 0.3% allowance"


def test_flops_routing_cross_req_net_delta_288() -> None:
    """Spec Req 19 cross-req note: net `+288 FLOPs = 66_336 − 66_048` ≈ 0.436%.

    Guards the cross-req consistency claim between Req 19's `FLOPs_Routing`
    and Req 17's `extract_C` accounting (66_336 − 66_048 = 288).

    CHANGED by `2026-10-02-audit-a2-errata-and-spec-math-fixes`: this test used
    to pin `+32 FLOPs` (66_080 − 66_048) with the decomposition
    `128 bias + 144 two-L2`, because Req 17's closed form omitted the step-(3)
    cross-head mean. The spec now states that term, so the net is 288.

    DENOMINATOR: `288 / 66_048 ≈ 0.436%` is the ratio against `FLOPs_Routing`
    and is NOT the `0.3%` allowance — that allowance is denominated in the
    active-core slice (`66_336 / 33_554_432 ≈ 0.1977%`, guarded separately by
    `test_flops_routing_ratio_within_allowance` and by
    `test_complexity_budget` in test_extraction.py). The old wording conflated
    the two denominators, which is what made `+32` read as "well under".
    """
    cfg = config.MVPConfig()
    projection = 4 * cfg.d_c * cfg.H_kv * cfg.d_k
    # 128 = bias H_kv·d_c; 144 = the two L2 steps (per-head H_kv·d_c = 128 plus
    # final d_c = 16); 128 = the step-(3) cross-head mean with its 1/H_kv
    # factor, all three per decompmoe-skeleton spec.md req-7. Kept as spec
    # literals, not derived, so a change to that decomposition turns this red.
    macs_bias_l2_mean = 128 + 144 + 128
    extract_c_flops = projection + macs_bias_l2_mean * 2
    flops_routing = projection + 2 * cfg.N_e * cfg.d_c
    net_delta = extract_c_flops - flops_routing
    assert extract_c_flops == 66_336, f"actual={extract_c_flops}"
    assert net_delta == 288, f"actual={net_delta}"
    assert net_delta / flops_routing == pytest.approx(0.004360, abs=1e-6), (
        f"actual={net_delta / flops_routing} (≈0.436% of FLOPs_Routing)"
    )


def test_active_flops_parity() -> None:
    """flops_per_token(MOE_MVP) must equal flops_per_token(DENSE_4096) within the agreed accounting."""
    cfg = config.MVPConfig()
    moe_flops = config.flops_per_token(cfg, arch="MOE")
    dense_flops = config.flops_per_token(cfg, arch="DENSE")

    # Strict parity per Req 11 / Req 19
    assert moe_flops == dense_flops, (
        f"MoE active FLOPs ({moe_flops}) must equal Dense 4096 FLOPs ({dense_flops})"
    )


# ---------------------------------------------------------------------------
# Package-level canonical name (Req 1: Naming And Alias Convention)
# ---------------------------------------------------------------------------


def test_canonical_name() -> None:
    """`decompmoe.__canonical_name__` must be the literal string "DecompMoE"."""
    assert decompmoe.__canonical_name__ == "DecompMoE"


def test_alias_adopted() -> None:
    """`decompmoe.__alias__` must be the literal string "GeoMoE" for documentation continuity."""
    assert decompmoe.__alias__ == "GeoMoE"


def test_geomee_not_used_as_code_identifier() -> None:
    """`GeoMoE` MUST appear only as string literal/docstring, never as a Python identifier.

    Principle guard (NAR-1 wording: "The alias MUST appear only in design prose and
    never as a code identifier."). Source-tree audit uses `ast.walk` to enumerate
    every Name / FunctionDef.name / ClassDef.name / Attribute.attr in
    `src/decompmoe/**/*.py` EXCLUDING `__init__.py` (the latter legitimately
    exposes `__alias__ = "GeoMoE"` as a public string constant). Any identifier
    named `GeoMoE` or starting with `GeoMoE` in any other module violates the
    principle.

    This is review-based enforcement (no runtime regression risk because the
    implementation never imports `GeoMoE` as a symbol), but it guards against
    accidental future drift such as `class GeoMoEFoo` or `def GeoMoE_bar()`.
    """
    import ast
    import pathlib

    pkg_root = pathlib.Path(decompmoe.__file__).resolve().parent
    violations: list[tuple[str, int, str]] = []

    for py_path in sorted(pkg_root.glob("**/*.py")):
        if py_path.name == "__init__.py":
            # `__init__.py` is the single canonical home for `__alias__ = "GeoMoE"`
            # and the alias docstring; skip it.
            continue
        try:
            tree = ast.parse(py_path.read_text(encoding="utf-8"))
        except SyntaxError:
            # Don't mask unrelated syntax errors with this principle guard.
            continue
        for node in ast.walk(tree):
            ident: str | None = None
            kind: str | None = None
            if isinstance(node, ast.Name) and node.id.startswith("GeoMoE"):
                ident, kind = node.id, "Name"
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name.startswith("GeoMoE"):
                ident, kind = node.name, type(node).__name__
            elif isinstance(node, ast.Attribute) and node.attr.startswith("GeoMoE"):
                ident, kind = node.attr, "Attribute"
            if ident is not None:
                violations.append((str(py_path.relative_to(pkg_root.parent)), node.lineno, f"{kind}={ident}"))  # ty: ignore[missing-attribute]

    assert not violations, (
        "GeoMoE must not appear as a Python identifier outside `__init__.py`. "
        "Per NAR-1 wording: 'The alias MUST appear only in design prose and never "
        "as a code identifier.' Violations:\n"
        + "\n".join(f"  {p}:L{ln} {kind}" for p, ln, kind in violations)
    )
# ---------------------------------------------------------------------------
# W^O exclusion reconciled with the 4·d_model² closed form, and the
# weight-tying counterfactual as a closed form.
# (change 2026-10-02-audit-a2-errata-and-spec-math-fixes; F4 / F5)
#
# `compute_total_and_active` is guarded by `test_total_param_estimate` above.
# These two tests pin the COUNTERFACTUALS that the spec now states, so a future
# edit that re-introduces an inconsistent term turns them red:
#   - Req 11's exclusion list used to contain `W^O`, which cannot be reconciled
#     with `P_attn/layer = 4·d_model² (Q/K/V/O)` and `total == 452_329_984`
#     inside the same Requirement;
#   - the tying prose said "≈ 484 M" while the closed form gives 485_097_984.
# ---------------------------------------------------------------------------


def test_param_estimate_WO_exclusion_counterfactual() -> None:
    """`W^O` is INCLUDED; excluding it would give 448_135_680 (−0.9273%)."""
    d_model = 1024
    L = 4
    total = 452_329_984

    per_layer_attn = 4 * d_model * d_model
    assert per_layer_attn == 4_194_304, f"actual={per_layer_attn}"
    assert per_layer_attn == L * d_model * d_model, (
        f"actual={per_layer_attn} vs {L}*{d_model}*{d_model}="
        f"{L * d_model * d_model}; excluding W^O per layer would be "
        f"3·{d_model}²={3 * d_model * d_model}"
    )

    # the counterfactual the spec now spells out
    excluded_total = total - L * d_model * d_model
    assert excluded_total == 448_135_680, f"actual={excluded_total}"
    assert (total - excluded_total) == 4_194_304, f"actual={total - excluded_total}"
    assert (total - excluded_total) / total == pytest.approx(0.009273, abs=1e-6), (
        f"actual={(total - excluded_total) / total}; excluding W^O would "
        f"undercount by 0.9273%, and the closed form is not that value"
    )

    # and the estimator itself must still be on the closed-form side
    assert config.compute_total_and_active(config.MVPConfig())[0] == total, (
        "the implementation stands on the closed-form side, so the exclusion "
        "sentence was the isolated error"
    )


def test_param_estimate_weight_tying_counterfactual() -> None:
    """No-tying total is 485_097_984 (≈ 485.1 M), not the prose "≈ 484 M"."""
    V = 32_000
    d_model = 1024
    tied = 452_329_984

    no_tying = tied + V * d_model
    assert no_tying == 485_097_984, f"actual={no_tying}"
    assert no_tying / 1e6 == pytest.approx(485.1, abs=0.05), (
        f"actual={no_tying / 1e6} M; the spec's closed form rounds to ≈485.1 M, "
        f"so the old prose '≈ 484 M' understated it by 0.23%"
    )
    assert (no_tying - tied) / tied == pytest.approx(0.0724, abs=1e-4), (
        f"actual={(no_tying - tied) / tied}; the embedding is +V·d_model"
    )
# ---------------------------------------------------------------------------
# Req 18 residency figures, as closed forms, with a drift guard
# (change 2026-10-02-audit-a2-errata-and-spec-math-fixes; F7)
#
# The Requirement claimed `W_proj ≈ 64 KB` and `activations ≈ 4 KB total` with
# NO test pinning either, so a silent drift in H_kv / d_k / d_c would have
# invalidated both L2/SRAM residency promises without turning anything red. The
# spec now states the closed forms, and the tensor set is corrected: the
# literally-listed `{z, ẑ, z̄, C}` sums to at most 1_600 B and does NOT account
# for 4 KB — only the per-head K/V workspace `H_kv·d_k·4 B = 4_096 B` is.
#
# The drift guard below is the part that was missing entirely before.
# ---------------------------------------------------------------------------


def test_routing_residency_closed_forms() -> None:
    """`W_proj` = 65_792 B (64.25 KiB); per-head K/V workspace = 4_096 B."""
    cfg = config.MVPConfig()
    H_kv, d_k, d_c = cfg.H_kv, cfg.d_k, cfg.d_c

    w_proj_params = H_kv * (2 * d_k * d_c) + H_kv * d_c
    assert w_proj_params == 32_896, f"actual={w_proj_params}"
    # BF16 = 2 B/param
    w_proj_bf16 = w_proj_params * 2
    assert w_proj_bf16 == 65_792, f"actual={w_proj_bf16}"
    assert w_proj_bf16 / 1024 == pytest.approx(64.25, abs=1e-9), (
        f"actual={w_proj_bf16 / 1024} KiB; the spec's '≈ 64 KiB' is this value"
    )

    # the literal tensor set: z/zhat/zbar are per-head, C is post-mean
    per_head = H_kv * d_c * 4
    assert per_head == 512, f"actual={per_head}"
    assert 3 * per_head + d_c * 4 == 1_600, (
        f"actual={3 * per_head + d_c * 4}; the four listed tensors reach at most "
        f"1_600 B, which is why they cannot be the source of the 4 KB figure"
    )

    # the per-head K/V workspace IS exactly 4 KB
    workspace = H_kv * d_k * 4
    assert workspace == 4_096, f"actual={workspace}"
    assert workspace / 1024 == pytest.approx(4.0, abs=1e-12), (
        f"actual={workspace / 1024} KiB"
    )


def test_routing_residency_drift_guard() -> None:
    """`H_kv` / `d_k` / `d_c` MUST NOT drift: both residency figures depend on them.

    This is the assertion whose absence the audit flagged — previously nothing
    tied the Req 18 numbers to the MVP constants, so changing `d_c` alone would
    leave the 64 KiB / 4 KiB claims silently wrong.
    """
    cfg = config.MVPConfig()
    assert cfg.H_kv == 8, f"actual={cfg.H_kv!r}; " + (f"H_kv={cfg.H_kv}")
    assert cfg.d_k == 128, f"actual={cfg.d_k!r}; " + (f"d_k={cfg.d_k}")
    assert cfg.d_c == 16, f"actual={cfg.d_c!r}; " + (f"d_c={cfg.d_c}")
    assert (cfg.H_kv, cfg.d_k, cfg.d_c) == (8, 128, 16), (
        f"actual=({cfg.H_kv}, {cfg.d_k}, {cfg.d_c}); the Req 18 residency "
        f"closed forms 65_792 B and 4_096 B are only valid at (8, 128, 16)"
    )


# ---------------------------------------------------------------------------
# C-5: parameterized configuration-family verification of the d_c / H_kv / d_k
# scaling laws (review 2026-10-03 §C-5, `reviews` A-2 桶).
#
# Every closed form above is verified at the single `MVPConfig()` point only,
# so a formula that merely coincides with the closed form at MVP — or a
# hard-coded constant — would stay green. The family below varies each of the
# three variables independently around MVP and re-checks the closed forms
# against INDEPENDENT LITERALS (hand-computed from the spec closed forms, not
# recomputed from the implementation) at every point
# (`wayfinder Req 18 Hardware And Kernel Friendliness (#req-18)`,
# `Req 19 Six Baseline Set On 4070 MVP (#req-19)`).
# ---------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class _C5Point:
    """One (d_c, H_kv, d_k) configuration with its hand-computed spec literals.

    `attn_params` is the general GQA attention form
    `2·d_model² + 2·d_model·(H_kv·d_k)` (req-11 assumption 2), which equals
    `4·d_model²` when `H_kv·d_k = d_model`.
    """

    d_c: int
    H_kv: int
    d_k: int
    p_router: int  # H_kv·(2·d_k·d_c + d_c) — req-11 / req-18 W_proj params
    w_proj_bf16: int  # 2 B/param × P_router — req-18 BF16 bytes
    workspace: int  # H_kv·d_k·4 B (fp32) — req-18 per-head K/V workspace
    four_tensors: int  # 3·(H_kv·d_c·4) + d_c·4 — req-18 z/ẑ/z̄/C bytes
    flops_routing: int  # 4·d_c·H_kv·d_k + 2·N_e·d_c — req-19 FLOPs_Routing^(l)
    attn_params: int  # 2·d_model² + 2·d_model·(H_kv·d_k) — req-11 attention/layer


_C5_FAMILY = (
    pytest.param(
        _C5Point(16, 8, 128, 32_896, 65_792, 4_096, 1_600, 66_048, 4_194_304), id="MVP"
    ),
    pytest.param(
        _C5Point(8, 8, 128, 16_448, 32_896, 4_096, 800, 33_024, 4_194_304),
        id="d_c-halved",
    ),
    pytest.param(
        _C5Point(32, 8, 128, 65_792, 131_584, 4_096, 3_200, 132_096, 4_194_304),
        id="d_c-doubled",
    ),
    pytest.param(
        _C5Point(16, 4, 128, 16_448, 32_896, 2_048, 832, 33_280, 3_145_728),
        id="H_kv-halved",
    ),
    pytest.param(
        _C5Point(16, 16, 128, 65_792, 131_584, 8_192, 3_136, 131_584, 6_291_456),
        id="H_kv-doubled",
    ),
    pytest.param(
        _C5Point(16, 8, 64, 16_512, 33_024, 2_048, 1_600, 33_280, 3_145_728),
        id="d_k-halved",
    ),
    pytest.param(
        _C5Point(16, 8, 256, 65_664, 131_328, 8_192, 1_600, 131_584, 6_291_456),
        id="d_k-doubled",
    ),
)


@pytest.mark.parametrize("pt", _C5_FAMILY)
def test_router_params_scaling_law_family(pt: _C5Point) -> None:
    """`P_router/layer = H_kv·(2·d_k·d_c + d_c)` == independent literal at every family point.

    Family counterpart of `test_total_param_estimate`, which pins only the MVP
    point `32_896`.
    """
    cfg = config.MVPConfig(d_c=pt.d_c, H_kv=pt.H_kv, d_k=pt.d_k)
    actual = config._router_params_per_layer(cfg)
    assert actual == pt.p_router, f"actual={actual}; expected={pt.p_router}"


def test_router_params_scaling_laws() -> None:
    """`P_router` scaling laws from the literal family table.

    - `d_c` doubled → `P_router` doubled (each term carries `d_c` linearly):
      `32_896` → `65_792`;
    - `H_kv` doubled → `P_router` doubled (outer factor): `32_896` → `65_792`;
    - `d_k` doubled → grows by exactly `2·H_kv·d_c·d_k = 32_768`:
      `32_896` → `65_664`.
    """
    base = config.MVPConfig()
    base_router = config._router_params_per_layer(base)
    assert base_router == 32_896, f"actual={base_router}"

    d_c_doubled = dataclasses.replace(base, d_c=2 * base.d_c)
    assert config._router_params_per_layer(d_c_doubled) == 65_792, (
        f"actual={config._router_params_per_layer(d_c_doubled)}; expected=65_792"
    )

    h_kv_doubled = dataclasses.replace(base, H_kv=2 * base.H_kv)
    assert config._router_params_per_layer(h_kv_doubled) == 65_792, (
        f"actual={config._router_params_per_layer(h_kv_doubled)}; expected=65_792"
    )

    d_k_doubled = dataclasses.replace(base, d_k=2 * base.d_k)
    assert config._router_params_per_layer(d_k_doubled) - base_router == 32_768, (
        f"actual={config._router_params_per_layer(d_k_doubled) - base_router}; "
        f"expected=32_768"
    )


@pytest.mark.parametrize("pt", _C5_FAMILY)
def test_residency_closed_forms_scaling_law_family(pt: _C5Point) -> None:
    """Req 18 residency closed forms == independent literals at every family point.

    `W_proj = H_kv·(2·d_k·d_c) + H_kv·d_c` params → BF16 `2 B/param`;
    per-head K/V workspace `H_kv·d_k·4 B` (fp32);
    four listed tensors `3·(H_kv·d_c·4) + d_c·4`.
    """
    cfg = config.MVPConfig(d_c=pt.d_c, H_kv=pt.H_kv, d_k=pt.d_k)
    w_proj_params = config._router_params_per_layer(cfg)
    assert w_proj_params == pt.p_router, (
        f"actual={w_proj_params}; expected={pt.p_router}"
    )
    assert 2 * w_proj_params == pt.w_proj_bf16, (
        f"actual={2 * w_proj_params}; expected={pt.w_proj_bf16}"
    )
    workspace_bytes = 4 * cfg.H_kv * cfg.d_k
    assert workspace_bytes == pt.workspace, (
        f"actual={workspace_bytes}; expected={pt.workspace}"
    )
    four_tensor_bytes = 3 * (cfg.H_kv * cfg.d_c * 4) + cfg.d_c * 4
    assert four_tensor_bytes == pt.four_tensors, (
        f"actual={four_tensor_bytes}; expected={pt.four_tensors}"
    )


@pytest.mark.parametrize("pt", _C5_FAMILY)
def test_routing_flops_closed_form_family(pt: _C5Point) -> None:
    """Req 19 `FLOPs_Routing^(l) = 4·d_c·H_kv·d_k + 2·N_e·d_c` == independent literal."""
    cfg = config.MVPConfig(d_c=pt.d_c, H_kv=pt.H_kv, d_k=pt.d_k)
    flops_routing = 4 * cfg.d_c * cfg.H_kv * cfg.d_k + 2 * cfg.N_e * cfg.d_c
    assert flops_routing == pt.flops_routing, (
        f"actual={flops_routing}; expected={pt.flops_routing}"
    )


def test_routing_flops_scaling_laws() -> None:
    """`FLOPs_Routing` scaling laws from the literal family table.

    `d_c` doubled → `FLOPs_Routing` doubled (`66_048` → `132_096`); `H_kv` or
    `d_k` doubled → only the projection term `4·d_c·H_kv·d_k = 65_536` moves
    (`66_048` → `131_584`).
    """
    base = config.MVPConfig()
    base_flops = 4 * base.d_c * base.H_kv * base.d_k + 2 * base.N_e * base.d_c
    assert base_flops == 66_048, f"actual={base_flops}"

    d_c_doubled = dataclasses.replace(base, d_c=2 * base.d_c)
    assert (
        4 * d_c_doubled.d_c * d_c_doubled.H_kv * d_c_doubled.d_k
        + 2 * d_c_doubled.N_e * d_c_doubled.d_c
        == 132_096
    )

    projection_term = 4 * base.d_c * base.H_kv * base.d_k
    assert projection_term == 65_536, f"actual={projection_term}"
    h_kv_doubled = dataclasses.replace(base, H_kv=2 * base.H_kv)
    assert (
        4 * h_kv_doubled.d_c * h_kv_doubled.H_kv * h_kv_doubled.d_k
        + 2 * h_kv_doubled.N_e * h_kv_doubled.d_c
        - base_flops
        == projection_term
    )
    d_k_doubled = dataclasses.replace(base, d_k=2 * base.d_k)
    assert (
        4 * d_k_doubled.d_c * d_k_doubled.H_kv * d_k_doubled.d_k
        + 2 * d_k_doubled.N_e * d_k_doubled.d_c
        - base_flops
        == projection_term
    )


@pytest.mark.parametrize("pt", _C5_FAMILY)
def test_active_core_flops_is_invariant_to_routing_dims(pt: _C5Point) -> None:
    """Active-core FLOPs (Req 19) exclude the routing dims — `d_c`/`H_kv`/`d_k` must not move them."""
    cfg = config.MVPConfig(d_c=pt.d_c, H_kv=pt.H_kv, d_k=pt.d_k)
    for arch in ("MOE", "DENSE"):
        assert config.flops_per_token(cfg, arch) == 134_217_728, (
            f"arch={arch}, actual={config.flops_per_token(cfg, arch)}"
        )


@pytest.mark.parametrize("pt", _C5_FAMILY)
def test_attention_params_scaling_law_family(pt: _C5Point) -> None:
    """Req 11 assumption 2: `P_attn/layer = 2·d_model² + 2·d_model·(H_kv·d_k)` == literal.

    At `H_kv·d_k = d_model` (MVP) this reduces to `4·d_model² = 4_194_304`;
    the true-GQA family points (`H_kv·d_k = 512`) use `3_145_728`.
    """
    cfg = config.MVPConfig(d_c=pt.d_c, H_kv=pt.H_kv, d_k=pt.d_k)
    actual = config._attention_params_per_layer(cfg)
    assert actual == pt.attn_params, f"actual={actual}; expected={pt.attn_params}"


@pytest.mark.parametrize("pt", _C5_FAMILY)
def test_total_and_active_closed_form_family(pt: _C5Point) -> None:
    """`compute_total_and_active` closed forms across the whole family."""
    cfg = config.MVPConfig(d_c=pt.d_c, H_kv=pt.H_kv, d_k=pt.d_k)
    embedding = 32_768_000
    expert = 6_291_456
    total, active = config.compute_total_and_active(cfg)
    expected_total = embedding + 4 * (pt.attn_params + 16 * expert + pt.p_router)
    expected_active = embedding + 4 * (pt.attn_params + 2 * expert + pt.p_router)
    assert total == expected_total, f"actual={total}; expected={expected_total}"
    assert active == expected_active, f"actual={active}; expected={expected_active}"
def test_req11_param_closed_form_intermediate_terms() -> None:
    """req-11 intermediate integer terms of the parameter closed form (AC-83).

    `P_emb = 32_768_000`, `P_attn/layer = 4_194_304`, `P_expert = 6_291_456`,
    `P_router/layer = 32_896` — each pinned as an independent literal.
    """
    cfg = config.MVPConfig()
    assert cfg.vocab_size * cfg.d_model == 32_768_000, (
        f"actual={cfg.vocab_size * cfg.d_model}"
    )
    assert config._attention_params_per_layer(cfg) == 4_194_304, (
        f"actual={config._attention_params_per_layer(cfg)}"
    )
    assert 3 * cfg.d_model * cfg.d_ffn == 6_291_456, (
        f"actual={3 * cfg.d_model * cfg.d_ffn}"
    )
    assert config._router_params_per_layer(cfg) == 32_896, (
        f"actual={config._router_params_per_layer(cfg)}"
    )
