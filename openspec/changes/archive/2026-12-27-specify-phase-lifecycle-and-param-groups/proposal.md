# Proposal

## Why

`spec-code-readiness-2026-12-24` A-3 桶（`A3-01`、`A3-02`、`A3-03`；`.audit/spec-code-readiness-2026-12-24/report.md`）指出 Phase 0–4 生命周期与参数分组存在三组规范缺口：Phase 0 `territory_seeding` 契约缺失；Phase 1 至 4 状态切换、`β/γ` 维度、AdamW 重置作用域与 Phase 4 `c_i` 双通道互相矛盾；`phase_step_frozen_names` 命名与代码实际参数名错配且 `"b"` 子串有误伤风险，LR/WD 分组亦无规范。

用户在 `.pi/loop/inbox.md`（2026-12-27 答复）对 Q-C3-2~6 给出定向约束；Q-C3-1 未获激活指示，依 `CLAUDE.md` §7（闭合前不扩 Requirement 覆盖面）与 `wayfinder` `req-10` 的显式 deferral 判 `A3-01` 为 `STILL_REAL` / `NO_ACTION`（本轮不激活 Phase 0 契约）。本 change 覆盖 `A3-02` + `A3-03`，把这些决定写入 `wayfinder` 与 `decompmoe-skeleton`，并由 `schedule.py`/`safeguards.py` 与测试守护。

## What Changes

- **A3-02（Phase 切换与优化器语义）**：
  - Phase 3 至 4 的 AdamW 动量重置**仅针对 `gamma`**（`exp_avg` / `exp_avg_sq` / `step`），不改其它参数的 AdamW 缓冲；`should_reset_adam(3,4)` 返回 True 仅作该 γ-only 边界标志。
  - Phase 4 `c_i` 只由 `CentroidDriver(PROJECTED_SGD).step()` 更新：`c_i` 全程不进 AdamW 参数组；`c_i.requires_grad = True` 仅作为 driver 的梯度来源；driver step 完成后必须显式 `c_i.grad = None`（`optimizer.zero_grad()` 不会清除不在参数组内的 `c_i`）；`STEP_ORDER` 末位改为 `centroid_driver_step`，对应 `CentroidDriver.step()`（Phase 4 含 Projected SGD + L2 re-projection）。
  - `schedule.py::beta_effective` 明确为非可微 schedule 层标量 helper（`float()`/`torch.as_tensor` 断图，不得用于前向/反传）；可微前向走 `beta.py::inverse_temperature` / `phase4_inverse_temperature`。规范形状锁定：可学习 inverse-temperature 参数是 per-expert 向量 `gamma ∈ R^{N_e}`；per-expert `β_i = β^param(γ_i)`；标量 reset 值对所有 `γ_i` 逐元素广播。
  - LR / weight decay 只钉**参数分组与豁免语义**，不钉 `lr`/warmup/cosine/WD 数值：`gamma`、`rmsnorm_gain`、所有 bias 的 `weight_decay = 0.0`；`c_i` 因不进 AdamW 天然豁免；其余矩阵参数（`W_g/W_u/W_d`、attention `W^{Q,K,V,O}`、router `proj_W_K/proj_W_V` 等）正常 weight decay。
  - RMSNorm per-channel gain 规范名改为 `rmsnorm_gain`，与 β 参数化 `gamma` 去歧义。
- **A3-03（命名与冻结核对）**：`phase_step_frozen_names` 改为代码 canonical 名：phase 1 `{"c_i", "gamma", "proj_W_K", "proj_W_V", "proj_b"}`、phase 2 `{"c_i", "gamma"}`、phase 3 `{"c_i"}`；规范冻结判定必须按叶属性名精确匹配 `name.rsplit(".", 1)[-1] in frozen_names`，禁止子串匹配；同步更新 `tests/test_schedule.py`。
- **代理改动**：`src/decompmoe/schedule.py`（`phase_step_frozen_names` 返回值与 docstrings、`beta_effective`/`should_reset_adam` 文档）、`src/decompmoe/safeguards.py`（`STEP_ORDER` 末位）、`src/decompmoe/extraction.py`（`CentroidDriver.step` 文档）与测试；无新 public symbol。

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

- `wayfinder`: `req-3`、`req-6`、`req-7`、`req-13`、`req-14`、`req-24`、`req-26`、`req-27`
- `decompmoe-skeleton`: `req-7`、`req-12`、`req-13`、`req-20`

## Impact

- **Affected**：`openspec/specs/wayfinder/spec.md`、`openspec/specs/decompmoe-skeleton/spec.md`、`src/decompmoe/schedule.py`、`src/decompmoe/safeguards.py`、`src/decompmoe/extraction.py`、`tests/test_schedule.py`、`tests/test_safeguards.py`、`tests/test_router_block_and_grad_accum_contract.py`、新增 `tests/test_phase_lifecycle_and_param_groups_contract.py`。
- **API**：`phase_step_frozen_names(1/2)` 返回字面量改变（`beta_i/W_K/W_V/b` → `gamma/proj_W_K/proj_W_V/proj_b`）；`STEP_ORDER` 末位 `"l2_norm"` → `"centroid_driver_step"`（仅常量值）；无新 public symbol（公开面计数仍为 `77/78/80`）。
- **Not affected**：`MVPConfig` 字段集、`beta_effective` 数值行为、`inverse_temperature` 函数签名（已支持任意形状张量）、`phase_step_frozen_names(0/4)` 空集、`A3-01`（Phase 0 契约维持 deferred，不新增 Requirement）。
- **Evidence**：`.pi/loop/runs/2026-12-27-spec-code-readiness-2026-12-24-A-3.md`（explorer 实测）与 `.pi/loop/inbox.md`（用户 Q-C3-2~6 答复原文）。
