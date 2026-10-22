# Proposal

> **基线 = HEAD `b3a3f43`**（2026-10-22，分支 `dev`，工作树干净）。本提案的全部
> 测量都在该基线上取得，证据脚本见 `evidence/`，可重跑。

## Why

`decompmoe-skeleton` req-19 引用了一组**逐宽度的实测 `4·eps` 比值**
（float64 `0.50×@16 / 1.00×@512 / 1.12×@1024 / 1.75×@4096 / 3.00×@16384`，
float32 `1.125×@4096 / 2.00×@16384`）。实测证明这组数字**没有任何单一测量协议能同时
产生**，且 float32 两格**随 CPU 数值能力改变**。唯一检查它们的脚本**从未通过过**，
且**不在门禁内**——于是这组数字至今**零强制力**，而 req-19 自己的「可复算性」Scenario
要求它们可复算。

四条互相独立的实测事实：

1. **两个 float64 引用值互斥**（基线 HEAD `b3a3f43`）。在协议 P 的流位置上穷举 `(rows, draws)`：
   `d_c = 16 → 4.4409e-16` 只在 **≤2 次抽样**（`256` 行）下成立（`req-19`，HEAD `b3a3f43`）；`d_c = 512 →
   8.881784e-16` 只在 **≥10 次 × ≥1024 行**下成立。两者位于参数平面的**对角两角**，
   **没有任何单一协议能同时给出**。同一句话里其余三格（`1024 / 4096 / 16384`）确实
   符合协议 P——所以这张表是**跨测量年代拼装**的，协议 P 是事后追认的覆盖性叙述。

2. **float32 两格是 ISA 依赖的。** `ATEN_CPU_CAPABILITY=default` 读
   `1.000× / 1.875×`（**4 格全红**），`avx2` 与 `avx512` 读 `1.125× / 2.000×`
   （仅 2 格红）。**float64 各格在三档下完全相同。** 协议 P 的八字段里**没有**
   决定 float32 求和顺序的 CPU 数值能力——协议**不完备**，「可复算」这条 MUST
   在一台基线 CPU 上**不成立**。

3. **检查脚本从未绿过。** `scripts/verify_residual_ratio_protocol.py` 从引入
   （`5d04069`）到 HEAD 的三个版本逐个实跑，**全部 exit 1**（当前两格不符：
   `d_c=16` 0.500→0.625，`d_c=512` 1.000→0.875）。而 `e046a67` 的 commit message
   与归档 change `2026-10-18-.../design.md:66` 都声称它「输出 `0.500×`、全部复现」；
   归档 change `tasks.md:26-28` 的 Verify 判据原文是「脚本**退出 0**」——**这条
   验收从未兑现**。它是**手抄的** `QUOTED` 字典与 spec 之间的一次人工同步，
   而人工同步已经漂移了。

4. **引用值零强制力。** 既有守护
   `tests/test_sphere.py::test_spherical_l2_normalize_residual_dimension_dependent_bound`
   只断言 `worst ≤ dim*eps` 与 MVP 宽度的 4-ulp 包络，**不检查任何引用比值**。
   也就是说 req-19「可复算性」Scenario 里那条「被引用宽度 MUST 出现在守护扫描集内」
   在**字面**上成立（「宽度确实在扫描集里」），却在**实质**上落空（**比值本身
   从未被对账**）。

根因不是笔误。req-19 的**规范 claim 的形状本来就是含参的**：
`|pow(2).sum(-1) − 1.0| ≤ d_c·eps`。那张逐宽度比值表是**样本最大值**——无闭式、
float32 还随机器变——它**既不是 claim 又不可移植**，却因为被写进真相源而成了漂移面
本身。把真值从一个「不可复算的实测表」换成一条**维度相关的界**，并让
**Requirement 不再引用任何实测值**，才同时消掉漂移与不可复算两件事。

