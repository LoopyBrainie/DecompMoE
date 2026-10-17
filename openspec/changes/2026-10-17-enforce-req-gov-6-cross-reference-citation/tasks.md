# Tasks

> **主键约定**：站点一律以**内容锚点**（该行必现的引文短语）定位，行号仅作 apply 时的辅助。
> 依据：`design.md` D5 —— 侦察期间实测 `wayfinder/spec.md` 的行 `826` 在同一会话内变为 `844`
> （另一 session 正在应用 `2026-10-16-centroid-driver-…`）。行号键入本文件即会过期。
> **引号纪律**：Verify 命令一律用单引号包裹**不含反引号**的子串；含反引号的内容锚点只用于人工定位，
> 不得直接嵌入命令，否则命令无法执行。
> **数字纪律**：本文件的每一处计数均由 `python scripts/census_req_citations.py .` 产出，不得手工录入。
> 三节求和必须闭合（基线 HEAD `9592b55`）：C5 门禁值 **30** = §4（二十三处）+ §5（五处）+ §3 中计入门禁的两处（wayfinder L205 / L844）。
> §3 的第三处（`decompmoe-skeleton` L220）**已带 `master wayfinder` 限定词、因而已合规**，它只错在指错目标，
> 修正它不降低 C5 计数——这正是「绑定合规」与「语义正确」两件事的分离。

## 0. 前置闸门

- [ ] 0.1 确认 `2026-10-16-centroid-driver-soft-mass-ni-and-float32-invariant-frame` 已归档，本 change 全程不触碰该目录。Verify: `ls openspec/changes/archive/ | grep -c centroid-driver` 返回 1。
- [ ] 0.2 记录基线 `git rev-parse --short HEAD` 与 `uv run python scripts/run_gates.py` 的 anchor 计数。Verify: 输出末行含 `GATE OK`，且含 `74 anchor(s)`。
- [ ] 0.3 确认无 merge commit、无跨分支写入。Verify: `git log -1 --pretty=%P` 只输出一个 parent。

## 1. 条款修订

- [ ] 1.1 按本 change 的 `specs/governance/spec.md` delta，把 `req-gov-6` 的 clause 1a、3a、5 与三个新 Scenario 合入 `openspec/specs/governance/spec.md`。Verify: `grep -c 'Title binding (what "plus the Requirement title" means operationally)' openspec/specs/governance/spec.md` 返回 1。
- [ ] 1.2 确认 clause 1、2、6、7 与五个既有 Scenario **逐字未变**。Verify: `git diff openspec/specs/governance/spec.md` 的改动 hunk 只落在 clause 1a、3a、5、`**Source:**` 与新增 Scenario 区域。
- [ ] 1.3 确认 anchor 数仍为 74（anchor 是**搬迁**不是新增）。Verify: `uv run python scripts/run_gates.py` 输出 `74 anchor(s) across 3 capabilit(ies)`。

## 2. 门禁落地

- [ ] 2.1 新增 `scripts/lint_req_gov_6_citation.py`，实现 C5（标题绑定）与 C6（歧义上报）。复用 `lint_no_line_pointers.py` 的 `RE_REF_HASH`(`:127`) / `RE_REF_PLAIN`(`:143`) / `RE_REF_WORD`(`:147`) / `capability_of_spec`(`:256`) / `resolve_capability`(`:476`) / `classify_ambiguous`(`:551`)，不得另起一套 id 解析。Verify: `grep -c 'from lint_no_line_pointers import\|import lint_no_line_pointers' scripts/lint_req_gov_6_citation.py` 返回 1。
- [ ] 2.2 lint 摘要**同时打印 judged 总数、C5 失败数、ambiguous 数与分类原因**，不得只打印被跳过的计数。Verify: `uv run python scripts/lint_req_gov_6_citation.py` 的输出含 `judged` 与 `ambiguous` 两个数字。
- [ ] 2.3 **跑基线**：`scripts/census_req_citations.py` 已随本 change 入库（它不是门禁——文件名不匹配 `scripts/lint_*.py`，`run_gates.py` 的 `LINT_GLOB` 不会捕获它），在迁移前的树上运行并记录 C5 失败数。Verify: `python scripts/census_req_citations.py .` 输出 `total Req N references : 66`、`bound : 36`、`UNBOUND : 30`。若不是 30，**停止并重新清点**——不得沿用本文档的数字，也不得改门禁阈值去迁就文档。
- [ ] 2.4 确认 `CLAUDE.md` 未被修改（lint 按 glob 自动发现）。Verify: `git diff --stat CLAUDE.md` 为空，且 `uv run python scripts/run_gates.py` 的发现行显示 `8 lint(s)`。

## 3. 三处指向错误的引用（最高优先）

> 这三处不是「缺标题」，是**指错了 Requirement**。「补上标题」不是充分指令。

