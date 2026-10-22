# Proposal: fix-voronoi-fastpath-guard-closure-scope

## Why

`2026-10-20-fix-guard-gaps-voronoi-table-config-fields-eps-default`（已归档）补上了
三条「spec 已要求、但无执行守卫」的断言。对它做的**对抗评审**随后证明：其中两条守卫
**存在可存活的规避路径**，且第一版实现与 spec 规定的检查形式**不一致**。本 change
只做两件事：**把守卫修到评审证明的变异全部报红**，并**修正两处失效的事实性表述**。

| 评审 finding 类别（基线：归档 change `2026-10-20-fix-guard-gaps-voronoi-table-config-fields-eps-default` 的对抗评审） | 数量 |
|---|---|
| 「变异存活 / 检查形式偏离」 | 6 |
| 源码与 spec 的事实性表述错误 | 2 |
| 合计（逐条处置见 `design.md` §2） | 8 |

### F-1（BLOCKER）— req-6 快路径禁令的守卫只看得见「自己函数里的」表

第一版守卫 G1 只禁**模块级** dict 字面量，G2 只扫 `canonical_voronoi_angle`
**自身可执行体**。于是把表放进一个 **helper**，再让该函数委派过去，守卫全程静默。

评审实测（基线 `5bf6921`）：插入

```python
def _canonical_voronoi_fast(num_experts, signature_dim):
    _FAST = {(16, 16): 1.1735474259197175, (64, 16): 1.0205068247837132}
    return _FAST.get((num_experts, signature_dim))
```

并让主函数 `hit = _canonical_voronoi_fast(...)` → `return hit`，**全仓 645 passed /
0 failed**。表里是**正确值**，所以数值钉值与 residual 全部照样通过——这正是
req-6 body 那句「MUST compute this value via bisection … NOT via a hard-coded table」
**完全没有被执行**的原因。int 键的变体（`_FAST = {16: …, 64: …}`）同样存活。

这与 req-6 的正文**直接冲突**：正文的约束对象是「实现」这一整体，不是「某一个
函数体」。禁令若只能看见单函数体，就等于没有。

### F-2（MAJOR）— 四值 grep 偏离了 Scenario 规定的形式

req-6 Scenario *no hard-coded table values* 规定：

> **WHEN** `src/decompmoe/sphere.py` is grepped for the MVP values `0.9076`,
> `0.4494`, `0.380`, `0.0971`
> **THEN** zero matches (no fast-path table — every input must bisect)

第一版实现改成了**边界精确匹配**（前后不得再接数字或小数点），并在 docstring 里
声称这是「Scenario 的形式」。**声称不成立**：Scenario 说的是 *grepped for*，grep 就是
子串匹配。评审实测该改法的净效果：

- **漏报 2 条**：`0.9076000000000001`（历史错值 + 浮点噪声）与 `10.380`（历史错值作
  为后缀）—— 两者的**文本**都藏着被推翻的数值，边界匹配看不见。
- **少报 1 条**：`0.38012`（另一个数，仅数字序列相同）—— 这是唯一的「收益」，而 req-6
  Scenario 并没有要求这种宽松。

即：第一版为了「避免一条伪红」，**主动放弃了 Scenario 明文要求的检查形式**，并用
一句不成立的 docstring 断言把这变成了既定事实。守卫必须照 Scenario 的字面形式实现。

### F-3（MINOR）— G1「禁一切模块级 dict」是无锚点的收紧

G1 的形式是「模块级没有 dict 字面量」。它与 req-6 的禁令**没有形状上的关联**：
req-6 禁的是「按 `(N_e, d_c)` 索引的查表」，不是「dict」这个容器本身。真正的锚点是
**键形状** `(N_e, d_c)`——那是 spec 自己用的键。评审把它列为无锚点收紧：将来
`sphere.py` 引入一个与 Voronoi 无关的模块级 dict，守卫会红一次，而这条红与 req-6
的禁令**无关**。

### F-4（MINOR）— arctan 守卫的源码轴漏掉别名

源码轴只检查 `ast.Call` 的 `func` 标识符。于是 `_inv = math.atan` 后 `_inv(...)`
**完全绕过**（评审实测存活）。`from math import atan as _atan` 同理。旧版的朴素
子串扫描反而能抓到 `math.atan` 这个记号——**改成 AST 后覆盖面反而缩小了**，这是
一次**退化**。

### F-5（MINOR）— `src/decompmoe/sphere.py` 的一处 provenance 声明是假的

docstring 写：

> Default eps = 1e-6 matches ticket A3-1.

核验：`wayfinder/tickets/A3-1.md`（`grep -c '1e-6' wayfinder/tickets/A3-1.md` → 0，即全文
无该数值）给出的是**被取代的旧公式** `z/(‖z‖+ε)`，且**全文没有任何数值 ε**；req-19 的数值来源是
`openspec/specs/decompmoe-skeleton/spec.md` req-19（「The default `eps` SHALL
equal `1e-6`」），`wayfinder` spec 亦无该数值。故此声明**两处皆假**（公式错、数值
无出处）。