> **审计轮补充**（`design.md` D9）：本 change 的中间版本曾用两条 `4·eps` 不等式
> （「MVP 处有效」「`d_c = 4096` 处被超过」）取代表格。两者经审计后**均被删除**：
> 前者的余量随抽样深度消失（2560 万行时恰好等于包络），后者随**归约顺序**翻转
> （把范数换成数学等价的 `sqrt((z*z).sum(-1))` 即为假）。它们是**阈值型**claim，
> 对实现单调敏感；`≤ d_c·eps` 是**肯定式**claim，对实现单调稳健。审计同时发现
> 活 spec 的 `≤ γ_{d_c}` 首环**推导不成立**（只数了最后一步求和），一并删去。

## What Changes

- **`req-19` 退役逐宽度 `4·eps` 实测比值表**（float64 与 float32 一并退役），
  规范 claim 改为**维度相关的界** `|pow(2).sum(-1) − 1.0| ≤ d_c·eps`；**本
  Requirement 不再引用任何实测值**——连单个测量数字都不引用：
  - MVP 宽度 `d_c = 16` 以**封闭形式**出场（界读作 `≤ 16·eps`），不再是「4-ulp
    包络有效」这条**阈值型**claim。
  - **不声称任何固定乘数**：文本改为陈述「支配 `d_c` 项累加的相对误差项
    `γ_{d_c−1}` 严格递增于 `d_c`，故依赖它的保证必然是逐宽度的」，并**显式写明**
    `d_c·eps` **不是** `γ_{d_c−1}` 的改写——后者只管累加项，管不了整条流水线。
  - float32 引用**该 dtype 的解析界** `d_c·eps32`，不引用依赖机器的实测比值。
- **删除活 spec 里 `≤ γ_{d_c}` 的首环**（审计发现，详见 `design.md` D9-1）：它的
  推导只数了最后一步求和，而被计算的量经过五处舍入；首环**不是定理**（其常数在 `d_c = 8` 处恰好达到 `γ_8`，
那是常数紧，不是界成立）。
- **收窄界的定义域**为**有限范数**（`ε ≤ ‖z‖₂ < ∞`，审计发现 D9-4）：活 spec 的
  「任何 `‖z‖₂ ≥ ε`」是假的——`z = [1e200, 1e200]` 溢出为 `inf`，`z / inf` 是零
  向量，`|S−1| = 1.0`。
- **删除 `req-19` 正文中的「协议 P」八字段采样配方段落。** 改后本 Requirement
  **不再引用任何实测值**，无协议可述；采样归守护（`scripts/` + `tests/`）。这段
  200 字的配方正是漂移面：它把「实现如何抽样」写进了真相源，于是实现与文本
  各改各的，谁也不对账。
- **`req-19` 的「可复算性」Scenario 增补两条 MUST**：
  ① 被引用的实测值必须**按值**与新鲜重测对账——「宽度出现在守护扫描集里」**不构成**
  对账；② 协议必须钉全**机器相关参数**（含 dtype，以及决定求和顺序的 CPU 数值
  能力）——缺一项即不是协议。改后 req-19 本身不再引用实测值，本 Scenario 成为
  面向未来的**前瞻性规则**。
- **`scripts/verify_residual_ratio_protocol.py` 删除手抄的 `QUOTED` 字典与
  `QUOTED_TOL`**（漂移根因），改为**协议、测量、spec 读取的唯一持有者**：它持有
  protocol P、导出 `sweep()`、**从 Requirement 文本里解析** `eps`/`eps32`/`u`，
  并按**从 spec 解析出的** `eps` 逐格检查 `worst ≤ d_c·eps`；它**不含任何浮点常量**
  （守护用 AST 断言这一点）。打印的表重新标注为 **observations（非 spec claim）**。
- **协议 P 只保留一份**（审计发现 D9-6）：此前脚本的 `PROTOCOL_*` 常量与
  `tests/test_sphere.py` 的字面量互不关联，改其一不会改其二，而两处守护都仍然是
  绿的。现在 `tests/test_sphere.py` 消费共享的 `sweep()`，并由 AST 断言其体内不含
  任何协议字面量。
- **新增 `tests/test_sphere_residual_ratio_protocol.py`**：读**生效中的** req-19
  文本（本 change 归档前用 delta、归档后用 live spec），**解析规范句本身**并断言其
  形式（右端必须是 `d_c·eps`、不得含 `γ`）、断言 Requirement 的**全部数字内容**
  在白名单内（封闭形式 + 扫描宽度 + 结构整数）、断言被取代字面量已消失、断言
  能力级无逐宽度比值、断言定义域收窄及其反例为真、并复算界与增长项。守护在**门禁内**
  （`run_gates.py:816` 已跑 `pytest`），无需改 `run_gates.py`。
