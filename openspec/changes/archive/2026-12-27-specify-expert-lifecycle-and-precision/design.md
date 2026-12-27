## Context

`spec-code-readiness-2026-12-24` A-4 桶在 HEAD `cf69ab1` 逐条复验（见 `.pi/loop/runs/2026-12-27-spec-code-readiness-2026-12-24-A-4.md`，实际文件名 `.pi/loop/runs/2026-12-27-spec-code-readiness-2026-12-24-A-4.md`）：`A4-01`、`A4-02`、`A4-03` 核心事实全部成立。用户 2026-12-27 答复（inbox）确认三条合并为一个 change、改名 `specify-expert-lifecycle-and-precision`，并给出四条修正：
1. 权重微扰 std = 1e-4（即 `N(0, 10⁻⁸ I)`，不是方差 1e-4 的 std=0.01），三矩阵同规则；
2. 复活写回双槽 `i` 与 `j*` 同用 `max(1.0, 0.85·β^eff_{j*})`，Phase 2 梯度冻结不阻断 safeguard 硬写，`gamma` per-expert `(N_e,)`；
3. `experts[i]` 权重整张量 state 清除（含 step），`gamma` 有 state 时只对 `[i]`/`[j*]` 切片清零 `exp_avg`/`exp_avg_sq`（Phase 2 无 state 为 no-op）；
4. `req-18` 的 `W_proj` BF16 `64.25 KiB` 是推理/存储口径；训练期 FP32 master + 路由链 FP32 计算。

## Decisions

### D1 — A4-01：复活事件权重同步、γ 反解与 AdamW state（Phase 2 唯一激活）

- **规范帧**：`req-13` 的 `β_i ← 0.85·β_{j*}` 明确指 **operational `β^eff`**，不是参数化 `β^param`。Phase 2–3 的有效值为 `β^eff = Clamp(β^param(γ), 1.0, β_max(t))`；`γ=0` 时 `β^param=16.05` 在上钳位饱和，直接对 `β^param` 乘 0.85 不会改变 `β^eff`（audit A4-01 的核心缺陷），因此写回必须走 operational 帧。
- **权重同步**：对三矩阵 `W ∈ {W_g, W_u, W_d}` 同规则同尺度 `W_i ← W_{j*} + ξ_W`，`ξ_W` 逐元素 i.i.d. `N(0, (10⁻⁴)² I)`（std=10⁻⁴，方差 10⁻⁸）；供体先读后写，其他 expert 不变。与质心扰动 `ε_c ~ N(0, 0.05² I)`（Req 28）是**两个不同尺度的独立扰动**，不得混用。
- **β/γ 写回**：双槽同取 `τ := max(1.0, 0.85·β^eff_{j*})`（`β^eff_{j*}` 在写前读取）；Phase 2–3 Clamp 帧反解 `γ_i = γ_{j*} = logit((τ − 0.1)/31.9)`；`gamma` 为 per-expert `(N_e,)` 向量。若未来 change 启用 Phase 4，须另写 Phase-4 帧反解 `γ' = logit((τ − 1)/31)` 与 `τ=1` 边界处理；本轮不激活 Phase 4 复活。`phase_step_frozen_names(2)` 含 `gamma` 只冻结**梯度通道**，不阻断 safeguard 硬写（在 req-14 明写）。
- **AdamW state**：`experts[i]` 三权重整张量 state 清除（`exp_avg`/`exp_avg_sq`/`step` 均删/清零，fresh expert）；不复制供体 state；`gamma` 若有 state，只对切片 `[i]` 与 `[j*]` 清零 `exp_avg`/`exp_avg_sq`（不动 `step` 与其他切片）；Phase 2 无 state 时 no-op。
- **API 边界（Q-C4-3=c）**：`resurrect_expert(i, j_star, β_per_expert, c_centroids, cfg) -> (c_perturbed, β_per_expert_new)` 公共签名不变。Phase 2 复活调用方 MUST 把当前 operational `β^eff` 向量传入 `β_per_expert`，wrapper 返回双槽 pre-floor `0.85·β^eff_{j*}`；权重同步、`max(1.0, ·)` 地板 + `γ` 反解写回、AdamW state 清除由下游训练循环在**同一复活事件**（下一次 forward/optimizer step 之前）执行，作为 `req-13`/`req-32` 的 `**Hand-off note**`（仓内无 `ExpertPool`/optimizer 容器，formalize-only）。
- **测试**：数值闭式测试 operational 帧 `t → γ → β^eff` 往返与双槽一致；`10⁻⁴` std/方差关系；`resurrect_expert` 签名/返回形状不变；spec 文本守卫 hand-off 条款。

