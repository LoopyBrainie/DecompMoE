## Why

`session-review-2026-10-30` A-2 桶（6 条：A10, B4-11, AC-88, AC-95, FIX-020, FIX-042）在 `3967458` 逐条复验（Step 2 @Opsx-explorer，见 `.pi/loop/runs/2026-12-23-session-review-2026-10-30-A-2.md`）：

- A10（governance vs wayfinder 角度域 bias）已由 `3967458`（change `2026-12-23-fix-spec-numeric-frames-and-closed-forms`）消解；AC-88（wayfinder `per L130` 指针）已由 `89e31b2`（change `2026-12-20-fix-a4-wayfinder-raw-line-pointer-residual`）消解；FIX-020 的豁免半已由 `077a658`（`req-gov-18`）消解，`req-gov-9` 缺号是 2026-10-03 有意的 `## REMOVED Requirements`（`Migration: Superseded by req-gov-10`）→ 三条只做台账 §7 改判，不进本 change。
- FIX-042（20 条 `SOURCE_EXEMPTIONS`）是状态登记、非缺陷（`2026-10-03-fix-a5-review-findings-round-2` D4「登记豁免，不造 lineage」+ `req-gov-11`）→ 台账 §7 `STILL_REAL` / `NO_ACTION`。
- B4-11 仍开放：`decompmoe-skeleton` req-22 声称八指标闭式 `MUST match the master wayfinder Req 20 verbatim`（req-23 重复「verbatim mirror」），实测 `L_sep` 等价式、`UR` union 从句、`D_chord` Notes 及 `R_H`/`S_load`/`SP`/`CG` 限定从句均不等价；同族 `req-3`（wayfinder Req 19）与 `req-11`（wayfinder Req 12）的 `(Matches master … verbatim.)` 亦为假。闭式本身数学等价。
- AC-95 仍开放：`wayfinder/map.md:67` 的「当前实况 … 103 Scenarios」落后实测（117），且 103 → 116 → 117 已第三次复发。

## What Changes

- `decompmoe-skeleton` req-22 / req-23 / req-3 / req-11：把「verbatim mirror / matches master … verbatim」强断言降级为「闭式**数学等价**；**不是** verbatim 副本」（闭式 MUST 本身不改、不放松行为）。
- `wayfinder/map.md`：把该行的「当前实况 … 103 Scenarios」改写为历史快照注记并**不再声称实时计数**（以 `openspec/specs/wayfinder/spec.md` 实数为准）。
- 新 `tests/test_skeleton_verbatim_claims.py`：断言强断言消失、数学等价措辞在位、map.md 不再声称实时计数。

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

- `decompmoe-skeleton`: req-3, req-11, req-22, req-23

## Impact

- **Affected**：`openspec/specs/decompmoe-skeleton/spec.md`；`wayfinder/map.md`；`tests/test_skeleton_verbatim_claims.py`（新）；`src/` 无改动
- **Evidence**：`.pi/loop/runs/2026-12-23-session-review-2026-10-30-A-2.md`；`.audit/session-review-2026-10-30/lists/opsx-changes.md` A-2 桶
- **Risk**：纯措辞 / 元数据修订，不改任何闭式、阈值或行为；A10/AC-88/FIX-020/FIX-042 仅台账改判