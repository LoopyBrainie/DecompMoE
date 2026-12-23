# Tasks

> **基线**：`17c7ba3`（2026-10-19）。工作树在该基线处干净（`git status
> --porcelain` 输出为空）。本 change 的写集限于
> `openspec/changes/2026-10-19-fix-ne2-plateau-attribution/**`，与并发 session
> 在写的 `src/decompmoe/sphere.py` / `src/decompmoe/config.py` 零重叠。

## 1. 证据

- [x] 1.1 写 `evidence/measure_ne2_plateau.py`：二分实测平台左缘 `b`（谓词
      `math.sin(theta) == 1.0`，更新方向为 TRUE → `hi = mid`、FALSE →
      `lo = mid`）、平台宽度、`N_e = 2` 答案相对 `b` 的位置、`math.sin` 与
      `_cap_area` 在答案处的取值、两个 frame 的数值、以及
      `N_e = 2 / 3 / 4 / 8 / 16 / 32 / 64`（基线 `17c7ba3`）的残差表 — 验证：
      脚本打印 `b = 1.5707963162581846`、宽度 `1.053671194739536e-08`、答案
      `1.5707963162581635`、gap `2.1094237467877974e-14`（95 ulps）、
      `math.sin = 0.9999999999999999`、`_cap_area = 0.49999997735653384`、
      relative `6.707892590462264e-09`、absolute `1.0536733041632829e-08`，
      残差表 `N_e = 2` 为 `2.264347e-08`
      且其余六个 `N_e` 均 `≤ 2.91e-14`
- [x] 1.2 写 `evidence/build_delta.py`：从现行 spec 机械抽取 req-6 全文并做
      两处定点替换后写出 delta，不手工转录 — 验证：脚本对两处 anchor 各打印
      `patched`；逐词 diff 确认差异仅限该两处

## 2. 规范文本

- [x] 2.1 生成 `specs/decompmoe-skeleton/spec.md`（`## MODIFIED Requirements`
      全文替换 req-6）— 验证：body 段的五处替换均命中；`openspec validate
      2026-10-19-fix-ne2-plateau-attribution --strict` 通过
- [x] 2.2 确认 req-6 的 `< 1e-9` 界限定为「every `N_e >= 3`」并具名 `N_e = 2`
      的例外 — 验证：delta 文本含 `for every \`N_e >= 3\`` 与
      `2.264347e-08`，且不含无条件的 `(residual \`< 1e-9\`, holding in`
- [x] 2.3 确认 `N_e = 2` 归因句改为二分 bracket 归因并显式否认早返回 — 验证：
      delta 文本含 `does **not** land ON the \`x >= 1.0\` early-return plateau`
      与 `2.1094237467877974e-14`
- [x] 2.4 确认两个相近数字被声明为不同量 — 验证：delta 文本含
      `DISTINCT quantities` 与 `1.0536733e-08` / `1.0536712e-08` 两值
- [x] 2.5 确认保留正确的两个既有数字 — 验证：delta 文本仍含 `6.71e-9` 与
      `1.0537e-8`，且 `6.71e-9` 仍标为 **relative to `π/N_e`**
- [x] 2.6 确认锚点与豁免状态不变 — 验证：delta 不含 `<a id=` 行（锚点由 sync
      保留在主 spec）；`req-6` 仍在 `scripts/lint_no_source_field_drift.py` 的
      `SOURCE_EXEMPTIONS` 中登记为 `("decompmoe-skeleton", "req-6")`，故本
      Requirement 无 `**Source:**` 字段是既有豁免，delta 不新增该字段
- [x] 2.7 确认写集未越界 — 验证：`git status --porcelain` 只显示本 change
      目录为未跟踪；`openspec/specs/`、`src/`、`tests/` 均无改动
- [x] 2.8 修 A1：`d_c = 2` 的根断言去掉自由变量 `N_e` 并区分数学根与实现
      返回值 — 验证：delta 文本含 `targets \`π/N_e\`, which is \`π/2\` only at
      \`N_e = 2\`` 与 `never the exact root`，且不含 `== π/2\` exactly`
