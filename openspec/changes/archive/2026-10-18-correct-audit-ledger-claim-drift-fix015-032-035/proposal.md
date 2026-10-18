# Proposal

## Why

审计台账 `.audit/gradual-review-2026-10-07/lists/direct-fixes.md` 有三条声明在本轮复验中**不能成立或不能完整成立**。分母与逐项数值由 `evidence/reverify_fix015_032_035.py` 在 HEAD 上产出，原始输出见同目录 `.txt`。

| ref | 台账所记 | HEAD 实测 | 裁定 |
|---|---|---|---|
| **FIX-015** | 唯一无法 UTF-8 解码的受追踪 blob；损坏点为 offset 32 一处；PowerShell 读得 13,825 字符 | 唯一性**成立**；损坏点为 **126** 处；字符数三条读法均不等于 13,825 | 成立 + 重大不完整 + 一条推翻 |
| **FIX-032** | 32 个 change / 167 个未勾选框 | 逐条一致 | 成立（但本条目另带一个无推导的第三个数） |
| **FIX-035** | 69 处引用指向两个被 `.gitignore` 排除的空壳目录 | 无 ignore 规则命中；引用数为 193 或 82 | 两条核心子项推翻 |

三条之中，**FIX-035 的两条核心子项都是「在其自身 pin 上即不成立」**，不是时效失效：

- 「被 `.gitignore` 排除」—— `git check-ignore -v` 对 12 条探针全部返回 `(NOT ignored)`，`.gitignore` 内唯一提及 `openspec` 的是一行注释。真因是 git 不追踪空目录。
- 「69 处 = 56 + 13」—— `git grep -o -F` 在 HEAD 上得 193（裸 change 名）或 82（全路径），在 pin 上得 178 或 78。56 / 13 在任何口径下均无对应。

FIX-015 的单点表述同样具有误导性：CPython 只报**首个**解码失败点，读者据此以为损坏仅一处，实测该文件在 HEAD 上有 126 处最大非法 UTF-8 子段。

问题的严重性不在于台账写错了数字，而在于**这些数字会被下游当作事实使用**：FIX-021 / FIX-035 同为 69，FIX-016 / FIX-025 依赖归档计数，任何据它们排定的工作量估算都建立在不可复现的输入上。

## What Changes

- **新增 supersede 记录**：本 change 的 `evidence/claim-supersede-2026-10-18.md` 逐条列出「被推翻的措辞 → 实测值 → 判据命令」。
- **新增复算脚本与原始输出**：`evidence/reverify_fix015_032_035.py`（仅标准库 + `git`）与 `.txt`。
- **登记一处 ref↔描述错配**：`evidence/reverify/FIX-015.md` 自述复验 FIX-015，其 observed-at-HEAD 文本写的却是另一缺陷（territory-seeding 陈述与 spec 不符），与 FIX-015 台账条目所述的非 UTF-8 blob 不是同一件事。

**不做**（明确移出本 change，理由随附）：

- **不改 `archive/2026-10-15-audit-ledger-rebaseline-and-selfdefect-correction/evidence/` 下的任何正文**。该目录的 Impact 段自陈：`_pre_edit_direct-fixes.md` 之所以被纳入版本控制，是因为台账本身在 `.gitignore` 内、不受追踪，需要一份 pre-edit 快照做结构回验。改写它，它就不再是「编辑前」。同理，`reverify/FIX-015.md` 是那条 change 当时的复验记录，其正文属该 change 的历史留档。归档只读是 `req-gov-5` 的纪律（`scripts/lint_no_baseline_counts.py` 的作用域注释即引此条），supersede 记录是只读纪律下唯一的更正载体。
- **不修三个缺陷本身**：字节损坏、未勾选框、悬空引用各自需要独立 change。在声明尚未可信之前动手，等于按失真输入施工 —— 与 `archive/2026-10-15-audit-ledger-rebaseline-and-selfdefect-correction/proposal.md` 的 Non-goals 同理。
- **不在本 change 内写 `.audit/**`**：该树不受版本控制（`.gitignore` 排除它），台账订正属既往 session 的工作面，先例见 `archive/2026-10-17-enforce-req-gov-6-cross-reference-citation` 的 Non-goals。本 change 只承载受追踪的那一半。

## Capabilities

### New Capabilities

无。

### Modified Capabilities

无。**本 change 不修改任何 requirement**，因此 `.openspec.yaml` 声明 `skip_specs: true`。副作用之一：本 change 无 spec delta，结构上不可能触发带 delta 的 change 在 archive 时吞掉 anchor 的那一类缺陷。

## Impact

- **新增**：`openspec/changes/2026-10-18-correct-audit-ledger-claim-drift-fix015-032-035/` 下的 `evidence/` 制品。
- **不触碰**：`openspec/specs/**`、`src/**`、`tests/**`、`wayfinder/**`、`openspec/changes/archive/**`、`.audit/**`。
- **无 API / 依赖变更**，不触碰训练执行（`CLAUDE.md` §7 out of scope）。
- **门禁影响面**：本 change 的三份 md 制品在归档前处于 `openspec/changes/` 之下、受 `lint_no_baseline_counts.py` 与 `lint_pointer_detector.py` 扫描；因此每处计数都带 pin 或可复算命令，每处站点引用都用内容锚点而非裸行号。
