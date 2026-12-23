# Design — 2026-12-23-reflow-review-ledger

## Context

`session-review-2026-10-30` A-4 桶 6 条经 Step 2 @Opsx-explorer 在 `18b756a` 复验（`.pi/loop/runs/2026-12-23-session-review-2026-10-30-A-4.md`）；2026-12-23 用户裁决后（`.pi/loop/inbox.md` 🟡 A-4 答复），只有 UD-06 需要落仓库实体。

## Decisions

### D1 · 只取 blob 落盘，不做分支合并（用户「拆分」）

`audit/sdd-review-2026-09-04` 在 `d52f8be`（dev 的历史祖先）之后有 1 个独有 commit `f8e5b26`（`git rev-list --left-right --count audit/sdd-review-2026-09-04...dev` = `1 312`），该 commit 同时新增 `REVIEW-LEDGER.md`（312 行）与 `LOOPS.md`（63 行）。直接 merge / cherry-pick 会把 `LOOPS.md` 带回 dev，而 dev 的 `LOOPS.md` 已是 201 行新版（分叉冲突）。按用户裁决「凡是 loop 相关内容不应该出现在 commit 或者合并回 dev，如果需要合并，移除后再合并」：把 `REVIEW-LEDGER.md` 单文件从 `f8e5b26` 的 blob 落盘；`LOOPS.md` 不进 commit。

### D2 · 2026-09-04 快照 + 23 处 `historical` 标记（sha256 `3784a40…`）+ 历史快照声明

`REVIEW-LEDGER.md` 源自 `audit/sdd-review-2026-09-04:REVIEW-LEDGER.md`（blob `639a72e…`，sha256 `adae0d559b35e512dd2883bfc8cd25bf9a2ca677c1b2a10eda14ef6fdd58879e`）。初次以 blob 逐字节落盘后，repo-wide 门禁报红：root `REVIEW-LEDGER.md` 是 tracked file，在 `scripts/pointer_scan.py` 的扫描面内（`in_scope` 只排除 `openspec/changes/archive/`、`SELF_EXCLUDE` 前缀与 active-change working notes）；文件内 23 处 2026-09-04 的 `file:line` 指针（22 行：34/41/60/61/62/69/72/74/125–132/162/182/243/256/259/262）被报 actionable，导致 `lint_pointer_detector.py` FAIL + `tests/test_pointer_scan.py::test_product_tree_has_zero_actionable_pointers` FAIL（`actionable pointers reappeared: 23`）。

`governance` `Cross-Reference Anchor Contract` clause 6：历史引用的豁免**按 marker，不按文件登记表**（"a line-number reference that records history ... is exempt from C1 when the line carries an explicit historical marker ... The exemption is by marker, not by a registry of exempted files, so that the exemption surface stays visible in the document itself"）→ 在这 23 处 locator 的 code span 之后各追加 `(historical, 2026-09-04 snapshot)`（marker 距 locator < `EXEMPT_WINDOW = 40` chars，且在 code span 外，故 `_exempt` 生效）。

结果：`pointer_scan` 全树 actionable 0、`REVIEW-LEDGER.md` 23 sites 全 historical；除这 22 行的标记后缀外，文件内容与 `f8e5b26` blob 逐字节相同；`sha256sum REVIEW-LEDGER.md` = `3784a403f7c3a24f3986ef0ffef5ee562fad4043f2a3ef00c50d80182ec2c61c`（312 行，`git diff --stat` 22 insertions / 22 deletions vs blob）。

**这是 2026-09-04 的历史快照，不是当前规范值**。文中多组数值/计数已被现行 spec 取代，登记如下（只作历史证据引用，不得当作当前 canonical）：

