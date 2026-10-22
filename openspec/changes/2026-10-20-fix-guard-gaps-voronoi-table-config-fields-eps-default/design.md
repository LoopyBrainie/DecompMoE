# Design: fix-guard-gaps-voronoi-table-config-fields-eps-default

## 1. 判定：这三条是否涉及 spec 修正？

**结论：不涉及。** 三条的 spec 条款都已规范地要求目标性质，缺陷是**缺可执行
守卫**，不是条款写错。逐条取证：

| 条目 | 已规范要求该性质的条款 | spec 规定的检查形式 | 今天可满足？ | 缺陷性质 |
|---|---|---|---|---|
| AC-12 | req-6 body「MUST compute this value via bisection on the equation …, **NOT via a hard-coded table**」+ Scenario *no hard-coded table values* 的 THEN 括注「no fast-path table — **every input must bisect**」 | WHEN: grep 四个**数值** `0.9076`/`0.4494`/`0.380`/`0.0971` | **是**：四个字面量在 `src/` 全树 0 命中（raw substring 与边界精确两种口径均为 0） | body 条款无守卫。Scenario 规定的是**一次归档实现的快照 grep**，无法执行它自己陈述的意图 |
| AC-13 | req-21 Scenario *MVPConfig field set is exactly …*：恰好 11 项，且「**`β_min` and `β_max` are NOT MVPConfig fields**」 | `[f.name for f in dataclasses.fields(MVPConfig)]` | **是**：当前恰好 11 项 | 零守卫（唯一一条是 `tests/test_a3_contract_alignment.py:324` 的单名黑名单，服务于另一条局部论断） |
| AC-60 | req-19「The default `eps` **SHALL** equal `1e-6`」 | — | **是**：当前默认值就是 `1e-6` | 零守卫 |

这正是审计清单 B 定义的「断言缺失」类：「缺陷是**二值的**：……**断言缺失**……
这批条目**不需要开 OpenSpec change**，不需要新的 Decision 记录」
（`.audit/wayfinder-opsx-code-review/lists/direct-fixes.md`）。故本 change 用
`.openspec.yaml` 的 `skip_specs: true` 形态，**零 delta**，先例是归档 change
`2026-09-24-fix-test-constants-principle-form-migration`（只有
`proposal.md`/`design.md`/`tasks.md` + `skip_specs: true`，无 `specs/` 目录）。

**但 AC-12 的 spec 条款不能照字面实现就完事**——这正是缺陷所在：Scenario 规定
的 4 字面量 grep 在表被改名或改值后照样通过。故守卫分两层：

- **层 1（W1）**：照 spec 字面实现该 Scenario（四值 grep），把「检查形式与执行
  者不一致」这条指控关掉。
- **层 2（W2）**：追加结构性守卫，执行 req-6 **body** 的「NOT via a hard-coded
  table」条款——body 才是规范要求所在，Scenario 的括注是它的意图复述。

## 2. AC-12 的守卫为什么只能是结构性的

一张**取值正确**的表，在**行为上**与二分不可区分：它同样满足 residual
`< 1e-9`、同样满足 6dp 字面量 `1.173547` / `1.020506`、同样满足
`round(θ, 4) == 1.1735`。因此**任何行为断言都抓不到它**——这是可判定的结论，
不是实现难度问题。实测佐证：插入正确值的 `_T` 表后全仓 642 passed / 0 failed。

仓库自身政策对这一类有明确归属：归档 change
`2026-09-01-fix-math-consistency-audit-2026-08-apply` design.md:22 —

> **禁止性约束用 grep/source-inspect，算式用数值对账**

req-15 / req-16 的两层结构是同一思路的制度化：req-15 *Hard-Constraint Grep
Invariants* 收「可被字面 grep 验证」的不变量，req-16 *Centroid Driver Semantic
Invariants* 收「grep 验证不了」的语义不变量，并把 req-15 移除的
`arctan(pi / sqrt(d_c))` 不变量连同具名守卫一起收进语义层。req-15 的原文说明
了这个搬家理由：

