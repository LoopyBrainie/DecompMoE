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

### A second audit (2026-10-19, against HEAD `17c7ba3`) found FOUR further
defects in the SAME Requirement, all of which the first draft of this change
had left in place.

| # | location | defect |
|---|---|---|
| A1 | req-6 Scenario "d_c = 2 affine degeneration" | `in particular \`canonical_voronoi_angle(N_e, 2) == π/2\` exactly` — `N_e` is a FREE variable, so it reads as "for any `N_e` the result is `π/2`", but the root is `π/N_e`, which is `π/2` only at `N_e = 2`. It also names a FUNCTION, and the function returns a float that is never exactly `π/2` (measured `1.053673e-08` away at `N_e = 2`) |
| A2 | req-6 body | `canonical_voronoi_angle(N_e, 2)` deviates from `π/N_e` by an amount **independent of `N_e`** (`≈ 4.46e-14` absolute at every `N_e` measured) — the constancy holds only for `N_e >= 4`. It is `1.509903e-14` at `N_e = 3` and `1.053673e-08` at `N_e = 2`, i.e. `2.4e5×` larger, and the sentence's subject is precisely the `N_e = 2` case |
| A9 | req-6 body | `the implementation DOES attain that identity` — the identity is `G(θ) = θ/π` in the QUADRATURE; the returned float is a bisection approximation to the root, not the root |
| — | the first draft of THIS change | the `N_e = 2` residual `2.264347e-08` was quoted without its `signature_dim`: the residual GROWS with `signature_dim` (`4.743187e-09` at `2`, `1.517820e-08` at `8`, `2.264347e-08` at `16`, `4.699776e-08` at `64`). Quoting it as a constant of `N_e` is the C6 defect class this change exists to eliminate — committed here, against myself |

The same audit found the first draft's plateau width `= 2^(-53/2)` slightly too
strong: measured `1.053671194739536e-08` against the closed form
`1.0536712127723509e-08`, a `1.7e-8` relative gap set by the `2.22e-16` float
grid near `π/2`, so the delta now says `≈` and states the gap.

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
- **BREAKING (`decompmoe-skeleton` spec text)** — the `d_c = 2` root claim
  (A1): `canonical_voronoi_angle(N_e, 2)` is restated as targeting `π/N_e`,
  which is `π/2` only at `N_e = 2`, with the implementation explicitly named
  as returning an APPROXIMATION to the root rather than the root.
- **BREAKING (`decompmoe-skeleton` spec text)** — the "independent of `N_e`"
  deviation claim (A2) is restricted to `N_e >= 4` with the measured per-`N_e`
  values, and the `N_e = 3` / `N_e = 2` exceptions are named with their own
  figures.
- **BREAKING (`decompmoe-skeleton` spec text)** — "the implementation DOES
  attain that identity" is scoped to the QUADRATURE (A9), distinguishing the
  quadrature's exactness from the returned float's bracket approximation.
- **BREAKING (`decompmoe-skeleton` spec text)** — the `N_e = 2` residual is
  quoted WITH its `signature_dim`, and its growth across `signature_dim` is
  stated, so the figure can no longer be read as a constant of `N_e`.
- **`≈` instead of `=`** — the plateau width is stated as
  `1.0536712e-08` rad ≈ `2^(-53/2)` with the `1.7e-8` relative gap named.

**Companion code corrections** (committed alongside, referenced from
`tasks.md`): the `sphere.py` docstring's ulp label is corrected (`sin(theta)`
is ONE ulp under `1.0`; `x = sin^2(theta)` is TWO), the refuted attribution is
removed from `tests/test_sphere.py`'s comments, assertion messages and
variable names, and a new guard pins the absolute-distance / plateau-width
pair so the two cannot be swapped again.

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
