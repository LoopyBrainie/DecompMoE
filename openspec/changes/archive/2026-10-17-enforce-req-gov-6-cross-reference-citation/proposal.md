# Proposal

## Why

`governance` `req-gov-6`（Cross-Reference Anchor Contract）clause 1 **早已成文要求**：引用一个 whole Requirement 必须用
`Req N` **加 Requirement 标题**，示例即 `` `Req 13` Numerical Safeguards (`#req-13`) ``。但没有任何 lint 执行该条款——
`scripts/lint_no_line_pointers.py` 的 C4 只验 anchor **可解析性**（判定条件仅 `rid in inventory.get(cap, set())`，
`scripts/lint_no_line_pointers.py:647`），零标题、零语义比对。结果是（基线 HEAD `9592b55`）：现行 spec 的 66 条 `Req N` 引用中有 **32 处**
不满足 clause 1（复算命令见本节末尾「基线」）。

代价已经兑现为三处**指向错误 Requirement** 的实质缺陷（`Req 10` 实为 Territory Seeding Deferred Contract，
而保证 (3) 与前向公式的真正定义处是 `Req 21` No Shared Expert）：

| 位置（内容锚点） | 宿主 Requirement | 当前引文 | 应指 |
|---|---|---|---|
| `aligned with Req 10 guarantee (3)` | `wayfinder` req-9 Standard SwiGLU FFN Expert | Req 10 | **Req 21** |
| `in Req 8 / Req 10` | `wayfinder` req-31 Forward Formula Numerical Verification | Req 10 | **Req 21** |
| ``Matches master `wayfinder` Req 9 / Req 10 verbatim.`` | `decompmoe-skeleton` req-10 Standard SwiGLU Expert With No Shared Branch | Req 10 | **Req 21** |

更根本的成因是 clause 3 把 id 唯一性限定在「单个 spec 文件内」，从而**许可跨 capability 撞号**：实测
`req-1` 至 `req-23` 共 **23 个 id 在 `wayfinder` 与 `decompmoe-skeleton` 间同时存在**（53 distinct id / 76 anchor）。
裸 `Req 10` 因此天然歧义——`decompmoe-skeleton` 自己的 req-10 恰好**也是** SwiGLU Expert，使
`decompmoe-skeleton/spec.md` 那处错引脱离 `master wayfinder` 限定词后读起来「像是对的」。

该根因**并非新发现**，审计台账已将其记为未修：`direct-fixes.md:195` 与 `opsx-changes.md:344`（OPX-4）均写
「req-gov-6 clause 3 许可跨 capability id 冲突…**仍未修复**」。本 change 把该记录在案的裁定落成可执行条款与门禁。

> **基线 = HEAD `9592b55`**（本节全部计数均在该 commit 上实测，并在 `a87c3dc` 上交叉复算一致）。复算命令：
> `python scripts/census_req_citations.py .`（该工具随本 change 入库，不匹配 `scripts/lint_*.py` 故不是门禁）。
> `grep -roE '\bReq\.?[[:space:]]+[0-9]+' openspec/specs/*/spec.md | wc -l`（得 66）；
> 逐站点绑定状态的清点见 `tasks.md` §4–§5。
> 该 commit 之前存在并发 session 对 `wayfinder/spec.md`、`decompmoe-skeleton/spec.md` 的 apply，
> 计数以 `git archive` 抽出的基线快照为准，不以漂移中的工作树为准。

## What Changes

- **BREAKING（对 spec 文本）**：`governance` `req-gov-6` clause 1 增补可机械判定的**标题绑定**规则（新增 clause 1a）；
  clause 3 增补**歧义 id 限定**规则（新增 clause 3a）；clause 5 增补新 lint 的分工，使其仍受 `req-gov-7` 的
  glob 自动发现约束覆盖。**不改** clause 1 已有的四种许可引用形式，**不改** clause 2 的 block-anchor 铸造规则。
- **新增 lint** `scripts/lint_req_gov_6_citation.py`，实现两项检查：
  - **C5 标题绑定**——每个 whole-Requirement 引用 MUST 以三种形式之一绑定目标（下称「标题绑定」）：
    「标题片段（目标 Requirement 标题的连续子串，长度门槛由 `req-gov-6` clause 1a 固定为八字符以上）」
    「同 `#req-N` anchor token」「同 capability 限定词」三者之一绑定目标，否则报红。
  - **C6 歧义上报**——当某 id 在多于一个 capability 存在时，同行无 capability 限定词的裸引用 MUST 计为 ambiguous 并
    在摘要中分类上报。
  - 配套 `tests/test_lint_req_gov_6_citation.py`，含 **kill-check**（对修复前状态必须报红）。
