# Proposal

## Why

`openspec/specs/governance/spec.md` 的 `req-gov-4` Ticket Advisory Boundary 把「ticket 值被 spec 取代时 MUST 补 `(historical, ...)` 标注」定为**硬义务**，但**没有任何机器检查**。审计条目 UD-04 把这条残余记为「非约束制品的维护义务没有检查点、也没有 lint 覆盖」，实测成立：`scripts/lint_ticket_annotation_form.py` 只管**已存在标注的形式**（`V-ANCHOR` / `V-DECISION`），其 docstring 明写刻意不断言 EXISTENCE、不断言 DRIFT，理由是「DRIFT 需要一个不存在的 spec↔ticket 关联键」。

**该前提经实测不成立。** 关联键的两半都已经在机器可读的位置上：

- **spec 侧**：三个能力的 Requirement 的顶层 `**Source:**` 字段承载 backtick 包裹的 ticket 反链，实测 wayfinder 43 条、decompmoe-skeleton 4 条、governance 1 条，覆盖 23 张 ticket 中的 21 张（`WF-1.md` / `WF-2.md` 无 requirement 归属）；`scripts/lint_no_source_field_drift.py` 已经有一个解析这些字段并强制「主反链居首」的 tokenizer。
- **ticket 侧**：`(historical, ...)` 标注自身就声明了取代来源，形如 `superseded by spec req-N <Requirement title> (#req-N)`。实测 `wayfinder/tickets/**` 现有 26 处标注、13 处未引用 change/Decision。

缺的不是键，是**把键抽出来、把两边的值比一比、然后让它变成一道能红的门禁**。这条残余同时是 UD-04 在 HEAD 上仅存的真实成分（前半「CLAUDE.md 同时声明非约束与必须维护」已被 `req-gov-4` 的语义分层证否；后半「ticket 漂移无机器检查」成立）。

## What Changes

- **新增治理契约** `req-gov-13` Ticket Drift Guard — Association Key And Value Comparison，写明：关联键的定义与来源（`Source:` 字段 + ticket 侧标注，双向）、可比较量词词表、等价判定（4 位有效数字）、豁免面（marker 化，禁止文件级登记表）、作用域（ticket + spec，archive 不扫）、以及义务（ticket 值与所绑 Requirement 冲突时 MUST 带指向该 Requirement 的规范标注）。
- **新增库** `scripts/ticket_drift.py`：关联键抽取、量词-值抽取、值比较、普查统计。
- **新增门禁** `scripts/lint_ticket_drift.py`：扫描 `wayfinder/tickets/**` 与 spec 的 Requirement 正文，违规 exit 非零；由 `scripts/lint_*.py` glob 自动发现，故**不改 `scripts/run_gates.py`、不改 `CLAUDE.md` 的 lint 清单**。
- **新增测试** `tests/test_ticket_drift.py`（库级）与 `tests/test_lint_ticket_drift.py`（门禁级，含变异测试与真空绿防护）。
- **（条件）补齐 ticket 标注**：若普查在当前树上发现未被标注的漂移站点，则按 `req-gov-2` 的规范形式补 `(historical, ...)` 标注；ticket 是 advisory，**默认补标注不改语义**。
- **不改任何既有 Requirement 语义**：本 change 只新增一条 Requirement，不 MODIFIED 任何既有条款。

## Capabilities

### New Capabilities

无。

### Modified Capabilities

- `governance`: 新增 `req-gov-13`（Ticket Drift Guard — Association Key And Value Comparison）——新增契约，不改既有条款。

## Impact

- **新增**：`openspec/changes/2026-10-25-add-ticket-drift-guard/` 下的 `specs/governance/spec.md` delta；`scripts/ticket_drift.py`；`scripts/lint_ticket_drift.py`；`tests/test_ticket_drift.py`；`tests/test_lint_ticket_drift.py`。
- **可能改动**：`wayfinder/tickets/*.md`——仅在普查发现真实未标注漂移时补 `(historical, ...)` 标注，语义不变。
- **不触碰**：`src/**`、`tests/**` 的既有断言；`openspec/specs/wayfinder/spec.md`、`decompmoe-skeleton/spec.md`；`openspec/changes/archive/**`（只读历史，`req-gov-5` / `req-gov-6` clause 7）；`.audit/**`。
- **无 API / 依赖变更**：仅用标准库 + `git` + 既有 `scripts/pointer_scan.py` 风格的纯函数模块，不引入第三方 Markdown 解析依赖（本仓只依赖 torch / torchvision）。
- **门禁影响面**：新增 lint 会被 `scripts/run_gates.py` 的 glob 自动发现（`req-gov-7`）；新 Requirement 会改变 governance 的 anchor 计数，归档须走 `req-gov-10` 的「写账本 → 归档 → 比对 → 手术式补回 → 复测」，**严禁重跑 archive 来修 anchor**。
- **不执行训练、不跑 baseline**（`CLAUDE.md` §7 out of scope）。
