# 审计复算与修正文本 · DecompMoE

**复算对象**：`.audit/session-review-2026-10-26/01-spec-math-audit.md` §2 的 F-01 … F-08
**复算基准 HEAD**：`4f3fd3d93d221dbad81e3fc507bc3d19dfb3845c`（`dev`）
**报告的测量点**：`454b03097c82a19d4e372d8d1eaa36e6cf1b096a`
**复算日期**：2026-10-26
**复算者角色**：独立复算员（只读仓库；本次未修改任何被版本控制的文件）

---

## 0. 范围、方法与两点程序性说明

### 0.1 HEAD 漂移处理

报告在 `454b030` 上测量，本次在 `4f3fd3d` 上复算。两者之间 `openspec/specs/**`、`src/**`、`tests/**` 的差异为：

```
openspec/specs/governance/spec.md | 63 ++++   (仅在文件末尾追加 req-gov-17)
tests/test_lint_ticket_drift.py   | 407 ++++
tests/test_ticket_drift.py        | 638 ++++
```

本报告 8 条 finding 所指的**全部被引用文本逐行未变**（已对 `openspec/specs/governance/spec.md` 第 28 / 30 / 63 行做 md5 比对：IDENTICAL）。故本文件的全部判定对两个 HEAD 同时成立。

### 0.2 精度纪律：对报告 §1.3 的一处技术性更正

报告 §1.3 要求「不要用 `mp.mpf(repr(x))`，要用 `mp.mpf(Decimal(x))`」。实测：**mpmath 1.3.0 的 `mp.mpf` 直接拒绝 `Decimal`**（`TypeError: cannot create mpf from Decimal(...)`）。而 `mp.mpf(<python float>)` 本身**已经是精确转换**——mpmath 把 float 按其二进制精确值展开，非最短往返十进制：

```
mp.mpf(15.999600000000001)               ==  mp.mpf(str(Decimal(15.999600000000001)))
                                        ==  15.9996000000000009322320693172514438629150390625
mp.mpf(repr(15.999600000000001))         ==  15.999600000000001          <-- 唯一丢失低位的写法
```

因此本轮采用的规则是：**float64 → mpmath 用 `mp.mpf(x)`（等价于 `mp.mpf(str(Decimal(x)))`），绝不用 `mp.mpf(repr(x))`**。报告的**结论**成立，但它给出的替代写法在 mpmath 1.3.0 上不可执行——这是一处需要更正的操作指引，不是结论错误。

### 0.3 复算环境与入口

全部经 `uv run python` 执行（Python 3.13.15，torch 2.12.1+cu130，mpmath 1.3.0）。脚本全部置于 `/tmp/vfy2/`（仓库外），逐条对应：

| 脚本 | 覆盖 finding | 关键输出 |
|---|---|---|
| `f01.py` | F-01 | `‖C_t‖₂ = 0.0` |
| `f0304.py` / `f03b.py` / `f04b.py` | F-03 / F-04 | `σ(γ*)`、`γ*`、两个空间的裕度与比值 |
| `f02.py` / `f02b.py` / `f02c.py` / `f02d.py` | F-02 | 四种残差读法 × 两种网格 |
| `f0507.py` / `f05b.py` | F-05 | γ-reset 闭式与容差 |
| `f06.py` / `f06b.py` | F-06 | 两条复现路径的 spread / SD |
| `f07b.py` / `f07c.py` | F-07 | AST 调用点普查 |
| `f08.py` | F-08 | 三个 `(N_e, d_c)` 的实现输出 vs 规范根 |

---

## F-01 — wayfinder req-5 的单位范数断言无条件成立，与 skeleton req-7 正面冲突

### 报告声称

`openspec/specs/wayfinder/spec.md:85-87` 的 Scenario 无条件断言 `‖C_t^l‖₂ = 1`；在 `H_kv=8`、四头 `+e₀` 四头 `−e₀`、`K=V=0` 的构造下 `extract_C` 返回 `‖C_t‖₂ = 0.0`，差值 `1.0`，比 float32 eps32 大约 7 个数量级。

### 我的复算

```
per-head ||z^{l,h}||_2 (all equal 1.0 by construction): [1.0]*8
extract_C out shape: (1, 1, 16)
||C_t||_2        : 0.0
|0.0 - 1.0|      : 1.0
float32 eps32    : 1.1920928955078125e-07
gap / eps32      : 8388608.0
||z_bar||_2      : 0.0   (eps = 1e-6)
```

**完全复现**。`|0.0 − 1.0| = 1.0` 是 float32 eps32 的 `8.39×10⁶` 倍（≈6.9 个数量级——报告的「约 7 个数量级」成立）。

同时核验了报告的两条补充断言：
- `extract_C` 的 step (4) 确为 `spherical_l2_normalize(z_bar, eps=1e-6)`，分母 `max(‖z̄‖, ε)` 在 `‖z̄‖ < ε` 时不归一化 ⇒ 输出范数 `‖z̄‖/ε < 1`，极端为 0 —— **成立**。
- `decompmoe-skeleton` req-7 已把同一断言收窄为「条件在 **cross-head mean** `z̄` 上」并逐字记录了该反例 —— **成立**（`openspec/specs/decompmoe-skeleton/spec.md:164-166`）。
- 漂移方向：**wayfinder 侧是后漂移侧** —— skeleton req-7 的文本明确写「This Scenario previously asserted unit norm **unconditionally**, which contradicted req-19」，而 wayfinder req-5 仍保留该无条件形态 —— **成立**。

**修正一处引用**：skeleton req-7 所指的 `req-19` 是 **`decompmoe-skeleton` req-19**（"Spherical L2 Normalization — max(…z…, ε) Formula"），**不是** `wayfinder` req-19（后者是 "Six Baseline Set On 4070 MVP"）。修正文本必须引用 peer capability 侧。

### 判定

**AGREE**。定性结论、数字、漂移方向全部成立；唯一需修正的是引用对象（`decompmoe-skeleton` req-19）。

### 修正文本（可直接替换的完整段落）

**文件**：`openspec/specs/wayfinder/spec.md`，req-5 "Scenario: Output stays on the unit sphere"（第 85–87 行）。

**原文**：
```markdown
#### Scenario: Output stays on the unit sphere
- **WHEN** the pipeline produces `C_t^l`
- **THEN** `||C_t^l||₂ = 1` (within floating-point tolerance) and `C_t^l ∈ S^{d_c−1}`
```

**改为**：
```markdown
#### Scenario: Output stays on the unit sphere
- **WHEN** the pipeline produces `C_t^l`
- **THEN** `||C_t^l||₂ = 1` (within floating-point tolerance) and `C_t^l ∈ S^{d_c−1}` — **provided the cross-head mean** `z̄_t^l = (1/H_kv) · Σ_h C_t^{l,h}` **satisfies `‖z̄_t^l‖₂ ≥ ε` with `ε = 1e-6`** (the `ε` of this Requirement's step (4) `C_t^l = z̄_t^l / max(‖z̄_t^l‖₂, ε)`, whose value is pinned by `decompmoe-skeleton` req-19 "Spherical L2 Normalization — max(…z…, ε) Formula"). This precondition is normative, not a caveat, and it MUST be stated on the **mean** rather than on the per-head terms: conditioning on the per-head norms `‖z_t^{l,h}‖₂ ≥ ε` is **insufficient**, because step (4) divides by `max(‖z̄_t^l‖₂, ε)` and the quantity that decides the output norm is `‖z̄_t^l‖₂`, not any individual `‖z_t^{l,h}‖₂`. At `H_kv = 8` with four heads projecting to `+e₀` and four to `−e₀` (every `‖z_t^{l,h}‖₂ = 1.0`, so the per-head form of the precondition is satisfied) the cross-head mean is exactly `0` and the pipeline returns `‖C_t^l‖₂ = 0.0` — a measured value, reproducible as `extract_C(K = 0, V = 0, W_K = 0, W_V = 0, b = [+e₀]×4 ++ [−e₀]×4, H_kv = 8, d_c = 16)`, which is `1.0` away from the asserted `1.0` and `8.39×10⁶` float32 epsilons (`eps32 = 1.1920928955078125e-07`) wide of it. The sub-unit regime `0 < ‖z̄_t^l‖₂ < ε` (output norm `‖z̄‖₂ / ε < 1`) is a separate, sufficient-to-violate case, subsumed by the mean form. This Scenario previously asserted unit norm **unconditionally**, which contradicted `decompmoe-skeleton` req-19; an earlier revision of this same correction conditioned on the per-head norms and was still falsifiable, which is why the condition is now on `z̄`.
```

**provenance 三要素自检**（`governance` req-gov-5）：

| 要素 | 落点 |
|---|---|
| (a) 值 | `‖C_t^l‖₂ = 0.0`；`1.0`（差值）；`8.39×10⁶`；`eps32 = 1.1920928955078125e-07` |
| (b) 决定该值的量 | step (4) 的分母 `max(‖z̄_t^l‖₂, ε)`；反例由 `H_kv = 8`、每头范数 `1.0`、跨头均值恰为 `0` 决定 |
| (c) 重算入口 | `extract_C(K=0, V=0, W_K=0, W_V=0, b=[+e₀]×4 ++ [−e₀]×4, H_kv=8, d_c=16)`（`decompmoe.extraction.extract_C`） |

**与 peer capability 的一致性**：`decompmoe-skeleton` req-7 的 "Output shape on unit sphere" Scenario 已用同一条件、同一反例、同一措辞（"Conditioning on the per-head norms is **insufficient**"）。本修正文本与之**同形**，两侧无冲突；`wayfinder` req-5 的**正文**（step 2 / step 4 公式）本来就带 `max(·, ε)`，故修正只落在 Scenario 的断言层，不触碰公式。

### 需要改的实现或测试

**否**。`src/decompmoe/extraction.py::extract_C` 的行为就是 spec 正文所写的四步流水线，实现正确；缺陷在 spec 的 Scenario 断言层。**可选**（非本 finding 范围）：`tests/test_extraction.py` 目前没有一条断言覆盖 `H_kv=8` 的 `±e₀` 反例，若希望该条件被机器守护，可加一条断言 `‖C‖₂ == 0.0` 的退化测试——但这属于新增强度，不是本 finding 的修复义务。

---

## F-02 — skeleton req-6 的 `d_c=2` 残差「平坦」声明在其自述的扫描域上不成立

### 报告声称

`openspec/specs/decompmoe-skeleton/spec.md:157` 的 9 点扫描「平坦于 ≤ 3.23e-16」、实测最大 `3.2294e-16` @ 81.34°、稠密 2001 点扫描 `≤ 3.3798e-16` **均不可复现**；报告给出两种读法（A：`_cap_area(θ,2)` vs 精确 `G`；B：`_betainc_regularized` vs 精确 `betainc`），并断言「两种读法都无法产生 spec 的字面量」与「spec 自身内部不自洽」。

### 我的复算

