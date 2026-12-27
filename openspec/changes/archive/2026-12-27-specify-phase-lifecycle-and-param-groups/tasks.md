# Tasks

## 1. 规格 delta（A3-02 + A3-03；A3-01 不激活）

- [x] 1.1 将 `openspec/changes/specify-phase-lifecycle-and-param-groups/specs/{wayfinder,decompmoe-skeleton}/spec.md` 的 MODIFIED Requirements 同步到 live specs：
  - `wayfinder`: `req-3`（`rmsnorm_gain`）、`req-6`（Phase 4 grad-source-only + canonical names）、`req-7`（per-expert `gamma` shape pointer）、`req-13`（`CentroidDriver.step()` 末位 + `c_i.grad=None`）、`req-14`（γ-only AdamW reset + Phase 4 `c_i` driver-only）、`req-24`（`gamma` 向量形状 + `beta_effective` 非可微标量 helper）、`req-26`（γ-only reset 槽位）、`req-27`（Phase 4 表格/Scenario + 参数分组/weight-decay 豁免 + LR/WD 数值 deferral）。
  - `decompmoe-skeleton`: `req-12`（`STEP_ORDER` 末位 `centroid_driver_step` + `c_i.grad=None` 契约）、`req-13`（canonical frozen names + 精确叶名匹配 + γ-only `should_reset_adam`）、`req-20`（per-expert `gamma` 向量 + `beta_effective` 标量 helper）。
- [x] 1.2 保持 `A3-01` 不激活：不新增 Phase 0 Requirement；`territory_seeding` 不改；台账 §7 留 `STILL_REAL` / `NO_ACTION` 证据（`req-10` deferral + `CLAUDE.md §7`）。
- [x] 1.3 每个新增 formalize-only MUST 附 `**Hand-off note**`（下游实现绑定；`CLAUDE.md` §7）。

## 2. 代码契约同步（仅 docstring / 返回值常量；无新 public symbol）

- [x] 2.1 `src/decompmoe/schedule.py`：
  - `phase_step_frozen_names` 返回 phase 1 `{"c_i", "gamma", "proj_W_K", "proj_W_V", "proj_b"}`、phase 2 `{"c_i", "gamma"}`、phase 3 `{"c_i"}`、phase 0 与 phase 4 的 `set()`；docstring 写精确叶名匹配规则。
  - `beta_effective` / `gamma_reset_for_phase2` / `gamma_reset_for_phase4` docstring 写明 per-expert `gamma ∈ R^{N_e}` 形状、`beta_effective` 非可微标量 helper（`float()` 断图，不可用于前向反传）。
  - `should_reset_adam` docstring 写明仅作 γ-only（`exp_avg`/`exp_avg_sq`/`step`）边界标志，不改其它参数缓冲。
- [x] 2.2 `src/decompmoe/safeguards.py`：`STEP_ORDER` 末位 `"l2_norm"` → `"centroid_driver_step"`；模块 docstring 注明 `c_i` 不入 AdamW、driver step 后显式 `c_i.grad = None`。
- [x] 2.3 `src/decompmoe/extraction.py`：`CentroidDriver.step` docstring 注明 Phase 4 `c_i` 不进 AdamW、步后清 `c_i.grad = None`；`extract_C` docstring 投影显示名 `W_K/W_V/b` 与 canonical `proj_W_K/proj_W_V/proj_b` 对齐（不改变签名/行为）。
- [x] 2.4 确认 `inverse_temperature(gamma)` 接受 `(N_e,)` 向量并返回同形状、保持可微（代码已支持；测试守护）。

## 3. 测试（TDD；数学约束协议 `CLAUDE.md` §6 第 8 条）

