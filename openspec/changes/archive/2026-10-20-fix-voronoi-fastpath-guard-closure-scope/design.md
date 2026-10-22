# Design: fix-voronoi-fastpath-guard-closure-scope

## 1. 判定：仍然不改 spec 正文

前序 change（`2026-10-20-fix-guard-gaps-voronoi-table-config-fields-eps-default`，
已归档）判定「三条条款已规范要求目标性质，缺陷仅是缺少可执行守卫」→ 零 delta
（`skip_specs: true`）。本次评审**没有推翻那个判定**：

- req-6 的 body 写死了「MUST compute this value via bisection on the equation …,
  NOT via a hard-coded table」——禁令的**规范内容**完整，缺的从来是执行器。
- req-19 写死了「The default `eps` SHALL equal `1e-6`」——`eps` 默认值的规范内容
  完整，缺的只是守卫。
- 本次改的是**守卫的实现**与**两处事实性表述**（src 的 provenance 声明、spec 的
  数值标签），**零 REQUIREMENT 行为变化**。

唯一触及 spec 文本的动作是 §3 描述的**跨 change 措辞更正**（一个待归档 change 的
delta 里的一行名词短语），它不改变任何 Scenario 的**检查形式**、**判定条件**或
**量词**，只把一个失效的标签换成事实性描述。

### 为什么评审的 F-7 标签问题不在本 change 的 spec delta 里改

req-6 的标签句在活 spec 与**待归档**的 `2026-10-19-fix-ne2-plateau-attribution`
delta 里**同时存在**。若本 change 自带一个 req-6 delta，会出现**两个待归档的
req-6 delta**：

- `MODIFIED` 是**全量替换**。先归档的那个写活 spec，后归档的那个会用自己的全量
  正文**覆盖**先归档者的一切修订——即后归档者会**静默回退**先归档者的内容。
- 该 hazard 已被本仓显式登记：`2026-10-19-fix-ne2-plateau-attribution` 的 design.md
  明确要求 req-6 的 delta 以**对方归档后的有效文本**为基线。

因此本 change **不自带 req-6 delta**，而把措辞更正放进**唯一持有该 delta 的那个
change**（§3）。这样：待归档的 req-6 delta 仍然只有**一个**，无同步顺序依赖，无
回退 hazard。

## 2. 评审 8 条 finding 的逐条处置

| # | 评审结论 | 本次处置 | 依据 |
|---|---------|---------|------|
| F-1 | **BLOCKER**：helper 持有的正确值表存活 | 守卫重写为 R1+R2+R3，作用域扩到**调用闭包** | §3.1 |
| F-2 | **MAJOR**：四值 grep 偏离 Scenario 的字面形式 | 改回**裸子串 grep**；docstring 写明边界变体为何被否决 | §3.2 |
| F-3 | **MINOR**：G1「禁一切模块级 dict」无锚点 | 换成**键形状锚定**（`(N_e, d_c)`）+ 单 return + 常量键 dict | §3.1 |
| F-4 | **MINOR**：源码轴漏掉别名（AST 化后的退化） | 加**函数体赋值别名** + **模块级 import / 赋值别名**规则 | §3.3 |
| F-5 | **MINOR**：src 的一处 provenance 声明是假的 | 改为指向 req-19，并说明 A3-1 给的是被取代公式 | §3.4 |
| F-6 | **NIT**：docstring 引错测试名 | `test_extract_c_signature` → `test_extract_C_signature` | 核验：`grep -n "^def test_extract" tests/test_extraction.py` |
| F-7 | **NIT**：spec 把被推翻的数值标为「the MVP values」 | 改在持有该 delta 的 change 里（§3）；本 change 的 docstring **不再传播**该标签 | §3 |
| F-8 | **NIT**：W5 失败信息缺 `actual=` | 补 `actual={banned}` | req-gov-1 obligation 5 |

评审（`2026-10-20-fix-guard-gaps-voronoi-table-config-fields-eps-default`）同时给出 4 条 **REFUTED** 的假设（β 区间无缺口、`_T` 命名不构成可移植性论证、
数值证据不充分、两个 M6 变异无效），**不产生改动**。

## 3. 守卫设计

### 3.1 req-6 快路径禁令：R1 / R2 / R3

req-6 的禁令对象是「**实现**」这一整体，因此守卫的作用域必须覆盖计算路径的**全部**，
而不只是被测函数的自身体。三条规则各有自己的锚点：

**R1（全文件，键形状锚定）** — `sphere.py` 中没有容器字面量（dict / list / tuple /
set）持有 `(N_e, d_c)` 形状的 2-元 int 常量组。

- **锚点**：`(N_e, d_c)` 是 **spec 自己用的键**。禁这个形状 = 禁「表这一族」，而
  不是禁「dict 这个容器」。这直接回应评审的 F-3：G1 与 req-6 之间没有形状上的
  关联，是无锚点收紧。
