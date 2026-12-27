## Context

`spec-code-readiness-2026-12-24` A-2 桶在 HEAD `5fcdf8b` 逐条复验（见 `.pi/loop/runs/2026-12-24-spec-code-readiness-2026-12-24-A-2.md`）：`A2-01`..`A2-05` 的事实全部成立，但都是「spec 未写、仓内无实现可反推」的设计取舍。`GeometricRouter` / `BlockAdapter` 是 `contracts.py` 的 Protocol 空壳，`src/` 无 attention/RoPE/RMSNorm 实现，`loss.py` 只接受单层 `c_centroids`。用户对 Q-B2-1~5 全选建议项（不拆 change，单 change `specify-router-block-and-grad-accum`），并追加四条契约约束。

## Decisions

### D1 — A2-01：`extract_C` 的 `K` 锁定为 post-RoPE（训练 / Prefill / Decode 一致）

- `wayfinder` `Req 5`（`#req-5`）：`k_t^{l,h}` 明确为 post-RoPE key `k_t^{post} = R_t · k_t^{pre}`，即 KV Cache 实际存的值；禁止 `R_t^{-1}` 逆旋转、禁止另存 pre-RoPE 副本。位置相关性是换取 `0 bytes` 额外 HBM 与 `33_168 MACs` 预算的既定权衡。
- `wayfinder` `Req 16` / `Req 17` 同步同一输入帧；Decode 直接吃缓存 post-RoPE `K`，无额外 HBM。
- `decompmoe-skeleton` `Req 7` 的 `K` 参数注明为 post-RoPE key。

### D2 — A2-02：Pre-Norm 挂载拓扑 + `BlockAdapter.forward_residual(x, K, V)`

- `wayfinder` `Req 3` 新增 Pre-Norm 归属：`h` 为路由链挂载点的残差流，`m = Norm(h)`，`x_out = h + Σ_{i ∈ I_k} p_i · Expert_i(m)`；`Norm` 是 RMSNorm，闭式 `RMSNorm(x) = γ ⊙ x / sqrt((1/d_model) · Σ_j x_j² + ε)`，`ε = 1e-6`，`γ ∈ R^{d_model}` 为其 per-channel gain。
  - 若 MoE 路由链**替换** Dense FFN 子层：`Norm` 使用该 block 既有的 FFN pre-norm `ffn_norm`（`RMSNorm_2`）；
  - 若路由链**挂在** Dense FFN 子层之后：`Norm` 必须使用独立的 `moe_norm`（有自己的 `γ`），**不得**与 Dense FFN 的 norm 共享权重；此时 `h` 是 Dense FFN 残差相加之后的残差流。
  - norm gain 属 block 级 LayerNorm gain，仍在 `Req 11` 参数估计假设 4 的排除项内（不改参数计数）。
- `wayfinder` `Req 8` / `Req 21` / `Req 31` 与 `decompmoe-skeleton` `Req 9` 的前向公式同步为 `x_out = h + Σ p_i · Expert_i(m)`。
- `src/decompmoe/contracts.py::BlockAdapter.forward_residual` 签名改为 `(self, x: Tensor, K: Tensor, V: Tensor) -> Tensor`；docstring 说明 `K` 为 post-RoPE key、`x` 为残差流 `h`。`gating.py` 注释同步。

### D3 — A2-03：detach 边界在路由入口 + 空专家跳过

- `extract_C` 保持全可微：**不得**在函数内对 `K`/`V` 调 `.detach()`（既有 `tests/test_extraction.py` 与 `No STE in forward or backward` Scenario 原样保留）。
- `K.detach(), V.detach()` 在**路由入口**完成：`BlockAdapter.forward_residual(x, K, V)` 在调用 `extract_C` 前 detach。于是 `L_lb`/`L_sep` 的梯度到达 `(c_i, β_i, proj_W_K, proj_W_V, proj_b)`（`Req 14`；router 低秩投影，与 attention 的 `W^Q, W^K, W^V, W^O` 区分）但不进入 attention 的 `K`/`V` 与投影权重。
- 稀疏 dispatch：某专家在本 batch 无分配到 token（空分片）时**跳过**该专家调用，使参数保持 `grad is None`；禁止传空分片产生全零 `grad` 张量——AdamW 的 decoupled weight decay 对 `param.grad is not None` 恒生效，零梯度仍会造成权重漂移（隔离实测 `4.357e-05` vs `grad is None` 的 `0.0`）。
- 落点：`wayfinder` `Req 6`（detach 边界 + 新 Scenario）、`Req 8`（空专家 dispatch + 新 Scenario）；`decompmoe-skeleton` `Req 4`（`BlockAdapter` 签名 + 路由入口 detach + route 稀疏语义）、`Req 7`（`extract_C` 不 detach）、`Req 9`（空专家跳过）；`contracts.py` / `extraction.py` docstring。detach 的入口只落在 `BlockAdapter.forward_residual(x, K, V)`（`GeometricRouter` 的 `extract_C` / `gating_logits` / `route` 签名不接收 `K, V`，不能作为 detach 入口）。

