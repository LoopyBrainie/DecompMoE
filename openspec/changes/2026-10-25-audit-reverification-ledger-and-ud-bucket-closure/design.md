# Design

## Context

见 `proposal.md` — Why。此处只记录塑造方案的三条约束：

1. **两份清单的正文是被钉住的。** `archive/2026-10-03-fix-a6-artifact-fidelity-round-2/evidence/verify_artifacts.py` 的 `check_list()` 对 `lists/opsx-changes.md` 断言：恰好 5 个 `## Errata` 章节（1 裸 + 4 带括弧）、`基线` 声明恰好 108 条、tally 恰为 23/72/13，外加若干正文串断言。追加第 6 个章节会把这些一并打红。
2. **归档目录是只读历史。** `openspec/specs/governance/spec.md` 的 `req-gov-5`（「Archive copies are not retro-edited」）与 `req-gov-6` clause 7 都规定 `openspec/changes/archive/**` 不被扫描、不得回溯编辑——回填等于伪造历史记录。
3. **`.audit/` 不受版本控制。** `.gitignore` 第 37 行排除整个 `.audit`，`git ls-files .audit` 返回 0 行。台账的当前版本与那份勘误只存在于本机工作树。

语料规模（实测于 HEAD `eda3d4e`，由 `evidence/tools/reverify_corpus.py` 解析四份清单的条目标题得出）：topic-1 `lists/opsx-changes.md` 有 105 个 `AC-` 标题与 6 个 `UD-` 标题；topic-1 `lists/direct-fixes.md` 有 9 个 `DF-` 标题与 6 个同源 `UD-` 标题；topic-2 `lists/opsx-changes.md` 有 8 个 `FIX-` 标题与 1 个 `OPX-` 标题；topic-2 `lists/direct-fixes.md` 有 31 个 `FIX-` 标题与 1 个 `ARC-` 标题。合计 **167 行 / 158 个唯一 id**：`UD-01`..`UD-06` 在 topic-1 的两份清单里各出现一次，按 id 去重后各计一次；`AC-01`/`AC-11`/`AC-38` 各有一条勘误改判行，与原条目同 id。

**与本节早先估计的 160 条的差异**（同上，测量点 HEAD `eda3d4e`）：早先按标题行数粗估，把 topic-1 的 105 个 `AC-` 标题当成 105 个独立条目（其中 3 个实为勘误改判行，与原条目同 id），又把 topic-2 两份清单合计 41 个条目当成 8 个。实测的唯一 id 数与该估计相差 2，**台账以实测为准**，本节数字已按实测订正。复算命令：`python3 evidence/tools/reverify_corpus.py --emit-facts evidence/reverify_facts.json`。

## Goals / Non-Goals

**Goals:**

- 产出一份**受追踪、可复算、逐条可追溯**的复验台账，覆盖语料全集。
- 把「陈述」与「处置」分开：台账只陈述实测与裁定，处置由路由表单独承载。
- 让坐标失效成为**可判定状态**（`SAME_CONTENT` / `MOVED` / `FILE_GONE` / `UNVERIFIABLE`），而不是靠读者心算漂移。
- 复用仓内既有的 verdict 词汇与折叠规则，不另立一套分类。

**Non-Goals:**

- 不修台账里的任何缺陷。本 change 只交付台账与路由表；仍真条目各自另起 change 或按路由表直接修（一次 change 背两个量级的风险不可接受）。
- 不改两份清单正文，不动 `.audit/**` 现有文件，不回填任何已归档 change。
- 不新增 lint、不改任何 spec Requirement——漂移守卫属于计划中的第二个 change（`2026-10-25-add-ticket-drift-guard`），本 change 不预支。
- 不引入第三方依赖。

## Decisions

### D1 · 复验结果落新文件，不落清单正文

**选择**：台账与勘误以**并列新文件**形式存在于本 change 的 `evidence/`。

