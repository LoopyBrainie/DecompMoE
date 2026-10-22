# Tasks

> **基线**：HEAD `1261f59`（2026-10-20）。工作树在该基线处已落定
> （`git status --porcelain` 输出为空；落定前有 17 个文件因 CRLF/stat 缓存显示
> modified，`git diff --ignore-cr-at-eol` 为空，即无语义改动）。
>
> **写集**：`tests/test_sphere.py`、`tests/test_config.py`、
> `openspec/changes/2026-10-20-fix-guard-gaps-voronoi-table-config-fields-eps-default/**`。
> 与 `2026-10-19-fix-ne2-plateau-attribution` 的写集零重叠；本 change 无
> req-6 delta，故与它的归档无顺序依赖。
>
> **基线计数**（`uv run pytest -q`，把本 change 的两个测试文件 stash 后测得）：
> **642 passed, 1 skipped @ `1261f59`**。带本 change 时 **645 passed, 1 skipped
> @ `1261f59`**——差值恰为 **+3**（新增 test function 3 个，W1/W5 为就地改写）。

## 1. 证据

- [x] 1.1 写 `evidence/mutation_check.py`：七条变异（M1–M6，含 M5b）的可重跑
      验证器 ——
      备份目标文件 → 施加变异 → 跑指定 pytest 节点 → 断言**期望的红/绿**且断言
      失败输出含守卫自身的特征串 → 还原 → 校验还原后**字节一致**。
      **verify**：脚本对每条变异打印 `PASS <id> <expectation>`；任一条不符即
      `exit 1`；脚本结束时 `git status --porcelain` 仍只有本 change 的两个测试
      文件与新 change 目录。
      **实测**：`uv run python …/evidence/mutation_check.py`（基线 `1261f59`）→
      **7/7 expectation(s) met**；`git diff --stat src/` 输出为空（`src/` 逐条还原）。
- [x] 1.2 记录基线计数 ——
      **verify**：`uv run pytest -q` 的实测计数写入本文件并**附基线 commit**
      （`scripts/lint_no_baseline_counts.py` 要求证据散文里的计数声明其基准）。
      **实测**：见文首「基线计数」；`lint_no_baseline_counts.py` → OK。

## 2. 守卫实现

- [x] 2.1 W1：`tests/test_sphere.py::test_no_hardcoded_table_values` 改写断言体 ——
      照 req-6 Scenario 规定的形式 grep 四个 MVP **数值**（边界精确匹配：前后
      不得再接数字或小数点），要求 0 命中；保留 `_VORONOI_MVP_TABLE` 标识符
      tripwire。测试名不变（与 Scenario 标题同名）。docstring 写明「四值 grep
      抓不到正确取值的表」与口径选择的理由。
      **verify**：测试通过（见 4.1）；`src/decompmoe/sphere.py` 对四个值的命中数
      为 0（`grep -c "0.9076" src/decompmoe/sphere.py` → 0，四个值均 0）。
- [x] 2.2 W2：新增 `tests/test_sphere.py::test_canonical_voronoi_angle_has_no_constant_return_path` ——
      G1：`sphere.py` 无模块级 dict 字面量；G2：`canonical_voronoi_angle` 的
      **可执行体**（`fn.body`，不含签名与注解）内无常数/条件常数返回、无内联
      dict、无 subscript、无 `dict.get`/`dict.getitem`。用 `ast.parse` 解析
      （docstring 不参与）。失败信息内嵌 `actual={...}`。
      **verify**：测试通过（见 4.1）；变异 M1 报红，且失败输出含守卫自身的
      「must have no hard-coded fast path」特征串（见 3.1）。
- [x] 2.3 W3：新增 `tests/test_config.py::test_mvp_field_set_is_exactly_the_geometric_constants_plus_beta_initial` ——
      按 req-21 Scenario 规定的枚举形式断言字段集精确等于 11 项；失败信息内嵌
      `actual={sorted(names)}`。
      **verify**：测试通过（见 4.1）；变异 M2 报红，失败输出含 `beta_max`（见 3.2）。
