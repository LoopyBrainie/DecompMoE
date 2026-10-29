# Tasks

测量点：`HEAD 4f3fd3d`，分支 `dev`。来源：`.audit/session-review-2026-10-26/01-spec-math-audit.md` §2 的 F-01 … F-08。判据与形态见 `design.md` D1–D9。

## 1. 复算与取证

- [x] 1.1 独立复算 8 条 finding（计数基线：`grep -c '^### F-' .audit/session-review-2026-10-26/01-spec-math-audit.md` = 8）的全部数值（禁转抄报告数字；`mpmath dps=80` + `torch` + `Decimal` 精确转换）；验证：产物落在 `.audit/session-review-2026-10-26/02-verification-and-corrections.md`，且每条 finding 都有「报告声称 / 复算值 / 判定」三行 —— 已完成：独立复算产物 `evidence/verification-and-corrections.md`（899 行，8 节 + 总表 + 复算清单）；结论 **agree=5 / refine=1 / disagree=2**
- [x] 1.2 裁定 F-01 / F-05 / F-08 的漂移方向（哪一侧后漂移）；验证：每侧都有**双向取证**（一方的文本逐字记录另一方的历史形态），依据写在 `evidence/verification.md` —— 已完成：`design.md` D3 给出三侧的**双向取证**（F-01：skeleton req-7 明写「先前无条件断言」；F-05：wayfinder req-26 点名否决 `abs=1e-4`；F-08：wayfinder req-11 与 skeleton req-6 记录同一非零偏差）
- [x] 1.3 本机复算**将被写入 spec 的每个数字**（写入前必须能在本机复现）；验证：`evidence/tools/build_deltas.py` 记录的复算命令在 HEAD 上重跑得到同一批字面量 —— 已完成：写入 spec 的每个数字均已复算——7 条守护测试按 governing equation 重算（F-01/03/04/05/06/07），F-02/F-08 另在本地用 `mpmath dps=60` + `Decimal` 复算（F-08 首次探针踩了 `repr` 陷阱，用 `Decimal` 后与复算值一致）

## 2. Spec 更正（MODIFIED delta）

- [x] 2.1 写 `evidence/tools/build_deltas.py`：从 live spec 读出目标 Requirement 原文，施加「锚点恰好命中一次」的替换，生成三份 delta；验证：脚本对每个替换断言命中数恰为 1，命中 0 或 ≥2 即非零退出 —— 已完成：`evidence/tools/build_deltas.py`；每处替换断言锚点命中数恰为 1，命中 0 或 ≥2 即非零退出
- [x] 2.2 `wayfinder` req-5（F-01）：单位范数断言收窄为**均值前置条件**版本 + 逐字反例；验证：delta 正文含 `‖z̄_t^l‖₂ ≥ ε` 与 `‖C_t^l‖₂ = 0.0` 两处 —— 已完成
- [x] 2.3 `decompmoe-skeleton` req-6（F-02）：残差改分读法陈述（总残差 / 纯求积各一组极值）；验证：delta 正文含 `3.79758e-11` 与 `6.8177e-16`，且**不再**含 `flat at` 或 `3.2294e-16` —— 已完成：**按独立复算结论改写**——复算判定报告的核心断言 DISAGREE（spec 的三个字面量在它自己命名的参考系下成立），故字面量一律不改，只补「稠密扫描的网格构造必须点名」（网格敏感在 `1e-16` 量级）
- [x] 2.4 `wayfinder` req-24（F-03 + F-04）：`γ*` 改写为带推导式形式，裕度改 `−2.507862e-07`，`1.41e-5` 命名 β 空间并补 γ 空间值；验证：delta 正文含 `0.498420062695924765`、`−2.507862e-07`、`1.7702503e-06`，且**不再**含 `0.49841943` 与 `−2.0e-6` —— 已完成
- [x] 2.5 `decompmoe-skeleton` req-20（F-05 + F-07）：γ-复位容差收紧为 `abs=5e-6`（正文 + Scenario 两处），签名声明改为 3 必需位置参数 + 可选 `total_steps`；验证：delta 正文**不再**含 `abs=1e-4`（该 Requirement 内），含 `5e-6` 与 `total_steps` —— 已完成
- [x] 2.6 `governance` req-gov-1（F-06 + F-08）：义务 7 声明重算入口（`sphere.VORONOI_AREA_SEED` 逐种子设置；`torch.manual_seed` 无效），括注改为如实描述实现输出与精确根的偏差；验证：delta 正文含 `VORONOI_AREA_SEED`，且**不再**含 `onto their canonical values` —— 已完成
- [x] 2.7 `openspec validate 2026-10-29-fix-session-review-spec-math-f01-f08 --type change --strict` 退出码 0；验证：无错误项 —— 已完成：`Change '2026-10-29-fix-session-review-spec-math-f01-f08' is valid`

