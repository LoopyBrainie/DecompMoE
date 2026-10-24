# Design

## Context

See `proposal.md` — Why。动机与事实基线在那里；本文件只讲**怎么改**与**为什么这样改**。

形状上的约束有四条：

1. **绑定判定只有一个来源。** `scripts/census_req_citations.py` 把全部绑定判定委托给
   `scripts/lint_req_gov_6_citation.py::binding_form` / `ambiguity_cause`，其 docstring
   记录了代价：早期普查脚本自带一份规则副本，两份规则在恰好一个站点上不一致，而「普查与
   自己的门禁不一致」比任一份单独存在都更糟。因此本 change 若扩展引用面，扩展的必须是
   **共享的那一面**。
2. **门禁的入口是 glob。** `scripts/run_gates.py` 按 `scripts/lint_*.py` 发现 lint
   （req-gov-7），新增一个 lint 不需要改任何枚举清单；但 req-gov-6 clause 5 的检查分派表
   是契约的一部分，新检查类必须在那张表里落位。
3. **扫描面是 `openspec/specs`、`src`、`tests` 三棵树**（`SCAN_ROOTS`），后缀 `.md`/`.py`。
   `openspec/changes/**` 不被 C1–C9 扫描（req-gov-6 clause 7：归档不可回改）。本 change 的
   delta 因此对引用门禁是**惰性的**：门禁读的是 live spec，不是 delta。
4. **spec 正文是缩进块。** `governance` req-gov-6 的正文整体缩进三个空格，表格与列表都在
   缩进块内；插入的段落若不带同样缩进，会把表格从列表里劈开，改变整个 Requirement 的渲染。

> 基线 = HEAD `7b0e752`（工作树干净，`uv run python scripts/run_gates.py` → GATE OK）。
> 本文件引用的全部计数与测量均以该基线为准。

### 基线计数（before）

`uv run python scripts/census_req_citations.py .` 在该基线上的输出：

```text
total Req N references : 67
bound                  : 67
UNBOUND                : 0
skipped (C4's domain)  : 0
clause 3a ambiguities  : 33  (C6, counted, NOT failed)
```

`uv run python scripts/lint_req_gov_6_citation.py` 的判定面：`judged 67`、
`bound 67`（`anchor 15`、`qualifier 20`、`fragment 32`）、`unbound 0`、`ambiguous 33`，
cause 分布 `A1=1, A3=8, A3b=1, A4=8, A5=15`。

其中 **`A3b=1` 就是 S-2 的站点**：窗口内的 `wayfinder` 被 `_qualifies` 拒绝，故它至今
只被**计数**、从未**失败**——这正是 C8 要补的洞。`unbound 0` 说明现有 C5 在它能看见的
形式上全部绑定成功；本 change 要补的不是 C5 的判据，而是**形式**（C7）与**限定词抵达**
（C8）这两个 C5 之前够不到的维度。

### 新 lint 的实际命中面（before）

`uv run python scripts/lint_req_citation_form.py` 在同一基线上报红的全部站点——恰好是本
change 的 delta 修掉的那四处，一处不多：

| 检查 | 站点 | 缺陷 |
| --- | --- | --- |
| C7 | `governance/spec.md:17` | `Requirement 11` 非许可形式（正文） |
| C7 | `governance/spec.md:36` | `Requirement 11` 非许可形式（Scenario） |
| C8 | `decompmoe-skeleton/spec.md:219` | `wayfinder` 限定词未抵达 `Req 21` |
| C9 | `decompmoe-skeleton/spec.md:525` | 被引源码字面量 `0.5 * 31.0` 已陈旧 |

C8 的第一版判据把 `decompmoe-skeleton/spec.md:115` 也报了红：那一行上**另一个**提及
（路径 `governance/spec.md` 里的 capability 词）被丢弃，而该引用自己的限定词
（`wayfinder` Req 11）**成功抵达**。判据因此收紧为「该引用的限定词（词形与路径形
皆然）一个都没抵达」，而不是「这一行上存在被丢弃的提及」。前者才是缺陷，后者只是噪音。

### 修正后的计数（after）

live spec 接受本 change 的六处修正之后（见 D8），同一组工具的输出：