- **不误伤**：`_GL8` / `_GL16` 是 2-元**浮点**组（`_is_int_pair` 要求元素是 int
  常量），不受影响；`for node, weight in rule:` 的解包目标是 `ast.Name` 元组，不是
  2-元 int 常量组，也不受影响。
- **作用域是全文件**：helper 内的表与模块级表同等命中——这正是 F-1 的缺口。

**R2（函数自身体，单一 return）** — `canonical_voronoi_angle` 恰有**一个**
`ast.Return`，且其值是**一次普通调用**（`ast.Call`，且 `func` 是 `ast.Name`）。

- **锚点**：spec 说答案 MUST 来自「在定义方程上做二分」，结构上就是「一个 return，
  其值是二分自身的返回值」。
- **覆盖**：快路径需要**第二个** return（R2 红）；委派给查表 helper 则需要 return 的
  值**不再是**那次调用（R2 红——无论该调用是 `Name` 还是 `Attribute`）。
- **残余**：若把表读包进一次普通调用（如 `return float(_T[key])`），R2 不响。但此时
  返回值不是角度，6dp 字面量钉值与 residual 立刻报红；而**返回正确角度**的表读取
  必然是 subscript 或 `.get`，两者都不是 `ast.Call` 形式的 `func`，R2 必红。

**R3（调用闭包，常量键 dict）** — `canonical_voronoi_angle` 的**传递调用闭包**内
没有**键为编译期常量**的 dict。

- **锚点**：**查表以常量为键**（`(16, 16) -> 1.1735…`），**memo 缓存以运行期值为键**。
  故本规则禁前者、不禁后者——这比「禁一切 dict」有锚点，且不误伤未来可能的缓存。
- **必要性**：没有 R3，helper 可以自己持有表而主函数委派过去，R1 与 R2 全都不响
  （这正是第一版 G1+G2 的缺口）。
- **闭包怎么算**：从 `canonical_voronoi_angle` 出发，沿**模块级**函数名递归跟随
  `ast.Call` 的 `ast.Name` callee。模块级函数集合来自 `ast.Module.body` 的
  `FunctionDef`。

**三条规则的分工**（对照评审 `2026-10-20-fix-guard-gaps-voronoi-table-config-fields-eps-default` 给的 6 条存活变异）：

| 变异 | R1 | R2 | R3 | 捕获者 |
|------|----|----|----|--------|
| N1 模块级 `(16,16)` 表 + 快路径 | ✓ | ✓ | — | R1+R2 |
| N2 helper 内 `(16,16)` 表 + 委派 | ✓ | ✓ | ✓ | R1+R2+R3 |
| N3 helper 内 int 键表 + 委派 | — | ✓ | ✓ | R2+R3 |
| N4/N5/N6 数值文本变体 | — | — | — | W1 裸 grep |
| N7 函数体内 `_inv = math.atan` | — | — | — | W5 赋值别名规则 |
| N8 `from math import atan as _atan` | — | — | — | W5 模块级 import 规则 |
| N9 模块级 `_inv = math.atan` | — | — | — | W5 模块级赋值规则 |

### 3.2 四值 grep：为什么是裸子串

Scenario 的措辞是 *is grepped for*。grep 是**子串**匹配，因此守卫必须是
`literal not in src`，而不是带边界的正则。评审给出的净效果是决定性的：

- 边界变体**漏** `0.9076000000000001`（历史错角 + 浮点噪声）与 `10.380`（历史错值
  作后缀）——两者的**文本**都藏着被推翻的数值，而它们正是这张表最可能的复发形态。
- 边界变体唯一的**收益**是不报 `0.38012`（另一个数，仅数字序列相同）。而 Scenario
  没有要求这种宽松，且该收益的代价是**放弃两条真阳性**。

故采用裸子串，并在 docstring 里把「`0.38012` 按构造即为命中」写成**明示后果**，
附补救路径（重新推导该常数，或修订 Scenario），而不是留作隐性陷阱。

### 3.3 arctan 守卫的别名族

第一版源码轴只检查 `ast.Call` 的 `func` 标识符，于是**赋值别名**（`_inv = math.atan`）
与 **import 别名**（`from math import atan as _atan`）都绕过——这相对旧版的朴素
子串扫描是一次**退化**（旧版能看见 `math.atan` 记号）。

处置：

- **函数体**（`canonical_voronoi_angle` 的可执行体）：被禁名不得被**调用**，也不得
  被**赋给**任何名字；`ast.Pow` 禁（`d_c ** 0.5` 这条拼法）。
- **模块作用域**：`from math import <被禁名>` 禁；`= math.<被禁名>` 的赋值禁。

**两档被禁名**的由来：`_betainc_regularized` 合法使用 `math.asin` / `math.sqrt`
（`src/decompmoe/sphere.py` 的 `hi = math.asin(math.sqrt(x))` 等），故**模块级**规则
只覆盖**反三角族**（本模块从未使用），**函数级**规则覆盖全档（含 `asin` / `sqrt`）。
这是「按实际使用分层」，不是随意取舍。

