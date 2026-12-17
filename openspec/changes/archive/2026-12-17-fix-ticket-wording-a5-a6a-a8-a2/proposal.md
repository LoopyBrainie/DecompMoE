## Why

`spec-math-audit` A-2 桶余下四条 ticket 端措辞 / notation / 覆盖度对齐（A-S03 / A-S04 / A-S06 / A-S11）。
用户 2026-12-17 10:13 裁决：**Q-S04 → (a)** 改 ticket 措辞与 spec 的 implicit no-bias 一致；
**Q-S03 / Q-S06 / Q-S11 → 通过一个 change 追加修改**（`/opsx-update` 路径）。
四条都是 ticket 端 stale / 缺漏，真相源（spec）现值为准：

- **A-S04**：`wayfinder/tickets/A5-1.md:41` 写「无 bias（与 Llama 主流实现一致；bias 是 spec 内部可选开关）」——
  后半句是对 spec 的错误断言：spec 全树无 expert bias / 无可选开关；`wayfinder/spec.md` req-11 的
  `P_expert = 3 · d_model · d_ffn` 闭式只含 SwiGLU 三个权重矩阵（无 bias 项）。
- **A-S03**：`wayfinder/tickets/A6a-1.md:51` 写 `L_lb = N_e · Σ_i f_i · P_i`（同文件 L52 的 `f_i` 定义带 `.detach()`）；
  spec req-12 Loss Composition `wayfinder/spec.md:314` 写 `L_lb = N_e · Σ_i f_i.detach() · P_i`（显式）。
- **A-S06**：`wayfinder/tickets/A8-2.md:55` 只给 per-pair 形式 `sqrt(2(1 - c_i^T c_j))`；
  spec req-20 Eight Geometric Quantification Metrics `wayfinder/spec.md:485` 给了 aggregate
  `D_chord = (2 / (N_e(N_e−1))) · Σ_{i<j} √(2(1 − c_i^T c_j))`（coverage 差、非 drift）。
- **A-S11**：`wayfinder/tickets/A2-2.md:52` 用「去掉 head 索引 h」；spec req-2 Formal Symbols And Code Naming
  `wayfinder/spec.md:24` 用 `elide`（下标定义保留、聚合后省略书写）。

## What Changes

- `wayfinder/tickets/A5-1.md` L41：`- 无 bias（与 Llama 主流实现一致）`（删掉错误分句）
- `wayfinder/tickets/A6a-1.md` L51：`L_lb = N_e · Σ_i f_i.detach() · P_i`（`.detach()` 显式进公式）
- `wayfinder/tickets/A8-2.md` L55：D_c 行补 aggregate `D_chord` 公式
- `wayfinder/tickets/A2-2.md` L52：`去掉` → `elide head 索引 h——保留索引定义但省略书写`
- `tests/test_metrics.py` L639：既有 ty 误报（`test_cg_raises_type_error_on_non_tensor` 故意传非 Tensor）加 `# ty: ignore[invalid-argument-type]`（1 行注释，行为无变化）

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

（无）

> **Note**: 本 change 不改任何 spec Requirement（spec 侧现值已为准），只改 ticket 端措辞/补全（基线：`git diff --stat wayfinder/tickets/` 可复算）；`src/` 不改（`tests/` 仅 design Decision 6 的一行 ty ignore 注释）。
> `skip_specs: true` 是 docs-only change 标记（先例：`2026-12-17-fix-ticket-a3-1-guard-supersede`）。

## Impact

- **Affected code**：`src/` 0 处、`tests/` 1 行注释（`tests/test_metrics.py` L639 的 `# ty: ignore[invalid-argument-type]`）、`openspec/specs/` 0 处、`CLAUDE.md` 0 处、`scripts/` 0 处
- **Affected tickets**：`wayfinder/tickets/A5-1.md`、`A6a-1.md`、`A8-2.md`、`A2-2.md`（各一处行内措辞/补全）
- **Evidence**：audit 条目 A-S03 / A-S04 / A-S06 / A-S11（`.audit/spec-math-audit/lists/opsx-changes.md`）；
  用户裁决（`.pi/loop/inbox.md` 2026-12-17 10:13）；spec 现值 `wayfinder/spec.md:24,314,485`（req-2 / req-12 / req-20）与 req-11 闭式
- **Risk**：ticket 是历史决策记录（`CLAUDE.md` §8 advisory）→ 只做措辞/补全级对齐，不改公式语义方向