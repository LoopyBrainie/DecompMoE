# Proposal

## Why

`decompmoe-skeleton` req-6 carries a **causal attribution that is false**, and it
contradicts the code as it now stands.

The clause reads:

> The `N_e = 2` case still looks accurate (`6.71e-9` **relative to `π/N_e`**, absolute `1.0537e-8`) only because bisection lands on the `x >= 1.0` early-return plateau at `π/2` — i.e. on the plateau disclosed in `canonical_voronoi_angle` — not because the quadrature is accurate there.

Measured (`evidence/measure_ne2_plateau.py`, reproducible at the baseline below):

| quantity | measured | the clause implies |
|---|---|---|
| `canonical_voronoi_angle(2, d_c)` | `1.5707963162581635` | on the plateau |
| plateau left edge `b` | `1.5707963162581846` | — |
| gap below `b` | `2.1094237467877974e-14` rad (95 float ulps) | 0 |
| `math.sin(answer)` | `0.9999999999999999` (2 ulps under `1.0`) | `1.0` |
| `_cap_area(answer, 16)` | `0.49999997735653384` | `0.5` (early return) |

The `x >= 1.0` early return fires only where `math.sin(theta)` still rounds to
exactly `1.0`, i.e. on the CLOSED interval `[b, π/2]`. The `N_e = 2` answer is
**95 ulps BELOW** `b`, so the early return does not fire there; the value comes
from the quadrature at a 2-ulp argument, and the residual `0.5 − G(answer) =
2.264347e-08` is set by the bisection's own `break < 1e-13` bracket and its
midpoint return.

Two further consequences the clause does not state:

1. **The requirement body's own bound is violated at `N_e = 2`.** The body says
   the implementation MUST bisect "on the equation (residual `< 1e-9` …)". That
   holds for every `N_e >= 3` (measured `2.91e-14` at `N_e = 3`, `1.74e-14` at
   `N_e = 16`, `2.67e-15` at `N_e = 64`) and is **VIOLATED at `N_e = 2`** by
   `2.264347e-08` — 22.6× the bound. `N_e = 2` is the unique degenerate point
   because `1/N_e = 0.5` is exactly the plateau value.
2. **The two quoted figures are different quantities.** The absolute distance to
   `π/2` is `1.0536733e-08`; the plateau WIDTH is `1.0536712e-08`. They differ
   by exactly the `2.11e-14` overshoot, and the clause quotes one while
   attributing it to the other.

This change closes the contradiction with `src/decompmoe/sphere.py`, whose
`canonical_voronoi_angle` docstring now states the correct mechanism
(commit `17c7ba3`) and, by naming and measuring the plateau, makes the
cross-reference "the plateau disclosed in `canonical_voronoi_angle`" TRUE for
the first time.

> **基线 = HEAD `17c7ba3`** (2026-10-19). All measurements taken there; the
> evidence script is re-runnable and prints every figure it asserts.

## What Changes

- **BREAKING (`decompmoe-skeleton` spec text)** — req-6's `N_e = 2` clause is
  rewritten: the cause is identified as the bisection bracket (the root of the
  defining equation at `N_e = 2` IS `π/2`, because `G(π/2) = 0.5`), the plateau
  is named and quantified (`b`, width `2^(-53/2)`), the answer's position
  relative to `b` is measured (`2.1094237467877974e-14` rad, 95 ulps below), the
  early return is explicitly DENIED, and the two quoted figures are declared
  DISTINCT.
- **BREAKING (`decompmoe-skeleton` spec text)** — the body's blanket
  "(residual `< 1e-9` …)" is qualified: it holds for every `N_e >= 3` (with
  measured values) and `N_e = 2` is the single stated exception at
  `2.264347e-08`.

The two figures the clause already quoted — `6.71e-9` relative to `π/N_e` and
`1.0537e-8` absolute — are **unchanged**; they were correct, and only their
attribution was wrong.

## Capabilities

### New Capabilities

（无。本 change 不引入新 capability。）

### Modified Capabilities

- `decompmoe-skeleton`: req-6 *Voronoi Self-Consistency Threshold*（body 的
  residual 界限定 + `N_e = 2` 归因句）。

## Impact

**无公开 API 变更，无数据格式变更，无迁移。** `src/decompmoe/sphere.py` 的
可执行行为不变——本 change 只改 spec 文本；实现侧的正确表述已在 commit
`17c7ba3` 落地。

- `openspec/specs/decompmoe-skeleton/spec.md` 的正文变更会触发
  `lint_no_line_pointers.py`（缺陷类 C4：行号指针）与 `lint_req_gov_6_citation.py`
  （标题绑定，基线 `17c7ba3`），故 delta 全文替换时必须保持锚点与引用形式合法——锚点
  `<a id="req-6"></a>` 不变（基线 `17c7ba3`），故 `req-gov-10` 的 anchor
  ledger 比对预期为零丢失。
- `req-6` 在 `lint_no_source_field_drift.py` 的 `SOURCE_EXEMPTIONS` 中登记为
  `("decompmoe-skeleton", "req-6")`，故本 Requirement 无 `**Source:**` 字段
  是既有豁免；delta 保持该状态（不新增字段），豁免键与锚点均不变。
- 门禁面：本 change 不新增 lint，不改动 `run_gates.py` 或 `CLAUDE.md`
  （`req-gov-7`）。
