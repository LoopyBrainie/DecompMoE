# Design

## Context

- 真相源：`openspec/specs/governance/spec.md`（HEAD `89e31b2`）。req-gov-13 的末句逐字为
  `A comparator whose relative term defaults to absent (an absolute-only form) is not constrained by this Requirement.`
  该句由 change `2026-10-13-generalize-numeric-comparison-tolerance-obligation`（commit `df4a1d2`）写入；其 design
  的 D2 只覆盖相对项，未覆盖绝对阈值。
- 上游审计条目：`gradual-review-2026-10-07` OPX-1 / FIX-020（`PARTIALLY_REAL` / `OPENSPEC_CHANGE`）。审计原文的
  枚举一支已由 req-gov-13..16 关闭，推导一支仍开：req-gov-13 明文豁免 absolute-only 形式。
- 实测（explorer，HEAD `89e31b2`）：`openspec/specs/governance/spec.md` 的 anchor 序列缺 `req-gov-9`，而归档 change
  `2026-10-03-fix-a5-review-findings-round-2` 的 `REMOVED Requirements` 块与 `2026-10-04-...` 两条 design 决策已明文
  记录该空档为刻意删除；活 spec、tests、src 对 `req-gov-9` 零引用（仅归档副本有，按 req-gov-5 不回改）。

## Goals / Non-Goals

**Goals:**
- 关闭 req-gov-13 的 absolute-only 豁免，使「绝对阈值须可导出」成为一般义务。
- 让新义务有可判定的例子与数值闭式对账（float32 / float64 eps、比值、显示半单位）。
- 把 FIX-041 按证据改判到台账 §7（`NEVER_EXISTED` / `NO_ACTION`），不建 change。

**Non-Goals:**
- 不改 req-gov-1 的 7 条 obligation（它们是新一般义务的特化实例，change `2026-10-13-...` Decision D1 已裁定不重写 req-gov-1）。
- 不修 FIX-029 站点（`tests/test_metrics.py` 的阈值已在 commit `e5e6a5b` 改写为 float64 + `zero_tol` 形式）。
- 不新增 lint：本条义务的「可导出」判定是语义的（推导写在断言旁），不做成机械门禁，与 req-gov-13 的 lint 只卡
  「相对项是否显式给出」同一边界。

## Decisions

### D1 — 用「新增 req-gov-18 + req-gov-13 末句重定向」关闭豁免，不并入 req-gov-1

- **Choice**：req-gov-1 文本不动；新增独立 Requirement `req-gov-18`，并把 req-gov-13 末句改为指向它。
- **Rationale**：req-gov-13 的标题与主体是「相对项」，把绝对容差义务塞进去违反「一 Requirement 一行为」；而 req-gov-1
  是枚举式特化清单，其 obligation 3 与 obligation 7 和新义务是「实例 ↔ 一般规则」关系（change `2026-10-13-...` D1 已裁定）。
- **Alternative rejected**：只删 req-gov-13 末句而不补新义务 —— 会留下「绝对阈值无任何义务」的更大空白。

### D2 — 三个导出源 (a)(b)(c) 与「不点名站点」

- **Choice**：(a) dtype machine epsilon `eps·|x|`；(b) spec 声明显示精度的半单位 `½·10^{-k}`（4 位显示即 `5e-5`）；
  (c) 派生统计界（req-gov-1 obligation 7 的 `5σ`）。义务以一般措辞表述，不点名任何现存测试站点。
- **Rationale**：三者正好覆盖仓内已存在的「可导出」形态（dtype 分辨率、显示精度半单位、Monte-Carlo 5σ），使新义务
  与 req-gov-1 obligation 2 的 4dp 例外、obligation 7 的统计界、现有 `abs=1e-6` 特例自洽，不产生第二套口径。

### D3 — 「低于 dtype 分辨率 MUST NOT 当精度声明」的数值口径

- **Choice**：worked example 取 `|x| = 1`、float32：`eps = 2^-23 = 1.1920928955078125e-7`，`np.spacing(float32(1.0))`
  与 `eps` 相等；`abs=1e-10` 的比值 `1.1920928955078125e-7 / 1e-10 = 1192.0928955078125`，显示形式 `1192.09×`；
  替代形态为 float64（`eps = 2^-52 = 2.220446049250313e-16`）或精确等式。