**理由**：约束 1 使「追加第 6 个 Errata 章节」不可行；约束 2 使「回填已归档 change」不可行；约束 3 使「继续依赖 `.audit/`」不可携带。三者叠加后，唯一既合规又可携带的位置就是**新 change 的受追踪 evidence/**。

**备选**：(a) 追加 Errata 章节 → 违反约束 1，打红 A-6 验证器；(b) 回填 `archive/2026-10-10-.../evidence/` → 违反约束 2（且该目录当前连 `evidence/` 之外的制品都没有）；(c) 只留 `.audit/` → 违反约束 3，本 change 无存在意义。

### D2 · 坐标重定位用「内容比对 + 内容搜索」，漂移表只做辅助

**选择**：重定位的主判据是**被引行在 pin 与 HEAD 的内容是否逐字相同**；不同则在 HEAD 文件内用 pin 行内容做唯一搜索得到新行号。`build_pin_drift.py`（`archive/2026-10-03-fix-a6-audit-ledger-accuracy-and-rebaseline/evidence/`，受追踪，带 `--self-check` 保真契约）生成的漂移表**只作辅助**：它能回答「这个文件的这段区间被动过没有」，不能回答「现在这段区间变成了什么」。

**理由**：漂移表记录的是 diff hunk 的行区间，语义是「动过」，不是「变成了什么」。台账要的是后者。

**备选**：直接用漂移表判定坐标有效 → 会把「动过但内容未变」误判为失效，产生大量假 MOVED；这正是 `context/07-baseline-drift.md` 要求下游变更前「重定位」的原因。

### D3 · verdict 沿用仓内六类词汇与折叠规则

**选择**：使用 `STILL_REAL` / `PARTIALLY_REAL` / `UNVERIFIABLE` / `NEVER_EXISTED` / `MOVED` / `FIXED_BY_COMMIT` 六类，判据与互斥边界照抄 `.audit/wayfinder-opsx-code-review/context/04-verdict-taxonomy.md`，不自造分类。

**理由**：分类体系的全部价值在于判据可复核。沿用既有分类，复核者才能拿旧条目的判据直接对照新裁定。

**关键边界（三条，最易误读）**：
- `UNVERIFIABLE` 是**弃权**，不是证伪——不得读成「已排除」。UD-03 据此改判，而非判「问题不存在」。
- `NEVER_EXISTED` 需要**结构性反证**（pin 态文件不存在 / 条款本已写明 / 工作树无输出行），不是「我没找到」。
- `MOVED` 判的是「实体缺陷位置未变、finding 记的行号已失效」，因此**仍在修复范围内**；与 `STILL_REAL` 冲突时取「还欠着」的一侧。

### D4 · 逐条四步程序

**选择**：每条 item 依次走「重定位 → 复测 → 重判 → 路由」。

- **重定位**：产出 `location_status_at_head`（`SAME_CONTENT` / `MOVED` / `FILE_GONE` / `UNVERIFIABLE`）与新行号。内容搜索不唯一 → `UNVERIFIABLE`（不猜）；文件在 pin 态根本不存在且有结构性反证 → `NEVER_EXISTED`。
- **复测**：数值条目重跑其 `证据` 字段引用的判据命令（优先用归档 change `evidence/` 里的脚本），比对**数值**而非文本；语义条目重读 HEAD 上的 spec/src 文本并逐句对账。两种复测都产出**可复算的命令串与输出**，写进台账。
- **重判**：按 D3 的词汇与折叠规则给出 `verdict_after` 与 `severity_after`。
- **路由**：只有 `STILL_REAL` / `PARTIALLY_REAL` 产生动作；动作目标由该条**原有的桶归属**决定（opsx-change 桶 → 新 OpenSpec change；direct-fix 桶 → 代码 + 测试修复；user-decision 桶 → 进 `routing.md` 的待裁决表）。其余一律 `NO_ACTION` 并写明理由。

**理由**：把「定位」「测量」「判定」「处置」拆开，是为了让每一步都能被独立复核——台账的价值不在结论的可信度，而在结论**可被重算**。

### D5 · 台账字段与双份输出

**选择**：`evidence/reverify_ledger.json` 是权威机器可读件；`evidence/reverify_ledger.md` 是同源的人读投影，两者由同一次工具运行生成（`.txt` 保存原始输出）。

逐条字段：`id` · `list`（A/B）· `topic` · `bucket` · `severity_before` · `verdict_before` · `location_file` · `location_line_at_pin` · `location_status_at_head` · `location_line_at_head` · `criterion_command` · `measured_at_head` · `verdict_after` · `severity_after` · `disposition` · `evidence_digest`。

**理由**：`evidence_digest` 让「这条的实测值后来变了」这件事本身可被检出——没有它，计数与数值会随被测对象漂移而静默失真（`lint_no_baseline_counts.py` 的 docstring 记录了这个失效模式）。

### D6 · 输入快照入库

**选择**：把四份清单与两份 `classified.json` 的当前版本复制到 `evidence/inputs/`。

**理由**：约束 3 下它们不受追踪；台账若不自带输入，下一个 clone 的人无法复算任何一条。快照与台账同目录、同一次提交入库。

### D7 · 工具的仓库根推导必须显式钉死

**选择**：工具用 `__file__` **向上查找**同时含 `.git` 与 `openspec/specs` 的目录作为仓库根，不得写死 `parents[n]`。

**理由**：`archive/2026-10-18-correct-audit-ledger-claim-drift-fix015-032-035/evidence/claim-supersede-2026-10-18.md` §6.4 记录了这个坑——文件从 `openspec/changes/<name>/evidence/` 移到 `openspec/changes/archive/<name>/evidence/` 后深度加一，`parents[4]` 从仓库根滑到 `openspec/`，脚本在第一次 git 调用即 `CalledProcessError`。本工具在归档后必须仍能运行。

### D8 · 确定性

**选择**：同一输入两次运行，输出逐字节相同。

**理由**：台账本身要能被 diff 复核；非确定性输出让「变了」与「工具抖了」无法区分。

## Risks / Trade-offs

- **[语义条目的 verdict 需要判断，不是纯机械]** → 每条必须留下判据命令与实测输出，使裁定可被他人重算复核；判断本身不追求「机器可判」，追求「人可复核」。
- **[坐标重定位依赖内容搜索的唯一性]** → 搜索不唯一时标 `UNVERIFIABLE` 并记录候选行号集合，不猜。宁可弃权也不制造假 `MOVED`。
- **[工具路径随归档滑移]** → D7 的向上查找。
- **[台账被误读成「已修复」的凭据]** → 台账只陈述实测与裁定，处置只在 `routing.md`；且 `NO_ACTION` 的条目必须写明理由。
- **[数值随入库漂移]** → 每条带 `evidence_digest` 与判据命令；台账自身声明测量点为 `eda3d4e`。
- **[工具漏检条目]** → 自检断言「台账 id 集合 == 源清单标题集合」双向相等；少一条即失败。
- **[160 条规模导致单次产出过大]** → 台账按条目分片写入，工具可断点续跑；每片结束时落盘。（条目数基线见 `design.md` — Context 的实测表，测量点 `eda3d4e`。）
- **[与并行 change 冲突]** → 本 change 不触碰 `src/`、`tests/`、`specs/`、ticket 正文，故与在飞的 `2026-10-19-fix-ne2-plateau-attribution` 无写集重叠。

## Migration Plan

无部署面（纯记录制品）。回滚 = 删除本 change 目录；因其为 `skip_specs` 且不写任何 spec，回滚不留下 spec 侧残留。

归档按 `req-gov-10` 的「写账本 → 归档 → 比对 → 复测」流程执行：先 `uv run python scripts/run_gates.py anchor-ledger --write <file> --change <name>`，归档后 `--verify` 比对；若发现 anchor 差异，从 `git cat-file blob` 手术式补回并复测，**严禁重跑 archive 来修 anchor**。

## Open Questions

- 台账 Markdown 投影的排版粒度（逐条展开 vs 按桶分组再逐条展开）—— 实现时定，不影响字段、流程与任务拆分。
- 逐条 verdict 的人工复核是否分派给子代理并行——实现时的调度选择，不影响台账格式与判据。
