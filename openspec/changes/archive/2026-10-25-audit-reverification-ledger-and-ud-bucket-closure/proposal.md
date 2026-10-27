# Proposal

## Why

两份审计台账（`.audit/wayfinder-opsx-code-review/lists/opsx-changes.md` 与 `lists/direct-fixes.md`，以及较新的 `.audit/gradual-review-2026-10-07/lists/` 同名两件）的全部裁决都测于 2026-10-01 ~ 2026-10-13 的 pin。HEAD 已前移（`git rev-list --count dev` = 330，`git log -1 --format=%h` = `eda3d4e`），其中至少六条的事实主张在 HEAD 上**可被证伪或已过期**：

- UD-01 的「dev 上未进 main 的提交数 174/174」——HEAD 上 `git rev-list --count dev` = 330，`git merge-base main dev` 退出码为 1（仍无共同祖先）；
- UD-03 引用的原始证据 `workflows/wf_fd517ac0-d53.json` 在仓库任何 ref 与工作树中均不存在（`find . -name 'wf_*'` 命中 0），该条的三条 hand-back 结论**无法核实**；
- UD-04 的根因前半（「CLAUDE.md 对 ticket 同时声明非约束与必须维护」= 矛盾）被 `openspec/specs/governance/spec.md` 的 `req-gov-4` 语义分层证否；后半（ticket 漂移无机器检查）在 HEAD 上**已部分收窄**——`scripts/lint_ticket_annotation_form.py` 现在确实扫描 `wayfinder/tickets`（实测 `OK (23 ticket file(s) scanned, 26 annotation(s), no violations)`，exit 0）；
- UD-05 所指的 `beta_effective` 梯度通路，`openspec/specs/wayfinder/spec.md` 已有专门 Scenario 明文声明「The γ gradient path exists only from Phase 4 onward」，并点名 `0.9077` 是参数化空间量、**不得与运算域量混同**——原反驳恰落在 spec 明示的禁区，属重复上报；
- UD-06 的「该分支与 dev 已分叉」不成立：`git merge-base audit/sdd-review-2026-09-04 dev` = `d52f8be5`，`git rev-list --left-right --count` = `1 290`，即该分支是 dev 的严格祖先 + 1 commit；「两份同名文件差 201 增 63 删」亦不成立，`git diff --numstat` = `312 0`（单份纯新增）。

而承载这些更正的勘误文件 `.audit/wayfinder-opsx-code-review/lists/errata-ud-bucket-2026-10-10.md` 位于 `.audit/` 下——`.gitignore` 第 37 行排除整个 `.audit`，`git ls-files .audit` 返回 0 行，**对版本控制完全不可见**。换机器或清理工作树即丢失，且没有任何受追踪的制品承载它。

结果是一句话：**审计记录既不可复现（坐标与数字停在旧 pin），也不可携带（不受版本控制）**。本 change 把它们变成受追踪的制品。

## What Changes

- **新增重验工具**：`evidence/tools/reverify_corpus.py`（仅标准库 + `git`）与原始输出 `.txt`。它对语料逐条做四件事：坐标重定位（pin 行内容比对 → 内容搜索重定位）、复测（重跑条目自己的判据命令）、重判（六类 verdict）、路由（按条目原桶归属给出处置）。
- **新增复验台账**：`evidence/reverify_ledger.json`（机器可读，逐条字段见 `design.md`）与 `evidence/reverify_ledger.md`（人读版，逐条「原主张 → HEAD 实测 → 判据命令 → 裁定」）。
- **新增路由表**：`evidence/routing.md`——仍真条目各自该进哪个后续 change / 哪个可直接修 / 哪条仍需用户裁决。
- **新增 UD 桶收口记录**：`evidence/ud-bucket-closure.md`——A-8 六条逐条裁定、坐标刷新表、以及撤案与「不可核实」的区分。
- **新增输入快照**：`evidence/inputs/`——四份清单与两份 `classified.json` 的只读副本。当前版本在 `.audit/` 内不受追踪，入库后方可复算。
- **不改任何 requirement**：本 change 无 spec delta，故 `.openspec.yaml` 声明 `skip_specs: true`。副作用之一：本 change 结构上不可能触发带 delta 的 change 在 archive 时吞掉 anchor 的那一类缺陷。
- **不改两份清单正文**：其正文被归档验证器 `archive/2026-10-03-fix-a6-artifact-fidelity-round-2/evidence/verify_artifacts.py` 硬钉（断言恰好 5 个 `## Errata` 章节、108 条 `基线` 声明、tally 恰为 23/72/13）。本 change 只新增并列文件，不追加第 6 个 Errata 章节。
- **不回填任何已归档 change**：`openspec/changes/archive/**` 按 `req-gov-5` / `req-gov-6` clause 7 是只读历史记录，本 change 不往其中写任何字节。
- **不碰 `.audit/**` 现有文件**：该树不受版本控制，本 change 只把受追踪的那一半搬进 `evidence/`，就地留痕那一半保持原样。

## Capabilities

### New Capabilities

无。

### Modified Capabilities

无。**本 change 不修改任何 requirement**，因此 `.openspec.yaml` 声明 `skip_specs: true`。本 change 的产出是审计记录，不是系统行为——specs 描述行为，行为不变则 spec 不应变。

## Impact

- **新增**：`openspec/changes/2026-10-25-audit-reverification-ledger-and-ud-bucket-closure/` 下的 `evidence/` 制品（台账、路由表、UD 收口记录、工具与原始输出、输入快照）。
- **不触碰**：`openspec/specs/**`、`src/**`、`tests/**`、`wayfinder/**`、`openspec/changes/archive/**`、`.audit/**`。
- **无 API / 依赖变更**：工具仅用标准库 + `git`，不引入第三方包。
- **不执行训练、不跑 baseline**（`CLAUDE.md` §7 out of scope）。
- **门禁影响面**：本 change 的 `proposal.md` / `design.md` / `tasks.md` 在归档前处于 `openspec/changes/` 之下，受 `scripts/lint_no_baseline_counts.py` 扫描（每处计数必须带基准或可复算命令）；`evidence/**` 不在该 lint 的 `EVIDENCE_GLOBS` 内，且按 `scripts/pointer_scan.py::_is_working_note` 属 working note，不进指针普查。
- **归档影响面**：`skip_specs: true` ⇒ 归档不改任何 spec；但仍按 `req-gov-10` 走「写账本 → 归档 → 比对 → 复测」流程。