报告只穷举了两种读法。我把 spec 那句 "Measured against exact `G` at the identical float argument the implementation consumed" 逐字拆开，发现**还有第三种读法**，它恰好产生 spec 的字面量：

**读法 R2 = `0.5·I_x^{impl}` vs `0.5·I_x^{exact}`（在实现消费的同一个 float `x = sin²θ` 上）**

```
        deg          R1 cap-vs-th/pi (mp)            R2 cap-vs-G(same x)              R3 I-vs-I(same x)
    1.00000           3.058803e-19                   7.956419e-19                   1.591284e-18
   20.00000           5.538445e-17                   5.331993e-17                   1.066399e-16
   37.00000           9.174211e-17                   8.640685e-17                   1.728137e-16
   60.00000           2.039948e-16                   1.997418e-16                   3.994836e-16
   81.34000           2.772021e-16                   3.229401e-16                   6.458802e-16
   89.00000           4.909540e-16                   1.889199e-16                   3.778399e-16
   89.90000           2.866490e-16                   2.198565e-16                   4.397131e-16
   89.99900           2.065329e-13                   2.157888e-16                   4.315776e-16
   89.99999           3.797583e-11                   1.942159e-16                   3.884319e-16

  R1 (cap vs th/pi)   9-pt max = 3.797583e-11 @ 89.99999 deg
  R2 (cap vs G@same x) 9-pt max = 3.229401e-16 @ 81.34 deg      <-- spec 字面量 3.2294e-16
  R3 (I vs I@same x)   9-pt max = 6.458802e-16 @ 81.34 deg      <-- 恰为 R2 的 2 倍
```

- spec 字面量 `3.2294e-16 at 81.34°` = **R2 的最大值 `3.229401e-16`** —— **逐位吻合**。
- 稠密 2001 点扫描：

```
numpy.linspace(0,90,2001) deg    max R2 = 3.379795e-16 @ 81.8550 deg    <-- spec 字面量 ≤ 3.3798e-16
numpy.linspace(0,pi/2,2001) rad  max R2 = 3.379795e-16 @ 81.8550 deg
i*(pi/2)/2000 rad                max R2 = 3.379795e-16 @ 81.8550 deg
i*(90/2000) deg                  max R2 = 3.379795e-16 @ 81.8550 deg
torch.linspace(0,90,2001) deg    max R2 = 3.429227e-16 @ 82.1700 deg    <-- 超出上界 1.5%
torch.linspace(0,pi/2,2001) rad  max R2 = 3.336466e-16 @ 85.7700 deg
```

- spec 同句引用的 `3.7976e-11` / `7.60e-11`：**逐位复现**（实测 `3.797579e-11` 绝对 / `7.595159e-11` 相对）。

**结论**：spec 的两个字面量**在它自己命名的参考系下完全成立**；报告的两种读法都落在这个参考系之外（R1 是「对 θ/π 参数化」的读法，R3 是「在 `I_x` 层」的读法，恰好比 spec 的量放大 2 倍）。因此：

- 报告的核心断言「两种读法都无法产生 spec 的字面量」——**不成立**。
- 报告的补充断言「spec 自身内部不自洽」——**不成立**。spec 原句已经**显式命名了两个参考系**："Measured against exact `G` at the identical float argument … the residual is flat at ≤ 3.23e-16 across this Scenario's own 9-point sweep" 与 "**against `θ/π`** it rises to `7.60e-11` relative to `θ/π` … at `θ = 89.99999°`"。两子句不互斥：前者在 89.99999° 处也只有 `1.94e-16`（≤ 3.23e-16），后者是**换了参考系**之后的读数，且 spec 自己把差异归因于 argument-conditioning（`x = sin²θ` 在 `π/2` 附近继承 `1 − x` 的 float64 误差）——实测 `R1` 与 `R2` 在 89.99999° 处分别为 `3.7976e-11` 与 `1.94e-16`，正是 spec 所描述的「两个参考系差 ~5 个数量级」。

**报告数字中的两处偏差**（不影响判定，但影响「可复现性」的表述）：

1. 报告的读法 A 在 81.34° 处给 `2.95147e-16`，实测 `2.772021e-16`（`mp` 参考）或 `2.775558e-16`（float 参考）；读法 B 给 `6.8177e-16`，实测 `6.458802e-16`。报告的数值本身未用 spec 的读法，无法直接对账——但这不影响结论，因为 spec 的字面量另有读法且逐位吻合。
2. 报告的稠密扫描最大值 `1.16489e-14 @ 89.9100°` 落在 torch/numpy 两种 `linspace` 之间，网格构造未声明，数值对不上任何一种构造。

### 判定

**DISAGREE**（核心结论错误：spec 的字面量可复现且 spec 自洽）。

**但附带一个真实的、可修的次生缺陷**：稠密上界 `≤ 3.3798e-16` 是**网格构造相关**的——用 `numpy.linspace(0°, 90°, 2001)` 或 `θ_i = i·(90°/2000)` 构造得 `3.379795e-16`（吻合），但用 **`torch.linspace(0°, 90°, 2001)`**（本仓首选张量库的自然写法）得 `3.429227e-16`，**超出 spec 写下的上界 1.5%**。spec 未声明网格构造，违反 `governance` req-gov-5 (c)「重算入口」。

### 修正文本

**F-02 的核心断言不成立 ⇒ spec 的数字与 `≤ 3.23e-16` / `3.2294e-16` / `≤ 3.3798e-16` 三个字面量一律不改。** 只做一处「可复现性」补充。

**文件**：`openspec/specs/decompmoe-skeleton/spec.md`，req-6 "Scenario: d_c = 2 affine degeneration"（第 157 行段落的末句）。

**在该 Scenario 末尾追加**（接在 "…so that a regression in the quadrature surfaces as a test failure instead of passing silently behind the conditioning band." 之后）：

```markdown
**AND** the dense sweep MUST be constructed as `θ_i = i · (90° / 2000)` for `i = 1 … 2000` (equivalently `numpy.linspace(0°, 90°, 2001)`), because the cap-area residual is grid-sensitive at the `1e-16` level and the quoted bound is not grid-independent: measured against exact `G` at the identical float argument `x = sin²θ` (mpmath `betainc(½, ½, 0, x, regularized=True)`, `dps = 80`), the `numpy.linspace` grid yields the quoted maximum `3.379795e-16` at `81.855°`, whereas a `torch.linspace(0°, 90°, 2001)` grid yields `3.429227e-16` at `82.17°` — `1.5%` above the quoted bound — so a re-runner MUST name the grid construction it used. Recomputation entry point: `decompmoe.sphere._cap_area(θ, 2)` against `½ · I_{sin²θ}(½, ½)` at the same float `x`.
```

**provenance 三要素自检**：(a) `3.379795e-16` / `81.855°` / `3.429227e-16` / `82.17°` / `1.5%`；(b) 残差 = cap-area 残差在**同一 float `x`** 上对精确 `G`；网格构造决定极大值位置；(c) `decompmoe.sphere._cap_area` + mpmath `betainc(½, ½, 0, x, regularized=True)`。

**与 peer capability 的一致性**：本补充只约束**测量协议**，不改动任何被 peer 引用的数值。`governance` req-gov-1 义务 4 / `wayfinder` req-11 均未引用 `d_c = 2` 的残差，故无跨 spec 冲突。

### 需要改的实现或测试

**否**（`src/decompmoe/sphere.py::_cap_area` 与 `_betainc_regularized` 的行为与 spec 一致）。**可选**：`tests/test_sphere.py` 目前没有针对 `d_c = 2` 的「同一 float `x` 残差」回归守卫；若要机器化，可加一条把 `3.379795e-16` 上界（连同网格构造）钉在测试里——但这是新增强度，不是本 finding 的修复义务。

---

## F-03 — wayfinder req-24 的 `γ*` σ 标注错误，并使派生的 `−2.0e-6` 裕度偏离真值 8 倍

### 报告声称

`openspec/specs/wayfinder/spec.md:717` 的 `γ* = logit(0.49841943…) = −0.006319770250253427` 左半段为假；派生的 `−2.0e-6` 裕度实为 `−2.51e-7`（7.97× 差）；`src/decompmoe/schedule.py:153` 复刻同一错误标注。

### 我的复算

**饱和阈值的 governing equation**：`β^param(γ*) = cap`，其中 `cap = phase_beta_max(3, 55_999) = 15.9996`（spec 钉住的字面量），`β^param(γ) = 0.1 + 31.9·σ(γ)`。

```
exact decimal 15.9996            cap=15.9996   sigma*=0.49842006269592476489   gamma*=-0.006319770250253492893598   |dLIT|=6.58936e-17
float64 phase_beta_max(3,55999)  cap=15.99960000000000093223  sigma*=0.49842006269592479411  gamma*=-0.006319770250253375998128  |dLIT|=5.10019e-17
float32 cap                      cap=15.99960041046142578125  sigma*=0.49842007556305409973  gamma*=-0.006319718781222249366005  |dLIT|=5.1469e-8
float64 16.0 (phase-3 hi)        cap=16.0      sigma*=0.49843260188087774295  gamma*=-0.006269613013595396147206  |dLIT|=5.01572e-5

spec gamma* literal            = -0.006319770250253427
logit^-1(spec gamma*)          = 0.4984200626959247813635172
spec's sigma label 0.49841943  = 0.49841943
|sigma_label - logit^-1(LIT)|  = 6.3269592e-7
```

**判定要点**：

1. **σ 标注错误 —— 成立。** governing equation 给出 `σ(γ*) = (cap − 0.1)/31.9 = 0.49842006269592476489`（exact-decimal cap）；spec 写的 `0.49841943…` 与之差 `6.33e-7`。而 `logit(0.49841943) = −0.00632230105923231377`，与 spec 给出的 `γ*` 差 `2.53e-6` ⇒ **spec 的等式左半段为假**，报告结论正确。
2. **γ* 的数值本身 —— 成立（报告正确）。** spec 的字面量 `−0.006319770250253427` 与 exact-decimal cap 下的精确 `γ*` 差 `6.59e-17`（float64 噪声级）；与 float64 路径 `−0.006319770250253539` 差 `4.61e-17`。故 `γ*` 数值**无需改动**。
3. **`−2.0e-6` 裕度 —— 成立，且报告的量级判断正确**：

```
logit(0.498420)               = -0.00632002103645670379573910238301
margin vs gamma*   (correct)  = -2.50786203416e-7        <-- 真值
margin vs spec's own gamma*   = -2.50786203277e-7
margin vs logit(0.49841943)   = +2.28002277561e-6        <-- 报告写成 -2.2800228e-06（符号笔误）
spec claims -2.0e-6 ; |correct| = 2.50786e-7   ratio to 2.0e-6 = 0.1253931
```

报告的结论「`−2.0e-6` 与真值差 7.97×」**成立**（`2.0e-6 / 2.51e-7 = 7.97`）。但报告的推论「`−2.0e-6` 只有在把 `γ*` 换成 `logit(0.49841943)` 时才成立」**不成立**：该替换给出的是 `+2.2800228e-6`（正号，且量级 `2.28e-6`），仍不等于 `−2.0e-6`。**两种读法都产生不出 `−2.0e-6` 这个字面量**——它是一个无来源的数值。

