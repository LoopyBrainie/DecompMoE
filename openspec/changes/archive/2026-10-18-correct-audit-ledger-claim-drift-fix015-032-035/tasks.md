# Tasks

> **主键约定**：站点一律以**内容锚点**（该行必现的引文短语）定位，行号仅作辅助。理由见 `archive/2026-10-17-enforce-req-gov-6-cross-reference-citation` 的同名约定行 —— 侦察期间实测行号在同一会话内即可能漂移。
> **数字纪律**：本文件出现的每一处计数都由 `evidence/reverify_fix015_032_035.py` 产出，或直接引自 git 对象；不手工录入。逐项数值见同目录 `.txt`。

## 0. 前置闸门

- [x] 0.1 确认本轮复验的基线。Verify: `git rev-parse --short HEAD` 输出 `5c27452`，`git rev-list --count HEAD` 输出 296，`git status --porcelain` 为空输出。
- [x] 0.2 确认 HEAD 上不存在待 sync 的 active change（用户提出的「先 sync 再改合并后的 spec」前提是否成立）。Verify: `git ls-tree -r --name-only HEAD -- openspec/changes` 中不以 `openspec/changes/archive/` 开头的条目只有 `openspec/changes/README.md`。
- [x] 0.3 确认 `openspec/specs/**` 不含这三条声明的任何陈述，即无「合并后的 spec」可改。Verify: 三条声明只出现在台账与归档 evidence 中。

## 1. 复算证据

- [x] 1.1 新增 `evidence/reverify_fix015_032_035.py`：仅标准库 + `git`，跑全仓 strict-decode 普查、单 blob 字节普查、归档 `tasks.md` 未勾选框普查、空壳目录 ignore 探测、引用计数、active change 计数。Verify: 以 `python` 直接执行退出 0。
- [x] 1.2 判据修正：损坏点数不得用 `grep -c '?'` 或替换字符计数代替，须按编码规则扫描最大非法子段。Verify: `design.md` D1 的三判据对照表；`invalid_subparts()` 在 HEAD 上返回 126 个子段，且与替换字符数逐 blob 相等（合法的 `EF BF BD` 即 U+FFFD 本身须扣除）。
- [x] 1.3 确认 HEAD 上全部 125 个 `0x3F` 都是三字节序列的第三字节。Verify: `.txt` 中 `every 0x3F is byte 3 of a 3-byte sequence : True`，首字节分布全在 CJK 区间。
- [x] 1.4 引用计数按两种 pattern 形态分别报出，不宣称单一正确值。Verify: `.txt` 的 `bare change name` 与 `full path` 两行；`design.md` D2。
- [x] 1.5 补上两层检查并验证其足以抓住变异。Verify: `.txt` 的 `self-test` 节报 `count cases` / `range cases` / `failures` 三数；对该函数跑 8 项变异，**8/8 全部被抓住**（详见执行记录 §5.5）。

## 2. Supersede 记录

- [x] 2.1 新增 `evidence/claim-supersede-2026-10-18.md`，逐条登记「被推翻的措辞 → 实测值 → 判据命令」。Verify: 该文件含 FIX-015 / FIX-032 / FIX-035 三节。
- [x] 2.2 登记 `evidence/reverify/FIX-015.md` 的 ref↔描述错配。Verify: supersede 记录中该节指出其 observed-at-HEAD 文本所述缺陷与 FIX-015 台账条目不是同一件事。
- [x] 2.3 确认 `archive/2026-10-15-audit-ledger-rebaseline-and-selfdefect-correction/evidence/` 下两份文件的正文未被本轮改动。Verify: `git status --porcelain -- openspec/changes/archive/` 空输出。

## 3. 门禁

- [x] 3.1 全量门禁通过。Verify: `uv run python scripts/run_gates.py --change 2026-10-18-correct-audit-ledger-claim-drift-fix015-032-035` 退出 0 且末行 `GATE OK`（实测 8 个 lint 全 PASS、两次 `openspec validate` PASS、`anchor coverage (74 anchor(s) across 3 capabilit(ies))`、`pytest — 584 passed, 1 skipped`）。
- [x] 3.2 change 校验。Verify: `openspec validate 2026-10-18-correct-audit-ledger-claim-drift-fix015-032-035 --type change --strict` 退出 0 且无 ERROR。
- [x] 3.3 anchor 账本未变动。Verify: `uv run python scripts/run_gates.py anchor-ledger --verify` 退出 0。
- [x] 3.4 归档按五步走（`req-gov-10`）：写账本 → 归档 → 比对 → 手术式补回 → 复测。**禁止重跑 archive** 修复被吞的 anchor。Verify: 见下方执行记录 §5.4。

### 3.1.1 门禁首轮报红及其修复（记此以免重犯）

