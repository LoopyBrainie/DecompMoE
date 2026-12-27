## Context

`spec-code-readiness-2026-12-24` A-3 桶在 HEAD `8cd5e15` 逐条复验（见 `.pi/loop/runs/2026-12-27-spec-code-readiness-2026-12-24-A-3.md`）：`A3-01`、`A3-02`、`A3-03` 的事实全部成立，但均为 spec 未锁定 / spec 自相矛盾的设计取舍。用户已答复 Q-C3-2~6（见 `.pi/loop/inbox.md`）；Q-C3-1 未获激活指示。explorer 建议拆出 `A3-01`、将 `A3-02` 与 `A3-03` 合并（共享同一参数清单 / 优化器分组契约），change 名 `specify-phase-lifecycle-and-param-groups`。

## Decisions

### D0 — A3-01：不激活 Phase 0 K-Means 契约（user silence + §7 default）

- `wayfinder` `req-10`（`#req-10`）明文把 `territory_seeding` 定义为 **deferred state**，并规定“未来切 active 的 OpenSpec change MUST 更新本 Requirement 正文并另立 active 实现契约 Requirement”。
- `CLAUDE.md` §7：当前闭合阶段不做“扩 Requirement 覆盖面”，除非用户显式指示。用户回答了 Q-C3-2~6，未指示激活 `A3-01` → 按默认不扩面。
- 处置：`A3-01` 在台账 §7 判 `STILL_REAL` / `NO_ACTION`（证据：req-10 deferral + §7 formalize-only），本 change 不新增 Phase 0 Requirement、不改 `territory_seeding`。若未来用户显式激活，另开 change 走 `req-10` supersede 程序。

### D1 — A3-02：Phase 3→4 AdamW 动量重置仅限 `gamma`

- 冲突原文：`wayfinder` `req-14` Scenario 写 all learnable parameters；`req-24` 正文（`:745`）与 `req-26` 正文（`:815`）写 `γ`。`schedule.py::should_reset_adam(3,4)` 只返回 `bool`。
- 用户裁决（Q-C3-2）：`should_reset_adam(3, 4)` 仅清除 `gamma` 在 AdamW 中的 state（`exp_avg` / `exp_avg_sq` / `step`），不动其余参数缓冲。
- 落地：
  - `wayfinder` `req-14` 正文与 Scenario 改为 γ-only 作用域；`req-24` / `req-26` 明确重置槽位为 `exp_avg` / `exp_avg_sq` / `step` 且仅 `gamma`。
  - `decompmoe-skeleton` `req-13` 的 `should_reset_adam` 条款注明它是 γ-only 重置的边界标志，非全参数重置。
  - `schedule.py::should_reset_adam` docstring 写清“返回 bool；调用方在 `True` 时只清 `gamma` 的 `exp_avg`/`exp_avg_sq`/`step`，不改其它参数缓冲”。
  - **Hand-off note**：仓内无训练循环/优化器状态容器（formalize-only），边界语义绑定下游训练循环。

### D2 — A3-02：Phase 4 `c_i` 只走 `CentroidDriver(PROJECTED_SGD)`，不进 AdamW，步后清梯度

