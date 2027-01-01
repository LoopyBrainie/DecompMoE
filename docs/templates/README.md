# docs/templates

## Overview

存放 DecompMoE 仓库的文档/流程模板，供后续同类工作直接复用。当前仅包含一份
`post-review-remediation.md`（Post-Review Remediation Commit Template）：在响应
带有「bug 修复 + 结构性 guard 新增」的 review findings 清单时，用来组织
multi-finding remediation commit message 的结构模板。

该模板抽取自 commit `151697a`（对应已归档变更
`fix-math-consistency-audit-2026-08-apply` 的 review 响应），并在文末声明
「若未来出现更好的结构，应更新此文件并链接到新的 exemplar」。

## Interface

- `post-review-remediation.md`：纯文档型模板文件，无代码符号。其对外契约是
  commit message 的文本结构：
  - 标题行：`fix(post-review-N): <one-line summary>`
  - 按 `Bug #<id>` 分块的修复说明（`Removed ... / Added EXPLICIT ...`）
  - `verified:` 块（验证命令 -> 实际输出）
  - `try/excepts (...)` 块（说明保留理由与 `# noqa: dead-defensive` 依据）
  - 末尾必须带 `Stats:` 块（lint gate、tests、silent failure path）
  - 固定章节：`Template Structure`、`Why This Structure Works`、
    `Anti-Patterns to Avoid`、`Verification Before Commit`、
    `When NOT to Use This Template`、`Source of Truth`

## Invariants

- 每个 review finding 独立成块，按 Bug ID 而非按文件分组。
- 每个 Bug 块须回答四问：改了什么（含删除的 anti-pattern 及原因）、正确修法
  （含 spec 依据）、失败模式（before -> after）、为何这是正确 guard。
- `Stats:` 行为强制字段，须让 reviewer 一眼看出 gate 是否改善、tests 是否回归、
  silent-failure 类是否关闭。
- 禁止裸 `# noqa` 抑制；任何 `# noqa: dead-defensive` 必须附 justification。
- 文档声称与实际不符时，改文档/断言表述而非伪造通过（honest docstring rewrite）。
- 该模板仅适用于 multi-finding remediation；单行 trivial fix、纯重构、新 feature
  不适用。
- 模板的 Source of Truth 指向具体 commit 与归档变更；若未来 exemplar 变化需同步
  更新该节。

## Side Effects

- 无运行时副作用；仅作为人工撰写 commit message 时参考的静态文档资产。
- 文件本身不参与构建、测试或门禁执行。

## Verification

- Run: `uv run pytest`