首轮 `run_gates.py` 退出 1，唯一失败项是 `lint_no_baseline_counts.py`，报本 change 自身的三份 md 制品含 **5** 处无基准计数。这与 `archive/2026-10-15-audit-ledger-rebaseline-and-selfdefect-correction` 踩到的是同一类缺陷（该 change 的 Impact 段自陈「门禁现状：红……唯一失败项是 `lint_no_baseline_counts.py` —— 本 change **自身**的三份制品含无基准计数」）。

成因不是数字算错，而是**写法**：每处计数所在的 block（该行加上下相邻的非空非标题行）里没有基线 token。修复方式是在 block 内点名基线 —— 本轮对 HEAD 相关者写 `HEAD`，对台账自报数写 `dde0e1d`。复跑后 8 个 lint 全 PASS。

值得记下的一点：这类缺陷**只在制品刚写完时可见**。它不是「数字错了」，而是「数字没有说出它是在哪个状态下测的」，而这正是本归档反复登记的同一主题。

## 4. 明确不做（Non-goals）

- 不改 `archive/**` 下任何 evidence 正文 —— 归档只读（`req-gov-5`），更正由 supersede 记录承载（`design.md` D3）。
- 不修三个缺陷本身：字节损坏、归档未勾选框、悬空引用各自另立 change。
- 不写 `.audit/**` —— 该树不受版本控制，台账订正在本 change 之外执行（先例见 `archive/2026-10-17-enforce-req-gov-6-cross-reference-citation` 的 Non-goals）。
- 不重跑 `dde0e1d` 上已登记的 425 条引用普查与 88 条分类（`design.md` D4）。
- 不删除、不恢复 `openspec/changes/` 下的两个空目录壳。

## 5. 执行记录

### 5.1 台账订正在本 change 之外完成

`.audit/gradual-review-2026-10-07/` 的 4 份制品（`lists/direct-fixes.md`、`context/00-provenance.md`、`context/02-opsx.md`、`README.md`）已追加「本轮复验（HEAD `5c27452`）」注记并重钉基线字段。该树 100% 未入库，故这些改动**不在本 change 的 gate 覆盖面内** —— `lint_no_baseline_counts.py` 的作用域注释即把 `.audit/**` 排除在外，理由是「一个从未红过的门禁不是门禁」。本 change 只承载受追踪的那一半。

### 5.2 本轮自身的一次编辑事故（记此以免重犯）

批量改写 `context/02-opsx.md` 的悬空引用表时，替换文本少了一个换行，把「指向两个空壳目录的引用」与「裸 `<cap>/spec.md` 引用」两行**熔成了一行**（中间出现 `||`）。Markdown 仍能渲染，故 markdownlint 未报；由紧随其后的 `grep -n` 复核发现并修复。

教训与 `closure.md` §5.3(ii) 同型：改表格行必须连同行尾换行一起进 `oldText`，改完立刻回读该表的全部行，而不是只回读被替换的那一行。

### 5.3 与用户的一处前提分歧（取证后推翻）

用户提出「那个错误 change 是不是还没有 sync 进正文？可以先 sync 再针对合并的 spec 进行修改」。取证结果是不成立：

- `archive/2026-10-15-audit-ledger-rebaseline-and-selfdefect-correction/.openspec.yaml` 声明 `skip_specs: true`，
  其 `proposal.md` 的 `## Capabilities → Modified Capabilities` 逐字为「无」；
- 该 change 已归档，HEAD 上 `openspec/changes/` 在 `archive/` 之外只有 `README.md`，**无待 sync 的 delta**；
- 其 `## Impact` 自陈「**不触碰**：`openspec/specs/**`……」。

故不存在「合并后的 spec」可改 —— 台账的三条声明不在任何 spec 里。**用户诉求的实质**（走规范管线而非裸改归档证据）由本 change 承接：新建一个同样 `skip_specs` 的 change，把更正写进受追踪的 `evidence/`，而台账那一半因 `.audit/**` 不受版本控制，在本 change 之外就地留痕。

### 5.4 归档五步的实际执行

| 步 | 动作 | 结果 |
|---|---|---|
| 1 写账本 | `anchor-ledger --write … --change <name>` | 74 anchor / 3 capability / 0 declared-new，**baseline: worktree (dirty)** |
| 2 归档 | `openspec archive <name> --yes` | 退出 0；非阻断警告：Why 段超 1000 字符、任务 13/14 |
| 3 比对 | `anchor-ledger --verify …` | **退出 2**（见 5.4.1） |
| 4 补回 | —— | **无需补回**（见 5.4.2） |
| 5 复测 | 全量 `run_gates.py` | `GATE OK`，退出 0 |

#### 5.4.1 首轮比对退出 2 是「无法判定」而非「违规」

