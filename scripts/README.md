# scripts

## Overview

`scripts/` 是 DecompMoE 仓库的门禁（gate）与审计工具目录。它不参与 `src/decompmoe` 的
运行时调用路径，而是以独立 CLI 脚本的形式执行仓库治理契约（OpenSpec 制品、spec 引用、
ticket 注释、数值声明、指针语法等）的机器检查与独立复测。

目录由四类脚本构成：

1. **唯一门禁入口**：`run_gates.py` 是 `CLAUDE.md` §3 指定的 `/opsx:archive` 前置门禁。
   它按 glob `scripts/lint_*.py` 发现全部 lint（不维护枚举清单），执行每个 lint、
   `openspec validate`、anchor 覆盖检查与 `pytest`，并在运行前后对比工作树快照。
2. **lint 门禁（11 个）**：文件名匹配 `lint_*.py`，会被 `run_gates.py` 自动发现并在子进程中
   以无位置参数方式调用。其中 `lint_pointer_detector.py` 为模块级自检脚本，其余均提供
   `main()`。
3. **共享检测器与判定库**：`pointer_scan.py`（行号指针检测器）、`ticket_drift.py`
   （ticket ↔ Requirement 数值漂移判定）、以及被其它 lint 复用的
   `lint_no_line_pointers.py` / `lint_no_source_field_drift.py` /
   `lint_ticket_annotation_form.py` 中的 tokenizer 与谓词。
4. **非门禁的一次性审计 / 复测工具**：`census_req_citations.py`（文件名不匹配
   `lint_*.py`，因此永不被 `run_gates.py` 发现）、`recompute_docstring_numbers.py`、
   `verify_residual_ratio_protocol.py`、`merge_spec_deltas.py`。

本目录没有契约子目录。仅存在 Python / ruff 生成的缓存目录 `__pycache__/` 与
`.ruff_cache/`，不构成代码目录，不生成合同。

## Interface

### 公共 CLI 入口点

除特别注明外，脚本只依赖标准库，可直接 `python scripts/<name>.py` 运行
（`CLAUDE.md` §3 对 `scripts/` 中 0 环境脚本的例外）；需要 `uv run` 的脚本已单独标注。