- **可选子项 T4（同一句内的标签冲突，可单独砍）**：`req-19` 现写
  「`eps = 2.220446049250313e-16` is the float64 **unit roundoff**」——该值是
  `2^-52`，即**机器 epsilon**（`1.0` 处的 ulp），unit roundoff 是
  `2^-53 = 1.1102230246251565e-16`，而 `γ` 公式里的 `u` **从未定义**。改为：
  `eps` 标为 machine epsilon（**值不变**，`≤ d_c·eps` 不变），并显式给出
  `u = 1.1102230246251565e-16`（`2^-53`）。这是**标签 + 一个新封闭形式**，不改变
  任何 claim 的真假；仓库已有 `lint_no_frame_value_collision` 专门盯这一类冲突。

## Capabilities

### New Capabilities

（无。本 change 不引入新 capability。）

### Modified Capabilities

- `decompmoe-skeleton`: `req-19` *Spherical L2 Normalization — max(…z…, ε) Formula*
  ——退役逐宽度实测比值表与协议 P 段落，规范 claim 收为**维度相关的界**
  `≤ d_c·eps`，并**不再引用任何实测值**；删去推导不成立的 `≤ γ_{d_c}` 首环；
  定义域收窄为**有限范数**；`req-19` 的「可复算性」Scenario 增补**按值对账**与
  **协议完备性**两条 MUST。`req-19` 之外的另外 22 个 Requirement 与本 Requirement
  的 `Idempotence` Scenario 逐字未变。

## Impact

**无公开 API 变更，无数据格式变更，无迁移。** `src/decompmoe/sphere.py` 的可执行
行为**不变**——实现正确，问题全在 spec 对它的描述。

- **写集合**：`openspec/specs/decompmoe-skeleton/spec.md`（`req-19` 整块）、
  `scripts/verify_residual_ratio_protocol.py`、`tests/test_sphere.py`（既有测试改为
  消费共享测量）、`tests/test_sphere_residual_ratio_protocol.py`（新建）。
- **不触碰**：`src/decompmoe/**`、`openspec/specs/wayfinder/spec.md`、
  `openspec/specs/governance/spec.md`、`scripts/lint_*.py`、`scripts/run_gates.py`、
  `CLAUDE.md`。
- **锚点不变**：不新增/删除 Requirement，anchor 覆盖数 MUST 保持 **74**（计数规则：
  紧邻 Requirement heading 的 anchor，即门禁 `run_gates.py` 的 `block_starts` 规则——`decompmoe-skeleton` 23、`wayfinder` 36、`governance` 15；裸 `<a id=` 元素计数是另一个规则，勿混用），
  `req-gov-10` 的 anchor ledger 比对预期为零丢失。
- **`**Source:**` 字段不变**：`("decompmoe-skeleton", "req-19")` 已登记在
  `lint_no_source_field_drift.py` 的 `SOURCE_EXEMPTIONS` 中（该 Requirement 本就
  无 `**Source:**` 字段），delta **不得**新增该字段——新增会让豁免登记变陈旧而
  报红。
- **门禁面**：本 change **不新增 lint**，不改动 `run_gates.py` 或 `CLAUDE.md`
  （`req-gov-7`）。新守护经由已在门禁内的 `pytest` 自动生效（`run_gates.py:816`）。
- **归档制品不回改**：归档 change `2026-10-18-...` 里那句不实的验证断言按
  `scripts/lint_no_line_pointers.py:58-61` 的「归档即历史记录」原则**原样保留**；
  该事实由本 change 的 `design.md` 显式记入，不改写历史。
- **跨机兼容性**：改后 spec **不引用任何单机读数**；保留的界在三档
  `ATEN_CPU_CAPABILITY=default` / `avx2` / `avx512` 下均成立且余量 ≥ 3.2×（float64
  各格在三档下**逐字节相同**，见 `evidence/measure_*.txt`）。
