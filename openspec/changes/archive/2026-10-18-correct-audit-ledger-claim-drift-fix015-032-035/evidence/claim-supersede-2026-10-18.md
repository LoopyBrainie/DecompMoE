# Claim supersede record · 2026-10-18

本记录取代 `archive/2026-10-15-audit-ledger-rebaseline-and-selfdefect-correction/evidence/`
下两份文件中**已被实测推翻或表述不完整**的措辞。

**两份 evidence 的正文一律保持原样，本轮未改动一个字节。** 理由见本 change 的
`design.md` D3 与 `tasks.md` 第 4 节：`req-gov-5` 规定归档件不被回溯编辑，而
`_pre_edit_direct-fixes.md` 存在的意义正是逐字记录 rebaseline 之前被写下的话。

复算脚本：`evidence/reverify_fix015_032_035.py`（仅标准库 + `git`）
原始输出：`evidence/reverify_fix015_032_035.txt`
测量点：HEAD `5c27452`，`git rev-list --count HEAD` = 296，`git status --porcelain` = 0 行

---

## 1. FIX-015

### 成立的部分

| 断言 | 实测 | 判据 |
|---|---|---|
| 全仓唯一无法 strict-UTF-8 解码的受追踪 blob | 成立。886 个受追踪 blob 中失败数 = 1 | `git ls-tree -r --name-only HEAD` + 逐 blob `decode('utf-8')` |
| blob 身份 | OID `c4f5282652698fa9941226518c5044708861154f`，15,320 字节 | `git rev-parse HEAD:<path>` / `git cat-file blob` |
| 行尾形态 | `LF` = 145、`CR` = 0、无末尾换行、`splitlines` = 146 | 同上，按字节计数 |
| 报错位置 | `UnicodeDecodeError start=32 end=34 reason='invalid continuation byte'` | 同上 |

「786 个受追踪 blob」是 `dde0e1d` 的分母，886 是 HEAD 的分母。两者各自成立于各自的 pin。

### 表述不完整的部分

原文把 offset 32 写作损坏点位置，读者会理解为单点。实测该文件含 **126** 处最大非法
UTF-8 子段：

- **125** 处是 `?` 替换 —— 三字节序列的第三字节被写成 `0x3F`，形如 `b'\xe6\xae?'`；
  全部 125 处均满足「`0x3F` 位于三字节序列第三位」，首字节分布 0xE5–0xE9 全在 CJK 区间。
- **1** 处是**末位截断** —— offset 15318 的 `b'\xef\xbc'`，第三字节因文件在此结束而缺失。

两种损伤机制不同（替换 vs 截断）。offset 32 是**首个**子段。CPython 只报首个失败点，
这正是原文只看到 offset 32 的原因。

### 被推翻的部分

原文两处称 PowerShell 读同一 blob 得 **13,825** 字符。实测（PowerShell 5.1.26100.9711）：

| 读法 | 字符数 |
|---|---|
| `[IO.File]::ReadAllText` | 13,970 |
| `Get-Content -Raw` | 14,281 |
| Python `decode('utf-8','replace')` | 13,971 |

三条默认读法都不是 13,825。该值随控制台代码页变化，不能作为仓内断言；原文「差值与损坏
区段一致」这一推论随之失去支撑。

**定性结论仍成立**：字节数 15,320 与 replace 解码长度 13,971 不等，且不同工具给出的
行/字符数不同而都不报错。「跨工具传播」是准确的，**具体数字不准确**。

---

## 2. FIX-032

### 成立的部分

113 份归档 `tasks.md` 中 **32** 份含未勾选框、合计 **167** 个（锚定正则
`^[ \t]*-[ \t]+\[[ \t]\][ \t]`，MULTILINE）。该结果在 HEAD 与 `dde0e1d` 上**逐条一致**。
非锚定字面量 `- [ ]` 为 **169**。原文点名的三次近期归档各为 0，复核通过。

### 原文自身携带的第三个数字

同一份台账的 `analysis` 段写「**178** 个未勾选框在门禁层面完全不可见」，与同条目
`problem` / `evidence` 段的 167 冲突，178 在该条目内无任何推导。这属本目录既有的
FIX-036 同型病症（同一文件对同一量给出两个数字、差额无解释）。本轮不追改，只登记。

### 可见性机制需收窄

