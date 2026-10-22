# Tasks

> 基线 = HEAD `b3a3f43`（2026-10-22，分支 `dev`）。delta 由
> `evidence/build_delta.py` 从 live spec 机械生成（改动点：Scenario-1 的 WHEN 与
> THEN 子句、Scenario-3 的条款集）；证据由 `evidence/measure_residual_protocol.py`
> 在三档 CPU 数值能力下产出。
>
> **第 5 组是审计轮修复**：一轮对抗性审计对本 change 的交付物提出八条发现，全部经
> 独立复现后处置，依据记在 `design.md` D9。

## 1. 真相源（req-19 delta）

> **协议**：按本仓既有做法，apply 阶段**不改** `openspec/specs/**`——delta 保持在待归档
> 状态，归档时由 `openspec archive` 的**默认 sync 路径**写进主 spec
> （先例：`2026-10-19-fix-ne2-plateau-attribution/tasks.md` 的归档警告；同族的
> `_effective_req6_text()` 同样按「待归档的 delta 存在时用 delta，否则用主 spec」
> 解析）。因此本组验收的是 **delta**，主 spec 的落地在归档后复核。
>
> **已接受的性质**（`design.md` D9-8）：在归档之前，主 spec 仍带旧文本，而**没有
> 任何门禁在管它**。这是上述约定的直接后果，不是本 change 引入的缺陷；归档后
> 复核时守护读到主 spec，旧文本若仍在，守护会红。

- [x] 1.1 确认 delta 是 req-19 的**整块 MODIFIED**（含全部三个 Scenario，且 Scenario
  名逐字未变——MODIFIED 块按场景名与主 spec 对齐，改名会被 `openspec validate`
  读成「漏一个 + 加一个」），且严格校验通过。Verify: `openspec validate
  2026-10-22-fix-req19-parameterized-residual-bound --type change --strict` 返回
  valid。
- [x] 1.2 确认被取代的字面量与协议 P 段落已从 delta 中消失。Verify:
  `grep -cE '4\.4409e-16|6\.6613e-16|1\.00×|1\.12×|1\.75×|3\.00×|2\.00×' openspec/changes/2026-10-22-fix-req19-parameterized-residual-bound/specs/decompmoe-skeleton/spec.md`
  返回 0，且 `grep -c 'measurement protocol P'` 对同一文件返回 0。
- [x] 1.3 确认 anchor 覆盖数未变（计数规则：紧邻 Requirement heading 的 anchor，即门禁
  `run_gates.py` 的 `block_starts` 规则；裸 `<a id=` 元素计数是另一个规则，勿混用）。
  Verify: `uv run python scripts/run_gates.py --change 2026-10-22-fix-req19-parameterized-residual-bound`
  的 anchor coverage 项返回 74。
- [x] 1.4 确认 `Idempotence` Scenario 在 delta 中与主 spec **逐字相同**（它不在本次
  改动范围内）。Verify: `diff <(sed -n '/^#### Scenario: Idempotence/,/^#### Scenario: A quoted/p' openspec/specs/decompmoe-skeleton/spec.md | tr -d '\r') <(sed -n '/^#### Scenario: Idempotence/,/^#### Scenario: A quoted/p' openspec/changes/2026-10-22-fix-req19-parameterized-residual-bound/specs/decompmoe-skeleton/spec.md | tr -d '\r')`
  无输出（退出码 0）。`tr -d '\r'` 是必需的：主 spec 在工作树上是 CRLF 行尾，而
  delta 是 LF，不归一化则每行都会报差异。

## 2. 共享测量与薄 CLI（`scripts/verify_residual_ratio_protocol.py`）

- [x] 2.1 删除 `QUOTED` 字典与 `QUOTED_TOL` 及基于它们的比对逻辑；把 protocol-P 的
  sweep 保留为可导入的 `sweep()`。Verify: `grep -c 'QUOTED'
  scripts/verify_residual_ratio_protocol.py` 返回 0。
- [x] 2.2 把脚本的判据从「引用值比对」换成**界**：导出 `bound_violations()`（逐格
  检查 `worst ≤ d_c·eps`）与 `growth_term_violations()`（检查 `γ_{d_c−1}` 严格递增
  于 `d_c`、且不超过 `d_c·eps`），并把打印的表重新标注为
  **observations（非 spec claim）**。Verify: `uv run python
  scripts/verify_residual_ratio_protocol.py` 退出 0 且末行以 `OK` 开头。
