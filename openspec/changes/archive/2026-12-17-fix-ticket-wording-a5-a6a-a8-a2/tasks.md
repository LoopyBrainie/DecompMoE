# Tasks

## 1. 定位核对（Step 2 explore 坐标 + live 复核）

- [x] 1.1 A-S04：`wayfinder/tickets/A5-1.md:41` 现写「无 bias（与 Llama 主流实现一致；bias 是 spec 内部可选开关）」；spec 全树无 expert bias，`wayfinder/spec.md` req-11 的 `P_expert = 3 · d_model · d_ffn` 闭式只含 SwiGLU 三矩阵
- [x] 1.2 A-S03：`wayfinder/tickets/A6a-1.md:51` 现写 `L_lb = N_e · Σ_i f_i · P_i`（L52 `f_i` 定义带 `.detach()`）；spec req-12 Loss Composition `wayfinder/spec.md:314` 写 `L_lb = N_e · Σ_i f_i.detach() · P_i`
- [x] 1.3 A-S06：`wayfinder/tickets/A8-2.md:55` 只有 per-pair `sqrt(2(1 - c_i^T c_j))`；spec req-20 `wayfinder/spec.md:485` 有 aggregate `D_chord = (2 / (N_e(N_e−1))) · Σ_{i<j} √(2(1 − c_i^T c_j))`
- [x] 1.4 A-S11：`wayfinder/tickets/A2-2.md:52` 现写「去掉 head 索引 h」；spec req-2 `wayfinder/spec.md:24` 写 `elide`

## 2. ticket 措辞 / 补全编辑（每处一行）

- [x] 2.1 `wayfinder/tickets/A5-1.md` L41 → `- 无 bias（与 Llama 主流实现一致）`（删掉错误分句）
- [x] 2.2 `wayfinder/tickets/A6a-1.md` L51 → `L_lb = N_e · Σ_i f_i.detach() · P_i`
- [x] 2.3 `wayfinder/tickets/A8-2.md` L55 → 补 aggregate `D_chord = (2 / (N_e(N_e − 1))) · Σ_{i<j} sqrt(2(1 − c_i^T c_j))`
- [x] 2.4 `wayfinder/tickets/A2-2.md` L52 → 「elide head 索引 h——保留索引定义但省略书写」
- [x] 2.5 验证：`git diff --stat wayfinder/tickets/` → 4 files，各 `1 +-`（每文件 1 行改动、0 净增行）

## 3. 不变性验证（surgical）

- [x] 3.1 `git diff --stat openspec/specs/` 为 0 改动
- [x] 3.2 `git diff --stat src/` 为 0 改动
- [x] 3.3 `git diff --stat CLAUDE.md scripts/` 为 0 改动

## 4. 既有 ty 误报注释（1 行，行为无变化）

- [x] 4.1 `tests/test_metrics.py` L639 `metrics.CG(non_tensor)` 加 `# ty: ignore[invalid-argument-type]`：`test_cg_raises_type_error_on_non_tensor` 故意传非 Tensor 测 TypeError（HEAD 既有，非本 change 引入）；ty 只认 `# ty: ignore[...]` 语法；验证：`uv run ty check tests/test_metrics.py` → All checks passed

## 5. 门禁与归档

- [x] 5.1 `uv run python scripts/run_gates.py --change 2026-12-17-fix-ticket-wording-a5-a6a-a8-a2` → exit 0
- [x] 5.2 `openspec validate 2026-12-17-fix-ticket-wording-a5-a6a-a8-a2 --type change` → valid

## Workflow follow-up

- 分支 `loop/2026-12-17-spec-math-audit-A-2`（C2 认领同一分支，A-2 桶第二支 change）→ commit → `--ff-only` 合并回 `dev` → `loopctl close` 更新台账（桶 A-2，两 change）
- 归档依 `/opsx-archive` + `req-gov-10` anchor-ledger 协议；`skip_specs: true`（无 spec delta）
- A-S07 另按 Q-S07 (a) 记 `PARTIALLY_REAL` / `NO_ACTION`（台账 §7），不在本 change