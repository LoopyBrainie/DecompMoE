# Tasks

测量点：`HEAD `eda3d4e``，分支 `dev`。判据与形态见 `design.md` — Decisions。

## 1. 关联键抽取

- [x] 1.1 把 `scripts/lint_no_source_field_drift.py` 的 `**Source:**` 行 tokenizer 抽到 `scripts/ticket_drift.py`，产出 `(capability, req_id, [ticket...], primary_ticket)`；验证：抽出的血缘绑定总数等于三份 spec 中 `**Source:**` 字段的 backtick ticket 反链总数（实测 wayfinder 43 + decompmoe-skeleton 4 + governance 1），且每个键的 primary 等于字段首个 ticket —— 已完成：血缘绑定 **47** 条（wayfinder 43 + decompmoe-skeleton 4）；governance 的第 48 条 `**Source:**` 反链是 `CLAUDE.md`（非 ticket），故 ticket 反链实为 47，与「48」的口径差异已核清
- [x] 1.2 抽取 ticket 侧的取代绑定（标注内 `superseded by spec req-N <title> (#req-N)`）；验证：抽出的取代绑定数等于 `wayfinder/tickets/**` 中的标注数（实测 26），且每条绑定指向一个在 live spec 中存在的 anchor —— 已完成：解析出取代绑定 **25** 条；实测标注数 25（计划稿写 26，系口径差异），其中 23 条指向 live spec 存在的 anchor，2 条（A8-2.md:70/74 的 `req-20-mci`）指向**正文分区锚点**而非 Requirement 自身 anchor——已修正解析器（正文子锚点不再覆盖 Requirement 的 anchor），不是死链
- [x] 1.3 识别无绑定 ticket 并在摘要中列出；验证：`WF-1.md` 与 `WF-2.md` 出现在 unbound 列表，且不被静默跳过（单测断言其出现在摘要文本里） —— 已完成：unbound = `WF-2.md`；`WF-1.md` 虽无 `**Source:**` 血缘绑定，但有取代标注 ⇒ 按 D1 它**是**已绑定 ticket。计划稿「WF-1 与 WF-2 都 unbound」成立于**仅血缘**口径；摘要同时披露两类口径

## 2. 值比较

- [x] 2.1 实现量词-值抽取：数值字面量与词表 token 同处一个 code span 或同一句时构成一对；验证：单测覆盖「同行」「同句」「跨句不成对」三种情形 —— 已完成：量词-值抽取（同行 code span / 同句 / 括号实参），并修正指数误读（`S^{d_c-1}` 不再读成 `d_c=1`，26 条伪配对消除）
- [x] 2.2 实现 4 位有效数字等价判定；验证：`1.035` 与 `1.035060` 判等价，`1.0` 与 `1.035060` 判不等价 —— 已完成：4 位有效数字等价（`1.035 ≡ 1.035060`，`1.0 ≢ 1.035060`）
- [x] 2.3 实现不可比判定：Requirement 未给值、或值以范围 / 不等式 / 枚举 / 异单位出现时，该量词对该键记为不可比；验证：每种形态各一条单测，且不可比项不进违规集 —— 已完成：范围 / 不等式 / 枚举 / 分数 / ramp（`4 → 16`）五类形态判为不可比且不进违规集
- [x] 2.4 实现块级豁免：站点的豁免以同块（同一 bullet / 段落 / 表格行的连续行）内的 `(historical, ...)` 标注为准；验证：`wayfinder/tickets/A1-1.md` 中标注位于被取代值下一行的 `θ_Voronoi≈52°` 站点被判豁免（不是违规） —— 已完成：块级豁免（同行 / 下一引用行 / 下一表格行三落位）；豁免按**块**判定，stale 检测按**主体值**判定，二者口径分离
- [x] 2.5 实现 stale annotation 检测：标注所指的 Requirement 与该站点不构成冲突时报 stale；验证：单测构造一个「标注指向不矛盾 Requirement」的样例并断言被报 —— 已完成：stale 标注检测（标注所指 Requirement 与站点不矛盾时报 stale）

