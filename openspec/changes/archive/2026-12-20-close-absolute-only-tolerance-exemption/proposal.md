# Proposal

## Why

`governance` req-gov-1 把「阈值须由该 dtype 的 eps 与量的尺度推导」写成了逐案枚举（obligation 3 的二分 `abs=1e-6`、obligation 7 的 Monte-Carlo `5σ`），而非一般义务。change `2026-10-13-generalize-numeric-comparison-tolerance-obligation`（commit `df4a1d2`）把「默认相对项显式可导出」「必须给容差」「负极性容差显式」「张量闭式用显式相对项」立为 req-gov-13..16 四条一般义务，却在 req-gov-13 末句把**绝对阈值一类整类豁免**：

> A comparator whose relative term defaults to absent (an absolute-only form) is not constrained by this Requirement.

这正是 `gradual-review-2026-10-07` OPX-1 桶条目 FIX-020（裁决 `PARTIALLY_REAL` / 处置 `OPENSPEC_CHANGE`）的残项：绝对阈值仍有「无需推导」的规范空白，而 `tests/test_metrics.py` 一类裸标量绝对阈值（FIX-029）正落在空白内。本 change 关闭该豁免并补齐绝对阈值的推导义务。

## What Changes

- **修改 `governance` req-gov-13**（delta MODIFIED）：末句不再豁免绝对值比较器，改为指向 req-gov-18；第二个 Scenario 的 THEN 同步改为「绝对值比较器不在此条判定，其绝对容差 MUST 满足 req-gov-18」
- **新增 `governance` req-gov-18**（delta ADDED）：绝对容差 MUST 声明为可导出的界 —— (a) dtype machine epsilon `eps·|x|`；(b) spec 声明显示精度的半单位 `½·10^{-k}`；(c) 派生统计界（req-gov-1 obligation 7 的 `5σ`）。另规定「严格低于该 dtype 在受保护量量级上分辨率的绝对容差 MUST NOT 当作精度声明」（worked example：float32 在 `|x| = 1` 的 eps `1.1920928955078125e-7`，`abs=1e-10` 低于它 `1192.09×`）
- **tests**：eps32 / eps64 / 比值 / 显示半单位四条数值闭式对账；req-gov-13 豁免已关闭的契约守卫；`tests/test_spec_citation_integrity.py` 的 `tracked` 登记 req-gov-13、req-gov-18
- **范围边界**：FIX-041（`req-gov-9` 编号空档）不在本 change —— 空档在归档 change 有明文记录（`REMOVED Requirements` 块与「不复用编号」决策），活 spec 无引用、归档副本按 req-gov-5 不回改，按 §7 改判 `NEVER_EXISTED` / `NO_ACTION` 处置，不建 change

## Capabilities

### New Capabilities

（无。本 change 不引入新 capability。）

### Modified Capabilities

- `governance`: 修改 req-gov-13「Default Relative Term In A Numerical Comparison Must Be Declared And Derived」（末句重定向）；新增 req-gov-18「Absolute Tolerance In A Numerical Comparison Must Be Derived And Declared」

## Impact

- **spec**：`openspec/specs/governance/spec.md`（req-gov-13 MODIFIED + req-gov-18 ADDED；anchor 按 req-gov-10 协议在 archive 后手术式补回）
- **tests**：新增 `tests/test_governance_absolute_tolerance.py`；`tests/test_spec_citation_integrity.py`（`tracked` 登记 + 重定向守卫）
- **src**：无改动
- **门禁**：`uv run python scripts/run_gates.py --change 2026-12-20-close-absolute-only-tolerance-exemption` 须 exit 0
- **不在范围**：FIX-029 的站点修复（`tests/test_metrics.py` 已在 commit `e5e6a5b` 走 float64 + `zero_tol` 形式改写）；FIX-041 不建 change