4. **实现副本 —— 成立。** `src/decompmoe/schedule.py:153` 逐字复刻了 `γ* = logit(0.49841943…) = −0.006319770250253427`，并在第 158 行复刻了 `margin −2.0e-6`。

### 判定

**AGREE**（定性结论与主要数字成立）。附带两点报告自身的偏差：其「−2.28e-6」的符号写反；其「`−2.0e-6` 只在错误 γ* 下成立」的推论不成立（应为「两种读法都产生不出它」）。

### 修正文本（可直接替换的完整段落）

**文件**：`openspec/specs/wayfinder/spec.md`，req-24 "Scenario: Phase-2 entry γ reset saturates the operational clamp (float32 frame)"（第 717 行）。

**原文片段**（替换以 `The exact saturation threshold is` 开头、以 `any γ at or below it violates this clause` 结尾的整段）：
```markdown
The exact saturation threshold is `γ* = logit(0.49841943…) = −0.006319770250253427`, whose margin is `≈ 0` **by construction** — it is the boundary itself, not a safe operating point. The rounded literal `−0.006318` does saturate, but only by `1.41e-5` (exact arithmetic; `1.34e-5` in the float32 frame), so `0.0` is the boundary-robust choice by a factor of `≈ 3574` in exact arithmetic. Note that the *derivation* `logit(0.498420) = −0.006320021…` overshoots into a **negative** margin (`−2.0e-6`) and does not saturate at all: any γ at or below it violates this clause
```

**改为**（含 F-04 的空间命名合并，见 F-04 节）：
```markdown
The exact saturation threshold is `γ* = −0.0063197702502534928936`, the unique root of the governing equation `0.1 + 31.9·σ(γ*) = cap` with `cap = 15.9996` (equivalently `σ(γ*) = (cap − 0.1)/31.9 = 0.49842006269592476489` and `γ* = logit(0.49842006269592476489)`; exact arithmetic, mpmath `dps=80`; the float64 evaluation of the same equation is `−0.006319770250253539`, and the 16-digit literal `−0.006319770250253427` quoted here previously lies `6.6e-17` from the exact value), whose margin is `≈ 0` **by construction** — it is the boundary itself, not a safe operating point. The σ-value `0.49841943…` previously given as `logit(·)`'s argument is **superseded**: it is not `σ(γ*)`, and `logit(0.49841943) = −0.00632230105923231377 ≠ γ*`. The rounded literal `−0.006318` does saturate, but only by `1.41e-5` in **β-space** (exact arithmetic; `1.34e-5` in the float32 frame) — the same gap is `1.77e-6` in **γ-space** (`|γ* − (−0.006318)|`), the two being related by the local slope `|dβ/dγ| = 31.9·σ'(γ*) = 7.97492037115987460815` (`1.7702502532878786e-6 × 7.97492037115987460815 = 1.4117604848113e-5`, matching the β-space margin to `2.8e-9` relative) — so `0.0` is the boundary-robust choice by a factor of `≈ 3570` in exact arithmetic (`0.0504 / 1.4117604848113e-5 = 3570.01067407`). Note that the *derivation* `logit(0.498420) = −0.0063200210364567038` overshoots into a **negative** margin (`−2.51e-7` relative to `γ*`) and does not saturate at all: any γ at or below it violates this clause
```

**provenance 三要素自检**：

| 要素 | 落点 |
|---|---|
| (a) 值 | `γ* = −0.0063197702502534928936`；`σ(γ*) = 0.49842006269592476489`；`−0.006319770250253539`；`6.6e-17`；`−0.00632230105923231377`；`1.41e-5`；`1.34e-5`；`1.77e-6`；`7.97492037115987460815`；`1.4117604848113e-5`；`3570.01067407`；`−2.51e-7` |
| (b) 决定该值的量 | ① `γ*`：方程 `0.1 + 31.9·σ(γ*) = 15.9996` 的唯一根；② `1.41e-5` / `1.77e-6`：`−0.006318` 到饱和边界的距离，β 空间与 γ 空间两读，经局部斜率 `31.9·σ'(γ*)` 互换；③ `−2.51e-7`：`logit(0.498420)` 与 `γ*` 的差 |
| (c) 重算入口 | `decompmoe.schedule.phase_beta_max(3, 55_999)` 取 `cap = 15.9996`；`mpmath` `dps=80` 解 `logit((cap−0.1)/31.9)`；斜率由 `σ'(γ*) = σ(γ*)(1−σ(γ*))` 得 |

**与 peer capability 的一致性**：`decompmoe-skeleton` req-20 声明的 `β_min = 0.1` / `β_max = 32` 与本处 `31.9 = β_max − β_min` 一致；`skeleton` req-20 的 `phase_beta_max(3, 55_999) = 15.9996` 与本处 `cap = 15.9996` 一致；`governance` req-gov-5 的 (a)(b)(c) 由本段满足。`wayfinder` req-11 / `skeleton` req-6 未引用 `γ*`，无冲突。

### 需要改的实现或测试

**是 —— `src/decompmoe/schedule.py`**（实现副本）。

`src/decompmoe/schedule.py:153` 与 `:158` 逐字复刻了 spec 的错误标注。**建议的注释文本**（`gamma_reset_for_phase2` 的 docstring，第 152–158 行）：

**原文**：
```python
    Why `0.0` and not something closer to the saturation boundary: the exact
    threshold is `γ* = logit(0.49841943…) = −0.006319770250253427`, whose
    margin is `≈ 0` **by construction** — it is the boundary, not a safe
    operating point. The rounded literal `−0.006318` does saturate, but only
    by `1.41e-5` in exact arithmetic, so `0.0`'s margin of `5.04e-2` is
    `≈ 3574×` larger. (Note `logit(0.498420) = −0.006320021…` overshoots past
    `γ*` and does **not** saturate at all — margin `−2.0e-6`.) `γ = 0` is
```

**改为**：
```python
    Why `0.0` and not something closer to the saturation boundary: the exact
    threshold is `γ* = −0.0063197702502534928936`, the unique root of
    `0.1 + 31.9·σ(γ*) = cap` with `cap = phase_beta_max(3, 55_999) = 15.9996`
    (equivalently `σ(γ*) = (cap − 0.1)/31.9 = 0.49842006269592476489` and
    `γ* = logit(0.49842006269592476489)`; the float64 evaluation of the same
    equation is `−0.006319770250253539`), whose margin is `≈ 0`
    **by construction** — it is the boundary, not a safe operating point.
    The rounded literal `−0.006318` does saturate, but only by `1.41e-5` in
    **β-space** (the same gap is `1.77e-6` in γ-space), so `0.0`'s margin of
    `5.04e-2` is `≈ 3570×` larger. (Note `logit(0.498420) = −0.006320021…`
    overshoots past `γ*` and does **not** saturate at all — margin `−2.51e-7`.)
    `γ = 0` is
```

（改法要点：① 删掉错误的 `logit(0.49841943…)`；② 补上 governing equation 与 `cap`；③ 把 `1.41e-5` 标注为 β-space 并补 γ-space 对照；④ `≈ 3574×` → `≈ 3570×`；⑤ `−2.0e-6` → `−2.51e-7`。**不改变任何可执行语句**——`gamma_reset_for_phase2()` 仍 `return 0.0`。）

**测试**：无需改动。`tests/test_schedule.py` 中没有任何断言依赖 `0.49841943` / `−2.0e-6` / `3574` 这三个字面量（已 grep 确认）。

**并发落地情况（复算收尾时观察，见 §11）**：并发进程已把本条的实现副本改动落到 `src/decompmoe/schedule.py:152-160`（docstring），其数值与本文件独立复算**逐位一致**：`σ(γ*) = (cap − 0.1)/31.9 = 0.498420062695924765`、`γ* = −0.006319770250253427`、裕度 `−2.507862e-07`、β-space 标注与 `≈ 3570×`——与本节推荐文本等价。**残留差异**：并发文本保留了 `γ* = −0.006319770250253427` 作为唯一字面量（float64 读数），未写出本节推荐的 exact 值 `−0.0063197702502534928936`；二者差 `6.6e-17`（float64 噪声级），不构成缺陷，但按 `governance` req-gov-5 (b)，写明 governing equation 的同时给出 exact 值可避免歧义。

---

## F-04 — wayfinder req-24 的 `1.41e-5` 裕度未命名其空间

### 报告声称

`1.41e-5` 与 `1.34e-5` 在 **β 空间**完全正确，但紧邻的 `γ*` 语境把读者导向 γ 空间（γ 空间真值 `1.77e-6`，差 7.97 倍）；派生因子 `≈ 3574` 在精确值下是 `3570.0`（差 0.11%），`3574` 只是把已舍入的 `1.41e-5` 回代才出现。

### 我的复算

```
sigma(gamma*)      = 0.4984200626959247648903
gamma*             = -0.006319770250253492893598
sigma'(gamma*)     = 0.2499975037981151914781
|dbeta/dgamma|     = 7.97492037115987460815
gamma-space gap    = 0.000001770250253492893598307
beta-space margin  = 0.00001411760484811303127966
gap_g * slope      = 0.00001411760480863140912648   (rel diff vs margin = 2.8e-9)
ratio 0.0504/margin_b = 3570.01067407
ratio |gstar|/gap_g   = 3569.98692009
float32 beta^param(-0.006318) = 15.999613761901855   float32 cap = 15.999600410461426   margin = 1.33514404296875e-05
```

**报告的每一项都成立**：

- `1.41e-5`（β 空间）= 实测 `1.4117604848113e-5` ✓（3 位有效数字）
- `1.34e-5`（float32 帧）= 实测 `1.33514404296875e-05` ✓
- γ 空间真值 `1.7702502532878786e-06` ✓（报告写 `1.7702503e-06`）
- 精确比值 `3570.01067407`（β 空间）与 `3569.98692009`（γ 空间）✓（报告写 `3570.01` / `3569.99`）
- `0.0504 / 1.41e-5 = 3574.46808511` ✓（报告写 `3574.47`）——即 `≈ 3574` 是**显示精度自洽**产物，非独立误差

补充（本轮新增）：`σ'(γ*) = 0.2499975037981151914781`（不是 `0.25`——因为 `σ(γ*)` 偏离 `0.5` 约 `1.94e-7`，故 `σ(1−σ) = 0.25 − δ²`），局部斜率 `|dβ/dγ| = 7.97492037115987460815`；两个空间的裕度经该斜率互换，相对吻合到 `2.8e-9`。这条互换关系就是「命名空间」后读者需要的**推导链**。

### 判定

**REFINE**。数字全部成立（`1.41e-5`、`1.34e-5` 不必改）；真问题是**空间未命名**，以及派生因子 `≈ 3574` 属显示舍入产物。修正**并入 F-03 的替换段落**（同一句），此处给出独立增量。

### 修正文本（独立增量）