### D2 — A4-02：初始化分布 `std=0.02` 与 `σ_e²` 协议

- `W_g/W_u/W_d` 独立同分布 `N(0, 0.02²)`（mean 0，std 0.02），三矩阵同规则；`experts.py:32-34` 已如此，不改行为。
- 深度残差缩放 `0.02/√(2L)` **不采用**（MVP `L=4` 下 explorer 实测单专家方差 `≈0.0424`，安全）；明文 deferral，未来改变须 supersede。
- `σ_e²` 定义：`σ_e² := max_{m ∈ M_pre} Var_{W_i}[Expert_i(m) | m]`，其中 `M_pre` 是 Req 3 的 Pre-Norm 输入帧（`Norm` 为 gain=1 的 RMSNorm、`RMS(m)=1`），`W_i = {W_g,W_u,W_d}` 为 Req 9 的 canonical init。它是初始化 + 输入帧的派生量，不是独立调参常数；不向 spec 引入新的数值常量。条件方差在 `x` 固定时对随机权重求期望，因此不把 explorer 的 `x~N(0,I)` 无条件样本方差 `0.0424` 冒充 `σ_e²`。
- **测试**：固定 seed 下对 `SwiGLUExpert(MVPConfig())` 三矩阵样本 std 对账 `pytest.approx(0.02, abs=...)`；spec 文本含 init 分布/深度 deferral/`σ_e²` 定义。

### D3 — A4-03：路由链 FP32 隔离与 BF16-only AMP

- 路由链 Must FP32：`extract_C` 四步（含两次 `spherical_l2_normalize` 与 einsum）、`distance.logit`、`topk_mask_with_neg_inf`/`local_softmax`、`CentroidDriver`、`L_total` 归约（`L_CE/L_lb/L_sep`）、`c_i`、`gamma`/`β^eff`。调用点把 BF16/FP16 存储的 `K/V/W_proj` 升到 FP32 后计算，`C_t` 返回 FP32；用 `torch.autocast(enabled=False)` 或 autocast 区域外隔离。
- **`W_proj` 存储/训练区分**：`req-18` 的 BF16 `65_792 B = 64.25 KiB` 为推理/存储口径；训练使用 FP32 master 权重，每次路由链使用前升 FP32；workspace bytes 不变（已是 `4 B fp32`）。
- **AMP 边界**：仅支持 BF16 AMP（专家/attention 矩阵可 BF16，无需 `GradScaler`）；FP16 路由链不支持（`exp(-64)` 下溢、`local_softmax([-64,0])` 次专家概率冲 0、all-`-inf` 行在 FP16 下 `clamp_min(1e-12)` 下溢为 0 → 0/0 NaN）。`req-13` NaN ladder 的 skip 步改为 `zero_grad`，移除 `(+ AMP scaler decay)`。`local_softmax` FP32 全 `-inf` 行 MUST 为有限全 0。
- **实现边界**：`extract_C`/`local_softmax` 作为纯原语保持 dtype-transparent，不内部 cast；FP32 帧契约绑定 routing-chain 调用点与下游 producer（`**Hand-off note**`），并由测试验证 FP32 帧下 `extract_C` 平方范数残差 `≤ d_c·eps32`（spherical_l2_normalize 单步残差 `≤ 3×10⁻⁷`）与 BF16 违例对比。
- **测试**：文本守卫 FP32 帧 / BF16-only / no scaler / FP16 unsupported；数值测试 FP32 `local_softmax(all -inf)` = 0；FP32 `spherical_l2_normalize` d_c=16 residual ≤3e-7，BF16 >3e-7（证明为何需要隔离）；`extract_C` 在 FP32 输入/权重下返回 float32 且残差 ≤3e-7（若原语透明则全 FP32 路径满足）；`nan_ladder(1)` = `("skip",1.0,False)`。

### D4 — 手写 spec delta 的边界与一致性

- 修改 `wayfinder` req-5/7/8/9/12/13/14/18/21/28/32 与 `decompmoe-skeleton` req-7/9/10/12/19/20。
- 不修改 `wayfinder` req-23（FP32 bound 已存在，引用即可）、不新增 Requirement（`CLAUDE.md` §7 闭合阶段不扩覆盖面）、不改 ticket（参考性）。
- `wayfinder` req-28 仅补充“权重微扰 std=10⁻⁴ 与质心 `eps_std=0.05` 不得混用”，不改 primitive 签名；`req-32` 保持 canonical API 签名。
- `resurrect_expert` 的 β 参数在既有测试中使用任意数值仍通过；新语义只在 spec hand-off 与 Phase 2 调用约定中绑定。

