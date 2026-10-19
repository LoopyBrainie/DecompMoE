# Tasks

> **基线**：`a7bd0ca`。工作树在该基线处有 2 个**非本 change** 的并发 session 修改（`openspec/changes/archive/2026-10-18-correct-audit-ledger-claim-drift-fix015-032-035/evidence/reverify_fix015_032_035.py` 与 `.txt`）。本 change 不触碰这两个文件。
>
> **实际执行记录**：HEAD 在执行时已从 `a7bd0ca` 移动到 `8a62bc5`（并发 session 提交），且其 archive 修改扩至 5 个文件。`git diff --stat a7bd0ca..HEAD -- openspec/specs/ src/ tests/ scripts/` 输出为空，即全部被测量的树未漂移。按本节规定的「HEAD 已移动则停止并重新复算」分支，四个证据脚本（1.2–1.5）**在当前 HEAD 上重跑**，全部逐位复现基线数值，故 `a7bd0ca` 作为数值基线实质成立。`1.1735482746999482` 等 pre-fix 输出仅存于归档，不在 live 树中。

## 1. 基线确认与证据脚本

- [x] 1.1 确认基线并处理 HEAD 漂移 — 验证：`git diff --stat a7bd0ca..8a62bc5 -- openspec/specs/ src/ tests/ scripts/` 输出为空（被测量的树未漂移），且 1.2–1.5 的四个证据脚本在当前 HEAD 上逐位复现基线数值；并发 session 的 5 个 archive 修改全程未被本 change 触碰
- [x] 1.2 写 `evidence/measure_frames.py`：对 N_e=16 与 N_e=64 分别输出 true frame（mpmath `dps=120` @ 精确十进制 θ）、impl frame（`_cap_area(float64(θ), 16)`）、`G'(θ₀)`、`G'·(字面量−真根)`、`G'·|float64(θ)−真根|` 与积分余项 — 验证：脚本复现 `9.71445146547012e-17`、`1.463587237910809013168087e-17`、`3.469446951953614e-17`、`1.9420345120803994000206689e-18`
- [x] 1.3 写 `evidence/derive_residual_attribution.py`：由真根独立推导该残差，并打印 bisection 停机判据允许的残差上界 `1e-13` 与实测值的量级差 — 验证：脚本输出两者的比值约 `6.8e3`（N_e=16）与 `5.1e4`（N_e=64），即四个数量级
- [x] 1.4 写 `evidence/measure_mc_seeds.py`：以 `sphere.VORONOI_AREA_SEED` 逐种子注入，crosspolytope(32)、`VORONOI_AREA_SAMPLES = 1_000_000`、种子 `0/1/7/42/123/999/20260929/31337`，输出 8 个 θ̂、spread 与 SD；并按 `torch.manual_seed(0)` 复算三个 equal-area witness 的 gap — 验证：spread `3.6779e-05`、SD `1.5331e-05`、gaps `6.456073e-05` / `2.481706e-05` / `2.266677e-05`，且与 `sphere.py:267` 的 `3.68e-5°` / `1.53e-5°` 一致
- [x] 1.5 写 `evidence/round_check.py`：`Decimal` 正确舍入校验两个 spec 常数是否为各自精确值的 26 位有效数字正确舍入形式 — 验证：两组 `string-identical=True`，确认「数值本身无误、缺陷纯在 frame 标注与归因」

## 2. 规范文本：frame 标注与归因