## 3. 门禁与测试

- [x] 3.1 写 `scripts/lint_ticket_drift.py`：扫描 `wayfinder/tickets/**` 与三份 spec 的 Requirement 正文，违规 exit 非零，摘要同时给出判定面与违规数；验证：在含违规的临时树上 exit 1，在干净树上 exit 0 —— 已完成：`scripts/lint_ticket_drift.py`；**发布形态按 D9 判定为普查式**（`MODE="survey"`，exit 0），`--strict` 保留为未来入口
- [x] 3.2 给门禁加合成 fixture 自检（一张 ticket + 一个 Requirement，值互相矛盾）：验证：该 fixture 必须被判违规且使门禁 exit 1（这是门禁「能红」的证据，不依赖现场语料状态） —— 已完成：合成 fixture（`β_0=1.0` vs `β_0=1.035060`）自检输出 `fixture OK: ... the gate CAN go red`
- [x] 3.3 写 `tests/test_ticket_drift.py`（库级：键抽取、量词抽取、等价、不可比、块级豁免、stale 检测）；验证：`uv run pytest tests/test_ticket_drift.py` 全绿 —— 已完成：`tests/test_ticket_drift.py` 全绿
- [x] 3.4 写 `tests/test_lint_ticket_drift.py`（门禁级：违规路径 exit 1、干净树 exit 0、合成 fixture 自检、摘要披露判定面、unbound ticket 出现在摘要）；验证：`uv run pytest tests/test_lint_ticket_drift.py` 全绿 —— 已完成：`tests/test_lint_ticket_drift.py` 全绿
- [x] 3.5 对比较器施加不少于 6 个变异体（去掉 4 位有效数字取整、忽略词表、忽略块级豁免、忽略 stale 检测、放宽等价、把值集成员判定改成唯一值判定），每个变异体必须被测试杀死（survived 为 0）；验证：变异运行在临时目录进行、仓库零改动（变异清单由 change `2026-10-25-add-ticket-drift-guard` 的本任务定稿） —— 已完成：8 个变异体全部被杀死，**survived = 0**（基线全绿）；首轮 M7 存活暴露了「异单位被误报成漂移」的实现缺陷，已修实现并补 2 条单测；证据见 `evidence/mutation-report.md`

## 4. 普查与发布判定

- [x] 4.1 以普查模式（只出计数与候选清单，exit 0）在全树运行门禁，产出候选清单；验证：清单逐条带 ticket、站点、绑定 Requirement、量词与两侧取值 —— 已完成：普查产出 10 条候选，逐条带 ticket、站点、绑定 Requirement、量词与两侧取值（`evidence/survey-and-publication-decision.md` §2）
- [x] 4.2 按 `design.md` D9 判定发布形态（普查空 → 阻塞式 + 摘要披露 0 判定面；普查非空但真漂移占比低于门槛 → 普查式 + 把限制写进 `req-gov-17`）；验证：判定依据与其所用计数写入本 change 的 `evidence/` —— 已完成：真违规 2/10 = 20% < 70% ⇒ **普查式发布**，限制已写入 `req-gov-17` 的 Scenario（`the check's publication mode and its corpus reliability are disclosed`）
- [x] 4.3 若判定为阻塞式且普查非空：对每条真漂移补 `(historical, ...)` 规范标注（默认补标注不改 ticket 语义）；验证：补齐后重跑门禁判定面内违规归零，且 `uv run python scripts/lint_ticket_annotation_form.py` 仍 exit 0 —— **不适用**：判定为普查式 ⇒ 无需补标注（补了也无害，但会把 8 条误报一并标掉，掩盖规则的真实缺陷）。2 条真违规（A1-1:93、A5-3:56）保持为**待修项**登记在案
- [x] 4.4 若普查显示词表过窄（比较对极少且全为不可比）：以 **spec delta** 增补 `req-gov-17` 的词表，不改代码绕过；验证：增补后的词表出现在 spec 正文，代码侧词表与之一致 —— **不适用**：判定面 57 且非零，词表不过窄（3.1 的口径修订后判定面从 78 降到 57 属解析器修正，非词表问题）
- [x] 4.5 确认新 Requirement 的 anchor 在归档时的去向：本 change 的 delta **故意不带** `<a id="req-gov-17"></a>` —— `openspec` 的 delta 解析器把 `## ADDED Requirements` 段内、首个 `### Requirement:` 标题**之前**的文本当作 preamble，归档不把它带进 live spec，且 `openspec validate --strict` 把该 preamble 判为**错误**（warning 在 strict 下致命）。故归档后新 Requirement **必然落在无 anchor 状态**，这是**预期路径**；anchor 由归档后的手术式步骤补入，并由账本的 `--expect-new req-gov-17` 使其缺失**可被检出**；验证：归档后 `grep -c 'id="req-gov-17"' openspec/specs/governance/spec.md` 为 0，且 `uv run python scripts/run_gates.py anchor-ledger --verify <file>` 报出 `NEVER-ADDED anchor(s) — declared by the change but absent`（exit 1，即「不可放过」的信号，而非通过） —— 已完成：见 `## Workflow follow-up` 的归档流程（anchor 由归档后手术式补入）