docstring 说明**散文**提及 `sqrt` 不再报红（AST 作用域，`ast.Expr` + 字符串常量
不是可执行代码），且 `d_c ** 0.5` 这一**同义拼法**被 `ast.Pow` 捕获。

### 3.4 src 的失效 provenance 声明

`src/decompmoe/sphere.py` 的 `spherical_l2_normalize` docstring 原写
「Default eps = 1e-6 matches ticket A3-1.」。核验：

- `wayfinder/tickets/A3-1.md`（`grep -c '1e-6' wayfinder/tickets/A3-1.md` → 0）给的是 `z/(‖z‖+ε)`——**被取代的旧公式**
  （现行公式是 `z/max(‖z‖, ε)`），且**全文无数值 ε**。
- 数值 `1e-6` 的唯一规范来源是 `decompmoe-skeleton` req-19；`wayfinder` spec 亦无
  该数值。

故该声明**公式与出处两处皆假**。改为指向 req-19，并点明 A3-1 的公式已被取代。
**docstring-only，零可执行行为变化。**

### 3.5 跨 change 的 spec 措辞更正（F-7）

**改哪一处**：req-6 Scenario 的这半句

```
- **WHEN** `src/decompmoe/sphere.py` is grepped for the MVP values `0.9076`, …
+ **WHEN** `src/decompmoe/sphere.py` is grepped for the deleted table's refuted values `0.9076`, …
```

**为什么在别家的 change 里改**（而不是本 change 自带 delta，也不是直接改活 spec）：

1. 该 delta 属 `2026-10-19-fix-ne2-plateau-attribution`，是 `## MODIFIED
   Requirements` 的**全量替换**（`req-6` 的 7 个 Scenario = 活 spec 的 7 个），且**尚未归档**。
   改在它是**唯一**同时满足以下两条的位置：
   - 不产生**第二个**待归档的 req-6 delta（否则后归档者会全量覆盖先归档者，见 §1）；
   - 不需要动活 spec（活 spec 的同句会在该 change 归档时随全量替换一并更正）。
2. 该 change **quiescent**：其 `tasks.md` 自 2026-10-19 22:16 起未改，24/24 任务已完成（`2026-10-19-fix-ne2-plateau-attribution`），
   处于「评审通过后归档」状态。
3. 其 `design.md` / `tasks.md` **未引用**该标签或该 Scenario 文本 → 措辞更正**不
   需要**连带修改它的其他制品。
4. 改动是**非规范性**的：Scenario 的检查形式（grep 四个字面量）、判定条件（零命中）
   与括注意图全部不变，只把一个失效的名词短语换成事实性描述。四个字面量本身
   **逐字不变**，故 W1 守卫与 Scenario 仍然逐字对应。

**可追溯性**：该更正由本 change 的 `design.md` / `tasks.md` 记录，并在此处点名 change
名称与文件行号；该 change 归档时，措辞随之进入活 spec。

## 4. 变异验证

`evidence/mutation_check.py` 逐条施加变异 → 跑**一个** pytest 节点 → 断言期望的
红/绿 → **断言失败输出含该守卫自己的特征串**（这一步是**隔离性**证明：证明是被
目标守卫捕获，而不是旁路的数值不匹配）→ 还原 → 校验**字节一致**。

用例与评审的对应见 §3.1 的表；`N1`–`N10` 是变异（期望红），`N11` 是无变异基线
（期望绿）。

## 5. 已知残余边界（如实登记，不声称完备）

1. **表的值与「正确角度」数值相同、且经由一次普通调用返回**：例如
   `return float(_T[key])`（`_T` 为 int 键表）。此时 R2 不响（return 的值是一次
   `float(...)` 调用），R3 若 `_T` 是**模块级**常量键 dict 则会响，但 `_T` 若来自
   **其它模块**的 import，则 R3 的「闭包内定义」不覆盖它。R1 覆盖不到（int 键）。
   → 该形态会返回**错误类型**（面积分数而非角度），被 6dp 字面量与 residual 立刻
   报红。真正返回**正确角度**的读取必是 subscript / `.get`，R2 必红。
2. **闭包只跟模块级函数名**：若查表 helper 是**方法**（挂在类上）或经由
   `getattr` / `__import__` 间接取得，闭包走不到。仓内不存在这种写法（已核验
   `sphere.py` 的调用图全为模块级函数名调用），但规则**不声称**对这些形态完备。
3. **R1 只认 `(N_e, d_c)` 这一种形状**：一张以 `(N_e, d_c)` 之外形状为键的表
   （如 `N_e` 单独为键）不触发 R1，但会触发 R2（第二个 return）与 R3（常量键
   dict），除非它由其它模块 import（见残余 1）。
4. **`asin` / `sqrt` 的模块级别名**（如 `_s = math.sqrt`）不在模块级禁集内（该模块
   合法使用 `math.asin` / `math.sqrt`）。但反三角族的**模块级**别名一律禁，且
   **函数体内**全档禁。
