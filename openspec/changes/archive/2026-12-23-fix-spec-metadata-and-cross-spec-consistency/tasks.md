# Tasks

## 1. 定位与基线

- [x] 1.1 Step 2 @Opsx-explorer 在 `3967458` 逐条复验 6 条（run `.pi/loop/runs/2026-12-23-session-review-2026-10-30-A-2.md`）
- [x] 1.2 复核 A10 已由 `3967458` 消解、AC-88 已由 `89e31b2` 消解、FIX-020 豁免半已由 `077a658` 消解且 `req-gov-9` 为有意 REMOVE（archived `2026-10-03-fix-a5-review-findings-round-2` `## REMOVED Requirements`）
- [x] 1.3 复核 FIX-042 为状态登记（D4 + `req-gov-11`；`lint_no_source_field_drift` exit 0「20 grandfathered absence(s)」）
- [x] 1.4 复核 B4-11：`decompmoe-skeleton` req-22「verbatim」断言 vs `wayfinder` req-20 逐项差异（闭式等价，限定从句/Notes 不等价）；连带发现 req-3 / req-11 同族假断言
- [x] 1.5 复核 AC-95：`wayfinder/map.md:67` 的 103 Scenarios vs 实测 117（第三次复发）

## 2. 实现

- [x] 2.1 D2 `decompmoe-skeleton` req-22：`verbatim` → `MUST be mathematically equivalent to ...`（两处）
- [x] 2.2 D4 `decompmoe-skeleton` req-23：`verbatim mirrors` / `verbatim contains` / `verbatim` → `restates` / `mathematically equivalent` / `not verbatim`（6 处）
- [x] 2.3 D3 `decompmoe-skeleton` req-3 / req-11：`(Matches master … verbatim.)` → 数学等价措辞（2 处）
- [x] 2.4 D5 `wayfinder/map.md:67`：de-live 的「当前实况」计数句
- [x] 2.5 D6 新 `tests/test_skeleton_verbatim_claims.py`
- [x] 2.6 delta：`openspec/changes/2026-12-23-fix-spec-metadata-and-cross-spec-consistency/specs/decompmoe-skeleton/spec.md`（MODIFIED req-3 / req-11 / req-22 / req-23）

## 3. 验证

- [x] 3.1 `uv run pytest tests/test_skeleton_verbatim_claims.py -q` 全过（4 passed）
- [x] 3.2 `uv run pytest -q` 全量通过（846 passed, 1 skipped）
- [x] 3.3 `openspec validate 2026-12-23-fix-spec-metadata-and-cross-spec-consistency --type change --strict` valid

## 4. 门禁与归档

- [x] 4.1 `uv run python scripts/run_gates.py --change 2026-12-23-fix-spec-metadata-and-cross-spec-consistency` → exit 0（846 passed, 1 skipped）
- [ ] 4.2 archive（anchor-ledger 协议）→ commit → merge → `loopctl close`

## 5. Step 6 · reviewer findings（Python-reviewer）

Step 5 复核（Python-reviewer，2 MAJOR / 3 MINOR / 2 LOW）全部修复：

- [x] REV-A2-01 MAJOR · delta 的 4 个 MODIFIED 块缺后继 anchor（`openspec archive` 会吞 `req-4` / `req-12` / `req-23`）→ delta 由 live spec 的「heading → 下一 heading」整段重切（含末尾 anchor 行），删除尾随 `---`；在 /tmp 副本上模拟 `openspec archive` 验证 anchor 数不变
- [x] REV-A2-02 MAJOR · 新测试原只有文字断言 → 补 4 个数值原理守卫：`L_sep` 两式相等 + 半因子核对、`flops_per_token` 33_554_432 / 134_217_728、`D_chord` per-pair mean 0.981649…、MCI 端点 1.0 / 1/d_c
- [x] REV-A2-03 MINOR · 新测试只读 live、未纳入 delta↔live 守卫 → 新测试内加 `test_change_delta_matches_live_spec_for_the_edited_requirements`（按本 change 名直接定位 delta，open 或 archived 路径）断言 4 个 heading 的 delta 块 == live 块；未改 `test_spec_citation_integrity.py` 的 `tracked`（其 `_delta_for` 按 change 名排序，A-1 的 `2026-12-23-fix-spec-numeric-...` 同日名字靠后会把本 change 的 delta 遮住）
- [x] REV-A2-04 MINOR · `wayfinder/map.md:64` 的 `L_sep` gist 缺 `Σ_{i<j}` 域（系数少一半）+ `D_c` 旧名 → 改 canonical 式与 `D_chord`
- [x] REV-A2-05 LOW · `wayfinder/tickets/A8-2.md:56` MCI 记号 + `:61` SP 范围 `[0, 1]` → 按 `req-gov-2` 追加 `(historical, …)` 标注（`design.md` D7）
- [x] REV-A2-06 MINOR · req-11「Mathematically equivalent to wayfinder Req 12」在 Requirement 级不成立（缺总损失组合式）→ 措辞收窄为「`L_lb` / `L_sep` / `λ(t)` 闭式与 wayfinder Req 12 对应式数学等价；本 Requirement 不重述组合式」
- [x] REV-A2-07 LOW · `L_total` 签名漂移（`cfg=None`、`total_steps: int = 100_000`、`LossParts` 六字段含 `_raw`）→ req-11 签名/字段/说明对齐实现