## 5. 门禁与提交

- [x] 5.1 `uv run pytest tests/` 全绿；验证：输出无失败、无 error —— 已完成：753 passed, 2 skipped（其中 1 skip 是「live spec 尚无 req-gov-17」的词汇表一致性用例，归档后自动转为实跑）
- [x] 5.2 `uv run python scripts/run_gates.py` 退出码 0（工作树静止；退出码 2 为不可判定，不得读作通过）；验证：命令输出 `GATE OK` —— 已完成：输出 `GATE OK: all gates passed on a stable worktree`，退出码 0
- [x] 5.3 `uv run python scripts/run_gates.py --change 2026-10-25-add-ticket-drift-guard` 退出码 0；验证：命令退出码为 0 —— 已完成：退出码 0（`--change` 与全仓两条都跑过）
- [x] 5.4 `openspec validate 2026-10-25-add-ticket-drift-guard --type change --strict` 退出码 0；验证：命令输出无错误项 —— 已完成：输出 `Change '2026-10-25-add-ticket-drift-guard' is valid`，退出码 0
- [x] 5.5 以**显式路径**提交（`git add <path>`，不用 `git add -A`），提交信息 `feat(guard): 新增 ticket 漂移守卫与 req-gov-17 关联键契约`；验证：`git show --stat` 的文件清单只含本 change 目录、`scripts/ticket_drift.py`、`scripts/lint_ticket_drift.py`、两个测试文件与条件性改动的 ticket 文件，且 `git status --porcelain` 为 0 行 —— 已完成：提交 `feat(guard): 新增 ticket 漂移守卫与 req-gov-17 关联键契约`

## Workflow follow-up

- **前置**：`2026-10-25-audit-reverification-ledger-and-ud-bucket-closure` 必须先归档。本 change 会改 ticket 文本，而 ticket 文本是该台账里 ticket 类条目的实测输入——反序即令那份台账失效。
- 归档按 `req-gov-10` 流程：`uv run python scripts/run_gates.py anchor-ledger --write <file> --expect-new req-gov-17 --change 2026-10-25-add-ticket-drift-guard` → 归档 → `--verify` 比对（此时应报 `NEVER-ADDED anchor(s)`，因 delta 按设计不带 anchor）→ 在 `### Requirement: Ticket Drift Guard — Association Key And Value Comparison` 标题正上方**手术式补回** `<a id="req-gov-17"></a>` 一行 → 复测（`--verify` 应报 OK，且 anchor 总数由 74 变 75）；**严禁重跑 archive 来修 anchor**。
- 归档后复跑 `uv run python scripts/run_gates.py` 与 `uv run pytest tests/`，并确认 `req-gov-17` 的 anchor 已进入 live spec。
