# Design

## Context

见 proposal.md — Why。实测（Step 2 explorer，HEAD `a773a80`）：

- `canonical_voronoi_angle(16, 16) = 1.173547425919682 rad`，`β* = 1/(1 − cos θ_V) = 1.6310099132584182`。
- 调度（`phase_boundaries() = (1000, 6000, 26000, 56000, 100000)` + `beta_effective`）：`β_eff < β*` 的步数 9207（Phase 1 全 5000 步 β=1.0；Phase 2 4207 步）。
- `wayfinder` req-11 现文本：`:256` 无条件 MUST 句、`:268` β=16 单点 MUST 句、`:284-286` Scenario（β=16）。
- `openspec/specs/**` 中 `1/(1 − cos θ_Voronoi)` / `1.631` 零命中；`tests/test_sphere.py::test_voronoi_self_consistency_against_1_e_boundary` 只守 β=16 单点。

## Goals / Non-Goals

**Goals:** 把 `θ_Voronoi > θ_{1/e}(β)` 的 β 条件写成 MUST 级可对账条款（含阈值 `β* ≈ 1.6310` 与 Phase-1 反转区的事实），并用测试钉住。

**Non-Goals:** 不改 `θ_Voronoi` / `θ_{1/e}` 的闭式与数值；不改 `src/`；不改 skeleton req-6（其表述已显式限定 `β=16` 单点，不含无条件断言）。

## Decisions

### Decision 1: 以 wayfinder req-11 的 MODIFIED delta 落条款，并同步 live spec

**Choice**：新增 `specs/wayfinder/spec.md` delta（MODIFIED `4070 MVP Hyperparameter Set`）并同步改 live spec 的同一段。

**Rationale**：AC-84 的缺陷就在 spec 正文；`tests/test_spec_citation_integrity.py` 要求 open change 的 delta 与 live 文本一致（`/opsx-sync` 路径）。

**Alternatives considered**：只改 live 不加 delta —— 违反 OpenSpec 流程；只加 delta 不同步 —— 该测试会红。

### Decision 2: 条款措辞

**Choice**：
- 把 `:256` 的无条件句改为条件式：`θ_Voronoi > θ_{1/e}(β)` 的成立条件是 `β > β* := 1/(1 − cos θ_Voronoi)`（`(16,16)` 下 `≈ 1.6310099132584182`），并写明 Phase-1 调度 `β = 1.0` 处为假（余量 −22.7607°），**MUST NOT** 无条件断言。
- 在 `:268` 的 β=16 的条款后补括号：一般条件为 `β > 1/(1 − cos θ_Voronoi)`，`β = 16` 是 worked point 而非唯一允许值。
- 新增 Scenario `Geometric self-consistency threshold`：WHEN 比较 `θ_{1/e}(β)` 与 `θ_Voronoi(16, 16)` THEN 不等式当且仅当 `β > β*` 成立；`β = 1.0` 时 MUST 为假、margin `−22.7607°`。

**Rationale**：条款必须可被测试直接对账（`β*` 数值闭式 + 反转点事实）；保留 β=16 的原有 worked example 不动以保兼容。

### Decision 3: 测试 `test_voronoi_self_consistency_threshold_beta_star`

**Choice**：`tests/test_sphere.py` 新增测试：`β* == pytest.approx(1.6310099132584182, abs=1e-12)`；
`θ_Voronoi > arccos(1 − 1/16)`（β=16 成立）；`not (θ_Voronoi > arccos(1 − 1/1))`（β=1.0 不成立）；
margin `math.degrees(θ_Voronoi) − 90 == pytest.approx(-22.76068543636059, abs=1e-9)`；均附 `actual=`。

**Rationale**：`CLAUDE.md` §6 第 8 条：浮点闭式 `pytest.approx(..., abs=...)` + `actual=`。

## Risks / Trade-offs

- [新条款改动既有 MUST 句的措辞] → 只加条件限定、保留原残差 `< 1e-9` 句与数值不动。
- [测试对 `β*` 字面量敏感] → 闭式由 `math.cos` 计算，字面量是 16 位有效数字，`abs=1e-12` 只覆盖末位。

## Open Questions

（无）
