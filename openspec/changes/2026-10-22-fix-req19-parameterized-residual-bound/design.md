# Design

## Context

See `proposal.md` — Why. 动机与事实基线在那里；本文件只讲**怎么改**与**为什么这样改**。

形状上的约束有三条：

1. `req-19` 的规范 claim 的**形状**已经是含参的
   `|pow(2).sum(-1) − 1.0| ≤ d_c·eps`。逐宽度比值表是**旁挂的观测**，不是 claim。
   （活 spec 里那条 `≤ γ_{d_c} := (d_c − 1)·u / (1 − (d_c − 1)·u)` 的**链**将在
   D9 中被删去：它的**推导**只数了最后一步求和，见 D9-1。）
2. 仓库已有两个可复用的形状：一个**共享测量 + 薄报告**的脚本对
   （`scripts/recompute_docstring_numbers.py` 与
   `tests/test_sphere_docstring_numeric_recompute.py` 同源、互为交叉核对），以及一个
   **effective-spec 文本**的读取法（`_effective_req6_text()`：在途 delta 优先，
   否则 live spec），使一个守护在归档前后都成立。
3. 门禁面：`scripts/run_gates.py:748` 用 `[sys.executable, str(lint)]` 跑
   `scripts/lint_*.py`；`:816` 用 `[sys.executable, "-m", "pytest", "-q"]` 跑测试。
   **pytest 已在门禁内**，`lint_*` 走的是另一条通道。

## Goals / Non-Goals

**Goals:**

- `req-19` 不再引用任何**逐宽度的实测比值**；改由**维度相关的界** `≤ d_c·eps` 承担，
  而这个 Requirement **不再引用任何实测值**（连单个测量数字都不引用）。
- spec 声称的每一条不等式**都有一道机器检查**在门禁内，且该检查**按值**对账
  （封闭形式用精确比较，界用新鲜重测），不是「宽度出现在扫描集里」这种宽泛覆盖。
- 守护**看得见** spec 的规范句本身（不是它的一份副本）：界的**形式**、界的
  **右端字面量**、以及 Requirement 的**全部数字内容**都在守护的射程内。
- spec **不依赖任何单机读数**：保留的界在三档 `ATEN_CPU_CAPABILITY` 下都成立
  （float64 各格在三档下**逐字节相同**，见 `evidence/measure_*.txt`）。
- 漂移的**根因**被移除，而不是被掩盖：spec 与代码之间不再有一份**手抄**的数字，
  **协议**也只剩一份（脚本持有），两处守护共用同一个测量实现。

**Non-Goals:**

- 不改 `src/decompmoe/sphere.py`——实现正确，问题全在 spec 对它的描述。
- 不改 `scripts/run_gates.py`、不新增 `scripts/lint_*.py`（`req-gov-7`）。
- 不回改归档 change 的任何文件（见 D5）。
- 不修 `wayfinder` 里同源的 `eps32` 措辞（见 Open Questions）。
- 不动同族未进门禁的其它重算脚本（`census_req_citations.py`、`pointer_scan.py`）——
  同一模式，属另一个 change。

## Decisions

### D1 —— 逐宽度实测比值表退役，改为维度相关的界；Requirement 不再引用任何实测值

**决定**：删除 `req-19` 中整条 `4·eps` 比值序列（float64 五格 + float32 两格）与
MVP 的绝对观测值 `4.4409e-16`；规范 claim 只保留 `|pow(2).sum(-1) − 1.0| ≤ d_c·eps`；
**不引用任何测量数字**——包括本 change 中间版本曾引入的「MVP 处 `4·eps` 有效」与
「`d_c = 4096` 处 `4·eps` 被超过」两条见证（见 D9-2、D9-3）。MVP 宽度以**封闭形式**
出场：`d_c = 16` 时界读作 `≤ 16·eps`。

**理由**：规范 claim 本来就是含参的。那张表是**样本最大值**——没有闭式、没有
解析保证、float32 还随 CPU 数值能力移动——它既不是 claim 又不可移植，却因为被写进
真相源而成了漂移面本身。退役它**不弱化**任何 claim：治理内容（界是维度相关的、
本 Requirement 不声称任何固定乘数）由**解析论证**承担。

**备选与否决**：

- *保留表并按协议 P 重测*——已证不可行：穷举 `(rows, draws)` 后**无任何单一配置**
  能同时给出 `d_c=16 → 4.4409e-16` 与 `d_c=512 → 8.881784e-16`（前者需 ≤2 次抽样，
  后者需 ≥10 次 × ≥1024 行），两者位于参数平面的对角两角（`req-19`，HEAD `b3a3f43`）。
