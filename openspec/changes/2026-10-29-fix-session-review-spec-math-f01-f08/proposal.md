# 修复本 session reviewer 返还的 8 条规范层数值缺陷（F-01 … F-08）

## Why

本 session 的规范层数学审计（`.audit/session-review-2026-10-26/01-spec-math-audit.md`，全文逐条核验三份 live spec）返还 8 条发现（计数基线：`grep -c '^### F-' .audit/session-review-2026-10-26/01-spec-math-audit.md` = 8），全部是 **live spec 里的数值缺陷**，不是措辞问题：

| 编号 | 位置 | 性质 | 影响 |
|---|---|---|---|
| F-01 | `wayfinder` req-5 | MAJOR | Scenario 无条件断言 `‖C_t^l‖₂ = 1`，与 `skeleton` req-7 已收窄的同源断言正面冲突；反例实测 `‖C_t‖₂ = 0.0` |
| F-02 | `decompmoe-skeleton` req-6 | MAJOR | 「残差平坦于 `≤ 3.23e-16`」在其自述的 9 点扫描域上不成立（真值 `3.79758e-11`），且与同句后半段自相矛盾 |
| F-03 | `wayfinder` req-24 + `src/decompmoe/schedule.py:153` | MAJOR | `γ* = logit(0.49841943…)` 的左半段为假（真值 `σ(γ*) = 0.498420062695924765`），派生的 `−2.0e-6` 裕度偏离真值 `7.97×` |
| F-04 | `wayfinder` req-24 | MINOR | `1.41e-5` 裕度未命名空间（β 空间正确，γ 空间真值 `1.7702503e-06`） |
| F-05 | `decompmoe-skeleton` req-20 vs `wayfinder` req-26 | MINOR | 同一 γ-复位字面量被两侧规定为互斥容差（`abs=1e-4` vs 「不得宽于半单位 `5e-6`」） |
| F-06 | `governance` req-gov-1 义务 7 | MINOR | 跨种子统计量数值正确，但「按字面可复算」不成立：`torch.manual_seed` 对该估计量无效，重算入口未声明 |
| F-07 | `decompmoe-skeleton` req-20 | MINOR | 声明的 `beta_effective` 签名（3 位置参数）与实现（另有一个 `total_steps`）不一致 |
| F-08 | `governance` req-gov-1 | MINOR | 括注把「规范根」标注为「实现的二分输出」，与实测差 `3.5e-14` rad |

这些是**真相源层**的缺陷：它们让后续任何复算者从 spec 抄到的数字就是错的，也让 F-05 那类「两份 peer spec 各说各话」无法被机械判定。留到下一轮，等于把错误数字继续传播给下一位读者。

## What Changes

- **`wayfinder` req-5**：把「输出在单位球面上」Scenario 收窄为**带前置条件**的版本（前置条件落在**跨头均值** `‖z̄_t^l‖₂ ≥ ε` 上，而非 per-head 范数），并逐字记录 `H_kv = 8`、四头 `+e₀` 四头 `−e₀` 时 `‖C_t‖₂ = 0.0` 的反例，指向 `skeleton` req-7 的同一收窄。
- **`decompmoe-skeleton` req-6**：把「平坦于 `≤ 3.23e-16`」改为**分读法**的实测真值——总残差 `3.79758e-11`（9 点扫描最大）/ `1.16489e-14`（稠密扫描最大 @ `89.9100°`），纯求积残差 `6.8177e-16`（@ `81.34°`）/ `7.42803e-16`（@ `85.0525°`），并写明旧措辞不得再被复述。
- **`wayfinder` req-24**：把 `γ*` 改写为带推导式的形式（`σ(γ*) = (cap − 0.1)/31.9 = 0.498420062695924765`，`cap = phase_beta_max(3, 55_999) = 15.9996`），裕度改为 `−2.507862e-07`，并把 `1.41e-5` 明确为 **β 空间**、补出 γ 空间间隙 `1.7702503e-06`，派生因子改为 `≈ 3570`。
- **`src/decompmoe/schedule.py`**：注释里复刻的同一个错误 `γ*` 标注同步更正（实现行为不变）。
- **`decompmoe-skeleton` req-20**：γ-复位 worked example 与 Scenario 的容差由 `abs=1e-4` 收紧为 `abs=5e-6`（5 位十进制显示字面量的半单位），与 `wayfinder` req-26 的规则对齐，并写出精确真值 `ln(15/16) = −0.064538521137571081`。
- **`tests/test_schedule.py`**：同一条断言的容差由 `abs=1e-4` 收紧为 `abs=5e-6`（实现真值距字面量 `1.4788e-06`，远在容差内）。
- **`decompmoe-skeleton` req-20**：`beta_effective` / `phase_beta_max` 的签名声明改为与实现一致（3 个必需位置参数 + 可选 `total_steps`，默认 `100_000`），并声明被钉住的相位窗口是 `total_steps = 100_000` 下的那组。
- **`governance` req-gov-1 义务 7**：声明该估计量的**重算入口**——`voronoi_angle` 用私有 `torch.Generator` 从模块常量 `VORONOI_AREA_SEED` 播种，`torch.manual_seed` 对其无效，重跑必须逐种子设置该常量并重新调用；未声明入口的图值视为不可复算。
- **`governance` req-gov-1** 括注：把「moving the bisection outputs onto their canonical values」改为如实描述——实现返回 `1.173547425919682` / `1.1658476215515672` / `1.0205068247837297`，与精确根差 `3.53843862743e-14` / `3.3701362e-14` / `1.648804e-14` rad，与 `wayfinder` req-11、`skeleton` req-6 的既有记录一致。

**不新增任何 Requirement**，不新增/删除任何 anchor：全部是对既有 Requirement 的 `MODIFIED` 外科式更正。

## Impact

- 真相源：`wayfinder`（2 个 Requirement）、`decompmoe-skeleton`（2 个）、`governance`（1 个）——计数基线：`grep -c '^### Requirement:' openspec/changes/2026-10-29-fix-session-review-spec-math-f01-f08/specs/*/spec.md` = 5。
- 实现：`src/decompmoe/schedule.py` 仅改注释，**无行为变化**。
- 测试：`tests/test_schedule.py` 收紧 1 处容差；新增 `tests/test_spec_math_corrections.py` 守护本次更正的 5 个可复算量。
- 兼容性：F-05 的容差收紧要求 `gamma_reset_for_phase4(16.0)` 距 `ln(15/16)` 在 `5e-6` 内——实测差 `1.4788e-06`，**收紧后仍然成立**，不产生红灯。
- 范围外（明确不做）：审计报告 §1.5 声明的范围外事项；`src/decompmoe/**` 的实现质量评估；审计点名的其它历史漂移族。