首轮账本记的是 `baseline: worktree (dirty)` —— 因为写账本时工作树尚未静默（change 目录未入库）。`anchor-ledger --verify` 只能从 head 重建基线，故对该条目既不能判 pass 也不能判 violation，退出 2。

这正是 `CLAUDE.md` §3 区分 exit 1 与 exit 2 的同一个道理：**「通过」与「不知道」不可混读**。处置不是重跑 archive，而是先把工作树静默（提交），再以 head 基线重写账本 —— 重跑后 `74 anchor(s) intact, 0 declared-new`，退出 0。

#### 5.4.2 第 4 步无需补回，且这是构造性的而非运气

两条独立证据表明没有任何 anchor 被吞：

1. `git diff HEAD -- openspec/specs/` 为**空输出** —— 三份 spec 与 `5c27452` 逐字节相同；
2. 归档后的 change 目录**无 `specs/` 子目录** —— 零 delta，与 `skip_specs: true` 一致。

即本 change 在结构上不具备吞 anchor 的能力，与 `.openspec.yaml` 注释里的判断相符。

#### 5.4.3 两条未处置的归档时警告

- `openspec archive` 报 **Why 段超 1000 字符**（非阻断）。本轮不追改已归档的 `proposal.md`：该字段只是风格提示，且先例 `archive/2026-10-15-audit-ledger-rebaseline-and-selfdefect-correction/proposal.md` 的 Why 段同样远超此限。若日后认为该限值有意义，应在 `design.md` 里先定标准再统一处理，而非逐条打补丁。
- 归档时提示 **13/14 任务完成**，即第 3.4 项自身。它在归档命令执行时必然仍为未勾选（它描述的就是这次归档），故该提示是预期的，不是漏做。

### 5.5 归档后复审：工具自身的三处缺陷（已手术式修正）

归档并提交后，对 `evidence/reverify_fix015_032_035.py` 做了一次独立复审。**结论层面的数字全部存活，但推导它们的代码一度是错的。** 逐条见 `evidence/claim-supersede-2026-10-18.md` §6，此处只记处置与教训。

| 缺陷 | 后果 | 处置 |
|---|---|---|
| `E0`/`F0` 上界误判 | 所有合法四字节序列被判损坏；全仓普查会把 3 读成 1 的反面 —— 把 2 个正常文件报成损坏 | 上界改为按 lead 取 `(need, first)`，仅 `ED`/`F4` 用窄区间 |
| 子段 `end` 差一 | `(i, j+1)` 应为 `(i, j)`；EOF 时给出越界的 `n+1` | 已改；输出现为 `(32,34)` 与 `(15318,15320)` |
| 125 / 1 拆分靠差一“撞对” | 分类判据「`0x3F` 在子段内」在修正后全部变假 | 改为「子段紧接的字节是 `0x3F`」 |
| `REPO = parents[4]` | 归档后深度加一，滑到 `openspec/`，脚本首次 git 调用即崩 | 改为向上查找含 `.git` 与 `openspec/specs` 的目录 |

**最要紧的一条不是上述任何一条，而是它们为何能存活。** 旧脚本在同一批 blob 上同时用了 `bytes.decode('utf-8')` 与 `invalid_subparts()` 两台仪器，从不要求它们一致 —— 前者说 1 个文件损坏，后者说 3 个。补上的第一层不变量：

```
set(decode 失败的 blob) == set(子段非空的 blob)
len(invalid_subparts(b)) == b 的替换字符数
```

两者现均报 0 处不一致。**两台仪器同时拿着却不互校，缺陷就能一直藏着。** 这与本目录反复登记的同一主题同型：结果的可复算性不来自“算得仔细”，而来自“判据之间能互相否证”。

**但这一层不充分 —— 且这是实测出来的。** 对修好的函数跑 8 项变异，该不变量**只抓住 2 项**（去 `F0` 首字节区间、断点后推进错误）。其余 6 项在语料上完全不可见：本仓 894 个受追踪 blob 里没有代理对、没有超长编码、没有 `C0`/`C1`/`F5`–`FF` 字节；`end` 差一则只改范围不改个数。两个原因都与被测文件无关 —— 后者恰好因为该文件全是 `E0`–`EF` 的 lead。

故补上第二层：**字节表自检**（14 条计数用例 + 5 条范围用例），覆盖语料里不存在的分支，并断言范围而非仅计数。加上后同批 8 项变异 **8/8 全部被抓住**。

另：早先七项针对旧函数的变异**全部不改变**它在被测文件上的结论 —— 因为该文件的 lead 全在 `E0`–`EF`，恰好绕开了出错的分支。这说明“对当前样本的结论正确”不能替代“实现正确”，也说明第一层不变量单独不够。