- *保留表并改协议 P 去迁就*——同上，不存在那个协议。
- *用两条 `4·eps` 不等式见证取代表*——**本 change 试过，并否决**。这两条都是
  **阈值型**claim：一条的余量随抽样深度消失（D9-3），另一条随**归约顺序**翻转
  （D9-2）。否定式/阈值式 claim 对实现是**单调敏感**的：实现变好，claim 就假。
  肯定式 claim（`≤ d_c·eps`）则是**单调稳健**的：实现变好只会让它更松。
- *整段退役 4-ulp 常数、只留 `≤ d_c·eps`*——**本 change 最终采取的就是这一条**。
  它放弃的是「4-ulp 常数在 MVP 处确有其事」这个**结论**，而这个结论本就不成立：
  按正确的误差分解，`4·eps` 连**定理**都不是（见 D9-1）。

### D2 —— float32 的 ISA 依赖是「退役」的理由，不是「重测」的理由

**决定**：float32 的实测比值**一并退役**，改引该 dtype 的解析界 `d_c·eps32`
（`eps32 = 1.1920928955078125e-07`）。

**理由**：float32 两格随 CPU 数值能力移动（`default` 读 `1.000× / 1.875×`，
`avx2`/`avx512` 读 `1.125× / 2.000×`），而协议 P 的八字段里没有这一项。
`archive/2026-10-16-centroid-driver-soft-mass-ni-and-float32-invariant-frame`
design.md Decision 2 已经确立了本仓的原则：**不把差异搬到别的 frame 藏起来**。
把 float32 的观测改到 float64 去测是「搬」，正确做法是**不引用那个依赖机器的
数字**，改引该 dtype 自己的解析界。

**备选与否决**：

- *在协议 P 里补上 CPU 能力前置条件*——可行，但那样 spec 就要永久承担「本仓库的
  门禁只在 AVX2+ 机器上可跑」的兼容债，而换来的只是两个观测数字。
- *把 float32 改写成两条路径都成立的表述*（如「first reaches `1.00×` at
  `d_c = 4096`」）——「≤2.00×」只在**已测的两种**能力上成立，没有解析保证，是把
  不可证伪的断言写进真相源。

### D3 —— spec 只声明 bound；采样归守护，且**只有一份**

**决定**：删除 `req-19` 正文中的**协议 P 八字段段落**（seed / dtype 嵌套 / 宽度集与
顺序 / rows / draws / 聚合算式）；协议 P 改由 `scripts/verify_residual_ratio_protocol.py`
**单独持有**，`tests/test_sphere.py` 与新守护**共用同一个测量实现**。

**理由**：改后 `req-19` **不再引用任何实测值**，因此无协议可述。协议 P 之所以漂移，
正是因为它把「实现如何抽样」写进了真相源——实现与文本各改各的，谁也不对账。把
**bound** 留在 spec、把**采样**留在守护，是职责的正确切分：spec 说的是「什么成立」，
守护说的是「用什么口径量」。

**「只有一份」是本轮修复追加的**：此前协议 P 存在**两份无关联的副本**——脚本的
`PROTOCOL_*` 常量与 `tests/test_sphere.py` 里的字面量。把 `PROTOCOL_ROWS` 改成 4096
会让脚本的副本与测试里的副本**测量不同的东西**，而**两处守护都仍然是绿的**
（修复前的状态已不存在，**不可复算**；当前状态的等价性质由 `evidence/mutation_check_req19.py` 的
协议单源探针 P1 守住：改变协议会同时移动两个消费者）。

**备选与否决**：

- *保留协议 P 段落但只服务 MVP 单格*——MVP 单格的协议可以很短，但它仍然是一条
  写在真相源里的采样配方，仍然要靠人手同步；D4 的根因（手抄）没有被移除。
- *把协议写进 spec、让脚本与测试都从 spec 读*——协议一旦住进真相源，它就成了
  「需要人手同步」的东西，正是 D3 要消除的那一类。
- *让 `evidence/measure_residual_protocol.py` 也用共享协议*——**否决**：那个脚本是
  **冻结的记录**，它的职责是「重跑能得到与捕获输出逐字节相同的结果」；若它引用
  活协议，日后活协议一改，历史就被改写了。故它保留自己的一份，并把这个理由写进
  它的 docstring。

