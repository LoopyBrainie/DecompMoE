# OpenSpec change 工作区

本目录下的子目录分三类：

- `archive/` —— **已归档**的 change，含完整制品（`proposal.md` / `tasks.md` / `design.md` / specs delta / `evidence/`）。
- **进行中**的 change —— 含 `proposal.md` 与 `tasks.md`。
- **空目录壳** —— 无任何制品，见下节。

## 空目录壳：documented noise

以下两个目录**故意原样保留**。它们不是未完成的 change，也不应在无关工作中被当作待办清理或顺手删除。

| 目录 | 磁盘内容 | git 可见性 |
|---|---|---|
| `2026-09-26-followup-spec-wording-bugs-after-precision-disclosure/` | 仅剩一个空的 `specs/` 子目录 | 完全不可见 |
| `fix-review-findings-voronoi-precision-and-lineage/` | 完全空 | 完全不可见 |

### 为什么它们在 `git status` 里看不到

`git` 不追踪空目录。实测 `git status --porcelain --untracked-files=all openspec/changes/` 对这两个路径**返回空输出** —— 它们既不是受追踪内容，也不是未追踪文件。它们只存在于本地工作树，任何 clone 都不会得到它们。目录内也**不存在** `.gitkeep` 之类的占位文件。

因此本文件是这两个目录**唯一的受追踪记录**：没有它，下一个 clone 的人无从知道它们曾经存在，而下一个在本地工作的人也可能把它们当作残留垃圾清掉。

### 来历（git 历史实测）

| 目录 | 内容由谁新增 | 内容由谁删除 |
|---|---|---|
| `2026-09-26-followup-spec-wording-bugs-after-precision-disclosure/` | `125d626` — *docs(opsx): A2.1 + A2.2 audit closure — proposal + tasks for followup-spec-wording-bugs* | `628d5c5` — *chore(archive): archive the A-4 pointer-drift change* |
| `fix-review-findings-voronoi-precision-and-lineage/` | `b23f0e5` — *fix(spec,test,ticket): close Python reviewer findings — Voronoi precision guards + phantom ref cleanup* | 同上，`628d5c5` |

两者的 `proposal.md` + `tasks.md` **在同一 commit `628d5c5` 中被删除**。该 commit 真正归档的是**另一个** change —— `2026-10-03-fix-a4-line-pointer-drift-and-anchor-contract`，以 R100 rename 移入 `archive/`；这两个是被**直接删除**，未移入 `archive/`。

### 未裁决项（诚实登记）

这两个 change 的原始提案内容目前**只存在于 git 历史**，工作树与 `archive/` 均无副本。它们的任务当时是否已执行完毕、被删除属于「已放弃」还是「误删」，**工作树中无任何记录**。

本文件只登记该事实，不代为裁决 —— 裁决需要读回原始提案并核对当时的执行状态，属独立工作。

### 处置约定

- 保留原样，不删除、不重建、不添加占位文件。
- 不把它们当作在飞 change：`find openspec/changes -maxdepth 1` 会列出它们，但它们没有 `tasks.md`，没有可执行的任务清单。
- 若需取回原始提案：`git show 125d626:openspec/changes/2026-09-26-followup-spec-wording-bugs-after-precision-disclosure/proposal.md`（另一目录把 commit 换成 `b23f0e5`）。