- [x] 2.1 按 `specs/governance/spec.md` delta 全文替换 req-gov-1 — 验证：`grep -c "set by the bisection stopping criterion" openspec/specs/governance/spec.md` 为 0；义务 4 两个 frame 各自带实测值 `9.71445146547012e-17` / `3.469446951953614e-17` 与 true frame 值；`coincide exactly` 仅剩两处引述（`:30` 撤销记录、`:225` C6 的 repository instance）而无活跃断言；`< 1e-9` 界与义务 1/2/5/6/7 其余文本未变
- [x] 2.2 在 req-gov-1 的 `**Source:**` 字段登记 9 处 retained archive occurrence — 验证：实测 `openspec/specs/**` 中该从句计数为 0；9 条登记路径逐条 `Path.exists()` 为真且均确实携带该从句（9/9）
- [x] 2.3 按 delta 全文替换 req-gov-5，新增缺陷类 C6 与其 Scenario — 验证：`C6 — a single measured value presented under two reference frames` 与 Scenario `Two reference frames are not credited with one shared value` 均存在；`C4 and C5 are deliberately skipped` 的跳号理由在位；`Three defect classes` 已改写为 `Four defect classes are named`；`req-gov-6` 的 C4/C5 定义与锚点未动；req-gov-5 的 `**Source:**` 含 `` `CLAUDE.md` `` 字面反链；`lint_no_source_field_drift.py` PASS
- [x] 2.4 按 `specs/decompmoe-skeleton/spec.md` delta 全文替换 req-6 — 验证：`SHALL return \`1.173547 rad\`` 命中 1、`1.173548 rad` 命中 0；该从句计数为 0；N_e=16/64 双点归因论证在位；`the two frames coincide` 命中 0；锚点 `<a id="req-6"></a>` 仍在，splice 重跑为 `UNCHANGED`（幂等）
- [x] 2.5 确认归档副本零改动 — 验证：`git status --porcelain openspec/changes/archive/` 输出为空行（并发 session 的 5 个修改已由其自行提交；本 change 全程未写入 `archive/**`）

## 3. Monte-Carlo 出处闭合

- [x] 3.1 修改 `_VORONOI_MC_5SIGMA_DEG` docstring — 验证：种子集 `0 / 1 / 7 / 42 / 123 / 999 / 20260929 / 31337` 与实测 `1.5331e-05` / spread `3.6779e-05` 已写入并与 `evidence/measure_mc_seeds.py` 输出逐位一致；陈旧的 `1.353e-5` / `4.20e-5` 已从 live 树清零
- [x] 3.2 消除 `5σ` 的散文副本 — 验证（**原始验收条件，未放宽**）：`grep -n "7.31e-5\|4.20e-5\|23.8×" tests/test_sphere.py src/decompmoe/sphere.py` 全仓仅命中 1 行，即 `tests/test_sphere.py:326` 的常量定义行。已按 A+ 处置 5 处副本：`test_sphere.py` 三处（`test_voronoi_measurement_layer` / `test_voronoi_angle_not_degenerate_mean_area_form` / `test_voronoi_angle_one_sided_gap`）改为按名引用 `_VORONOI_MC_5SIGMA_DEG`；`sphere.py` 两处改为保留推导链的 `5 × 1.461e-5°` 并指明该常量由 `src/` **按名引用而非绑定**（`src/` 不得 import `tests/`，此约束只约束代码、不约束 docstring 措辞，且 `voronoi_angle` docstring 早有此先例）；`sphere.py` 的 “keeps no second copy” 因此由假转真，保留原句并补出约束来源。`test_sphere.py` 顶层实体逐个比对：新增 `_VORONOI_MC_WITNESS_TOL_DEG`（3.3 所定）、仅 2 个见证测试变更、无删除、37 中 35 个未动。

  > **遗留观察（不在本 change 范围）**：真相源置于 `tests/`、由 `src/` docstring 按名回指，方向上是反的——常量通常应在 `src/` 定义、由 `tests/` 导入。目前设计已确立且有文档先例（`voronoi_angle` docstring 的 “measured in `tests/test_sphere.py` (`_VORONOI_MC_5SIGMA_DEG`)”），本 change 不翻转；但若未来 `_VORONOI_MC_5SIGMA_DEG` 被**生产代码**真正需要（而非仅 docstring 引用），应将其迁移至 `sphere.py`，且**必须是模块私有、不得进 `__all__`**（**修正本 change 初稿的建议**：初稿写作「迁至 `sphere.py.__all__`」，那是错的）。实测 `sphere.__all__` 现有 5 个名字、去重并集为 `76`；再加 1 个进 `__all__` 即为 `77`，直接违反 `decompmoe-skeleton` 对并集大小 `76` 的钉死及其裸 `==` 断言；作为模块私有名则并集仍为 `76`，而 `tests/` 仍可合法 `from decompmoe.sphere import _VORONOI_MC_5SIGMA_DEG`，方向随之翻转且公共面不动。 附：`mpmath` 经 `torch 2.12.1 → sympy 1.14.0 → mpmath` 的传递链随 `uv.lock` 稳定安装，但**未在 `pyproject.toml` 声明**；本 change 的 5 个证据脚本依赖它。另一 session 若需 mpmath 无须 `uv add --dev mpmath`（那会动 `pyproject.toml` + `uv.lock` 两个双方都未认领的共享文件），直接 `import mpmath` 即可。
