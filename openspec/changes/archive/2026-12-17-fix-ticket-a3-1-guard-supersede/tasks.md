# Tasks

## 1. 定位核对（Step 2 explore 的实测坐标）

- [x] 1.1 读 `wayfinder/tickets/A3-1.md:40-53` 确认 Step 2 公式在 `:42`、Step 4 公式在 `:52` 仍为 `z / (‖z‖ + ε)`（无 `.detach`/`max`）；验证：`nl -ba wayfinder/tickets/A3-1.md | sed -n '40,53p'` 人工核对
- [x] 1.2 核对 spec 侧 `openspec/specs/wayfinder/spec.md:81`（req-5 标题 `### Requirement: Spherical Normalized C Extraction`，anchor `<a id="req-5"></a>`，公式 `max(‖z‖₂, ε)`）与 `:87`（`ε = 1e-6`）；验证：`sed -n '77,87p' openspec/specs/wayfinder/spec.md` 人工核对
- [x] 1.3 核对 supersede 出处为归档 change `openspec/changes/archive/2026-09-15-fix-wayfinder-spec-legacy-drift-2026-09-15/design.md` Decision 1（其 Non-Goal 明写「不重写 ticket A3-1」）；验证：`grep -n 'Decision 1' openspec/changes/archive/2026-09-15-fix-wayfinder-spec-legacy-drift-2026-09-15/design.md`

## 2. 追加 annotation（surgical，仅新增 2 行）

- [x] 2.1 在 `wayfinder/tickets/A3-1.md` Step 2 代码块之后（`:43` 的 ` ``` ` 之后）新增 1 行：
  `*(historical, guard ‖z‖ + ε; superseded by spec req-5 Spherical Normalized C Extraction (#req-5) via change fix-wayfinder-spec-legacy-drift-2026-09-15 Decision 1)*`
  验证：`grep -n 'req-5 Spherical' wayfinder/tickets/A3-1.md` 命中 1 行
- [x] 2.2 在 Step 4 代码块之后（`:53` 的 ` ``` ` 之后）新增同样 1 行；验证：`grep -c 'historical, guard' wayfinder/tickets/A3-1.md` == 2
- [x] 2.3 确认原公式两行逐字未变（无删除行）；验证：`git diff --numstat wayfinder/tickets/A3-1.md` 的删除列为 0（`2 0 ...`）

## 3. annotation 形式验证（req-gov-2 canonical form）

- [x] 3.1 跑 annotation 形式门禁；验证：`uv run python scripts/lint_ticket_annotation_form.py` → exit 0，输出 `28 annotation(s)`（该命令自身即基线）
- [x] 3.2 验证锚点存在：`grep -n '#req-5' wayfinder/tickets/A3-1.md` 命中 2 行（`(#req-5)` 形式）；确认非 legacy line-addressed 形式

## 4. 不变性验证（per CLAUDE.md §3 surgical）

- [x] 4.1 `git diff --stat openspec/specs/` 为 0 改动（spec 不动）
- [x] 4.2 `git diff --stat src/` 为 0 改动；`tests/` 仅 `tests/test_metrics.py` 一个文件（Design Decision 4，非 ticket 部分）
- [x] 4.3 `git diff --stat wayfinder/tickets/` 仅 `A3-1.md` 一个文件
- [x] 4.4 `git diff --stat CLAUDE.md scripts/` 为 0 改动

## 5. 测试与数学约束协议（CLAUDE.md §3 + §6 第 8 条）

- [x] 5.1 主体为 ticket-only 文档标注，不改 spec 数值、不改 src、不新增 pytest 文件（TDD 工作流 N/A；`tests/test_metrics.py` 仅按 Decision 4 修既有测试帧）；
  验证：`git diff --stat tests/` 仅 `tests/test_metrics.py`
- [x] 5.2 但标注所引的 spec 公式必须实证核一遍：`uv run python -c` 对 `‖z‖ = 1e-6, 2e-6, 1.0` 分别算 `z/(‖z‖+ε)` 与 `z/max(‖z‖,ε)`（`ε=1e-6`），
  确认 `‖z‖=ε` 时 spec 1.0 vs ticket 0.5（2× 差）；验证：命令输出与 `design.md` / `proposal.md` 所述一致

## 6. 门禁与归档（CLAUDE.md §3）

- [x] 6.1 跑统一门禁入口；验证：`uv run python scripts/run_gates.py --change 2026-12-17-fix-ticket-a3-1-guard-supersede` → **exit 0**（exit 2 = GATE RESULT INVALID 重跑）
- [x] 6.2 校验 change 本身；验证：`openspec validate 2026-12-17-fix-ticket-a3-1-guard-supersede --type change`

## 7. 顺手修：`tests/test_metrics.py` 的 `1e-10` 裸阈值（Q-GATE 用户答 `a`）

- [x] 7.1 dev 预存失败复现：`uv run pytest tests/test_metrics.py::test_mci_centered_covariance_upper_endpoint_unreachable -q` → 1 failed（`nonzero_count 16 != 15`，`eigvals[0]=9.313225746154785e-10 > 1e-10`）
- [x] 7.2 改 float64 帧 + `zero_tol = 1e-10` + `pytest.approx(0.0, abs=zero_tol)`（design Decision 4）；验证：`uv run pytest tests/test_metrics.py::test_mci_centered_covariance_upper_endpoint_unreachable -q` → 1 passed
- [x] 7.3 全量 pytest：`uv run pytest -q` → `763 passed, 1 skipped`；`run_gates.py` → GATE OK, exit 0

## Workflow follow-up

- commit on 临时分支 `loop/2026-12-17-spec-math-audit-A-2` → `--ff-only` 合并回 `dev` → `loopctl close` 更新台账
- archive 依 `/opsx-archive` 流程；若 archive 吞 anchor，按 `req-gov-10` 走「写账本 → 归档 → 比对 → 手术式补回 → 复测」，**禁止重跑 archive**
- post-archive 独立复核：`spec.md:81` 恒等 `z/max(‖z‖₂, ε)`，重代一遍验证未被 archive 改坏