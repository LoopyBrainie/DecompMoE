# Proposal: fix-guard-gaps-voronoi-table-config-fields-eps-default

## Why

三条 spec 条款**已经规范地要求**了目标性质，但仓库里**没有可执行守卫**。它们
不是「spec 写错了」，而是「spec 说了、没人验」。本次 change 只补守卫，**不改
spec 正文**（判定见 `design.md` §1）。

### AC-12 — req-6 的「NOT via a hard-coded table」无守卫

`decompmoe-skeleton` req-6 *Voronoi Self-Consistency Threshold* 的 body 写明：

> The implementation MUST compute this value via bisection on the equation …,
> **NOT via a hard-coded table**.

其 Scenario *no hard-coded table values* 规定的检查形式是 grep 四个**数值**
`0.9076` / `0.4494` / `0.380` / `0.0971`，THEN 括注「no fast-path table —
**every input must bisect**」。

而执行者 `tests/test_sphere.py::test_no_hardcoded_table_values` grep 的是
**标识符名** `_VORONOI_MVP_TABLE`。两个问题：

1. **检查形式与 spec 规定的不一致**——spec 说查数值，测试查名字。
2. **更关键：spec 规定的那种检查本身也执行不了它自己陈述的意图。** 一张**取值
   正确**的表、或一张**改了名**的表，都能同时骗过名字 grep 与四值 grep。

实测（基线 `1261f59`）：往 `src/decompmoe/sphere.py` 插入模块级表
`_T = {(16, 16): 1.1735474259197175, (64, 16): 1.0205068247837132}`（**正确值**）
并接上快路径 `if (num_experts, signature_dim) in _T: return _T[...]` 后，
**全仓 642 passed / 0 failed**——禁令完全没有被执行。

把值改回历史上的错值（`0.9076` / `0.4494`）反而会红 14 个测试（基线 `1261f59`）：那些红来自
**数值钉值**（6dp 字面量、residual），不是来自「不得有表」这条禁令。禁令需要
**结构性**守卫。

### AC-13 — req-21 的 MVPConfig 精确字段集零守卫

req-21 *Frozen MVP Hyperparameter Set — D1 Geometric-Only Fields* 的 Scenario
*MVPConfig field set is exactly the geometric constants plus β_initial* 规定：

> **WHEN** the set of dataclass field names on `MVPConfig` is enumerated via
> `[f.name for f in dataclasses.fields(MVPConfig)]`
> **THEN** the set equals exactly `{…11 个字段…}` (11 fields; **`β_min` and `β_max`
> are NOT MVPConfig fields**)

执行者 `tests/test_a3_contract_alignment.py:324` 只有一条单名黑名单
`"centroid" not in MVPConfig.__dataclass_fields__`。全仓 `__dataclass_fields__`
只出现这一次，`dataclasses.fields` 一次都没有。

实测：给 `MVPConfig` 加第 12 个字段 `beta_max: float = 32.0`（**spec 明文禁止**
的字段）后，**全仓 642 passed / 0 failed**。

附带一处：该黑名单是子串比对，连它本想拦的 `centroids`（复数）都拦不住。

### AC-60 — req-19 的 `eps` 默认值无守卫

req-19 *Spherical L2 Normalization — max(…z…, ε) Formula* 写明：

> The default `eps` **SHALL** equal `1e-6`.

`tests/` 全树 11 处 `inspect.signature(...)`（基线 `1261f59`）无一指向
`sphere.spherical_l2_normalize`。实测把默认值改成 `1e-5` 后，**全仓 642 passed
/ 0 failed**。

同仓 `extract_C` 的同名默认值**已被钉住**（`tests/test_extraction.py:461`），
故这是守卫不一致，不是有意不设防。

### 折叠项 — arctan 守卫的源码检查是朴素子串扫描

`tests/test_sphere.py::test_canonical_voronoi_angle_not_arctan_shortcut` 的
「3b」轴对 `inspect.getsource(canonical_voronoi_angle)` 做**朴素子串扫描，且含
docstring**：