- [x] 3.3 将四处容差改为由 `_VORONOI_MC_5SIGMA_DEG` 按文档倍数导出 — 验证：新增 `_VORONOI_MC_WITNESS_TOL_DEG = 13.7 * _VORONOI_MC_5SIGMA_DEG`，四处断言（现 `:538` `:544` `:591` `:595`）全部引用该常量；`uv run pytest tests/test_sphere.py` → **31 passed**，与改前基线逐条一致；`13.7 × 7.31e-5 = 1.00147e-03` 仍比实测最大 gap `1.024098e-04` 大一个量级
- [x] 3.4 修改 `sphere.py` 两处 docstring — 验证：`VORONOI_AREA_SEED` 补上与 req-gov-1 义务 7 的双向指认及复算入口；`voronoi_angle` 的陈旧 `1.353e-5° (8 seeds)` 已换为 `1.5331e-05°` / spread `3.6779e-05°` 并命名种子集；single source of truth 表述已改为常量当前**确实 load-bearing** 的状态（此前它是死常量，全仓无代码引用）；`6.5e-5°` 已更正为三个实测 gap。**行为零变更**由 AST 证明：空白化 docstring 与模块级裸字符串后，新旧 `sphere.py` 的可执行 AST 相等为 `True`；`uv run pytest tests/test_sphere.py::test_voronoi_angle_equal_area_witness_equal_area_configurations` 通过
- [x] 3.5 修正 `test_sphere.py:468` 的陈旧乘数 `1.2x` — 验证：实测 `0.2° / 5σ = 0.2 / 7.31e-5 = 2736`，而原文写作 `1.2x the estimator's 5σ x 2700`（= 1.0133），偏 stale 约 19%；同段的 `0.2/0.0399 = 5.01`（5x 真间隙）与 `0.0399/1.461e-5 = 2731` 经测均正确。已改写为 `0.2° is 5x the true gap and ~2736x the estimator's 5σ (_VORONOI_MC_5SIGMA_DEG)`，三条数全部与实测自洽。属同一缺陷类（docstring 陈旧数值）且在本 change 写集内，故并入本提交并补任务号，以免成为又一次「改了但任务书里查无此事」。纯 docstring 文本，零行为变更。

## 4. C6 lint

