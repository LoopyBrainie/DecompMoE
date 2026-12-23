# Design

> **基线**：`17c7ba3`（2026-10-19）。全部实测在该基线上完成，证据脚本可重跑。

## D1 — 归因改为「二分 bracket」，而非「早返回」

**选择**：把 `N_e = 2` 残差的成因写成二分自身的 `break < 1e-13` bracket 加上
其中点返回；显式否认早返回的因果地位。

**理由**（基线 `17c7ba3`）：实测
`canonical_voronoi_angle(2, 16) = 1.5707963162581635`，而
`math.sin` 为 `0.9999999999999999`（`1.0` 之下 2 个 ulp），`_cap_area` 返回
`0.49999997735653384` 而非 `0.5`。早返回只在 `math.sin(theta)` 仍舍入为
`1.0` 的闭区间 `[b, π/2]` 上生效，而该答案位于 `b` 之下 `2.1094237467877974e-14`
rad（95 个 float ulp，基线 `17c7ba3`）处，二分收敛到的是 bracket 中点。

**不采用的替代**：把成因写成「早返回」。它与实现不符，且会把残差归给求积，
而实测残差是 bracket 伪影——正是 `governance` req-gov-5 缺陷类 C2（把 bracket
容差当作根的性质）所禁止的归因。

## D2 — 平台必须命名并量化，否则跨 spec 引用无法落地

**选择**：在 req-6 中写出平台的左缘 `b = 1.5707963162581846`、宽度
`1.0536712e-08` rad = `2^(-53/2)`，并说明它是 `math.sin` 仍舍入为 `1.0` 的
闭区间。

**理由**：`b` 的推导是纯 float64 事实——`sin θ` 舍入为 `1.0` 当且仅当精确
`sin θ ≥ 1 − 2^(-54)`（`1.0` 之下的那个 float 是 `1 − 2^(-53)`，中点按
ties-to-even 归到 `1.0`）；代入 `cos δ = 1 − δ²/2 + O(δ⁴)` 得
`δ²/2 ≤ 2^(-54)`，即 `δ ≤ sqrt(2^(-53))`。二分实测给出
`1.053671194739536e-08`，与闭式 `1.0536712127723509e-08` 的比值为
`1.000000`（差受 `π/2` 附近 `2.22e-16` 的 float 栅格限制，相对 `2.1e-8`）。
不写出这些量，跨 spec 的「the plateau disclosed in `canonical_voronoi_angle`」
只是一句无法核对的指称。

## D3 — 两个相近的数字必须声明为不同量

**选择**：显式声明「到 `π/2` 的绝对距离 `1.0536733e-08`」与「平台宽度
`1.0536712e-08`」是**不同量**，二者相差恰为 `2.11e-14` 的二分超调。

**理由**：原句把 `6.71e-9`（relative to `π/N_e`）称为「到 `π/2` 的距离」，
而 `6.71e-9` 与真正的绝对距离 `1.0537e-8` 相差恰一个因子 `1/(π/2)`。
`governance` req-gov-5 新立的缺陷类 **C6**（同一数值被置于两个不同 frame 标签
下）正针对这一形态；req-6 既然引用该 Requirement ，就必须自己先具名两个
frame。

## D4 — `< 1e-9` 的界按 `N_e` 限定，不整体放弃

**选择**：保留 `< 1e-9` 作为主体声明，但限定为「every `N_e >= 3`」，并把
`N_e = 2` 写成具名例外，附实测值。

**理由**：`N_e = 2` 是 `1/N_e = 0.5` 恰为平台值的唯一退化点，无法用改进
二分解决（根就在 `π/2`），也不该用一个覆盖不到的界把它藏起来。实测（基线
`17c7ba3`）`N_e = 3 / 4 / 8 / 16 / 32 / 64` 的残差为
`2.90e-14 / 2.69e-14 / 2.78e-14 / 1.74e-14 / 6.45e-15 / 2.67e-15`，距界有
三个数量级余量；把界整体放宽到 `2.3e-08` 会同时失去对这六个点的约束力。

## D5 — 只改 spec，不改实现

**选择**：本 change 的写集限于 `openspec/changes/2026-10-19-fix-ne2-plateau-attribution/**`；
主 spec 的正文在 sync 阶段才改。

**理由**：实现侧的正确表述已在 commit `17c7ba3` 落地（`canonical_voronoi_angle`
的 docstring 已写明平台、`N_e = 2` 不落在平台上、以及两个 frame 的区别），
`src/decompmoe/sphere.py` 的可执行行为未变，本 change 无需触碰 `src/`。

## D6 — 每个引用的数字必须带 frame 与参数