### D4 — A2-04：梯度累积的全局批口径与 per-optimizer-step 边界

- `wayfinder` `Req 12`：设 micro-batch `b` 的 token 数为 `T_b`、权重 `w_b = T_b / Σ_{b'} T_{b'}`（等长特例 `w_b = 1/G`），`f̄_i = Σ_{b=1}^{G} w_b f_i^b`、`P̄_i = Σ_{b=1}^{G} w_b P_i^b`，`L_lb = N_e · Σ_i f̄_i.detach() · P̄_i` 在累积后的统计量上形成一次；独立平均各 micro-batch 的 `L_lb` 被禁止，两者之差为
  `Σ_b w_b N_e Σ_i f_i^b P_i^b − N_e Σ_i f̄_i P̄_i = N_e Σ_i Cov^w_b(f_i, P_i)`，`Cov^w_b(f_i, P_i) = Σ_b w_b (f_i^b − f̄_i)(P_i^b − P̄_i)`。
  micro-batch 循环内累积 `L_task` 梯度（等长 `L_task / G`，不等长按 `G · w_b` 加权）与统计量；依赖 D3 的 detached `(K, V)` 边界，全局 `f̄_i P̄_i` 的梯度闭包只需 router 侧子图，无需保留 `G` 份主干激活图。
- `wayfinder` `Req 13`：`STEP_ORDER`（`backward → clip_grad_norm → optimizer_step → l2_norm`）描述**一个 optimizer step**。累积时 `backward` 跨 `G` 个 micro-batch，而 `clip_grad_norm_`、`optimizer.step()`、`L2_norm(c_i)`、driver-channel EMA 与 `L_task` EMA 各执行一次；禁止 per-micro-batch EMA（`G = 32` 会把 Phase 3 的 `0.99` 惯性压成 `0.99^{32} ≈ 0.72498`）。
- 落点：`wayfinder` `Req 12` / `Req 13`；`decompmoe-skeleton` `Req 11` / `Req 12`；`loss.py` / `safeguards.py` docstring。

### D5 — A2-05：多层辅助损失按层取均值

- `wayfinder` `Req 12`：`L_lb = (1/L) · Σ_{l=1}^{L} L_lb^l`、`L_sep = (1/L) · Σ_{l=1}^{L} L_sep^l`；跨层求和被禁止（`L = 4` 时求和令有效 `α` / `λ(t)` 权重变成 `4×`）。`L_CE` 为 logit 级项，不参与本聚合。
- `decompmoe-skeleton` `Req 11` 同步；`loss.py` docstring 注明。

### D6 — 守卫矩阵（TDD，按 `CLAUDE.md` §6 第 8 条对账）

| 机制 | 数值/结构守卫 |
|---|---|
| `BlockAdapter.forward_residual` 签名 | `inspect.signature` 断言参数 `(self, x, K, V)` |
| `extract_C` 内无 detach | AST 扫描函数体无 `.detach`；直接调用仍有非零 `K`/`V` 梯度 |
| 路由入口 detach 隔离 attention | 入口处 `K.detach(), V.detach()` 后 `K.grad is None` 且 `W_K` 梯度非零 |
| Pre-Norm 前向公式 | 数值闭式对照 `h + Σ p_i Expert_i(m)`，`abs=1e-6` |
| 全局批 vs per-micro-batch 偏差 | 数值恒等式对账 `abs=1e-12`（double 帧），等长与不等长 `T_b = [1, 3]` 两个 witness，且见证 `Cov ≠ 0` |
| EMA 崩塌闭式 | `0.99^{32}` 与 `0.72498` 对照 `abs=1e-5` |
| 多层聚合 | `loss._mean_over_layers` 以手算 witness（`cos²θ` 四层 → `1, 1/4, 0, 1/4`）对账 `0.375` 与 `1.5`，`abs=1e-12`；`MVPConfig().L == 4` bare `==` |
| 空专家 AdamW 漂移 | 零梯度下衰减闭式 `w · (1 − lr · wd)`；`grad is None` 时 `torch.equal` 不变 |

## wayfinder init-decision conflicts（按 `CLAUDE.md` §8 以 spec 为准，不改 ticket）