### D4 —— 脚本手抄的 `QUOTED` 字典删除；脚本成为**协议、测量、spec 读取**的唯一持有者

**决定**：`scripts/verify_residual_ratio_protocol.py` 删除 `QUOTED` 与
`QUOTED_TOL` 及基于它们的比对逻辑；保留 protocol-P 的 sweep 作为**共享测量
实现**，导出 `sweep()`、`spec_literals()`、`bound_violations()`、
`growth_term_violations()`；打印的表重新标注为 **observations（非 spec claim）**。

脚本持有**协议 P**（唯一一份）、**测量实现**（唯一一份）、以及**读取生效中 req-19
文本**的能力。它**不持有任何浮点常量**——`eps` / `eps32` / `u` 全部从 Requirement
自己的文本里**解析**出来（`tests/test_sphere_residual_ratio_protocol.py` 用 AST 断言
这一点：脚本里只允许出现 `0.0` 与 `1.0` 这两个结构性的字面量）。

**理由**：`QUOTED` 是 spec 与代码之间的一份**手抄**副本——本次全部漂移都源于它
与 spec 不同步，而且**没有任何机制**会发现不同步（脚本不在门禁内）。删除它，
漂移的那一类（spec 改了一个数、脚本还抄着旧的）就**不再可能发生**。

更根本的一层：**用副本做检查，等于在检查副本。** 若脚本拿自己抄的 `eps` 去卡残差，
那么改 spec 的 `eps` 不会让任何检查变红——检查的是脚本自己。因此 `eps` 必须从
**spec 文本**里读出来。

**备选与否决**：

- *保留 `QUOTED` 并让它进门禁*——那样脚本会**持续**要求 `QUOTED` 与 spec 同步，
  即把「人手同步」升格为门禁义务；一旦 spec 按 D1 退役了表，脚本就无事可做。
- *删掉脚本*——它仍是人读报告的入口（一次运行打印全表 + 判定），且仓库同族脚本
  （`recompute_docstring_numbers.py` 等）都是这个定位。

### D5 —— 归档 change 制品不回改

**决定**：`archive/2026-10-18-reconcile-req19-protocol-figures-and-guard-widths/`
的 `design.md` / `tasks.md` 里那句不实的验证断言（「脚本输出 `0.500×`、全部复现」；
Verify 判据「退出 0」）**原样保留**；该事实由本 change 的 `design.md` 记入。

**理由**：`scripts/lint_no_line_pointers.py:58-61` 已把这条原则写成代码——
「an archived change is the historical record of what a past change did, and
retro-editing it would falsify that record」。改写归档会让历史记录说谎，而说谎的
不是那段历史，是**今天**的 spec。

**备选与否决**：*在归档 change 里加一条更正注*——那是把「更正」与「历史」混在同一
份制品里；本仓的存目纪律是「更正放在邻接处」。

### D6 —— 「可复算性」Scenario 增补两条 MUST，**且不改名**

**决定**：`req-19` 的「A quoted residual ratio is reconstructible from this Scenario
alone」Scenario **保留原名**（见下），WHEN 拓宽到「measured value」，并增补两条：

- 协议 MUST 钉全**测量算术所依赖的每一个机器相关参数**（dtype，以及决定求和顺序
  时的 CPU 数值能力）；漏掉一项的协议不是协议，它管着的数字在别的机器上不可复算。
- 被引用的**值** MUST 由机器检查与**新鲜重测**对账；只证明「宽度出现在扫描集里」
  **不构成**对账——宽度可以被扫到，而为它引用的数字是错的。

**为什么保留原名**：`openspec validate --type change --strict` 按**场景名**把
MODIFIED 块与 live spec 对齐；改名会被读成「漏了场景 X」+「新增场景 Y」，归档直接
拒绝该 delta（实测报错：`omits scenario(s) the current spec still has`）。语义拓宽
由 WHEN 子句承担，不靠标题。

**备选与否决**：*另起一个 ADDED Requirement 承载这两条*——会分裂同一个 MUST 的
归属，且 ADDED 块需要自己的 500 字符描述与场景（`openspec validate` 的规则），收益不抵噪音。

### D7 —— 强制点放在 pytest，不改门禁脚本，不改名 `lint_*`

