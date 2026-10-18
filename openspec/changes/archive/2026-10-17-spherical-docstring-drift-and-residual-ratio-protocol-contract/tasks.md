# Tasks

> **前置**：本 change 的 apply 不得写 `openspec/specs/governance/spec.md`、
> `openspec/specs/wayfinder/spec.md` 或 `scripts/lint_*.py`——那是
> `2026-10-17-enforce-req-gov-6-cross-reference-citation` 的写集合（`design.md` D1）。

## 0. 使能与卫生

- [x] 0.1 `scripts/census_req_citations.py` 的 stdout 改为 UTF-8：`sys.stdout.reconfigure(encoding="utf-8")`，
  仅在控制台确实不接受时才降级 `errors="replace"`。当前实现在 GBK 控制台打印 `∧` 时抛
  `UnicodeEncodeError`，在打印完基线数字后非零退出。Verify: `uv run python scripts/census_req_citations.py .`
  退出码为 0，且输出含 `bound` 与 `UNBOUND` 两个计数行——**末尾不得被 `UnicodeEncodeError` 截断**
  （断言只锁定「退出码可信 + 计数完整」这一实质，不锁定逐能力清单的排版格式：那部分输出形状由
  `req-gov-6` 那条 change 的重写拥有，不属本 change 写集合）。依据 `design.md` D7。
- [x] 0.2 恢复 `wayfinder/tickets/WF-1.md` 两处 `(historical, …)` 标注，**正文被取代的旧值 `1/128` 不动**。
  当前 hunk 只删标注、留旧值，制造 `CLAUDE.md` §8 第三条污染通道且无门禁覆盖。Verify:
  `grep -c 'historical, threshold 1/128 at N_e=64' wayfinder/tickets/WF-1.md` 返回 2。依据 `design.md` D8。
- [x] 0.3 裁定 `src/decompmoe/gating.py` 工作树 hunk 的归属：该 hunk 删去 `local_softmax` 中一层
  no-op 的 `torch.where` 包层（被替换值与原值同为 `-inf`，逻辑等价）。**裁定：采纳，不回退**——
  删去的是自反替换，保留它同样正确，且 `tests/test_gating.py` 6 项全绿证明行为未变。
  Verify: `uv run pytest tests/test_gating.py -q` 全绿，且 `grep -c 'finite_max' src/decompmoe/gating.py` 返回 0。
  **不得写成 `grep -c 'isinf(masked_logits)'`**——该字面量在 `exp_logits` 掩码步骤中是必需的
  （把被屏蔽位置的概率置零，与被删的 no-op 包装层是两回事），按它归零会要求删掉合法代码。
- [x] 0.4 把 `.gitignore` 的 `.pi-glla/` 与 `.pi/` 两行纳入本 change 的提交范围。Verify:
  `grep -c '^\.pi-glla/$' .gitignore` 返回 1 且 `grep -c '^\.pi/$' .gitignore` 返回 1。

## 1. 真相源：`req-19` 协议契约

- [x] 1.1 合入本 change 的 `specs/decompmoe-skeleton/spec.md` delta：新增协议义务 Scenario，并把
  float32 `d_c = 16384` 的引用值由 `1.75×` 重述为 `2.00×`（协议 P 下实测 2.000×）。
  判定依据见 `design.md` D3 的三分支表——float64 四个值与 float32「`d_c = 4096` 首超」在 P 下复现，
  **保持不变**。Verify: `openspec validate 2026-10-17-spherical-docstring-drift-and-residual-ratio-protocol-contract --type change --strict` 退出 0。
- [x] 1.2 **协议 P 的全部字段必须落在引用比值的那个 Scenario 之内，不得只写在测试 docstring 里。**
  至少逐项包含：采样分布、宽度、每次抽样行数、抽样次数、种子及其施加位置（运行顶部单次
  `torch.manual_seed(0)`）、dtype 为外层且顺序 float64→float32、宽度为内层且顺序固定为
  `(8, 16, 32, 128, 512, 1024, 4096, 16384)` 升序、聚合统计量为全 cell 行的
  `max |out.pow(2).sum(-1) − 1.0|`。Verify: 对 `openspec/specs/decompmoe-skeleton/spec.md` 中
  `req-19` 的 `4·eps` 引用所在 Scenario 逐字段 grep，八项全部命中且 `tests/test_sphere.py` 中的
  协议陈述与之逐字一致——两者不一致即为未完成。
