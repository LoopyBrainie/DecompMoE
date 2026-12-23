## Context

wayfinder `Req 7`（`openspec/specs/wayfinder/spec.md:145`）只写闭式约束，不给代码级常量名：

- `‖∂logit/∂C‖₂ ≤ β_max = 32`
- `‖∂logit/∂c_i‖₂ ≤ β_max = 32`

`decompmoe/beta.py` 目前只导出 C 侧常量 `MAX_GRAD_PER_C = 32.0`；`decompmoe-skeleton` 的 `req-5`（`:93`）与 `req-20`（`:528`）两条 SHALL export 清单都只列 `MAX_GRAD_PER_C` + `MAX_GRAD_PER_GAMMA`（`req-20` 另列 `MAX_GRAD_PER_GAMMA_PHASE4`）。`tests/test_beta.py` 的 `test_constants_exported` 只守 C 侧 / γ 侧常量。

`req-1` 把公开面计数写成**规范性**条款（去重 union 76 / 未去重 per-module sum 77 / 包级 `__all__` 79），并由 `tests/test_a3_contract_alignment.py`、`tests/test_metrics_docstring_union_count.py`、`scripts/recompute_docstring_numbers.py`、`src/decompmoe/__init__.py` 的 docstring 与 `src/decompmoe/metrics.py` 的注释三处复述。归档 change `2026-10-04-phase2-gamma-reset-ramp-closure` 的先例表明：加公开符号必须整体 bump 三个计数，且明确否决「不进 `__all__`」的规避。

## Decisions

### D1 — 常量落在 `decompmoe.beta`，与 `MAX_GRAD_PER_C` 同源

`MAX_GRAD_PER_CI: Final[float] = 32.0` 与 `MAX_GRAD_PER_C` 定义在同一处（`src/decompmoe/beta.py`，紧邻 `MAX_GRAD_PER_C`），因为它俩是同一个数学量 `β_max = 32` 在两个微分方向上的孪生上界：`∂logit/∂C = β·c_i`、`∂logit/∂c_i = β·C`，在 `‖C‖₂ = ‖c_i‖₂ = 1`、`β = 32` 时范数都是 32。同源放置让「retune β_max 时两条界一起动」成为结构性事实，而不是两个可各改各的魔数。

数值闭式：`32.0`（与 `MAX_GRAD_PER_C` 逐位相同、`== BETA_MAX`），bare `==`。

### D2 — 必须进 `__all__` 并 bump `req-1` 三个计数（`76/77/79 → 77/78/80`）

新公开符号 ⇒ `beta.__all__` 加一项、包级 `__init__` 再导出并加进 `__all__`：去重 union `76 → 77`、未去重 per-module sum `77 → 78`、包级 `__all__` `79 → 80`（+3 dunders）。新符号无跨模块同名碰撞，`req-1` 的「唯一碰撞是 `flops_per_token`」叙述不变。

被否决的替代方案：让 `MAX_GRAD_PER_CI` 不进任何 `__all__`（保持 76/77/79）。那会同时违反 `req-1` 的枚举义务与计数 guard——同 `2026-10-04-phase2-gamma-reset-ramp-closure` D6 的否决理由。

同步面（必须一起 bump，否则计数测试报红）：
- `openspec/specs/decompmoe-skeleton/spec.md` `req-1` 正文与 Scenario；
- `src/decompmoe/__init__.py` 模块 docstring 的 `77 names / 80 in total`；
- `src/decompmoe/metrics.py` 的 `_UR_WINDOW_STEPS` 私有依据注释（`77-name union` / `push it to 78`）；
- `scripts/recompute_docstring_numbers.py` claim 8 的三个字面量（`77 / 78 / 80`）；
- `tests/test_a3_contract_alignment.py`（5 条断言 + 2 处 docstring）、`tests/test_metrics_docstring_union_count.py`（3 个模块常量 + 2 个测试名 + 3 处 docstring）。

### D3 — `req-5` / `req-20` 两条 SHALL export 清单都补（不是一条）

两处清单分别表述「逆温 sigmoid 的梯度界」(`req-5`) 与「operational-domain 模块级常量」(`req-20`)；两条都是 `inverse_temperature` 的导出义务，且两份清单在 HEAD 上就已并列 `MAX_GRAD_PER_C` + `MAX_GRAD_PER_GAMMA`。只补一处会让另一处成为新的对账缺口，故两处都加。

`req-5` 新增一条 c_i 侧 Scenario：`‖∂logit/∂c_i‖₂ = β · ‖C‖₂ ≤ β_max = MAX_GRAD_PER_CI = 32.0`（`‖C‖₂ = 1`），使 `req-5` 自身也有 c_i 侧的可验条款，而不只是导出清单里的一个名字。

### D4 — `wayfinder` `req-7` 不动

`openspec/specs/wayfinder/spec.md:145` 已把 `‖∂logit/∂C‖₂` 与 `‖∂logit/∂c_i‖₂` 两条界并列写出（`≤ β_max = 32`）。缺的是 skeleton 侧的导出名与测试守卫，不是 wayfinder 的数学条款——不越 capability 改 wayfinder。

### D5 — 数学依据：两条界同值

`logit = β·(Cᵀc_i − 1)`。对单位球上的 `C`、`c_i`：

- `∂logit/∂C = β·c_i` ⇒ `‖∂logit/∂C‖₂ = β ≤ 32`；
- `∂logit/∂c_i = β·C` ⇒ `‖∂logit/∂c_i‖₂ = β ≤ 32`。

两式结构对称（互换 `C ↔ c_i`），故 `MAX_GRAD_PER_CI == MAX_GRAD_PER_C == BETA_MAX == 32.0`。该数值断言在 `tests/test_beta.py::test_max_grad_per_ci_is_the_centroid_side_twin_of_max_grad_per_c` 以 bare `==`（常数精确相等）与 `pytest.approx(..., abs=1e-9)`（autograd 实测值）两层钉住。