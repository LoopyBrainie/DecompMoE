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
      全文替换 req-6）— 验证：body 段的两处替换均命中；`openspec validate
      --change 2026-10-19-fix-ne2-plateau-attribution --strict` 通过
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

## 3. 集成门禁

- [x] 3.1 跑完整门禁 — 验证：`uv run python scripts/run_gates.py` → **exit 0**
      （9 lints 全 PASS、`openspec validate --specs` PASS、anchor coverage
      74/74 PASS、pytest 629 passed / 1 skipped PASS）。若返回 exit 2
      （`GATE RESULT INVALID`，`req-gov-8`），该结果不可读作通过，须待工作树
      落定后重跑
- [x] 3.2 确认 delta 可被 sync 消费 — 验证：delta 的 req-6 全文与现行 spec 的
      对应块除两处替换外逐词相同（`evidence/build_delta.py` 的逐词 diff）；
      `openspec validate --change <name> --strict` 通过

## Workflow follow-up

- 评审通过后归档本 change；`/opsx:archive` 前置门禁即 3.1 的命令。
- 归档时按 `req-gov-10` 走「写账本 → 归档 → 比对 → 手术式补回 → 复测」，
  **禁止重跑 archive** 修复被吞的 anchor——req-6 之后紧跟下一个 Requirement 的
  `<a id="req-…"></a>`，是已知的高危边界（见 design.md 风险节）。
- sync 写主 spec 前须确认并发 session 的工作树已落定（当前
  `src/decompmoe/sphere.py` / `src/decompmoe/config.py` 由另一 session 在写），
  否则 `run_gates.py` 会报 `GATE RESULT INVALID`（exit 2）。
- 实现侧无需改动：`src/decompmoe/sphere.py` 的 docstring 已在 commit
  `17c7ba3` 写明正确机制与两个 frame；本 change 只让 spec 与之对齐。