**文件**：同 F-03（`openspec/specs/wayfinder/spec.md:717`）。

**原文片段**：
```markdown
The rounded literal `−0.006318` does saturate, but only by `1.41e-5` (exact arithmetic; `1.34e-5` in the float32 frame), so `0.0` is the boundary-robust choice by a factor of `≈ 3574` in exact arithmetic.
```

**改为**：
```markdown
The rounded literal `−0.006318` does saturate, but only by `1.41e-5` in **β-space** (exact arithmetic; `1.34e-5` in the float32 frame) — the same gap is `1.77e-6` in **γ-space** (`|γ* − (−0.006318)|`), the two being related by the local slope `|dβ/dγ| = 31.9·σ'(γ*) = 7.97492037115987460815` (`1.7702502532878786e-6 × 7.97492037115987460815 = 1.4117604848113e-5`, matching the β-space margin to `2.8e-9` relative) — so `0.0` is the boundary-robust choice by a factor of `≈ 3570` in exact arithmetic (`0.0504 / 1.4117604848113e-5 = 3570.01067407`; the previously quoted `≈ 3574` is the form obtained by dividing the ROUNDED `1.41e-5`, and is superseded).
```

**为什么不写成 `≈ 3574` 保留**：`3574` 与 `1.41e-5` 是自洽的一对，但它让「同一 gap 的两个空间读数」无法被读者互相校验（`0.0504 / 1.77e-6 = 28475` 显然不是 `3574`）。写成 `≈ 3570` 并给出 `0.0504 / 1.4117604848113e-5` 后，β 空间与 γ 空间两个比值（`3570.01067407` / `3569.98692009`）都落在 `≈ 3570`，读者可自行对账。

**provenance 三要素自检**：(a) `1.41e-5` / `1.34e-5` / `1.77e-6` / `7.97492037115987460815` / `1.4117604848113e-5` / `3570.01067407`；(b) `β^param(γ) = 0.1 + 31.9·σ(γ)` 与 `cap = 15.9996` 的差（β 空间）/ `γ*` 与 `−0.006318` 的差（γ 空间），经 `|dβ/dγ| = 31.9·σ'(γ*)` 互换；(c) `decompmoe.schedule.phase_beta_max(3, 55_999)` + mpmath `dps=80`。

### 需要改的实现或测试

**是 —— `src/decompmoe/schedule.py`**（与 F-03 同一处 docstring，见上节「建议的注释文本」；`1.41e-5` → β-space 标注 + γ-space 对照 + `3574` → `3570`）。

**测试**：无需改动（无断言依赖 `3574` 或 `1.41e-5`）。

---

## F-05 — skeleton req-20 与 wayfinder req-26 对同一 γ-复位字面量规定互斥的容差

### 报告声称

- `decompmoe-skeleton` req-20 正文与 Scenario 均要求 `abs=1e-4`；
- `wayfinder` req-26 明确点名「`abs=1e-4` 是被否决的形式」（`20 ×` 半单位 `5e-6`，容许 `0.15%` 相对误差）；
- `tests/test_schedule.py` 同时保留 `abs=1e-4` 断言与 `round(g_reset, 5) == -0.06454` 守卫 ⇒ **两个互斥规定同时在场**。

### 我的复算

```
gamma_reset_for_phase4(16.0) = -0.06453852113757108
math.log(15/16)              = -0.06453852113757118
|diff|                       = 9.71445146547012e-17
round(g,5)                   = -0.06454
1e-4 / 5e-6                  = 20.0
1e-4 / |gamma'|              = 0.0015494622163225403  -> 0.1549% relative
5e-6 / |gamma'|              = 7.747311081612702e-05  -> 0.00775% relative
```

**全部成立**：

1. `abs=1e-4 / 5e-6 = 20.0` ✓ —— wayfinder req-26 的「`20 ×` that half-unit」逐位正确。
2. `1e-4 / |γ'| = 0.1549%` ✓ —— req-26 的「up to `0.15%` relative」成立（`0.1549%` 四舍五入为 `0.15%`）。
3. `round(gamma_reset_for_phase4(16.0), 5) == -0.06454` ✓ —— req-26 的 5 位显示守卫成立。
4. **跨 spec 矛盾成立**：skeleton req-20 现行文本（`openspec/specs/decompmoe-skeleton/spec.md:525` 正文与 `:537` Scenario）仍写 `abs=1e-4`，而 wayfinder req-26（`:762`）把同一形式点名为被否决。
5. **测试确实同时在场**：`tests/test_schedule.py:194` 为 `assert g_reset == pytest.approx(math.log(15.0 / 16.0), abs=1e-4)`，`:204` 为 `assert round(g_reset, 5) == -0.06454`。**报告给的行号 `:195` / `:205` 有一行偏差**（实际为 `:194` / `:204`）。
6. **测试缺口（报告未提，本轮补充）**：`:194` 那条断言**没有 `f"actual={...}"` 失败消息**，违反 `governance` req-gov-1 义务 5（「Every assertion described in obligations 1, 2, 3 and 7 … MUST embed `f"actual={...}"`」）。收窄容差的同一次修改正好可以顺带补上。

**归一化方案**：把两侧统一到 `5e-6`。理由：wayfinder req-26 已把 `5e-6` 定为 5 位小数字面量半单位、且为「最宽可容」上限；`abs=5e-6` 满足该上限，同时把容许相对误差从 `0.155%` 压到 `0.00775%`；该量在实现上的真实偏差是 `9.71e-17`，故 `5e-6` 仍是一个**有判别力**的守卫（任何实现回归只要 > `5e-6` 就会被抓到，而 γ-复位写错 `5e-6` 量级恰是「符号/对数项写错」这一类缺陷的尺度）。

### 判定

**AGREE**。定性结论、数字、跨 spec 矛盾全部成立。附带两点更正：测试行号应作 `:194` / `:204`；`:194` 还缺 `f"actual={...}"` 消息。

### 修正文本（可直接替换的完整段落）

**文件 A**：`openspec/specs/decompmoe-skeleton/spec.md`，req-20 "Beta Parameterization Operational Domain — D1 Module-Level Constants" 正文（第 525 行）。

**原文片段**：
```markdown
The package SHALL provide `gamma_reset_for_phase4(beta_p3) -> float` implementing `γ' = ln((β_{p3} − 1) / (32 − β_{p3}))`; the worked example `gamma_reset_for_phase4(16.0) ≈ −0.0645385...` MUST hold within `abs=1e-4`.
```

**改为**：
```markdown
The package SHALL provide `gamma_reset_for_phase4(beta_p3) -> float` implementing `γ' = ln((β_{p3} − 1) / (32 − β_{p3}))`; the worked example `gamma_reset_for_phase4(16.0) ≈ −0.0645385...` MUST hold within `abs=5e-6` — the half-unit of the 5-decimal display literal `−0.06454`, which `wayfinder` req-26 fixes as the widest admissible tolerance for this quantity; the previous `abs=1e-4` was `20 ×` that half-unit, admitted a γ-reset wrong by up to `0.15%` relative, and MUST NOT be reintroduced. The 5-decimal display form is pinned separately and exactly by `round(gamma_reset_for_phase4(16.0), 5) == -0.06454`, per `wayfinder` req-26.
```

**文件 B**：`openspec/specs/decompmoe-skeleton/spec.md`，req-20 "Scenario: gamma reset for phase 4 boundary continuity"（第 537 行）。

**原文**：
```markdown
- **THEN** the result equals `ln(15/16) ≈ −0.0645385...` within `abs=1e-4`
```

**改为**：
```markdown
- **THEN** the result equals `ln(15/16) ≈ −0.0645385...` within `abs=5e-6` (the tolerance ceiling `wayfinder` req-26 fixes for the 5-decimal display literal `−0.06454`; the previous `abs=1e-4` was `20 ×` its half-unit), and the 5-decimal display form is pinned by the exact assertion `round(gamma_reset_for_phase4(16.0), 5) == -0.06454`
```

**文件 C（可选但推荐）**：`openspec/specs/wayfinder/spec.md`，req-26（第 762 行）——在既有句尾补一句交叉引用，使「谁改到了哪一侧」可追：

**原文片段**：
```markdown
A 5-decimal display literal MUST NOT be pinned by a tolerance wider than its own half-unit `5e-6`; the previous `abs=1e-4` was `20 ×` that half-unit and admitted any γ-reset wrong by up to `0.15%` relative, which `governance` req-gov-1 obligation 2 forbids under either the display-literal or the float-closed-form reading.
```

**改为**：
```markdown
A 5-decimal display literal MUST NOT be pinned by a tolerance wider than its own half-unit `5e-6`; the previous `abs=1e-4` was `20 ×` that half-unit and admitted any γ-reset wrong by up to `0.15%` relative, which `governance` req-gov-1 obligation 2 forbids under either the display-literal or the float-closed-form reading. `decompmoe-skeleton` req-20 carries the same quantity and MUST pin it at the same `abs=5e-6`.
```

**provenance 三要素自检**：(a) `5e-6` / `1e-4` / `20` / `0.15%` / `−0.06454`；(b) `5e-6` = 5 位小数字面量 `−0.06454` 的半单位（`0.5 × 10⁻⁵`）；`20 = 1e-4 / 5e-6`；`0.15% = 1e-4 / |γ'| = 0.1549%`；(c) `decompmoe.schedule.gamma_reset_for_phase4(16.0)` + `math.log(15.0/16.0)`，实测实现与闭式差 `9.71e-17`。

**与 peer capability 的一致性**：修正后两侧同取 `5e-6`，**不再互斥**；`wayfinder` req-26 原文保持为历史依据不动，只追加一句指向 skeleton 的对齐声明。`decompmoe-skeleton` req-20 的其它内容（`β_min = 0.1` / `β_max = 32` / 六个 `phase_beta_max` 钉点）一律未动。

### 需要改的实现或测试

**是 —— `tests/test_schedule.py`**。

**文件**：`tests/test_schedule.py`，`test_gamma_reset_for_phase4_boundary_continuity`（第 187–209 行）。

**第 194 行 —— 原文**：
```python
    assert g_reset == pytest.approx(math.log(15.0 / 16.0), abs=1e-4)
```

**改为（精确的新断言行）**：
```python
    assert g_reset == pytest.approx(math.log(15.0 / 16.0), abs=5e-6), (
        f"actual={g_reset}; gamma_reset_for_phase4(16.0) must equal ln(15/16) within abs=5e-6"
    )
```

（两处改动：① 容差 `1e-4` → `5e-6`；② 补 `f"actual={...}"` 失败消息，满足 `governance` req-gov-1 义务 5。）

**第 200–204 行的紧邻注释 —— 原文**：
```python
    # Pinned by exact rounding at its own display precision, NOT by a widened
    # tolerance: the half-unit of a 5-decimal literal is 5e-6, and the previous
    # abs=1e-4 was 20x that — it accepted a reset wrong by 9e-5 outright.
    assert round(g_reset, 5) == -0.06454, (
```