- [x] 3.1 更新 `tests/test_schedule.py`：`phase_step_frozen_names` 三组等值断言改为 canonical 名；新增精确叶名匹配 witness（`experts.0.proj_b` 按精确叶名命中而非因 `"b"` 子串；`router.beta_i` / `experts.0.bias` 不命中；`router.gamma` 命中）。
- [x] 3.2 更新 `tests/test_safeguards.py`：`STEP_ORDER` 期望改为 `("backward","clip_grad_norm","optimizer_step","centroid_driver_step")`。
- [x] 3.3 新增 `tests/test_phase_lifecycle_and_param_groups_contract.py`：
  - `phase_step_frozen_names` 各 phase 精确集合 + 旧名 `beta_i/W_K/W_V/b` 不在结果。
  - 精确叶名匹配正反例（禁止子串）。
  - `should_reset_adam(3,4)` 边界 + 模拟 optimizer state witness（仅清 `gamma` 的 `exp_avg/exp_avg_sq/step`，其他参数 state 逐键保持）。
  - Phase 4 `c_i` 不入 AdamW：`AdamW([other])` + `c_i.requires_grad=True`，`optimizer.zero_grad()` 后 `c_i.grad` 仍非 None，显式 `c_i.grad=None` 后为 None；`CentroidDriver(PROJECTED_SGD).step` 输出单位范数（`pytest.approx(1.0, abs=1e-6)`）。
  - `beta_effective` 签名 `gamma_p: float`、传 `requires_grad=True` tensor 输出 leaf/`grad_fn is None`；`inverse_temperature` 对 `(16,)` 向量输出 shape `(16,)`、逐元素闭式对账 `pytest.approx(..., abs=1e-12)`、反向梯度非零。
  - RMSNorm 数值 witness（`rmsnorm_gain=[1,1]`，`h=[3,4]`，`ε=1e-6` → `3/sqrt(12.5+ε)` / `4/sqrt(12.5+ε)`，`abs=1e-12`）。
  - live spec 文本漂移守卫（明确标注非 §6.8 数值义务）：rmsnorm_gain / 精确叶名匹配 / `centroid_driver_step` / γ-only reset / Phase 4 c_i 不入 AdamW / WD 豁免组 / LR-WD 数值 deferral。
- [x] 3.4 更新 `tests/test_router_block_and_grad_accum_contract.py` 的 RMSNorm 文本 needle / 注释为 `rmsnorm_gain` 公式。

## 4. 门禁与收尾

- [x] 4.1 `uv run python scripts/run_gates.py --change specify-phase-lifecycle-and-param-groups` → 必须 `exit 0`（`exit 1` 报红；`exit 2` = GATE RESULT INVALID，不得当通过）。
- [ ] 4.2 anchor 协议（`req-gov-10`）：写账本 → archive → 比对 → 手术式补回被吞 anchor → 复测；禁止重跑 archive 修 anchor。归档名：`2026-12-27-specify-phase-lifecycle-and-param-groups`。
- [ ] 4.3 post-archive 独立数值复核：`phase_step_frozen_names` 集合、`STEP_ORDER`、per-expert `beta_i` 闭式 `0.1+31.9·σ(γ_i)` 与向量可微性、`rmsnorm_gain` witness、γ-only reset 槽位语义、`c_i.grad=None` 语义、WD 豁免分组文本逐项对账。
- [ ] 4.4 台账 `.audit/spec-code-readiness-2026-12-24/LEDGER.md` §7 追加 A3-01（`STILL_REAL`/`NO_ACTION`）、A3-02、A3-03（`FIXED_BY_COMMIT`）；commit（显式路径，测试 `uv run pytest`）；`merge-snapshot`/`merge-check`/`git -C 主仓库 merge --ff-only`/`merge-verify`；`loopctl close --commit <dev sha> --archived-change 2026-12-27-specify-phase-lifecycle-and-param-groups --gate-exit 0 --disposition OPENSPEC_CHANGE`；不 push。
- [ ] 4.5 inbox：将 A-3 桶 Q-C3-1~6 提问块 + 用户 2026-12-27 答复原文移入 `## 已落地`（Q-C3-1 未答复 → 按 §7 默认不激活，注明用户可显式推翻）；清空 🟡。
