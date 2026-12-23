# Design — 2026-12-23-fix-spec-metadata-and-cross-spec-consistency

## Context

bucket `session-review-2026-10-30` A-2（拟入 change `fix-spec-metadata-and-cross-spec-consistency`）在 `3967458` 经 Step 2 @Opsx-explorer 逐条复验；实测命令与输出在 `.pi/loop/runs/2026-12-23-session-review-2026-10-30-A-2.md`。

## Decisions

### D1 · 范围：4 条只在台账改判，2 条进 change

- 已消解（不再改）：**A10** ← `3967458`（change `2026-12-23-fix-spec-numeric-frames-and-closed-forms` 把 governance 三条 bias 统一 binary64 帧，`1.64593646749e-14` 对 `wayfinder` 的 `1.64594e-14`）；**AC-88** ← `89e31b2`（change `2026-12-20-fix-a4-wayfinder-raw-line-pointer-residual` 把两处 `per L130` 改 `#req-7`）；**FIX-020** 的豁免半 ← `077a658`（req-gov-18），`req-gov-9` 缺号有 archived `2026-10-03-fix-a5-review-findings-round-2` 的 `## REMOVED Requirements` + `Migration: Superseded by req-gov-10`，不是待修缺口。
- **FIX-042** 是状态登记（20 条 `SOURCE_EXEMPTIONS`）：同 `gradual-review-2026-10-07 / OPX-2` 的处置——`2026-10-03-fix-a5-review-findings-round-2` Decision D4「登记豁免，不造 lineage」+ `governance` req-gov-11；`lint_no_source_field_drift` exit 0「20 grandfathered absence(s)」。→ §7 `STILL_REAL` / `NO_ACTION`。
- 进本 change：**B4-11**（skeleton req-22/req-23 的「verbatim」强断言）与 **AC-95**（map.md Scenario 计数）。两条共享「元数据 / 跨文件一致性」主题。

### D2 · B4-11 取「降级 verbatim 断言」而非「逐字对齐」

- **闭式逐行核对（等价）**：八行数学式在 skeleton req-22 与 `wayfinder` req-20 数学等价——`L_sep` 两式同为 `(‖CᵀC‖_F² − N_e) / (N_e · (N_e − 1))`；`R_H` / `S_load` / `UR` / `SP` / `D_chord` / `MCI` / `CG` 的公式逐符号相同。
- **逐字不等价**：`L_sep` 的 `equivalent (2/(N_e(N_e−1))) · Σ_{i<j} (c_i^T c_j)²` 只有 wayfinder 有；`UR` 的 union 从句只有 wayfinder 有；`D_chord` 的 Notes 措辞不同（A-1 已在 skeleton 补 per-pair 说明，但 wayfinder 更长）；`R_H` 的 Windowing deferred、`S_load` 的 single-step、`SP` 的 MUST NOT be reported as 0、`CG` 的 MUST NOT enter quality acceptance 都只挂在 wayfinder 列；两条 MCI Scenario 的括注也只有 wayfinder 有。
- 所以「verbatim」是可被机械证伪的假断言。修法二选一：把 wayfinder 的整张表逐字拷进 skeleton（永久复制大段散文、再次漂移），或把断言降级为「数学等价；canonical source 在 `wayfinder` Req 20 (`#req-20`)；不是 verbatim 副本」。取后者。
- 先例：skeleton req-10「it is not a verbatim copy」、req-11「is NOT a verbatim mirror of this paragraph」。
- **不改闭式 MUST 本身**：保留 `MUST be mathematically equivalent to ...`，只改掉「verbatim」的说法——这不是放松行为，而是把一条假文本断言改成真的。

### D3 · 同族两处 `(Matches master … verbatim.)` 一并修