- [x] 1.3 **三分支处置规则（apply 时逐条对照 `req-19` 的每个引用值执行，不得跳过）**：在 P 下复现 →
  保持并标注属于 P；在 P 下可测但不复现 → 按 P 重述并在 `design.md` 记录原值；在 P 下不可测 →
  **删除该引用值并在原处标注「未测」，不得保留旧值**。本轮实测落进中间分支的仅 float32
  `d_c = 16384` 一条（原引用 `1.75×`，P 下为 `2.00×`）。
  **该条只对 float32 子句生效**——同一句中的 float64 `d_c = 4096` 也写 `1.75×`，但 P 下复现为
  `1.750×`，按保真与 Non-goals 逐字保留。**因此不得用全局 `grep -c '1.75×'` 计数来断言旧值已清除**：
  apply 后真相源中仍应剩且仅剩一处 `1.75×`，即 float64 的那处。
  Verify（按子句定位，四条全过）：`grep -cF 'float32 first exceeds at `d_c = 4096` and reaches `2.00×` at `d_c = 16384`' openspec/specs/decompmoe-skeleton/spec.md` 返回 1；
  `grep -cF 'float32 first exceeds at `d_c = 4096` and reaches `1.75×`' openspec/specs/decompmoe-skeleton/spec.md` 返回 0；
  `grep -cF '`1.75×` at `d_c = 4096` and `3.00×` at `d_c = 16384` (float64' openspec/specs/decompmoe-skeleton/spec.md` 返回 1；
  `grep -cF '`3.00×` at `d_c = 16384` (float64' openspec/specs/decompmoe-skeleton/spec.md` 返回 1。
- [x] 1.4 把守护测试的宽度集扩到协议 P 的完整宽度（含 `d_c = 16384`，两种 dtype），
  并使测试循环结构与 P 逐字对应。**只放宽不收紧**：既有 `worst <= dim * eps` 与 MVP 4-ulp 包络断言
  保持原样。Verify: `uv run pytest tests/test_sphere.py -q` 全绿，且
  `grep -cE '^\s*dims = \([^)]*16384' tests/test_sphere.py` 返回 1。
  **不得写成宽泛的 `grep -c '16384'`**——该字面量当前已由 1463 行的注释命中（实测返回 1），
  宽泛断言会在任务完全未做时照样通过。
- [x] 1.5 协议 P 的复算脚本化，使引用值可被独立重演。Verify: 在 `HEAD` 上以该脚本复算，
  float64 的 `512 / 1024 / 4096 / 16384` 四项输出 `1.000× / 1.125× / 1.750× / 3.000×`，
  float32 的 `4096 / 16384` 两项输出 `1.125× / 2.000×`；任一项不符即为协议陈述与实现脱钩。

## 2. docstring 机制更正

- [x] 2.1 删除 `src/decompmoe/sphere.py` 模块 docstring 中「exactly `1.0`」的裸等式表述，
  改为与同文件函数 docstring 一致的 `≤ 1` 加单调性写法。`req-19` 明令该 Scenario
  **MUST NOT** 被重述为裸 `==`。Verify: `grep -c 'exactly `1.0`' src/decompmoe/sphere.py` 返回 0。依据 `design.md` D4。
- [x] 2.2 更正两处积分机制描述。`src/decompmoe/sphere.py` 与 `tests/test_sphere.py` 当前都写「单 8 点面板、无细分」，
  改为 `design.md` D5 记录的「`tests/test_sphere.py` 描述的自适应 8/16 点 Gauss–Legendre 比较并二分至 `_QUAD_RTOL`，面板有上限」；
  **保留**「勿用有限差分读曲率」的劝阻，把理由由假机制陈述换成真范围陈述（吻合度 `6.8e-8` 是 `d_c = 16`
  处的局部事实，跨宽度不成立）。Verify: `grep -c 'single 8-point Gauss' src/decompmoe/sphere.py` 与
  `grep -c 'single 8-point Gauss' tests/test_sphere.py` 均返回 0，且两文件的劝阻句仍在。依据 `design.md` D5。