- **Rationale**：FIX-029 的原始形态是 float32 量级 1 上的裸 `1e-10` 标量阈值（commit `e5e6a5b` 之前的
  `tests/test_metrics.py` 即 `eigvals[0] = 9.313225746154785e-10` 超过 `1e-10`）。该 worked example 是审计域里
  真实发生过的形态，数值全部可由 `np.finfo` / `np.spacing` 复算。

### D4 — delta 形态与 anchor 边界（openspec 1.17 下的 strict 校验）

- **Choice**：delta 的 `## ADDED Requirements` 块从 `### Requirement:` 起（**不带** `<a id="req-gov-18"></a>` 行）；
  `## MODIFIED Requirements` 的 req-gov-13 块之后追加 `<a id="req-gov-14"></a>` 一行（它紧跟 req-gov-13 的 Requirement 在
  主 spec 里的 anchor，被 `openspec archive` 的 MODIFIED 改写吞掉的一直是它）；主 spec 的 `req-gov-18` 块带 anchor 预先写入
  （否则 `lint_no_line_pointers` C4 无法解析引用，门禁在 archive 前就会报红）。
- **Rationale**：三处约束互相咬合：
  1. strict 校验把 `## ADDED Requirements` 中 Requirement 之前的文本判为「不会随 archive 进入主 spec」的 warning，而
     `--strict` 下 warning 即失败 —— 故 ADDED 块不带 anchor 行；
  2. `lint_no_line_pointers` C4 用主 spec 的 `anchor_inventory` 解析引用，测试文件与 spec 正文都引用 `req-gov-18` ——
     故主 spec 必须先有该 anchor；
  3. `openspec archive` 实测模拟会吞掉被 MODIFIED 的 Requirement 之后的那个 anchor（`req-gov-14`）—— 故它在 delta
     末尾补上（先例：`2026-10-29-fix-session-review-spec-math-f01-f08` 的归档 delta 末尾带 `<a id="req-gov-2"></a>`）。
- 本 loop 的 archive 是手动 `mv` change 目录（不跑 openspec archive CLI），主 spec 不再被改写，故 anchor 账本 before
  与 after 同为 76 anchors（HEAD 基线 75 + 新增 `req-gov-18` 1）；`anchor-ledger --verify` 仍须逐条复测。

### D5 — FIX-041：§7 改判 `NEVER_EXISTED` / `NO_ACTION`，不建 change

- **Choice**：`gradual-review-2026-10-07` 台账 §7 追加行，把 FIX-041 由 `STILL_REAL` / `OPENSPEC_CHANGE` 改判为
  `NEVER_EXISTED` / `NO_ACTION`。
- **Rationale**：审计的「没有任何制品记录这一点」已被反证 —— 归档 change `2026-10-03-fix-a5-review-findings-round-2`
  的 `specs/governance/spec.md` 有 `## REMOVED Requirements` 块（`### Requirement: Spec Anchor Ledger Across Archive`，
  `**Migration**: Superseded by req-gov-10…`），`2026-10-04-archive-evidence-provenance` 与
  `2026-10-04-close-gate-snapshot-and-ledger-class-drift` 两条 design 决策明文写「编号不复用」；活 spec 的
  req-gov-10 与「刻意删除的 anchor 是第三类」Scenario 已把已删 anchor 定为独立类别。残留的归档副本引用属历史记录，
  req-gov-5 禁止回改归档副本。按 inbox ⚡ 指令（证据明确 → 以事实为准），直接落在台账。

## Risks / Trade-offs

- 新义务措辞是否会被读成对全部现存 `pytest.approx(..., abs=...)` 的收紧：D2 的 (b) 与 req-gov-1 obligation 2 的
  4dp 例外、obligation 3 的 `abs=1e-6` 特例对齐，且未新增 lint，不会把既有站点判红。
- anchor 手术式补回步骤若漏掉：`run_gates.py anchor-ledger --verify` 复测会报红（先例 req-gov-10）。
