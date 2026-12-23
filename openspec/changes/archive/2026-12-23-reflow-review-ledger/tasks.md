# Tasks

## 1. 定位与基线

- [x] 1.1 Step 2 @Opsx-explorer 在 `18b756a` 逐条复验 6 条（run `.pi/loop/runs/2026-12-23-session-review-2026-10-30-A-4.md`）
- [x] 1.2 UD-06 复验：`git show audit/sdd-review-2026-09-04:REVIEW-LEDGER.md | wc -l` = 312；sha256 = `adae0d55…`；dev 树 0 命中；`.audit/wayfinder-opsx-code-review/REVIEW-LEDGER.md` 逐字节相同
- [x] 1.3 `f8e5b26` 同 commit 含 `LOOPS.md` 63 行；dev `LOOPS.md` 201 行（新版）→ 拆分，不并
- [x] 1.4 用户裁决记录：`.pi/loop/inbox.md` 🟡 A-4 答复（Q-A4-1~7）

## 2. 实现

- [x] 2.1 从 `audit/sdd-review-2026-09-04:REVIEW-LEDGER.md` 取 blob 逐字节落盘到仓库根 `REVIEW-LEDGER.md`
- [x] 2.2 `sha256sum REVIEW-LEDGER.md` == `adae0d559b35e512dd2883bfc8cd25bf9a2ca677c1b2a10eda14ef6fdd58879e`
- [x] 2.3 `.openspec.yaml`：`skip_specs: true`（不改 Requirement 文本）

## 3. 验证

- [x] 3.1 `git status --porcelain` 只含 `REVIEW-LEDGER.md` + change 目录（`LOOPS.md` 零改动）
- [x] 3.2 `uv run python scripts/run_gates.py --change 2026-12-23-reflow-review-ledger` → exit 0
- [x] 3.3 `openspec validate 2026-12-23-reflow-review-ledger --type change --strict` valid

## 3b. reviewer findings 修复（Step 6）

- [x] REV-A4-01：design.md D2 补历史快照声明 + 5 行 superseded 对照表（含复算基线）；proposal.md 同步一句
- [x] REV-A4-02：design.md D3 改为「提交前 `git status --porcelain` 白名单 + 提交后/归档前 `git diff --name-only`」并注明归档后路径
- [x] REV-A4-03：design.md D2 逐字引用 Q-A4-4 原文 + 列全 7 行（补 L308）+ 写明 Decision 与残留风险

## 3c. repo-wide 门禁修复（pointer_scan）

- [x] root `REVIEW-LEDGER.md` 在 `scripts/pointer_scan.py` 扫描面内 → 23 处 stale 指针报 actionable → `lint_pointer_detector.py` FAIL + `tests/test_pointer_scan.py::test_product_tree_has_zero_actionable_pointers` FAIL（`actionable pointers reappeared: 23`）
- [x] 按 `governance` `Cross-Reference Anchor Contract` clause 6 在 23 处 locator（22 行）的 code span 后追加 `(historical, 2026-09-04 snapshot)`（marker 在 code span 外、距 locator < `EXEMPT_WINDOW = 40`）→ `pointer_scan` actionable 0 / ledger 23 sites 全 historical；`uv run python scripts/run_gates.py`（repo-wide）exit 0
- [x] design.md D2/D3 + proposal.md 同步（sha256 `3784a40…`）

## 4. 门禁与归档

- [x] 4.1 `uv run python scripts/run_gates.py --change 2026-12-23-reflow-review-ledger` → exit 0（archive 前）
- [ ] 4.2 anchor-ledger：`--write`（before）→ archive → `--verify`（after）→ 相等
- [ ] 4.3 commit（`add REVIEW-LEDGER.md` + change 实体）→ merge `--ff-only` → 台账 §7 + `loopctl close`