```python
banned = [tok for tok in ("atan", "arctan", "acos", "asin", "sqrt") if tok in source]
```

两个失效方向（`2026-10-19-fix-ne2-plateau-attribution` 的 design.md 范围外
item E 已登记，并建议「把检查限定到 AST body 的 `ast.Call` 节点」）：

- **伪红**：docstring 散文里出现 `sqrt` 即报红——本仓自己的 docstring 因此被迫
  把 `sqrt(d_c)` 写成 `2^(-53/2)` 绕开。
- **漏报**：实现写 `d_c ** 0.5`（无 `sqrt` 记号）即绕过。

同属 req-6 的同一个函数，同一类守卫缺陷，本次一并修。

## What Changes

**全部改动都在 `tests/`；`src/**` 与 `openspec/specs/**` 均不改。**

- **`tests/test_sphere.py::test_no_hardcoded_table_values`（改写断言体，测试名不变）**
  照 spec Scenario 规定的形式实现：grep 四个 MVP **数值**，要求 0 命中。匹配
  按**数值字面量边界精确**（前后不得再接数字或小数点），因为 Scenario 说的是
  *the MVP **values***：裸子串会把 `0.38012`（另一个数）误判为命中，那是守卫
  的伪红而不是代码的缺陷。既有的 `_VORONOI_MVP_TABLE` 标识符 tripwire 保留。

- **`tests/test_sphere.py::test_canonical_voronoi_angle_has_no_constant_return_path`（新增）**
  req-6 body「NOT via a hard-coded table」的结构性守卫，两条与**名字无关、与取值
  无关**的规则：G1 `sphere.py` 无模块级 dict 字面量（按 `(N_e, d_c)` 索引的表
  必是 dict；禁容器即禁整族，含从别处 import 的表——其**使用**由 G2 抓）；G2
  `canonical_voronoi_angle` 的**可执行体**内无常数/条件常数返回、无内联 dict、
  无 subscript（任何表或下标读取，顺带堵住 `float(_T[key])` 这类把 subscript
  包进 call 的规避）、无 `dict.get` / `dict.getitem`。用 `ast` 解析，docstring 是
  字符串常量而非可执行代码，不会误报。

- **`tests/test_config.py::test_mvp_field_set_is_exactly_the_geometric_constants_plus_beta_initial`（新增）**
  按 req-21 Scenario **自己规定的枚举形式**断言字段集精确相等（11 项），失败
  信息内嵌 `actual={sorted(names)}`。

- **`tests/test_sphere.py::test_spherical_l2_normalize_default_eps_is_1e_6`（新增）**
  按 `inspect.signature` 钉住 `spherical_l2_normalize` 的 `eps` 默认值为 `1e-6`
  （`pytest.approx(1e-6, abs=1e-12)`，与 `tests/test_extraction.py:461` 的同类
  守卫同形）。

- **`tests/test_sphere.py::test_canonical_voronoi_angle_not_arctan_shortcut`（改写「3b」轴，测试名与其余三轴不动）**
  源码检查从朴素子串扫描改为 **AST body 作用域**：在 body 内按被调用名禁
  `atan` / `atan2` / `arctan` / `acos` / `asin` / `acosh` / `sqrt`，并禁任何
  `ast.BinOp` + `ast.Pow`（`d_c ** 0.5` 这条 `**` 拼法）。docstring 不再参与，
  伪红随之消失。

- **新增 `evidence/mutation_check.py`**：可重跑的变异验证脚本，逐条证明新守卫
  **有鉴别力**（变异 → 报红）而非只会绿；含还原与字节一致校验。

### nothing else

不动 `openspec/specs/decompmoe-skeleton/spec.md` / `wayfinder/spec.md` /
`governance/spec.md`（三条条款均已规范要求目标性质，判定见 `design.md` §1）；
不动 `src/decompmoe/**`（本次不产生任何可执行行为变化）；不动
`tests/test_a3_contract_alignment.py:324` 的局部黑名单（它服务于
`resurrect_expert` 的局部论断，属另一条较弱声明，全局精确集合守卫已由本
change 补上）；不动 `.audit/**`（未版本化，`.gitignore:37` 已排除）。

