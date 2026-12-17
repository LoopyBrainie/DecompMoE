## Context

`wayfinder/tickets/A3-1.md:42` / `:52` 的两步归一公式仍是 `z / (‖z‖ + ε)`。
`openspec/specs/wayfinder/spec.md:81`（req-5，anchor `<a id="req-5"></a>`，标题 "Spherical Normalized C Extraction"）
已写 `max(‖z‖₂, ε)`，由归档 change `2026-09-15-fix-wayfinder-spec-legacy-drift-2026-09-15` Decision 1 改定；
skeleton `decompmoe-skeleton/spec.md:499`（`spherical_l2_normalize`）与 `src/decompmoe/sphere.py:65`
（`torch.clamp(norm, min=eps)`）同为饱和守卫。motivation 见 `proposal.md - Why`。

现状：A3-1 ticket 全文 `grep -c historical` = 0；`wayfinder/tickets/A3-1.md` 全局 0 处 `(historical,` 标注。
`scripts/lint_ticket_annotation_form.py` 当前：23 tickets / 26 annotations / 0 violations。

## Goals / Non-Goals

**Goals:**
- 在 A3-1 ticket 两处旧公式处各加 1 行 `(historical, ...)` 标注，canonical form 符合 `req-gov-2`
- 标注引 `req-5` 的 `(#req-5)` anchor 与其 Requirement 标题，`via change <slug> Decision 1` 引既有归档 change
- `git diff --stat wayfinder/tickets/` 仅 A3-1.md 一处改动

**Non-Goals:**
- 不改 wayfinder/skeleton spec（已正确）
- 不改 `src/decompmoe/sphere.py`；`tests/` 仅按 Q-GATE 裁决（a）修一处帧缺陷（`tests/test_metrics.py`，见 Decision 4）
- 不改 ticket A3-1 的其他段；A-2 桶其余 5 条按用户 2026-12-17 10:13 裁决处理（Q-S07 → `NO_ACTION`；Q-S04 / Q-S03 / Q-S06 / Q-S11 → 另走 ticket change），本 change 不碰（基线：`python3 .pi/loop/bin/loopctl.py show --audit spec-math-audit --bucket A-2` 的可认领列表 6 条）
- 不改 `CLAUDE.md`、不新增 governance Requirement

## Decisions

### Decision 1: ticket-only annotation，spec 与 src 均不动

**Choice**: 只改 `wayfinder/tickets/A3-1.md`。

**Rationale**: 真相源层级（`CLAUDE.md` §2）下 spec 为第一真相源，`req-5` 已正确；
`sphere.py:65` 与 skeleton `:499` 一致。唯一 stale 端是 ticket 端两条公式。
`CLAUDE.md` §8 的修复协议明文列出 ticket 端 `(historical, …)` 标注，而 `req-gov-2` 给了标注的 canonical form。

**Alternatives considered**:
- (a) 改 wayfinder spec 回 `‖z‖+ε` —— 拒绝：spec 是真相源，且与 src/skeleton 冲突
- (b) 改 ticket 公式本体为 `max(...)` —— 拒绝：ticket 是历史决策记录（`CLAUDE.md` §8 advisory），
  改本体抹掉决策链；`req-gov-2` 要求 historical annotation 而非重写
- (c) 什么都不做 —— 拒绝：A-S08 为 `未闭合` 条目，审计台账与 `CLAUDE.md` §8 的监控义务均要求闭合

### Decision 2: annotation 放在两处公式代码块**之后**的独立 italic 行（而非塞进代码块内）

