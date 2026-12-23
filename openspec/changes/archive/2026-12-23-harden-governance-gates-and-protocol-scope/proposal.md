## Why

`session-review-2026-10-30` A-3 桶（14 entries: F-05, F-06, AC-19, OPX-4, FIX-010, FIX-013, FIX-015, FIX-021, FIX-041, FIX-023, §5.2, §5.3, §5.4, §5.5）在 `5138528` 经 Step 2 @Opsx-explorer 逐条复验（实测见 `.pi/loop/runs/2026-12-23-session-review-2026-10-30-A-3.md`）。

可修项（本 change）：

- **§5.2**（D2：有失败信息但无字面 `actual=`）：审计 80 coordinates 中 73 个仍缺字面 `actual=`；`governance` req-gov-1 义务 5 明文 MUST embed `f"actual={...}"` → 给这 73 assertions 的消息补字面 `actual=`。
- **§5.4**（`pytest.approx` 只给 `rel=` 不给 `abs=`，9 sites）：义务 2 的 `abs=` 形式 + `req-gov-14` 的「至少一个容差」→ 给 9 sites 补 `abs=`：7 sites 取 `abs = rel × expected`（pytest 取 `max(rel·|v|, abs)`，判定等价）；另 2 sites（`PLATEAU_HALF_WIDTH` 与 `sqrt(ULP53)/b_half`）取 pytest 默认绝对容差 `abs=1e-12`（若用 `rel × expected` 会把原有效容差 1e-12 收紧 949×/62×）→ 判定等价、行为不变。
- **F-05**（门禁挡不住 spec 数值错误；审计全称断言已漂移收窄）：已有 `test_spec_citation_integrity.py` / `test_sphere_docstring_numeric_recompute.py` / `test_governance_absolute_tolerance.py` 三处读 spec 文本复算的守卫；但 `ln(15/16)` 一类 spec 字面量仍无守卫 → 新 `tests/test_spec_numeric_text_guards.py`：从 `openspec/specs/**` 读文本复算 `ln(15/16)`（`wayfinder` 3 sites `≈ −0.0645385`、skeleton impl-frame 18 位 `−0.064538521137571081`、exact 值 29 位、5-decimal 显示钉 `−0.06454`）。
- **FIX-023**（ticket `wayfinder/tickets/A6b-1.md:35` 缺 `(historical)` 标注）：按 `req-gov-2` 规范形态补 `(historical, …; superseded by spec req-14 Five-Phase Time-Driven Schedule (#req-14) via \`2026-12-23-harden-governance-gates-and-protocol-scope\` design.md Decision 4)`；并记审计所引 Resolution coordinate `:120` 实为 `:119`（原文错 1 line）。

按 spec 文本改判（不动文件，台账 §7）：

- **OPX-4**：`req-gov-6` clause 3a 明文「counted and reported as ambiguous … **not by hard failure**」→ ambiguous 34 只计数不失败是 design；`binding_form()` 的 qualifier 分支按 clause 1a 即「绑定」；定量指控（「不足六分之一」）被实测推翻（C4 judged 602/952 = 63.2%）。
- **FIX-013**：同一 clause 3a 政策（C4 ambiguous skipped 331）。
- **FIX-010**：`scripts/lint_pointer_detector.py` 的 `LIVE_MIN_RATIO = 200` 相对比值 floor 是代码显式设计（注释 "Deliberately NOT an absolute constant"）；POSIX 退化半已消（84 checks pass, exit 0）。
- **AC-19**：`req-gov-10` 的 anchor-ledger 协议已建；`d6e7213..HEAD` 9 archived changes 的 before==after 全相同、live anchor 76；上游 `openspec archive` 吞 anchor 是外部 CLI 行为。
- **FIX-015 / FIX-021 / FIX-041 / F-06**：目标全在 `openspec/changes/archive/**`；`req-gov-5` Scenario「Archive copies are not retro-edited」（byte-identical）与 `req-gov-6` clause 7「`openspec/changes/**` is NOT scanned」→ 不改历史。
- **§5.3**（`pytest.approx(..., abs=0)`，3 sites）：`req-gov-1` 义务 1 明文限定 **整数闭式**（"Closed-form integer claims … NOT `pytest.approx(...)` in any form"）；3 sites 均为浮点闭式且带 `rel=`（`req-gov-14` 满足）→ 不算违规。
- **§5.5**（浮点裸 `==`）：审计自判 19 处合规 + 8 处「可精确表示常量 / 有意精确钉」并明言「不建议与义务 2 混为一谈」；原文数字自相矛盾（27 vs 28 vs 19+8）；HEAD 严格 AST 实测 37 sites，其中 4dp `round(...) ==` 属义务 2 明文例外。

## What Changes

- `tests/`：73 assertions 的消息补字面 `actual=`（`f"actual={left!r}; " + old_msg`）；9 sites 的 `pytest.approx(..., rel=R)` 补 `abs=R * expected`。
- 新 `tests/test_spec_numeric_text_guards.py`（4 个数值复算守卫）。
- `wayfinder/tickets/A6b-1.md:35`：`(historical, …)` 标注。

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

（无 —— `.openspec.yaml` 设 `skip_specs: true`；本 change 不改任何 Requirement 文本）

## Impact

- Affected：`tests/*.py`（message 文本 + 9 sites 的 `abs=`）、`wayfinder/tickets/A6b-1.md`、`tests/test_spec_numeric_text_guards.py`（新）
- Evidence：`.pi/loop/runs/2026-12-23-session-review-2026-10-30-A-3.md`；`.audit/session-review-2026-10-30/lists/opsx-changes.md` A-3 桶
- Risk：纯断言消息 + 等价容差（`max(rel·|v|, abs)` 不变）+ 新守卫；无行为改动