```text
total Req N references : 71
bound                  : 69
UNBOUND                : 0
skipped (C4's domain)  : 2
clause 3a ambiguities  : 34  (C6, counted, NOT failed)
C7 non-permitted forms : 0   (C7, counted, NOT failed)
C8 qualifier drops     : 0   (C8, counted, NOT failed)
C9 stale source quote  : 0   (C9, counted, NOT failed)
```

`lint_req_gov_6_citation.py` 在同一棵树上报告 `judged 71`、`bound 69`（`anchor 15`、
`qualifier 23`、`fragment 31`）、`unbound 0`、`ambiguous 34`、`skipped 2`，cause 分布
`A1=3, A3=8, A4=8, A5=15`。普查与 C5/C6 lint **逐项相等**（两个工具共用同一套判定谓词）。

四个数字相对 before 移动，全部可归因：

| 数字 | before → after | 归因 |
| --- | --- | --- |
| `total` | 67 → 71 | 新增 4 处引用：`governance` req-gov-1 的两处 `Req 11`（原为 `Requirement 11`，`RE_REF_WORD` 不匹配，故原不计数）与 req-gov-6 clause 1 新写入的示例 `Req 9 / Req 21` |
| `bound` | 67 → 69 | req-gov-1 的两处 `Req 11` 由 capability 限定词绑定 |
| `skipped` | 0 → 2 | req-gov-6 clause 1 的示例 `Req 9 / Req 21`：`governance` 不拥有这两个 id，示例也无标题片段——是**引用形式的举例**，不是引用 |
| `ambiguous` | 33 → 34 | 旧站点（S-2 的 `Req 21`，cause `A3b=1`）因限定词抵达而**不再是**歧义（−1）；新增的两处示例落在 `A1`（+2）。`A3b` 因此归零 ✓ |

**`A3b` 从 1 归零**是这次修正的核心信号：那一处正是 S-2 的站点，它此前只被计数、从未失败；
现在限定词抵达了 `Req 21`，它按 `wayfinder` 解析，不再需要被报告为歧义。

## Goals / Non-Goals

**Goals:**

- 把「看起来合规、实际指错」的两类引用（S-2 的限定词失效、S-4 的非许可形式）变成**机器
  可判**的失败，而不是靠人读。
- 把 spec 引用的源码字面量变成**可复算**的绑定：spec 说代码长什么样，代码就必须长那样。
- 把 `CLAUDE.md` §6 的 repo-wide kernel 禁令落到**与 req-15 的 grep 类别相容**的形式上。
- delta 机械生成：全文替换，逐条唯一命中断言，其余字节不变。
- 运行时行为零变更，`src/decompmoe/**` 一个字节都不动。

**Non-Goals:**

- 不重排 live spec 的 markdown 风格（delta 忠实复现现状，包括它已有的 MD022/MD032/MD029/
  MD060 提示；改风格会制造与本次修复无关的 diff）。
- 不评判被引用 Requirement 的**内容**是否正确——只管引用**形式**是否成立。
- 不改 C1–C6 的判定语义；既有 lint 的 verdicts 保持逐字节不变。
- 不调任何数值容差，不重测 Voronoi 角度，不动 `tests/test_sphere.py` 的既有断言。
- 不归档 `2026-10-19-fix-ne2-plateau-attribution`（按用户裁决留待人工评审）。

## Decisions

### D1 —— 引用面扩展落在共享正则面，不落在新 lint 的私有解析里

**决定：** `RE_REF_PROSE` 加在 `scripts/lint_no_line_pointers.py`（C4 与 C5 共用的正则面），
由新 lint import；不写第二份解析器。

**理由：** 约束 1 已经给出代价。`census_req_citations.py` 用同一套 `binding_form` /
`ambiguity_cause` 统计基线；一份私有正则会让普查数出来的「引用总数」与门禁判的「引用总数」
分叉，而基线正是 change 要拿来做验收的数字。

**考虑过的替代：** 新 lint 自带 `Requirement\s+(\d+)` 正则。否决——正是「两份规则不一致」的
成因，且不一致点会落在最不容易被发现的地方（某个 spec 的某一行）。

### D2 —— 三个新检查独立成一个 lint 脚本