**决定**：新守护放在 `tests/`（门禁已含 pytest，`run_gates.py:816`）；脚本保持
`scripts/verify_residual_ratio_protocol.py` 这个名字，定位为**人读报告**，与新守护
**共用同一测量实现**（新守护用 `importlib` 按路径载入它，先例：
`tests/test_lint_ticket_annotation_form.py:28`）。

**理由**：仓库的同族形状就是「脚本测量 + pytest 守护 + 两者交叉核对」。把它改名
`lint_*` 会让脚本进入门禁、但门禁只吃退出码——而脚本现在的职责是**报告**，把它
变成门禁就是给门禁加一个没有断言语义的检查。

**备选与否决**：*只做 pytest 守护，脚本保持原样*——`QUOTED` 仍在脚本里，继续与
spec 漂移，D4 的根因没被移除。

### D8 —— `u` 补定义、`eps` 标签更正（子项 T4）

**决定**：`req-19` 的界里 `u` 从未定义，而 `eps = 2.220446049250313e-16` 被标为
「the float64 unit roundoff」——该值是 `2^-52`，即**机器 epsilon**（`1.0` 处的
ulp）；unit roundoff 是 `2^-53 = 1.1102230246251565e-16`。改为：`eps` 标为 machine
epsilon（**值不变**），并显式给出 `u = 1.1102230246251565e-16`（`2^-53`）。

**理由**：`γ_{d_c} = (d_c − 1)·u / (1 − (d_c − 1)·u)` 是 Higham 的标准形式，`u` 是
unit roundoff；把 `eps`（`2u`）当成 unit roundoff 会让公式**偏松一倍**且读者无从
判断。`≤ d_c·eps` 在两种读法下都成立，所以这是**标签 + 一个封闭形式**的更正，
不改变任何 claim 的真假。`wayfinder` 的 `eps32 = 1.1920928955078125e-07` 用的是
同一个约定（`2^-23` = float32 machine epsilon），只有**措辞**同源有误（见 Open
Questions）。

**备选与否决**：*保持现状*——`u` 未定义 + `eps` 标签错误会留在真相源里，而
`lint_no_frame_value_collision.py` 正是盯这一类（frame 与 value 的错配）。留着它
等于留一个已知的、仓库自己已经建了门禁来盯的缺陷。

### D9 —— 审计轮修复：八条发现与它们的处置

一轮对抗性审计对本 change 交付物（`req-19` delta、共享脚本、两处守护）提出七条
发现。**全部经独立复现后处置**，处置如下。每条都记下「发现了什么」与「为什么这样
改」，因为**审计结论本身也是会漂移的制品**——不写下依据，下一轮就会重新讨论。

**D9-1（发现：界的推导不成立，且首环不成立）** 活 spec 的链
`|S−1| ≤ γ_{d_c} := (d_c−1)·u/(1−(d_c−1)·u) ≤ d_c·eps` 的**推导**是「一个长度
`d_c` 的平方和携带相对误差 `γ_{d_c−1}`」——它**只数了最后一步求和**。被计算的量
实际经过五处舍入：范数自身的求和、开方、除法、平方、最后一次求和。把它们装起来
（Higham 形式）：`|S−1| ≲ 2γ_{d_c−1}+5u`（上界取松为 `3γ_{d_c−1}+5u`），**是活 spec
所写的 `γ_{d_c}` 的约三倍**，也**超过** `d_c·eps`（`eps = 2u` 时为 `(2n+3)u` 量级）。
所以该链**不是定理**。有意思的是它在最紧的那个宽度上**看起来**是对的：在 2560 万行
上，`d_c = 8` 处的观测极值**恰好达到** `γ_8`（相差一个 ulp）——那是那个**常数是紧的**，
不是那个**界是成立的**（复现 `openspec/changes/2026-10-22-fix-req19-parameterized-residual-bound/evidence/measure_claim_robustness.py` 的 PROBE C）。
→ **处置**：删去首环，规范 claim 只留 `≤ d_c·eps`（它是**肯定式**要求，由新鲜重测
逐格检查）；`γ_{d_c−1}` 只以**增长项**的身份保留（「支配 `d_c` 项累加的相对误差项
严格递增于 `d_c`，故依赖它的保证必然是逐宽度的」），并**显式写明**
`d_c·eps` **不是** `γ_{d_c−1}` 的改写（它管的是累加项本身，管不了整条流水线）——
这句话正是防止首环被读回来的那一句。