- 冲突原文：`wayfinder` `req-27` 表格/正文要求 Phase 4 `c_i` “registered in AdamW” 且 Driver Channel = Projected SGD + L2 re-projection → 双重步进；`req-14` 还写 `optimizer.step() → L2_norm(c_i)`。
- 用户裁决（Q-C3-3）：因 `c_i` 移出 AdamW，`optimizer.zero_grad()` 不会覆盖 `c_i`；须在 driver step 完成后显式 `c_i.grad = None`，并将 `STEP_ORDER` 末位与 `CentroidDriver.step()` 对齐。
- 落地：
  - `wayfinder` `req-27`：Phase 4 Gradient Channel 改为 `Excluded from AdamW (grad source only: requires_grad=True)`；`c_i` 仅由 `CentroidDriver(PROJECTED_SGD).step(centroids, X, mask, grad=grad_{c_i})` 更新（内含 `c_i ← L2Normalize(c_i − η·grad_{c_i})`）；driver step 完成后调用方 MUST 令 `c_i.grad = None`。
  - `wayfinder` `req-14` Phase 4：明确“除 `c_i` 外的可训练参数解冻（小学习率）；`c_i` 不入 AdamW，只由 driver 更新”。
  - `wayfinder` `req-13` 与 `decompmoe-skeleton` `req-12`：标准 step order 的末位 `l2_norm` 改为 `centroid_driver_step`（`STEP_ORDER = ("backward", "clip_grad_norm", "optimizer_step", "centroid_driver_step")`）；`centroid_driver_step` 指 `CentroidDriver.step()`，Phase 4 即 `Phase.PROJECTED_SGD` 的 Projected SGD + L2 re-projection；driver step 后 `c_i.grad = None`。
  - `safeguards.py::STEP_ORDER` 值同步；`CentroidDriver.step` docstring 注明 `c_i` 不进 AdamW 及步后清梯度契约（仅文档，无行为改动）。
  - **Hand-off note**：无训练循环/优化器容器，optimizer 归属与清梯度顺序由下游实现遵守；`STEP_ORDER` 常量本身由 `safeguards.py` 产出并可测试。

### D3 — A3-02：`beta_effective` 非可微标量 helper；`gamma` 规范形状为 per-expert `(N_e,)` 向量

- 事实：`schedule.py::beta_effective(gamma_p: float, ...)` 内部 `torch.as_tensor(float(gamma_p))` 会断图；`beta.py::inverse_temperature(gamma: Tensor)` 可微且接受任意形状；`safeguards.py::{resurrect_expert, apply_resurrection_beta_decay, beta_saturation_*}` 吃 `(N_e,)` 的 `β_per_expert`；`wayfinder` `req-7` 有 `|∂logit/∂γ_i|` 的 per-expert 下标。
- 用户裁决（Q-C3-4）：明确 `beta_effective` 为非可微 schedule 层标量 helper，不可用于前向反传；可微前向走 `beta.inverse_temperature`；在 spec 中锁死可学习参数 `gamma` 的规范形状。
- 落地（选择 per-expert `(N_e,)` 向量，与 `safeguards` 及 `req-7` 的 `γ_i` 一致）：
  - `wayfinder` `req-24` 新增“Canonical learnable parameter shape and helper boundary”段：规范可学习参数为 per-expert 向量 `gamma ∈ R^{N_e}`（每 expert 一标量 `gamma_i`；MVP `N_e = 16`），`β_i = β^param(gamma_i)`；`beta_effective(gamma_p: float, ...)` 是非可微标量 schedule helper（`float()`/`torch.as_tensor` 会断图，MUST NOT 用于需要梯度的前向/反传）；可微路径是 `inverse_temperature(gamma)`（Phase 2–3）/`phase4_inverse_temperature(gamma)`（Phase 4）配标量 `phase_beta_max` cap；标量 reset 值 `gamma_reset_for_phase2()=0.0` / `gamma_reset_for_phase4(β_p3)` 逐元素广播到全部 `gamma_i`。
  - 现有 per-phase 公式保留标量写法，但注明“对每个 expert `i` 按 `γ_i` 逐元素应用”。
  - `decompmoe-skeleton` `req-20` 同步：`beta_effective(gamma, phase, step)` 的 `gamma` 为标量 `float` 参数且返回值是 leaf tensor；`inverse_temperature(gamma)` 接受 `(N_e,)` 向量返回同形状 per-expert `β_i`。
  - `schedule.py::beta_effective` / `inverse_temperature` docstring 与测试守护（向量形状、可微性、helper 断图）。
  - **Hand-off note**：`beta_effective` 是既有 producer（可测）；可微前向层/门控的 per-expert `β_i` 组装无 producer，绑定下游。

### D4 — A3-03（Q-C3-5）：LR / weight-decay 只钉分组语义，不钉数值