**决定：** 新文件 `scripts/lint_req_citation_form.py`，承载 C7（引用形式合法性）、C8（限定词
抵达）、C9（源码字面量新鲜度）；既有 `lint_no_line_pointers.py` / `lint_req_gov_6_citation.py`
的判定逻辑一行不改。req-gov-6 clause 5 的分派表相应加三行。

**理由：** 门禁 diff 因此只有「新脚本的输出」这一项，既有 verdicts 逐字节不变——审阅者可以把
「本次 change 引入了哪些新失败」与「新失败之外有没有旧失败变红」分开看。新脚本 import 既有
谓词，不复制判定逻辑（约束 1）。

**考虑过的替代：** 把三个检查塞进 `lint_req_gov_6_citation.py`。否决——那个脚本的职责是
「clause 1a 的绑定」，而 C7 判的是 clause 1 的**形式**、C9 判的是 spec 与 `src/` 的**文本
一致性**，三者混在一个脚本里会让 summary 的分母含义变得不可解释；而且改动既有脚本会让
census 的 `judged` 计数移动，基线 diff 与行为 diff 混在一起。

### D3 —— C8 直接计算「限定词未抵达」，不复用 `classify_ambiguous` 的 A3b

**决定：** C8 的判据是三个条件的合取：引用 id 在两个以上 capability 中存在（沿用 clause 3a
的歧义定义）、引用位置窗口内存在 capability 词、而 `nearest_capability` 因 `_qualifies`
拒绝跨度而返回 `None`。窗口常量与扫描本身复用 `lint_no_line_pointers` 的既有函数。

**理由：** `classify_ambiguous` 在「enclosing capability 不拥有该 id」时**提前**返回 `A1`，
因此 A3b 这个 cause 并非在每个「限定词被丢弃」的站点上都可达；直接以 A3b 提级为失败，会在
一部分站点上静默漏报。直接计算用的是同一批底层谓词，只是把「cause 分类」换成「条件判定」。

**考虑过的替代：** 在 C6 里把 A3b 提级为失败。否决——那会改变一个既有检查类的语义，并牵动
census 的 cause 分类法；本 change 要加的是新检查类，不是改旧的。

### D4 —— C9 的规则收窄到 `Final`-注解赋值字面量

**决定：** C9 只判一种形态：`` `<module>.py::<SYMBOL>` `` 之后紧跟的反引号字面量，若它匹配
`NAME: Final[...] = ...` 的赋值形状，则必须逐字出现在 `src/decompmoe/<module>.py` 中，且左值
名等于 `<SYMBOL>`。

**理由：** 语料里这种「引用源码并贴出源码」的形态只有一处（`decompmoe-skeleton` req-20）。
一条「任何 `*.py::SYM` 后跟反引号 token 都算源码引用」的通用规则会撞上测试名引用
（`tests/test_sphere.py::test_...` 后面常跟反引号包裹的测试名）与散文引用，误报面会大到
无法逐条修。

**考虑过的替代：** 通用规则 + 豁免清单。否决——仓库禁止豁免登记表（req-gov-11 的「登记表不得
静默增生」），而 C9 的形态收窄本身就是免登记表的办法。

### D5 —— 先测量，后写文本；delta 里的每个数字由证据脚本复算

**决定：** `evidence/measure_residual_provenance.py` 在 mpmath `dps=120` 下打印 A5 需要的每个
数字；delta 文本里的数字必须等于该脚本的输出，不允许手抄。

**理由：** 被审计的那句话错在**两个不同层次**上：四舍五入偏移乘 G′ 只能复现到 `1.27e-6`
（N_e=16）与 `1.67e-6`（N_e=64）相对；即使换成全精度偏移，线性化也只能复现到 `1.32e-14` 与
`3.80e-14` 相对（差的是被丢掉的高阶项）。而「直接求值」本身复现被引残差到 `2.5e-28` /
`8.3e-27` 相对——**归因方向是对的，错的只是 "exactly" 这个词**。不测量就改这句话，等于用
一次新的手抄替换一次旧的手抄，正是本 change 要消灭的缺陷族。

### D6 —— kernel invariant 扩到 **import 行**，而不是全 token

