# Proposal — 2026-12-23-drop-loop-text-from-review-ledger

## Why

`session-review-2026-10-30` A-4 桶用户裁决（2026-12-23，`.pi/loop/inbox.md` 🟡 A-4 答复）Q-A4-4 原文：

> 「如果只是未合并会 dev 问题，允许合并，但是**凡是 loop 相关内容不应该出现在 commit 或者合并回 dev**，如果需要合并，移除后再合并，则进行拆分」

A-4 的 change `2026-12-23-reflow-review-ledger`（commit `228c79e`）只把 `REVIEW-LEDGER.md` 的 312 行引入 dev 根、排除 `LOOPS.md`；文件内 7 行 loop 字样被当时的 design D2 判为「历史记录文本」而保留。advisor 复核指出这与 Q-A4-4 的字面不符。

2026-12-23 用户就本点答复 **Q-A4-8 = a**（`inbox.md` 🟡 区 Q-A4-8 下方）：**属 loop 相关内容 → 删这 7 行**（改前 `git grep -in loop REVIEW-LEDGER.md` 在 `228c79e` 上 7 行命中）。本 change 即该 follow-up。

## What Changes

`REVIEW-LEDGER.md`（dev 根，312 行 → 298 行，sha256 `3784a40…` → `b3b17f9…`）删除 7 行 loop 字样：

| 原行 | 内容 | 处置 |
|---|---|---|
| L3 | `> **Loop**: \`LOOPS.md\` → "The DecompMoE SDD math-conformance review loop"` | 整行删除 |
| L80–L87 | `**Lesson for the loop protocol** (retro-fitted to \`LOOPS.md\` in next patch): …` 段落 | 整段删除（段落 wholly 属 loop 协议教训） |
| L308 | `  independently re-verified by this loop).` | 删 ` by this loop` → `independently re-verified).` |
| L309–L312 | `- **No follow-up cron scheduled** — user can re-engage the loop with \`/loopy\` …` 整条 bullet | 整条 bullet 删除 |

- **不**改 `LOOPS.md`；**不**动其它文件；**不**改 `openspec/specs/**`（`.openspec.yaml`：`skip_specs: true`）。
- 不改此行外的任何 REVIEW-LEDGER 文本（`git diff` 15 deletions + 1 insertion，无其它 hunk）。

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

（无 —— `skip_specs: true`；`openspec/specs/**` 零改动。）

## Impact

- 修改 tracked 文件：`REVIEW-LEDGER.md`（312 → 298 行；`git diff --stat` = 1 file changed, 1 insertion(+), 15 deletions(-)）
- `openspec/specs/**`、`src/**`、`tests/**`、`scripts/**`：零改动
- 反链：`.audit/session-review-2026-10-30/LEDGER.md` §7（2026-12-23 改判补记）