| 脚本 | 调用形式 | 退出码契约 | 说明 |
|---|---|---|---|
| `run_gates.py` | `uv run python scripts/run_gates.py [--change NAME] [--skip-pytest]`；子命令 `anchor-ledger (--write FILE \| --verify FILE) [--expect-new ID ...] [--change NAME]` | `0` 稳定工作树上全部通过；`1` 至少一个门禁违规（或无法读取快照 / 未发现任何 lint / `anchor-ledger` 参数值错误）；`2` 结果 INVALID（运行期间工作树或门禁集合变化，或 `--verify` 无法重建基线） | 唯一门禁入口；必须以 `uv run python` 启动，因为它以 `sys.executable -m pytest` 转发 pytest |
| `lint_no_baseline_counts.py` | `python scripts/lint_no_baseline_counts.py`（无正式参数；读取环境变量 `GATE_CHANGE` 进行 scoped 模式） | `0` 无未标基线计数；`1` 存在违规（含 `GATE_CHANGE` 指向不存在的 change 时仍按空集合继续） | 扫描 `openspec/changes/**/{proposal,design,tasks}.md` 与 `docs/**/*.md`；排除 `archive/`、`openspec/specs/`、`.audit/` |
| `lint_no_dead_defensive.py` | `python scripts/lint_no_dead_defensive.py`（无参数） | `0` 未发现反模式；`1` 发现 `except` 元组反模式 | 扫描 `src/decompmoe/**/*.py` 与 `tests/**/*.py`；行内 `# noqa: dead-defensive` 显式豁免 |
| `lint_no_frame_value_collision.py` | `python scripts/lint_no_frame_value_collision.py`（无参数） | `0` 无 C6 冲突；`1` 同一高精度数值被归属到两个参考系 | 扫描 `openspec/specs/*/spec.md`（跳过 `archive` 路径分量） |
| `lint_no_implicit_relative_tolerance.py` | `python scripts/lint_no_implicit_relative_tolerance.py`（无参数） | `0` 无违规且自检通过；`1` 发现违规或内置 `_selftest()` 失败 | 扫描 `src/**/*.py` 与 `tests/**/*.py`；基于 AST 判定比较器调用 |
| `lint_no_line_pointers.py` | `python scripts/lint_no_line_pointers.py [paths...]`（无参数时遍历 `SCAN_ROOTS`） | `0` 通过；`1` 存在违规，或未识别到任何 capability spec 文件（中止，避免空输入空过） | 检查 C1（行号指针）、C2/C3（anchor 结构）、C4（整条 Requirement 引用解析） |
| `lint_no_source_field_drift.py` | `python scripts/lint_no_source_field_drift.py [paths...]`（无参数时扫描 `openspec/specs/**/spec.md`） | `0` 通过；`1` 存在违规 | 检查 Source 字段反链结构与存在性、`SOURCE_EXEMPTIONS` 登记表 |
| `lint_pointer_detector.py` | `python scripts/lint_pointer_detector.py`（无参数；模块顶层直接执行并以 `sys.exit` 结束） | `0` 检测器通过全部自检；`1` 任一自检失败 | 校验 `pointer_scan.py` 的可信度：已知正负样本、当前树扫描、基线提交 `1526b98` 扫描、pinned 范围、`MIN_CHECKS = 83` |
| `lint_req_citation_form.py` | `python scripts/lint_req_citation_form.py [paths...]`（无参数时发现全部扫描路径后筛出 capability spec） | `0` 通过；`1` 存在 C7/C8/C9 违规，或未识别到 capability spec（中止） | C7 非许可引用形式、C8 qualifier 未到达引用、C9 引用的源码字面量与当前源码不一致 |
| `lint_req_gov_6_citation.py` | `python scripts/lint_req_gov_6_citation.py [paths...]`（无参数时自动发现） | `0` 通过；`1` 存在 C5 未绑定引用，或未识别到 capability spec（中止） | C5 标题绑定硬失败；C6 跨 capability 歧义只统计分类、不失败 |
| `lint_ticket_annotation_form.py` | `python scripts/lint_ticket_annotation_form.py [paths...]`（无参数时扫描 `wayfinder/tickets/*.md`） | `0` 通过；`1` 存在 V-ANCHOR / V-DECISION 违规，或未找到任何 ticket 文件（中止） | 只检查 `(historical, ...)` 注释的形式；无引用 change 的注释仅报告、不失败 |
| `lint_ticket_drift.py` | `python scripts/lint_ticket_drift.py [--strict] [--fixture] [--json] [--root ROOT]` | `0` 默认（survey 模式）或 blocking 模式下无违规；`1` `--strict` 且 `MODE == "blocking"` 时存在违规，或 `--fixture` 未能检出合成漂移；argparse 参数错误为 `2` | 当前 `MODE = "survey"`；模块 docstring 声明“无法判定”时返回 `2`，但当前 `main` 无返回 `2` 的代码路径 |
| `census_req_citations.py` | `python scripts/census_req_citations.py [root]` | `0`（始终返回 0；它只是统计报告，不是门禁） | 统计整条 Requirement 引用；`root` 位置参数被接收但 `main(root)` 未使用，始终按 `lint_no_line_pointers.discover_paths()` 的仓库根发现路径 |
| `merge_spec_deltas.py` | `python scripts/merge_spec_deltas.py --delta PATH --master PATH --capability NAME` | `0` 成功；`1` delta 中存在未在 master 找到的 MODIFIED 标题（此时 master 仍已被写回）；`2` `--delta` 或 `--master` 文件不存在（stderr 报错、不写文件） | 将 delta 的 MODIFIED 块拼入 master、在尾部追加 ADDED 块并自动补 `<a id="req-N">` anchor |
| `recompute_docstring_numbers.py` | `uv run python scripts/recompute_docstring_numbers.py`（无参数） | `0` 所有复算值符合 docstring；`1` 任一 claim 被复算否定 | 依赖 `torch` 与 `mpmath`；显式声明不修改任何文件 |
| `verify_residual_ratio_protocol.py` | `uv run python scripts/verify_residual_ratio_protocol.py`（无参数） | `0` 全部界成立；`1` 存在界违规 | 依赖 `torch` 与 `decompmoe.sphere`；读取 req-19 文本中的闭式常量并做数值 sweep |
| `pointer_scan.py` | `python scripts/pointer_scan.py [root]` | `0`（仅打印 census 统计，无显式非零退出） | 无参数时 `__main__` 默认根硬编码为 `D:\myProject\DecompMoE`，在 POSIX 上应显式传仓库根路径 |
| `ticket_drift.py` | 无 CLI（无 `__main__` 块）；作为库被 `lint_ticket_drift.py` 与测试导入 | — | 数值漂移判定的唯一实现 |