**决定：** req-15 的该条 invariant 改为「`src/decompmoe/` 下没有任何 `import`/`from` 语句
提到 `torch.utils.cpp_extension` 或 `triton`」，并点名新守卫。

**理由：** `CLAUDE.md` §6 的禁令是 repo-wide 的，而 req-15 的既有形态只覆盖 `experts.py`。
但 token 级全包 grep 会**永久报红**：`src/decompmoe/extraction.py` 的模块 docstring 正是
以散文方式声明「本模块无 `torch.utils.cpp_extension` / `triton` 导入」——docstring 里**提到**
token 不是违规。行级的 import 扫描保持 req-15 声明的「literal-token grep」类别（不引入数据流
或语义分析），同时覆盖每一个模块。

**考虑过的替代：** 改写 `extraction.py` 的 docstring 让朴素 grep 通过。否决——那份 docstring
正是让朴素规则失效的事实本身；把它改掉等于把证据擦掉。另一条路是另立一条语义层 Requirement
承载 repo-wide 禁令。否决——那会让 repo-wide 禁令在 grep 类别之外无任何机器守卫，而 req-15
的 grep 类别本来就允许这种形状。

### D7 —— delta 机械生成，且归档走 sync 默认路径

**决定：** `evidence/build_delta.py` 从 live spec 切出 Requirement 块并施加逐条唯一命中的
替换；切块是**行锚定**的（`### Requirement: ` 行首 / 独占一行的 anchor 元素），因为
req-gov-6 的正文里**引用**了字面量 `` `### Requirement:` ``，子串搜索会把块从中间截断、
悄悄丢掉后半段的 Scenarios。归档走 `openspec archive` 的 sync 默认路径，并按 req-gov-10 走
「写账本 → 归档 → 比对 → 手术式补回 → 复测」五步。

**理由：** 归档同步是本 change 唯一会改动 live spec 的步骤，而 anchor 吞并的历史前例（req-6
之后紧跟的 anchor）就在这个仓库里；其自带的 follow-up 明确写着「归档必须走 sync」。

（apply 阶段的增补见 D8：live spec 在 apply 阶段就接受同一份文本，故 D7 里「唯一会改动 live
spec 的步骤」这句话被 D8 修正，归档同步随之退化为幂等 no-op。）

### D8 —— live spec 在 apply 阶段就接受修正后的文本（delta 同步为幂等 no-op）

**决定：** 本 change 的六处修正**同时**写入两处：`openspec/specs/**` 的 live spec，与本
change 的三个 capability delta。两者**逐字节相同**（由同一个脚本、同一份编辑计划生成），因此
归档时的 sync 是幂等的 no-op，而不是第二次编辑。delta 的生成被**钉在基线 commit `7b0e752`**
（`git show`），故它在 live spec 被修正之后仍然逐字节可复现。

**理由（为什么不能只放 delta）：** 本仓的归档前置条件是**门禁为绿**
（`CLAUDE.md` §3：「`/opsx:archive` 前置条件：门禁由 `uv run python scripts/run_gates.py
--change <name>` 统一执行并判定 `exit 0`」）。而新 lint 读的正是 live spec。于是：

> 修正只在 delta 里 → live spec 仍带缺陷 → 新 lint 报红 → 门禁红 → **归档前置条件永远
> 无法满足** → 该 change 永远无法归档。

这是一个闭环死锁，而不是一个可以「先归档再看」的顺序问题。因此修正在 apply 阶段就必须落到
live spec 上。仓库自己已经这样做过一次：`2026-10-17-enforce-req-gov-6-cross-reference-citation`
新增了引用 lint（`scripts/lint_req_gov_6_citation.py`），并在**同一个 apply** 里直接修正了
live peer spec 的引用（其 tasks 3.1–3.3 的验收串 `grep -c ... openspec/specs/wayfinder/spec.md`
查的就是 live spec），同时把语义性的契约变更放进 delta；其 task 6.4「全量门禁通过」当场为绿。
本 change 与它在形状上完全同类（新增引用 lint + 修正引用），因此沿用同一条路。

**为什么 delta 仍要保留：** delta 是这个 change **声明自己做了什么**的正式制品，也是归档时
写进 `openspec/changes/archive/**` 的历史记录。两者内容相同、来源同一，不是两份真相。