## Capabilities

### New Capabilities

（无。）

### Modified Capabilities

（无。`.openspec.yaml` `skip_specs: true`——本 change 是 test 守卫层的
surgical 修复，**零 REQUIREMENT 行为变化**。req-6 的「NOT via a hard-coded
table」、req-21 的字段集契约、req-19 的 `eps` 默认值，三条都已在 spec 里规范
要求，本次只补它们缺失的可执行守卫。）

## Impact

- **Affected code**：无（`src/decompmoe/` **0 文件**改动；可执行行为全程不变）。
- **Affected tests**：2 文件。`tests/test_sphere.py` 新增 2 个 test function、
  改写 2 个既有 test function 的断言体；`tests/test_config.py` 新增 1 个 test
  function。新增 test function 合计 **+3**。
- **Affected specs**：无（相对基线 `1261f59`，`openspec/specs/` **0 行**改动；`skip_specs: true`）。
- **Affected wayfinder tickets**：无（本 change 不动 `wayfinder/tickets/`）。
- **Affected OpenSpec source 反链**：无变化（无 Requirement 增删改，anchor 与
  `**Source:**` 字段均不变；`lint_no_source_field_drift.py` 的
  `SOURCE_EXEMPTIONS` 登记表不变）。
- **Affected APIs / dependencies**：无。
- **Risk**：
  - **G2 的「无 subscript」是刻意收紧**：当前 `canonical_voronoi_angle` 的可
    执行体只有两条 `raise` 与一条 `return _cap_radius(...)`，故今天为绿；但将来
    若该函数需要任何下标读取，守卫会红一次。这是**有意保留的可评审 canary**——
    该函数的职责就是「对任意输入做二分」，下标查表与该职责冲突。
  - **G2 的「模块级无 dict」会波及 `sphere.py` 的未来模块级字典**：若将来引入
    与 Voronoi 表无关的模块级 dict，守卫会红一次并要求作者裁决。这是与 req-6
    禁令同域的收紧，爆炸半径限于 `src/decompmoe/sphere.py`。
  - **W5 的 AST 作用域改变了一条既有断言的强度**：原「含 docstring 的子串扫描」
    变「仅可执行体的 AST 节点」。本次实测 impl docstring 中的 `**` 出现在
    字符串里（`ast.Expr` + `ast.Constant`），不是 `ast.BinOp`，故旧文本不会
    误报；而 `d_c ** 0.5` 这一**漏报**方向被新规则堵上。
  - **门禁面**：本 change 不新增 lint，不改动 `run_gates.py` 或 `CLAUDE.md`
    （req-gov-7）。
- **Source**：
  - `openspec/specs/decompmoe-skeleton/spec.md` req-6（Voronoi Self-Consistency
    Threshold，body 的「NOT via a hard-coded table」+ Scenario *no hard-coded
    table values*）、req-19（Spherical L2 Normalization Formula）、req-21
    （Frozen MVP Hyperparameter Set — D1 Geometric-Only Fields，Scenario
    *MVPConfig field set is exactly …*）、req-16（Centroid Driver Semantic
    Invariants，Scenario *Voronoi closed form is not the arctan shortcut* 点名
    该测试名）。
  - `openspec/specs/governance/spec.md` req-gov-1 obligation 2（闭式浮点用
    `pytest.approx(value, abs=...)`）与 obligation 5（失败信息内嵌
    `actual={...}`）。
  - 归档 change `2026-09-01-fix-math-consistency-audit-2026-08-apply`
    design.md:22「禁止性约束用 grep/source-inspect，算式用数值对账」。
  - 归档 change `2026-09-24-fix-test-constants-principle-form-migration`
    （`skip_specs: true` 的 test-only change 形态先例）。
  - 归档 change `2026-10-19-fix-ne2-plateau-attribution` design.md 范围外
    item E（arctan 守卫的源码检查缺陷与 AST 修法建议）。