### 公共可复用符号

以下符号被其它脚本或测试直接导入（`scripts/` 不是包，通常经 `sys.path` 或
`importlib.util.spec_from_file_location` 加载）：

- `run_gates.py`：`worktree_snapshot()`、`worktree_digest()`、`discover_lints()`、
  `gate_set_digest()`、`anchor_ledger()`、`check_anchor_coverage()`、
  `declared_added_anchors()`、`removed_anchors()`、`block_starts()`、
  `spec_paths()`、`main(argv)`；常量 `LINT_GLOB = "lint_*.py"`、`EXIT_OK = 0`、
  `EXIT_FAIL = 1`、`EXIT_INVALID = 2`。
- `pointer_scan.py`：`Site`、`scan_line(rel, lineno, line)`、`scan(root, files=None)`、
  `scan_commit(root, rev)`、`dedupe(sites)`、`in_scope(paths)`、
  `tracked_files(root)`、`code_span_mask(text)`、`has_marker_anywhere(text)`；
  常量 `SELF_EXCLUDE`、`EXT_EXTENSIONS`、`HISTORICAL_MARKERS`、
  `PINNED_IN_SCOPE`、`PINNED_OUT_OF_SCOPE`。
- `lint_no_line_pointers.py`：`discover_paths()`、`collect_paths(args)`、
  `capability_of_spec(path)`、`anchor_inventory(specs)`、`iter_lines(paths)`、
  `resolve_capability()`、`nearest_capability()`、`discarded_qualifiers()`、
  `capability_from_path()`、`classify_ambiguous()`、`has_historical_marker()`、
  `check_c1()`、`check_spec_structure()`、`check_c4()`；正则 `RE_REF_WORD`、
  `RE_REF_PROSE`、`RE_REF_HASH`、`RE_REF_PLAIN` 与 `AMBIGUOUS_CAUSES`。
- `lint_req_gov_6_citation.py`：`binding_form()`、`ambiguity_cause()`、
  `heading_table()`、`word_aligned_fragments()`、`check(specs)`；常量
  `FRAGMENT_MIN_CHARS = 8`、`FRAGMENT_MIN_WORDS = 2`。
- `lint_req_citation_form.py`：`check_c7()`、`check_c8()`、`check_c9()`、
  `all_violations(paths)`。
- `lint_no_source_field_drift.py`：`lint_file()`、`check_source_presence()`、
  `check_registry_stale()`、`required_substring_for()`、
  `required_form_pattern_for()`、`iter_source_lines()`、`collect_paths()`、
  `main(argv)`；常量 `SOURCE_EXEMPTIONS`、`REQUIRED_SUBSTRING_BY_PATH_RELATIVE`、
  `REQUIRED_FORM_PATTERNS`、`DEFAULT_REQUIRED_SUBSTRING = "wayfinder/tickets/"`。
- `lint_ticket_annotation_form.py`：`find_annotations()`、`known_change_slugs()`、
  `cited_changes()`、`check_annotation()`、`check_line()`、`lint_text()`、
  `lint_file()`、`collect_paths()`、`main(argv)`。
- `lint_no_baseline_counts.py`：`find_unbaselined_counts(lines)`、
  `check_text(text)`、`evidence_files()`、`has_exemption(text)`。
- `lint_no_implicit_relative_tolerance.py`：`find_violations(source)`、
  `scanned_files()`。
