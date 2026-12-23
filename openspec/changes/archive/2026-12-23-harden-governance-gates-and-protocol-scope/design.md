# Design — 2026-12-23-harden-governance-gates-and-protocol-scope

## Context

bucket `session-review-2026-10-30` A-3（14 entries）在 `5138528` 经 Step 2 @Opsx-explorer 逐条复验；实测命令与输出在 `.pi/loop/runs/2026-12-23-session-review-2026-10-30-A-3.md`。
本 change 只做「能在 spec 文本下确定性修掉」的部分；其余按 `governance` spec 的明文条款在台账 §7 改判（D5）。

## Decisions

### D1 · 范围：4 项进 change，10 项按 spec 文本在 §7 改判

进 change：§5.2、§5.4、F-05、FIX-023。
按 spec 文本改判（§7）：OPX-4、FIX-013、FIX-010、AC-19、FIX-015、FIX-021、FIX-041、F-06、§5.3、§5.5。

### D2 · §5.2：给 73 条断言消息补字面 `actual=`

`governance` req-gov-1 义务 5 原文：「Every assertion described in obligations 1, 2, 3 and 7 (and the frame-disambiguation obligation 4) MUST embed `f"actual={...}"` in its failure message」。审计 80 coordinates 中 73 个在 HEAD 仍缺字面 `actual=`（值已内嵌但措辞为 `actual X = {...}` / `actual_deg=` / `… = {...}`）。

修法：AST 定位 73 Assert 的 `msg` 节点，取其左边比较对象 `left` 的源码，把消息表达式改为

```
f"actual={left!r}; " + (<原消息表达式>)
```

- 73 assertions 的消息一律以 `actual={<left>!r}; ` 开头 → 字面 `actual=` 必现，且展示的值就是被断言的实际值；
- 原消息文本一字不改地保留（折叠子串，不丢信息）；原消息若以 `actual ` / `actual_` 开头（24 sites），只去掉该冗余前缀词；
- 用 UTF-8 **字节**偏移（`ast` 的 `col_offset` 是 UTF-8 字节，非字符）切片改写；
- 迁移后 `uv run pytest tests/ -q` → 851 passed, 1 skipped；`run_gates.py` exit 0。

### D3 · F-05：读 spec 文本 → 复算 `ln(15/16)` 的数值守卫

已有守卫覆盖 gov req-gov-1 provenance / skeleton req-6 / gov req-gov-18；但 `ln(15/16)` 的 spec 字面量无守卫（审计的「没有任何守卫检查 spec 数值」全称断言已漂移收窄）。

新 `tests/test_spec_numeric_text_guards.py`（4 tests）：
- `wayfinder` 文本中 `ln(15/16) ≈ −0.0645385...` 的显示字面量 == `f"{math.log(15/16):.7f}"`（3 sites 全检查）；
- skeleton 文本的 impl-frame 读数字面量 `−0.064538521137571081` == `f"{math.log(15) - math.log(16):.18f}"`，并断 `math.log(15/16) != float(claimed)`（两帧不相同）；
- skeleton 的 exact-value 字面量 `−0.06453852113757117167292391568` == `mp.nstr(mp.log(15/16), 30)` 的前缀；
- 5-decimal 显示钉 `−0.06454` 是 impl-frame 值的 `round(...,5)` 且在 `abs ≤ 5e-6` 内。

### D4 · FIX-023：ticket `A6b-1.md:35` 的 `(historical, …)` 标注

`wayfinder/tickets/A6b-1.md:35`「竞争动力学辅助 β 更新」位于 Phase 3 段且无标注。`wayfinder` req-14「Five-Phase Time-Driven Schedule」明文规定 Phase 3 的 β 语义（"the gradient channel remains Frozen for `(c_i)` (only `β_i` is unfrozen)"、operational β ramp `4.0 → 16.0`），spec 无「竞争动力学」项。

按 `req-gov-2` 规范形态补：
`*(historical, competitive-dynamics β update reading; superseded by spec req-14 Five-Phase Time-Driven Schedule (#req-14) via \`2026-12-23-harden-governance-gates-and-protocol-scope\` design.md Decision 4 — Phase 3 unfreezes only \`β_i\` with the operational β ramp 4.0 → 16.0 and no competitive-dynamics term exists in spec)*`
不改历史原文；并记：审计所引 Resolution coordinate `:120` 实为 `:119`（原文错 1 line）。

### D5 · 10 项按现行 spec 文本改判（§7 行，无文件改动）

- **OPX-4 / FIX-013**：`req-gov-6` clause 3a 明文「MUST otherwise be **counted and reported as ambiguous** rather than silently accepted. … **not by hard failure**」→ ambiguous 34 只计数不失败、C4 ambiguous skipped 331 是 design；`binding_form()` 的 qualifier 分支按 clause 1a 即「绑定」；定量指控「不足六分之一」被实测推翻（C4 judged 602/952 = 63.2%）。`PARTIALLY_REAL` / `NO_ACTION`。
- **FIX-010**：`scripts/lint_pointer_detector.py` 的 `LIVE_MIN_RATIO = 200` 相对比值 floor 是代码明文设计（"Deliberately NOT an absolute constant"）；POSIX 退化半已消（84 checks pass, exit 0）。`PARTIALLY_REAL` / `NO_ACTION`。
- **AC-19**：`req-gov-10` 的 anchor-ledger 协议已建；`d6e7213..HEAD` 9 archived changes 的 before==after 全相同；live anchor 76；上游 `openspec archive` 吞 anchor 是外部 CLI 行为。`PARTIALLY_REAL` / `NO_ACTION`。
- **FIX-015 / FIX-021 / FIX-041 / F-06**：目标全在 `openspec/changes/archive/**`；`req-gov-5` Scenario「Archive copies are not retro-edited」（archived copy MUST be left byte-identical）+ `req-gov-6` clause 7「`openspec/changes/**` is NOT scanned」。`STILL_REAL` / `NO_ACTION`（保留并登记）。
- **§5.3**：`req-gov-1` 义务 1 明文限定**整数闭式**；3 sites 均为浮点闭式且带 `rel=`（`req-gov-14` 满足）。`PARTIALLY_REAL` / `NO_ACTION`。
- **§5.5**：审计自判 19 合规 + 8「可精确表示常量 / 有意精确钉」并明言「不建议与义务 2 混为一谈」；原文数字自相矛盾（27 vs 28）；HEAD 严格 AST 37 sites，4dp `round(...) ==` 属义务 2 明文例外。`PARTIALLY_REAL` / `NO_ACTION`。

### D6 · 测试 / 门禁

- 新 `tests/test_spec_numeric_text_guards.py`（4 tests）全部数值复算，无文字断言；
- §5.2 迁移后重跑全量 pytest；§5.4 补的 `abs=` 判定等价：7 sites `abs = rel × expected`、2 sites `abs = 1e-12`（pytest 仅 `rel=` 时的隐式默认），`max(rel·|v|, abs)` 不变，行为不变；
- `skip_specs: true`（不改 Requirement 文本，无 delta）；
- anchor-ledger before/after 76 == 76；change gate exit 0 → archive → commit → `--ff-only` merge → `loopctl close`。

## Risks / Out of scope

- 未做「把归档历史 retro-edit」、未改 clause 3a 政策、未改 `LIVE_MIN_RATIO`、未建新的归档阻塞闸门（D5 判为 NO_ACTION，若要改需另开 change + 用户裁决）。
- 审计所引 FIX-023 coordinate `:120` 是错的（实为 `:119`），不影响标注目标。