- [x] 4.1 判别性验证 — 验证：以 `git show HEAD:openspec/specs/<cap>/spec.md` 抽出 pre-change 快照（已确认其含 `coincide exactly` 与被撤回从句），把 lint 复制入快照的 `scripts/` 运行 → **exit 1**，检出 `governance/spec.md:20` 与 `:21` 共享 `1.4635872379108090131680874e-17`
- [x] 4.2 实现 `scripts/lint_no_frame_value_collision.py` — 验证：规则三段（frame 标签由语料结构导出而非手写表 / `yields` 边界区分「求值点」与「所产出的量」/ ≥15 位有效数字阈值排除 stated bound）均在模块 docstring 中记录其必要性；live 树 exit 0，pre-change 快照 exit 1；作用域仅 `openspec/specs/*/spec.md`，archive 由 req-gov-5 场景排除
- [x] 4.3 留存红灯证据至 `evidence/lint_red_before.txt` — **与任务书原文有偏差，已核实为任务书预期有误**：该文件含 `governance` 一个 capability 的 C6 站点与共享字面量 `1.4635872379108090131680874e-17`，**不含** `decompmoe-skeleton`。原因是 `decompmoe-skeleton` req-6 的缺陷是**归因**错误（prose 声称某值由某机制决定），该 capability 内不存在 frame 标签（普查已确认其 `**…reference…**` 粗体命中数为 0），故不属于 C6 这一谓词；design D6 已声明本 lint 只覆盖 frame-collision 形态，不判定归因真伪。文件同时含 pre-change exit 1 与 post-change exit 0 两段输出
- [x] 4.4 确认 lint 自动入门禁且未改动任何清单 — 验证：`run_gates.py` 报告 `9 lint(s) discovered` 且列表含 `lint_no_frame_value_collision.py`（`req-gov-7` 的 glob 自动发现）；`git diff --stat scripts/run_gates.py CLAUDE.md` 输出为空

## 5. 集成门禁

- [x] 5.1 在工作树稳定时跑完整门禁 — 验证：并发 session 提交至 `b9ee9c4` 后工作树仅含本 change 的 4 个已跟踪改动 + 2 个未跟踪项，`uv run python scripts/run_gates.py --change 2026-10-19-repair-voronoi-frame-attribution-and-mc-seed-provenance` → **EXIT=0 / GATE OK: all gates passed on a stable worktree**（9 lint 全 PASS，含新 lint；`validate --specs` PASS；`validate --change --strict` PASS；anchor coverage 74/3 PASS）
- [x] 5.2 跑全量测试确认无回归 — 验证：`uv run pytest` → **584 passed, 1 skipped**，与本 session 开工时的基线（同样 584/1）逐条一致；`tests/test_sphere.py` 单文件基线 31 passed → 改后 31 passed
- [x] 5.3 确认 anchor ledger 无丢失 — 验证：`anchor-ledger --write` 产出 `evidence/anchor-ledger.json`（74 anchor / 3 capability / 0 declared-new）；逐 capability 测量 pre(`HEAD b9ee9c4`) vs post 增量均为 **+0**（decompmoe-skeleton 23→23、governance 15→15、wayfinder 38→38）；`git diff --stat openspec/specs/wayfinder/spec.md` 为空。**与任务书原文有偏差，已核实为任务书预期有误**：原文写「四个 capability」，实为 **3 个**；且 live 树 `<a id>` 原始计数为 76，其中 2 个是 `req-gov-6` clause 2 铸造的 block 子锚点（`req-20-mci` / `req-20-source`），账本按 Requirement 锚点计数故为 74 —— 该差额在 pre 与 post 树中相同，非本 change 造成
- [x] 5.4 复核未引入行号指针或无标题绑定的 `Req N` 引用 — 验证：`lint_no_line_pointers.py` 与 `lint_req_gov_6_citation.py` 在 5.1 的同一次门禁运行中均报 PASS（9 lint 全绿）

## Workflow follow-up

- 评审通过后归档本 change；`/opsx:archive` 前置门禁即 5.1 的命令。
- 归档时按 `req-gov-10` 走「写账本 → 归档 → 比对 → 手术式补回 → 复测」，**禁止重跑 archive** 修复被吞的 anchor。
- `openspec/changes/` 下的两个空壳目录（`fix-review-findings-voronoi-precision-and-lineage`、`2026-09-26-followup-spec-wording-bugs-after-precision-disclosure`）不在本 change 范围内，另立清理流程。