- `lint_no_frame_value_collision.py`：`scan(spec_path)`、`significant_digits(literal)`。
- `lint_ticket_drift.py`：`run_fixture()`、`main(argv)`；常量 `MODE = "survey"`。
- `ticket_drift.py`：数据类 `Requirement`、`Binding`、`Annotation`、`Block`、
  `Value`、`Finding`、`Report`；函数 `load_vocabulary()`、
  `vocabulary_patterns()`、`parse_requirements()`、`requirement_by_id()`、
  `parse_source_bindings()`、`parse_annotations()`、
  `parse_supersession_bindings()`、`compute_blocks()`、`extract_values()`、
  `round_sig()`、`equivalent()`、`value_matches()`、`collect_bindings()`、
  `requirement_index()`、`run_check(spec_texts, tickets, vocabulary)`、
  `read_specs(root)`、`read_tickets(root)`、`live_vocabulary(specs)`；常量
  `DEFAULT_VOCABULARY`、`VARIANTS`。
- `recompute_docstring_numbers.py`：`run_claim(fn)`（测试通过该入口复用复算逻辑）、
  `report()`、`matches_at_printed_precision()`、
  `printed_significant_digits()` 及各项 `check_*` 函数。
- `verify_residual_ratio_protocol.py`：常量 `PROTOCOL_SEED = 0`、
  `PROTOCOL_WIDTHS`、`PROTOCOL_DRAWS = 20`、`PROTOCOL_ROWS = 256`、
  `PENDING_DELTA`、`LIVE_SPEC`；数据类 `Cell`、`Literals`；函数
  `effective_req19_text()`、`req19_block()`、`spec_literals()`、`eps_for()`、
  `sweep()`、`bound_violations()`、`growth_term_violations()`。
- `pointer_scan.py` 的 `__main__` 打印 `sites` / `actionable` / `historical` /
  `weak` 计数。
- `merge_spec_deltas.py`：`parse_delta_blocks()`、`merge_into_master()`、
  `highest_existing_anchor()`、`ensure_block_anchor()`。

## Invariants

- **门禁发现而非枚举**：`run_gates.py` 通过 `SCRIPTS_DIR.glob("lint_*.py")` 发现 lint；
  零 lint 命中时拒绝报绿并返回 `EXIT_FAIL`。`census_req_citations.py` 的文件名不以
  `lint_` 开头、不匹配该 glob，因此永不被 `run_gates.py` 发现（它只是统计报告，不是门禁）。
- **门禁调用协议**：lint 以无位置参数、`sys.executable <script>` 方式在仓库根目录执行；
  被归档的 change 名仅通过环境变量 `GATE_CHANGE` 传递（`--change` 时设置，否则移除）。
- **工作树快照三态语义**：运行前后快照对比 `head`、`tracked_digest`（`git diff HEAD` 内容
  摘要）、`untracked_digest`（`git ls-files --others --exclude-standard` 逐文件字节摘要）、
  `gate_digest`（全部 lint 文件名与字节摘要）；任一变化返回 `EXIT_INVALID (2)`。
  `status_lines` 仅记录、不参与比较。
- **OpenSpec 校验口径**：`openspec validate --specs` 故意不传 `--strict`（避免把既有
  overlong Requirement 警告升级为失败并触发 anchor 重编号连锁）；`--change <name>` 时使用
  `openspec validate <name> --type change --strict`。
- **Anchor 块起始定义**：只有独立成行的 `<a id="..."></a>` 且其后第一条非空行为
  `### Requirement: <title>` 才算 block start；覆盖检查同时报告重复 anchor id。
- **Anchor ledger 三态契约**：`--write` 写入 `written_at_head`、`worktree_digest`（干净
  工作树为 `null`，脏工作树为摘要）、`change`、`expect_new`、`ledger`；`--verify` 在
  `worktree_digest` 非 `null` 或字段缺失时返回 `EXIT_INVALID`。`## REMOVED Requirements`
  按标题匹配的故意删除不计入 `LOST`；声明的 ADDED anchor 缺失单独报告为 `never_added`。
- **自检夹具不进入门禁报告**：多个 lint 复用 `pointer_scan.SELF_EXCLUDE` 前缀列表排除
  自身测试夹具；`lint_no_line_pointers.check_c1` 在检查层也执行该排除。