- [x] 2.4 W4：新增 `tests/test_sphere.py::test_spherical_l2_normalize_default_eps_is_1e_6` ——
      `inspect.signature` 钉住 `eps` 默认值为 `1e-6`
      （`pytest.approx(1e-6, abs=1e-12)`，与 `tests/test_extraction.py:461` 同形）。
      **verify**：测试通过（见 4.1）；变异 M3 报红，失败输出含
      「default MUST be 1e-6」（见 3.3）。
- [x] 2.5 W5：`tests/test_sphere.py::test_canonical_voronoi_angle_not_arctan_shortcut`
      的「3b」轴由朴素子串扫描改为 **AST body 作用域** ——
      按被调用名禁 `atan`/`atan2`/`arctan`/`acos`/`asin`/`acosh`/`sqrt`，并禁
      任何 `ast.BinOp`+`ast.Pow`。测试名与其余三轴**不动**（req-16 写明该测试名
      MUST 被引用）。
      **verify**：测试通过（见 4.1）；变异 M4（docstring 写入 `sqrt`）**保持绿**、
      变异 M5b（值不变、只引入禁止构造）报红且失败输出含「executable body」
      （见 3.4 与 3.6）。
- [x] 2.6 补 `tests/test_sphere.py` 的模块级 import（`ast`、`re`、`textwrap`、
      `pathlib`），并把 `test_no_hardcoded_table_values` 里的**局部**
      `from pathlib import Path` 提到模块级（两个消费方：W1 与 W2）。
      **verify**：`grep -n "^import ast\|^import re\|^from pathlib" tests/test_sphere.py`
      命中 3 处（`ast` / `re` / `pathlib`，基线 `1261f59`）；函数体内不再有
      `from pathlib import Path`（`grep -n "    from pathlib import Path"` → 0 命中）。

## 3. 变异验证

- [x] 3.1 M1：插入模块级表 `_T = {(16, 16): 1.1735474259197175, (64, 16): 1.0205068247837132}`
      （**正确值**）并接上快路径 → **W2 报红**，失败输出含守卫特征串。
      **实测**：`PASS M1: expect-fail OK (guard message 'must have no hard-coded fast path' present)`。
- [x] 3.2 M2：`MVPConfig` 增加 `beta_max: float = 32.0`（12 字段，spec 明文禁止）
      → **W3 报红**，失败输出含 `beta_max`。
      **实测**：`PASS M2: expect-fail OK (guard message 'beta_max' present)`。
- [x] 3.3 M3：`spherical_l2_normalize` 的 `eps` 默认 `1e-6` → `1e-5` → **W4 报红**。
      **实测**：`PASS M3: expect-fail OK (guard message 'default MUST be 1e-6' present)`。
- [x] 3.4 M4：在 `canonical_voronoi_angle` 的 **docstring** 里写入 `sqrt` →
      **W5 保持绿**（证伪红已消除）。
      **实测**：`PASS M4: expect-pass OK`。旁证：同一条变异下**旧**的朴素子串
      扫描会命中 `asin` / `sqrt` 两个记号——即它原本就是伪红。
- [x] 3.5 M5：把返回改成 `math.atan(math.pi / (signature_dim ** 0.5))` 形式的短路
      → **W5 报红**。
      **实测**：`PASS M5: expect-fail OK`。
- [x] 3.6 M5b（实施中新增，把 M5 拆成两支）：**返回值不变**、只引入禁止构造
      `_shortcut = math.atan(math.pi / (signature_dim ** 0.5))` → **W5 报红**，
      失败输出含「executable body」。
      **为什么要有这一支**：M5 会被该测试的**第一轴**（6dp 字面量）先拦下，因此
      它证明了「测试会红」，却**没有隔离出源码轴**——只有把返回值保持正确，
      才可能证明是**源码轴**抓到了 `** 0.5` 这一写法（即旧朴素扫描的漏报方向）。
      **实测**：`PASS M5b: expect-fail OK (guard message 'executable body' present)`。
- [x] 3.7 M6：无变异基线 → W1/W2/W3/W4/W5 全绿。
      **实测**：`PASS M6: expect-pass OK`（一次调用跑全部守卫节点）。