- [x] 2.9 修 A2：「与 `N_e` 无关」的偏差声明限定为 `N_e >= 4` 并给出逐点
      实测值与两个例外 — 验证：delta 文本含 `independent of \`N_e\` for \`N_e
      >= 4\``、`4.463097e-14`、`4.464484e-14`、`1.509903e-14`、
      `1.0536733e-08`
- [x] 2.10 修 A9：把「the implementation DOES attain that identity」限定到
      QUADRATURE — 验证：delta 文本含 `identity **in the QUADRATURE**`
- [x] 2.11 修 delta 自身的 frame 缺失：`N_e = 2` 的残差必须带
      `signature_dim`，并列出其随 `signature_dim` 的增长 — 验证：delta 文本含
      `2.264347e-08` **at `signature_dim = 16`**、 `4.743187e-09`、
      `1.517820e-08`、`3.283290e-08`、`4.699776e-08`
- [x] 2.12 修平台宽度的等号 — 验证：delta 文本含 `≈ \`2^(-53/2)\``（基线
      `17c7ba3`）与 `1.7e-8` 相对差说明，且不含 `rad = \`2^(-53/2)\``

## 3. 配套实现修正（独立 commit，同一缺陷族）

- [x] 3.1 修 `src/decompmoe/sphere.py` 的 ulp 标签：实测 `math.sin(theta)` 为
      `1 - 2^-53`（`1.0` 之下 **1** 个 ulp），`x = sin^2(theta)` 为
      `1 - 2^-52`（**2** 个 ulp）；原文把「2 ulps」贴在了 sin 上 —
      验证：docstring 含 `ONE ulp below \`1.0\`` 与 `TWO ulps`；新增测试
      `test_n_e_2_ulp_labels_match_the_quantity_they_qualify` 以
      `nextafter` 双向锁定
- [x] 3.2 清 `tests/test_sphere.py` 中被推翻的归因：注释、断言消息与变量名
      `plateau` / `plateau_angle` — 验证：文件中不再出现
      「lands on the pi/2 plateau」；断言本身未改（其数值正确）
- [x] 3.3 补 M6 守卫：绝对距离与平台宽度这两个数字必须被钉住且不可互换 —
      验证：新增测试 `test_absolute_distance_and_plateau_width_are_distinct_figures`
      用**有符号**差与 `abs=0` 锁定顺序；变异（互换两个数字）→ 报红。
      `abs=0` 是承重的：`pytest.approx` 的默认 `abs=1e-12` 会吞掉本尺度的
      全部差异，使「两数必须不同」恒真
- [x] 3.4 确认无回归 — 验证：`uv run pytest` → **629 passed, 1 skipped**（与
      改前基线逐条一致；本轮新增 2 项测试，计数相应 +2）

## 4. 第二轮审计后在本 session 范围内的补正

第二轮审计（针对 HEAD `17c7ba3`）共报 A1–A9 / B1–B6 / C1–C4。本节只记
**落在本 session 写集内**的那些；范围外的见 design.md 的「范围外」节。

- [x] 4.1 F13（NIT）：`scripts/recompute_docstring_numbers.py` 与
      `tests/test_sphere_docstring_numeric_recompute.py` 各自实现了一遍平台
      二分，“更新规则写反”有**两处**可回归 — 验证：测试侧**不再实现二分**，
      改为闭式推导（`sin θ` 舍入为 `1.0` 当且仅当 `sin θ ≥ 1 - 2^-54`，故
      `δ ≤ sqrt(2^-53)`）加**定义性**验证（`_cap_area(b) == 0.5` 且
      `_cap_area(nextafter(b,0)) != 0.5`）。二分规则现只存于脚本一处，
      且作为独立的 MEASUREMENT 与测试的闭式互校
- [x] 4.2 C2(b) / B2：`break < 1e-13` 这一字面在既有套件中无任何测试钉住
      （变异为 `1e-9` 时 `tests/test_sphere.py` 全绿） — 验证：新增
      `test_cap_radius_matches_its_documented_algorithm`（对**文档化算法**
      的独立复刻，含 `break < 1e-13` 与中点返回）、
      `test_cap_radius_returns_the_bracket_midpoint_not_an_endpoint`、
      `test_cap_radius_bracket_is_narrower_than_its_declared_tolerance`；
      变异 `1e-13 → 1e-9` → 报红
