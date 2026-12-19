## Why

`wayfinder-opsx-code-review` 审计 `A-2` 桶唯一未闭合条目 **AC-84**（`θ_Voronoi > θ_{1/e}` 成立条件只是散文非条款）。
HEAD 实测（Step 2 explorer）：

- 不等式 `θ_Voronoi(N_e, d_c) > θ_{1/e}(β)` 成立 **当且仅当** `β > 1/(1 − cos θ_Voronoi)`（`(N_e=16, d_c=16)` 下
  `θ_Voronoi = 1.173547425919682 rad`，`β* = 1.6310099132584182`）。
- `openspec/specs/wayfinder/spec.md` req-11 正文的无条件 MUST 句（`:256`）写 `θ_Voronoi > θ_{1/e}` strictly under the MVP
  configuration，未加 β 条件；而仓库自身调度（`phase_boundaries()` + `beta_effective()`）有 **9207 / 100000** 步落在反转区（req-11 复算）
  （Phase 1 全部 5000 步固定 `β = 1.0`，余量 −22.7607°；Phase 2 4207 步）。
- 一般条件 `1/(1 − cos θ_Voronoi)` 在 `openspec/specs/**` 全树 **零命中**；`req-11` 只在 `:268` 与 `:284-286` 的
  Scenario 里以 `β = 16` 单点形态出现；唯一测试 `tests/test_sphere.py::test_voronoi_self_consistency_against_1_e_boundary`
  也只守 `β=16` 单点（`arccos(15/16) ≈ 20.36°`）。
- 审计原文的「MAY 级散文」措辞不准（req-11 内 `MAY` 零命中，`:256`、`:268` 均为 MUST 句），但**实质缺陷成立**：
  一般 β 条件未写成可对账条款，且无条件 MUST 句在调度反转区为假。

## What Changes

- `openspec/specs/wayfinder/spec.md` req-11（MODIFIED，经 delta spec + 同步 live spec）：
  - 把 `:256` 的无条件 MUST 句限定为「在 `β > 1/(1 − cos θ_Voronoi)` 的条件下」；
  - 新增 MUST 级等价条款：`θ_Voronoi > θ_{1/e}(β)` ⟺ `β > β* := 1/(1 − cos θ_Voronoi)`（MVP 点 `β* ≈ 1.6310`），
    并显式声明 Phase-1 调度 `β = 1.0` 处不等式为假（余量 −22.7607°）；
  - 新增 Scenario `Geometric self-consistency threshold` 给出阈值与反转区的可验条款。
- `tests/test_sphere.py`：新增 `test_voronoi_self_consistency_threshold_beta_star`，钉住 `β*`、`β=16` 成立、`β=1.0` 不成立。

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

- `wayfinder`: req-11 (`4070 MVP Hyperparameter Set`) 的几何自洽判据加上 β 条件条款与 Scenario。

## Impact

- **Affected code**：`openspec/specs/wayfinder/spec.md`（req-11 正文 + Scenario）；`tests/test_sphere.py` 新测试；`src/` 0 处
- **Evidence**：audit 条目 AC-84（`.audit/wayfinder-opsx-code-review/lists/opsx-changes.md` A-2 桶）；explorer 实测（run `.pi/loop/runs/2026-12-20-wayfinder-opsx-code-review-A-2.md`）
- **Risk**：只加 β 条件条款，不改 `θ_Voronoi` / `θ_{1/e}` 数值闭式本身