**D9-2（发现：「`d_c = 4096` 处 `4·eps` 被超过」是归约顺序的产物）** 该见证依赖
`torch.linalg.norm` 的归约顺序。把范数换成数学等价且同样正确的
`sqrt((z*z).sum(-1))` 后，该宽度读作 `0.750×` 而非 `1.750×`，**见证为假**
（复现：`openspec/changes/2026-10-22-fix-req19-parameterized-residual-bound/evidence/measure_claim_robustness.py` 的 PROBE A）。
→ **处置**：删除。理由是结构性的：**否定式/阈值式 claim 对实现单调敏感**（实现
变好 → claim 变假），而**肯定式** claim（`≤ d_c·eps`）对实现单调稳健；两种归约
在全部八个宽度上给出一致结果，且余量 ≥ 3.2×。

**D9-3（发现：「MVP 处 `4·eps` 有效」的余量随抽样深度消失）** 该 claim 的余量随
样本量收缩：5120 行时为包络的 `0.625×`，512000 行时 `0.750×`，2560 万行时**恰好等于包络**——复现 `openspec/changes/2026-10-22-fix-req19-parameterized-residual-bound/evidence/measure_claim_robustness.py` 的 PROBE B。它引用了一个**没有行数**的图——**违反 Requirement 自己的「可复算性」
Scenario**（那条 Scenario 明写「引用比值而不给行数因此不可移植」）。
→ **处置**：删除，MVP 宽度以**封闭形式**出场：`d_c = 16` 时界读作 `≤ 16·eps`。
封闭形式没有余量要收缩。

**D9-4（发现：界的定义域是假的）** 活 spec 把 Scenario 限定在「任何
`‖z‖₂ ≥ ε` 的 `z`」，而 `z = [1e200, 1e200]` 使范数溢出为 `inf`，`z / inf` 是零
向量，其平方和为 `0`，`|S−1| = 1.0`——远超任何舍入界。
→ **处置**：定义域收窄为**有限范数**（`ε ≤ ‖z‖₂ < ∞`），溢出情形显式写在域外，并
由守护**双向**检查：文本里必须写着这条收窄，且**反例必须是真的**（否则这条收窄
是多余的，而定义域收窄过多反而是漏洞）。

**D9-5（发现：守护看不见规范句）** 交付的守护只查 Requirement 的宽度与封闭形式，
**从不看界本身**：把整条界换成 `|pow(2).sum(-1) − 1.0| <= 0`，八道测试**全部绿**。
另外，用正则匹配「逐宽度比值」只抓得住一种拼写（`1.12x`），另外五种
（`1.12 times` / `x1.12` / `1,12x` / `1.12 *` / `1.120x`）全部通过；而退役表被
**重新引入到另一个 Requirement** 时同样通过。
→ **处置**：① 守护**解析**规范句并断言其形式（右端必须是 `d_c·eps`，且**不得**含
`γ`）；② 数值检查使用**从 spec 文本解析出的** `eps`，而非脚本自带的副本；③
Requirement 的**全部数字内容改为白名单**（封闭形式 + 扫描宽度 + 结构整数），任何
其它数字——无论拼写——都报红；④ **能力级**扫描：req-19 之外的 Requirement 也不得
引用逐宽度比值。变异测试：14/14 变异体全部被捕获（复现：`openspec/changes/2026-10-22-fix-req19-parameterized-residual-bound/evidence/mutation_check_req19.py`）。

**D9-6（发现：协议 P 存在两份无关联的副本）** 脚本的 `PROTOCOL_*` 常量与
`tests/test_sphere.py` 的字面量互不关联。把 `PROTOCOL_ROWS` 改成别的值，会让脚本
的副本与测试里的副本**测量不同的东西**，而**两处守护都仍然是绿的**（修复前的状态
已不存在，**不可复算**；当前状态的等价性质由 `openspec/changes/2026-10-22-fix-req19-parameterized-residual-bound/evidence/mutation_check_req19.py` 的协议单源探针 P1 守住）。
→ **处置**：脚本成为**协议、测量、spec 读取**的唯一持有者；`tests/test_sphere.py`
消费共享的 `sweep()`，并由 AST 断言其体内**不含任何协议字面量**（数字常量只允许
`0` 与 `1`）。

**D9-7（发现：任务 4.2 的验收判据漏了环境变量）** 「重跑与三份 `.txt` 逐字节相同」
这一判据，在**不设** `ATEN_CPU_CAPABILITY` 时复现的是 `measure_avx512.txt`（宿主的
原生能力），不是 `measure_default.txt`；设置该变量后三份才各自对应。
→ **处置**：判据补上环境变量名。

