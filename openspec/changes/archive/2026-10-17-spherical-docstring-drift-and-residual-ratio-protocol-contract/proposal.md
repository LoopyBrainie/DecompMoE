# Proposal

## Why

七处缺陷同源于一个习惯：**代码或文档改过之后，没有任何一处强制「引用的数字必须带着产生它的协议」**。
有的地方 docstring 描述的机制与实现相反，有的地方同一物理量存两份各自漂移的副本，
有的地方真相源引用了一组只有写它的人才知道的实验条件下的数字。

最硬的一条证据在本轮实测中当场出现。`openspec/specs/decompmoe-skeleton/spec.md` 的 `req-19`
引用了一组 `4·eps` 残差比值。同一份代码、同一台机器、同一组宽度，只因每个 cell 在共享随机流中的
**位置**不同，`d_c = 16384` 的 float64 读数就给出三个不同值：

| 协议（`HEAD` `bdd7707` 工作树实测） | float64 `d_c=16384` | float32 `d_c=4096` | float32 `d_c=16384` |
|---|---|---|---|
| 守护测试精确协议（`16384` 追加到流尾） | **3.000×** | 1.125× | **2.000×** |
| 独立审计所用协议 | 3.500× | 1.000× | 1.750× |
| 全部 dtype 连成一条流 | 3.750× | 1.125× | 2.000× |

对照 `req-19` 现引用的值：float64 的四个值 `1.00× / 1.12× / 1.75× / 3.00×` 在守护协议下**全部复现**，
不是错误；float32「`d_c = 4096` 首超」也复现（1.125× > 1）。但 **float32 `d_c = 16384` 引用 `1.75×`，
在守护协议下实测为 `2.000×`**，只有独立审计那套流位置才得到 `1.75×`。

即：`req-19` 同一句话里的 float64 条目与 float32 条目，**出自不同的随机流位置**。这不是笔误，
是「协议从未被写下」的直接后果。本 change 用一个 Scenario 把协议变成规范义务，
并按协议 P 更正那一个确实不复现的数值。

其余六处：

- `src/decompmoe/sphere.py` 模块 docstring 断言输出范数「exactly `1.0`」，而 `req-19` **逐字禁止**
  把该 Scenario 重述为裸 `==`，并声明它只在精确实数算术下成立；同文件函数 docstring 已写合规形式，
  模块 docstring 与自己的邻居都不一致。
- `src/decompmoe/sphere.py` 与 `tests/test_sphere.py` 都断言 `_cap_area` 用「单 8 点 Gauss–Legendre
  面板、无细分」。实际路径是 `_cap_area` → `_betainc_regularized` → `_adaptive_gauss_legendre`，
  后者比较 8 点与 16 点面板并二分到 `_QUAD_RTOL`。**描述与实现相反**：假理由比没有理由更危险，
  它让后继者以为存在一个尚未修复的求积缺陷。
- 同一物理量 `G'` 与 `g''` 在 `src/decompmoe/sphere.py` 与 `tests/test_sphere.py` 各存一份，
  **两份都不全对**；派生量 `5σ` 两边一致只是因为 `0.011%` 的差被四舍五入吃掉。
- `src/decompmoe/sphere.py` 历史注记引用陈旧数值，但其「无符号变化」的结论本身正确。
- `scripts/census_req_citations.py` 的 stdout 在非 UTF-8 控制台上抛 `UnicodeEncodeError` 并非零退出，
  **在任何 CI 语义下都被判为失败**，使依赖它的基线复核不可信。
- `wayfinder/tickets/WF-1.md` 两处 hunk 删掉 `(historical, …)` 标注却**保留被取代的旧值 `1/128` 正文**，
  制造 `CLAUDE.md` §8 明列的第三条污染通道，且现有门禁对此不敏感。

本 change 与 `2026-10-17-enforce-req-gov-6-cross-reference-citation` **无依赖**：那边做
`req-gov-6` 交叉引用执法的 32 处迁移，本边做 docstring 机制更正与残差比值协议契约。
两边的写集合不相交，可各自独立归档。

## What Changes

- **`req-19` 新增协议义务 Scenario**，并把协议 P 的六个字段（分布、宽度、每次抽样行数、抽样次数、
  种子及其施加位置、宽度顺序、聚合统计量）**写进引用比值的那个 Scenario 本身**。
- **按协议 P 更正 float32 `d_c = 16384` 的引用值**：`1.75×` → `2.00×`。float64 四个值与
  float32 「`d_c = 4096` 首超」在协议 P 下复现，**保持不变**。
- 删除 `src/decompmoe/sphere.py` 模块 docstring 的「exactly `1.0`」裸等式，改为与同文件函数
  docstring 一致的 `≤ 1` 加单调性写法。
- 更正两处积分机制描述；**保留**「勿用有限差分读曲率」的劝阻，把理由由假机制陈述换成真范围陈述。
- `G'` 与 `g''` 的实测值收敛到 `tests/test_sphere.py` 单一真值来源，`src/decompmoe/sphere.py` 引用之。
- 更新 `src/decompmoe/sphere.py` 历史注记的陈旧引用值；「无符号变化」的结论保持不变。
- `scripts/census_req_citations.py` 的 stdout 改为 UTF-8，使清点在非 UTF-8 控制台上退出码可信、
  清单不被截断。
- 恢复 `wayfinder/tickets/WF-1.md` 两处 `(historical, …)` 标注，**正文旧值 `1/128` 不动**。
- 裁定 `src/decompmoe/gating.py` 工作树 hunk 的归属，并把 `.gitignore` 的 `.pi-glla/` 与 `.pi/`
  两行纳入提交范围。

## Modified Capabilities

- `decompmoe-skeleton`: `req-19` Spherical L2 Normalization **新增一个 Scenario**（引用比值必须可从
  Scenario 本身复算），并**更正该 Scenario 内 float32 `d_c = 16384` 的一个数值**。
  其余既有 Scenario 的正文、数值与 SHALL 语义逐字未变。逐条列于本 change 的
  `specs/decompmoe-skeleton/spec.md`。

## Impact

- **写集合**：`src/decompmoe/sphere.py`、`tests/test_sphere.py`、`scripts/census_req_citations.py`、
  `wayfinder/tickets/WF-1.md`、`openspec/specs/decompmoe-skeleton/spec.md`、`.gitignore`。
- **不触碰**：`2026-10-17-enforce-req-gov-6-cross-reference-citation` 的任何制品，
  `openspec/specs/governance/spec.md`、`openspec/specs/wayfinder/spec.md`、`CLAUDE.md`、`scripts/lint_*.py`。
  与另一活跃 session 的写集合不相交。
- **锚点不变**：本 change 只新增 Scenario、更正 Scenario 内一个数值，**不新增 Requirement**，
  故 Requirement anchor 数 MUST 保持 **74**。
- **不弱化验收**：`tests/test_sphere.py::test_spherical_l2_normalize_residual_dimension_dependent_bound`
  的既有断言只放宽不收紧；`4·eps` 在 MVP 宽度上的 4-ulp 包络断言保持原样。