- `decompmoe-skeleton` req-3 末尾 `(Matches master wayfinder Req 19 verbatim.)` 与 req-11 末尾 `(Matches master wayfinder Req 12 verbatim.)`：对照 `wayfinder` req-19 / req-12 原文均非逐字（结构与措辞皆不同），是同一「verbatim」缺陷族，grep 时发现，一并改为「mathematically equivalent to ..., not a verbatim copy」。
- 其余 `verbatim` 出现处（skeleton req-20、req-6、req-9 内）本来就是否定句（"no longer claims a verbatim match" / "is NOT a verbatim mirror" / "not a verbatim copy"），不动。

### D4 · req-23 的 historical 声明只改镜像描述

`decompmoe-skeleton` req-23 是 cycle-12 finding 1 的「本 change 不改 skeleton」的历史声明。这次**不**改其 SHALL NOT 主句与所引 change 的范围，只改其中对「verbatim mirror / verbatim contains / verbatim」的描述性断言（:704、:708、:710、:712、:716、:721）。理由：那些断言正是 B4-11 的同一假断言，留着会让证伪面继续留在 spec 里。改后该 Requirement 仍自洽：`restates` / `mathematically equivalent` / `not verbatim` 措辞 + 同一批 MCI 论据。

### D5 · AC-95：de-live map.md 的「当前实况」计数

- `wayfinder/map.md:67` 的 ticket / anchor / Requirement 三项此刻恰好正确，但 Scenario 计数已是 103 → 116 → 117 的第三次复发（审计 pin 103，`d6e7213` 实测 116，HEAD 实测 117）。
- 取「de-live」：把 `当前实况 23 ticket / 36 锚点 / 36 Requirements / 103 Scenarios，anchor 覆盖 100% 合规` 改成「…其后 anchor / Requirement / Scenario 计数继续演进，本注记不再声称『当前实况』计数——以 `openspec/specs/wayfinder/spec.md` 实数为准」。
- 不新增计数守卫：`wayfinder/map.md` 是 advisory 层（`CLAUDE.md` §8），`req-gov-17` 的 ticket 漂移守卫本身是 survey-only；给 advisory 文件加硬计数守卫与「advisory 非约束」有张力（UD-04 未决）。de-live 之后不存在「落后实况的实时计数」。

### D6 · 测试

新 `tests/test_skeleton_verbatim_claims.py`：

- req-22 块不含 `MUST match the master \`wayfinder\` Req 20 verbatim` / `Matches master \`wayfinder\` Req 20 verbatim`，且含 `MUST be mathematically equivalent to the \`wayfinder\` Req 20` 与 `NOT a verbatim copy`；
- req-23 块不含 `verbatim mirrors` / `verbatim contains`；
- req-3 / req-11 块不含 `Matches master`（改为数学等价措辞）；
- `wayfinder/map.md` 不再含 `当前实况 23 ticket` 与 `103 Scenarios`。

### D7 · Review 发现的 advisory 层残留（REV-A2-04 / REV-A2-05）

- `wayfinder/map.md:64` 的 A8-2 gist 把 `L_sep` 写成 `(1/(N_e(N_e−1)))·Σ(c_i^T c_j)²`（缺 `Σ_{i<j}` 域；取 `i<j` 时系数少一半，正是 spec req-11/req-22 明文宣布 INCORRECT 的形式），并把 `D_chord` 叫成 `D_c`。按 spec canonical 改为 `2/(N_e(N_e−1))·Σ_{i<j}(c_i^T c_j)²` 与 `D_chord`。
- `wayfinder/tickets/A8-2.md:56`（`MCI` 行用未归一化 `λ_j`）与 `:61`（`SP` 范围 `[0, 1]`，spec 为 `SP ∈ [-1, 1]`）按 `req-gov-2` 规范形态追加 `(historical, …; superseded by spec req-20 … (#req-20) via 2026-12-23-fix-spec-metadata-and-cross-spec-consistency design.md Decision 7)` 标注，不改历史原文。

## Risks / Out of scope

- 纯措辞 / 元数据，不改任何闭式、阈值或实现行为。
- A10 / AC-88 / FIX-020 / FIX-042 只做台账 §7 改判。