- **单一规则来源**：`lint_no_line_pointers`、`lint_ticket_annotation_form`、
  `lint_no_dead_defensive`、`lint_ticket_drift` 均导入 `pointer_scan`；
  `census_req_citations` 复用 `lint_req_gov_6_citation` 与 `lint_req_citation_form`；
  `ticket_drift` 复用 `lint_no_source_field_drift` 与 `lint_ticket_annotation_form` 的
  tokenizer。规则不在调用方另写副本。
- **空输入防空过**：`lint_no_line_pointers`、`lint_req_citation_form`、
  `lint_req_gov_6_citation` 在未识别到 capability spec 时返回 `1`；
  `lint_ticket_annotation_form` 在未找到任何 ticket 时返回 `1`；
  `lint_no_implicit_relative_tolerance` 在改动检测器前先跑内置 `_selftest()`，失败即返回
  `1`。
- **计数基线契约（`lint_no_baseline_counts`）**：count 形式与 baseline 形式均在 docstring
  中穷举；表格行的 block 为整个连续 `|` 行（含表头），其余 block 为当前行及上下连续
  非空、非标题行；每个违规 block 只报告一次；豁免通过文档内 marker 表达，不设豁免登记表。
- **死防御契约（`lint_no_dead_defensive`）**：仅匹配成员全部来自
  `TypeError|ValueError|OverflowError|ZeroDivisionError|RuntimeError` 的 `except` 元组
  （不限定 arity）；豁免只有行内 `# noqa: dead-defensive`，没有豁免表。
- **容差契约（`lint_no_implicit_relative_tolerance`）**：比较器调用必须显式提供 `rtol`
  （Req A），且至少提供 `atol`/`rtol` 之一（Req B）；解析覆盖直接调用、绑定方法与模块/符号
  alias 导入；经普通变量间接引用不可静态解析，不在范围内。
- **参考系冲突契约（`lint_no_frame_value_collision`）**：仅考察同行业中出现
  `**...reference...**` 标签并以 `yields` 引入的数值；只记录有效数字位数
  `>= 15` 的字面量；同一字面量对应多于一个标签即为 C6 违规。
- **citations 契约**：C5 要求 `Req N` 引用按 anchor token、词对齐标题片段
 （`>= 2` 个完整词且 `>= 8` 字符）或歧义 id 的 capability qualifier 绑定；C6 只计数不失败；
  C7/C8/C9 各自限定在 baseline 语料实际存在的形态（`Requirement N` prose 形式、
  多 capability 歧义 id 的 qualifier 掉落、`*.py::SYMBOL` 后的 `Final` 赋值引文）。
- **Ticket annotation 契约**：`V-ANCHOR` 要求 `superseded by spec req-N` 带
  `(#req-N)`，但 legacy 行号形式豁免；`V-DECISION` 只断言被引用 change 存在于
  `openspec/changes/` 或 `openspec/changes/archive/`；无 citation 的注释只报告、不失败。
- **Ticket drift 契约**：绑定由 `**Source:**` 反向链接与 `(historical, ...)` 注释派生，
  不设登记表；无时钟、无网络、无随机性，同一树输入产生同一 findings；
  `MODE = "survey"` 下 `--strict` 不改变退出码。
- **合并契约（`merge_spec_deltas`）**：MODIFIED 块边界止于下一个
  `### Requirement: ` 或 `<a id="req-`；ADDED 块 anchor 从 master 现有最高 `req-N` 之后
  连续编号；即使存在缺失的 MODIFIED 标题也会先把当前结果写回 master 再返回 `1`。
- **深防御与数值复测**：`recompute_docstring_numbers.py` 使用 `mpmath.mpf(x)`（float 的
  精确二进制值）作为参考系，而非 `mpmath.mpf(repr(x))`；`verify_residual_ratio_protocol.py`
  模块内不保存 epsilon 浮点常量，而是从生效的 req-19 文本解析（pending delta 优先于 live
  spec）；协议 P 固定 seed 与 dtype 外层、width 内层的遍历顺序。
- **指针检测器可信性**：`lint_pointer_detector.py` 的 `MIN_CHECKS = 83` 为精确下界（含自检
  计数自身），基线必须能读出（不可读即失败，而非跳过）；`pointer_scan.scan_commit` 直接从
  git 对象库读取指定 revision，不建 worktree、不触碰 index。
