# tickets

## Overview
`wayfinder/tickets/` 存放 DecompMoE Wayfinder 决策流程的 23 份 Markdown 工单。每份工单头部记录 `Arena / Type / Status / Blocks / Blocked by / File / Resolved` 元数据，正文记录 Question 与最终裁决。全部工单 `Status` 均为 `closed`，由 `../map.md` 的 `Decisions so far` 汇总引用。本目录仅含文档，不含可执行源码。

## Interface
- [A0-1.md](./A0-1.md) — A0 架构宏观命名：架构整体命名
- [A1-1.md](./A1-1.md) — A1 符号与术语规范：符号与术语规范
- [A2-1.md](./A2-1.md) — A2 拓扑挂载点与作用域：拓扑挂载点
- [A2-2.md](./A2-2.md) — A2 拓扑挂载点与作用域：路由特征来源 + Head 聚合粒度
- [A3-1.md](./A3-1.md) — A3 C 签名提取与反向传播：C 提取算子选型
- [A3-2.md](./A3-2.md) — A3 C 签名提取与反向传播：C 提取的可微性策略
- [A4-1.md](./A4-1.md) — A4 几何门控与空间度量：距离度量（各向同性 vs 各向异性）
- [A4-2.md](./A4-2.md) — A4 几何门控与空间度量：门控函数形式
- [A5-1.md](./A5-1.md) — A5 专家拓扑与规模 Scaling：专家内部结构
- [A5-2.md](./A5-2.md) — A5 专家拓扑与规模 Scaling：共享专家映射
- [A5-3.md](./A5-3.md) — A5 专家拓扑与规模 Scaling：超参 Scaling 范式
- [A6a-1.md](./A6a-1.md) — A6a 损失函数与数值稳定性：损失函数构成
- [A6a-2.md](./A6a-2.md) — A6a 损失函数与数值稳定性：数值异常恢复策略
- [A6b-1.md](./A6b-1.md) — A6b 渐进退火与调度动力学：四阶段演进逻辑（标题含 historical 标注）
- [A6b-2.md](./A6b-2.md) — A6b 渐进退火与调度动力学：阶段切换触发器
- [A7-1.md](./A7-1.md) — A7 推理解码与 KV 增量维护：Prefill vs Decode 解耦
- [A7-2.md](./A7-2.md) — A7 推理解码与 KV 增量维护：增量更新律
- [A7-3.md](./A7-3.md) — A7 推理解码与 KV 增量维护：硬件 / Kernel 友好度
- [A8-1.md](./A8-1.md) — A8 评估基准与几何可观测性：Baseline 体系
- [A8-2.md](./A8-2.md) — A8 评估基准与几何可观测性：几何量化指标
- [A8-3.md](./A8-3.md) — A8 评估基准与几何可观测性：可视化工具链
- [WF-1.md](./WF-1.md) — W（Wayfinder self-audit）：Audit OpenSpec Docs Completeness
- [WF-2.md](./WF-2.md) — W（Wayfinder self-audit）：Polish OpenSpec Spec

## Invariants
- 无（本目录仅为 Markdown 工单文档，不含可执行代码；已知元数据事实：23 份工单 `Status` 均为 `closed`）。

## Side Effects
- 无（纯文档目录）。

## Verification
- Run: `uv run pytest`