**改为**：
```python
    # Pinned by exact rounding at its own display precision, NOT by a widened
    # tolerance: the half-unit of a 5-decimal literal is 5e-6, and the previous
    # abs=1e-4 was 20x that — it accepted a reset wrong by 9e-5 outright. The
    # closed-form assertion above now uses the same 5e-6 ceiling, so both
    # guards agree with wayfinder req-26.
    assert round(g_reset, 5) == -0.06454, (
```

**不需改动**：`src/decompmoe/schedule.py::gamma_reset_for_phase4`（返回 `math.log(beta_p3 − 1.0) − math.log(BETA_MAX − beta_p3)`，与 `ln(15/16)` 差 `9.71e-17`，在 `abs=5e-6` 下通过）。

**并发落地情况（复算收尾时观察，见 §11）**：并发进程已把 `tests/test_schedule.py:194` 的容差改为 `abs=5e-6`（**与本节推荐一致**），但**遗漏两点**：
1. 该断言**仍无 `f"actual={...}"` 失败消息**，违反 `governance` req-gov-1 义务 5（obligations 1/2/3/7 覆盖的每一条断言都必须内嵌）。本节推荐的新断言行已含该消息。
2. 紧邻的注释块（`:200-203`）仍写「the previous `abs=1e-4` was 20x that — it accepted a reset wrong by 9e-5 outright」，未说明改后容差为何取 `5e-6`。

**并发 delta 中一处需更正的标注**（`openspec/changes/2026-10-29-fix-session-review-spec-math-f01-f08/specs/decompmoe-skeleton/spec.md:51,63`）：并发稿写「the exact value `ln(15/16) = −0.064538521137571081`」。独立复算给出精确闭式
`ln(15/16) = −0.06453852113757117167292`（mpmath `dps=40`）；`−0.064538521137571081` 实为**实现输出** `gamma_reset_for_phase4(16.0)` 的 float64 读数（`math.log(15.0/16.0)` 给出 `-0.06453852113757118`，两者差 `1e-16`）。把实现输出标注成闭式精确值，正是 `governance` req-gov-5 **C2**（bracket/solver 输出被标为根处的值）一类缺陷，建议在归档前改为 `ln(15/16) = −0.06453852113757117167292`（exact）并另行标注实现 float64 读数。并发稿的距离数字 `1.4788e-06` 正确（实测 `1.4788624288283271e-06`）。

**不得连带改动的相邻断言**：`tests/test_beta.py:166` 的 `pytest.approx(-6.7835, abs=1e-4)` **保持原样**——那是 `wayfinder` req-24 明确认可、并给出量化论证（γ 空间 gap `4.54e-5`，`abs=1e-4` 为其 `2.2×`）的**另一个**字面量（`γ_init` 的 5 位有效数字 `−6.7835`），与 req-26 管的 γ-复位字面量不是同一个量；把它一并收紧会与 req-24 的明文冲突。

---

## F-06 — governance req-gov-1 义务 7 的跨种子统计量无法经估计量公共接口复现

### 报告声称

- spec 的两个数值（`3.6779e-05°` / `1.5331e-05°`）完全正确；
- 但 `voronoi_angle` 用私有 `torch.Generator` + 模块常量 `VORONOI_AREA_SEED` 播种，`torch.manual_seed` 完全无效；按 spec 字面操作得到 spread 恰为 `0`；
- 真正的复现路径（monkeypatch 模块常量）未被 spec 记录 ⇒ 违反 `governance` req-gov-5 (c)。

### 我的复算

**路径 1 —— 全局 `torch.manual_seed(sd)`（spec 字面读法）**：
```
  seed        0: theta_hat = 1.091605457623183  deg = 62.544385615255
  seed        1: theta_hat = 1.091605457623183
  seed        7: theta_hat = 1.091605457623183
  seed       42: theta_hat = 1.091605457623183
  seed      123: theta_hat = 1.091605457623183
  seed      999: theta_hat = 1.091605457623183
  seed 20260929: theta_hat = 1.091605457623183
  seed    31337: theta_hat = 1.091605457623183
  spread (deg) = 0.0   sample SD (deg) = 0.0
```

**路径 2 —— monkeypatch `sphere.VORONOI_AREA_SEED`（唯一可行路径）**：
```
  seed        0: theta_hat = 62.544384218348 deg
  seed        1: theta_hat = 62.544384013362 deg
  seed        7: theta_hat = 62.544354179118 deg
  seed       42: theta_hat = 62.544364598813 deg
  seed      123: theta_hat = 62.544352512466 deg
  seed      999: theta_hat = 62.544389290971 deg
  seed 20260929: theta_hat = 62.544385615255 deg
  seed    31337: theta_hat = 62.544385716056 deg
  spread (deg)      = 3.6778504565404546e-05    spec 3.6779e-05   (差 -4.95e-10)
  sample SD (deg)   = 1.5331332971960252e-05    spec 1.5331e-05   (差 +3.33e-10)
  population SD(deg)= 1.4341148815906489e-05
  gaps (canon - hat) deg: 6.595764e-05 / 6.616263e-05 / 9.599687e-05 / 8.557717e-05
                          9.766352e-05 / 6.088502e-05 / 6.456073e-05 / 6.445993e-05
                          -> range 6.088502e-05 .. 9.766352e-05
  spec 说「每个 seed 都落在 canonical 下方 6.1e-5° .. 9.8e-5°」 -> True
```

**报告的每一项都成立**：spread `3.6778504565404546e-05°` 与 spec 的 `3.6779e-05°` 逐位吻合；样本 SD `1.5331332971960252e-05°` 与 spec 的 `1.5331e-05°` 逐位吻合；总体 SD `1.4341148815906489e-05°` 与报告的 `1.434115e-05` 吻合；per-seed gap 区间 `6.09e-5 .. 9.77e-5` 与 `sphere.py` 模块 docstring 的「`6.1e-5° .. 9.8e-5°` BELOW canonical」吻合；`torch.manual_seed` 路径给出 8 个逐位相同的输出（spread = SD = 0）。

**机制确认**（读源码）：`src/decompmoe/sphere.py:610-611`
```python
    generator = torch.Generator(device=centroids.device).manual_seed(
        VORONOI_AREA_SEED
    )
```
`VORONOI_AREA_SEED` 是**模块级常量**，`voronoi_angle` 在**调用时**读取它 ⇒ monkeypatch 有效；`torch.manual_seed` 只影响全局默认 generator，对显式构造的 `torch.Generator` 无效 ⇒ 字面读法必然得到 0 方差。仓库内已有先例：`tests/test_sphere.py:1115` 就是 `torch.Generator().manual_seed(sphere.VORONOI_AREA_SEED)` —— 即测试代码**读常量**而非播种全局 RNG。

### 判定

**AGREE**（报告原判 `PARTIALLY_REAL`：数值对、复现路径未声明且按字面不可执行 —— 我确认）。

### 修正文本（可直接替换的完整段落）

**文件 A**：`openspec/specs/governance/spec.md`，req-gov-1 义务 7（第 28 行）。

**原文片段**（自 "…on the crosspolytope(32) configuration." 起）：
```markdown
…corroborated by a measured cross-seed SD of `1.5331e-05°` over the 8 seeds `0 / 1 / 7 / 42 / 123 / 999 / 20260929 / 31337` at `VORONOI_AREA_SAMPLES = 1_000_000` on the crosspolytope(32) configuration. **A measured cross-seed figure MUST name the seed set that produced it**: because the estimator is random, two sites reporting different values for the SAME named seed set is a defect in one of them and is decidable by re-running that set, not by a tolerance question.
```

**改为**（在句末插入复现入口，其余不动）：
```markdown
…corroborated by a measured cross-seed SD of `1.5331e-05°` over the 8 seeds `0 / 1 / 7 / 42 / 123 / 999 / 20260929 / 31337` at `VORONOI_AREA_SAMPLES = 1_000_000` on the crosspolytope(32) configuration. **The re-run entry point for that seed set MUST be named, and it is NOT the global RNG**: `voronoi_angle` seeds a PRIVATE `torch.Generator(device=centroids.device)` from the module constant `decompmoe.sphere.VORONOI_AREA_SEED`, which it reads at CALL time, so `torch.manual_seed(sd)` is inert here — measured, the 8 named seeds under `torch.manual_seed` return the bit-identical `θ̂ = 1.091605457623183 rad` for every seed (spread `0.0`, sample SD `0.0`). The re-run MUST therefore REBIND the module constant `decompmoe.sphere.VORONOI_AREA_SEED` to each seed of the named set for the duration of the call and restore it afterwards (e.g. `monkeypatch.setattr(sphere, "VORONOI_AREA_SEED", sd)`); that path reproduces the quoted pair exactly — spread `3.6778504565404546e-05°`, sample SD `1.5331332971960252e-05°` (population SD `1.4341148815906489e-05°`) — because `voronoi_angle` reads the module global at call time. **A measured cross-seed figure MUST name the seed set that produced it**: because the estimator is random, two sites reporting different values for the SAME named seed set is a defect in one of them and is decidable by re-running that set, not by a tolerance question.
```

**文件 B**：`openspec/specs/governance/spec.md`，req-gov-1 "Scenario: Monte-Carlo Voronoi equal-area witnesses use a derived statistical tolerance"（第 63 行）。

**原文片段**：
```markdown
- **AND** the cross-seed spread and SD quoted for that named seed set MUST be the re-runnable values `3.6779e-05°` and `1.5331e-05°` respectively; a site quoting a different figure for the same named seed set is a defect **when the two figures differ beyond their stated display precision**, decidable by re-running that set rather than a tolerance question.
```

**改为**：
```markdown
- **AND** the cross-seed spread and SD quoted for that named seed set MUST be the re-runnable values `3.6779e-05°` and `1.5331e-05°` respectively; a site quoting a different figure for the same named seed set is a defect **when the two figures differ beyond their stated display precision**, decidable by re-running that set rather than a tolerance question. **The re-run MUST rebind the module constant `decompmoe.sphere.VORONOI_AREA_SEED` to each seed of the named set for the duration of the call** (e.g. `monkeypatch.setattr(sphere, "VORONOI_AREA_SEED", sd)`), because `voronoi_angle` seeds a private `torch.Generator(device=centroids.device)` from that constant; the global RNG is NOT an entry point — measured, `torch.manual_seed` over the 8 named seeds returns the bit-identical `θ̂ = 1.091605457623183 rad` for every seed (spread `0.0`, sample SD `0.0`).
```

**provenance 三要素自检**：(a) `1.091605457623183` / `0.0` / `3.6778504565404546e-05°` / `1.5331332971960252e-05°` / `1.4341148815906489e-05°`；(b) `voronoi_angle` 的私有 `torch.Generator` 播种自 `VORONOI_AREA_SEED`，故跨种子变化只能由常量重绑定产生；(c) `decompmoe.sphere.voronoi_angle` 逐种子调用 + 常量重绑定（`monkeypatch.setattr(sphere, "VORONOI_AREA_SEED", sd)`）。

