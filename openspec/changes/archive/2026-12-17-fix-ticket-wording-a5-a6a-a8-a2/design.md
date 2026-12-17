## Context

`spec-math-audit` 的 A-2 桶认领 C2（`loop/2026-12-17-spec-math-audit-A-2` 分支）已先完成 A-S08
（change `2026-12-17-fix-ticket-a3-1-guard-supersede`，归档于 `openspec/changes/archive/`）。
余下四条（A-S03 / A-S04 / A-S06 / A-S11）经用户 2026-12-17 10:13 裁决：Q-S04 选 (a) 改措辞；Q-S03/S06/S11 走 change。
四条都是 ticket 端措辞 / notation / 覆盖度，真相源 spec 侧现值已对；ticket 侧 stale。

依据（live 实测）：

- `wayfinder/tickets/A5-1.md:41` 现有句子：「无 bias（与 Llama 主流实现一致；bias 是 spec 内部可选开关）」
  spec 全树无 expert bias / 无可选开关；`wayfinder/spec.md` req-11 的 `P_expert = 3 · d_model · d_ffn` 闭式只含 SwiGLU 三矩阵。
- `wayfinder/tickets/A6a-1.md:51` 现有 `L_lb = N_e · Σ_i f_i · P_i`，同文件 L52 的 `f_i` 定义带 `.detach()`；
  spec req-12 Loss Composition `wayfinder/spec.md:314` 为 `L_lb = N_e · Σ_i f_i.detach() · P_i`。
- `wayfinder/tickets/A8-2.md:55` 只有 per-pair `sqrt(2(1 - c_i^T c_j))`；spec req-20 `wayfinder/spec.md:485` 给了
  aggregate `D_chord = (2 / (N_e(N_e−1))) · Σ_{i<j} √(2(1 − c_i^T c_j))`。
- `wayfinder/tickets/A2-2.md:52` 用「去掉 head 索引 h」；spec req-2 `wayfinder/spec.md:24` 用 `elide`。

## Goals / Non-Goals

**Goals:**
- 四条 ticket 端措辞/补全对齐 spec 现值，每处最小改动
- `git diff --stat wayfinder/tickets/` 仅这 4 个文件各一处行内改动

**Non-Goals:**
- 不改任何 spec Requirement（spec 侧现值已为准）；不改 `src/` / `tests/` / `CLAUDE.md` / `scripts/`
- 不改 ticket 的其它段；A-S07 另按 Q-S07 (a) 记 `PARTIALLY_REAL` / `NO_ACTION`（台账 §7），不在此 change 动 ticket

## Decisions

### Decision 1: 只改 ticket 端措辞，不改 spec / src / tests

**Choice**: 四处一律以 spec 现值为准修改 ticket 文本；`skip_specs: true`。

**Rationale**: 真相源层级（`CLAUDE.md` §2）spec 第一；这四条在 Step 2 explore 中已被判「非 drift：措辞/notation/coverage 差」，
spec 与 src 一致。ticket 是历史决策记录（`CLAUDE.md` §8 advisory），对齐 spec 即可。

**Alternatives considered**:
- (a) 什么都不做（审计自判 NO_ACTION）—— 用户裁决走 change，不采纳
- (b) 改 spec —— 拒绝：spec 是真相源且正确

### Decision 2: A-S04 删掉错误分句（而非加 `(historical, …)` 标注）

**Choice**: `wayfinder/tickets/A5-1.md:41` → `- 无 bias（与 Llama 主流实现一致）`。

**Rationale**: 「bias 是 spec 内部可选开关」是**对 spec 的错误断言**（spec 没有该开关），
不是「被 spec 后来 supersede 的旧 reading」——没有可引的 supersede 决定，加 `(historical, …)` 标注会造出不存在的决策链。
删掉分句后与 spec 的 implicit no-bias（req-11 的 `P_expert = 3·d_model·d_ffn` 闭式只含 SwiGLU 三矩阵）一致。

### Decision 3: A-S03 把 `.detach()` 写进 ticket 公式（与 spec req-12 对齐）

**Choice**: `wayfinder/tickets/A6a-1.md:51` → `L_lb = N_e · Σ_i f_i.detach() · P_i`。

**Rationale**: 同文件 L52 的 `f_i` 定义已带 `.detach()`、L57 也解释 `f_i .detach()` —— 功能等价，
但 spec 把 `.detach()` 显式写在公式内更安全；只读 L51 的 reviewer 可能误以为 `f_i` 可微。

### Decision 4: A-S06 补 aggregate `D_chord`

**Choice**: `wayfinder/tickets/A8-2.md:55` 的 D_c 行由 `sqrt(2(1 - c_i^T c_j))` 扩为
`sqrt(2(1 - c_i^T c_j))；aggregate D_chord = (2 / (N_e(N_e − 1))) · Σ_{i<j} sqrt(2(1 − c_i^T c_j))`。

**Rationale**: spec req-20 `wayfinder/spec.md:485` 的 `D_chord` 是 aggregate（off-diagonal pairs 均值），
ticket 只给 per-pair 形式（L66 的 D_c(i,j)）。补全 aggregate 形式，不改 per-pair 语义（coverage 差、非 drift）。

### Decision 5: A-S11 「去掉」→ `elide`

**Choice**: `wayfinder/tickets/A2-2.md:52` → 「elide head 索引 h——保留索引定义但省略书写」。

**Rationale**: spec req-2 `wayfinder/spec.md:24` 明确「head subscript h MUST be elided and symbols MUST collapse to per-layer」——
`elide` 保留索引定义但省略，ticket 原写「去掉」被误读为删除。

### Decision 6: 既有 ty 误报加 1 行 ignore 注释

**Choice**: `tests/test_metrics.py:639` 的 `metrics.CG(non_tensor)` 加 `# ty: ignore[invalid-argument-type]`。

**Rationale**: `test_cg_raises_type_error_on_non_tensor` 故意把 `list` / `np.ndarray` / `None` 传给 `CG` 测 TypeError 契约 ——
`ty` 的 `invalid-argument-type` 是对此的误报（HEAD 既有，非本 change 引入；该行为本 change 的第一轮里被 `ty` 报告为 blocking）。
ty 只认 `# ty: ignore[...]` 语法（`# type: ignore[...]` 实测无效——`tests/test_schedule.py:514` 的 `# type: ignore[arg-type]` 同样未被认）；
加 1 行注释、无行为变化。验证：`uv run ty check tests/test_metrics.py` → All checks passed。

## Risks / Trade-offs

- [改动触及 4 个 ticket 其它行] → 每处只改一行；`git diff --stat wayfinder/tickets/` 逐文件 1 行改动
- [lint_ticket_annotation_form 受影响] → 改动不新增 `(historical, ...)` 标注，annotation 计数应保持 28；门禁验证
- [lint_no_line_pointers / citation form 受影响] → 门禁验证
- [lint_ticket_drift survey] → `MODE = "survey"` 只报告不阻断；本 change 不改数值，survey 不因本改动变化