| `REVIEW-LEDGER.md` 的 2026-09-04 值 | 现行 canonical（live spec / 实测） | 复算基线（命令） |
|---|---|---|
| `136 passed`（L10） | `855 passed, 1 skipped` | `uv run python scripts/run_gates.py --change 2026-12-23-reflow-review-ledger` |
| `1.1736 rad`（L103） | `1.1735 rad`（`wayfinder/spec.md:259`） | `grep -n "1\.1735 rad" openspec/specs/wayfinder/spec.md` |
| `33_040` MACs（L137、L224） | `33_168 MACs = 66_336 FLOPs`（`wayfinder/spec.md:412`） | `grep -n "33_168 MACs" openspec/specs/wayfinder/spec.md` |
| `β_initial == 1.0`（L180） | `β_initial ≈ 1.035`（`decompmoe-skeleton/spec.md:560`） | `grep -n "β_initial ≈ 1\.035" openspec/specs/decompmoe-skeleton/spec.md` |
| `31 Req` / `22 Req`（L4-5） | `36` / `23` 个 `### Requirement:` | `grep -c '^### Requirement:' openspec/specs/wayfinder/spec.md openspec/specs/decompmoe-skeleton/spec.md` |

该快照自身亦有两处叙述不自洽（L97 称「the 8 constants below」而表内实列 11 行，基线 `f8e5b26`：`grep -c '^|' REVIEW-LEDGER.md`；L132 / L137-138 仍称 Phase 4 常数「wrong」，与修订后的 Finding 1「值 15.5 正确、仅标签错」矛盾）—— 除 D2 的 historical 标记外原样保留，不修订。

**loop 相关行（Q-A4-4 边界）**：用户裁决原文（`.pi/loop/inbox.md` line 60）：`如果只是未合并会dev问题，允许合并，但是凡是loop相关内容不应该出现在commit或者合并回dev，如果需要合并，移除后再合并，则进行拆分`。文件内 loop 字样共 7 行（基线 `f8e5b26`：`grep -in loop REVIEW-LEDGER.md | wc -l`）：L3（`> **Loop**: LOOPS.md → ...`）、L80（`Lesson for the loop protocol (retro-fitted to LOOPS.md in next patch)`）、L308（`independently re-verified by this loop).`）、L309–L312（`No follow-up cron scheduled — user can re-engage the loop with /loopy or /continuous-agent-loop <LOOPS.md> ...`）。**Decision**：本轮判定「loop 相关内容」指 `LOOPS.md` 与 loop 脚手架（`.pi/loop/**`、`loop.md` 等），不删改历史记录。残留风险：若对该裁决作字面零容忍解读，这 7 行需另开 change 删除（会破坏 sha256 逐字节契约，须先改本 D2 与验收）。

### D3 · 验证

- `sha256sum REVIEW-LEDGER.md` == `3784a403f7c3a24f3986ef0ffef5ee562fad4043f2a3ef00c50d80182ec2c61c`；`diff <(git show audit/sdd-review-2026-09-04:REVIEW-LEDGER.md) REVIEW-LEDGER.md` 只含 22 行的 `(historical, 2026-09-04 snapshot)` 后缀
- 提交前（两制品仍 untracked）：`git status --porcelain` 白名单恰为 `REVIEW-LEDGER.md` 与 `openspec/changes/2026-12-23-reflow-review-ledger/`（`git ls-files --others --exclude-standard` 同）；提交后、归档前：`git diff --name-only 18b756a..HEAD` 只含 `REVIEW-LEDGER.md` 与 `openspec/changes/2026-12-23-reflow-review-ledger/**`（归档后该路径变为 `openspec/changes/archive/2026-12-23-reflow-review-ledger/**`）
- `git diff --stat 18b756a -- LOOPS.md` 为空（`LOOPS.md` 零改动）
- 根目录 `.md` 不在 `scripts/lint_no_line_pointers.py` 的 `SCAN_ROOTS = ("openspec/specs", "src", "tests")` 与 `scripts/lint_no_baseline_counts.py` 的 `_CHANGES_DIR` / `_DOCS_DIR` 扫描范围；但**在** `scripts/pointer_scan.py` 的 tracked-file 扫描面内 → 23 处 stale 指针经 D2 historical 标记后 `uv run pytest tests/test_pointer_scan.py -q` 与 `python3 scripts/lint_pointer_detector.py` 均 PASS；`uv run python scripts/run_gates.py`（repo-wide）→ exit 0（855 passed, 1 skipped）