- [x] 4.3 C2(c) / M9：中点语义原先只由旧的 `tests/test_sphere.py` 守着，
      本 session 的新文件未纳入 — 验证：4.2 的三项已覆盖，且 4.2 的变异
      `return 0.5*(lo+hi) → return lo` → 报红
- [x] 4.4 C4（本 session 范围内的部分）：本 change 改的是 **spec 数值**，
      而 req-6 的数值层原先**零可执行锚定**（审计的 M10/M11/M12 三类 spec
      篡改全套件 0 失败） — 验证：新增
      `test_effective_req6_states_the_correct_n_e_2_attribution`（被推翻的
      断言必须**不在**文本里）与
      `test_effective_req6_numbers_match_the_implementation`。后者按
      **上下文**提取每个数字（绑定到其 frame 词）并要求它**就是**测量值按
      其自身精度舍入的结果（`float(f"{measured:.{sig}g}")`），因为公差带在
      7 位有效数字下无法分辨末位（舍入误差与末位改动同量级）。变异：改
      残差数字 / 换 absolute 与 width 的 frame / 改 overshoot 末位 → 前两类
      报红；第三类是**浮点恒等**（`float('...7975e-14') ==
      float('...7974e-14')`），无可分辨的缺陷

## 5. 集成门禁

- [x] 5.1 跑完整门禁 — 验证：`uv run python scripts/run_gates.py` → **exit 0**
      （9 lints 全 PASS、`openspec validate --specs` PASS、anchor coverage
      74/74 PASS、pytest 631 passed / 1 skipped PASS）。若返回 exit 2
      （`GATE RESULT INVALID`，`req-gov-8`），该结果不可读作通过，须待工作树
      落定后重跑
- [x] 5.2 确认 delta 可被 sync 消费 — 验证：delta 的 req-6 全文与现行 spec 的
      对应块除五处替换外逐词相同（`evidence/build_delta.py` 的逐词 diff）；
      `openspec validate 2026-10-19-fix-ne2-plateau-attribution --strict` 通过

## Workflow follow-up

- 评审通过后归档本 change；`/opsx:archive` 前置门禁即 5.1 的命令。
- ⚠️ **归档必须走 sync**（`openspec archive` 的默认路径）。本 change 的
  配套守卫 `tests/test_sphere_docstring_numeric_recompute.py::
  test_effective_req6_states_the_correct_n_e_2_attribution` 把“生效的 req-6
  文本”解析为：**待归档的 delta 存在时用 delta，否则用主 spec**。因此
  归档时若选 “Archive without syncing”，主 spec 将仍保留被推翻的旧句，
  而 delta 已移入 archive/，该守卫会转红——这是**正确**的行为（spec 确实
  尚未修正），但会阻断随后的门禁。须先 sync 再移动 changeRoot。
- 归档时按 `req-gov-10` 走「写账本 → 归档 → 比对 → 手术式补回 → 复测」，
  **禁止重跑 archive** 修复被吞的 anchor——req-6 之后紧跟下一个 Requirement 的
  `<a id="req-…"></a>`，是已知的高危边界（见 design.md 风险节）。
- sync 写主 spec 前须确认并发 session 的工作树已落定（当前
  `src/decompmoe/sphere.py` / `src/decompmoe/config.py` 由另一 session 在写），
  否则 `run_gates.py` 会报 `GATE RESULT INVALID`（exit 2）。
- 实现侧的配套修正已随本 change 提交（`64766fd` 修 ulp 标签归属、清
  `tests/test_sphere.py` 中被推翻的归因；`199a963` 补 bisection 契约守卫与
  spec 数值锚定）：`src/decompmoe/sphere.py` 的 docstring 自 `17c7ba3` 起即
  写明正确机制与两个 frame，**可执行行为全程未变**（空白化 docstring 后
  AST 逐节点相同）。
