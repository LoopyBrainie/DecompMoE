# Design

## Context

协议 P 生效后，`req-19` 的 Scenario 有两类数字：

- **受协议管辖的**：那 6 个 `req-19` 的 `4·eps` 比值，协议 P 的八项字段就写在它们旁边。
- **不受管辖的**：同一段里的 MVP 最坏观测值，与 spec 自述的守护宽度集。

后两类之所以此前无人察觉，是因为**没有规则要求它们带协议**。现在规则存在了，它们要么跟上，
要么被指出。本 change 让它们跟上。

## Decisions

### D1 — `6.6613e-16` 按协议 P 重述为 `4.4409e-16`，而不是补记它的原始行数

两个选项：

| 选项 | 处置 | 代价 |
|---|---|---|
| A | 改为协议 P 的读数 `4.4409e-16` | 观测到的「最坏值」变小，但这正是协议 P 下真实的最坏值 |
| B | 保留 `6.6613e-16`，在 `req-19` 的协议 P 里补记它取自 16384 行 | 同一段落出现两套行数，协议再次分裂 |

**选 A。** 本仓 `scripts/verify_residual_ratio_protocol.py` 的宽度集是
`(8, 16, 32, 128, 512, 1024, 4096, 16384)`，其中 `d_c = 16` 的行数固定为 256。
B 会让 `req-19` 的协议 P 出现「某些数字用 256 行、某些用 16384 行」的例外，而例外正是本仓
`CLAUDE.md` §8 点名的污染形态。A 丢掉的不是事实——`6.6613e-16` 作为「更大样本下可达
3 ulp」这一观察，已由 `tests/test_sphere.py::test_extreme_value_aggregation_is_monotone_in_row_count`
以 `rows=16384 → 3.000 ulp` 的形式**在测试中**保留，spec 只保留协议 P 下的读数。

### D2 — 宽度集补 `16384`，不缩回 7 个

上一条 change 扩 `dims` 时漏改了 spec 的枚举。两个反方向都不对：

- **缩回 `req-19` 的 7 个** —— 那会让本 Scenario 引用的 `3.00×` 与 `2.00×` 变成
  「quoted but absent from the guard」，直接违反它自己的 MUST，且丢掉真实存在的观测。
- **把测试改回 7 个** —— 那会让 `req-19` 协议 P 的 `verify_residual_ratio_protocol.py` 的
  `d_c = 16384` 条目失去执行者，协议 P 的宽度集与脚本脱钩。

补 spec 是唯一三者自洽的方向。

### D3 — `QUOTED` 增加 `(float64, 16)`，且比值容差不放宽

`QUOTED` 目前只钉比值。`(float64, 16)` 的比值是 `0.500×`（`4.4409e-16 / 8.88e-16`），
加入后该宽度进入机器检查。

`QUOTED_TOL = 0.005 + 1e-9` **保持不变**。它之所以是 0.005，是因为 spec 把 float64 系列
印到两位小数（`1.12` 实测 1.125，属截断），半 ulp 是能接受正确测量的最紧容差。
本次新增的 `0.500` 恰好整除，不依赖容差。

### D4 — 本 change 不改 `tests/` 与 `src/`

审查另报出 `src/decompmoe/sphere.py` 的 `G''` 区间数值错误、有限差分步长数字、
`census_req_citations.py` 的 docstring 字符错误，以及一个缺机器检查的单调性 MUST。
前两项与 docstring 属**代码注释**层，已在代码层直接修正并随代码提交；
单调性 MUST 属 `tests/`，已在 `tests/test_sphere.py` 新增
`test_extreme_value_aggregation_is_monotone_in_row_count` 守护。

把代码注释的修正塞进一条 spec-only 的 change 会让该 change 的写集合失真，
而 `CLAUDE.md` §3 要求制品忠实描述其写集合。故此处分界：spec 归本 change，
代码归代码提交。

## Risks

- **重述观测值可能被视为「把数字改小」。** 实测可复核：协议 P 的
  `scripts/verify_residual_ratio_protocol.py` 在 `d_c = 16` 输出 `0.500×`
  （= `4.4409e-16`），而 `rows=16384` 时为 `3.000×`（= `6.6613e-16`）。两者都是真值，
  差别只在行数，而行数现在写在协议里。
- **归档时的 anchor 风险。** 本 change 只更正既有 Scenario 内的值，不新增 Requirement，
  但归档合并仍可能吞掉相邻 anchor。按 `req-gov-10`：写台账 → 归档 → 比对 →
  手术式补回 → 复测，**禁止重跑 archive**。
