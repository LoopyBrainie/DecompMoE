## Why

`wayfinder-opsx-code-review` 审计 `A-1` 桶（数值守卫缺口）在本轮认领该桶未闭合条目（AC-02 / AC-37 / AC-39 / AC-40 / AC-48 / AC-61 / AC-77 / AC-83 / AC-91）。
Step 2 explorer 逐条核后，按 10:13 ⚡「以事实为准，audit 可能错」分三类：

- **仍成立、可修**：AC-37（`1/(2·N_e)` 只在 `N_e=16` 与 `N_e=64` 两点被断言）、AC-39（STE 禁令测试只扫 `extraction.py`，
  spec 要求整包 `src/decompmoe/`）、AC-40（MC 常量 `1_000_000` / `20260929` 值零断言）、
  AC-61（`tests/test_schedule.py` 多条浮点断言缺 `actual=` 消息）、AC-91（req-24 Scenario 的 γ-gap / β-residual / slope 只在注释）、
  AC-77（`gamma_reset_for_phase4` 缺定义域守卫）、AC-83 残留（`P_emb` / `P_expert` 无独立字面量断言）。
- **已被证伪或已漂移**：AC-02 的聚合覆盖率总账（三个独立证据均不成立、8 目标多数已由既有归档 change 闭合，仅剩 AC-37），
  AC-48 的「`theta_conv` 不存在阈值门控」指控（已随 `e50cc02` 删除；spec `:115` 明写 `guarded as a direction check`，
  相邻测试 `tests/test_sphere.py:935` 另有 `1.0°` 分离下界）。

## What Changes

- `tests/test_safeguards.py`：新增 parametrize 测试，覆盖 `_dead_expert_threshold(N_e)` 的 `N_e ∈ {8,16,32,64}`
  族（杀死 MUT4 的 `1/(2·round(√N_e)²)` 与 MUT3 查表形态）。
- `tests/test_extraction.py`：`test_no_surrogate_in_codebase` 的扫描范围从 `extraction.py` 扩到整包 `src/decompmoe/*.py`（对齐 skeleton req-15）。
- `tests/test_sphere.py`：新增 `sphere.VORONOI_AREA_SAMPLES == 1_000_000` / `VORONOI_AREA_SEED == 20260929` 断言（skeleton req-6）。
- `tests/test_schedule.py`：给浮点闭式断言补 `actual=` 失败消息（含 `phase_beta_max` 的 5 个精确值）；新增 `gamma_reset_for_phase4` 定义域守卫测试。
- `src/decompmoe/schedule.py`：`gamma_reset_for_phase4` 在 `β_p3 ∉ (1, 32)` 时抛 `ValueError`（明确消息）。
- `tests/test_beta.py`：补 req-24 Scenario 三个中间量断言（γ-gap `4.5399795e-5`、β-residual `1.5899599e-6`、slope `0.0350220952386`），`abs=` 按显示精度。
- `tests/test_config.py`：补 req-11 中间整数项独立字面量断言（`P_emb = 32_768_000`、`P_expert = 6_291_456`；`P_attn/layer = 4_194_304` 已有直接断言）。

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

（无）

> **Note**: 本 change 含一个 delta spec（`specs/decompmoe-skeleton/spec.md`，MODIFIED `req-20`：声明 `gamma_reset_for_phase4` 定义域与 `ValueError`、更正 `ln(15/16)` exact 值帧）；AC-48 / AC-02 按 §7 改判记台账，不进本 change。

## Impact

- **Affected code**：`tests/test_safeguards.py`、`tests/test_extraction.py`、`tests/test_sphere.py`、`tests/test_schedule.py`、
  `tests/test_beta.py`、`tests/test_config.py`；`src/decompmoe/schedule.py` 的 `gamma_reset_for_phase4` 一个函数体（加定义域守卫）
- **Evidence**：audit 条目 AC-02、AC-37、AC-39、AC-40、AC-48、AC-61、AC-77、AC-83、AC-91（`.audit/wayfinder-opsx-code-review/lists/opsx-changes.md` A-1 桶）；
  explorer 逐条实测（run `.pi/loop/runs/2026-12-20-wayfinder-opsx-code-review-A-1.md`）
- **Risk**：`gamma_reset_for_phase4` 的 `ValueError` 只在越域时触发；域内行为不变（`β_p3=16.0` 仍 `-0.0645385`）。
