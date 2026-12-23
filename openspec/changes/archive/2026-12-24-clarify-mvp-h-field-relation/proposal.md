## Why

`spec-math-audit` A-4 桶条目 **A-S12**（`.audit/spec-math-audit/spec-math-audit.md:213`，cycle-6 `req-11` axis-b finding 2）：wayfinder `Req 11`（`openspec/specs/wayfinder/spec.md:256`）的 MVP 超参列表同时列 `H = 8` 与 `H_kv = 8`，而 `MVPConfig`（`openspec/specs/decompmoe-skeleton/spec.md` `req-21`）只携带 `H_kv`、没有独立的 `H` 字段——审计称「spec ↔ src 字段集不完全对称」，并建议给 `MVPConfig` 加 `H: int = 8`。

Step 2 explorer 复验后的事实表明：**不能加字段，也没必要**。

- `decompmoe-skeleton` `req-21` 的 Scenario「MVPConfig field set is exactly the geometric constants plus β_initial」把字段集**精确钉死**为 11 个名字（不含 `H`），`tests/test_config.py:40-69` 已用 bare `==` 守这套集合；加一个 `H` 字段会直接升级为公共 API 变更并打破该 Scenario。
- `H` 在 MVP 的功能关系已被 wayfinder 写明：`Req 2`（`openspec/specs/wayfinder/spec.md:24` 附近）写「`H_kv = H = 8`（GQA degenerates to MHA at MVP scale per `Req 11`）」，`Req 11` 的 assumption 2（`openspec/specs/wayfinder/spec.md:272`）写「GQA degenerates to MHA at MVP scale — `H_kv · d_k = 8 · 128 = 1024 = d_model`」。`src/` 无任何 `cfg.H` 使用点（`grep` 0 命中），功能正确。
- 真正的缺口是 **spec 文本没有明确说出「`H` 不是 `MVPConfig` 字段，由 `H_kv` 承载」** ——读者（与审计）会把它读成字段集缺口。

因此按 ⚡ 2026-12-23 规则（错误点来自 spec 内 → 用 change + 同步修改），本 change 只做**一行 spec 澄清**：在 `decompmoe-skeleton` `req-21` 的「MVPConfig carries only GEOMETRIC constants」段落后补一句，明写 `H` 不是独立 `MVPConfig` 字段、MVP 下 `H = H_kv = 8`、加字段会打破下方 Scenario 精确钉死的 11 字段集合。

## What Changes

- `decompmoe-skeleton` `req-21`：补一段澄清文字（`H = 8` 不是独立 `MVPConfig` 字段，由 `H_kv` 承载；引用 wayfinder `Req 11` `#req-11` 与 `Req 2` `#req-2`）。正文其余与场景不动；字段集仍是 11 个。

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

- `decompmoe-skeleton`: req-21

## Impact

- **Affected**：`openspec/specs/decompmoe-skeleton/spec.md`（仅 `req-21` 一段）
- **Not affected**：`src/decompmoe/config.py`（`MVPConfig` 不加字段）、`tests/test_config.py`、wayfinder spec（`Req 2` / `Req 11` 已写明 `H_kv = H = 8`，不越 capability 改）
- **Evidence**：`.pi/loop/runs/2026-12-24-spec-math-audit-A-4.md`；`.audit/spec-math-audit/lists/opsx-changes.md` A-4 桶 A-S12
- **Risk**：纯文本澄清，零行为改动；`req-21` 的 `**Source:**` 与 anchor 不动