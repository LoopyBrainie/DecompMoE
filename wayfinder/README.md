# wayfinder

## Overview
`wayfinder/` 是 DecompMoE 设计阶段的决策记录（decision trail）目录，仅包含 Markdown 文档，不含可执行源码。根下直接文件 `map.md` 汇总 23 个已关闭票（ticket）的决策结论、依赖 DAG、Scope Lock / Complexity Budget / Coupled Pair 约束与 Out of scope 清单。该目录在 CLAUDE.md 中定位为参考性、非约束性的历史决策记录，OpenSpec spec 为唯一真相源。

## Subdirectories & Boundaries
- [tickets](./tickets/README.md): 存放 A0–A8 与 WF 系列的 23 份 Markdown 工单（每份含 Question / Decision / 元数据），记录各设计问题的备选方案与最终裁决。
- [research](./research/README.md): 空目录（除契约 `README.md` 外无其它文件）。

## Local Files
- [map.md](./map.md): Wayfinder 地图，含 Decisions so far 汇总、23 ticket 依赖 DAG、Out of scope。

## Invariants
- 本目录仅含 Markdown 文档，无可执行代码不变量；`map.md` 标注全部 23 tickets 状态为 `CHART COMPLETE`，所有 ticket 头部 `Status` 为 `closed`。

## Side Effects
- 无（纯文档目录，读取不产生副作用）。

## Verification
- Run: `uv run pytest`