**为什么不改门禁去迁就 pending delta（考虑过的替代一）：** 让 lint 解析「生效文本」
（live spec + 未归档 delta）。否决——那会引入「pending delta 对门禁不惰性」的新语义，与本仓
既有的「delta 在归档前对门禁惰性」（ne2 change 的同一约定）冲突，且 repo-wide 模式下门禁的
输入会随任意未归档 change 漂移。

**为什么不改门禁去豁免被改动的 Requirement（考虑过的替代二）：** 让 lint 跳过「有 pending
delta 改动」的 Requirement。否决——同一条惰性约定，且跳过比替换更弱（连 delta 自己写错的
文本也不检查）。

**为什么不给新 lint 单独开一条豁免路径（考虑过的替代三）：** 否决——仓库禁止豁免登记表
（req-gov-11：「登记表不得静默增生」），而且豁免会让「门禁为绿」不再意味着「spec 是对的」。

**副作用（必须记录）：** live spec 的正文在本 change 归档**之前**就已经是修正后的文本，
因此归档前的 live spec 与归档后的 live spec 逐字节相同；`openspec/changes/**` 在归档前
对门禁仍然惰性（门禁不读 delta）✓。

**三个 delta 的 SHA256**（`evidence/build_delta.py` 重复运行的产出，逐字节相同）：

| delta | SHA256 |
| --- | --- |
| `specs/decompmoe-skeleton/spec.md` | `f2be3848a87c4fa39b09f7aa0473c7ada80daa8943073c718a750f6e50766122` |
| `specs/wayfinder/spec.md` | `44e5027d1fc9b1f6c55c8620a9ad782ccb7ca51971d92b0f781c08ebb35d6c92` |
| `specs/governance/spec.md` | `dfa0c5a961db60efc0a1aefe03bb2d81026135f4f18368bb73a106cffeba06ab` |

### D9 —— 复核发现的规则缺口已修，并给「规则是否被钉住」配了机器证据

**决定：** 独立复核（本 change 的 apply 阶段之后）实测出：三个新检查里，**C7 只覆盖契约自己列举的
三种非许可形式中的一种**（`Requirement #11` 与 `Requirements 11` 对谁都不匹配 ✗）；**C7 的
code span 豁免过宽**（`code_span_mask` 还遮蔽双引号run与未闭合反引号，于是 Python docstring
里的散文引用整体隐形 ✗）；**C9 把测试名引用也当成源码引用**（与 D4 的收窄相反 ✗）；**C9 的
新鲜度是整文件子串包含**（陈旧引用若是当前行的**前缀**则仍然通过 ✗）；**C9 对不存在的模块
静默跳过**（改名即永久失明 ✗）；**C8 的消息可能说假话** ✗；**治理规范只给了 C9 的表格行、
没有条款**（承诺了一条读者找不到规则的检查 ✗）；**没有任何断言保证 delta 与 live spec 相同**
（live spec 可以是错的而全门禁仍然绿 ✗）。逐条修复见 `tasks.md` §A5。

**同时新增一个规则级变异脚本** `evidence/mutation_check_lint_rules.py`：它逐个改坏一条规则并
要求守卫套件转红。实测 13 个变异体（基线 commit `7b0e752`）：12 个被杀死 ✓，
1 个（C7 豁免的 `all` → `any`）在同一基线下**可证
等价**——`Requirement N` 的匹配里不含反引号，故代码 span 不可能从它内部开始或结束，两种写法
在观测上不可区分 ✓。等价变异体被显式登记为「不是缺口」✓，而不是凑一个夹具假装钉住它。

**为什么要有第二个变异脚本：** spec 文本变异（`mutation_check_citation_integrity.py`）证明的是
「守卫能抓住缺陷」✓；规则变异证明的是「守卫的每一条规则都被测试钉住」✓。后者是前者不能
替代的：一个规则若无人钉住，它既不能被安全地改，也不能被证明是对的 ✓。

### D10 —— 复核的修复只落在本 change 内；共享文件的既有缺陷不趁机修