> the latter can be circumvented by a syntactically different but semantically
> equivalent expression

本 change 的 W2 与 W5 正是把同一函数上的两条 source 级守卫按同一思路落到
AST 作用域。

## 3. 守卫设计

### 3.1 W2 的两条规则（G1 / G2）

**G1 — `sphere.py` 无模块级 dict 字面量。**

理由：按 `(N_e, d_c)` 索引的快路径表**必然**是 dict；禁掉容器即禁掉整族规避，
含「表定义在别处再 import 进来」——那种情况表的**使用**仍会被 G2 抓到。
今天 `sphere.py` 的模块级绑定只有 `_GL8` / `_GL16`（tuple）、`_QUAD_RTOL`、
`_QUAD_MAX_PANELS`、`VORONOI_AREA_SAMPLES`、`VORONOI_AREA_SEED`、`__all__`
（字符串 list）——**无 dict**，G1 今天为绿。

**G2 — `canonical_voronoi_angle` 的可执行体内：**

- 无 `ast.Return` 的值为 `ast.Constant`（常数返回）或 `ast.IfExp`（条件常数
  返回）；
- 无 `ast.Dict` 字面量（内联表）；
- 无 `ast.Subscript`（任何表/下标读取）；
- 无 `dict.get` / `dict.getitem` 调用。

**为什么禁全部 subscript 而不只禁「模块级 dict 的 subscript」**：若只禁 dict
下标，则「模块级 list/tuple + 下标」这条规避路径留在缝里；而若按「模块级
容器」定义禁，又会波及 `_GL16` 这类正当的数值表。禁**全部** subscript 的爆炸
半径被限制在「`canonical_voronoi_angle` 这一个函数」内——该函数的职责是「对
任意输入做二分」，任何下标读取都与该职责冲突。今天该函数的可执行体是：

```python
    if num_experts < 2:
        raise ValueError(...)
    if signature_dim < 2:
        raise ValueError(...)
    return _cap_radius(1.0 / num_experts, signature_dim)
```

无 subscript / dict / 常数返回 → G2 今天为绿。

**为什么用 AST 而不是子串**：docstring 是 `ast.Expr` 包一个字符串常量，不是可
执行代码；用 AST 解析天然不把散文当代码。impl docstring 里现存的 `**` 出现
在字符串中（`ast.Expr` + `ast.Constant`），在 AST 口径下不是 `ast.BinOp`，
故不会误报。

### 3.2 W1 的匹配口径

spec 说 grep 的是 *the MVP **values***。本 change 按**数值字面量边界精确**匹配
（前后不得再接数字或小数点），而非裸子串：

- 裸子串会把 `0.38012`（**另一个数**）误判为命中 → 伪红；这是守卫的缺陷，
  不是代码的缺陷。
- 边界匹配对「MVP 值」这一语义是忠实的，且消除该伪红。

该口径差异写进测试 docstring，不留给读者猜。

### 3.3 W5 的 AST 作用域

原检查对 `inspect.getsource(canonical_voronoi_angle)` 做子串扫描，**含
docstring**。改后按 `ast` 解析并在**可执行体**内：

- 按被调用名禁 `atan` / `atan2` / `arctan` / `acos` / `asin` / `acosh` /
  `sqrt`（`math.sqrt` / `numpy.sqrt` 等以属性名尾部匹配，与
  `tests/test_extraction.py::_call_name` 同形）；
- 禁任何 `ast.BinOp` + `ast.Pow`——堵住 `d_c ** 0.5` 这条 `**` 拼法。

测试名与 req-16 Scenario 点名的四条 AND 子句**全部保留不动**（req-16 写明
「the referenced name MUST be `test_canonical_voronoi_angle_not_arctan_shortcut`」）。