**与 peer capability 的一致性**：
- `src/decompmoe/sphere.py` 的模块 docstring 写 `3.68e-5°` / `1.53e-5°`，`voronoi_angle` docstring 写 `3.6779e-05°` / `1.5331e-05°` —— gov 的 Scenario 明确允许两者（显示精度差异不算缺陷），本修正**不动**这两处。
- `decompmoe-skeleton` req-6 引用同一对数值，未声明复现路径；本修正把路径写进 governance（该义务的**归属** capability），不触碰 skeleton 的数值，故无跨 spec 冲突。

### 需要改的实现或测试

**实现**：**否**。`sphere.py` 的播种方式本身是正确设计（私有 generator ⇒ 结果对全局 RNG 免疫），改的是 **spec 的复现入口声明**。

**测试**：**建议新增一条轻量守卫**（可选，非强制）：在 `tests/test_sphere.py` 中加一条断言，验证「`torch.manual_seed` 不改变 `voronoi_angle` 的输出、而重绑定 `sphere.VORONOI_AREA_SEED` 会改变它」——这正是本 finding 的核心机制断言。该测试只需 2 次 `voronoi_angle` 调用（各 `1e6` 探针），成本与既有 `test_voronoi_angle_known_answer_crosspolytope` 同量级。**注意**：本 finding 的修复义务落在 spec（义务 7 与其 Scenario），测试增强是可选的。

---

## F-07 — skeleton req-20 声明的 `beta_effective` 签名与实现不符（多出一个未申报的 `total_steps`）

### 报告声称

`decompmoe-skeleton` req-20 声明「**`beta_effective` signature is exactly 3 positional args `(gamma, phase, step)`**」，而实现的签名是 `(gamma_p, phase, step, total_steps=100000)` —— 4 个位置参数（3 必需 + 1 带默认值）；spec 全文只在 req-13 Scenario 出现一次 `total_steps`；任何 `total_steps ≠ 100_000` 的调用都会把斜坡窗口移出 spec 钉住的值。

### 我的复算

**签名**（`inspect.signature`）：
```
beta_effective  : (gamma_p: 'float', phase: 'int', step: 'int', total_steps: 'int' = 100000) -> 'Tensor'
phase_beta_max  : (phase: 'int', step: 'int', total_steps: 'int' = 100000) -> 'float'
  beta_effective: {'gamma_p': POSITIONAL_OR_KEYWORD, 'phase': POSITIONAL_OR_KEYWORD, 'step': POSITIONAL_OR_KEYWORD, 'total_steps': POSITIONAL_OR_KEYWORD}
  phase_beta_max: {'phase': POSITIONAL_OR_KEYWORD, 'step': POSITIONAL_OR_KEYWORD, 'total_steps': POSITIONAL_OR_KEYWORD}
```
⇒ 报告对签名的描述**完全正确**（`total_steps` 可按位置传入）。

**非默认 `total_steps` 的后果**：
```
total_steps= 100000 -> boundaries (1000, 6000, 26000, 56000, 100000)
total_steps=  50000 -> boundaries (500, 3000, 13000, 28000, 50000)
total_steps= 200000 -> boundaries (2000, 12000, 52000, 112000, 200000)
pinned (total=100k): phase2 window [6000,26000) phase3 [26000,56000)
phase_beta_max(3, 55_999, 50_000) = 16.0     (spec pins 15.9996)
phase_beta_max(3, 55_999, 200_000) = 4.7998  (spec pins 15.9996)
phase_beta_max(2, 25_999, 50_000) = 4.0      (spec pins 3.99985)
```
⇒ 报告的「任何 `total_steps ≠ 100_000` 的调用都会把斜坡窗口移出 spec 钉住的值」**成立**（实现用 `phase_boundaries(total_steps)` 推导窗口，见 `src/decompmoe/schedule.py:122`）。

**调用点普查**（AST 全量扫描 `src/` + `tests/`，33 个调用点）：

*以位置方式传 `total_steps` 的调用点 —— **恰好 3 处，全是 `phase_beta_max`*：
```
src/decompmoe/schedule.py:238          phase_beta_max  #pos=3   phase_beta_max(phase, step, total_steps)
tests/test_a3_contract_alignment.py:269 phase_beta_max #pos=3  schedule.phase_beta_max(2, step, 100000)
tests/test_a3_contract_alignment.py:270 phase_beta_max #pos=3  schedule.phase_beta_max(2, step, half)
```
*以关键字方式传 `total_steps` 的调用点 —— **3 处，全是 `beta_effective`*：
```
tests/test_a3_contract_alignment.py:274 beta_effective  schedule.beta_effective(0.0, 2, step, total_steps=100000)
tests/test_a3_contract_alignment.py:275 beta_effective  schedule.beta_effective(0.0, 2, step, total_steps=half)
tests/test_a3_contract_alignment.py:291 beta_effective  schedule.beta_effective(-5.0, 3, 41000, total_steps=100000)
```
*`beta_effective` 的**其它 8 个**调用点（`tests/test_schedule.py:223/241/261/273/278/291/403/492/511`）最多只传 3 个位置实参，**没有一处**把 `total_steps` 放在第 4 个位置。

⇒ **报告的一个隐含前提需修正**：报告在 F-07 中说「实现为 3 个必需位置参数 + 1 个带默认值的位置参数（因此可按位置传入第 4 个实参）」——正确；但「以位置方式传第 4 个实参」的**实际**调用点在全仓为 **0**（`beta_effective` 侧全是关键字）；真正以位置方式传的是 `phase_beta_max` 的**第 3 个**实参，共 3 处。

**两条修法的影响面**：

| 修法 | 改动 | 影响面 | 评价 |
|---|---|---|---|
| **A. 改 spec 声明**（把签名写成 4 参） | 只改 `openspec/specs/decompmoe-skeleton/spec.md:527` 一句 | **代码 0 处**；但 spec 必须**新增**一条规范性内容：`total_steps` 如何影响窗口、以及 spec 钉住的六个 `phase_beta_max` 值只在哪个 `total_steps` 下成立 | spec 面变大；且若不同步补「钉点仅在 `total_steps = 100_000` 下成立」，改完的 spec 仍与实现的 `phase_boundaries(total_steps)` 语义脱节 |
| **B. 改实现为 keyword-only** | `schedule.py` 两个签名加 `*`，并改 `schedule.py:238` 一行调用 | **3 处调用点需改**：`src/decompmoe/schedule.py:238`、`tests/test_a3_contract_alignment.py:269`、`:270`（全部是 `phase_beta_max`；`beta_effective` 侧 **0 处**需改，因为那 3 处本就传关键字） | 改动量与 A 相当，但**让 spec 的一句合同变成字面事实**，并永久消除「第 4 个位置实参被误用」的可能 |

**推荐：修法 B（实现改为 keyword-only）+ 一条 spec 补条款（钉点只在 `total_steps = 100_000` 下成立）。** 理由：

1. **B 使合同字面为真。** spec 的那句话是一条**关于 API 表面的合同**（"exactly 3 positional args"）；把实现改成 keyword-only 之后，这句话无需改写即成立。把合同改成描述一个 4 参 API，等于用文档去追认实现，而不是让实现满足合同。
2. **B 的爆炸半径已完全枚举且极小（3 处）。** AST 普查给出确定答案；`beta_effective` 侧无需任何改动。
3. **B 顺带消除一类隐患。** keyword-only 之后，`beta_effective(γ, phase, step, 50_000)` 这类「把 `total_steps` 误当第 4 个位置实参」的写法会在**调用点即刻 `TypeError`**，而不是悄悄改变斜坡窗口。
4. **但 B 单独不够**：spec 的 `phase_beta_max` 公式把 `phase_start` / `phase_end` 写成**固定常量**，而实现从 `phase_boundaries(total_steps)` 推导。**无论选 A 还是 B，spec 都必须补一句「钉住的窗口与六个钉点值只在 `total_steps = 100_000` 下成立」**——这是本 finding 的真正内核，也是 A、B 都不能省的那一步。
5. 若选 A（改 spec 声明 4 参），还须额外规定「`total_steps` 的语义与默认」与「哪些钉点随其变化」，那是**新增**规范性内容，超出「声明现有实现」的最小修法。

### 修正文本（可直接替换的完整段落）

**文件 A（spec 侧）**：`openspec/specs/decompmoe-skeleton/spec.md`，req-20 第 527 行。

**原文**：
```markdown
**`beta_effective` signature is exactly 3 positional args `(gamma, phase, step)`** — there is no `cfg` keyword-only parameter.
```

**改为**：
```markdown
**`beta_effective` signature is exactly 3 positional args `(gamma, phase, step)`** — there is no `cfg` keyword-only parameter, and the optional `total_steps` override MUST be passed **by keyword only** (`total_steps=…`), so that the public positional arity is exactly 3 and a 4th positional argument can never be mistaken for it.
```

**文件 B（spec 侧，补窗口范围条款）**：`openspec/specs/decompmoe-skeleton/spec.md`，req-20 第 525 行。

**原文片段**：
```markdown
… (so `phase_beta_max(2, 6_000) = 1.0` exact at boundary start, `phase_beta_max(2, 16_000) = 2.5` exact at midpoint, `phase_beta_max(2, 25_999) = 1 + 3·19_999/20_000 = 3.99985`); Phase 3 range `[26_000, 56_000)` ramp `4.0 → 16.0` (so `phase_beta_max(3, 26_000) = 4.0` exact at boundary start = `box(3).lo`, `phase_beta_max(3, 41_000) = 4 + 12·15_000/30_000 = 10.0` exact at midpoint, `phase_beta_max(3, 55_999) = 4 + 12·29_999/30_000 = 15.9996`). `phase_beta_max` is **distinct** from the static `phase_beta_box(phase).hi` and the `step` parameter is required)
```

**改为**（在 `phase_beta_max` is **distinct** … 之前插入范围条款）：
```markdown
… (so `phase_beta_max(2, 6_000) = 1.0` exact at boundary start, `phase_beta_max(2, 16_000) = 2.5` exact at midpoint, `phase_beta_max(2, 25_999) = 1 + 3·19_999/20_000 = 3.99985`); Phase 3 range `[26_000, 56_000)` ramp `4.0 → 16.0` (so `phase_beta_max(3, 26_000) = 4.0` exact at boundary start = `box(3).lo`, `phase_beta_max(3, 41_000) = 4 + 12·15_000/30_000 = 10.0` exact at midpoint, `phase_beta_max(3, 55_999) = 4 + 12·29_999/30_000 = 15.9996`). **Those windows and every value derived from them hold at `total_steps = 100_000`** — the MVP default; the implementation derives the windows from `phase_boundaries(total_steps)`, so a call with a different `total_steps` MOVES the ramp and MUST NOT be read against these pins (measured: `phase_beta_max(3, 55_999, 50_000) = 16.0` and `phase_beta_max(3, 55_999, 200_000) = 4.7998`, against the pinned `15.9996`). `phase_beta_max` is **distinct** from the static `phase_beta_box(phase).hi` and the `step` parameter is required)
```

