# Tasks

## 1. 定位与基线

- [x] 1.1 Step 2 @Opsx-explorer 在 `5138528` 逐条复验 14 entries（run `.pi/loop/runs/2026-12-23-session-review-2026-10-30-A-3.md`）
- [x] 1.2 §5.2 复验：审计 80 coordinates 中 73 assertions 仍缺字面 `actual=`（7 已修）
- [x] 1.3 §5.4 复验：9 sites `pytest.approx(..., rel=R)` 无 `abs=`
- [x] 1.4 §5.3 / §5.5 复验：3 sites `abs=0`（浮点闭式 + `rel=`）；§5.5 严格 AST 37 sites 且审计原文数字矛盾
- [x] 1.5 F-05 复验：`ln(15/16)` 字面量无「读 spec 文本 → 复算」守卫；已有 3 处别的守卫
- [x] 1.6 FIX-023 复验：`wayfinder/tickets/A6b-1.md:35` 仍无 `(historical` 标注；审计所引 Resolution `:120` 实为 `:119`
- [x] 1.7 其余 8 entries（OPX-4, FIX-013, FIX-010, AC-19, FIX-015, FIX-021, FIX-041, F-06）逐条对照 `governance` spec 条文 → `NO_ACTION`（D5）

## 2. 实现

- [x] 2.1 D2 §5.2：73 assertions 消息补字面 `actual=`（`f"actual={left!r}; " + old_msg`），UTF-8 字节偏移切片
- [x] 2.2 D2：去掉 24 处原消息开头的冗余 `actual ` / `actual_` 前缀词
- [x] 2.3 D3 F-05：新 `tests/test_spec_numeric_text_guards.py`（4 tests）
- [x] 2.4 D4 FIX-023：`wayfinder/tickets/A6b-1.md:35` 补 `(historical, …; superseded by spec req-14 … (#req-14) via … design.md Decision 4)` 标注
- [x] 2.5 §5.4：9 sites 的 `pytest.approx(..., rel=R)` 补 `abs=R * expected`（判定等价）
- [x] 2.6 `.openspec.yaml`：`skip_specs: true`（不改 Requirement 文本）

## 3. 验证

- [x] 3.1 `uv run pytest tests/test_spec_numeric_text_guards.py -q` → 4 passed
- [x] 3.2 `uv run pytest tests/ -q` → 851 passed, 1 skipped
- [x] 3.3 `uv run python scripts/run_gates.py`（repo-wide）→ exit 0
- [x] 3.4 `openspec validate 2026-12-23-harden-governance-gates-and-protocol-scope --type change --strict` valid（`skip_specs` set，zero delta accepted）

## 4. 门禁与归档

- [x] 4.1 `uv run python scripts/run_gates.py --change 2026-12-23-harden-governance-gates-and-protocol-scope` → exit 0（855 passed, 1 skipped）
- [ ] 4.2 archive（anchor-ledger 协议）→ commit → merge → `loopctl close`

## 5. Step 6 · reviewer findings（Python-reviewer）

Step 5 复核（Python-reviewer，2 MAJOR / 3 MINOR / 1 LOW）全部修复：

- [x] REV-A3-01 MAJOR · `test_five_decimal_display_literals_recompute` 不读 spec、不调 `gamma_reset_for_phase4` → 从两份 spec 抽取全部 4 处 `−0.06454`（2+2，含 ASCII `-0.06454` 1 处）→ `round(schedule.gamma_reset_for_phase4(16.0), 5) == literal` + `pytest.approx(literal, abs=5e-6)`
- [x] REV-A3-02 MAJOR · skeleton 的 impl-frame / exact 字面量各有两份副本，原测试只做成员检查 → 改为 `findall` 后 `len == 2` 逐条对账（`math.log(15) − math.log(16)` 18 位；`mp.nstr(mp.log(15/16), 30)` 前缀）；两帧不相等断言保留
- [x] REV-A3-03 MINOR · wayfinder 实际 3 处 `−0.0645385`，原 `>= 2` → 改为 `== 3`，并加 skeleton 2 处 7-decimal 显示（共 5 处全检查）
- [x] REV-A3-04 MINOR · 新守卫 2 处断言失败消息缺字面 `actual=` + 手写 `abs(...) <= 5e-6` → 全部消息改 `f"actual={...!r}; ..."`；`abs(...) <= 5e-6` 改 `pytest.approx(literal, abs=5e-6)`；保留 `round(value, 5) == literal`
- [x] REV-A3-05 MINOR · §5.4 的 2 sites（`PLATEAU_HALF_WIDTH` / `sqrt(ULP53)/b_half`）`abs=rel*expected` 把原有效容差 1e-12 收紧 949×/62× → 改 `abs=1e-12`（pytest 仅 `rel=` 的隐式默认）保持原判据；proposal/design 措辞同步
- [x] REV-A3-06 LOW · `mp.dps = 80` 全局写 → `with mp.workdps(80):`

复跑：`uv run pytest tests/test_spec_numeric_text_guards.py -q` → 4 passed；`uv run python scripts/run_gates.py --change …` → **exit 0（855 passed, 1 skipped）**