- [x] 2.3 重写脚本 docstring：删掉「deliberately carries no copy of the ratios —
  it reads the expectation from `QUOTED`」这句自相矛盾的话（`QUOTED` 本身就是抄本）
  与过期的「It is NOT a gate」定位，改为「本脚本是共享测量的 CLI 面，不携带任何
  手抄期望值；spec 不再引用实测值，故无可比对」。Verify: `grep -c 'QUOTED'
  scripts/verify_residual_ratio_protocol.py` 返回 0 且 `grep -c 'NOT a gate'
  scripts/verify_residual_ratio_protocol.py` 返回 0。
- [x] 2.4 确认保留的界在三档 CPU 数值能力下都成立（这是「不按一台机器做静态校验」
  这一约束的可执行形式）。Verify: `ATEN_CPU_CAPABILITY=default`、
  `ATEN_CPU_CAPABILITY=avx2`、`ATEN_CPU_CAPABILITY=avx512` 三次运行
  `uv run python scripts/verify_residual_ratio_protocol.py` 均退出 0。

## 3. 机器检查（`tests/`）

- [x] 3.1 扩展 `tests/test_sphere.py::test_spherical_l2_normalize_residual_dimension_dependent_bound`：
  逐格断言 `worst ≤ dim*eps`，并断言「存在行的 `out.pow(2).sum(-1)` 不等于 `1.0`」
  这条非恒等断言。Verify: `uv run pytest tests/test_sphere.py -k
  residual_dimension_dependent_bound -q` 通过。
- [x] 3.2 新建 `tests/test_sphere_residual_ratio_protocol.py`：用
  `importlib.util.spec_from_file_location` 按路径载入
  `scripts/verify_residual_ratio_protocol.py`（先例：
  `tests/test_lint_ticket_annotation_form.py`），并复用脚本的
  `effective_req19_text()`——在途 delta 优先、否则 live spec，使守护在归档前后都
  成立。Verify: `uv run pytest tests/test_sphere_residual_ratio_protocol.py -q` 通过。
- [x] 3.3 在新守护里断言**文本级**不变量：被取代的字面量已消失；req-19 确实载明
  MVP 宽度 `d_c = 16`；req-19 的扫描宽度集与测量的宽度集**逐项相同**。Verify:
  `uv run pytest tests/test_sphere_residual_ratio_protocol.py -q` 通过，且在 delta
  尚未归档（读的是 delta）时同样通过。
- [x] 3.4 在新守护里按**数值类型二分**对账封闭形式（浮点闭式用精确比较，不用容差
  带）：`eps` 字面量精确等于 `2.220446049250313e-16` 且等于 `2**-52`；`u` 精确等于
  `1.1102230246251565e-16` 且 `u == 2**-53` 与 `u == eps/2` 成立；`eps32` 精确等于
  `1.1920928955078125e-07` 且等于 `2**-23`。Verify: `uv run pytest
  tests/test_sphere_residual_ratio_protocol.py -q` 通过。
- [x] 3.5 在新守护里用共享测量**复算**保留的界与增长项（这是替代原「逐值对账表」
  的强制力），并断言脚本源码中不再存在手抄期望字典（防回归）。Verify: `uv run
  pytest tests/test_sphere_residual_ratio_protocol.py -q` 通过。

## 4. 门禁与归档前复核

- [x] 4.1 跑全量门禁（含 pytest 与全部 lint）。Verify: `uv run python
  scripts/run_gates.py --change 2026-10-22-fix-req19-parameterized-residual-bound`
  退出 0。
- [x] 4.2 归档前独立数值复核：重读**生效中**的 req-19 文本（待归档的 delta 优先，
  否则主 spec——见本组 §1 的协议说明），把 spec 声称的每条不等式**代入实算一遍**并与
  spec 文本逐条对账（grep 命中不是充分条件）。Verify: `uv run python
  openspec/changes/2026-10-22-fix-req19-parameterized-residual-bound/evidence/measure_residual_protocol.py`
  退出 0，且 `evidence/measure_default.txt`、`evidence/measure_avx2.txt`、
  `evidence/measure_avx512.txt` 三份输出中 float64 各行逐字节相同；**分别在
  `ATEN_CPU_CAPABILITY=default` / `avx2` / `avx512` 下**重跑该脚本，输出与对应的
  那一份 `.txt` **逐字节相同**（证据可复现）。
  > 判据必须带环境变量：不设时脚本按宿主的原生能力运行（在本机复现的是
  > `measure_avx512.txt`），设了才对应各自的捕获文件。

## 5. 审计轮修复（`design.md` D9）