- **引用迁移**：现行 spec 中（基线 HEAD `9592b55`）**32 处**不合 clause 1 的引用改写为合规形式。其中 **3 处**是目标写错的实质缺陷，
  一律改指 `Req 21`，并在 `tasks.md` 单列可追踪条目；其余二十九处为「引用正确但缺标题/限定词」的补全（基线 HEAD `9592b55`）。
  32 的分解（基线 HEAD `9592b55`）：`wayfinder` 27 + `decompmoe-skeleton` 5 + `governance` 0；逐站点清单见 `tasks.md` §4–§5。
  注意三处错指中只有两处计入 32：`decompmoe-skeleton` 的那一处**已因 `master \`wayfinder\`` 限定词而绑定合规**，
  它错在指向 `Req 10` 而非 `Req 21`，修正它不降低 C5 计数。
- **锚点不变**：迁移只改文本。`run_gates.py:329` 只统计「引入 Requirement」的锚点，该数字 MUST 保持 **74**；
  现有 76 个 `<a id=>` 中有 2 个是区块级子锚点（如 `req-20-mci`），不计入该口径。clause 2 继续约束 block anchor
  只可为「≥2 inbound」的目标铸造。

## Capabilities

### New Capabilities

（无。本 change 不引入新 capability。）

### Modified Capabilities

- `governance`: `req-gov-6` Cross-Reference Anchor Contract 修订——clause 1 增补可判定的标题绑定规则（clause 1a）、
  clause 3 增补歧义 id 限定规则（clause 3a）、clause 5 增补 C5/C6 的分工与自动发现约束；新增三个 Scenario
  （an unbound whole-Requirement reference is rejected / a bare reference to a cross-capability shared id is
  counted, not failed / the citation lint discriminates against the pre-change tree），逐条列于本 change 的
  `specs/governance/spec.md` delta。

> **披露的 delta 保真度缺口（有意为之）**：本 change 另会就地改写 `wayfinder` 与 `decompmoe-skeleton` 的
> 十七个 Requirement 的正文引用（三十二处）。这些改动**不含任何规范性变化**——SHALL/MUST 语义逐字不变，
> 改动仅为引用注解形式。
> 为避免手工复现这些 Requirement 的全文（其转写风险正是 delta 机制本身要防范的失效模式），delta 只承载
> `req-gov-6` 一项；正文改写以 `tasks.md` 的逐站点命令 + 内容锚点复验承载。详见 `design.md` 的 D5。

## Impact

- **能力层**：`governance` 单个 Requirement 修订；`wayfinder` / `decompmoe-skeleton` 另有
  二十一个 Requirement 的引用注解改写（无语义变化）。
- **工具层**：新增一个 lint 与一个测试文件；`run_gates.py` 按 `scripts/lint_*.py` glob 自动发现（`run_gates.py:66,280-285`），
  依 `req-gov-7` **无需修改 `CLAUDE.md`**。lint 计数由 7 增至 8。
- **门禁迁移期**：C5 上线瞬间会对现有 32 处报红。`tasks.md` MUST 显式编排「先落 lint 并记录基线数 → 迁移 → 复测归零」，
  **禁止以「lint 报错」为由关闭或放宽 lint**。
- **不触碰**：本 change 的写集合限于 `openspec/changes/2026-10-17-enforce-req-gov-6-cross-reference-citation/` 的规划制品；
  apply 阶段不改 `src/**` 的任何行为逻辑，仅在 apply 时触及 `scripts/`、`tests/` 与 spec 正文。
- **并发约束**：仓库存在另一活跃 session 正在应用 `2026-10-16-centroid-driver-soft-mass-ni-and-float32-invariant-frame`
  （本 change 起草时其 `openspec list` 读数为 17/18，该读数随时变动，不作为本 change 的基线）。该 change 全程不由本
  change 触碰。因 spec 正文行号在并发写入下会漂移，`tasks.md` 一律以**内容锚点**为主键、行号仅作辅助。

## Known Noise (documented, not in scope)

`openspec/changes/` 下另有两个**空目录壳**：`2026-09-26-followup-spec-wording-bugs-after-precision-disclosure` 与
`fix-review-findings-voronoi-precision-and-lineage`。二者 `proposal.md` / `tasks.md` 曾分别存在于 commit `125d626` 与
`b23f0e5`，被 commit `628d5c5` 一并删除，而该 commit 的 subject 描述的是归档**另一个** change（A-4 pointer-drift）——
此不一致本身即证据，故**保留原样，不删不改**。已知副作用：`openspec list --json` 会持续将其报为
`status: "no-tasks"` 的活跃 change。属既有噪声，不在本 change 的修复范围。