- [x] 2.3 `G'` 与 `g''` 的实测值收敛到 `tests/test_sphere.py` 单一真值来源，
  `src/decompmoe/sphere.py` 引用之；两处旧值 `0.488436` 与 `-24.6236` 一并清除。
  Verify: `grep -c '0.488436' src/decompmoe/sphere.py` 返回 0，`grep -c '24.6236' tests/test_sphere.py` 返回 0，
  且 `grep -c "G'(\(θ₀\|theta0\))" tests/test_sphere.py` 返回 1（实测值所在），而两文件该字面量之和为 1
  ——两者同时成立即推出 `src/decompmoe/sphere.py` 为 0，即 `src` 只引用、不再自存第二份实测值。依据 `design.md` D6。
- [x] 2.4 更新 `src/decompmoe/sphere.py` 历史注记中的陈旧引用值。**该注记「无符号变化」的结论本身正确，
  MUST 保留**——它记录的正是「符号变化来自误差曲线而非 `G`」这一已退役的伪发现。Verify:
  `grep -c '2.4567645' src/decompmoe/sphere.py` 返回 0，且结论句仍在。
- [x] 2.5 本节改动 MUST NOT 触及任何行为逻辑。Verify: `git diff src/decompmoe/sphere.py` 中除 docstring 行外
  无代码行改动（人工复核为准）。

## 3. 收口与归档

- [x] 3.1 change 校验。Verify: `openspec validate 2026-10-17-spherical-docstring-drift-and-residual-ratio-protocol-contract --type change --strict` 退出 0 且无 ERROR。
- [x] 3.2 **归档前写台账**。`anchor-ledger --verify` 需要一个文件参数，必须先写台账再校验；
  漏写文件会报 `argument --verify: expected one argument` 并退出 2。Verify:
  `uv run python scripts/run_gates.py anchor-ledger --write .audit/anchor-ledger-spherical-drift.json` 退出 0。
- [x] 3.3 门禁。Verify: `uv run python scripts/run_gates.py --change 2026-10-17-spherical-docstring-drift-and-residual-ratio-protocol-contract`
  末行含 `GATE OK` 且退出码 0。
- [x] 3.4 归档后校验台账与锚点（`req-gov-10`；**禁止重跑 archive**，anchor 丢失须手术式补回）。Verify:
  `uv run python scripts/run_gates.py anchor-ledger --verify .audit/anchor-ledger-spherical-drift.json` 退出 0；
  且 `uv run python scripts/run_gates.py --change 2026-10-17-spherical-docstring-drift-and-residual-ratio-protocol-contract`
  的 `anchor coverage` 门禁行含 `74 anchor(s) across 3 capabilit(ies)`。
  **注**：`run_gates.py` **没有** `--specs` flag（实测 `unrecognized arguments: --specs` 并退出 2），
  不得写成 `run_gates.py --specs`；anchor 覆盖由上述门禁行给出。
- [x] 3.5 确认未越界写入。Verify: `git diff --stat` 不含 `openspec/specs/governance/spec.md`、
  `openspec/specs/wayfinder/spec.md`、`CLAUDE.md` 或 `scripts/lint_*.py`。

## 明确不做（Non-goals）

- 不迁移 `req-gov-6` 的 32 处交叉引用——那是 `2026-10-17-enforce-req-gov-6-cross-reference-citation`
  的任务，两边写集合不相交。
- 不删除 `req-19` 已引用的任何 float64 比值（`1.00× / 1.12× / 1.75× / 3.00×`）——协议 P 下全部复现。
- 不改动 `tests/test_sphere.py::test_spherical_l2_normalize_residual_dimension_dependent_bound`
  的既有断言强度——本 change 只扩宽度集，不收紧任何界。
- 不重命名任何既有 change——包括本 change 自身不使用 `git mv` 借用他人目录。
