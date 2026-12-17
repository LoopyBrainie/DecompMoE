## Why

`wayfinder/tickets/A3-1.md:42`（Step 2 每头球面投影）与 `:52`（Step 4 最终 L2 归一）写的是
`C = z / (‖z‖ + ε)`，而 `openspec/specs/wayfinder/spec.md:81`（req-5 "Spherical Normalized C Extraction"）
已 supersede 为饱和守卫 `C = z / max(‖z‖₂, ε)`（`ε = 1e-6`，`wayfinder/spec.md:87` 引 decompmoe-skeleton req-19）。
实现 `src/decompmoe/sphere.py:65` 是 `torch.clamp(norm, min=eps)`（等价饱和），docstring `:60-61` 明写
"Ticket A3-1 states the superseded formula `z/(‖z‖+ε)` and fixes no numeric ε, so it is not the source of this default"；
`openspec/specs/decompmoe-skeleton/spec.md:499` 同样为 `z / max(‖z‖₂, eps)`。→ **spec / src / skeleton 全在 spec 侧，ticket 是唯一 stale 端**。

spec 侧的 supersede 发生在归档 change `2026-09-15-fix-wayfinder-spec-legacy-drift-2026-09-15` Decision 1 与
`2026-09-08-fix-spec-math-consistency-and-contract-closure-2026-09` Decision 3（A-CR-2）：
前者把 wayfinder req-5 的 `+ ε` 改成 `max(‖z‖₂, ε)`，并在 Non-Goal 里明写「不重写 ticket A3-1 / A5-1 / A6b-2」
——于是 ticket 端留了一条未标注的旧公式。

修复方式：在 ticket A3-1 的两处旧公式处追加 `(historical, ...; superseded by spec req-5 ... (`#req-5`) via ... Decision 1)`
标注，**保留决策链**（照 `CLAUDE.md` §8 修复协议与 `openspec/specs/governance/spec.md` req-gov-2 的 canonical form），
**不重写 ticket 公式本体**，**不动 spec / src / tests**。

## What Changes

- `wayfinder/tickets/A3-1.md` 两处（L42 的 Step 2 块、L52 的 Step 4 块）各追加 1 行 italic `(historical, ...)` 标注
  （约 +2 行；**不改**原公式行、不改 ticket 其它段）
- `tests/test_metrics.py`（Q-GATE 用户答 `a` 授权顺手修，非 ticket 部分）：`test_mci_centered_covariance_upper_endpoint_unreachable`
  的两处裸 `1e-10` 比较在 torch 默认 float32 帧下被舍入噪声击穿（`eigvals[0]=9.313225746154785e-10`）→ 改 float64 帧 + 声明 `zero_tol` + `pytest.approx(0.0, abs=zero_tol)`
- annotation 用 `req-gov-2` canonical form：`(historical, guard ‖z‖ + ε; superseded by spec req-5 Spherical Normalized C Extraction (#req-5) via change fix-wayfinder-spec-legacy-drift-2026-09-15 Decision 1)`

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

（无）

> **Note**: 本 change 不修改任何 spec Requirement（`wayfinder/spec.md:81` 早已是 `max(‖z‖₂, ε)`），
> `src/` 亦不动（`sphere.py:65` 早已是 `torch.clamp(norm, min=eps)`）。主体是 ticket-only 文档标注；
> 另按用户 Q-GATE 裁决 `a` 顺手修一处测试帧缺陷（`tests/test_metrics.py`，见 design Decision 4）。
> `skip_specs: true` 是 OpenSpec 约定的 docs-only change 标记（先例：`2026-09-20-02-fix-ticket-a6a-2-f-threshold-supersede`）。

## Impact

- **Affected code**：`src/` 0 处、`tests/` 1 处（`tests/test_metrics.py` 的 `test_mci_centered_covariance_upper_endpoint_unreachable`：float64 帧 + `zero_tol` + `pytest.approx`）、`openspec/specs/` 0 处、`CLAUDE.md` 0 处、`scripts/` 0 处
- **Affected tickets**：仅 `wayfinder/tickets/A3-1.md`（2 处 inline 标注）
- **Affected APIs / dependencies / systems**：无（本仓为 formalize-only 目的地，`CLAUDE.md` §7）
- **Evidence**（audit + live 复算，来自 `spec-math-audit` A-S08 条目）：
  - bucket 条目 A-S08（`.audit/spec-math-audit/lists/opsx-changes.md`，audit finding `spec-math-audit.md:689`）
  - live 实测（本轮 Step 2 explore）：`1e-6/(1e-6+1e-5) = 0.090909…` 非审计原文写的 `0.05`；2× 差只在 `‖z‖ = ε` 处（spec 1.0 vs ticket 0.5）；
    现行 `ε=1e-6` 下 `‖z‖=1`: gap `1e-6`；`‖z‖=2`: gap `5e-7`；`‖z‖=10`: gap `1e-7`
  - `src/decompmoe/sphere.py:60-61` docstring 自陈 ticket 公式 superseded
  - `openspec/specs/wayfinder/spec.md:81`（req-5 公式）+ `:87`（`ε=1e-6`）；`decompmoe-skeleton/spec.md:499`
  - Q-GATE 用户裁决 `a`（inbox 2026-12-17 10:13）：dev 预存失败 `uv run pytest tests/test_metrics.py::test_mci_centered_covariance_upper_endpoint_unreachable` → 1 failed（`eigvals[0]=9.313225746154785e-10 > 1e-10`）；修后 `uv run pytest -q` → 763 passed, 1 skipped
- **Risk**：annotation 引用了审计原文的错误算例 → 本 change 只引用 spec 的公式与 archive 的 Decision，不抄审计算例
  （见 design.md Decision 3）