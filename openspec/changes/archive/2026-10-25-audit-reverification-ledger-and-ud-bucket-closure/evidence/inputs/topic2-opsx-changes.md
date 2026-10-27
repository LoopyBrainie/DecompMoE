# opsx-change 桶：已定位问题清单（8 条）

> 本文件只收录 `bucket == opsx-change` 的条目。另有四桶 —— `conflict` / `archive-only` / `context` / `user-decision` —— 记录在同级的 `context/` 下，不在此文件。

**测量基线**：HEAD = `ded0944`（`ded0944b9e77347e907b571c132de46520b22f64`，2026-10-14；`git rev-list --count HEAD` = 268 commits）。本条 evidence 首次复算于 `dde0e1d`（261 commits）；其后 `dde0e1d..ded0944` 的 7 个 commit 期间的复验由 change `2026-10-15-audit-ledger-rebaseline-and-selfdefect-correction` 完成，逐条记录见其 `evidence/reverify/`。**下文标 `@dde0e1d` 的 evidence 行仍是 pin 时的原始测量，未回改**；每条的当前存活裁定见新增的 `**HEAD 复验（ded0944）**` 字段。
**性质**：这是**已定位问题的存目**，不是修复方案表。读者用它判断「哪里有问题」，怎么处理由人另行决定；因此全文不给出改法、目标值、优先级或处理顺序。
**输入**：`.audit/gradual-review-2026-10-07/_work3/c1/classified.json`（`items` 共 88 条；本桶 8 条）。**ledger 中 `FIX-033` 不在本桶**（HEAD 复验后归 `archive-only`）。

---

## 速览

| ref | 分类 | severity | location | 问题一句话 |
|---|---|---|---|---|
| **FIX-001** | **OPX-1** | CRITICAL | `tests/` 49 处 `torch.allclose(`（另 5 处记为无容差） | 49 处 `allclose` 全部省略 `rtol`，隐式默认 `rtol=1e-05` 参与判定 |
| **FIX-020** | **OPX-1** | MAJOR | `openspec/specs/governance/spec.md` req-gov-1（L7–L65） | 阈值推导规则被写成逐案枚举白名单而非一般义务，F-08/F-01 两类缺陷落在枚举之外 |
| **FIX-041** | **OPX-1** | MINOR | `openspec/specs/governance/spec.md` 编号序列 | `req-gov-9` 不存在，而 `openspec/changes/**` 有 20 处散文引用该编号 |
| **FIX-006** | **OPX-2** | MAJOR | `src/decompmoe/metrics.py:152-153` | 全体专家皆死时 SP 返回 `0.0`，与合法活测量 `SP = 0.0` 在输出层不可区分 |
| **FIX-007** | **OPX-2** | MAJOR | `openspec/specs/wayfinder/spec.md:778`（req-30 同节） | 一行内并含三处缺陷：取到点的见证条件、离球面的推导式、上确界措辞 |
| **FIX-034** | **OPX-2** | MINOR | `openspec/specs/wayfinder/spec.md:263`（req-11） | 不等式写的是估计量 `Â`，但 `A_i` 是带种子 MC 估计这一性质未与不等式同处 |
| **FIX-042** | **OPX-2** | MINOR | `openspec/specs/wayfinder/spec.md` req-34（@HEAD L853） | Source 字段豁免 20/70，集中在 `decompmoe-skeleton`（19）与 `wayfinder`（1） |
| **FIX-029** | **OPX-3** | MAJOR | 审计报告 F-08 所指测试（ledger 未给 `file:line`） | 该测试红绿由舍入残差**符号**决定：`d_c=16` 绿、`d_c=64` 红 |
| | | | | **本桶合计 8 条** |

排序：**按分类**，分类内再按 severity（CRITICAL → MAJOR → MINOR）、同级内按 ref。severity 是字段不是主键，见下节。

---

## 分类：本桶 8 条的分法

本清单**自成一册**：类号不与任何另一份清单共享，条目不跨文件对照。**分类**回答的是这一条属于哪一次 change；**不回答**怎么改、改成什么值、先做哪条 —— 改法、目标值、优先级、处理顺序仍全部不在本文件内。类内按 severity（CRITICAL → MAJOR → MINOR）、同级内按 ref 排序。

**severity 是字段，不是排序主键。** 它仍逐条记在速览表与每条的 `**severity**` 行内，但不再决定条目的归属与次序 —— 决定归属的是**分类**。

| 类 | 判据 | 成员 | 条数 |
|---|---|---|---|
| **OPX-1** | 该 change 的 delta 落在 `openspec/specs/governance/spec.md` | FIX-001 / FIX-020 / FIX-041 | **3** |
| **OPX-2** | 该 change 的 delta 落在 `openspec/specs/wayfinder/spec.md` 或 `openspec/specs/decompmoe-skeleton/spec.md` | FIX-006 / FIX-007 / FIX-034 / FIX-042 | **4** |
| **OPX-3** | 变更对象本身尚未定位到 `file:line`，无法判定 delta 落在哪一份 spec | FIX-029 | **1** |

| | | **本桶合计** | **8** |

### 不重不漏（本桶内，实测）

- **无重**：本桶 8 条 ref 两两互异；各类成员集合与速览表 `分类` 列逐类相等（3 + 4 + 1 = 8）。
- **无漏**：8 条 == `_work3/c1/classified.json` 中本桶的 8 条，集合完全相等（json-only 0 / list-only 0）。
- **口径**：每条在三处一致出现 —— 速览表 `分类` 列、所属小节的 `## 分类` 标题、条目的物理顺序；三者可逐条对照。

### 本节明确不覆盖的范围

`classified.json` 共 88 条，另 48 条在 `conflict`(22) / `archive-only`(12) / `context`(9) / `user-decision`(5) 四桶。这 48 条**不在本文件的 `## 附：` 之前，也不参与上面的归口计数**；它们的桶定义与分布记录在 `context/07-verdict-taxonomy.md` §1（实测：该文件记录的是四桶的**定义与条数**，48 条的逐条 ref 未在 `context/*.md` 中全量点名 —— 22 / 48 被点名，其余以桶级计数登记）。因此本节的「40 条不重不漏」是对**两份清单**的陈述，不是对 88 条的陈述。

---

## 分类 OPX-1 · 治理条文 delta（3 条）

### FIX-001 — CRITICAL