## 3. 实现与测试

- [x] 3.1 更正 `src/decompmoe/schedule.py` 注释里复刻的 `γ*` 错误标注（**仅注释**，无行为变化）；验证：`grep -n "0.49841943" src/decompmoe/schedule.py` 零命中 —— 已完成：`grep -n "0.49841943" src/` 零命中
- [x] 3.2 收紧 `tests/test_schedule.py` 的 γ-复位断言容差 `abs=1e-4 → abs=5e-6`；验证：该断言仍通过（真值距字面量 `1.4788e-06`） —— 已完成：真值距字面量 `1.4788e-06` < `5e-6`，收紧后仍通过
- [x] 3.3 写 `tests/test_spec_math_corrections.py`，按 `design.md` D9 的 7 条守护逐条落地（闭式用 `pytest.approx`，整数闭式用 bare `==`）；验证：`uv run pytest tests/test_spec_math_corrections.py -q` 全绿 —— 已完成：7 passed
- [x] 3.4 变异体检：对该文件的守护逻辑施加 ≥ 4 个变异体（把 `−2.507862e-07` 写成 `−2.0e-6`、去掉 β/γ 空间区分、放宽 `5e-6`、去掉 seed 入口断言），每个必须被杀死；验证：变异在 `/tmp` 副本内进行，仓库零改动，survived = 0 —— 已完成：4 个变异体全部被杀，**survived = 0**（首轮因副本在 `/tmp` 导致 pytest rootdir 失效、只报收集错误，已改为仓内临时副本重跑，结论才成立）

## 4. 门禁与归档

- [x] 4.1 `uv run pytest tests/` 全绿；验证：无失败、无 error —— 已完成：763 passed, 1 skipped
- [x] 4.2 `uv run python scripts/run_gates.py` 退出码 0（退出码 2 = 不可判定，不得读作通过）；验证：输出 `GATE OK` —— 已完成：`GATE OK: all gates passed on a stable worktree`
- [x] 4.3 显式路径提交（`git add <path>`，不用 `git add -A`）；验证：`git show --stat` 的清单只含本 change 目录、`scripts/decompmoe/schedule.py`、两个测试文件与三份 live spec —— 已完成：提交 `c600bc2`
- [x] 4.4 归档：`uv run python scripts/run_gates.py anchor-ledger --write <file> --change <name>` → 归档 → `--verify` 比对（**必须** 75 个 anchor 全在位：本 change 不新增 Requirement，anchor 集合应与归档前逐键相等；基线：门禁 `anchor coverage` 输出的 75）→ 复跑全仓门禁 —— 已完成：归档落地 5 处 Requirement 更正；归档吞掉 5 个 anchor（req-6 / req-27 / req-7 / req-21 / req-gov-2，源于 delta 抽取时裁掉了替换区间首尾的 anchor 行），已按 `req-gov-10` 从 HEAD 字节**手术式补回**（未重跑 archive）；账本复验 `OK (75 anchor(s) intact)`，归档后门禁 `GATE OK`

## Workflow follow-up

- 本 change 只改**既有** Requirement 的既有句子：不新增 Requirement、不动任何 anchor，故归档后 anchor 集合必须与归档前**逐键相等**（`anchor-ledger --verify` 应报 OK 且无 `NEVER-ADDED`）。若报 `NEVER-ADDED`，说明 delta 误带了新 Requirement，**禁止**用重跑 archive 修复——应改 delta。
- 审计报告 §1.5 声明的范围外事项（`src/decompmoe/**` 实现质量评估、其它历史漂移族）不在本 change 内。