**为什么验证要拆成 M5 / M5b 两支**：把返回值真的换成短路式（`math.atan(math.pi
/ (signature_dim ** 0.5))`）时，该测试的**第一轴**（6dp 字面量）就先拦下——
因为角度值本身变了。这证明「测试会红」，却**没有隔离出源码轴**：一个只看
「测试红不红」的读者会误以为是数值断言抓到的。因此补一支 M5b：**返回值保持
正确**，只在 body 里引入禁止构造；此时数值三轴全过，只有源码轴可能触发，
失败信息里的「executable body」即源码轴亲自开火。这才是「旧朴素扫描的漏报
方向（`** 0.5`）已被堵上」的可证形式。

### 3.4 W3 / W4 的形式

- W3 直接用 req-21 Scenario **自己规定**的枚举形式
  `[f.name for f in dataclasses.fields(MVPConfig)]`；精确集合相等**蕴含**
  `β_min` / `β_max` 不在列，失败信息里的 `actual=[...]` 会直接点名
  `beta_max`。
- W4 用 `inspect.signature` + `pytest.approx(1e-6, abs=1e-12)`，与
  `tests/test_extraction.py:461` 的同类守卫同形；`abs=1e-12` 是闭式浮点声明的
  钉值零容差（governance req-gov-1 obligation 2）。

## 4. Decisions

- **D1**：`skip_specs: true`，零 delta。依据 §1 判定 + 归档 change
  `2026-09-24-fix-test-constants-principle-form-migration` 的同型先例。
- **D2**：W1 用边界精确匹配而非裸子串（§3.2）。
- **D3**：W2 的 G2 禁该函数体内**全部** subscript，而非只禁 dict 下标
  （§3.1）。
- **D4**：W5 禁该函数体内**全部**幂运算（`ast.Pow`），而非只禁
  `signature_dim ** 0.5` 这一种拼法。理由：幂运算在该函数里没有正当用途，
  精确到「哪一种拼法」反而把规则写窄。
- **D5**：`tests/test_a3_contract_alignment.py:324` 的局部黑名单**保留不动**
  （不同文件、不同局部论断；按「不改进邻近代码」的纪律）。
- **D6**：`.audit/**` **不动**（未版本化：`.gitignore:37` 排除，
  `git ls-files .audit` 为 0）。AC-12 变异结论的更正只落在本 change 的
  `evidence/` 与 `tasks.md`。

## 5. 风险

- **门禁判读**：本仓的 `run_gates.py` 在工作树于运行期间被改动时报
  `GATE RESULT INVALID`（exit 2），**不可读作通过**。故门禁必须在树静止时跑，
  跑前跑后各确认一次 `git status --porcelain` 为空。
- **CRLF 污染**：`tests/test_sphere.py` 与 `tests/test_config.py` 必须是全 LF；
  改完做字节级 CRLF 计数（应为 0），并确认 `git diff --stat` 不报
  `CRLF will be replaced by LF`（先例：归档 change
  `2026-09-24-fix-test-constants-principle-form-migration` tasks 3.1）。
- **还原校验**：变异验证必须还原目标文件并校验字节一致，否则会污染工作树。

## 6. 范围外

- **不改 spec 正文**（§1 判定）。
- **不建「spec 有 SHALL → 必须有守卫」的通用 lint**：属结构性工程，且会牵动
  40+ 条现存条款的合规面（`2026-10-19-fix-ne2-plateau-attribution` 已把它列为
  范围外）。
- **不归档 `2026-10-19-fix-ne2-plateau-attribution`**：独立且已完成（24/24）。
  本 change 无 req-6 delta，与它**无顺序依赖**；若它被并发归档，只需在树落定
  后重跑门禁。
- **不删两个空壳 change 目录**（`fix-review-findings-voronoi-precision-and-lineage`、
  `2026-09-26-followup-spec-wording-bugs-after-precision-disclosure`）：二者均未被
  git 跟踪的空目录，按「保留空目录壳」的纪律原样留下。