**文件 C（实现侧）**：`src/decompmoe/schedule.py`。

**第 109 行 —— 原文**：
```python
def phase_beta_max(phase: int, step: int, total_steps: int = _DEFAULT_TOTAL) -> float:
```
**改为**：
```python
def phase_beta_max(
    phase: int, step: int, *, total_steps: int = _DEFAULT_TOTAL
) -> float:
```

**第 185–190 行 —— 原文**：
```python
def beta_effective(
    gamma_p: float,
    phase: int,
    step: int,
    total_steps: int = _DEFAULT_TOTAL,
) -> Tensor:
```
**改为**：
```python
def beta_effective(
    gamma_p: float,
    phase: int,
    step: int,
    *,
    total_steps: int = _DEFAULT_TOTAL,
) -> Tensor:
```

**第 238 行 —— 原文**：
```python
        cap = phase_beta_max(phase, step, total_steps)
```
**改为**：
```python
        cap = phase_beta_max(phase, step, total_steps=total_steps)
```

**文件 D（测试侧）**：`tests/test_a3_contract_alignment.py` 第 269–270 行。

**原文**：
```python
    cap_100k = schedule.phase_beta_max(2, step, 100_000)
    cap_50k = schedule.phase_beta_max(2, step, half)
```
**改为**：
```python
    cap_100k = schedule.phase_beta_max(2, step, total_steps=100_000)
    cap_50k = schedule.phase_beta_max(2, step, total_steps=half)
```

**provenance 三要素自检**：(a) `100_000` / `15.9996` / `16.0` / `4.7998` / `3.99985`；(b) 窗口由 `phase_boundaries(total_steps)` 的累积比例 `(0.01, 0.05, 0.20, 0.30, 0.44)` 决定（`src/decompmoe/schedule.py:30-58`），故随 `total_steps` 线性缩放；(c) `decompmoe.schedule.phase_beta_max(3, 55_999, total_steps=…)`（重算入口即 `schedule.phase_boundaries`）。

**与 peer capability 的一致性**：`wayfinder` req-33（`Phase 2 β Box Equality`）声明 `phase_beta_max(phase, step)` 的语义与 skeleton 一致，但**未提 `total_steps`** —— 本次补充的「钉点只在 `total_steps = 100_000` 下成立」条款**同样适用于 wayfinder 侧**，建议在 wayfinder req-33 追加同一句（属同一处修正，不另开 finding）。`decompmoe-skeleton` req-13 的 Scenario（`WHEN total_steps == 100_000`）已隐含该范围，与本条款一致，无冲突。

### 需要改的实现或测试

**是 —— 实现（2 处签名 + 1 处调用）**：

| 文件 | 行 | 改动 |
|---|---|---|
| `src/decompmoe/schedule.py` | 109 | `phase_beta_max` 加 `*`，`total_steps` 变 keyword-only |
| `src/decompmoe/schedule.py` | 185-190 | `beta_effective` 加 `*`，`total_steps` 变 keyword-only |
| `src/decompmoe/schedule.py` | 238 | `phase_beta_max(phase, step, total_steps)` → `phase_beta_max(phase, step, total_steps=total_steps)` |

**是 —— 测试（2 处调用）**：

| 文件 | 行 | 改动 |
|---|---|---|
| `tests/test_a3_contract_alignment.py` | 269 | `schedule.phase_beta_max(2, step, 100_000)` → `schedule.phase_beta_max(2, step, total_steps=100_000)` |
| `tests/test_a3_contract_alignment.py` | 270 | `schedule.phase_beta_max(2, step, half)` → `schedule.phase_beta_max(2, step, total_steps=half)` |

**不需要改的**：`tests/test_schedule.py` 的全部 `beta_effective` / `phase_beta_max` 调用点都 ≤ 2 个位置实参（keyword 形式），keyword-only 化后**逐字不变**；`tests/test_a3_contract_alignment.py:274/275/291` 的 `beta_effective(..., total_steps=…)` 本来就是关键字形式，**逐字不变**。

**不改行为的理由**：keyword-only 化**不改变任何计算结果**——默认 `total_steps = 100_000` 下，全部六个 `phase_beta_max` 钉点（`1.0` / `2.5` / `3.99985` / `4.0` / `10.0` / `15.9996`）与既有 `beta_effective` 结果逐位不变。

**并发落地情况（复算收尾时观察，见 §11）**：并发进程走的是**修法 A**（改 spec 声明为 4 参），其 skeleton delta 写：「**`beta_effective` signature is exactly 3 REQUIRED positional args `(gamma, phase, step)` plus one optional 4th positional arg `total_steps` (default `100_000`)** … `phase_beta_max` likewise takes `(phase, step, total_steps = 100_000)`, and the pinned phase windows … are the `total_steps = 100_000` ones — a call with `total_steps ≠ 100_000` moves the ramp windows and MUST NOT be described by those pins」。**该 delta 已包含本节认定为「无论 A 还是 B 都必须补」的范围条款** ⇒ F-07 的内核已满足；`src/decompmoe/schedule.py` 的签名在复算收尾时**仍是 4 参位置形**（未改）。
**本文件仍推荐修法 B**，理由不变（合同应让实现去满足，而不是用文档追认实现；keyword-only 使「位置元数恰为 3」成为字面事实，并让误传第 4 个位置实参在调用点立刻 `TypeError`）。但两条路都可行，**若选 A，则必须同时接受 delta 的那条范围条款**——这一点并发稿已做到，故两条路径的最终 spec 文本可以等价。

---

## F-08 — governance req-gov-1 把「规范根」标注为「实现的二分输出」

### 报告声称

`openspec/specs/governance/spec.md:30` 的 "Superseded in part" 括注写「moving the bisection outputs **onto their canonical values** (`1.1735482746999482 → 1.1735474259197175`; …)」，但实现输出并未落到所列右端值，而是分别偏离 `3.54e-14` / `1.65e-14` / `3.37e-14` rad；`wayfinder` req-11 与 `skeleton` req-6 都正确记录了同一偏差 ⇒ governance 侧是后漂移侧。

### 我的复算

```
(N_e, d_c)   impl output (float64)    spec right-end literal       abs diff
(16, 16)   1.173547425919682        1.1735474259197175       3.530509e-14
           exact float64 = 1.1735474259196820856487875062157399952411651611328125
           exact root   = 1.17354742591971747003506183735     impl-vs-root = 3.53844e-14
(17, 16)   1.1658476215515672       1.1658476215516009       3.375078e-14
           exact root   = 1.16584762155160090136207179358     impl-vs-root = 3.37199e-14
(64, 16)   1.0205068247837297       1.0205068247837132       1.643130e-14
           exact root   = 1.02050682478371321195961999191     impl-vs-root = 1.64594e-14
```

**报告的结论成立**：governance 括注把**规范根**当成了**实现的二分输出**。实现的真实输出是 `1.173547425919682` / `1.1658476215515672` / `1.0205068247837297`，与括注右端值差 `3.53e-14` / `3.38e-14` / `1.64e-14` rad。

**报告数字的两处小偏差**（不影响结论）：
- 报告写「分别偏离 `3.53843862743e-14` / `1.648804e-14` / `3.3701362e-14` rad」。实测：实现输出 vs **规范根** = `3.53844e-14` / `1.64594e-14` / `3.37199e-14`；实现输出 vs **括注字面量** = `3.530509e-14` / `3.375078e-14` / `1.643130e-14`。报告的 `1.648804e-14`（对应 `(64,16)`）两处都对不上——它与本报告 §3.1 第 12 行自报的 `1.64594e-14` 也不自洽。
- 报告在 F-08 正文用「括注右端值」，在「漂移方向取证」段用「规范根」，两者相差 ~`1.6e-16`，混用时结论不变。

**跨 spec 核对（报告的核心取证）—— 成立**：
- `openspec/specs/wayfinder/spec.md:257`：「the corresponding **angle-domain bias** of the impl bisection output from the exact equation root is `≈ 3.54e-14 rad` for `(N_e=16, d_c=16)` and `≈ 1.65e-14 rad` for `(N_e=64, d_c=16)` (`3.53844e-14 rad` and `1.64594e-14 rad` …)」
- `openspec/specs/wayfinder/spec.md:304`：「measured `3.53844e-14 rad` for `(16, 16)` and `1.64594e-14 rad` for `(64, 16)`」
- `openspec/specs/decompmoe-skeleton/spec.md:131`：记录了 impl-internal frame `9.71445146547012e-17` 与 true frame 的分离

⇒ **peer 侧与实测一致，governance 括注是后漂移侧。**

### 判定

**AGREE**。结论成立；报告的 `(64,16)` 偏差数字需更正为 `1.643130e-14`（对括注字面量）或 `1.64594e-14`（对规范根）。

### 修正文本（可直接替换的完整段落）

**文件**：`openspec/specs/governance/spec.md`，req-gov-1 "Policy lineage" 段的 "Superseded in part" 括注（第 30 行）。

**原文片段**：
```markdown
**Superseded in part**: change `2026-10-02-fix-canonical-literal-residual-frame-and-dead-guard` corrects `sphere._betainc_regularized` to its declared intent, moving the bisection outputs onto their canonical values (`1.1735482746999482 → 1.1735474259197175`; `1.1658482974306132 → 1.1658476215516009`; `1.0205068335735599 → 1.0205068247837132`) and truncating the first two 6dp literals to `1.173547` / `1.165847`.
```

**改为**：
```markdown
**Superseded in part**: change `2026-10-02-fix-canonical-literal-residual-frame-and-dead-guard` corrects `sphere._betainc_regularized` to its declared intent, moving the bisection outputs **onto the canonical values to within the bisection's own absolute-bracket resolution** — the implementation's `canonical_voronoi_angle` returns `1.173547425919682` (N_e=16), `1.1658476215515672` (N_e=17) and `1.0205068247837297` (N_e=64), i.e. the canonical roots `1.1735474259197175` / `1.1658476215516009` / `1.0205068247837132` approached to `3.53844e-14` / `3.37199e-14` / `1.64594e-14` rad (the residual of `_cap_radius`'s absolute `break < 1e-13` bracket; pre-fix outputs were `1.1735482746999482` / `1.1658482974306132` / `1.0205068335735599`) — and truncating the first two 6dp literals to `1.173547` / `1.165847`.
```

**provenance 三要素自检**：(a) 三个实现输出 `1.173547425919682` / `1.1658476215515672` / `1.0205068247837297`；三个 canonical 根 `1.1735474259197175` / `1.1658476215516009` / `1.0205068247837132`；三个角域偏差 `3.53844e-14` / `3.37199e-14` / `1.64594e-14` rad；(b) 偏差由 `_cap_radius` 的**绝对**括号判据 `hi − lo < 1e-13` 决定（不是求积误差），规范根由 `½ · I_{sin²θ}((d_c−1)/2, ½) = 1/N_e` 决定；(c) `decompmoe.sphere.canonical_voronoi_angle(N_e, d_c)`（实现输出）+ mpmath `dps=80` 解同一闭式方程（canonical 根）——两侧都给出，读者可自行对账。