- [ ] 3.1 `wayfinder` req-9（Standard SwiGLU FFN Expert）——内容锚点 `aligned with Req 10 guarantee (3)`：把 `Req 10` 改为 `Req 21`，并补上 `Req 21` 的标题 `No Shared Expert (Pure Geometric Routing)`。该保证 (3) `alignment with Mixtral's active-parameter accounting` 的唯一现行定义处在 req-21；req-10 是 Territory Seeding Deferred Contract。Verify: `grep -c 'aligned with Req 10 guarantee' openspec/specs/wayfinder/spec.md` 返回 0，且 `grep -c 'aligned with Req 21 guarantee' openspec/specs/wayfinder/spec.md` 返回 1。
- [ ] 3.2 `wayfinder` req-31（Forward Formula Numerical Verification）——内容锚点 `in Req 8 / Req 10 MUST hold bit-exactly`：把**该行的** `Req 10` 改为 `Req 21 No Shared Expert (Pure Geometric Routing)`。**不得顺带把 `Req 8` 改成 Req 21**——`wayfinder` req-8「Top-K Sparse Mask With Local Softmax Gating」确实定义了同一前向公式，绑错目标会制造新缺陷。但 `Req 8` 本身仍是未绑定引用，其绑定由 §4.6 单独完成（**两处都在同一行，必须分两步做**）。Verify: `grep -c 'in Req 8 / Req 10 MUST hold bit-exactly' openspec/specs/wayfinder/spec.md` 返回 0，且 `grep -c 'Req 8' openspec/specs/wayfinder/spec.md` ≥ 2（确认 `Req 8` 未被误删）。
- [ ] 3.3 `decompmoe-skeleton` req-10（Standard SwiGLU Expert With No Shared Branch）——内容锚点 `Req 9 / Req 10 verbatim.`：把 `Req 10` 改为 `Req 21`。**不得顺带把 `Req 9` 改成 Req 21**（wayfinder req-9 确为 SwiGLU）。该行的 `Req 9` 已由同行的 `master \`wayfinder\`` 限定词绑定（clause 1a 形式 c），**因此 §5 不再包含本行**。Verify: `grep -c 'Req 10 verbatim' openspec/specs/decompmoe-skeleton/spec.md` 返回 0，且 `grep -c 'Req 9 / Req 21 verbatim' openspec/specs/decompmoe-skeleton/spec.md` 返回 1（确认 `Req 9` 未被误删且绑定形式未被破坏）。
- [ ] 3.4 迁移后 `wayfinder` 与 `decompmoe-skeleton` 中**不应再有指向 req-10 的引用**。Verify: `grep -c 'Req 10' openspec/specs/wayfinder/spec.md` 返回 0，`grep -c 'Req 10' openspec/specs/decompmoe-skeleton/spec.md` 返回 0。

## 4. `wayfinder` 其余 23 处补绑定

> 引用**目标正确**，仅缺 clause 1a 要求的三种绑定之一。逐 Requirement 执行，禁止跨 Requirement 批量 `sed`。
> 本节 13 个 Requirement 合计 **23** 处（1+1+1+1+1+2+3+2+3+2+4+1+1，基线 HEAD `9592b55`），与 §2.3 的 30 及 §5 的 5 闭合。

- [ ] 4.1 req-14 L361:req-7（Five-Phase Time-Driven Schedule，1 处）· req-19 L456:req-17（Six Baseline Set On 4070 MVP，1 处）· req-20 L475:req-12（Eight Geometric Quantification Metrics，1 处）· req-23 L668:req-7（Spherical Re-Projection And Zero-Vector Invariant，1 处）· req-24 L720:req-14（Beta Parameterization Space vs Operational Domain，1 处）——共 5 处。Verify: 每个 Requirement 内 `grep -c` 目标引用数归零或被绑定形式取代。
- [ ] 4.2 req-26 L762:req-7 与 L762:req-24（Operational Domain γ' Reset Closed-Form Worked Example，**同行 2 处**）· req-29 L806:req-7 与 L806:req-24（β^eff Phase 3 → 4 Continuity Closed-Form，**同行 2 处**）——共 4 处。Verify: 两行各两个引用均带绑定。
- [ ] 4.3 req-28 L795:req-13（Resurrection Perturbation Per-Expert Contract，**同行 3 处**）· req-30 L820:req-7（Closed-Form Gradient Bound Worst Case，**同行 3 处**）——共 6 处，逐处绑定。Verify: 同行内三个引用各自带绑定。
- [ ] 4.4 req-32 L858:req-13 三处与 L860:req-28 一处（Resurrection … Single-Eve，4 处）· req-33 L775:req-14（Phase 2 β Box Equality，1 处）· req-35 L608:req-20（CG n=1 boundary behavior，1 处）——共 6 处。Verify: 同上。
- [ ] 4.5 **本节 4.1–4.4 完成时累计 21 处**（5+4+6+6），尚未覆盖 req-31 的 2 处——下一项单独处理。
- [ ] 4.6 **req-31 的两处 `Req 8`**（L844:req-8 与 L850:req-8，Forward Formula Numerical Verification）——这两处与 §3.2 的 `Req 10` **在同一行**。`Req 8` 的目标本身正确（Top-K Sparse Mask With Local Softmax Gating），只缺绑定：为两处补 `Req 8 Top-K Sparse Mask With Local Softmax Gating` 或 `#req-8`。Verify: 清点工具对 `wayfinder` 报 `unbound` 从 25 降到 0。
- [ ] 4.7 `wayfinder` 迁移后 C5 失败数归零。Verify: 清点工具对 `wayfinder` 报 `UNBOUND : 0`。

