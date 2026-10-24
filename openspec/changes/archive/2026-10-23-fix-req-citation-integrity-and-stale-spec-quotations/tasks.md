# Tasks

> 基线 = HEAD `7b0e752`（工作树干净，`uv run python scripts/run_gates.py` → GATE OK）。
> 全部测量与计数以该基线为准；复算命令写在每条任务的验证里。

## 1. 基线与证据

- [x] 1.1 记录基线：跑 `uv run python scripts/run_gates.py`（须 GATE OK）与
      `uv run python scripts/census_req_citations.py`，把 `judged` / `bound` / `ambiguous`
      / 各 cause 的计数写进 `design.md`，并注明 commit `7b0e752` —— 验证：两条命令都退出 0，
      且 `design.md` 里有对应的 before 计数
- [x] 1.2 写 `evidence/measure_residual_provenance.py`：在 mpmath `dps=120` 下复算两个
      `N_e` 的真根、全精度偏移、`G'(θ₀)`、直接残差、线性化复现相对差、四舍五入偏移复现
      相对差，以及 θ-bracket 准则隐含的残余上界 —— 验证：脚本打印的每个数字与
      `specs/governance/spec.md` delta 正文里的数字逐字一致（不允许手抄）

## 2. 引用面与新 lint

- [x] 2.1 在 `scripts/lint_no_line_pointers.py` 的共享正则面新增 `RE_REF_PROSE`（纯导出，
      C1–C4 判定不变）—— 验证：`uv run python scripts/lint_no_line_pointers.py` 仍退出 0，
      且 C1–C4 的判定数与 1.1 记录的 before 计数一致
- [x] 2.2 新写 `scripts/lint_req_citation_form.py`：C7 引用形式合法性（`Requirement N`
      这类非许可形式）、C8 限定词抵达它所限定的引用、C9 被引源码字面量与 `src/` 实际文本
      逐字一致；三类都必须**失败退出**，并 import 既有谓词而不复制判定 —— 验证：
      在基线 commit `7b0e752` 上退出 1 且报告的站点清单与 `design.md` 记录的一致（实测 4 处：C7×2 / C8×1 / C9×1）；
      在**接受修正后的 live 树**上退出 0。**判别性证明**由 4.1 的
      pre-change 夹具与 5.1 的变异脚本承担（验收串的修订理由见下方「apply 阶段执行记录」§A1）
- [x] 2.3 让 `scripts/census_req_citations.py` 增列新检查类的计数，使普查口径与门禁一致
      —— 验证：普查报告的 C7 / C8 / C9 计数与 2.2 的 lint 报告逐项相等

## 3. spec 文本修正（delta）

- [x] 3.1 用 `evidence/build_delta.py` 生成三个 capability 的 delta：每个 OLD 串必须在整份
      live spec 中唯一命中，anchor 感知切块与「只按标题切块」的结果必须一致 —— 验证：
      `uv run python openspec/changes/2026-10-23-fix-req-citation-integrity-and-stale-spec-quotations/evidence/build_delta.py`
      退出 0，且重复运行产出**逐字节相同**的 delta（SHA256 见 `design.md` D8 表）
- [x] 3.2 复核 delta 与 live spec 的差异：每个被改 Requirement 的 Scenarios 数量必须与
      live spec 相同（delta 不得丢 Scenario），且差异只出现在既定替换点 —— 验证：逐
      Requirement 的字符级 diff 只显示既定替换片段，Scenario 计数相等
- [x] 3.3 `openspec validate 2026-10-23-fix-req-citation-integrity-and-stale-spec-quotations --strict`
      —— 验证：退出 0

## 4. 守卫

- [x] 4.1 新写 `tests/test_lint_req_citation_form.py`：C7 / C8 / C9 各自的**判别性**夹具
      （pre-change 原文必须被拒）+ live 树零违规的端到端用例 + `### Requirement:` 标题
      不被误判的用例 —— 验证：`uv run pytest tests/test_lint_req_citation_form.py` 全绿，
      且把 live 树文本改回 pre-change 形态时该文件转红