**与 peer capability 的一致性**：改后 governance 的三个角域偏差与 `wayfinder` req-11（`:257` / `:304`）和 `decompmoe-skeleton` req-6（`:131`）**逐字一致**（`3.53844e-14` / `1.64594e-14`），不再出现「同一实现输出两套描述」的矛盾。本修正**只**改 governance 侧，peer 侧一字未动 ⇒ 漂移方向（governance 后漂移）被消除而不产生新的不一致。

### 需要改的实现或测试

**否**。`src/decompmoe/sphere.py::canonical_voronoi_angle` 的输出就是它自己的二分结果，peer spec 已如实记录；governance 括注是**文档层**的误标。**可选**：`tests/test_sphere.py::test_voronoi_impl_output_within_1e6_of_exact_root`（第 1159 行）已在 `1e-6` 精度上守护实现输出与精确根的一致性，但它**没有**在 `1e-13` 量级上守护 `3.53844e-14` 这一具体偏差，因此一个「把二分输出改成精确等于规范根」的改动不会让任何测试变红——若要机器化本 finding，可加一条 `abs=1e-13` 量级的断言（属新增强度，非修复义务）。

---

## 9. 总表

| # | finding | 判定 | 报告定性结论 | 涉及文件 | 是否需改代码/测试 |
|---|---|---|---|---|---|
| **F-01** | wayfinder req-5 无条件单位范数断言 | **AGREE** | 成立（数字 `‖C‖=0.0`、差值 `1.0`、漂移方向均复现） | `openspec/specs/wayfinder/spec.md:85-87`（req-5 Scenario） | 否（spec 文本） |
| **F-02** | skeleton req-6 `d_c=2` 残差「平坦」不成立 | **DISAGREE** | **不成立**：spec 字面量在其自述参考系下逐位复现（`3.229401e-16` @81.34°、`3.379795e-16` 稠密），spec 亦非内部不自洽 | `openspec/specs/decompmoe-skeleton/spec.md:157`（仅补网格构造条款） | 否（可选补一条测试） |
| **F-03** | req-24 `γ*` 的 σ 标注错误 / `−2.0e-6` 偏离 8× | **AGREE** | 成立（σ 标注为假；真裕度 `−2.51e-7`；`−2.0e-6` 两种读法都产生不出） | `openspec/specs/wayfinder/spec.md:717`；`src/decompmoe/schedule.py:153,158` | **是**（spec + `schedule.py` docstring） |
| **F-04** | `1.41e-5` 裕度未命名空间 | **REFINE** | 成立（数字全对；空间未命名；`3574` 为显示舍入产物，真值 `3570.01`） | 同 F-03 同一句 | **是**（并入 F-03 的替换段落 + `schedule.py`） |
| **F-05** | skeleton req-20 vs wayfinder req-26 容差互斥 | **AGREE** | 成立（`1e-4/5e-6 = 20`、`0.1549%`；测试行号应为 `:194`/`:204`，非 `:195`/`:205`） | `openspec/specs/decompmoe-skeleton/spec.md:525,537`；`openspec/specs/wayfinder/spec.md:762`；`tests/test_schedule.py:194`（+`:200-203` 注释） | **是**（spec ×2 + 测试 1 条断言 + 注释） |
| **F-06** | gov 义务 7 跨种子统计量无法经公共接口复现 | **AGREE** | 成立（数值全对；`torch.manual_seed` 给出 spread = SD = 0；唯一路径是重绑定 `sphere.VORONOI_AREA_SEED`） | `openspec/specs/governance/spec.md:28,63` | 否（spec 文本；可选加 1 条测试） |
| **F-07** | req-20 声明的 `beta_effective` 签名与实现不符 | **AGREE** | 成立（签名 4 参）；**更正**：全仓以位置传 `total_steps` 的只有 **3 处且全是 `phase_beta_max`**；`beta_effective` 侧 **0 处** | `openspec/specs/decompmoe-skeleton/spec.md:525,527`；`src/decompmoe/schedule.py:109,185-190,238`；`tests/test_a3_contract_alignment.py:269,270` | **是**（实现 3 处 + 测试 2 处 + spec 2 处） |
| **F-08** | gov 把「规范根」标成「实现的二分输出」 | **AGREE** | 成立（实现输出 `1.173547425919682` 等，偏离根 `3.54e-14`/`1.65e-14`/`3.37e-14`）；**更正**：`(64,16)` 偏差为 `1.643130e-14`（对括注字面量）/ `1.64594e-14`（对规范根），报告的 `1.648804e-14` 两处都对不上 | `openspec/specs/governance/spec.md:30` | 否（spec 文本） |

**合计**：**agree = 5**（F-01, F-03, F-05, F-06, F-07, F-08 中 F-08/F-01 为纯 spec 文本修正）、**refine = 1**（F-04）、**disagree = 1**（F-02）。

> 计数口径：F-08 的「agree」含报告数字的一处需更正（`(64,16)` 角域偏差），F-02 的「disagree」附一项真实的次生缺陷（稠密上界网格相关，超出 1.5%）。

**必须改代码或测试的 finding**：**F-03、F-04**（`src/decompmoe/schedule.py` docstring）、**F-05**（`tests/test_schedule.py:194` 断言与 `:200-203` 注释）、**F-07**（`src/decompmoe/schedule.py:109,185-190,238` + `tests/test_a3_contract_alignment.py:269,270`）。
**只需改 spec 文本的 finding**：**F-01、F-02、F-06、F-08**（F-02 只需补一条网格构造条款）。

---

## 10. 复算清单与可重跑入口

全部脚本位于 `/tmp/vfy2/`（仓库外，未写入仓库）。每条脚本均为自包含，只依赖 `decompmoe`（`PYTHONPATH=src`）、`mpmath`、`torch`、`numpy`：

```bash
cd /home/brra1n0/myProject/DecompMoE
PYTHONPATH=src uv run python /tmp/vfy2/f01.py       # F-01
PYTHONPATH=src uv run python /tmp/vfy2/f0304.py     # F-03 / F-04
PYTHONPATH=src uv run python /tmp/vfy2/f03b.py     # F-03（γ* 的 cap/frame 溯源）
PYTHONPATH=src uv run python /tmp/vfy2/f04b.py     # F-04（两空间裕度与斜率互换）
PYTHONPATH=src uv run python /tmp/vfy2/f02.py      # F-02（读法 A/B）
PYTHONPATH=src uv run python /tmp/vfy2/f02c.py     # F-02（四读法 × 八种网格；命中 spec 字面量）
PYTHONPATH=src uv run python /tmp/vfy2/f02d.py     # F-02（81.34° 处的逐读法数值）
PYTHONPATH=src uv run python /tmp/vfy2/f0507.py    # F-05 / F-07
PYTHONPATH=src uv run python /tmp/vfy2/f05b.py     # F-05（容差敏感性）
PYTHONPATH=src uv run python /tmp/vfy2/f06.py      # F-06（两条复现路径）
PYTHONPATH=src uv run python /tmp/vfy2/f06b.py     # F-06（度数域的 spread / SD）
uv run python /tmp/vfy2/f07c.py                    # F-07（AST 调用点普查，无需 PYTHONPATH）
PYTHONPATH=src uv run python /tmp/vfy2/f08.py      # F-08
```

**环境**：`uv run`（Python 3.13.15，torch 2.12.1+cu130，mpmath 1.3.0，numpy 2.x，pytest 9.1.1）。

**仓库状态**：本次复算**未修改任何被版本控制的文件**，**未执行任何 git 写操作**；`git rev-parse HEAD` 在复算前后均为 `4f3fd3d93d221dbad81e3fc507bc3d19dfb3845c`。本文件位于 `.audit/`（被 `.gitignore` 排除），不受版本控制。

---

## 11. 并发工作树观察（复算收尾时）

复算结束、写入本文件时，`git status --porcelain` 显示：

```
 M src/decompmoe/schedule.py
 M tests/test_schedule.py
?? openspec/changes/2026-10-29-fix-session-review-spec-math-f01-f08/
?? tests/test_spec_math_corrections.py
```

**这三处改动不是本复算所作**——本复算的全部写入只有 `/tmp/vfy2/*.py`（仓库外）与本文件；`openspec/specs/**` 在整个复算期间**一字未改**（`git status --porcelain openspec/specs` 为空），因此 **8 条 finding 的 spec 侧全部仍然成立、尚未被修复**。两处 `M` 的 mtime 均为 `2026-10-29 15:38:49`，晚于本复算的绝大多数测量脚本（15:33–15:38），且改动内容是**同一批 finding 的修复实现**，可判定为并发会话的产物。

并发改动与本文件的关系：

| 并发改动 | 落地内容 | 与本文件的关系 |
|---|---|---|
| `src/decompmoe/schedule.py:152-160`（docstring） | 删掉 `logit(0.49841943…)`，改为 `γ* = logit(σ(γ*))`、`σ(γ*) = (cap − 0.1)/31.9 = 0.498420062695924765`、裕度 `−2.507862e-07`、β-space 标注、`≈ 3570×` | **与本文件 F-03/F-04 的推荐数值逐位一致**（独立复算得到同一组数） |
| `tests/test_schedule.py:194` | `abs=1e-4` → `abs=5e-6` | **与本文件 F-05 的推荐一致**，但**遗漏 `f"actual={...}"` 消息**（governance req-gov-1 义务 5）与紧邻注释的同步 |
| `openspec/changes/2026-10-29-…/specs/*` | 三份 peer 的 delta 草稿 | 已含 F-03/F-04/F-05 的修正方向；**F-07 选了修法 A**（声明 4 参）而非本文件推荐的修法 B，但**已包含本文件认定为必缺的「钉点仅在 `total_steps = 100_000` 下成立」范围条款** ⇒ F-07 内核已满足 |
| `tests/test_spec_math_corrections.py` | 7 条新断言 | 实跑 **7 passed**；其中对 `−2.507862e-07` 等数值的断言与本文件独立复算一致 |

**并发稿中一处需更正的标注**（F-05 域，见 F-05 节末）：并发 delta 写「the exact value `ln(15/16) = −0.064538521137571081`」；独立复算给出精确闭式 `ln(15/16) = −0.06453852113757117167292`（mpmath `dps=40`），而 `−0.064538521137571081` 是**实现输出** `gamma_reset_for_phase4(16.0)` 的 float64 读数。把实现输出标为闭式精确值属 `governance` req-gov-5 **C2** 类缺陷，建议在归档前更正。

**复算有效性**：并发改的两处均**只影响注释与一条测试断言**，**不改变任何可执行语句**（`schedule.py` 的 diff 仅覆盖 docstring 行；`test_schedule.py` 的 diff 仅覆盖一条断言的容差与注释）。因此本文件 8 条 finding 的**全部实测值不受影响**。另：`uv run pytest tests/test_spec_math_corrections.py -q` 实跑 **7 passed**。
