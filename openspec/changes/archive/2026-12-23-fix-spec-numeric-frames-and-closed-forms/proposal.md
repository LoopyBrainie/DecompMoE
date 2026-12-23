## Why

`session-review-2026-10-30` A-1 桶（拟入 change `fix-spec-numeric-frames-and-closed-forms`，18 条可认领）声称三份 spec 的**数学陈述**存在成组的帧混用 / 闭式缺失 / provenance 缺陷。Step 2 @Opsx-explorer 在 `077a658` 逐条复验后确认主要成立，同时订正了审计自身的若干数值错误（详见 `design.md` 与 `.pi/loop/runs/2026-12-23-session-review-2026-10-30-A-1.md`）：

- 18 条里有 4 组同缺陷双记（`F-14=A9`、`F-15=B2-11`、`F-20=B3-13`、`F-21=B4-12`），`B4-7`/`B4-13` 联动，`B3-17` 与 `A9` 部分重复（基线 `077a658`，`loopctl show --audit session-review-2026-10-30 --bucket A-1`）。
- `AC-84` 已由 `31d9eec`（change `2026-12-20-fix-req11-collapse-threshold-condition`）消解；`F-01` 的 Requirement 正文已由 `a773a80`（change `2026-12-20-fix-a1-numeric-guard-residuals`）修复，仅 Scenario 残句仍留。
- `S-8` 审计自陈 `UNVERIFIABLE_BY_ESTIMATOR` 且「不判为缺陷」，并与活跃 change `2026-10-19-fix-ne2-plateau-attribution`（重写 `decompmoe-skeleton` req-6 整块）重叠——本轮不碰 `req-6`。

## What Changes

- `governance` req-gov-1：角度域 bias 三元组统一到同一 binary64 帧（`3.53843862743e-14` / `3.37199205163e-14` / `1.64593646749e-14`）；「the ratios round identically either way」改为事实陈述（第三对不成立）；补 `(N_e=17)` pre-fix 输出字面量 `1.1658482974306132` 的 provenance。
- `governance` req-gov-5：C1 实例的 decimal-place 数 `50.1` → `51.3`。
- `wayfinder` req-12 / `decompmoe-skeleton` req-11：`λ(step)` 写出显式闭式。
- `wayfinder` req-15：`WB = 0.0476` 标为无推导历史字面量并点明与 `E[L_sep] = 1/d_c = 0.0625` 冲突；`wayfinder/tickets/A6b-2.md` 回标 `(historical, …)`。
- `wayfinder` req-20 / `decompmoe-skeleton` req-22：`D_chord = √(2 · versine)` 改为 per-pair 说明并镜像到 skeleton。
- `wayfinder` req-24：`γ*` 的 float64 读数点名它的 cap 求值点（impl cap `15.999600000000001` → `−0.006319770250253427`；字面 cap `15.9996` → `−0.006319770250253539`）。
- `wayfinder` req-30：`β_max = 32` 的可达性按帧限定（实数帧是上确界；float64 帧从 `γ ≥ 36.73680056967711` 起 `β == 32.0` 可达）。
- `wayfinder` req-32：`resurrection` 的 MC 读数补 seed-0 复算入口并改为 seed-0 重测值。
- `decompmoe-skeleton` req-20：`ln(15/16)` 的 Scenario 措辞改标 float64 impl 帧（非 exact）。
- 新 `tests/test_spec_numeric_frame_fixes.py` 钉住上述修正值；`tests/test_sphere.py` docstring 同步。

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

- `governance`: req-gov-1, req-gov-5
- `wayfinder`: req-12, req-15, req-20, req-24, req-30, req-32
- `decompmoe-skeleton`: req-11, req-20, req-22

## Impact

- **Affected**：`openspec/specs/{governance,wayfinder,decompmoe-skeleton}/spec.md`；`wayfinder/tickets/A6b-2.md`；`tests/test_spec_numeric_frame_fixes.py`（新）；`tests/test_sphere.py`（docstring 一句）；`src/` 无行为改动
- **Evidence**：`.pi/loop/runs/2026-12-23-session-review-2026-10-30-A-1.md`；`.audit/session-review-2026-10-30/lists/opsx-changes.md` A-1 桶
- **Risk**：只改 spec 数值帧 / 措辞 / provenance，不改任何闭式或实现行为；`S-8` 与 `req-6` 留给活跃 change `2026-10-19-fix-ne2-plateau-attribution`