- [x] 4.2 新写 `tests/test_spec_citation_integrity.py`：用 delta-aware 生效文本解析器
      （有 delta 用 delta，否则用 live spec）断言 req-10 的跨能力引用标题正确且限定词紧邻
      其引用、req-20 的源码字面量等于测试时重读的 `src/decompmoe/beta.py` 实际文本、
      req-11 的第四条假设已编号、req-gov-1 无 `Requirement N` 形式且无 "exactly" 表述、
      停止准则表述为 θ-bracket 宽度；并用 mpmath 现场复算 provenance 数字 ——
      验证：`uv run pytest tests/test_spec_citation_integrity.py` 全绿
- [x] 4.3 把 `tests/test_experts.py::test_no_custom_kernel` 改名并扩域为
      `test_no_custom_kernel_imports_repo_wide`：扫描 `src/decompmoe/**` 的 `import`/`from`
      行（docstring 里的散文提及不算违规）—— 验证：`uv run pytest tests/test_experts.py`
      全绿，且在 `src/decompmoe/` 下临时插入一行 `import triton` 时该守卫转红

## 5. 集成验证

- [x] 5.1 变异脚本 `evidence/mutation_check_citation_integrity.py`：逐个注入六个变异体
      （req-10 旧括号句、req-20 旧字面量、req-11 未编号的第四条、req-gov-1 旧 "exactly"
      句、旧停止准则句、旧引用形式），断言每个变异体把对应守卫打红，随后**字节级**还原
      —— 验证：脚本报告全部捕获，且还原后 delta 与提交态逐字节相同
      （配套的**规则级**变异脚本 `evidence/mutation_check_lint_rules.py` 见 §A5）
- [x] 5.2 全门禁：`uv run python scripts/run_gates.py` —— 验证：GATE OK（新 lint 由
      `scripts/lint_*.py` glob 自动发现，`run_gates.py` 无需改动）
- [x] 5.3 change 自身的门禁：`uv run python scripts/run_gates.py --change 2026-10-23-fix-req-citation-integrity-and-stale-spec-quotations`
      —— 验证：GATE OK

## apply 阶段执行记录（2026-10-24）

本节记录 apply 阶段与本文件规划之间的**每一处偏差及其成因**，供 archive 后的复核者对照。

### A1 §2.2 的验收串与 §5.2 构成死锁，验收串修订（不改门禁强度）

原 §2.2 写的是「lint 在归档前的 live 树上退出 1」，而 §5.2 要求全门禁 GATE OK。两者在
「修正只在 delta 里」的前提下**互斥**，且不是可以调顺序绕开的：

- 归档前置条件就是门禁为绿（`CLAUDE.md` §3：`run_gates.py --change <name>` 判定 `exit 0`）；
- 新 lint 读的是 live spec（`openspec/changes/**` 不被扫描，req-gov-6 clause 7）；
- 因此「修正只在 delta 里」→ live spec 仍带缺陷 → lint 报红 → 门禁红 → **归档前置条件永远
  无法满足** → 该 change 永远无法归档。

解法不是放宽门禁，而是让修正在 apply 阶段就落到 live spec 上：**live spec 与 delta 携带
同一份逐字节相同的文本**，由同一个脚本（`evidence/build_delta.py`，`--apply-live`）从同一份
编辑计划生成。delta 仍然**钉在基线 commit `7b0e752`**（`git show`），故它在 live spec 被修正
之后仍然逐字节可复现；归档时的 sync 退化为幂等 no-op。详见 `design.md` D8。

先例：`2026-10-17-enforce-req-gov-6-cross-reference-citation`（新增引用 lint + 修正 live peer
spec 的引用 + 语义契约走 delta + apply 阶段全门禁为绿）。

修订后的验收：lint 在**基线树**上退出 1（实测 4 处站点），在**接受修正后的 live 树**上退出 0；
「它能不能抓住缺陷」由 4.1 的 pre-change 夹具与 5.1 的变异脚本反复证明。**门禁强度未变**：
三个检查类在 live 树上任何一处违规仍然 exit 1。

### A2 C7 必须放过 code span 里的形式，否则契约条款会自己报红

