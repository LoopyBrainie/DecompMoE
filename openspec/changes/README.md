# OpenSpec change 工作区

本目录下的子目录：

- `archive/` —— **已归档**的 change，含完整制品（`proposal.md` / `tasks.md` / `design.md` / specs delta / `evidence/`）。
- **进行中**的 change —— 含 `proposal.md` 与 `tasks.md`。当前没有进行中的 change（`openspec list` 返回空）。

## 两个历史空壳 change 的归档记录

`2026-09-26-followup-spec-wording-bugs-after-precision-disclosure/` 与
`fix-review-findings-voronoi-precision-and-lineage/` 曾以空目录壳形式残留在本目录，
使其持续出现在 `openspec list` 的 active 列表中（`no-tasks`）。2026-12-27 按事实核对后，
两者已从 git 历史恢复原始 `proposal.md` / `tasks.md` 并正式归档：

| 原目录 | 归档位置 | 原始制品来源 | 事实核对结论 |
|---|---|---|---|
| `2026-09-26-followup-spec-wording-bugs-after-precision-disclosure/` | `archive/2026-09-26-followup-spec-wording-bugs-after-precision-disclosure/` | `125d626` 创建，`628d5c5` 删除；恢复自 `628d5c5^` | 纯 audit-closure documentation change，零 spec body 改动；原 proposal 已声明 `skip_specs` rationale |
| `fix-review-findings-voronoi-precision-and-lineage/` | `archive/2026-12-27-fix-review-findings-voronoi-precision-and-lineage/` | `b23f0e5` 创建，`628d5c5` 删除；恢复自 `628d5c5^` | 修复已在 `b23f0e5` 落地（spec / tests / tickets），当前 `HEAD` 包含该 commit |

两者的 `proposal.md` + `tasks.md` 均在同一 commit `628d5c5` 中被直接删除（该 commit 真正归档的是
`2026-10-03-fix-a4-line-pointer-drift-and-anchor-contract`，以 R100 rename 移入 `archive/`）。
`git` 不追踪空目录，因此在本文件更新前，这两个目录只存在于本地工作树、不会出现在任何 clone 中。

### 归档时补齐的最小内容

- 两个 change 各补 `.openspec.yaml`（`schema: spec-driven`、`created`、`skip_specs: true`）：
  原 change 没有 delta 文件（wording 为纯文档；voronoi 的 spec 修改在 `b23f0e5` 直接落到 live specs，
  change 目录内无 delta），OpenSpec 1.17.0 要求无 delta 的 change 显式声明 `skip_specs`。
- 按现行 `lint_no_baseline_counts.py` 规则，为恢复的历史文本中 3 处计数补充基线标注
  （wording 的 `proposal.md` / `tasks.md` 指向 `042cacd`；voronoi 的 `tasks.md` 5.4 指向 `b23f0e5`）。
- 归档命令：`openspec archive <name> --skip-specs --yes`；anchor 账本前后对比 76 → 76 一致；
  `openspec validate --specs` 与完整 `uv run python scripts/run_gates.py` 通过。

### 若需取回原始提案

原始内容仍在 git 历史：`git show 125d626:openspec/changes/2026-09-26-followup-spec-wording-bugs-after-precision-disclosure/proposal.md`
（另一 change 的开头 commit 换成 `b23f0e5`）。