### D5 — 守卫矩阵（TDD，`CLAUDE.md` §6 第 8 条）

| 机制 | 守卫（数值闭式 / AST / 文本） |
|---|---|
| 权重微扰 `std=10⁻⁴` | 计算 `(1e-4)**2 == pytest.approx(1e-8, abs=1e-20)`；spec 文本含 `10⁻⁴` / `10⁻⁸` 与三矩阵同规则 |
| operational β 写回 | 对 donor `β^eff ∈ {1.0,2.0,4.0}` 算 `t=max(1,0.85·d)`，`γ=logit((t−0.1)/31.9)`，重建 `clamp(0.1+31.9σ(γ),1,4)` 对 `t` 闭式 `pytest.approx(..., abs=1e-6)`；两槽同值 |
| `gamma` per-expert / Phase2 冻结硬写 | `phase_step_frozen_names(2)` 含 `"gamma"`（梯度冻结）；spec 明写 safeguard 硬写不受梯度冻结限制；`gamma ∈ R^{N_e}` |
| AdamW state 清除 | 模拟 state dict：`experts[i]` 三权重键删除（含 step）；`gamma` 仅 `[i]`/`[j*]` 的 `exp_avg`/`exp_avg_sq` 置零；其他键不变；Phase2 无 gamma state 无 KeyError |
| `resurrect_expert` 签名不变 | `inspect.signature` 参数顺序与默认值与现行一致 |
| 初始化 `std=0.02` | 固定 seed `SwiGLUExpert(MVPConfig())` 三矩阵 `.std()` 对账 `pytest.approx(0.02, abs=2e-4)`、均值 `abs=2e-4`；spec 文本 |
| `σ_e²` 定义 | spec 文本含 `σ_e² := max_{m ∈ M_pre} Var_{W_i}[Expert_i(m) \| m]` 与 Pre-Norm frame；无新数值常量 |
| FP32 路由链 / BF16-only | spec 文本：float32 帧 / `autocast(enabled=False)` / BF16-only / no GradScaler / FP16 不支持；`local_softmax(all -inf)` FP32 = zeros finite；FP32 norm residual ≤3e-7 vs BF16 >3e-7；`nan_ladder(1)` tuple |
| `W_proj` BF16 存储口径 | spec 文本保留 `64.25 KiB` 且注明推理/存储口径 + 训练 FP32 master/route FP32；现有 `test_config.py` 字节数测试继续通过 |

所有新增 formalize-only MUST 附 `**Hand-off note**`。`resurrect_expert` 行为与签名不变，权重/AdamW/γ 写回无 producer，全部在 spec hand-off 中绑定下游；测试只验证可推导的闭式与文本契约。

### D6 — wayfinder init-decision conflicts（按 `CLAUDE.md` §8 以 spec 为准；不改 ticket）

审查（REV-A4-04、REV-A4-05、REV-A4-06）逐项记录本 change 与历史 ticket 的冲突/收窄，均以 spec 为准，不在本轮改 ticket：

1. `wayfinder/tickets/A6a-2.md:54,59`：NaN escalation 第 1 级写 `Skip + zero_grad() + AMP scaler decay` 并称 AMP scaler 自动处理 fp16 underflow；本 change 规定仅 BF16 AMP、`GradScaler` MUST NOT be used、skip 仅 `zero_grad`、FP16 路由不支持。
2. `wayfinder/tickets/A6a-2.md:68-72`：历史权重公式 `W_i ← W_{j*} + N(0, 10^{-4} I)` 按协方差读法为方差 `10⁻⁴`/std `10⁻²`；用户 Q-C4-2 指定 std `10⁻⁴`/方差 `10⁻⁸`。ticket 的 β 双写也无 `max(1.0, ·)`、无 operational `β^eff`/γ 反解/AdamW state/Phase-2-only 约束；同时 `:72` 把权重克隆标为 historical/superseded，本 change 由 `req-13`/`req-32` Hand-off note 重新 MUST 化。
3. `wayfinder/tickets/A5-2.md:55`：写独立初始化采用 Kaiming/Xavier per-expert；本 change 钉 `N(0, 0.02²)`。
4. `wayfinder/tickets/A7-3.md:33`：把 `W_proj` BF16 `~64KB` 当作通用存储口径；本 change 限定为 inference/storage footprint，训练期 FP32 master + 路由链 FP32 计算。