- `wayfinder/tickets/A2-1.md` 只写 Post-FFN 替换拓扑；spec `Req 3` 新增 after-Dense-FFN 拓扑与独立 `moe_norm`（A2-02 用户裁决）。
- `wayfinder/tickets/A4-2.md`、`A5-2.md`、`wayfinder/map.md` 写旧前向式 `x_out = x + Σ p_i Expert_i(x)`；spec 改为 Pre-Norm `x_out = h + Σ p_i Expert_i(m)`，`m = Norm(h)`。
- `wayfinder/tickets/A3-2.md` 写 `L_lb`/`L_sep` 梯度反传到上游 `K, V`；spec `Req 6` 路由入口 detach 使这些损失不再反传到 attention `K/V`（直接调用 `extract_C` 仍全可微）。

## Hand-off notes（formalize-only，`CLAUDE.md` §7）

- `BlockAdapter.forward_residual`、`GeometricRouter.route`、`RMSNorm` 均无 `src/` producer（Protocol 空壳，`contracts.py` 仅有签名）；稀疏 dispatch 与梯度累积循环亦无 producer；`loss.L_total` 只接受单层 `c_centroids`。上述新 MUST 已在 live spec 的新段落内加 `**Hand-off note**` 标注；当前测试守卫 spec 恒等式与 Protocol 签名（`extract_C` 为唯一既有 producer），下游训练/推理实现必须履行这些契约。

## Reviewer findings（Step 5 → Step 6）

- **REV-01**：累积统计改为 `w_b = T_b / Σ_{{b'}} T_{{b'}}` 加权形式，等长 `w_b = 1/G` 为特例；新增 `T_b = [1, 3]` 加权 witness 测试。
- **REV-02**：`Req 3` 给出 RMSNorm 闭式、`ε = 1e-6`、`γ` 归属，两拓扑统一为 `m = Norm(h)`；新增 RMSNorm 闭式数值断言。
- **REV-03**：`Req 6` router 投影改用 `proj_W_K/proj_W_V/proj_b`（并标注形状与 attention 投影的区别）。
- **REV-04**：见上「wayfinder init-decision conflicts」，不改 ticket。
- **REV-05**：`Req 6` 删去无落点的 `GeometricRouter` chain entry 括注，仅保留 `BlockAdapter.forward_residual`。
- **REV-06**：`gating.py` 与 `tests/test_gating.py` 文案更新为 `h`/`m` 式，并把虚假「grep test」声明改为数值组合守卫。
- **REV-07**：`loss.py` 新增私有 `_mean_over_layers`，测试改用手算 `cos²θ` witness 的字面值 `0.375` / `1.5` 与 `4×` 权重关系，非重言式。
- **REV-08**：detach 测试改名并如实说明验证 `extract_C` 的 detached-input 语义（入口实现为 formalize-only deferral）；新增 `BlockAdapter.forward_residual` docstring 契约断言。
- **REV-09**：文字守卫标注为 text-drift guard（非 §6.8 数值义务），移除数值型文本 needle。
- **REV-10**：Pre-Norm 测试改用手工 witness（`h = [3, 4]`、`γ = 1`、`ε = 1e-6`）与独立字面值（`math.sqrt(12.5 + ε)`）对账。
- **REV-11**：`tests/test_contracts.py` 增加 `extract_C` 与 `route` 的 `inspect.signature` 参数序列断言。
- **REV-12**：新 MUST 的 `**Hand-off note**` 已写入 `wayfinder` `Req 3/6/8/12/13` 与 `decompmoe-skeleton` `Req 4/7/9/11/12` 及本文档。

## Risks

- 改动涉及 `wayfinder` `req-5` 等被 `tests/test_spec_citation_integrity.py::_delta_and_live_spec_carry_the_same_text` 跟踪的 Requirement：delta 与 live 条文本 blocks 必须逐字相同（由生成脚本直接取 live block 生成 delta 保证）。
- `wayfinder` `req-8` / `Req 21` / `Req 31` 公式从 `x` 改为 `h`/`m`：`tests/test_gating.py` 的数值组合测试仍使用 `x + Σ p_i E_i`（其中 `E_i` 已吸收 `Expert_i(m)`），与更新后的 `Req 31` Scenario 措辞一致；不改变数值结果。
- 不新增 public symbol，避免触发 `req-1` 的 `77/78/80` 计数连锁；`BlockAdapter` 签名变化仅影响 Protocol 声明（仓内无调用方）。
- `req-gov-5` 归档冻结：不重写任何已归档 change；`openspec archive` 后按 `req-gov-10` 核对 anchor ledger 并手术式补回被吞 anchor。
- 无 parser/数值回归：仅新增测试与 docstring/类型签名；`loss.py` 运行时逻辑未改。