## 5. `decompmoe-skeleton` 其余 5 处补绑定

> 本节 3 个 Requirement 合计 **5** 处（2+1+2，基线 HEAD `9592b55`），与 §2.3 的 30 及 §4 的 23 闭合。
> 首稿曾把本节写成 23 处（基线 HEAD `a87c3dc`），那是清点工具尚未按 clause 1a 形式 (c) 检视歧义 id 的产物：`master \`wayfinder\` Req N`
> 这类写法**早已合规**，基线 `9592b55` 下十九处误报已消除。本节只列真正缺绑定的站点。

- [ ] 5.1 **req-4 共 2 处**：L83:req-3 与 L83:req-16（Wire-Level Contracts，原文为连续编号引用）。Verify: 该行每个编号均带标题片段、anchor token 或 capability 限定词。
- [ ] 5.2 **req-12 一处**：L335:req-13（Five Numerical Safeguard Helpers）。**同行的另外三个 `Req 13` 已合规**（其前 48 字符窗口内有 `wayfinder` 限定词），只此一处缺绑定——逐个核实后再改，不得整行批量改写。Verify: 该行 `Req 13` 全部命中 `python scripts/census_req_citations.py .` 的 bound 判定。
- [ ] 5.3 **req-23 共 2 处**：L693:req-22 与 L703:req-22（No decompmoe-skeleton spec changes required for cycle-12）。Verify: 两处各带绑定形式。
- [ ] 5.4 `decompmoe-skeleton` 迁移后未绑定数归零，全仓归零。Verify: 清点工具输出 `UNBOUND : 0`。

## 6. 门禁与归档收口

- [ ] 6.1 新增 lint 的测试：含 **kill-check**（对含未绑定引用的 fixture 必须报红，绑定后转绿）。Verify: `uv run pytest tests/test_lint_req_gov_6_citation.py -q` 通过。
- [ ] 6.2 确认未新增/删除 anchor。Verify: `uv run python scripts/run_gates.py` 输出 `74 anchor(s)`。
- [ ] 6.3 确认 `openspec/specs/**` 的改动不含任何 SHALL/MUST 语义变化。Verify: `git diff openspec/specs/ | grep -E '^[+-].*\b(MUST|SHALL)\b' | grep -vE 'req-gov-6|title binding|ambiguity|C5|C6|fragment|qualifier'` 无输出（`req-gov-6` 的条款增补除外）。
- [ ] 6.4 全量门禁通过。Verify: `uv run python scripts/run_gates.py` 退出 0 且末行 `GATE OK`，发现行显示 `8 lint(s)`。
- [ ] 6.5 全量测试通过，且容差未被放宽。Verify: `uv run pytest -q` 通过；`git diff tests/ src/ | grep -E '^[+-].*(atol|rtol|allclose|torch\.equal)'` 无输出。
- [ ] 6.6 change 校验。Verify: `openspec validate 2026-10-17-enforce-req-gov-6-cross-reference-citation --type change --strict` 退出 0 且无 ERROR。
- [ ] 6.7 归档按五步走：**写账本 → 归档 → 比对 → 手术式补回 → 复测**。**禁止重跑 archive** 修复被吞的 anchor（`req-gov-10`）。Verify: `uv run python scripts/run_gates.py anchor-ledger --verify` 退出 0。

## 7. 明确不做（Non-goals）

- 不重编号 `req-N` 以消除 23 处跨 capability 撞号——`design.md` D2 已记录拒绝理由与代价；后续 session 不得误判为遗漏。
- 不触碰 `2026-10-16-centroid-driver-soft-mass-ni-and-float32-invariant-frame` 的任何文件。
- 不删除、不恢复 `openspec/changes/` 下的两个空目录壳（`2026-09-26-followup-…`、`fix-review-findings-voronoi-…`）——`design.md` D6，blob 坐标 `125d626` / `b23f0e5` 见 `proposal.md` 的 Known Noise 节。
- 不处置工作树中属于其它来源的修改：`src/decompmoe/extraction.py`、`tests/test_extraction_phase.py`、`tests/test_extraction.py`（`2026-10-16` change 的 apply 产物）、`src/decompmoe/gating.py`（已归档 `2026-10-02-fix-canonical-literal-residual-frame-and-dead-guard` 的欠账）、`wayfinder/tickets/WF-1.md`、`.gitignore`。
- 不写 `.audit/**`——该树 100% 未入库（`.gitignore:37`），台账裁定属既往 session。
- 不新增 shared expert、不改 `logit` 的 `w_i` 剔除、不把 `C_t` 写入 KV Cache（`CLAUDE.md` §6）。
