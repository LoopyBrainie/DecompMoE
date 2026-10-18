# Proposal

## Why

`2026-10-17-spherical-docstring-drift-and-residual-ratio-protocol-contract` 把「测量协议 P」
写进了 `req-19` 的 Scenario，使该段落里所有引用数字第一次带上产生它的条件。协议一落地，
同一段落里两个**未跟上**的引用值就暴露了——它们此前与协议并存却不受协议管辖：

1. **MVP 最坏观测值 `6.6613e-16` 复算不出来。** 该段紧接着就声明了协议 P（seed、嵌套顺序、
   256 行 × 20 次），而 `req-19` 的协议 P 下 `d_c = 16`（float64）实测为 `4.4409e-16`。`6.6613e-16`
   是 **3 ulp**，本仓 `d_c = 16` 下需要 **16384 行**才能观测到（`tests/test_sphere.py` 的
   新单调性测试直接量到了这个跃迁：`rows=256 → 2.000 ulp`，`rows=16384 → 3.000 ulp`）。
   它不是编造值，而是一个**来自另一组行数**的合法观测——正是本 change 要消灭的那类
   「协议从未写下」现象，只不过这次发生在绝对值而非比值上。

2. **spec 自述的守护宽度集漏了 `16384`。** 上一条 change 把 `tests/test_sphere.py` 的
   `dims` 扩为 8 个宽度并追加 `16384`，但 `req-19` 正文仍写
   `dim ∈ {8, 16, 32, 128, 512, 1024, 4096}`。而 `16384` 正是同一 Scenario 引用了
   `3.00×`（float64）与 `2.00×`（float32）的宽度。按该 Scenario 自己新立的 MUST
   （「每个引用宽度 MUST 出现在守护测试的扫描集中」）逐字读，spec 的陈述与它自己的
   条款直接冲突：**代码侧扫了 16384，spec 侧说没扫**。

第 2 条是上一条 change 直接引入的漏改——扩宽度集时改了代码、没改 spec 的对应枚举。
第 1 条是上一条 change 使其显形的既存不一致。两者都不需要新行为，只需要让真相源
与它自己声明的协议对齐。

## What Changes

- `req-19` 的 MVP 最坏观测值由 `6.6613e-16` 重述为 `4.4409e-16`，即协议 P 在
  `req-19` 的 `d_c = 16`（float64，256 行 × 20 次）下的实测值。
- `req-19` 自述的守护宽度集补上 `16384`，与 `tests/test_sphere.py` 的 `dims` 一致。
- `scripts/verify_residual_ratio_protocol.py` 的 `QUOTED` 增加 `(float64, 16)` 条目，
  使该绝对值进入机器检查的覆盖范围。

## Modified Capabilities

- `decompmoe-skeleton`: `req-19` Spherical L2 Normalization **更正两处引用值**——
  一个绝对观测值与一个宽度集枚举。其余正文、数值与 SHALL 语义逐字未变。

## Impact

- **写集合**：`openspec/specs/decompmoe-skeleton/spec.md`、
  `scripts/verify_residual_ratio_protocol.py`。
- **不触碰**：`tests/`、`src/`、`scripts/lint_*.py`、`openspec/specs/wayfinder/spec.md`、
  `openspec/specs/governance/spec.md`、`CLAUDE.md`。
- **锚点不变**：只更正既有 Scenario 内两个值，**不新增 Requirement**，
  Requirement anchor 数 MUST 保持 **74**。
- **不弱化验收**：守护测试的两条界（`worst <= dim*eps`、MVP 的 4-ulp 包络）保持原样；
  `4·eps` 在 MVP 宽度上的 bare `==` 断言保持原样。`4.4409e-16 < 8.88e-16`，
  改后的观测值仍在 4-ulp 包络内。