**决定：** 复核回报的 findings 里，**属于本 change 的**（B1、M1–M8、m1–m6、m8、NIT）全部修复 ✓；
**不属于本 change 的**（既有的、与本 change 无关的缺陷）**不修** ✓。具体地：

- `scripts/pointer_scan.py` **一字未改** ✓。M1 的修复最初落在共享 mask 上（加两个选项），
  但那会连带把该文件里 **7 处既有的风格问题**（`%` 格式化、引号注解；基线 commit `7b0e752`）拖进本 change ✗。
  改为在 `scripts/lint_req_citation_form.py` 内实现 C7 专属的 `_closed_code_span_mask` ✓：
  共享 mask 保持原语义（C1 的 verdict 不动 ✓），本 change 自带一份**策略不同**的 mask ✓——
  两者不是同一规则的两个副本，而是**同一概念下的两种相反策略**（豁免要过度遮蔽，报告要宁多勿漏）✓，
  复核对 M1 给出的修复建议本身也是「为 C7 单独算 mask」✓。
- `scripts/lint_req_gov_6_citation.py` **一字未改** ✓（本 change 不需要改它 ✓）。
- 复核明确标为**既有**的 `census_req_citations.py::_resolvable_target` 重复实现（m7）**不修** ✓，
  只登记为后续项 ✓。

**留下的唯一非复核 finding 改动：** `scripts/lint_no_line_pointers.py` 与
`scripts/census_req_citations.py` 各一行 `# type: ignore[attr-defined]` ✓。这两个文件本 change
**确实要改**（共享正则面 D1 ✓；普查计数 2.3 ✓），而类型检查器对这两个文件里**既有的**
`TextIO.reconfigure` 调用报错；不抑制就无法在这两个文件上落笔 ✓。该抑制写法是本仓既有惯例
（`openspec/changes/**/evidence/*.py` 里的 `reconfigure` 均带此注释 ✓）。**行为零变更** ✓。

## Risks / Trade-offs

- **[C8 命中面与预估不符]** → 先跑新 lint 取真实站点清单写进本文件，再按清单修文本；文本
  修完后重跑普查核对。判据与 A3b 的口径差异由 D3 吸收。
- **[扩展引用面会移动普查基线]** → 在本文件记录 before/after 的 `judged`/`bound`/`ambiguous`
  计数与对应 commit（`lint_no_baseline_counts` 要求计数带基线）。**已发生**：`total 67→71`、
  `bound 67→69`、`skipped 0→2`、`ambiguous 33→34`，逐项归因见「修正后的计数（after）」。
- **[req-gov-1 / req-gov-6 是大块全文替换，易误伤]** → delta 由脚本生成，附两条断言：每个
  OLD 串在整份 live spec 中唯一命中；anchor 感知切块与「只按标题切块」的结果一致（后者额外
  剥掉尾部 anchor 行），二者不一致即中止——这正是「静默丢 Scenario」的守卫。
- **[新 lint 误报]** → C7/C8/C9 各自的 pre-change 原文夹具必须被拒（判别性），live 树必须
  零违规；两条同时成立才算这道门有效。
- **[`lint_no_frame_value_collision.py` / `lint_no_baseline_counts.py` 对新文案报红]** → 以全
  门禁为准；若报红则改写文案措辞，**不放宽 lint**。
- **[归档吞掉下一个 Requirement 的 anchor]** → 严格执行 req-gov-10 五步，账本比对必须报告
  零丢失；出现丢失时手术式补回，**禁止重跑 archive**。
- **[改动 live spec 的既有 markdown 风格]** → 不改。delta 忠实复现现状风格（包括它已有的
  MD022/MD032/MD029/MD060 提示），风格整改是独立工作。

## Migration Plan

无运行时迁移：`src/decompmoe/**` 不变，无公开 API、无数据格式、无依赖变化。

本 change 对 spec 的写入发生在 **apply 阶段**（D8）：live spec 接受六处修正，delta 携带同一
份文本。归档时的 sync 因此是幂等 no-op（live spec 已经是同一份文本）。若需回滚：回滚本
change 的提交（`git revert`）并按 req-gov-10 重写账本；delta 在归档前对门禁完全惰性。

## Open Questions

无。三个裁决（门禁强度、kernel 守卫范围、ne2 归档归属）已在计划阶段锁定。
