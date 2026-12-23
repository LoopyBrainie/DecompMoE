# Tasks

## 1. 定位与基线

- [x] 1.1 Step 2 @Opsx-explorer 在 `077a658` 逐条复验 18 条（run `.pi/loop/runs/2026-12-23-session-review-2026-10-30-A-1.md`）
- [x] 1.2 去重：`F-14=A9` / `F-15=B2-11` / `F-20=B3-13` / `F-21=B4-12`；`B4-7`/`B4-13` 联动；`B3-17` 与 `A9` 部分重复
- [x] 1.3 复核 `AC-84` 已由 `31d9eec`（change `2026-12-20-fix-req11-collapse-threshold-condition`）消解 → 台账 §7 改判，不进 change
- [x] 1.4 复核 `F-01` 的 Requirement 正文已由 `a773a80` 修复，仅 Scenario 残句进 D10
- [x] 1.5 复核 `S-8` 与活跃 change `2026-10-19-fix-ne2-plateau-attribution` 的 `req-6` 整块 delta 重叠 → `UNVERIFIABLE` / `NO_ACTION`
- [x] 1.6 复核机械重叠 `A9` 为假阳性（活跃 change `proposal.md` 的自有缺陷行编号），已 `overlap --register` 到台账 §7

## 2. 实现

- [x] 2.1 D2 `governance` req-gov-1：bias 三元组统一 binary64 帧 + 帧说明
- [x] 2.2 D11 `governance` req-gov-1：`the ratios round identically either way` 改为事实陈述；`tests/test_sphere.py` docstring 同步
- [x] 2.3 D6 `governance` req-gov-5：`50.1` → `51.3`；req-gov-1 补 `N_e=17` pre-fix 字面量 `1.1658482974306132` provenance
- [x] 2.4 D5 `wayfinder` req-24：`γ*` float64 读数点名 cap 求值点（impl cap vs 字面 cap）
- [x] 2.5 D4 `wayfinder` req-30：`β_max = 32` 可达性按帧限定（正文 + Scenario）
- [x] 2.6 D7 `wayfinder` req-20 Notes + `decompmoe-skeleton` req-22 `D_chord` per-pair 说明
- [x] 2.7 D8 `wayfinder` req-12 + `decompmoe-skeleton` req-11：`λ(step)` 显式闭式
- [x] 2.8 D9 `wayfinder` req-32：resurrection MC seed-0 复算入口 + 重测值
- [x] 2.9 D3 `wayfinder` req-15：`WB = 0.0476` 历史无推导字面量标注 + `wayfinder/tickets/A6b-2.md` 回标
- [x] 2.10 D10 `decompmoe-skeleton` req-20 Scenario：float64 impl 帧措辞
- [x] 2.11 D12 新 `tests/test_spec_numeric_frame_fixes.py`（7 个数值闭式守卫）
- [x] 2.12 delta：`openspec/changes/2026-12-23-fix-spec-numeric-frames-and-closed-forms/specs/{governance,wayfinder,decompmoe-skeleton}/spec.md`（MODIFIED 共 11 个 Requirement block）

## 3. 验证

- [x] 3.1 `uv run pytest tests/test_spec_numeric_frame_fixes.py tests/test_spec_math_corrections.py -q` 全过
- [x] 3.2 `uv run pytest -q` 全量通过
- [x] 3.3 `openspec validate 2026-12-23-fix-spec-numeric-frames-and-closed-forms --type change --strict` valid

## 4. 门禁与归档

- [x] 4.1 `uv run python scripts/run_gates.py --change 2026-12-23-fix-spec-numeric-frames-and-closed-forms` → exit 0（839 passed, 1 skipped）
- [ ] 4.2 archive（anchor-ledger 协议）→ commit → merge → `loopctl close`

## 5. Step 5 · reviewer findings（Python-reviewer：REV-A1-01 … 11）

- [x] REV-A1-01 MAJOR（维度 1）：`D_chord` 反例「正交基见证」跨构型 → 同构型见证
- [x] REV-A1-02 MINOR（维度 1）：`WB = 0.0476` 仍在 MUST 句 → 移入非规范 Historical note
- [x] REV-A1-03 LOW（维度 1）：`1.58%`→`1.57%`；`1.25%`→`1.27%` + 基数
- [x] REV-A1-04 MINOR（维度 2）：`wayfinder/tickets/A6b-2.md:52` 表格行补 `(historical, …)`
- [x] REV-A1-05 LOW（维度 3）：`schedule.py` `gamma_reset_for_phase2` docstring 帧
- [x] REV-A1-06 LOW（维度 3）：`safeguards.py` `resurrect_expert` docstring `E‖ε‖₂`
- [x] REV-A1-07 MAJOR（维度 4）：`d_chord` 测试改同构型双侧对账
- [x] REV-A1-08 MAJOR（维度 4）：resurrection MC 测试 5σ + 调实现 + 闭式 0.196901 断言
- [x] REV-A1-09 MINOR（维度 4）：sigma 测试 nextafter 边界 + `beta.inverse_temperature`
- [x] REV-A1-10 MINOR（维度 4）：补 D11 / D6 / D10 数值守卫
- [x] REV-A1-11 LOW（维度 4）：`abs` 收到显示字面量半单位以内

## 6. Step 6 · 修复与复验

- [x] 6.1 11 条 findings 全部修复；delta 重新生成；`openspec validate --strict` valid
- [x] 6.2 `uv run pytest tests/test_spec_numeric_frame_fixes.py -q` → 10 passed
- [x] 6.3 全量 `uv run python scripts/run_gates.py --change …` 复跑 exit 0