### F-6（NIT）— W4 docstring 引错了一个测试名

`tests/test_sphere.py::test_spherical_l2_normalize_default_eps_is_1e_6` 的 docstring
称同类守卫在 `tests/test_extraction.py::test_extract_c_signature`；实际函数名是
**`test_extract_C_signature`**（大写 C）。

### F-7（NIT）— spec 的 Scenario 把被推翻的数值标为「the MVP values」

req-6 Scenario 把 `0.9076` / `0.4494` / `0.380` / `0.0971` 称作 *the MVP values*。
这四个数是被数学审计**推翻**的旧表数值（历史错角 52.00° / 25.45° 与错 cap 半径
`0.380` / `0.0971`），而 MVP 的真值是 `1.173547` / `1.020506`（半径 `0.6131` /
`0.4771`）。
无「已推翻」标记的标签会让读者以为 MVP 本身就是这些数。第一版实现把这个标签
**原样搬进了自己的 docstring**（属「传播」）。

### F-8（NIT）— W5 失败信息缺 `actual=`

`openspec/specs/governance/spec.md` req-gov-1 obligation 5 要求失败信息内嵌
`actual={...}`；第一版 W5 的源码轴失败信息没有 `actual=`。

## What Changes

- **`tests/test_sphere.py::test_canonical_voronoi_angle_has_no_constant_return_path`
  （重写守卫，测试名不变）**
  三条**有锚点**、与表的名字和取值都无关的规则，作用域扩到**调用闭包**：
  - **R1（全文件，形状锚定）**：`sphere.py` 中没有容器字面量含 `(N_e, d_c)` 形状的
    2-元 int 常量组。这正是 spec 自己的键形状，故禁的是「表这一族」而不是「dict 这个
    容器」；`_GL8` / `_GL16` 是 2-元**浮点**组，不受影响。扫描是**全文件**的，故
    helper 内的表与模块级表同等命中。
  - **R2（函数自身体）**：`canonical_voronoi_angle` 恰有**一个** return，且其值是
    一次普通调用。spec 说答案必须来自二分，结构上即「一个 return，其值是二分自身的
    结果」；快路径需要第二个 return，委派给查表则需要 return 的值不再是那次调用。
  - **R3（调用闭包）**：`canonical_voronoi_angle` 的**传递调用闭包**内没有键为
    **编译期常量**的 dict。查表以常量为键，memo 缓存以运行期值为键，故后者不受影响。
    没有 R3，helper 可以自己持有表而主函数委派过去——R1 与 R2 全都不响。

- **`tests/test_sphere.py::test_no_hardcoded_table_values`（改写断言体，测试名不变）**
  照 Scenario 规定的形式实现：**裸子串 grep**（`literal not in src`），不再做边界
  精确匹配。docstring 写明为何边界变体被**否决**（它漏掉 `0.9076000000000001` 与
  `10.380` 两条真阳性），以及「grep 就是子串匹配，故 `0.38012` 按构造即为命中」这一
  后果。`_VORONOI_MVP_TABLE` 标识符 tripwire 保留。

- **`tests/test_sphere.py::test_canonical_voronoi_angle_not_arctan_shortcut`
  （改写「3b」轴，测试名与其余三轴不动）**
  标识符禁用在**函数体**内，另加**模块作用域**的 import / 赋值别名规则：
  - 函数体：被禁名（`atan` / `atan2` / `arctan` / `acos` / `asin` / `acosh` / `sqrt`）
    既不能被**调用**，也不能被**赋给**一个名字（`_inv = math.atan`）；`ast.Pow` 禁。
  - 模块作用域：`from math import <被禁名>` 与 `= math.<被禁名>` 的赋值禁。
  - 被禁名分两档的原因：`_betainc_regularized` 合法使用 `math.asin` / `math.sqrt`，
    故模块级规则只覆盖**反三角族**（本模块从未使用）；函数级规则覆盖全档。
  - 失败信息补 `actual=`（req-gov-1 obligation 5）。

- **`tests/test_sphere.py::test_spherical_l2_normalize_default_eps_is_1e_6`
  （仅改 docstring）**：把 `test_extract_c_signature` 更正为
  `test_extract_C_signature`。

- **`src/decompmoe/sphere.py`（仅 docstring，1 处；`git diff --stat src/`）**：把失效的
  「Default eps = 1e-6 matches ticket A3-1」改为指向真实来源
  （`decompmoe-skeleton` req-19），并说明 A3-1 给的是被取代的公式、且不含数值 ε。
  **无任何可执行行为变化。**

- **`openspec/changes/2026-10-19-fix-ne2-plateau-attribution/specs/decompmoe-skeleton/spec.md`
  （1 行措辞）**：把 req-6 Scenario 里的 *the MVP values* 改为
  *the deleted table's refuted values*。**为何改在别家的 change 里**：该 change 的
  req-6 delta 是 `## MODIFIED Requirements` 的**全量替换**（7 个 Scenario = 活 spec 的
  7 个），且**尚未归档**，故它是唯一同时满足「不留第二个待归档的 req-6 delta」与
  「不与活 spec 产生同步顺序依赖」的位置；该 change
  `2026-10-19-fix-ne2-plateau-attribution` 已 24/24 完成、自 2026-10-19
  22:16 起无改动（quiescent），其 design.md / tasks.md **未引用**该标签，无需连带
  修改。活 spec 的同句将在该 change 归档时随全量替换一并更正。详见 `design.md` §3。

