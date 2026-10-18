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
| 全仓唯一无法 strict-UTF-8 解码的受追踪 blob | 成立。894 个受追踪 blob（pin `a7bd0ca`）中失败数 = 1 | `git ls-tree -r --name-only HEAD` + 逐 blob `decode('utf-8')` |
| blob 身份 | OID `c4f5282652698fa9941226518c5044708861154f`，15,320 字节 | `git rev-parse HEAD:<path>` / `git cat-file blob` |
| 行尾形态 | `LF` = 145、`CR` = 0、无末尾换行、`splitlines` = 146 | 同上，按字节计数 |
| 报错位置 | `UnicodeDecodeError start=32 end=34 reason='invalid continuation byte'` | 同上 |

「786 个受追踪 blob」是 `dde0e1d` 的分母，894（pin `a7bd0ca`）是当时的 HEAD 分母。两者各自成立于各自的 pin。

> **分母不是稳定量**：它随每次入库漂移（本 change 自身入库即使其从 886 增至 894）。因此「恰有 1 个」这一断言必须与它的 pin 一起引用；不带 pin 读，它随时可能变成另一个数。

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

---

## 6. 归档后复审更正（2026-10-18，commit `a7bd0ca` 之后）

本记录与 `reverify_fix015_032_035.py` 经独立复审，发现**工具本身有三处缺陷**。结论层面的数字
（126 / 125 / 1、167、193、82）全部存活，但推导它们的代码一度是错的。逐条登记：

### 6.1 `E0` / `F0` 上界误判（最严重）

旧实现先强制 `0xA0 ≤ b`（`E0`）与 `0x90 ≤ b`（`F0`），再检查 `b > 0x9F` / `b > 0x8F` —— 后者对**每一个**通过前者的字节都成立。后果：所有合法的四字节序列（emoji、CJK 扩展 B 等）被判为损坏。实测一个合法 emoji `f0 9f 98 80` 报出 **4** 个假子段；把旧函数跑遍全仓 894 个受追踪 blob，会把 **2** 个本来解码完全正常的文件报成损坏，于是普查读作「3 个损坏 blob」而真值是 1。

### 6.2 子段 `end` 差一，且 EOF 时越界

`out.append((i, j + 1, ...))` 应为 `(i, j, ...)`。旧输出把紧跟其后的 `0x3F` 算进了子段，EOF 处更给出 `end = n + 1` —— 对一个 15,320 字节的 blob 报出 15321。同一份 `.txt` 里 CPython 那行写的是 `start=32 end=34`，脚本在第一个损坏点上就自相矛盾。

### 6.3 125 / 1 的拆分曾是错误的副产品

分类判据写的是「`0x3F` 落在子段**内**」。修正 6.2 后 `0x3F` 恰好落在子段**边界**上，该判据会退化为 0 / 126 —— 即 125 / 1 这个拆分是差一错误「碰巧」给出的。正确判据是「子段**紧接**的那个字节是 `0x3F`」。

**结论未变**：125 处确为 `?` 替换、1 处确为末位截断。但这个结论现在是**被正确推出的**，不再是差一错误的副产品。

### 6.4 `REPO` 路径推导随归档失效（复审之外自行发现）

旧写法 `Path(__file__).resolve().parents[4]`。该文件归档后从 `openspec/changes/<name>/evidence/` 移到
`openspec/changes/archive/<name>/evidence/`，深度加一，`parents[4]` 从仓库根滑到 `openspec/`，脚本在第一次 git 调用即 `CalledProcessError`。已改为向上查找含 `.git` 与 `openspec/specs` 的目录。

这正是本目录 `00-provenance.md` §9 已登记的「`HERE`/`REPO` 推导必须显式钉死」—— **读到了那条，却仍然踩了**。位置推导只对它被写下时的那个深度成立。

### 6.5 补上的缺失不变量：两台仪器互校

旧脚本在同一批 blob 上同时用了 `bytes.decode('utf-8')` 与 `invalid_subparts()` 两台仪器，却从不要求它们一致。前者说 1 个文件损坏，后者说 3 个。补上的断言是：

```
set(decode 失败的 blob) == set(子段非空的 blob)        # 逐 blob
len(invalid_subparts(b)) == b 的替换字符数            # 逐 blob
```

两者现均报 **0** 处不一致。这条不变量约束的是**定义**（最大子段 ≡ 一个合规解码器恰好会拒绝的那些字节序列），比任何逐字节单元测试都强，且它正是在同一次运行里抓出 6.1 的那个检查。

注意替换字符计数须扣除**合法**的 `EF BF BD`（U+FFFD 本身）—— 那是真字符不是替换。

### 6.6 一处自指：引用计数会因记录它而增长

FIX-035 的引用计数是**自指的**。本 change 为了记录这两个目录名而在自己的文件里写了它们，于是 HEAD 上的计数由 193 涨到 207（裸名）/ 82 涨到 96（全路径），增量恰为本 change 自身的 14 处提及。**排除本 change 自身目录后复测得 193 / 82，与本 change 存在之前逐位一致。**

读者要的那个数是**排除记录者自身**的那个。脚本现已同时输出两行。

### 6.7 未受影响的部分

复审另行确认：锚定正则的 167 不是漏计（与更宽松正则逐文件比对，0 处差异）；`git grep` 把末尾 rev 当作 rev 而非 pathspec（加不加 `--` 同为该数）；归档目录数 113 → 114 的推导正确；FIX-035 关于空目录不可见的论证成立。