- **location**：`tests/` 下 48 处 `torch.allclose(` 调用点（含 `tests/test_extraction.py:461,540` 两处 `atol=1e-12`）；`tests/` 中 0 处传 `rtol=`；另 3 处完全不给容差：`tests/test_extraction.py:566`、`tests/test_extraction_phase.py:241`、`tests/test_gating.py:45`；对照 `src/decompmoe/sphere.py:514`（全仓唯一显式 `rtol=0.0`）
- **artifact**：`tests/**`；`openspec/specs/governance/spec.md` req-gov-1；`.audit/DecompMoE-逐级review.md:40,214-218`
- **problem**：48 处 `allclose` 全部省略 `rtol`。`torch.allclose` 的隐式默认 `rtol=1e-05` 使绝对允许量随被比较张量的量级线性放大，因此这 48 条比较的通过条件中含有一个从未被任何人选择过的相对项。
- **analysis**：危害性质是「默认值危害」，与 F-08 的「阈值推导危害」是两条不同规则；审计报告把二者并称为「恰好从同一条缝漏过」不成立（详见 FIX-020）。严重性取决于被保护的量与阈值之比：在 `tests/test_extraction.py:461,540`（`atol=1e-12`）上，实测漂移 `1.1920928955078125e-07` 恰好落在默认 `rtol` 的放行区间内，故该处默认 `rtol` 直接决定测试是否失明；在量级为 1 附近的量上影响可忽略。本项与 CFL-005 相互制约：报告「全仓」的表述因 `src/decompmoe/sphere.py:514` 而字面为假，但 `tests/` 侧的 48/0 计数独立成立。
- **consequence**：阈值相对量级越小、默认 `rtol` 的放行区间越宽，测试的判别力越弱；`atol=1e-12` 级的断言在默认 `rtol` 下的实际容差比其名义值宽约 8 个数量级。
- **evidence**（测于 `@dde0e1d`）：本轮复算 —— `git show HEAD:tests/*.py` → `allclose(` 计 **49**、含 `rtol` 计 **0**；`src/decompmoe/sphere.py:514` 逐字为 `torch.allclose(norms, torch.ones_like(norms), atol=1e-6, rtol=0.0)`。B5-gates §4 B-1 记录三次关闭史：2026-09-04 spec-math-audit 判为 gold-standard、2026-10-03 记为 F-9 MEDIUM、2026-10-07 记为 F-01 CRITICAL；`.audit/wayfinder-opsx-code-review/lists/opsx-changes.md:2025-2027` 记录 owner 曾预先裁定修法并推迟，同时标注 F-9 阻塞归档前置条件。
>
> **D3 更正（2026-10-11）· 计数口径**：上文 evidence 行的「`allclose(` 计 **49**」是**文本 grep** 的结果，含 1 处**非调用点** —— `tests/test_extraction.py:510` 是散文行「through silently; the byte-exact \`torch.allclose(..., atol=1e-12)\`」。按 **AST 调用点**口径（`ast.Call` 且 `func` 渲染为 `torch.allclose` / `allclose`），`tests/` 实为 **48** 处；`rtol` 计数 **0** 不变。分布：`test_extraction_phase.py` 19、`test_extraction.py` 17、`test_gating.py` 3、`test_loss.py` 3、`test_sphere.py` 2、`test_experts.py` 2、`test_a3_contract_alignment.py` 1、`test_metrics.py` 1，合计 48。49 与 48 的差恰为 `:510` 一处，故「49」是**计数了提及而非计数了实体**。本条的 `location` / `problem` / `analysis` 三行已据此由 49 订正为 48。
>
> **D3 更正（2026-10-11）· 引用坐标**：上文原写 `lists/opsx-changes.md:2023-2027`，该写法使引用读作指向本文件自身，但本文件仅 **170 行**，不存在该区间；真实来源是**上一轮归档** `.audit/wayfinder-opsx-code-review/lists/opsx-changes.md`。该文件 `:2023` 逐字为「change 处理——F-9 修好之前补 F-8 是无效功。」（属 F-8 段，非预裁决），预裁决正文起于 **`:2025`**（「**用户已预先裁决 F-9 的修法**：float64 守护「机器精度恒等」，float32 另设一个可达容差。」）并延至 `:2027`。故区间亦由 `2023-2027` 收窄为 **`2025-2027`**。
>
> **D3 更正（2026-10-11）· 「完全不给容差」由 5 订正为 3**：见下方「本轮复核」①；该复核自身也有一处偏差，已在其后更正。
- **severity**：CRITICAL
- **status**：ledger 无 `status` 字段（88 条中 82 条如此；5 条 UNVERIFIABLE、1 条 RESOLVED_AT_HEAD 均不在本桶）。
- **crossrefs**：CFL-005 / CFL-010 / FIX-020 / FIX-003 / FIX-029
- **source_ledger**：A3, A4, A5, B4, B5a, B5

> **本轮复核（记为存目差异，不改动上文 ledger 原文）**：
> ① `tests/test_extraction_phase.py:107` 实际给了容差 —— `atol=1e-6` 落在续行 L108（`assert not torch.allclose(` 起于 L107）。本轮逐处扫描得到的「完全不给容差」集合为 **4** 处（`test_extraction.py:566,598`、`test_extraction_phase.py:241`、`test_gating.py:45`），与上文所列 5 处相差该 `:107`。
> ② `tests/test_extraction.py:510` 不是调用点，是散文行（`through silently; the byte-exact \`torch.allclose(..., atol=1e-12)\``）；同组的真实 `atol=1e-12` 调用点是 `:461` 与 `:540`。
>
> **D3 更正（2026-10-11）· 复核 ① 本身仍有偏差，故真值为 3 而非 4**：复核 ① 把 `tests/test_extraction.py:598` 列入「完全不给容差」，但该调用点**给了**容差 —— `:598` 起 `assert torch.allclose(`，续行 `:599` `torch.linalg.norm(grad, dim=-1)`、`:600` `torch.full((N_e,), 0.05)`、`:601` `atol=1e-7,`，AST 读出 `keywords=['atol']`。故「完全不给容差」的真值集合为 **3** 处：`tests/test_extraction.py:566`、`tests/test_extraction_phase.py:241`、`tests/test_gating.py:45`。两处更正叠加以才对得上：ledger 原记 5 → 复核 ① 记 4 → D3 实测 **3**。
---
- **HEAD 复验（ded0944）**：`CLOSED_BY_COMMIT` — 修复 commit `df4a1d2`。`tests/` 43 处比较调用、`src/` 1 处，无一省略 `rtol=`（AST 遍历，命令见 change `2026-10-15-audit-ledger-rebaseline-and-selfdefect-correction` 的 `evidence/reverify_opsx_changes.py`）；pin 时 `tests/` 为 48 处调用点全部违规。`df4a1d2` 另加 `lint_no_implicit_relative_tolerance.py` 作门禁。**本条数字须更正两处**：pin 时违规数为 48 而非「49 处全部省略」（`src/decompmoe/sphere.py:514` 本就带 `rtol=0.0`，在 `tests/` 口径之外）；速览表 `:15` 至今仍写「49 处」与「另 5 处记为无容差」，后者实测为 3 —— 见文末本轮复核登记。
- **修复 commit**：`df4a1d2`（经 `git log -S` 定位引入点，并以 `git merge-base --is-ancestor dde0e1d df4a1d2`（成立）与 `git log --oneline dde0e1d..HEAD | grep -c '^df4a1d2'`（=1）双向确认其落在 `dde0e1d..ded0944` 观测窗口内。**注意判据方向**：`git merge-base --is-ancestor df4a1d2 dde0e1d` 的成功含义相反 —— 它证明该 commit 早于 pin，即**不在**窗口内；FIX-034 的 `33f7cc9` 即属此类）。
### FIX-020 — MAJOR

- **location**：`openspec/specs/governance/spec.md` req-gov-1（占 L7–L65 共 59 行，其中 15 行即 25.4% 谈 `rel`/`abs`/`approx`；义务 3 在 `tests/test_sphere.py:112,113,157` 被行使，义务 7 在 `:512,563` 被行使）；全治理 spec 中 `allclose` / `isclose` / `rtol` 出现 0 次；`openspec/specs/` 下 `rtol` 字面 0 次
- **artifact**：`openspec/specs/governance/spec.md` req-gov-1
- **problem**：req-gov-1 把「阈值须由该 dtype 的 eps 与量的尺度推导」这条规则写成了逐案枚举的白名单（义务 3 的二分、义务 7 的 Monte-Carlo 5σ），而非一般义务；其形式为枚举，故 F-08 那类阈值推导缺陷落在枚举之外，F-01 那类默认值缺陷同样不在其中。
- **analysis**：治理层的真实状态是「有该规则但未一般化」，而非审计报告所称的「零规则」—— 这比报告的诊断精确一个层级。5 个 lint 中无一触碰 `rtol` / `allclose` / `finfo` / dtype eps / 噪声底（见 CTX-002）。req-gov-1 中 `abs=0` 的惰性被测量并陈述了 4 次，且该测量的框架（pytest 9.1.1 上 `abs=0` 恰为 0）本身是有效的，这一点报告未质疑。本项最薄弱处是义务 7 的 σ 推导要求与断言表达式不同处：散文满足、断言未满足 —— `tests/test_sphere.py:547` 的 docstring 记录了「`abs=1e-3` 度是推导出的 `5σ = 7.31e-5` 度的 13.7 倍」，而 `:512` 与 `:563` 的断言表达式里写的仍是裸 `abs=1e-3`。
- **consequence**：`rtol` / `allclose` / `finfo` / dtype eps / 噪声底五类主题在 5 个 lint 中零覆盖，故 FIX-001 与 FIX-029 两类缺陷都没有机械门禁可依赖。
- **evidence**（测于 `@dde0e1d`，并经 git blob 复核）：req-gov-1 占 59 行，15 行谈容差（L13:8, L17:9, L30:6, L57:6, L37/42/52/61 各 4）；req-gov-1 内 `allclose`/`isclose`/`rtol` 计 0 次；跨 `openspec/specs/` 的 `allclose|isclose|atol` 5 次命中全部是英文单词 `disclosed` 里的子串 `isclose`，`rtol` 0 字面。义务 3 与 7 的行使位置见 `tests/test_sphere.py:112,113,157` 与 `:512,563`；义务 7 的引用记于 `:500`，散文推导记于 `:547`。
- **severity**：MAJOR
- **status**：ledger 无 `status` 字段。
- **crossrefs**：FIX-001 / FIX-029 / FIX-033 / CTX-002
- **source_ledger**：A6, B3, B5

> **本轮复核**：governance spec 的 anchor 序列为 `:7 req-gov-1` → `:66 req-gov-2`，故 req-gov-1 块恰为 L7–L65（59 行），与上文一致。`tests/test_sphere.py` 抽查：`:112`/`:113`/`:157` 均为 `pytest.approx(..., abs=1e-6)`；`:512` 与 `:563` 均为裸 `abs=1e-3`；`:500` docstring 记 `5σ (req-gov-1 obligation 7)`；`:547` docstring 记 `13.7x the derived 5σ = 7.31e-5 deg`。全部与上文一致。

---
- **HEAD 复验（ded0944）**：`NARROWED`。**枚举一支已闭合，但不在本 Requirement**：`req-gov-1`（L7–L65）在 `dde0e1d` 与 `ded0944` 间逐字相同（`diff` 两 blob 无输出）；本条所称「无一般义务」应由 `df4a1d2` 新增的 **`req-gov-13`/`14`/`15`/`16`**（`governance/spec.md:662`/`:678`/`:694`/`:710`）承担，而非 req-gov-1 自身被一般化。**推导一支仍开，且更锋利**：`governance/spec.md:666` 末句明文写「A comparator whose relative term defaults to absent (an absolute-only form) **is not constrained by this Requirement**」——裸标量绝对阈值类被**显式豁免**，而那正是 FIX-029 所属的类。故本条是 FIX-029 的上游。
### FIX-041 — MINOR

- **location**：`openspec/specs/governance/spec.md` 的 Requirement 编号序列（req-gov-1…req-gov-8、req-gov-10、req-gov-11、req-gov-12）
- **artifact**：`openspec/specs/governance/spec.md`
- **problem**：`req-gov-9` 不存在，编号在 req-gov-8 与 req-gov-10 之间留下空档；`openspec/changes/**` 中有 20 处散文引用 `req-gov-9`（见 FIX-021）。
- **analysis**：空档本身可能是有意的（例如某条 Requirement 被撤回），但没有任何制品记录这一点，因此读者无法区分「编号保留」与「引用了从未定义的编号」。与 FIX-021 的耦合使后果具体化：20 处散文引向一个在本树无定义的 anchor id，且这些引用分散在已归档 change 的文本中。
- **consequence**：20 处散文引用悬空，指向一个在本树无定义的 anchor id；`#req-gov-9` 形式的锚点跳转无处可落。
- **evidence**（测于 `@dde0e1d`）：`openspec/specs/governance/spec.md` 共 11 个 Requirement（req-gov-1…8、10、11、12），无 `req-gov-9`；`openspec/changes/**` 散文普查得 `req-gov-9` × **20** 处引用，全部无活动锚点。
- **severity**：MINOR
- **status**：ledger 无 `status` 字段。
- **crossrefs**：FIX-021
- **source_ledger**：B2, B3

> **本轮复核**：governance spec 的 anchor 全序列为 `:7 req-gov-1`、`:66 req-gov-2`、`:100 req-gov-3`、`:160 req-gov-4`、`:191 req-gov-5`、`:241 req-gov-6`、`:335 req-gov-7`、`:369 req-gov-8`、`:408 req-gov-10`、`:494 req-gov-11`、`:544 req-gov-12` —— 共 11 个，`req-gov-9` 确认不存在，空档在 `:369` 与 `:408` 之间。与上文一致。

---


---

## 分类 OPX-2 · 数学条文 delta（4 条）
- **HEAD 复验（ded0944）**：`STILL_REPRODUCES`，且**恶化**。`req-gov-9` 的 anchor 在三个 spec 中仍为 0（pin 与 HEAD 均是）。本条记的「20 处散文引用」**在任何口径下均不可复现**：实测 pin / HEAD 为全文件 40 / 43、markdown 22 / 25、`openspec/specs/` 下 0 / 0；按 md 散文且排除 spec delta 与 `evidence/` 的最诚口径是 pin 22 → HEAD 23，另有 spec delta 2 处、`evidence/*.json`+`*.py` 18 处，合计 43。**爆炸半径有界**：全部落在 `openspec/changes/**`（几乎全在 `archive/**`），活 spec `openspec/specs/` 下为 0，故不触及真相源。
### FIX-006 — MAJOR

- **location**：`src/decompmoe/metrics.py:152-153`（全死时返回模块级哨兵 `_ZERO`）；`openspec/specs/wayfinder/spec.md:479`（req-20 SP_i 行的 `MUST NOT be reported as 0`）与 `:496-498`（Scenario「Dead-expert SP is undefined」，措辞为 `e.g. … or omitted` 的候选项）；`openspec/specs/decompmoe-skeleton/spec.md:573`（req-22 给出 `SP ∈ [−1,1]`）与 `:610-613`；`tests/test_metrics.py` 共 5 个 SP 测试（`:370,:382,:396,:412,:422`）
- **artifact**：`src/decompmoe/metrics.py`；`openspec/specs/wayfinder/spec.md`；`openspec/specs/decompmoe-skeleton/spec.md`；`tests/test_metrics.py`
- **problem**：全体专家皆死时 SP 返回 `0.0`，与一个合法的活测量 `SP = 0.0` 在位层面完全相同（`torch.equal` 为 `True`，两者 repr 同为 `'tensor(0.)'`）；唯一可区分点是对象身份 `live is _ZERO`，而那是哨兵的实现细节，任何日志、序列化或下游比较都区分不了。
- **analysis**：`MUST NOT` 确实存在于 spec，报告对内容的判定正确，但其引用形态有两处偏差：一是 `MUST NOT` 与同行的 `NaN` 候选措辞相隔 19 行而非同一行，且 `NaN` 出现在 `e.g.` 候选项而非强制位；二是 wayfinder req-20 未给 SP 的数值范围，`0.0` 落在 skeleton req-22 给出的 `[−1,1]` 内，故「0.0 违规」的路径并不直接成立。spec 侧另有一处空白：wayfinder/spec.md:496 的 Scenario 只规定单个死专家的行为，从未规定全体皆死时聚合 SP 的行为。测试侧未覆盖全死路径、`MUST NOT` 这条 Requirement 与 `C_t.numel()==0` 路径；`test_sp_range_containment` 结构上不可能抓到，因为 `0.0` 满足 `−1−1e-6 ≤ SP ≤ 1+1e-6`。诚实限定：20000 组随机活配置中落在 `|SP| ≤ 1e-8` 的有 0 组，故「不可区分」成立而「常见」不成立 —— 真实测量取到 `0.0` 需对抗式构造。
- **consequence**：「全死」与「活测量恰为 0」在输出层不可区分；spec 对全体皆死时聚合 SP 的行为无规定；测试对全死路径零覆盖。
- **evidence**（测于 `@dde0e1d`）：决定性构造 —— `d_c=2`，centroids `[[1,0],[0,1]]`，signatures `[[0.6,0.8],[−0.6,0.8],[0.8,0.6],[0.8,−0.6]]`，assignments `[0,0,1,1]`；两专家均存活（`‖T₀‖₁=‖T₁‖₁=2`），每 token 对齐度 `±0.6` 精确抵消（IEEE-754 保证 `0.6f + (−0.6f) == 0.0`），四个签名 `‖C_t‖` 精确为 `1.0`，`SP₀ = SP₁ = 0.0`。测试覆盖经全套插桩：5 次 SP 调用中全死 **0** 次。
- **severity**：MAJOR
- **status**：ledger 无 `status` 字段。
- **crossrefs**：ARC-005
- **source_ledger**：A3, B3

> **本轮复核**：`metrics.py:152-153` 逐字为 `if not per_expert_means:` / `    return _ZERO`；`wayfinder/spec.md:479` 为 SP_i 表行，`:496-498` 为该 Scenario 三行（`#### Scenario: Dead-expert SP is undefined` / `- **WHEN** …` / `- **THEN** … NOT as \`0.0\``）；`decompmoe-skeleton/spec.md:573` 含 `SP ∈ [-1, 1]`，`:610-613` 为 SP range bound Scenario。全部与上文一致。
---
- **HEAD 复验（ded0944）**：`CLOSED_BY_COMMIT` — 修复 commit `642d8e9`。`src/decompmoe/metrics.py` 全体专家皆死分支现返回 `torch.full((), float("nan"))`，docstring 明禁以 `0.0` 代替（`NaN` 落在声明值域之外，不与合法活测量相撞）。**位置已漂**：本条记的 `:152-153` 已失效，按符号（全死 SP 分支）定位。
- **修复 commit**：`642d8e9`（经 `git log -S` 定位引入点，并以 `git merge-base --is-ancestor dde0e1d 642d8e9`（成立）与 `git log --oneline dde0e1d..HEAD | grep -c '^642d8e9'`（=1）双向确认其落在 `dde0e1d..ded0944` 观测窗口内。**注意判据方向**：`git merge-base --is-ancestor 642d8e9 dde0e1d` 的成功含义相反 —— 它证明该 commit 早于 pin，即**不在**窗口内；FIX-034 的 `33f7cc9` 即属此类）。
### FIX-007 — MAJOR

- **location**：`openspec/specs/wayfinder/spec.md:778`（req-30「Phase 2 β Box Equality」同节内）
- **artifact**：`openspec/specs/wayfinder/spec.md` req-30；`.audit/DecompMoE-逐级review.md:224`
- **problem**：该行同时含三个缺陷：(a) 断言界 `‖∂logit/∂C‖₂ = β‖c‖₂` 必须在 `c ⟂ C` 处取到，而该范数与夹角无关，正交只是充分见证而非必要条件；(b) 给出的推导式 `∂logit/∂C = β · c / ‖C‖` 在 `‖C‖ = 2` 处给出 16 而 autograd 给出 32，即离球面即错；(c) 在 sigmoid 参数化下 `0.1 + 31.9σ(γ)` 对一切有限 `γ` 严格小于 32，故 32 是上确界而非最大值，`MUST be attained` 的措辞依坐标系而定。
- **analysis**：三个子缺陷在同一行、同一 Requirement 内，(a) 与 (c) 是机理与量词描述，(b) 是写法缺陷。(b) 在定义域内（`‖C‖ = 1`）恒等因而不显形，只有在离开球面时暴露，故它是潜伏型而非显性错误。报告同样把「在正交处取到」当作机理陈述并沿用，构成 report 侧与 spec 侧的同源表述（见 CFL-006 的同类归属问题）。同一行还引用 Req 7 的第二条界 `|∂logit/∂γ| ≤ 15.95` —— 该界实测正确（见 ARC-009 所引），故本项不涉及 γ 侧。
- **consequence**：(b) 为潜伏型，缺陷仅在离开球面时显形；测试侧对 `c_i` 零覆盖（`tests/` 中 10 处 `autograd.grad` 调用无一以 `c_i` 或质心为求导变量），故这三处均无守护。
- **evidence**（测于 `@dde0e1d`）：autograd 对 `β ∈ {0.1,1,16.05,32} × d_c ∈ {2,3,16,64}` 复算，`‖∂logit/∂C‖₂ = β‖c‖₂ = β` 在 0°–180° 每个角度都成立；`‖C‖=2` 处 autograd 给 `32.0` 而公式给 `16.0`；`β=32` 时环境范数处处为 32，但 float64 中需 `γ ≳ 36.7368` 处 `σ` 饱和到 1.0 才取到。`tests/` 中 10 处 `autograd.grad` 调用无一以 `c_i` 或质心为求导变量，故 `c_i` 侧零覆盖。
- **severity**：MAJOR
- **status**：ledger 无 `status` 字段。
- **crossrefs**：CFL-006
- **source_ledger**：A2, B3

> **本轮复核**：`wayfinder/spec.md` 的 anchor 序列为 … `:774 <a id="req-30">` → `:792 <a id="req-31">`，故 L778 确在 req-30 块内；L778 逐字以 `The bound \`‖∂logit/∂C‖₂ ≤ β_max = 32\` in Req 7 MUST be attained (not merely bounded above) at the worst-case configuration: \`β = β_max = 32\`, \`‖C‖₂ = 1\`, \`‖c‖₂ = 1\`, \`c ⟂ C\`.` 起首。
---
- **HEAD 复验（ded0944）**：`CLOSED_BY_COMMIT` — 修复 commit `c568803`。req-30 三处缺陷逐项落实：见证条件降为「`c ⟂ C` is one WITNESS, not a necessary condition」；离球面式点名 `∂logit/∂C = β · c / ‖C‖` **is WRONG off the sphere**（并给出 `‖C‖ = 2` 处返回一半的反例）；上确界措辞改为「**supremum over the closed range of `β`, not a value attained by any finite `γ`**」（引文逐字，含粗体标记）并配专有 Scenario。supersede 归属记于该 Requirement 的 `**Source:**`（`2026-10-14-opx2-…` design.md Decision D-3）。**测试侧使矛盾得以幸存的载体亦已闭合**：`ded0944` 的 F1 把 `test_grad_C_bound` 的内联复述改为调用实现。**位置已漂**：本条记的 `:778` 现为 `:798`。
- **修复 commit**：`c568803`（经 `git log -S` 定位引入点，并以 `git merge-base --is-ancestor dde0e1d c568803`（成立）与 `git log --oneline dde0e1d..HEAD | grep -c '^c568803'`（=1）双向确认其落在 `dde0e1d..ded0944` 观测窗口内。**注意判据方向**：`git merge-base --is-ancestor c568803 dde0e1d` 的成功含义相反 —— 它证明该 commit 早于 pin，即**不在**窗口内；FIX-034 的 `33f7cc9` 即属此类）。
### FIX-034 — MINOR

- **location**：`openspec/specs/wayfinder/spec.md:263`（req-11，`θ̂ ≤ G⁻¹((1/N_e)·Σ_i A_i) = G⁻¹(1/N_e) = canonical_voronoi_angle(N_e, d_c)`）；`openspec/specs/decompmoe-skeleton/spec.md:115`（req-6 同一不等式）、`:156`（`d_c=2` 时 Jensen 退化为等式的 caveat）
- **artifact**：`openspec/specs/wayfinder/spec.md` req-11；`openspec/specs/decompmoe-skeleton/spec.md` req-6
- **problem**：该不等式写的是估计量 `Â`，却未在任何一份 spec 中说明 `A_i` 是带种子的 Monte-Carlo 估计；因此它仅对真面积精确，对估计量只是一个关于偏差的陈述。
- **analysis**：严格性本身成立且已被双路建立：`(G⁻¹)″ = −G″/(G′)³` 在每个采样面积处为负，且凹性在 `G⁻¹(0) = 0` 处存活 —— `G′(θ) = sin^{d_c−2}θ/B → 0` 使 `G⁻¹` 在原点有垂直切线，但无穷左导数与凹性相容，局部展开 `G⁻¹(y) ~ ((d_c−1)·B·y)^{1/(d_c−1)}` 的指数 `1/(d_c−1) ≤ 1/2 < 1` 为凹幂律，故 Jensen 在闭区间 `[0,½]` 上两端均适用，含零面积胞。概率前提 `∀i: A_i < 0.5` 已写入并镜像于 `src/decompmoe/sphere.py:415` 与 `:440`，且推导全程无 cap-measure 步骤。`d_c = 2` 的退化 caveat 已在 skeleton spec 显式声明。故本项是欠规范而非错误：唯一缺口是估计量性质未与不等式同处。
- **consequence**：读者若不另行查阅 `A_i` 的来源，会把一条关于偏差的陈述读成关于真面积的等式；严格性链条本身不受影响。
- **evidence**（测于 `@dde0e1d`）：`d_c=16` 下 `(0.01, 1.00]` 上 `G″` 最小值 `2.127e-64 > 0`；`(G⁻¹)″` 在每个采样面积处为负；`y = 1e-12` 处 `G⁻¹` 实测 `1.854998e-01` vs 渐近 `1.846253e-01`；另一端 `y = ½` 处 `G⁻¹′ = B(7.5,½) = 0.658077758002940` 有限；`θ̂` 在 `wayfinder/` 下 0 出现，引入于 `wayfinder/spec.md:263` 与 `skeleton/spec.md:115`。
- **severity**：MINOR
- **status**：ledger 无 `status` 字段。
- **crossrefs**：CTX-001
- **source_ledger**：A2, B3

> **本轮复核**：`wayfinder/spec.md:263` 为 `canonical_voronoi_angle(...) MUST return this closed-form value (computed via bisection ...` 起首的 API 行（其下即该不等式）；`skeleton/spec.md:115` 为同一 API 的 `SHALL provide` 行，`:156` 为 `- **AND** the one-sidedness bound ... is NOT a theorem in this degenerate case` 的 caveat 行。均与上文一致。
>
> **本轮复核（2026-10-12）· problem 段的记述与被引文本相反，且一处坐标偏差**：上文 problem 段称「`A_i` 是带种子的 Monte-Carlo 估计……**未在任何一份 spec 中说明**」，而被引的 `openspec/specs/decompmoe-skeleton/spec.md:115` 行内恰恰写明该说明：「`A_i` MUST be estimated by seeded Monte-Carlo over `VORONOI_AREA_SAMPLES` uniform probes on `S^{d_c − 1}`, each assigned to its `argmax` site, with the sample count and the seed fixed as module constants (`1_000_000` and `20260929`) so the returned value is deterministic.」原记「未在任何一份 spec 中说明」，现记「该说明就在上文所引的 skeleton spec 同一行内」；上文按存目原样保留该 problem 表述与 severity（问题是否仍成立需另行判断，本节只登记引用层的偏差）。另：上文 analysis 段称概率前提 `∀i: A_i < 0.5` 已镜像于 `src/decompmoe/sphere.py:415` 与 `:440`，实测 `:415` 为 `θ̂   = (1/N_e) · Σ_i G⁻¹(A_i)             where G = \`_cap_area\``、`:440` 为 `θ̂ = (1/N_e) Σ G⁻¹(A_i) ≤ G⁻¹((1/N_e) Σ A_i) = G⁻¹(1/N_e) = canonical` 这一 Jensen 推导行；字面前提 `∀i: A_i < 0.5` 在 **`:438`**，逐字为 `smaller than a hemisphere — \`∀i: A_i < 0.5\`. Then`。原记 `sphere.py:415` 与 `:440`，现记 `sphere.py:438`（前提行）与 `:440`（Jensen 推导行）；上文按存目原样保留 `:415`。
---
- **HEAD 复验（ded0944）**：`ENTRY_MISSTATED`。**本条的 problem 段与被引文本相反，且该相反已由本条目自己的「本轮复核（2026-10-12）」段落登记在案**（见上，处置写的是「问题是否仍成立需另行判断」）。具体：problem 段称 `A_i` 的「带种子 MC 估计」性质「未在任何一份 spec 中说明」，而本条 location 所引的 `openspec/specs/decompmoe-skeleton/spec.md:115` 行内逐字写着「`A_i` MUST be estimated by **seeded** Monte-Carlo over `VORONOI_AREA_SAMPLES` uniform probes … with the sample count and **the seed** fixed as module constants (`1_000_000` and `20260929`)」。无可指名的修复 commit：`dde0e1d..ded0944` 窗口内 `wayfinder/spec.md` 仅被 `c568803` 触及（改的是 req-30），req-11:263 在 pin 与 HEAD 逐字相同。故本条**不设**该字段（`design.md` D-1 规定 `ENTRY_MISSTATED` 不带修复 commit 列）。另记两处坐标/记述漂移：problem 段的主语符号写作 `Â`，而 `openspec/specs/` 下该符号 0 次出现（spec 写的是 `θ̂`）。**本条的 severity 随 problem 段的证伪而失去支撑，但按存目约定原文保留**，其重估属后续裁定。
### FIX-042 — MINOR

- **location**：`openspec/specs/wayfinder/spec.md` req-34（@HEAD L853，缺顶格 `**Source:**` 字段）；`scripts/lint_no_source_field_drift.py:475-498`（`SOURCE_EXEMPTIONS` 登记表，规模 20 = skeleton 19 + wayfinder 1）；`openspec/specs/decompmoe-skeleton/spec.md`（23 个 Requirement 中仅 4 个有 Source 字段，19 个缺）
- **artifact**：`openspec/specs/wayfinder/spec.md`；`openspec/specs/decompmoe-skeleton/spec.md`；`scripts/lint_no_source_field_drift.py`
- **problem**：governance 11/11 有 Source 字段，wayfinder 35/36（req-34 缺），decompmoe-skeleton 4/23（19 个缺）；20 条 grandfathered 豁免集中在 skeleton（19）与 wayfinder（1）。
- **analysis**：本项本身不构成缺陷 —— 登记表的存在正是 req-gov-11 规定的机制，且该 lint 自身治理完备：已补字段、Requirement 消失、指向无 spec 的 capability 的条目均报 stale `SOURCE_EXEMPTIONS entry`，故登记表无法静默增生。记录本项是因为 20/70 的豁免比例是归档需要知道的当前状态：`decompmoe-skeleton` 的绝大多数 Requirement 没有可追溯的设计起源反链，因此该 capability 的谱系完整性低于另两份。
- **consequence**：三份 capability 的谱系完整性不均 —— `decompmoe-skeleton` 19/23 条 Requirement 无设计起源反链，读者无法从 spec 反查到 ticket。
- **evidence**（测于 `@dde0e1d`）：Source 字段计数 wayfinder 35/36（req-34 缺）、decompmoe-skeleton 4/23、governance 11/11；`SOURCE_EXEMPTIONS` 位于 `scripts/lint_no_source_field_drift.py:475-498`，规模 **20**（skeleton `req-1…11,13…17,19,20,22` 共 19 条 + wayfinder `req-34`）；`git show HEAD:scripts/lint_no_source_field_drift.py` 的 body 切片按 match 结束偏移实现。三个 Source lint 均 exit 0，独立印证计数。
- **severity**：MINOR
- **status**：ledger 无 `status` 字段。
- **crossrefs**：FIX-021
- **source_ledger**：B3

> **本轮复核**：`wayfinder/spec.md` 的 req-34 anchor 在 `:851 <a id="req-34"></a>`，标题在 `:853 ### Requirement: Source Field Format Invariant for OpenSpec Specs`，其正文（L855 起）通篇无顶格 `**Source:**` 字段 —— 与上文一致。`SOURCE_EXEMPTIONS` 定义确在 `scripts/lint_no_source_field_drift.py:475` 起、`:497` 收尾（`:498` 为 `)`），逐条数得 skeleton 19 条（`req-1…11,13…17,19,20,22`）+ wayfinder 1 条（`req-34`）= **20**，与上文一致。

## 分类 OPX-3 · 变更对象未定位（1 条）
- **HEAD 复验（ded0944）**：`STILL_REPRODUCES`。`scripts/lint_no_source_field_drift.py` 的 `SOURCE_EXEMPTIONS` 仍为 20 条（`decompmoe-skeleton` 19 + `wayfinder` 1），分子未变；分母已由 pin 时的 70 变为 **74**（`governance` 由 11 增至 15，另两个 capability 未变），故本条的比值应记作 **20/74**。门禁侧报 `PASS anchor coverage (74 anchor(s) across 3 capabilit(ies))`，即缺 `**Source:**` 的这 20 条属登记在册的豁免，不是漏检。
### FIX-029 — MAJOR

- **location**：`tests/test_metrics.py::test_mci_centered_covariance_upper_endpoint_unreachable`（审计报告 F-08 所指；ledger 未给 `file:line`，本轮按 artifact + 符号补正为 `:135`，阈值字面量在 `:161` 与 `:166`）。同一构造在 `d_c=16` 上绿（`eigvals[0] = −7.5e-09`）、`d_c=64` 上红（`+1.1e-08`）——本条原文把两个数值对调，见下方 evidence 的更正。该 `1e-10` 阈值在 `src/` 中无可执行字面量。
  > **ledger 未给出 `file:line`**，故此处按 artifact + 符号描述定位，未做行号引用。
- **artifact**：`.audit/DecompMoE-逐级review.md`（§4.3 F-08）
- **problem**：命题本身为真且无争议 —— `|T| = d_c` 时 `M_centered` 奇异、`λ_min` 精确为 0，故 `MCI_centered = (d_c−1)/d_c < 1` 严格。失效的是**定阈机制**而非命题：`1e-10` 比该尺度的 float32 舍入残差低约两个数量级，按绝对阈值数秩不可判定；且 `:166` 是**单边**断言（`−0.5` 亦满足 `x < 1e-10`）。把同一构造从 `d_c=16` 换到 `d_c=64` 时残差符号翻转，测试由绿转红；`d_c=16` 的绿是合法见证（残差 `−7.5e-09` 对 `‖M‖₂ = 1/16`）。
- **analysis**：这是 F-08 的核心性质，也是它与 F-01（`rtol` 默认值）不能合并的原因：F-01 的阈值是无人选择的默认值，F-08 的阈值是被刻意写下、且低于 float32 噪声底、但未给出推导的那个值。共同根因是无义务把阈值从该 dtype 的 eps 与量的尺度推导出来，`rtol` 默认只是它的一个实例（见 FIX-020）。本项的 flakiness 无需复现偶然失败即可证明 —— 同一构造在不同 `d_c` 上给出相反结论，其决定因素是残差符号而非命题真伪。
- **consequence**：只有 `d_c=64` 的红不可解释（既不能读作命题为真，也不能读作命题为假）；`d_c=16` 的绿有合法见证。对其他测试的判别力无影响 —— `:174`（`pytest.approx((d_c−1)/d_c, abs=1e-6)`）与 `:177`（`< 1.0`）以尺度良好的阈值独立守护同一命题。`1e-10` 这一阈值是**两处可执行字面量**（`:161`、`:166`），不是「只活在散文里」；`src/` 中零出现这一半成立。（原文末句以 FIX-023 类比，该类比不成立：FIX-023 不在本条 `crossrefs`，且属另一份清单的 DIR-4，对象是 `wayfinder/tickets/A6b-1.md` 的 `(historical` 缺标注，artifact 与缺陷类别均不同。）
- **evidence**（原测于 `@dde0e1d`，F-08 强化复测；**数值归属经本轮更正**）：同一构造 `d_c=16` 绿、`d_c=64` 红 —— `eigvals[0] = −7.5e-09`（16，绿）vs `+1.1e-08`（64，红）。**原文把两者对调**：幅值抄对了、归属互换，按字面读会得出与自身标签相反的结论（`+1.1e-08` 超阈应为红，`−7.5e-09` 未超阈应为绿）。更正值由 `evidence/reverify_fix029.py` 在 `ded0944` / torch `2.12.1+cu130` 重跑生成，覆盖 `d_c ∈ {8,16,32,64}`，脚本逐字输出（可直接 `grep` 比对，ASCII 减号）：`-7.450581e-09` / `-7.450581e-09` / `-2.001177e-18` / `+1.117587e-08`。本条正文其余处沿用 pin 时的 2 位有效数字写法（`-7.5e-09` / `+1.1e-08`），二者为同一数。`1e-10` 字面量在 `src/` 中零出现（`grep -rn '1e-10' src/` 退出 1）。另注：`tests/test_sphere.py:988-989` 另有一对 `1e-10`，但那对阈值已被 `governance/spec.md:57` 明文祝福（versine 6 位有效数字），与本条同名异义。
- **severity**：MAJOR
- **status**：ledger 无 `status` 字段。
- **crossrefs**：FIX-001 / FIX-020 / **FIX-029 ↔ FIX-020**（本条是 FIX-020 的下游：`governance/spec.md:666` 对 absolute-only 形式的显式豁免，正是本条阈值得以不受约束的机制）
- **source_ledger**：A5, A6
- **HEAD 复验（ded0944）**：`STILL_REPRODUCES`。阈值机制缺陷未修：`tests/test_metrics.py:161` 与 `:166` 的 `1e-10` 逐字未变（`git log dde0e1d..HEAD -- tests/test_metrics.py` 显示该文件有多个 commit，但这两个字面量未变）。需要注意的是，`df4a1d2` 新增的 `lint_no_implicit_relative_tolerance.py` **管不到本条**：它枚举的是 `torch.allclose` / `isclose` / `assert_close` 一族**带 rtol 参数**的比较函数，裸标量比较不在其覆盖内。这正是 FIX-020 在 `governance/spec.md:666` 留下的缺口的具体形状。

---


---
---

## 附：本文件的取数与自检
- **取数**：`_work3/c1/classified.json` → `items`（88 条）按 `bucket == 'opsx-change'` 过滤，得 **8 条**；`FIX-033` 不在其中（HEAD 复验后归 `archive-only`）。
- **severity 分布**：CRITICAL 1（FIX-001）、MAJOR 4（FIX-006 / FIX-007 / FIX-020 / FIX-029）、MINOR 3（FIX-034 / FIX-041 / FIX-042）。
- **status 分布**：8 条均无 `status` 字段（ledger 全局：NO_STATUS_FIELD 82 / UNVERIFIABLE 5 / RESOLVED_AT_HEAD 1，后 6 条均不属本桶）。
- **行号复核**：本轮对 8 条中的 file:line 引用逐条核对，除 `FIX-001` 记有 `:107` 一处偏差（见该条末「本轮复核」）外，其余均与 HEAD 快照一致；`FIX-029` 的 ledger 本身未给行号，已按 artifact + 符号描述。

---

## 附：本文件的措辞自检

> 本节与 `lists/direct-fixes.md` 的同名附录对称。两份清单此前**只有 direct-fixes 一侧有措辞自检**，opsx-changes 一侧没有 —— 于是「无方案泄漏」这一性质在本文件上从未被检验过，只是被默认。本节补上，使两份清单在该性质上具有可比的证据。

- **扫描范围**：**本文件正文**（头部注释 + 速览 + 分类节 + 8 条条目，即本附录之前全部 **18,933** 字符 / **212** 行）。**边界规则在此明示**：取至行首为 `## 附：` 的那一行的**行首**为止、不含该行 —— 与 `_work3/d3/leak_scan.py:4` 自述的 scope（"up to and excluding its own `## 附：` appendix"）及扫描器实际行为一致。不扫本附录自身 —— 附录按要求逐条列出模式名，模式名本身必然自命中。
>
> **本字符数写在附录内，故更新它不会使该数自我失效** —— 这正是附录被排除在扫描边界之外的用途。历史值：**19,575**（本附录上一段写下时的「归口分组」版，两小时后被「分类」重构取代）、**17,305**（归口一节加入前）、**17,317**（更早一版，取的边界规则不同，见本附录末条）、24,602（初记，对不上任何口径）。规则 A / B 之分与 12 字符成因的结论**均不因本次重构而改变** —— 那两个数是同一时刻同一文件上的差，与内容增删无关。
- **主模式集**（13 类，与 direct-fixes 同）：`should be` / `should change` / `fix by` / `replace with` / `add rtol` / `use NaN` / `建议` / `改为` / `修改为` / `修复` / `应当` / `推荐` / `patch`。

| 模式 | 正文命中 |
|---|---|
| `should be` / `should change` / `fix by` / `replace with` / `add rtol` / `use NaN` | 各 **0** |
| `建议` / `修改为` / `应当` / `推荐` / `patch` | 各 **0** |
| `改为` | **2** |
| `修复` | **1** |

- **逐处归类（3 处全部非泄漏）**：

| 位置 | 逐字 | 归类 |
|---|---|---|
| L6 | 「这是**已定位问题的存目**，不是修复方案表。……因此全文不给出改法、目标值、优先级或处理顺序。」 | 本文件的**性质声明**，逐字列举被排除的类别（「修复方案表」正是它声明自己不是的东西）。非处置建议。 |
| FIX-001 的 D3 更正注 | 「本条的 `location` / `problem` / `analysis` 三行已据此**由 49 改为 48**」 | 对**本归档自身计数**的更正。「改为」的对象是本文件此前的三行数字，不是 `src/` 或 `tests/` 的任何代码、测试或 spec。 |
| FIX-001 的 D3 更正注 | 「「完全不给容差」**由 5 改为 3**」 | 同上，对本归档自身计数（5 → 3）的更正。 |

- **相邻措辞扫描**（同 direct-fixes 的 11 类绕过模式）：`应当改为` / `建议改` / `应改` / `需改` / `改成` / `更正为` / `统一为` / `目标值` / `优先` / `先改` / `推荐使用` —— 命中 **2** 处，**同属 L6 那一行**（`目标值` 1、`优先` 1），均为上述性质声明的组成部分。

- **分类计数**：(a) 引用既有制品原文 **5** 处（机械判据：引文在某个受追踪制品中逐字出现即计入；其中「引用制品自身的**规范性祈使措辞**」子集为 **1** 处 —— FIX-001 的 `location` 逐字引 `src/decompmoe/sphere.py:514` 的 `torch.allclose(norms, torch.ones_like(norms), atol=1e-6, rtol=0.0)`，已对 `git show dde0e1d:src/decompmoe/sphere.py:514` 逐字核对一致；该引是本条全部证据的锚点，删之则证据不可复核）；(b) 本文件自身的处置建议 **0** 处。

- **结论**：(b) 类为 **0**，本文件在其正文范围内不含处置建议、不含替换值、不含优先级或处理顺序。(a) 类的 1 处为既有制品原文引用，按 direct-fixes 附录所用的同一判据（引文归属于被引制品、本文件只转述）归为非泄漏。

> **D5 复扫（2026-10-12）· 本附录两处数字已过时，(b) 仍为 0**：D5 轮对本文件正文（FIX-034 条）补入一处「本轮复核」注记后重跑同一判据（脚本 `_work3/d5/leak_scan.py`，即 D3 的 `leak_scan.py` 原样副本），正文实测 **174 行 / 17,305 字符**。13 主模式 + 11 绕过模式合计命中 **3** 处，**全部在 L6 那一行**（`修复` / `目标值` / `优先`），与上表逐行归类的第 (i) 条同源。
>
> 与本附录原记的差异有两处，均记在此处而不回改上表：原记 `改为` 正文命中 **2** 处（FIX-001 的两条 D3 更正注「由 49 改为 48」/「由 5 改为 3」），现记 **0** 处 —— 那两条注记在本附录写下之后已按 D3 的记法订正为「由 … **订正为** …」，故 `改为` 不再命中，原表两行归类随之失去对象；原记 (a) = **5** 处，现记 **7** 处（机械判据不变，即引文在某个受追踪制品中逐字出现即计入），增量来自 D5 新增注记中对 `openspec/specs/decompmoe-skeleton/spec.md:115` 的长段逐字引用。**(b) 类仍为 0** —— D5 未在本文件引入任何处置建议、替换值或优先级。
>
> **本附录字符数的成因（已查明，订正）**：原文此处记「三者互不相等、成因未查」。实测结论：**三个受口径约束的数字分属两套边界规则，另有一个对不上任何口径的数字。** 规则 **A** = 取至行首 `## 附：` 那一行的行首为止、不含该行（`_work3/d3/leak_scan.py:4` 自述的 scope，亦为扫描器实际执行者）；规则 **B** = 取至该标题行内 `自检` 二字之前为止。

> | 数字 | 出处 | 口径 | 成因 |
> |---|---|---|---|
> | **24,602** | 本附录原记 | —— | **对不上任何口径**：全文去掉所有空白仅 18,032 字符 |
> | 16,301 | D3 `verification.md` | A | D3 两处数字订正写入**前**的状态 |
> | **17,305** | D5 复扫 / 本次复跑 | A | 规则 A 下的当前实测，两次独立运行复现同值 |
> | ~~17,317~~ | 上一版本误标为「当前实测」 | B | 规则 B 下的当前实测；与上一行**同时测得**，差 12 字符 |

> **⚠ 上一版本所写「差 12 字符即 D5 在自测之后又补入的内容」经复测证伪。** 那 12 字符恰为附录标题自身的行内前缀：标题全行为 `## 附：本文件的取数与自检`，`自检` 位于行内偏移 **+12**。在当前文件上**同一时刻**同时测得 A = 17,305、B = 17,317 —— 两值之差**完全由边界规则决定，与有无内容增删无关**。真正的内容增量是 16,301 → 17,305 的 **+1,004** 字符（D3 的两处数字订正 + D5 的注记），且该两值**同属规则 A**，彼此可比。
>
> 连带订正：本附录「扫描范围」一行原记 24,602，上一版本订正为 17,317 —— 该值与扫描器实际边界及「不扫本附录自身」的自述相矛盾（17,317 会把附录标题行的前 12 字符算入正文）。现订正为 **17,305**。

---

> **⚠ 以下两段已被本段整体取代（2026-10-13 晚）· 「归口分组」已重构为「分类」**：本文件在数小时内先后存在两个版本的第二轴。第一版是跨两份清单**共享**的 `A`–`G` 归口组；第二版改为**本清单自成一册**的 `OPX-1`–`OPX-3` 分类。下文先记第一版，再记第二版（终态），以免「不静默订正」的纪律被绕过。
>
> **第一版（已被取代）· 归口分组**：正文新增「归口分组（第二轴：问题共性）」一节（速览表增列 `归口`），实测正文 **206 行 / 19,575 字符**（规则 A 边界）。PASS 1 原始命中 **4**（PRIMARY 1 / BYPASS 3），(a) = **7**，(b) = **0**。
>
> **第二版（终态）· 分类**：本清单改为**自成一册**的 `OPX-1` / `OPX-2` / `OPX-3` 三类，条目按类**重排**（分类为主键，severity 降为字段），速览表改为 `ref | 分类 | severity | location | 问题一句话` 五列。实测：
>
> | 项 | 值 |
> |---|---|
> | 正文规模（规则 A 边界） | **212 行 / 18,933 字符** |
> | 分类 | `OPX-1` 治理条文 delta **3** / `OPX-2` 数学条文 delta **4** / `OPX-3` 变更对象未定位 **1** = **8** |
> | PASS 1 原始命中（13 PRIMARY + 11 BYPASS） | **6**（PRIMARY **1** / BYPASS **5**） |
> | ├ PRIMARY 13 类命中 | **1** —— L6 `修复`（「不是**修复**方案表」，性质声明） |
> | └ BYPASS 11 类命中 | **5** —— L6 `目标值` / L6 `优先`（头部 L6 免责声明）+ **L31 `改成` / `目标值` / `优先`**（分类节的排除声明） |
> | PASS 2 (a) 逐字引用既有制品 | **7**（两版同值，未变） |
> | **(b) 本文件自身的处置建议** | **0** |
>
> **为什么 PASS 1 由 4 涨到 6 而 (b) 不变**：增量全在分类节首句「**不回答**：怎么改、改成什么值、先做哪条」这一句**排除声明**上 —— 它逐字列举了被排除的类别，因而自命中 `改成` / `目标值` / `优先` 三词。声明「本文件不做这些事」与「本文件做这些事」在这套模式表下不可区分，只能逐处人工裁定；裁定结果为**排除声明**，故 (b) 保持 **0**。这也说明 PASS 1 的计数**不能**单独作为泄漏指标，必须与裁定一同引用。
>
> **选词说明**：分类节一律用「分类 / 类 / 落点」，不用「建议」。理由不是「建议」一词本身有罪，而是**「分类」精确描述了该节做的事**（指派归属），而「建议」容易被读成提出处置 —— 措辞与实际行为一致，比事后辩解更可靠。
>
> **本附录上方 L225–238 的逐模式命中表与三处归类按留痕纪律不回改**，其与终态的差异记于此。第一版「归口」的分法（门禁工具失效 / 测试判别力 / 数学语义 / 引用完整性 / 审计制品自陈 / ticket 与 Source 治理）已被 `OPX-*` 取代，理由是它**跨两份清单共享命名空间**，导致读本文件的人必须打开另一份文件才能看全一类 —— 这与「两份清单不得混淆」相悖。

---

## 附：本轮 HEAD 复验登记（`ded0944`，2026-10-14）

> 本节由 change `2026-10-15-audit-ledger-rebaseline-and-selfdefect-correction` 写入，记录该 change 对本桶 8 条在 `dde0e1d..ded0944` 窗口内的复验结果。复验口径、逐条命令与输出见该 change 的 `evidence/reverify/`；本节只做汇总与留痕，不重复证据。

### 取值分布

| 取值 | 条数 | ref |
|---|---|---|
| `CLOSED_BY_COMMIT` | **3** | FIX-001（`df4a1d2`）/ FIX-006（`642d8e9`）/ FIX-007（`c568803`） |
| `NARROWED` | **1** | FIX-020 |
| `ENTRY_MISSTATED` | **1** | FIX-034 |
| `STILL_REPRODUCES` | **3** | FIX-029 / FIX-041 / FIX-042 |

合计 **8** 条，与 `classified.json` 的 `bucket == opsx-change` 分母相等（核验命令见该 change 的 `evidence/baseline_buckets.py`）。台账在本次登记前对这 8 条**全无存活裁定**（`:216` 自述「8 条均无 `status` 字段」），其中 **4** 条的缺陷在 pin 时已被 pin 之后的 commit 闭合而台账不知。

### 坐标漂移登记（原坐标一律不回改，只记当前位置）

| ref | 本条原记坐标 | `ded0944` 实况 |
|---|---|---|
| FIX-001 | `tests/` 49 处调用点 | `tests/` 43 处；pin 时为 48 处（`src/decompmoe/sphere.py:514` 带 `rtol=0.0`，本就在 `tests/` 口径外） |
| FIX-006 | `src/decompmoe/metrics.py:152-153` | 该行号已失效，按符号（全死 SP 分支）定位 |
| FIX-007 | `openspec/specs/wayfinder/spec.md:778` | req-30 anchor 现于 `:798` |
| FIX-034 | `wayfinder/spec.md:263` + `skeleton/spec.md:115` | `:263` 现以 `canonical_voronoi_angle(...) MUST return` 起首，不等式在其下 |
| FIX-041 | `req-gov-9` 悬空引用 20 处 | 20 在任何口径下均不可复现；见该条 `HEAD 复验` 字段的分口径实测 |
| FIX-042 | Source 豁免 20/70 | 分子 20 未变；分母已由 70 变为 74（`governance` 由 11 增至 15） |

### 速览表遗留

上方速览表 `:15` 的 FIX-001 行仍写「`tests/` 49 处 `torch.allclose(`（另 5 处记为无容差）」与「49 处 `allclose` 全部省略 `rtol`」。这两个数字与 D3 已订正的正文不一致：实测违规为 **48**（不是 49），「无容差」为 **3** 处（不是 5）。按存目约定速览表不回改，在此登记；两处差异的成因是 D3 的复订只改了 `location`/`problem`/`analysis` 三行，未及速览表。

### 本次登记自身的方法学留痕

复验与写回过程中出现 **7** 次「机器输出被读成它并未回答的问题」的误判：（1）`grep` 正则排除了 `ARC-002` 与两个中文小节标题；（2）全文件首个匹配取到了另一个测试的同名字面量；（3）在被截断的行区间内找词；（4）`git log -S` 把「谁引入」读作「谁闭合」；（5）义务提取正则丢掉不粗体的条目；（6）`git merge-base --is-ancestor <sha> dde0e1d` 的退出码被读反 —— 退出 0 意为 `<sha>` **早于** pin（即不在观测窗口内），却被当作「在窗口内」的证明写进了本节 3 个 `修复 commit` 字段；（7）凭记忆转述 spec 引文时丢掉了原文的 `**` 粗体标记，肉眼逐字读无差别，机械 `q in spec` 判据直接否证。**已污染落盘制品者三处**（FIX-020 的 obligations 行、FIX-034 的 commit 归因、本节 3 个字段的判据命令方向），全部当场更正；第 7 次的裁定与取证记在该 change 的 `evidence/leak_scan_after.md` §2–§3。其余三处未及落盘。第 6 次与前三次同源：**先跑命令，再把输出按自己需要的方向解释**，而不问这条命令实际回答的是哪个问题。该类失效在 `07-verdict-taxonomy.md` §6 未被覆盖（§6 管的是「同一个量在不同口径下得到不同的正数」，不管「得到 0 或偏小的正数后宣称制品里没有」）。可执行的两条规则见 `2026-10-15-audit-ledger-rebaseline-and-selfdefect-correction/design.md` D-6。

### leak_scan 复扫

本节与上方 `HEAD 复验` 字段写入后，PASS 1 原始命中由 6 涨至 16（`opsx-changes.md` 一侧）。全部 10 处增量的逐条归类见该 change 的 `evidence/leak_scan_after.md`；**结论：(b) 类（本文件自身的处置建议）仍为 0**。

---

## 附：D-deep 复测登记（`a26c558`，2026-10-15）

> 本节由 D-deep 轮追加，落在 ledger 存目之外，**不进入**本文件的 8 条计数（口径同上方「本节明确不覆盖的范围」）。它记一条 **spec 级** 复测更正，被更正的对象是**另一份清单**的条目：`lists/direct-fixes.md` 的 `FIX-013`。
>
> **两处基线须分开读**：本文件头部记录的测量基线是 `ded0944`；本节实测于**更晚**的 `a26c55866a5a54badeff744007070a7fb8384f64`（分支 `dev`）。两者不可互相代入。
>
> **本节的内容纪律与本文件正文不同，且是有意的**：正文 L6 声明「不给出改法、目标值、优先级或处理顺序」。本节是**变更登记**而非存目，故逐条记录候选处置及其裁定、代价与不确定性 —— 否则该变更会被下一轮重新盲议。凡本节的处置性内容一律以 `候选处置` / `代价` / `推荐` 显式标名，不与正文的「问题存目」混读。本节亦落在 `## 附：` 之后，故在 leak_scan 的扫描边界（取至首个 `## 附：` 行首）之外。

### OPX-4 — spec 级复测更正：`FIX-013` 的**定量**指控以错误分母成立，其**定性**指控仍成立且被加强

> **📌 本条的成因分解数字已被后续修复超越（2026-10-15，commit `72e436a`）**：下文 `200 / 71 / 21 / 17 / 1`（合计 310）是在**引文去重前**的集合上测得的；`72e436a` 发现同一引文会被 `RE_REF_HASH` 与 `RE_REF_PLAIN` 各计一次（span 重叠），去重后 ambiguous 为 **267**，分解改为 `A5 198 / A3 33 / A3b 21 / A1 14 / A4 1`。**下文那些数字请勿当作当前事实**，以 `scripts/lint_no_line_pointers.py` 现行实现自行复测为准。逐项口径与 commit 清单见 `lists/direct-fixes.md` 的 `### FIX-013` 条内「后续执行时复核补充」段。**本条的 spec 级结论（req-gov-6 clause 3 许可跨 capability id 冲突是该歧义的根因）不受影响，仍未修复。**

> **ID 取 `OPX-4` 而非新造 `FIX-*` 的理由**：本文件的 `OPX-1`/`OPX-2`/`OPX-3` 是**分类组号**（带判据与成员，定义于本文件 `## 分类` 节，`README.md:19` 明载其「不共享组号、不跨文件对照」），条目身份则是 `classified.json` 的 ledger ref `FIX-*`。本条**不在**那 88 条内，故不占用 `FIX-*` 命名空间（占用会使「本桶 8 条 == `classified.json` 中本桶 8 条，集合完全相等」这条不变量失配）；`OPX-*` 命名空间与 `classified.json` 无绑定，是放非 ledger 条目的正确位置，故取下一个未用号 `OPX-4`。**本条不新增分类组**，不改动既有三条的判据、成员或计数。

- **location**：`.audit/gradual-review-2026-10-07/lists/direct-fixes.md` 的 `### FIX-013 — MAJOR` 条（其 problem / consequence / evidence 三行）；被测制品 `scripts/lint_no_line_pointers.py`（逃逸分支 `:513-522`，membership 判定 `:482-487`，`unresolved` 硬违规 `:523-528`，`is_self_test` `:266`，enclosing-spec 回退 `:480`，`own = capability_of_spec(path)` `:499`，六层 resolver 起点 `:467`/`:470`/`:474`/`:477`/`:480`，sole owner `:482-487`）
- **artifact**：`scripts/lint_no_line_pointers.py`；`scripts/pointer_scan.py`；`openspec/specs/governance/spec.md`（req-gov-2 `:70`/`:107`/`:108`；req-gov-6 `:272`/`:273`/`:288`/`:291-292`/`:294-297`/`:350`；req-gov-10 `:426`；req-gov-12 `:562`/`:564`）
- **problem**：`FIX-013` 的**定量指控不成立** —— 它把 `310` 当作引用总数作分母，而 `310` 是**跳过数**不是 **seen 数**。由此得出的「exit 0 覆盖不足六分之一的引用可解析性」不成立。
- **consequence**：见下两节。「特殊说明」给出被推翻的定量指控与其正确量级；「真正值得一条 spec 条款的缺陷」给出定性指控为何反而更强。
- **severity**：MAJOR（与 `FIX-013` 同级；本条不重估该 severity，只更正其依据）
- **status**：本条**不在** `classified.json` 的 88 条内，故无 ledger `status` 字段；本条自身为「已实测」
- **crossrefs**：`FIX-013`（`lists/direct-fixes.md`）；`FIX-041`（同桶的 `req-gov-9` 编号空档，见下方 Constraint 2）；`CTX-001`（未声明测量约定）
- **source_ledger**：本条无 ledger 来源（D-deep 轮新增）

#### 特殊说明 · 原指控的定量部分在测量上被推翻

`FIX-013` 的原指控是「**of 310 references, 302 are counted as skipped; exit 0 therefore certifies under one sixth of reference resolvability**」。该指控**以 310 为分母**，但 **310 是 skipped 计数，不是 seen 计数**。

在实测 HEAD `a26c55866a5a54badeff744007070a7fb8384f64`（分支 `dev`）上，C4 实见 **932** 处引用出现：

| 归属 | 计数 | 占比 |
|---|---|---|
| 判定（judged） | **613** | **65.8%** |
| 跳过（skipped） | **319** | **34.2%** = `ambiguous` **310** + `placeholder` **9** |
| `unresolved` | **0** | 0% |
| **合计（seen）** | **932** | 100% |

故 exit 0 认证的引用可解析性约为 **66%**，**不是**「不足六分之一」，更不是任何低于 3% 的量级。

**去重口径必须同时给出，否则 932 会被再次误读。** 932 计的是正则**出现次数**，不是去重引文：它们收敛为 **715** 个 distinct `(file, line, rid)` 位点；**130** 个位点被计 2–3 次，原因是 `#req-13` 同时命中 `RE_REF_HASH` 与 `RE_REF_PLAIN`。**310** 个 `ambiguous` 收敛为 **275** 个 distinct 位点。

**基线复现两次、互相独立**，由两套独立枚举给出同值：`python scripts/lint_no_line_pointers.py` → `OK (35 file(s) scanned, 3 capability spec(s), no violations)` 与 `C4 placeholders skipped: 9; unqualified references skipped: 310`，exit 0。脚本 blob 钉在 `27de84197933b30007288b19a6ed8d28082bc77c`（`scripts/lint_no_line_pointers.py`）与 `e3b7781e3c3ff43944b5e91b1bf1cb369b696ed8`（`scripts/pointer_scan.py`）。

#### 回应 charge (b)：逃逸路径没有掩盖任何破损，且这是**结构性**的，不是运气

`scripts/lint_no_line_pointers.py:482-487` 的 membership 判定为 `owners = [cap for cap, ids in inventory.items() if rid in ids]`；`len(owners) == 1` → `resolved`；`len(owners) > 1` → `ambiguous`；否则 `return None, "unresolved"`，而这**是**硬违规，发出于 `:523-528`。逃逸分支本身是 `:513-522`（`ambiguous += 1; continue`）。

故 `ambiguous` 桶**仅当** `len(owners) >= 2` 时可达，即该 id 可证地存在于**至少两个** capability。一个不存在的 id 永远落不进这里 —— 它穿到 `unresolved` 并被报出。行为核验：`#req-999`、`wayfinder (#req-999)`、`decompmoe-skeleton (#req-999)`、`(#req-20-zzz)` 与 `governance (#req-7)` 全部产生 VIOLATION；只有 `wayfinder (#req-7)` 与 `governance (#req-gov-4)` 通过。

**后果**：`unqualified references skipped: 310` 这一行是**覆盖统计**（多少个多 owner id 缺内联限定词），**不是健康统计**。它在构造上就无法报告被跳过的引用是否破损。独立枚举（**自有 anchor 解析**，不复用该 lint 的 inventory —— 两套在三个 capability 上逐条同值）给出全 932 处中 **0 truly dangling**。

#### 真正值得一条 spec 条款的缺陷：错指不可检出

全部 **310** 个 ambiguous 引用所引 id **同时存在于** `wayfinder` 与 `decompmoe-skeleton`（**23** 个共享 id，`req-1`..`req-23`）；`governance` 从不参与 —— 它只铸 `req-gov-*`。C4 的 membership 判定是 `rid in inventory[cap]`，对任一 peer 都通过。`wayfinder` Req 12 与 `decompmoe-skeleton` Req 12 **标题不同**，而 C4 看到的是同一个字符串。

**故 C4 无法区分「正确的跨 spec 引用」与「指向错误 peer Requirement 的引用」。** 这才是该逃逸路径真正值得一条 spec 级条款的缺陷类。

**spec 根因**：`openspec/specs/governance/spec.md:288`（req-gov-6 clause 3）把 anchor-id 唯一性限定在 *"Within a single spec file"*。跨 capability 的 id 碰撞因此是**被契约认可的**，而这份被认可的碰撞正是使 310 处引用不可判定的原因。**最高杠杆的条款是宣告「跨 capability 的 anchor-id 唯一性」** —— 在根部消除歧义，而不是给它设边界。

**契约自我违反**：全部 **9** 个 placeholder 都在 `openspec/specs/governance/spec.md` 内，其中 **3** 个就落在 req-gov-6 自己的正文里 —— **:272** 与 **:273**（permitted-forms 表）以及 **:291**（clause 4）。`scripts/lint_no_line_pointers.py:446` 把成因逐字写了出来：*"the contract Requirement states its permitted forms using exactly that notation; reporting it would make the contract violate itself."* —— 一条把规范从自身豁免掉的静默代码约定。

#### 310 条 ambiguous 的成因分解（穷尽；计数合计 = 310）

| 成因 | 计数 | 机理 |
|---|---|---|
| **A5** 引用前无任何 capability 提及 | **200** | `capability_from_path` 与 `nearest_capability` 均返回 None；`:480` 的 enclosing-spec 回退**结构上不可用**，因 `own = capability_of_spec(path)`（`:499`）仅对三个 `openspec/specs/<cap>/spec.md` 文件非 None —— 对每个 `src/**` 与 `tests/**` 文件都是 None（310 中的 **293** 条属此类） |
| **A3** 限定词在，但匹配的**起点**落在 48 字符窗口外 | **71** | `RE_CAP_MENTION.finditer(line, max(0,pos-48), …)` 按匹配**起点**界定，而非匹配终点；其中 **51** 条的词**结尾**在 48 字符内而**起点**在其外（例：`decompmoe-skeleton` 的词尾在 `src/decompmoe/extraction.py:130` col 95 那处引用之前 **41** 字符，而词**首**在 **59** 字符之前） |
| **A3b** 限定词在窗口内但被拒 | **21** | **19×** 该词是 `spec`/`Spec`，它匹配 `RE_CAP_MENTION` 但在 `CAPABILITY_WORDS` 中无条目，故 `cap is None`；**2×**（`tests/test_run_gates.py:829` col 78 与 `:850` col 42）该词是 `wayfinder`，但 `_qualifies()` 为 False —— 中间的片段 `{"req-1": "First", ` 命中 `QUALIFIER_BREAK` 的 `\breq-\w+\b` |
| **A1** `openspec/specs/governance/spec.md` 引用 peer capability 的 `req-N` | **17** | 该文件**就是**一份 capability spec，故 enclosing-spec 规则可用，但 `rid in inventory['governance']` 为 False（governance 只持有 `req-gov-*`），tier 5 因此不触发；所引 id 为 `req-20`×**11**、`req-13`×**3**、`req-22`、`req-11`、`req-1`。**陷阱**：若强制按文件自身 capability 解析，这 **17** 条全部会产生 C4 违规 —— 而它们是**契约在引述自己的 `req-N` 记法** |
| **A4** 限定词只在引用**之后**提及 capability | **1** | `src/decompmoe/beta.py:3` col 25 —— `This module materializes Req 7 of \`openspec/specs/wayfinder/spec.md\`:`；两个 resolver 在 `m.end() > pos` 时均 `continue` |

**310 条的分布**：`tests/` **218**（**70.3%**）、`src/` **75**（**24.2%**）、`openspec/specs/governance/spec.md` **17**（**5.5%**）；wayfinder 与 skeleton 两份 spec 各 **0**；共散布于 **32** 个文件。

#### 实测 resolver 优先级链（35 个受判文件的占位分布）

tier 1 placeholder `:467`（**9**） → tier 2 `ID_PREFIX_CAPABILITY` 映射 `req-gov-` `:470`（**109**） → tier 3 窗口 `window=48` 内的相邻 `<cap>/spec.md` 路径 `:474`（**12**） → tier 4 窗口 `window=48` 内的相邻 capability 词，**仅在引用之前**、且未被 `QUALIFIER_BREAK` 打断 `:477`（**277**） → tier 5 enclosing spec 自身 capability（当 `rid` 是其 anchor 之一）`:480`（**146**） → tier 6 sole owner（**69**） → **AMBIGUOUS 310** → **unresolved 0**。

#### 变更范围与两条硬约束

**Constraint 1 —— 治理包络（grep 已验）**：`openspec/specs/` 中对 `ceiling|counter|summary|ambiguous|unresolved|escape|unbounded|stdout|exit code` **零命中**，对字面量 `"OK ("`、`"file(s) scanned"`、`"unqualified references skipped"`、`"placeholders skipped"` 亦**零命中**。**规范中没有任何条文规定本 lint 的 stdout 格式、计数器、跳过预算，或对被跳过引用的分类** —— 逃逸路径**只在脚本 docstring 里被声明**。相关条款：

- `governance/spec.md:291-292`（req-gov-6 clause 4）把可解析性限定为 *"an anchor that exists in the **named** capability"*。一行未点名 capability 时根本不存在「被点名的 capability」，该 MUST 因而**没有良定义的对象** —— 计数而不失败是**规则之缺席**，不是**对规则的豁免**。
- `governance/spec.md:294-297`（req-gov-6 clause 5）只约束检查集 C1..C4 与「MUST exit non-zero on any violation」。
- `governance/spec.md:107`（req-gov-2）禁止任何豁免表、逐行 `# noqa`、环境变量或 CLI flag 对既有标注的豁免。**值得登记的不对称**：一个**只计数**的上限**不是**豁免，故被允许；而一个**压制失败**的 `--max-skip` flag **恰恰**就是那条禁止的形状。
- `governance/spec.md:70`（req-gov-2）把 `SCAN_ROOTS = ("openspec/specs", "src", "tests")` 记为 `lint_ticket_annotation_form.py` 存在的**明示理由**（「no existing lint scans that tree」）—— 扩宽它会证伪该条款。
- `governance/spec.md:108`（req-gov-2）钉住自豁免约定（一个 lint 不得报告它自己刻意构造的畸形 fixture）。

**Constraint 2 —— ANCHOR LANDMINE（已自验，必须写进条目）**：`openspec/specs/governance/spec.md` 有 **15** 个 Requirement 与 **15** 个 anchor，实际序列为 `req-gov-1..8, req-gov-10..16`。**`req-gov-9` 不存在。** 归档账本 `openspec/changes/archive/2026-10-03-a5-archive-gate-executability/evidence/anchor-ledger-before.json:43` 记录 `"req-gov-9": "Spec Anchor Ledger Across Archive"`，而它现在是 `governance/spec.md:426` 的 **`req-gov-10`**（"Spec Anchor Ledger Survives Archive And Names Every Loss"）。**即本 anchor 处已经发生过一次重编号。** 任何 spec 编辑必须**追加新 anchor（req-gov-17），绝不可原地插入或重排**，否则已被演示过的重编号代价会再次发生，并外溢进跨 spec 引用。

**根因修复的代价**：宣告跨 capability 的 anchor-id 唯一性，需要重编号**一份** capability 的 anchors，并触及约 **114** 处跨 spec 引用 —— 体量大但机械。

#### 应镜像的先例（d5）

`req-gov-12` —— **"Ledger Baseline Identity Must Be Declared And Judgmentable"**，anchor `<a id="req-gov-12"></a>` 在 `governance/spec.md:562`，标题在 `:564`。其收尾条款与本缺陷是近乎逐字的结构孪生：*"A bare count is not self-describing: counting only anchors immediately followed by a Requirement heading and counting every anchor element yield different totals on the same tree, and a reader who recomputes with the other rule cannot tell which the number meant"*，其 Scenario 为 *"A bare anchor count with no stated counting rule"* → *"the gate MUST report the entry as lacking a declared baseline"*。其 `Source` 字段引 CLAUDE.md §6「文字断言不构成可验条款」。同族先例：`req-gov-7`（门禁可发现性 —— "a gate that cannot fail is not a gate"）、`req-gov-8`（「通过」与「不知道」绝不可读作相同）、`req-gov-11`（登记表语义 + 陈旧条目自报）。本仓已在 spec 中宣告过五条工具测量约定，故该先例类毫无歧义。

新 Requirement 的**推荐结构形状**（沿用 req-gov-12 的六件装置）：(a) 在标题里把声明义务与认识论地位熔合；(b) 把失败陈述为**构造性事实**而非风格偏好；(c) 穷举枚举状态形状，使漂移**由构造本身**可见；(d) 点名一个既非「通过」也非「违规」的**第三种结果**，且要求从两个失败方向都能抵达它；(e) 逐条枚举读者可能误读该数字的每一种方式，并给出各自机理；(f) 把「provenance marker」与「write gate」分开，使该义务不会把它所治理的流程锁死。

#### 已考虑的候选处置及其裁定（登记于此，免得该变更被盲目重议）

- **A. 把 ambiguous 报成 C4 违规** —— 310 条违规 / **267** 个去重位点 / **32** 个文件；其中 **235** 条根本不点名任何 capability，故每条都需要一次编辑性修改；governance 里的那 **17** 条是契约在引述自己的记法。**违反** req-gov-6 clause 4 与 clause 5，并使门禁在 `governance/spec.md:350` clause 6 的判别 Scenario 上转红。**驳回**：代价过高且具误导性。
- **B. 对跳过计数设一个上限** —— **驳回**：硬编码最大值与 `governance/spec.md:107` 规范禁止的豁免表是**同一种形状**，且它棘轮一个数字而不诊断任何东西。
- **C. 在 summary 中给出逐成因分解** —— 仅报告，零通过/失败变化，无条款冲突；已 grep 验证**无**任何测试、账本或 `run_gates.py` 路径消费该 summary 字符串。**不划定任何边界**；只让逃逸变得可读。
- **D. 把无限定引用绑到一个声明的默认 capability** —— **驳回**：只移动了那 **17** 条，且它们会变成对**定义该规则的那条款本身**的假违规。`src/**`/`tests/**` 不存在任何默认值，故 **293** 条仍无绑定。
- **E. 按 sole-owner 或标题匹配绑定多 owner id** —— **实测零产出，是死选项**：只有 **23** 个 id 是多 owner，且这 **23** 个**确实同时存在于两个 peer**，故**不存在**可供检测的错误绑定。这是 C4 **不可能仅靠代码修复**的决定性证据。
- **F. 把 `is_self_test` 收窄为内容限定的 fixture 检测** —— **驳回**：与 `governance/spec.md:108` 直接矛盾。
- **G. 在一条 spec 条款里宣告该测量约定** —— **推荐方向**。

#### 测量期间额外发现的两个缺口（原指控未提及）

1. **大小写漏洞。** `RE_REF_PLAIN` 与 `RE_REF_HASH` **都**不带 `re.IGNORECASE`，故大写的 `Req-22`（在 `openspec/specs/decompmoe-skeleton/spec.md:68`）**完全逃出 C4**。这是原指控从未提及的真实欠覆盖。
2. **静默且无条件的自测试排除。** `is_self_test`（`:266`）把匹配 `SCAN_ROOTS` × `SCAN_SUFFIX` 的 **41** 个文件中的 **6** 个直接丢弃 —— `tests/test_lint_no_line_pointers.py`、`tests/test_lint_no_baseline_counts.py`、`tests/test_lint_no_implicit_relative_tolerance.py`、`tests/test_lint_no_source_field_drift.py`、`tests/test_lint_ticket_annotation_form.py`、`tests/test_pointer_scan.py` —— 其中含 **152** 处原始引用匹配（**102** ambiguous、**45** resolved、**3** unresolved、**2** placeholder）是 C1 与 C4 从不检查的。那 **3** 条 unresolved 是**刻意构造的合成 fixture**（`req-999`，以及 `req-99` ×2），故**目前无害**；但该排除是无条件且静默的。

#### 推荐的处置顺序与诚实的不确定性

推荐是**两者都做**，先 spec（依 CLAUDE.md §2 真相源层级），后代码。置信度：约 **0.85** 认为根因是 spec 级、不存在正当的「只改代码」修法；约 **0.6** 认为「两者都做」优于「只加一条 spec Requirement」。

**必须同时登记对本推荐最强的反对意见，因为它未被解决**：若「跨 capability 的 anchor-id 唯一性」才是真正的根因修复，那么关于**跳过计数记账**的 Requirement **根本不该有** —— 那该修的是**语料**而不是**测量契约**，而本推荐可能只是在治症状，因为原始审计把它命名成了症状。另需注明：更早的一次会话曾对同一发现下过结论「仍属落地/实现，无需 spec 变更」—— **本轮实测推翻的正是那个判断**。

#### 测量时刻的仓库状态

HEAD `a26c55866a5a54badeff744007070a7fb8384f64`，分支 `dev`。三个**先前即脏**的文件，与本轮无关且**未触碰**：`.gitignore`、`src/decompmoe/gating.py`、`wayfinder/tickets/WF-1.md`。

---

## 附 · `openspec/changes/` 两个空目录壳已记为 documented noise

本 change 契约的决定 D7 要求「2 个空目录壳保持不动，**记为 documented noise**」。首轮执行只完成了「不动」，「记为」一半**未落地** —— 全仓 grep `documented noise` 零命中。补执行如下。

**记录落点**：新增受追踪文件 `openspec/changes/README.md`。

**为何不落 `.audit/`**：`.gitignore:37` ignore 整个 `.audit`，记录写在那里没有 git 血缘；而「documented」的意义正是**下一个 clone 的人能读到**。空目录对 git 完全不可见 —— `git status --porcelain --untracked-files=all openspec/changes/` 对这两个路径返回**空输出**，目录内也无 `.gitkeep`。故只有受追踪文件才能承载该事实。

**两壳来历（git 历史实测，非推断）**：

| 目录 | 内容新增 | 内容删除 |
|---|---|---|
| `2026-09-26-followup-spec-wording-bugs-after-precision-disclosure/` | `125d626` | `628d5c5` |
| `fix-review-findings-voronoi-precision-and-lineage/` | `b23f0e5` | `628d5c5` |

`628d5c5 chore(archive): archive the A-4 pointer-drift change` 真正归档的是**另一个** change（`2026-10-03-fix-a4-line-pointer-drift-and-anchor-contract`，以 R100 rename 移入 `archive/`）；这两个是被**直接删除**，未移入 `archive/`。两者 `proposal.md` 均可从上述 commit 用 `git show` 取回（已实测可取回）。

**未裁决项**：这两个 change 的任务当时是否已执行完毕、被删除属于「已放弃」还是「误删」，工作树中无任何记录。README 登记该事实但**不代为裁决** —— 裁决需读回原始提案并核对当时执行状态，属独立工作。

**门禁**：新增该文件后 `run_gates.py` 仍 `GATE OK`（8 lint + openspec validate + 74 anchors + 584 passed / 1 skipped）。
