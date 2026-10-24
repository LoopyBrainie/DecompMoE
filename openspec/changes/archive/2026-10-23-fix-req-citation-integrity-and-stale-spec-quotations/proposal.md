# Proposal

## Why

交叉引用与源码引用可以在 spec 文本层面「看起来合规、实际指错」，而机器门禁看不见这种错误：`decompmoe-skeleton` req-10 用 `wayfinder` 限定词引用 `Req 9 / Req 21`，中间的引用把限定词截断，引用因此静默回落到 skeleton 自己的 req-21 并靠标题片段绑定成功；`Requirement 11` 这类写法对三个引用正则零命中——既匹配不到任何 Requirement，也不被任何检查判到。两者都产出绿灯而语义已错，且该缺陷族已被手工修过多轮（req-gov-6 自述「同一缺陷族被手工修了五次，每次都留下同类兄弟」）。

> 基线 = HEAD `7b0e752`（工作树干净，`uv run python scripts/run_gates.py` → GATE OK）。本 change 的全部计数与测量均以该基线为准。

## What Changes

- **BREAKING（`decompmoe-skeleton` spec 文本）** — req-10 正文末尾的跨能力引用括号句改写：错配的标题换成 wayfinder req-9 / req-21 的真实标题，每个 capability 限定词紧邻它所限定的引用，并删除不成立的 "verbatim" 断言。
- **BREAKING（`decompmoe-skeleton` spec 文本）** — req-20 引用的 `beta.py::MAX_GRAD_PER_GAMMA_PHASE4` 源码字面量与 `src/decompmoe/beta.py` 的实际定义对齐（数值未变，引用形式已陈旧）。
- **BREAKING（`decompmoe-skeleton` spec 文本）** — req-15 的 custom-kernel invariant 从「只扫 `experts.py`」扩到「`src/decompmoe/` 下的 import 行」（line-scoped literal-token grep，避开 docstring 里仅**提及**该 token 的散文），并点名新守卫。
- **BREAKING（`wayfinder` spec 文本）** — req-11 的「四条显式假设」此前只编号到第三条；补上第 4 条的编号，使 skeleton 侧「assumption 4」的指代可解析。
- **BREAKING（`governance` spec 文本）** — req-gov-1 的残差 provenance 表述改准：被引残差是**字面量处的直接求值**（相对复现到 `1e-26` 量级），四舍五入偏移乘 G′ 只能复现到 `1.27e-6` / `1.67e-6` 相对，全精度偏移的线性化只能到 `1.32e-14` / `3.80e-14` 相对——「maps those offsets to exactly」的 "exactly" 被删除；同时把停止准则改写为代码实际使用的 θ-bracket 宽度准则。
- **BREAKING（`governance` spec 文本）** — req-gov-1 中 `Requirement 11` 这种非许可引用形式改写为许可形式（`wayfinder` Req 11 + Requirement 标题），并保留正文标签作为 body label。
- **BREAKING（`governance` spec 文本）** — req-gov-6 的 clause 1 补一条：非许可的 whole-Requirement 写法必须被报告而不是被忽略；clause 5 的检查分派表新增三个检查类。
- **新门禁（`scripts/lint_req_citation_form.py`）** — 三个检查类，全部**强制失败**：C7 引用形式合法性（`Requirement N` 这类非许可形式）、C8 限定词必须抵达它所限定的引用、C9 被引源码字面量必须与 `src/` 实际文本逐字一致。文件名匹配 `run_gates.py` 的 `scripts/lint_*.py` glob，无需改动门禁入口。
- **配套改动** — 共享正则面新增 `RE_REF_PROSE`；`scripts/census_req_citations.py` 增列新检查类的计数，使普查口径与门禁一致；新增两个测试文件，`tests/test_experts.py` 的 kernel 守卫改名并扩域。

## Capabilities

### New Capabilities

（无。本 change 不引入新 capability。）

### Modified Capabilities

- `decompmoe-skeleton`: req-10 的跨能力引用括号句、req-15 的 custom-kernel invariant 作用域、req-20 的 `beta.py` 源码字面量。
- `wayfinder`: req-11 的四条假设编号（第 4 条此前未编号）。
- `governance`: req-gov-1 的引用形式与残差 provenance 表述、req-gov-6 的许可形式与检查分派表。

## Impact

- **无公开 API 变更、无数据格式变更、无迁移。** `src/decompmoe/**` 的可执行行为完全不变——本 change 只改 spec 文本、门禁脚本与测试。
- `scripts/`：新增 `scripts/lint_req_citation_form.py`；`scripts/lint_no_line_pointers.py` 新增一个共享正则导出；`scripts/census_req_citations.py` 新增计数行。既有 C1–C6 的判定语义不变。
- `tests/`：新增 `tests/test_lint_req_citation_form.py`（新 lint 的自测，含 pre-change 夹具的判别性用例）与 `tests/test_spec_citation_integrity.py`（delta-aware 生效文本守卫）；`tests/test_experts.py::test_no_custom_kernel` 改名并扩到包级 import 行扫描。
- `openspec/specs/**`：新增三个 capability 的 delta，**不新增也不删除 Requirement**，anchor 总数不变（基线 = HEAD `7b0e752`）。
- 门禁面：新增一个 lint 由 `scripts/lint_*.py` glob 自动发现（req-gov-7），`scripts/run_gates.py` 不改。