**D9-8（发现：归档前存在一段无人监管的窗口）** 守护按「在途 delta 优先，否则主
spec」解析，因此在**归档前**主 spec 仍带旧文本（逐宽度比值表、协议 P 段落）时，
**没有任何门禁在管它**。这是**仓库既有约定**的直接后果（先例：同族
`2026-10-19-fix-ne2-plateau-attribution/tasks.md`；`_effective_req6_text()` 同理），
**不是本 change 引入的缺陷**，本轮**不处置**——处置它就意味着在 apply 阶段直接改
主 spec，与本仓的归档约定（`req-gov-10`）冲突。
→ **处置**：**显式记录为已接受的性质**，并把它写进归档后复核清单：归档后必须重跑
守护，确认主 spec 落地的是新文本（守护此时读到主 spec，若旧文本仍在，守护会红）。

## Risks / Trade-offs

- **[R1] 退役引用值后，spec 少了一层「实测有多糟」的直观** → Mitigation：
  `scripts/verify_residual_ratio_protocol.py` 一次运行仍打印全表（标注为
  observations），`evidence/measure_*.txt` 保留三档 CPU 能力下的捕获输出；读者要的
  数字在守护与脚本里都拿得到，而真相源不再承载它们。
- **[R2] `≤ d_c·eps` 这条界本身没有解析证明**（D9-1：正确的误差分解给出的是
  `≈ 2γ_{d_c−1}+5u`，比 `d_c·eps` 更宽） → Mitigation：它**不是**以定理的身份
  写的，而是**对实现的要求**：Requirement 说「实现 MUST 满足」，守护逐格**实测**
  它成立，余量 ≥ 3.2×（最紧的一格是 `d_c = 8` 的 float32，`0.312×`）。两种归约
  在全部八个宽度上给出一致结果。
- **[R3] 守护若被改宽或改抽样，界可能翻红** → Mitigation：这正是**期望**的行为——
  界的余量是余量，不是恒等式；而 `req-19` 不再引用任何读数，所以采样口径的变动
  **不会**让 spec 的任何一句话变假。
- **[R4] `req-19` 不再引用实测值后，「可复算性」Scenario 对它成为前瞻性规则，可能
  被读成空转条款** → Mitigation：Scenario 文本保留并**加强**（D6 两条 MUST），它
  约束的是**未来**的 Requirement——而未来任何一条测量引用都必须自带协议并被新鲜
  重测按值对账（D9-5 的白名单与形式检查是它的机器面）。
- **[R5] D8 改了 `u` 的定义** → Mitigation：`eps` 的**值不变**，`≤ d_c·eps` 在
  更正前后**都成立**；新守护按封闭形式精确对账 `u == 2**-53` 与 `u == eps/2`。
- **[R6] 归档前存在一段主 spec 无人监管的窗口**（D9-8） → Mitigation：**已接受的
  性质**，来自本仓既有的「apply 不改主 spec」约定（同族 change 同此）；归档后复核
  清单必须重跑守护，届时守护读主 spec——若旧文本仍在，守护会红。
- **[R7] 本仓还有同族未进门禁的重算脚本（`recompute_docstring_numbers.py`、
  `census_req_citations.py`、`pointer_scan.py`），同一模式仍在** → Mitigation：
  显式列为 Non-Goals，另立 change；本次不扩大爆炸半径。

## Migration Plan

无迁移。改动面是 **spec 文本 + 测试 + 一个脚本**，不改变任何运行时行为
（`src/decompmoe/sphere.py` 不动）。回滚 = revert 本 change 的提交。

归档流程按 `req-gov-10`：写账本 → 归档 → 比对 → 手术式补回 → 复测，**禁止重跑
archive** 修 anchor。本 change 不新增/删除 Requirement，anchor 覆盖数 MUST 保持 74
（`block_starts` 规则）。

## Open Questions

- `wayfinder` 的「Spherical Re-Projection And Zero-Vector Invariant」把
  `eps32 = 1.1920928955078125e-07`（`2^-23`，float32 machine epsilon）称为
  「the float32 unit roundoff」——与 D8 同源的措辞错误，**数值与约定**与本仓一致
  （`eps32` 就是 machine epsilon）。它属于 peer capability 的另一个 Requirement，
  本 change 的 scope 只含 `decompmoe-skeleton` req-19，故**不在本次处置**；
  建议另立一个 change 同时更正两处措辞。