req-gov-6 clause 1 的修正文案要**写出**它禁止的形式（`` `Requirement 11` ``、
`` `Requirement #11` ``、`` `the Requirement 11` ``）。C7 若不区分「引用」与「引用形式的
引文」，就会把契约条款本身判为违规——一个会谴责自己文本的规则只会被人关掉。

因此 C7 只判**散文中的**非许可形式，code span 里的实例视为对该形式的**引文**。判定复用
`pointer_scan.code_span_mask`（C1 的历史标记豁免已经在用它，语义相同：「反引号里的 token
是引文，不是对该行的断言」）。契约文本同步写明了这条规则（req-gov-6 clause 1 末句）。

被该规则放过的实例实测只有契约自身的三个示例；语料里真正的两处 C7 缺陷（req-gov-1 正文与
Scenario）都在**散文**中，仍然被抓住 ✓。

### A3 普查计数随修正移动，四项逐项可归因

`design.md`「修正后的计数（after）」给出 before → after 的逐项归因表。要点：cause 分布里
`A3b` 由 1 归零——那一处正是 S-2 的站点，它现在按 `wayfinder` 正确解析，不再需要被报告为
歧义。

### A4 最终门禁与测试计数（基线 commit `7b0e752`）

| 项 | before | after |
| --- | --- | --- |
| 门禁发现的 lint 数 | 9 | 10（`lint_req_citation_form.py` 由 glob 自动发现） |
| pytest | 657 passed, 1 skipped | 700 passed, 1 skipped |
| anchor 覆盖 | 74 | 74（本 change 不新增也不删除 Requirement） |

全门禁与 change 门禁均为 `GATE OK` ✓。变异脚本六个变异体全部被捕获，且每次注入后
live spec 与 delta 均**字节级**还原 ✓。

### A5 独立复核发现的规则缺口（全部已修）

复核逐条实测了三个新检查的实际行为，结论是：**架构成立（判定共享、扫描面一致、C1–C6 的
verdict 逐字节未变），但规则的覆盖与「规则是否被测试钉住」不足**。逐条处置：

| 编号 | 缺口 | 处置 |
| --- | --- | --- |
| B1 | C7 只覆盖 `Requirement 11`；契约自己列举的 `Requirement #11` 对谁都不匹配 | `RE_REF_PROSE` 扩为 `\bRequirements?\s*#?\s*(\d+)\b`（共享面）✓；契约列举的三种形式各有夹具 ✓ |
| M1 | C7 的 code span 豁免过宽：双引号run与未闭合反引号一并遮蔽，Python docstring 里的散文引用整体隐形 | C7 改用**本 change 自己的** `_closed_code_span_mask`（只遮蔽**闭合**的反引号run；未闭合 run 按 CommonMark 当作字面量；双引号run 不是 code span）✓；共享的 `scripts/pointer_scan.py` 语义**一字未动** ✓ |
| M2 | C9 把 `tests/...py::test_x` 后的引号常量当成源码引用（与 D4 的收窄相反） | C9 只处理 `src/` 下的模块 ✓，`tests/` 指针不在范围内 ✓ |
| M3 | C9 的新鲜度是整文件子串包含：陈旧引用若是当前行的**前缀**仍然通过 | 改为与源码的**赋值行**逐字比对（剥掉行尾注释、归一空白）✓ |
| M4 | C9 对不存在的模块静默跳过：改名即永久失明 | 报告为 C9 违规 ✓（契约 clause 4a 同步写明 ✓） |
| M5 | C8 的消息可能说假话（「解析到了这一行没点名的 capability」） | 消息改为只陈述实测到的事实 ✓；另发现 `capability_from_path` 早退分支**不可达**（`cap in dropped` 已覆盖）✓，删除 ✓ |
| M6 | 治理规范只给了 C9 的**表格行**，没有条款——承诺了一条读者找不到规则的检查 | 新增 clause 4a 写明 C9 的规则 ✓（同步进 delta ✓ 与 live spec ✓）；C7 的交叉引用由「clause 1」改为「clause 1a」✓ |
| M7 | 没有任何断言保证 delta 与 live spec 相同：live spec 可以是错的而全门禁仍然绿 | 新增 `test_delta_and_live_spec_carry_the_same_text` ✓（open 与 archive 两个位置都查 ✓） |
| M8 | 13 条规则里有 8 条没被测试钉住 | 补夹具 ✓，并新增**规则级变异脚本** `evidence/mutation_check_lint_rules.py`：13 个变异体杀 12 ✓，剩 1 个可证等价（`all` vs `any`）并显式登记 ✓ |

