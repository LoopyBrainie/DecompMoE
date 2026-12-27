# Proposal

## Why

`spec-code-readiness-2026-12-24` A-4 桶（`A4-01`、`A4-02`、`A4-03`；`.audit/spec-code-readiness-2026-12-24/report.md`）指出 Expert 生命周期与混合精度存在三组规范缺口：复活的 `ExpertPool.experts[i]` 权重同步、operational `β^eff` 反解写回 `gamma` 与 AdamW state 策略缺失；`SwiGLUExpert` 初始化 `std=0.02` 与 `σ_e²` 从未定义；混合精度（BF16 专家 / FP32 路由链）与 GradScaler/AMP 边界未写入 spec。

用户在 `.pi/loop/inbox.md`（2026-12-27 答复）确认三条合并为一个 change、改名 `specify-expert-lifecycle-and-precision`，并给出四条修正（权重微扰 std=1e-4、`β^eff` 双槽 `max(1.0, 0.85·β^eff_{j*})` + Phase 2 冻结不阻断硬写、权重整张量 state 清除与 gamma 切片清零、`W_proj` BF16 只为推理/存储口径）。本 change 把这些决定写入 `wayfinder` 与 `decompmoe-skeleton`，并由代码文档与测试守护。

## What Changes

- **A4-01（Revival 闭环）**：
  - 复活事件（Phase 2 唯一激活）同步专家权重：对 `W_g/W_u/W_d` 三矩阵同规则 `W_i ← W_{j*} + ξ_W`，`ξ_W ~ N(0, (10⁻⁴)² I)`（std=1e-4 = 方差 1e-8），供体先读后写。
  - operational `β^eff` 写回：双槽 `i` 与 `j*` 同取 `τ := max(1.0, 0.85·β^eff_{j*})`；Phase 2–3 Clamp 帧反解 `γ_i = γ_{j*} = logit((τ − 0.1)/31.9)`；`gamma` 是 per-expert `(N_e,)` 向量；Phase 2 梯度通道冻结不阻断该 safeguard 硬写。
  - AdamW state：`experts[i]` 的 `W_g/W_u/W_d` 做整张量 state 清除（含 `step`）；`gamma` 若有 state 只对 `[i]`/`[j*]` 切片清零 `exp_avg`/`exp_avg_sq`（Phase 2 无 state 时为 no-op）；不抄供体 state、不动其他参数。
  - `resurrect_expert` 公共签名与返回形状不变；权重同步/gamma 反解/AdamW 清除作为 spec 的 **Hand-off note** 绑定下游训练循环；`resurrect_expert` 的 β 输入在 Phase 2 传 operational `β^eff`，返回双槽 pre-floor `0.85·β^eff_{j*}`。
- **A4-02（初始化与方差契约）**：
  - 钉 `SwiGLUExpert` 的 `W_g/W_u/W_d` 为独立 i.i.d. `N(0, 0.02²)`（std=0.02）；不做深度缩放 `0.02/√(2L)`（明文 deferral，未来改变须 supersede）。
  - 在 `req-21` 定义 `σ_e²`：`σ_e² := max_{m ∈ M_pre} Var_{W_i}[Expert_i(m) | m]`，`M_pre` 为 `Req 3` 的 Pre-Norm 输入帧（gain=1，RMS=1）；它是初始化与输入帧的派生量，不是独立调参常数。
- **A4-03（混合精度隔离）**：
  - 路由链关键算子必须在 float32 帧执行：`extract_C`（含两次 `spherical_l2_normalize` 与 einsum）、`distance.logit`、`topk_mask_with_neg_inf`/`local_softmax`、`CentroidDriver`、`L_total` 归约、`c_i`、`gamma`/`β^eff`；BF16/FP16 存储输入与 `W_proj` 在路由链计算前升到 FP32；`C_t` 返回 FP32；调用点以 `torch.autocast(enabled=False)`（或 autocast 外）隔离。
  - `req-18` 的 `W_proj` BF16 `64.25 KiB` 是推理/存储口径；训练期为 FP32 master + 路由链 FP32 计算。
  - 仅支持 BF16 AMP（专家/attention 可 BF16），不使用 `GradScaler`；FP16 路由链不支持；`req-13` NaN ladder 的 skip 步改为 `zero_grad`（去掉 `(+ AMP scaler decay)`）。
- **文档/测试代理改动**：`experts.py`/`safeguards.py`/`extraction.py`/`gating.py`/`loss.py` docstring 同步；新增 `tests/test_expert_lifecycle_and_precision_contract.py`，更新 `tests/test_experts.py`、`tests/test_sphere.py`（FP32 路由帧说明）、`tests/test_gating.py`/`tests/test_safeguards.py` 必要注释；无新 public symbol（公开面计数不变）。

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

- `wayfinder`: `req-5`、`req-7`、`req-8`、`req-9`、`req-12`、`req-13`、`req-14`、`req-18`、`req-21`、`req-24`、`req-28`、`req-32`
- `decompmoe-skeleton`: `req-7`、`req-9`、`req-10`、`req-12`、`req-19`、`req-20`

## Impact

- **Affected**：`openspec/specs/wayfinder/spec.md`、`openspec/specs/decompmoe-skeleton/spec.md`、`src/decompmoe/{experts,safeguards,extraction,gating,loss}.py`（仅 docstring/注释，不改行为）、`tests/test_expert_lifecycle_and_precision_contract.py`（新增）、`tests/test_experts.py`、`tests/test_sphere.py`、`tests/test_gating.py`、`tests/test_safeguards.py`。
- **API**：`resurrect_expert` 签名 `(i, j_star, β_per_expert, c_centroids, cfg, *, eps_std=0.05)` 不变；`SwiGLUExpert`/`ExpertPool`/`extract_C`/`local_softmax`/`L_total` 签名与行为不变；无新 public symbol（公开面计数 `77/78/80` 不变）。
- **Not affected**：`MVPConfig` 字段集、`beta_effective`/`inverse_temperature` 数值、`CentroidDriver` 更新规则、`phase_step_frozen_names` 返回集、`A4-02` 深度缩放（deferral）、FP16 AMP 路径（不支持）。
- **Evidence**：`.pi/loop/runs/2026-12-27-spec-code-readiness-2026-12-24-A-4.md`（explorer 实测）与 `.pi/loop/inbox.md`（用户 2026-12-27 答复原文）。
