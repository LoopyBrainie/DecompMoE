# Tasks

> **前置**：本 change 的写集合只有真相源与复算脚本，**不得**写 `tests/`、`src/`、
> `scripts/lint_*.py`、`openspec/specs/wayfinder/spec.md`、
> `openspec/specs/governance/spec.md`、`CLAUDE.md`（`design.md` D4）。

## 1. 真相源更正

- [x] 1.1 把 `req-19` 的 MVP 最坏观测值由 `6.6613e-16` 重述为 `4.4409e-16`（协议 P 下
  `d_c = 16` float64 实测 2 ulp）。Verify:
  `grep -cF 'worst observed \`4.4409e-16\`' openspec/specs/decompmoe-skeleton/spec.md` 返回 1，
  且 `grep -cF 'worst observed \`6.6613e-16\`' openspec/specs/decompmoe-skeleton/spec.md` 返回 0。
- [x] 1.2 把 `req-19` 自述的守护宽度集补上 `16384`，与 `tests/test_sphere.py` 的 `dims` 对齐。
  Verify: `grep -cF 'dim ∈ {8, 16, 32, 128, 512, 1024, 4096, 16384}' openspec/specs/decompmoe-skeleton/spec.md`
  返回 1；且该集合与 `grep -oE 'dims = \([^)]*\)' tests/test_sphere.py` 的元素逐一相同。
- [x] 1.3 **逐字保真**：delta 只允许上述两处改动。Verify: 源 `req-19` 的每个非空行，
  除这两处所在的行外，必须逐字出现在 delta 中；且 delta MUST 含
  `NOT idempotent in this regime)` 的闭括号。

## 2. 复算脚本

- [x] 2.1 `scripts/verify_residual_ratio_protocol.py` 的 `QUOTED` 增加 `(float64, 16)` 条目
  （比值 `0.50`），使该宽度进入机器检查。Verify:
  `grep -cF '(torch.float64, 16): 0.50' scripts/verify_residual_ratio_protocol.py` 返回 1。
- [x] 2.2 脚本 MUST 在退出码上体现新条目。Verify: `PYTHONIOENCODING=utf-8 uv run python
  scripts/verify_residual_ratio_protocol.py` 退出 0，末行含
  `OK: all 7 quoted figure(s) reproduce under protocol P`，且 `d_c=16` 行显示
  `ratio_vs_4eps=0.500x`。
- [x] 2.3 **比值容差 MUST NOT 放宽**。Verify: `grep -cF 'QUOTED_TOL = 0.005 + 1e-9'
  scripts/verify_residual_ratio_protocol.py` 返回 1（半 ulp = `0.005` 是 spec 两位小数印刷下的
  最紧容差，不得为迁就任何测量而放宽）。

## 3. 收口与归档

- [x] 3.1 change 校验。Verify: `openspec validate 2026-10-18-reconcile-req19-protocol-figures-and-guard-widths
  --type change --strict` 退出 0 且无 ERROR。
- [x] 3.2 **归档前写台账**（`anchor-ledger --verify` 需文件参数，漏写会报
  `argument --verify: expected one argument` 并退出 2）。Verify:
  `uv run python scripts/run_gates.py anchor-ledger --write .audit/anchor-ledger-req19-reconcile.json` 退出 0。
- [x] 3.3 归档前门禁。Verify: `uv run python scripts/run_gates.py` 末行含 `GATE OK` 且退出码 0。
- [ ] 3.4 归档后校验台账与锚点（`req-gov-10`；**禁止重跑 archive**，anchor 丢失须手术式补回）。
  Verify: `uv run python scripts/run_gates.py anchor-ledger --verify .audit/anchor-ledger-req19-reconcile.json`
  退出 0；且 `uv run python scripts/run_gates.py` 的 `anchor coverage` 门禁行含
  `74 anchor(s) across 3 capabilit(ies)`。
  **注**：`run_gates.py` 没有 `--specs` flag，不得写成 `run_gates.py --specs`。
- [ ] 3.5 确认未越界写入。Verify: `git diff --stat` 不含 `tests/`、`src/`、`scripts/lint_*.py`、
  `openspec/specs/wayfinder/spec.md`、`openspec/specs/governance/spec.md`、`CLAUDE.md`。

## 明确不做（Non-goals）

- 不改 `tests/test_sphere.py` 或 `src/decompmoe/` —— 它们属代码层，随代码提交，不并入本
  spec-only change（`design.md` D4）。
- 不新增 Requirement、不新增 Scenario —— 故 anchor 数 MUST 保持 `74`。
- 不放宽 `QUOTED_TOL` —— 见任务 2.3。
- 不缩回 `req-19` 的 7 个宽度，也不动守护测试的两条界（`worst <= dim*eps`、MVP 的 4-ulp 包络）。