**选择**：delta 中每个实测值都携带其 frame（impl-internal / true）与参数
（`N_e`、`signature_dim`）：`2.264347e-08` 必写作「at `signature_dim = 16`」，
并列出它在 `signature_dim = 2 / 8 / 32 / 64` 处的值；`2.91e-14` 与
`2.67e-15` 必写作「at `signature_dim = 16`」；平台宽度用 `≈` 而非 `=`。

**理由**：第一稿把 `2.264347e-08` 写成「the residual at `N_e = 2`」——一个
看上去只依赖 `N_e` 的常数，而它实际随 `signature_dim` 从 `4.74e-09` 变到
`4.70e-08`。这正是 `governance` req-gov-5 缺陷类 **C6**（同一数值被置于两个
不同 frame 标签下）的变体：本次 change 要消灭的缺陷，不能自己先犯。

## D7 — 自由变量不得读作「对所有取值成立」

**选择**：A1 的句子从「`canonical_voronoi_angle(N_e, 2) == π/2` exactly」改为
「targets `π/N_e`, which is `π/2` only at `N_e = 2`」，并补一句「the
IMPLEMENTATION returns a bisection approximation to it, never the exact
root」。

**理由**：句中的 `N_e` 是自由变量，按字面读是「对任意 `N_e`，`d_c = 2` 的
结果是 `π/2`」——而根是 `π/N_e`。它还点名的是**函数**，而函数返回 float，
`canonical_voronoi_angle(2, 2)` 与 `π/2` 相差 `1.053673e-08`。即使原文的
「in exact real arithmetic」限定词覆盖了数学根，函数名仍然使整句可被读成
对实现的断言，而实现不满足它。

## D8 — 跨 spec 引用不得反向指认一个不存在的披露

**选择**：req-6 的「the plateau disclosed in `canonical_voronoi_angle`」保留，
因为实现侧已在 commit `17c7ba3` 与本次配套 commit 中**命名并量化**了平台；
但 req-6 不得再声称 `N_e = 2` 的答案「落在」该平台上。

**理由**：引用成立的前提是披露存在。修复前 `canonical_voronoi_angle` 只以
更粗的「last 1e-7 below pi/2」覆盖该区域，从未命名或量化；现在它给出了
`b`、宽度与成因，引用成真。而「落在平台上」是另一回事，与披露是两件事。

## 范围外（本 change 不处置）

以下均为**本 session 写集之外**的项，按 CLAUDE.md §3 只登记不处置：

- **E — `tests/test_sphere.py::test_canonical_voronoi_angle_not_arctan_shortcut`
  的守卫缺陷**：它对 `inspect.getsource(fn)` 做**朴素子串扫描且含
  docstring**——散文里写 `sqrt` 会误报（本 session 的 docstring 因此改用
  `2^(-53/2)` 绕开），而实现里写 `d_c ** 0.5` 反而绕过。该测试是**既有**
  的，不属本 session 创建；正确修法是把检查限定到 AST body 的 `ast.Call`
  节点。建议单独立项。
- **B4 — `schedule.py::gamma_reset_for_phase4` 的 β 域守卫**：实现与 spec
  一致（`ln(β-1) - ln(32-β)` 与 `ln((β-1)/(32-β))` 相差 1 ulp），缺的是
  spec **未规定**的失败模式契约；加守卫属新增行为契约，需先立 Requirement。
  本 session 已裁定“仅登记”。
- **C4 的全仓部分**：审计指出 req-6 的数值层**完全**无 pytest 守卫
  （M10/M11/M12 三类 spec 篡改全套件 0 失败）。本 change 只把自己改的那几
  个数字锚定（见 tasks 4.4），**未**建设全仓的 spec 数值 lint——那是结构性
  工程，不属本 session。
- **`tests/test_sphere.py` 的 4 条 ruff 告警**（L6 / 711 / 718 / 1063）：在
  HEAD 即存在，非本 session 引入。

## 风险

- **归档吞 anchor**：`openspec archive` 在处理 MODIFIED 块尾边界时会吞掉紧随
  其后的下一行（历史事故）。req-6 之后紧跟的是下一个 Requirement 的
  `<a id="req-…"></a>`。故归档须按 `req-gov-10` 走「写账本 → 归档 → 比对 →
  手术式补回 → 复测」，**禁止重跑 archive** 修复被吞的 anchor。
- **与并发 session 的写集**：`src/decompmoe/sphere.py` 与 `src/decompmoe/config.py`
  当前由另一 session 在写。本 change 的写集与之零重叠；主 spec 的正文改动
  只在 sync/archive 发生，届时须确认对方工作树已落定，否则 `run_gates.py`
  会按 `req-gov-8` 报 `GATE RESULT INVALID`（exit 2，不可读作通过）。

## 回滚

`git revert` 本 change 的单个 commit 即可恢复 spec 原状；无数据或 API 迁移。
