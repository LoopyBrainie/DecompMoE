## Context

`spec-math-audit` A-4 桶的 A-S12 指出：wayfinder `Req 11`（`openspec/specs/wayfinder/spec.md:256`）列 `H = 8`、`H_kv = 8` 两个超参，而 `MVPConfig`（`decompmoe-skeleton` `req-21`）只有 `H_kv`、无 `H` 字段。审计建议「给 `MVPConfig` 加 `H: int = 8`」。

HEAD 实测（Step 2 explorer，`.pi/loop/runs/2026-12-24-spec-math-audit-A-4.md`）：

- `req-21` Scenario「MVPConfig field set is exactly the geometric constants plus β_initial」把字段集钉死为 **11** 个名字（无 `H`）；`tests/test_config.py:40-69` 用 bare `==` 守这套集合。
- `src/` 无 `cfg.H` 使用点（`grep -rn "cfg\.H\|\.H =" src/ tests/` 0 命中）。
- wayfinder `Req 2`（`openspec/specs/wayfinder/spec.md:24` 附近）写 `H_kv = H = 8`（GQA degenerates to MHA at MVP scale per `Req 11`）；`Req 11` assumption 2（`:272`）写 `H_kv · d_k = 8 · 128 = 1024 = d_model`。

## Decisions

### D1 — 不加 `H` 字段，只澄清文本

加 `H` 字段要同时改写 `req-21` 的 11-field Scenario 与 `tests/test_config.py:40-69` 的精确集合断言，属公共 API 变更；而 `H` 在 MVP 与 `H_kv` 恒等（`H_kv = H = 8`），字段冗余。事实侧判据「字段集是设计钉死的、`H` 由 `H_kv` 承载」→ 不动代码，只把该事实写进 spec 正文，消除「字段集不对称」的读法。

被否决的替代方案 (a)：给 `MVPConfig` 加 `H: int = 8`；会打破 `req-21` Scenario 的「exactly 11 fields」与 `tests/test_config.py:40-69`，并引入一个在 MVP 恒等于 `H_kv` 的冗余字段。

被否决的替代方案 (b)：不改 spec，只在台账记 `NO_ACTION`；下次审计仍会读成缺口（本轮审计就是这么读的），文本澄清才把口径钉住。

### D2 — 只改 `decompmoe-skeleton` `req-21`，不越 capability 改 wayfinder

wayfinder `Req 2` 与 `Req 11` 已经把 `H_kv = H = 8` 与「GQA degenerates to MHA」写清楚；缺的是 `MVPConfig` 所属 capability 的字段集说明。澄清句放在 `req-21`（`MVPConfig` 的 owner），并用 `#req-11` / `#req-2` anchor 引用 wayfinder，不复制其数值。

### D3 — 措辞不引入新的可数/可验数值断言

新增文字只复述已有恒等关系（`H = H_kv = 8`）与既有字段集事实（11 字段），不新增闭式数字，故不需要新测试；`tests/test_config.py::test_mvp_config_field_set_is_exactly_the_geometric_constants_plus_beta_initial` 已是字段集守卫，`openspec-skeleton` 的字段集 Scenario 仍是它的对账对象。