- 用户裁决（Q-C3-5）：WD 豁免列表补入 `gamma`（即 `gamma`、`rmsnorm_gain`、所有 bias 均 `weight_decay = 0.0`；`c_i` 因不进 AdamW 天然豁免）。
- 落地：`wayfinder` `req-27` 新增参数分组与豁免段：
  - **no-decay group**（AdamW `weight_decay = 0.0`）：`gamma`（β 参数化）、`rmsnorm_gain`（RMSNorm per-channel gain，避免与 `gamma` 同名）、所有 bias（含 `proj_b` 等）；
  - **decay group**：其余矩阵参数（expert `W_g/W_u/W_d`、attention `W^{Q,K,V,O}`、router `proj_W_K/proj_W_V`、embedding/head 若存在）按 AdamW 正常 weight decay；`c_i` 不入 AdamW（天然豁免）。
  - **数值 deferral**：`lr`、warmup、cosine schedule、weight_decay 系数均 MUST NOT 在 spec 钉死（`wayfinder:773` 已自述未 pin；无仓内出处），仅分组/豁免语义为规范条款。
  - `wayfinder` `req-3` 把 RMSNorm per-channel gain 从 `γ` 规范名改为 `rmsnorm_gain`（公式 `RMSNorm(x) = rmsnorm_gain ⊙ x / ...`；`moe_norm` 的 gain 也写 `rmsnorm_gain`），避免与 `gamma` 碰撞。
  - **Hand-off note**：无优化器构造/训练循环，分组语义绑定下游。

### D5 — A3-03：canonical 参数名与精确叶名匹配

- 用户裁决（Q-C3-6）：`phase_step_frozen_names` 同步改代码 canonical 名并更新 `tests/test_schedule.py`；spec 规定冻结判定必须按叶属性名精确匹配（`name.rsplit(".", 1)[-1] in frozen_names`），禁止子串匹配。
- 落地：
  - `schedule.py::phase_step_frozen_names` 返回：Phase 1 `{"c_i", "gamma", "proj_W_K", "proj_W_V", "proj_b"}`；Phase 2 `{"c_i", "gamma"}`；Phase 3 `{"c_i"}`；Phase 0/4 `set()`。
  - `wayfinder` `req-14` 措辞改用 canonical 名（`proj_W_K`/`proj_W_V`/`proj_b`/`gamma`）；`req-6` 的“仍可达 `(c_i, β_i, proj_W_K, ...)`”改为 `gamma`；`req-24` Scenario 的历史 `beta_i` 叙述改为 `gamma` 并保留 historical 语义；`wayfinder` `req-14` 与 `decompmoe-skeleton` `req-13` 明写 `phase_step_frozen_names` 只枚举 routing-chain 冻结集（非全模型 freeze mask），Phase 1「expert FFNs only」的全模型冻结由训练循环另行执行。
  - `decompmoe-skeleton` `req-13` 同步返回集字面量 + Scenario（Scenario 标题改为 `Phase-2 centroid/gamma freeze`）；新增精确匹配规则条款（`leaf = name.rsplit(".", 1)[-1]`；`leaf in frozen_names`，MUST NOT 用子串匹配）与 Scenario；`decompmoe-skeleton` `req-7` 公式同步改用 `proj_W_K`/`proj_W_V`/`proj_b`，`config.py::_router_params_per_layer` docstring 同步。
  - `tests/test_schedule.py` 更新三个等值断言；新增精确匹配 witnesses：`experts.0.proj_b` 在 Phase 1 按精确叶名命中、`router.beta_i` / `experts.0.bias` 不命中、`"b" in "proj_b"` 与 `"b" in "beta_i"` 的子串反例显式断言（禁止子串实现）。
  - **Hand-off note**：无参数注册/优化器分组消费者，精确匹配规则与 γ-only reset 作用域绑定下游；`phase_step_frozen_names` 本身为 producer 并由测试守护。

### D5b — wayfinder init-decision conflicts（按 `CLAUDE.md` §8 以 spec 为准；不改 ticket）

按 `CLAUDE.md` §8，ticket 是参考性、非约束性的历史决策记录，冲突处显式登记如下并一律以 spec 为准：