- **范围过滤**：`pointer_scan.in_scope` 排除 `openspec/changes/archive/`、以
  `SELF_EXCLUDE` 为前缀的路径以及 working note；`SELF_EXCLUDE` 按前缀而非子串匹配。

## Side Effects

- 所有 CLI 均向 stdout（部分向 stderr）打印报告；多个入口在启动时把 stdout/stderr
  `reconfigure` 为 UTF-8（`errors="replace"`），`census_req_citations._emit` 优先 UTF-8
  并在编码失败时降级为 replace。
- `run_gates.py`：以子进程调用 `git`（`rev-parse`、`status --porcelain`、`diff HEAD`、
  `ls-files --others --exclude-standard`）、各 lint 脚本、`openspec validate` 与
  `python -m pytest -q`。`anchor-ledger --write FILE` 会创建父目录并以
  `newline="\n"` 覆盖写入 JSON 文件；不执行 git commit/add。
- `merge_spec_deltas.py`：读取 `--delta` 与 `--master`，通过 `write_text(encoding="utf-8")`
  原地覆盖 `--master`（拼接 MODIFIED、追加 `---` 与 ADDED 并写入新 anchor），并打印
  应用/缺失/追加数量。
- `pointer_scan.py`：只读子进程调用 `git ls-files` / `git ls-tree` / `git show` 并读取工作树
  文件；不写文件、不修改 index。
- `ticket_drift.py`：经 `read_specs` / `read_tickets` 读取 `openspec/specs/*/spec.md` 与
  `wayfinder/tickets/*.md`；模块自身不写文件。
- `lint_pointer_detector.py`：模块导入/执行时即运行全部自检（包括当前工作树扫描与
  `scan_commit(REPO, "1526b98")`），并调用 `sys.exit(0/1)`。
- `recompute_docstring_numbers.py`：把 `ROOT/src` 插入 `sys.path`，经 importlib 导入
  `decompmoe.sphere` 与 `mpmath`，设置 `mpmath.mp.dps = 50`，修改模块级 `_failures` /
  `_records` 并打印 verdict；不写任何文件。导入时尽力 `sys.stdout.reconfigure(encoding="utf-8")`。
- `verify_residual_ratio_protocol.py`：把 `ROOT/src` 插入 `sys.path`，导入 `torch` 与
  `decompmoe.sphere`，调用 `torch.manual_seed(0)` 重置全局随机数状态并运行 sweep，
  打印 torch 版本与 CPU capability；不写文件。
- 多个脚本在导入时执行 `sys.path.insert(0, <scripts dir>)`（如
  `lint_no_dead_defensive`、`lint_ticket_drift`、`census_req_citations`、
  `lint_req_citation_form`、`lint_req_gov_6_citation`、`lint_ticket_annotation_form`、
  `lint_no_line_pointers` 的依赖链），会改变当前 Python 进程的模块搜索路径。
- 全部脚本不访问网络；除 `run_gates.py`（ledger JSON）与 `merge_spec_deltas.py`
  （master spec）外，不进行磁盘写入。

## Verification

- Run: `uv run pytest`
- 相关测试覆盖（可单独运行）：
  - `uv run pytest tests/test_run_gates.py`
  - `uv run pytest tests/test_pointer_scan.py tests/test_lint_pointer_detector.py`
  - `uv run pytest tests/test_lint_no_line_pointers.py tests/test_lint_no_source_field_drift.py tests/test_lint_ticket_annotation_form.py tests/test_lint_ticket_drift.py tests/test_ticket_drift.py`
  - `uv run pytest tests/test_lint_no_baseline_counts.py tests/test_lint_no_dead_defensive.py tests/test_lint_no_implicit_relative_tolerance.py tests/test_lint_req_citation_form.py tests/test_lint_req_gov_6_citation.py`
  - `uv run pytest tests/test_sphere_docstring_numeric_recompute.py tests/test_sphere_residual_ratio_protocol.py`
- 完整门禁入口：`uv run python scripts/run_gates.py`（需 `uv run` 启动，见 `CLAUDE.md` §3）。