- **新增 `evidence/mutation_check.py`**：可重跑的变异验证器，11 条用例（`grep -c '"id":' evidence/mutation_check.py` 复算，N1–N11），
  逐条证明重建后的守卫**有鉴别力**（变异 → 报红，且失败输出含**该守卫自己的**
  特征串，以证明是被目标守卫捕获而非旁路命中）；含还原与字节一致校验。

### nothing else

- 不动 `openspec/specs/**`（本 change 零 delta；见 `design.md` §3 的跨 change 措辞
  更正说明）。
- 不动 `src/decompmoe/**` 的可执行代码（`sphere.py` 只改 docstring 一处）。
- 不动 `tests/test_config.py`（req-21 字段集守卫未受评审质疑）。
- 不动 `tests/test_a3_contract_alignment.py:324` 的局部黑名单。
- 不动 `.audit/**`（未版本化）。
- 不动任何 `openspec/changes/archive/**` 制品（历史记录不可回改）。

## Capabilities

### New Capabilities

（无。）

### Modified Capabilities

（无。`.openspec.yaml` `skip_specs: true`——本 change 只改**守卫实现**与两处**事实性
表述**，**零 REQUIREMENT 行为变化**。req-6 的禁令、req-19 的 `eps` 默认值在 spec 里
本就规范要求；本次只是把守卫修到真能执行它们，并把失效的来源标注改对。）

## Impact

- **Affected code**：`src/decompmoe/sphere.py` **1 处 docstring**（`git diff --stat src/`）；**0 行可执行代码**
  变化，可执行行为全程不变（基线 `5bf6921`）。
- **Affected tests**：1 文件 `tests/test_sphere.py`，**4 个既有 test function** 的断言体 / docstring 改动，**新增 test function 0 个**（基线 `5bf6921`，故测试计数不变）。
- **Affected specs**：活 spec **0 行**改动（`openspec/specs/**` 零改动，`skip_specs: true`）；另有 1 个**待归档 change 的 delta** 改了 1 行措辞（非规范性；基线 `5bf6921`）。
- **Affected wayfinder tickets**：无。
- **Affected OpenSpec source 反链**：无变化（无 Requirement 增删改，anchor 与
  `**Source:**` 字段均不变；`SOURCE_EXEMPTIONS` 登记表不变）。
- **Affected APIs / dependencies**：无。
- **Risk**：
  - **R1 是全文件形状禁令**：将来 `sphere.py` 里若出现含 `(N_e, d_c)` 形状 2-元 int
    组的新容器，守卫会红一次——这是**本就该红**的形状（它就是表的键形状）。
  - **R2 的「恰一个 return」**：该函数将来若需要任何提前返回（哪怕是参数校验分支），
    守卫会红一次并要求作者裁决。这是**有意保留的可评审 canary**。
  - **R3 的「常量键 dict」禁于调用闭包**：闭包内的函数若将来引入 memo 缓存
    （运行期键），守卫**不响**；但若引入常量键 dict，则要求作者裁决。
  - **W1 改回裸 grep 后，`0.38012` 这类数会报红**：这是 Scenario 明文规定的检查形式
    的**直接后果**，不是误报。补救路径是重新推导该常数或修订 Scenario，不是把 grep
    放宽。docstring 已写明这一点。
  - **W5 的模块级禁 `from math import <反三角名>`**：本模块当前只用 `import math`，
    故今天为绿；若将来为 `_betainc_regularized` 改成 `from math import asin`（`asin`
    不在模块级禁集内）不受影响，但 `from math import acos` 会红一次并要求裁决。
  - **门禁面**：不新增 lint，不改 `run_gates.py`，不改 `CLAUDE.md`（req-gov-7）。
- **Source**：
  - `openspec/specs/decompmoe-skeleton/spec.md` req-6（body 的「NOT via a
    hard-coded table」+ Scenario *no hard-coded table values*）、req-19（`eps` 默认
    值的唯一规范来源）。
  - `openspec/specs/governance/spec.md` req-gov-1 obligation 5（失败信息内嵌
    `actual={...}`）。
  - 归档 change `2026-10-20-fix-guard-gaps-voronoi-table-config-fields-eps-default`
    （本 change 的直接前序；其守卫的第一版即被本 change 修订的对象）。
  - 归档 change `2026-10-19-fix-ne2-plateau-attribution`（req-6 delta 的持有者；
    其归档会同步本 change 改过措辞的那一行）。
  - `wayfinder/tickets/A3-1.md`（`grep -c '1e-6' wayfinder/tickets/A3-1.md` → 0：被取代的 `z/(‖z‖+ε)` 公式，且无数值
    ε——F-5 的核验依据）。