其余 minor 项（测试命名、扫描面非空断言、规范字面量/根/残差/G′ 被钉住、标题片段改为按
clause 1a 的**词对齐规则**判定而非按字面串、kernel 守卫改用裸 token 以覆盖
`from torch.utils import cpp_extension`、sys.path 清理声明、`tasks.md` 归档提示的过时表述）
一并修正 ✓。

### A6 范围判定：只修本 change 内的 findings

复核回报的 findings 里，属于本 change 的（B1、M1–M8、m1–m6、m8、NIT）全部修复 ✓；**不属于**
本 change 的**一律不修** ✓：

| 文件 | 处置 | 理由 |
| --- | --- | --- |
| `scripts/pointer_scan.py` | **一字未改**（回退到 HEAD ✓） | M1 的修复最初落在共享 mask 上（加两个选项），但那会连带把该文件里 7 处**既有**风格问题拖进本 change ✗。改为在本 change 自己的 lint 里实现 C7 专属 mask ✓，共享语义不动（C1 的 verdict 不变 ✓）。复核对 M1 的修复建议本身也是「为 C7 单独算 mask」✓ |
| `scripts/lint_req_gov_6_citation.py` | **一字未改**（回退到 HEAD ✓） | 本 change 不需要改它 ✓ |
| `census_req_citations.py::_resolvable_target`（m7，复核标为**既有**） | **不修** ✓，登记为后续项 ✓ | 重复实现早于本 change ✓ |

留下的唯一非复核 finding 改动：`scripts/lint_no_line_pointers.py` 与
`scripts/census_req_citations.py` 各一行 `# type: ignore[attr-defined]` ✓——这两个文件本
change **确实要改**（共享正则面 D1 ✓；普查计数 2.3 ✓），类型检查器对其中**既有的**
`TextIO.reconfigure` 调用报错，不抑制就无法落笔 ✓；该写法是本仓既有惯例 ✓，**行为零变更** ✓。

## Workflow follow-up

- 评审通过后归档本 change；`/opsx:archive` 前置门禁即 5.3 的命令。
- ⚠️ **归档必须走 sync**（`openspec archive` 的默认路径）。本 change 的配套守卫
  `tests/test_spec_citation_integrity.py` 把「生效文本」解析为：**待归档的 delta 存在时用
  delta，否则用主 spec**。按 D8，本 change 的 live spec 在 apply 阶段已接受**同一份逐字节
  相同的文本**，故 sync 实际是幂等 no-op；此处的 sync 要求仍然保留，因为它同时保证归档制品
  与 live spec 一致。
  （若归档时选 "Archive without syncing"，主 spec 仍是本 change 的修正后文本 ✓，但 delta
  已移入 archive/ 而未被同步——此时 `test_delta_and_live_spec_carry_the_same_text` 仍会
  比对 archive 里的 delta 与 live spec ✓ 并转红，正是该守卫该有的行为。）
- 归档时按 `req-gov-10` 走「写账本 → 归档 → 比对 → 手术式补回 → 复测」：**先 commit 使
  工作树落定**（`run_gates.py` 在工作树变动时返回 `GATE RESULT INVALID`，退出码 2），再写
  `evidence/anchor-ledger-before.json`，然后 `openspec archive`（sync 路径），比对账本；
  若有 anchor 丢失则**手术式补回，禁止重跑 archive**（req-6 之后紧跟下一个 Requirement 的
  `<a id>`，是已知高危边界），最后复测门禁并提交。
- 本 change 不新增也不删除 Requirement，anchor 总数不变（基线 = HEAD `7b0e752`），账本比对
  预期为零丢失。
- `2026-10-19-fix-ne2-plateau-attribution` 的归档**不属于本 change**（按用户裁决留待人工
  评审）。本 change 不触碰 req-6，二者可独立推进；ne2 的 delta 在归档前对门禁同样惰性。