**Choice**: 在 Step 2 与 Step 4 的 ` ``` ` 代码块之后各加一行以 `*(historical, ...)*` 包裹的独立段落。

**Rationale**: 代码块内部渲染为字面文本，标注语义是「注释该块所述公式」，放在块后即贴住且不影响公式原样；
不改代码块里的公式行（`git diff` 上只出现新增行，无删除行）。

**Alternatives considered**:
- (a) 把标注追加进代码块内公式行（先例 `wayfinder/tickets/A3-2.md:45` 是这么做的）——拒绝：本题公式行在
  fenced block 内追加会拉长公式字符长度且渲染为代码；放在块后更清晰
- (b) 只在 Step 2 处标注、Step 4 不标 —— 拒绝：`git show HEAD:wayfinder/tickets/A3-1.md | grep -c '+ ε)'` = 2，两处都带旧 `+ ε` 守卫，留任一处未标注即仍可被误读

### Decision 3: 标注引用 spec 公式与 archive Decision，**不抄审计原文算例**

**Choice**: annotation 文字仅：`(historical, guard ‖z‖ + ε; superseded by spec req-5 Spherical Normalized C Extraction (#req-5) via change fix-wayfinder-spec-legacy-drift-2026-09-15 Decision 1)`。

**Rationale**: Step 2 explore 实测审计原文的算例有误（`1e-6/(1e-6+1e-5) = 0.0909…` 非 0.05；2× 差只在 `‖z‖ = ε`），
写入 ticket 会固化错误数字。标注只需给 supersede 指向。

**Alternatives considered**:
- (a) 把审计的「典型 norm gap < 1e-5 / 病态 2x」抄进 annotation —— 拒绝：错数
### Decision 4: `tests/test_metrics.py` 的 `1e-10` 裸阈值 —— 改 float64 帧（Q-GATE 用户答 `a`）

**Choice**: `test_mci_centered_covariance_upper_endpoint_unreachable` 里构造 `T = torch.eye(d_c)` 改为 `torch.eye(d_c, dtype=torch.float64)`；
`1e-10` 提为 `zero_tol` 并用于 `nonzero_count = int((eigvals > zero_tol).sum().item())` 与 `assert eigvals[0].item() == pytest.approx(0.0, abs=zero_tol)`。

**Rationale**: 该测试要证的是精确算术命题（`rank(M_centered) ≤ d_c − 1`、特征值 0 精确出现一次）。
torch 默认 float32 下 `eigvalsh` 的零特征值残差是 `9.313225746154785e-10`（舍入噪声，非 rank），把 `1e-10` 阈值击穿；
float64 下同一残差是 `1.2576745200831851e-17`，`1e-10` 阈值仍然有效（约 10^7 倍余量）。同文件 `test_log_int_cache_matches_runtime_and_amortizes` 的 float64 reference 是既有先例。

**Alternatives considered**:
- (a) 保留 float32 把阈值放宽到 `d_c · eps32` = 1.9e-6 —— 拒绝：阈值被舍入噪声顶到同一量级，判据失去分辨力
- (b) 把断言改成相对阈值 `eigvals[0] < eigvals[-1] * 1e-6` —— 拒绝：数学命题是绝对零特征值，不是相对比例

**Note**: 此为 dev 预存失败（`ded0944 2026-10-14` 改动，与本 change ticket 改动无关）；用户 Q-GATE 答 `a` 授权在本 change 内顺手修。

## Risks / Trade-offs

- [annotation 被 lint V-ANCHOR / V-DECISION 判红] → 写完后跑 `python scripts/lint_ticket_annotation_form.py`
  与 `uv run python scripts/run_gates.py --change 2026-12-17-fix-ticket-a3-1-guard-supersede` 验证 exit 0
- [Change 名在 archive 有同谱系命名] → 使用新日期前缀 `2026-12-17-` + 具体 slug，与 `ls openspec/changes/archive | grep -c ticket-stale` = 3 个旧 `ticket-stale` 归档不同名
- [lint_ticket_drift.py survey 报 10 violations] → 与本 change 未改动的 ticket 有关（Step 2 explore 实测），
  门禁若报红则是 pre-existing；记入 tasks 的验证步骤并查明是否与本改动相关