- [x] 3.8 变异后**工作树复原** ——
      **verify**：七条变异跑完后 `git status --porcelain` 只显示本 change 的两个
      测试文件（已修改）与新 change 目录（未跟踪）；`git diff --stat src/`
      输出为空。
      **实测**：`git diff --stat src/` → 空；`src/decompmoe/sphere.py` 与
      `src/decompmoe/config.py` 逐条还原并经 sha256 校验。

## 4. 集成门禁

- [x] 4.1 `uv run pytest -q` → 绿；新增 test function **+3**（W2/W3/W4），W1/W5
      为就地改写。计数**连同基线 commit** 记入本文件。
      **实测**：`645 passed, 1 skipped @ 1261f59`；基线 `642 passed, 1 skipped
      @ 1261f59`（stash 本 change 的两个测试文件后测得），差值 **+3**。
- [x] 4.2 `uv run python scripts/run_gates.py` → **exit 0**（lint 全部 PASS、
      `openspec validate --specs` PASS、anchor coverage PASS、pytest PASS）。
      **实测**：`GATE OK: all gates passed on a stable worktree`，`exit 0`；
      9 个 lint 全 PASS（基线 `1261f59`）；`anchor coverage (74 anchor(s) across 3 capabilit(ies))`
      PASS；`pytest — 645 passed, 1 skipped` PASS。
      判读纪律（req-gov-8）：本次跑前 `git status --porcelain` 的 3 个 dirty
      entry（2 个测试文件 + 1 个新 change 目录，基线 `1261f59`）在跑前跑后**未变**，故
      `stable worktree` 成立；若返回 exit 2（`GATE RESULT INVALID`）该结果
      不可读作通过。
- [x] 4.3 `openspec validate 2026-10-20-fix-guard-gaps-voronoi-table-config-fields-eps-default --strict`
      → 通过。
      **实测**：`Change '2026-10-20-fix-guard-gaps-voronoi-table-config-fields-eps-default' is valid`
      + `skip_specs is set in .openspec.yaml: change declares no spec-level
      behavior changes, zero deltas accepted`，`exit 0`。
- [x] 4.4 CRLF 卫生 ——
      **verify**：两个改动文件字节级 CRLF 计数为 0（`grep -c $'\r'`）；
      `git diff --stat` 不报 `CRLF will be replaced by LF`。
      **实测**：两个文件的 CRLF 计数均为 0；`git diff --stat tests/` 无该告警。
- [x] 4.5 写集边界 ——
      **verify**：`git status --porcelain` 显示的文件仅为
      `tests/test_sphere.py`、`tests/test_config.py` 与本 change 目录；
      `openspec/specs/**` 与 `src/**` **0 行**改动（基线 `1261f59`）
      （`git diff --stat -- openspec/specs src` 输出为空）。
      **实测**：`git diff --stat -- openspec/specs src` → 空。

## Workflow follow-up

- **归档**：`openspec archive 2026-10-20-fix-guard-gaps-voronoi-table-config-fields-eps-default --yes`。
  终端应输出 `archived as '2026-10-20-fix-guard-gaps-voronoi-table-config-fields-eps-default'`，
  且 `openspec list` 不再列出该 change。
- **归档后复跑门禁**：`uv run python scripts/run_gates.py` → exit 0。本 change
  **零 delta**，故**无 anchor 吞并风险**（req-gov-10 的「写账本 → 归档 → 比对 →
  手术式补回」流程不适用）；但归档会移动目录，故仍须复跑确认绿。
- **归档走 sync 路径**（默认）：本 change 无 `specs/` delta，sync 对主 spec 无
  写入；若误选 “Archive without syncing”，主 spec 同样不变——零 delta 下
  两种路径对 spec 的效果相同。
- **与并发归档的相互作用**：`2026-10-19-fix-ne2-plateau-attribution` 独立且已完成
  （24/24），本 change 无 req-6 delta，与它**无顺序依赖**；若它被并发归档，只需
  在工作树落定后重跑门禁。