原文称「归档制品不参与 `openspec validate`，这些框在门禁层面不可见」。`openspec validate`
不在本仓门禁集内 —— `scripts/run_gates.py` = `lint_*.py` glob + pytest。真正使这些框
不可见的是**全部 lint 跳过归档**：`scripts/lint_no_baseline_counts.py` 的作用域注释
「NOT scanned: `openspec/changes/archive/**` — the archive is read-only」及其
`if change.name == "archive"` 分支、`scripts/lint_no_line_pointers.py` 的同型作用域声明、
`scripts/pointer_scan.py` 对 `openspec/changes/archive/` 前缀的跳过。

**推论**：若要拦住这类腐烂，门禁点是「lint 的作用域是否覆盖 archive」，不是 `openspec validate`。

---

## 3. FIX-035

### 成立的部分

`git ls-tree -r --name-only <rev>` 在 HEAD / `dde0e1d` / `34b445a` 三个 ref 上，
两个前缀下的受追踪文件数均为 **0**。

### 被推翻之一：机制

原文称两个空壳目录「被 `.gitignore` 排除，故 `git status --porcelain` 无 `??` 条目」。

实测 `git check-ignore -v` 对 **12** 条探针（两个目录各 6 条：目录本身、带尾斜杠、
`proposal.md`、`tasks.md`、`specs`、`specs/wayfinder`）**全部**返回 `(NOT ignored)`。
`.gitignore` 内唯一提及 `openspec` 的是一行**注释**，指向某条归档 change 的路径。

真因是 **git 不追踪空目录**：在任一目录内放入 `proposal.md` 立刻显示为 `??`。

> 该结论与受追踪的 `openspec/changes/README.md` 一致 —— 该文件已把不可见性归因为
> 「`git` 不追踪空目录」，不含 ignore 规则之说。故**受追踪制品无需改动**。

### 被推翻之二：计数

原文称 69 处引用（56 + 13，散在 33 + 12 个文件）。`git grep -o -F` 实测：

| 读法 | HEAD | `dde0e1d` / `34b445a` |
|---|---|---|
| 裸 change 名 | **193**（138 + 55） | 178（131 + 47） |
| 全路径 `openspec/changes/<name>` | **82**（52 + 30） | 78（51 + 27） |

56 / 13 与 33 / 12 在裸名 / 全路径 / 前缀 / 排除 `.audit/**` 各口径下均无对应。
读者据「指向两个空壳目录」这一措辞应取**裸名**读数。

### 收窄：原文内嵌的那次更正

原文 `analysis` 段称核查方的「4」不成立、报告的「2」正确。就 active change 计数而言
**报告的「2」确实成立**，但需补两点：

1. 那两个是 `2026-10-04-a8-doc-closure` 与 `2026-10-04-phase2-gamma-reset-ramp-closure`
   （`34b445a` 上共 10 个受追踪文件），**与本条所指的两个空壳目录无对应关系**；
2. HEAD 上 `openspec/changes/` 在 `archive/` 之外只有 `README.md`，active change 数为 0；
   `dde0e1d` 上亦为 0。

### 附带登记：两处 69 的巧合

`FIX-021` 的悬空 anchor 引用合计也是 69。两者是不同类的悬空引用（不存在的 anchor id vs
不存在的目录），分母却相同。本轮**不判定成因**（可能是巧合，也可能是转录串行），仅登记。

---

## 4. `reverify/FIX-015.md` 的 ref↔描述错配

该记录自述复验 FIX-015，其 verdict 为 `STILL_REPRODUCES`，所依赖的机械事实成立 ——
`git log --oneline dde0e1d..HEAD -- <cited path>` 返回 0 个 commit，被引文件在漂移窗口内
逐字节未变，故一个属于该文件内容的缺陷不可能已被修复。

但它的 observed-at-HEAD 文本写的是：

> the archived tasks' territory-seeding status statement disagrees with the spec

这与 FIX-015 台账条目所述的「唯一无法 UTF-8 解码的 blob」是**两个不同缺陷**。该记录的
推理机制正确、结论标签正确，**但它描述的对象不是它标注的 ref**。

本轮不订正该文件正文（归档只读）。此处登记，供后续复核者判断这属于复验记录自身的缺陷，
还是属于当时该 change 的范围声明有误。

---

## 5. 本记录的边界

本记录只说「这些措辞不成立，以及实测值是多少」。它**不**说应当如何处置被指出的三个缺陷 ——
字节损坏、归档未勾选框、悬空引用各自需要独立 change，且在声明可信之前动手等于按失真输入施工。
