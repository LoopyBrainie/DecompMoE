# Proposal — 2026-12-23-reflow-review-ledger

## Why

`session-review-2026-10-30` A-4 桶（6 条：F-08, AC-21, UD-01, UD-02, UD-06, DF-07）在 `18b756a` 经 Step 2 @Opsx-explorer 复验（实测见 `.pi/loop/runs/2026-12-23-session-review-2026-10-30-A-4.md`）。6 条均属 `USER_DECISION` / `DIRECT_FIX` / 新增 CI 政策，2026-12-23 用户裁决（`.pi/loop/inbox.md` 🟡 A-4 答复）：

- Q-A4-1 = a：接受拆分（UD-01/UD-02/UD-06 → USER_DECISION；DF-07 → DIRECT_FIX；AC-21 候选 change）
- Q-A4-2（UD-01）= 继续在 dev 开发，`main` 分支维持现状（不做拓扑对齐）
- Q-A4-3（UD-02）= b：`release` / tag 留待首次发版时启用（维持现状）
- Q-A4-4（UD-06）= 如果只是未合并回 dev 问题，允许合并；但凡是 loop 相关内容不应出现在 commit 或合并回 dev；若需合并，移除后再合并，否则拆分
- Q-A4-5（DF-07）= d：不动分支
- Q-A4-6（AC-21）= a：不立项 CI，以用户裁决关闭「无 CI」为接受状态
- Q-A4-7（F-08）= a：随 UD-01/UD-02 同进同退

本桶唯一需要落仓库实体的条目是 **UD-06**：

- `REVIEW-LEDGER.md`（312 行，blob `639a72e…`，sha256 `adae0d559b35e512dd2883bfc8cd25bf9a2ca677c1b2a10eda14ef6fdd58879e`）在分支 `audit/sdd-review-2026-09-04` @ `f8e5b26` 上；
  dev 树 0 命中（`git ls-tree -r dev --name-only | grep -c 'REVIEW-LEDGER.md'` = 0）；工作树副本 `.audit/wayfinder-opsx-code-review/REVIEW-LEDGER.md` 与之逐字节相同（`.audit/**` 被 `.gitignore` 排除）。
- 同 commit `f8e5b26` 还新增 `LOOPS.md` 63 行 —— `LOOPS.md` 是 loop 相关内容，且 dev 侧 `LOOPS.md` 已是 201 行的新版（`2026-09-23-08-fix-loops-md-dormant-bug-framework` 之后）→ 不得随本 change 或任何合并进入 dev。

## What Changes

- 新增 `REVIEW-LEDGER.md`（仓库根）：取 `audit/sdd-review-2026-09-04:REVIEW-LEDGER.md` 的 blob（312 行，17961 bytes，源 sha256 `adae0d55…`），并在 23 处 2026-09-04 的 stale `file:line` 指针后追加 `(historical, 2026-09-04 snapshot)` 标记（`governance` `Cross-Reference Anchor Contract` clause 6：historical-citation 豁免按 marker 不按文件登记表）→ 落盘 sha256 `3784a40…`。该文件是 2026-09-04 历史快照，文内 2026-09-04 数值已被现行 spec 取代（superseded 对照表见 design.md D2），只作历史证据引用、不得当作当前 canonical。
- **不**改 `LOOPS.md`；**不**做分支合并（`f8e5b26` 与 dev 在 `d52f8be` 分叉，merge 会拖进 `LOOPS.md`）；**不**动 `audit/sdd-review-2026-09-04` / `review/fix-math-consistency-audit-2026-08` 分支；**不**建 release / tag；**不**改 `main`；**不**引入 CI。
- `.openspec.yaml`：`skip_specs: true`（不改任何 Requirement 文本）。

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

（无 —— `skip_specs: true`；`openspec/specs/**` 零改动。三个 capability 均无「该文件必须存在」的 Requirement，不造空 delta。）

## Impact

- 新 tracked 文件：`REVIEW-LEDGER.md`（仓库根，312 行 / 17961 bytes，基线 `f8e5b26`：`git show audit/sdd-review-2026-09-04:REVIEW-LEDGER.md | wc -l`；`git cat-file -s`）
- `openspec/specs/**`、`src/**`、`tests/**`、`scripts/**`：零改动
- 台账：`session-review-2026-10-30` §7 六条改判（用户裁决）+ §6/§5 终态（`loopctl close`）