- [x] 5.1 **删去 `≤ γ_{d_c}` 首环**：其推导只数了最后一步求和，而被计算的量经过五处
  舍入；首环**不是定理**——其常数在 `d_c = 8` 处恰好达到 `γ_8`（那是常数紧，不是
  界成立，复现 `openspec/changes/2026-10-22-fix-req19-parameterized-residual-bound/evidence/measure_claim_robustness.py` 的 PROBE C）。规范 claim
  收为 `≤ d_c·eps`，`γ_{d_c−1}` 只以**增长项**身份保留，且文本**显式写明**
  `d_c·eps` 不是它的改写。Verify: delta 块内不含 `γ_{d_c} :=`，守护的
  `test_the_normative_bound_has_the_required_form` 通过。
- [x] 5.2 **删去两条 `4·eps` 阈值型见证**：MVP 那条的余量随抽样深度消失（2560 万行时
  **恰好等于包络**，复现 `openspec/changes/2026-10-22-fix-req19-parameterized-residual-bound/evidence/measure_claim_robustness.py` 的 PROBE B）且违反 Requirement 自己的
  「可复算性」Scenario；4096 那条随**归约顺序**翻转（换成 `sqrt((z*z).sum(-1))`
  即为假，复现 `openspec/changes/2026-10-22-fix-req19-parameterized-residual-bound/evidence/measure_claim_robustness.py` 的 PROBE A）。MVP 宽度改为**封闭形式**出场
  （`d_c = 16` → `≤ 16·eps`）。Verify: delta 块内不含 `4·eps` 包络的任何声明；守护
  的数字白名单通过。
- [x] 5.3 **收窄定义域为有限范数**：`ε ≤ ‖z‖₂ < ∞`，并显式写出溢出情形在域外。
  Verify: 守护的 `test_the_domain_excludes_overflowing_inputs` 通过（既查文本里的
  收窄，也查反例为真）。
- [x] 5.4 **让守护看得见规范句**：解析规范句并断言其形式（右端必须是 `d_c·eps`、
  不得含 `γ`）；数值检查使用**从 spec 文本解析出的** `eps` 而非脚本副本；Requirement
  的**全部数字内容改为白名单**（封闭形式 + 扫描宽度 + 结构整数），任何其它数字——
  无论拼写——都报红；**能力级**扫描：req-19 之外的 Requirement 也不得引用逐宽度
  比值。Verify: 变异测试 14/14 全部被捕获（`openspec/changes/2026-10-22-fix-req19-parameterized-residual-bound/evidence/mutation_check_req19.py`）。
- [x] 5.5 **协议 P 只保留一份**：脚本成为协议、测量、spec 读取的唯一持有者；
  `tests/test_sphere.py` 消费共享的 `sweep()`，并由 AST 断言其体内不含任何协议
  字面量（数字常量只允许 `0` 与 `1`）。Verify: 守护的
  `test_the_residual_bound_test_consumes_the_shared_measurement` 通过；把
  `PROTOCOL_ROWS` 改成 4096 不再造成两份副本的分歧。
- [x] 5.6 **同步 change 自身的制品**：`evidence/build_delta.py` 改为六处片段替换
  （含 WHEN 子句），`evidence/measure_residual_protocol.py` 改为**冻结的记录**（保留
  `vs 4*eps` 列以留存 ISA 依赖的证据，但不再断言已退役的 claim），三份捕获输出重新
  生成；`proposal.md` / `design.md` / `tasks.md` 与新设计对齐。Verify:
  `uv run python
  openspec/changes/2026-10-22-fix-req19-parameterized-residual-bound/evidence/build_delta.py`
  重新生成的 delta 与工作树中的 delta 逐字节相同。
- [x] 5.7 **修 4.2 的判据**（审计发现 D9-7）：补上 `ATEN_CPU_CAPABILITY` 环境变量名，
  否则「重跑与三份 `.txt` 逐字节相同」在未设变量时复现的是 `measure_avx512.txt`。

## Workflow follow-up

- 按 `req-gov-10` 归档：写账本 → 归档 → 比对 → 手术式补回 → 复测。**禁止重跑
  archive** 去修 anchor。
- 归档后独立复核：重读 live spec 的 req-19，确认被取代的字面量确已消失、req-19 块内
  确无逐宽度实测比值、确无 `γ_{d_c}` 首环、定义域确已收窄，并重跑 `uv run pytest
  tests/test_sphere_residual_ratio_protocol.py -q`（此时守护读到**主 spec**）。
- 提交信息按本仓线性历史规约，`dev` 分支只允许普通 commit。
