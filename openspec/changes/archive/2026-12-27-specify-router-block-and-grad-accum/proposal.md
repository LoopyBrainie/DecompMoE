# Proposal

## Why

`spec-code-readiness-2026-12-24` A-2 桶（`A2-01`、`A2-02`、`A2-03`、`A2-04`、`A2-05`；`.audit/spec-code-readiness-2026-12-24/report.md`）指出 Attention→Router 与多步训练边界存在五处未锁定契约：`extract_C` 的 `K` 是否 pre-RoPE、Post-FFN 挂载点的 Pre-Norm 归属与 `BlockAdapter` 签名、`K`/`V` 的梯度隔离边界与空专家稀疏 dispatch、梯度累积下 `f_i`/`P_i` 与 EMA/`STEP_ORDER` 口径、多层辅助损失聚合。用户在 `.pi/loop/inbox.md`（2026-12-27 答复）对 Q-B2-1~5 全选建议选项，并追加四条契约约束；本 change 把这些决定写入 `wayfinder` 与 `decompmoe-skeleton`，并由 `contracts.py` 签名与数值测试守护。

## What Changes

- **A2-01**：`extract_C` 在训练、Prefill、Decode 均读取 **post-RoPE `K`**（KV Cache 实际存放的张量），不做 `R_t^{-1}` 旋转、不存 pre-RoPE `K` 副本；记录由此产生的 position dependence 为换取 0-HBM 与 MAC 预算的既定权衡。
- **A2-02**：写清 Pre-Norm 挂载拓扑——`m = Norm(h)`（RMSNorm，闭式 `RMSNorm(x) = γ ⊙ x / sqrt((1/d_model) · Σ_j x_j² + ε)`，`ε = 1e-6`），`x_out = h + Σ p_i · Expert_i(m)`；MoE 替换 Dense FFN 时 `Norm` 用 `ffn_norm`（`RMSNorm_2`），挂在 Dense FFN 之后时用独立 `moe_norm` 且不得共享 norm 权重；`BlockAdapter.forward_residual` 签名改为 `(x, K, V)`。
- **A2-03**：`K`/`V` 的 `.detach()` 放在路由入口 `BlockAdapter.forward_residual(x, K, V)` 而非 `extract_C` 内部，保留 `extract_C` 全可微与 `tests/test_extraction.py` 合同；稀疏 dispatch 对空专家跳过，不传空分片（避免 AdamW decoupled weight decay 幽灵漂移）。
- **A2-04**：梯度累积采用全局批加权口径（`w_b = T_b / Σ_{b'} T_{b'}`，`f̄_i = Σ_b w_b f_i^b`、`P̄_i = Σ_b w_b P_i^b`，等长特例 `w_b = 1/G`）；`STEP_ORDER` 的 `clip_grad_norm → optimizer_step → l2_norm` 与 EMA 更新每个 optimizer step 执行一次；micro-batch 循环只累积任务损失梯度与统计量，凭 A2-03 的 detached `(K, V)` 边界闭合全局 `f̄_i P̄_i` 梯度而不保留 `G` 份主干激活图。
- **A2-05**：多层 `L_lb`/`L_sep` 按层取算术平均 `(1/L) · Σ_l`，禁止跨层求和（`L = 4` 时求和产生 `4×` 等效辅助权重）。
- **代理改动**：`contracts.py` 的 `BlockAdapter` 签名、若干模块 docstring 对齐；新增数值与签名测试。

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

- `wayfinder`: `req-3`、`req-5`、`req-6`、`req-8`、`req-12`、`req-13`、`req-16`、`req-17`、`req-21`、`req-31`
- `decompmoe-skeleton`: `req-4`、`req-7`、`req-9`、`req-11`、`req-12`

## Impact

- **Affected**：`openspec/specs/wayfinder/spec.md`、`openspec/specs/decompmoe-skeleton/spec.md`、`src/decompmoe/contracts.py`（`BlockAdapter.forward_residual`）、`src/decompmoe/{gating,extraction,loss,safeguards}.py` 的 docstring、测试。
- **API**：`BlockAdapter.forward_residual(x)` → `forward_residual(x, K, V)`（仅 Protocol 签名；仓内无调用方）。
- **Not affected**：`MVPConfig`、公开符号计数（仍为 `77/78/80`，见 `decompmoe-skeleton` `req-1`）、`loss.py` 运行时行为、无新增 public symbol。
- **Evidence**：`.pi/loop/runs/2026-12-24-spec-code-readiness-2026-12-24-A-2.md`（explorer 实测）与 `.pi/loop/inbox.md`（用户 Q-B2 答复原文）。