1. `wayfinder/tickets/A6b-2.md:101` 写 P3 → P4「重置 `c_i` 的 Adam 动量」，本 change 的 spec 规定 `c_i` 全程不进 AdamW、只重置 `gamma` 的 `exp_avg` / `exp_avg_sq` / `step`（D1/D2）。
2. `wayfinder/tickets/A6a-2.md:39` 标准步序末位为 `L2_norm(c)`，本 change 将末位改为 `CentroidDriver.step()` / `STEP_ORDER` 的 `centroid_driver_step`（Phase 4 = Projected SGD + L2 re-projection，步后 `c_i.grad = None`）（D2）。
3. `wayfinder/tickets/A6b-1.md:58,132` Phase 4 写「全部（端到端）」与「切换瞬间重置 Adam 动量状态」（范围未限定）；本 change 限定为「every learnable parameter except `c_i`」且「only `gamma`'s AdamW state」（D1/D2）。
4. 既有偏离（非本 change 新引入）：`A6b-1.md` Phase-4 `[1,32]` box bound 与 spec 的 continuous reparameterization 已有张力（见 `wayfinder` `req-24` / `req-26`），本 change 不改。

### D6 — 守卫矩阵（TDD，按 `CLAUDE.md` §6 第 8 条）

| 机制 | 守卫（数值闭式 / AST / 语义） |
|---|---|
| `phase_step_frozen_names` 新返回集 | 精确集合断言（4 phases）+ 禁止旧名残留（`beta_i`/`W_K`/`W_V`/`b` 均不在结果） |
| 精确叶名匹配 | `name.rsplit(".", 1)[-1] in frozen` witness：`"experts.0.proj_b"` 不因 `"b"` 字符命中；`"gamma"` 命中；子串匹配反例显式断言 |
| `should_reset_adam` γ-only 作用域 | 布尔边界断言 + 模拟 AdamW state 字典 witness：仅删 `gamma` 的 `exp_avg/exp_avg_sq/step`，其他参数 state 逐键相等（`==`/`torch.equal`） |
| Phase 4 `c_i` 不进 AdamW + 步后清梯度 | `torch.optim.AdamW([other])` + `c_i.requires_grad=True`：`optimizer.zero_grad()` 后 `c_i.grad` 仍非 None；显式 `c_i.grad=None` 后为 None；`CentroidDriver(PROJECTED_SGD).step` 输出单位范数（`pytest.approx(1.0, abs=1e-6)`） |
| `STEP_ORDER` 末位对齐 | `safeguards.STEP_ORDER == ("backward","clip_grad_norm","optimizer_step","centroid_driver_step")` bare `==` |
| `beta_effective` 标量非可微 vs `inverse_temperature` 可微向量 | `inspect.signature` `gamma_p: float`；传 `requires_grad=True` tensor 输出 `grad_fn is None`；`inverse_temperature(torch.randn(16, requires_grad=True))` 输出 shape `(16,)`、值对账闭式 `abs=1e-12`、反向产生非零梯度 |
| RMSNorm gain 命名去歧义 | `wayfinder` `req-3` 文本含 `rmsnorm_gain ⊙ x`，旧 `γ ⊙ x` 不再作为规范公式；数值 witness 用 `rmsnorm_gain=[1,1]` 对 `h=[3,4], ε=1e-6` 得闭式 `3/sqrt(12.5+ε)`、`4/sqrt(...)`，`abs=1e-12` |
| 参数分组 / WD 豁免 / LR 数值 deferral | 文本守卫（非 §6.8 数值义务）：spec 含 **Parameter groups and weight-decay exemptions** / no-decay group / `c_i` 不进 AdamW / `lr`/warmup/cosine/`weight_decay` 数值明确 deferred + `**Hand-off note**`；具体 `weight_decay = 0.0` 数值条款为 formalize-only hand-off（无 optimizer producer），不设文字数值 needle，也不冒充 §6.8 数值对账 |

所有新增 formalize-only MUST 附 `**Hand-off note**`。
