# Design

## Context

见 proposal.md — Why。实测（Step 2 explorer，HEAD `31d9eec`）：

- `openspec/specs/wayfinder/spec.md` 988 行；req-7 块 = anchor `:141` … 下一 req-8 anchor `:186`。
- `:172` 含 `per L130`，`:179` 含 `the L130 narrative`；`:130` 现为空行，`:152` 才是 `β_0 ≈ 1.035` 叙述。
- `lint_no_line_pointers` exit 0：`pointer_scan.scan_line` 对 `:172` / `:179` 返回 `[]`（裸 `L###` 无相邻 capability 词）。
- 历史：`b23f0e5` 引入时 `:130` 正是该叙述；pin `6593a06` 时仍正确；`1afac58` 之后的编辑把它漂到 `:147`，HEAD 在 `:152`。

## Goals / Non-Goals

**Goals：** 把 req-7 的 2 处裸行号指针改为不随行号漂移的 anchor 式引用，并加一条 spec 级回归守卫。

**Non-Goals：** 不改任何闭式与数值断言；不改 `tests/` 下其它同型裸 `L###` 残留（属其它文件，见 D3）；不改检测器。

## Decisions

### Decision 1: 用 anchor 式引用替换裸行号（不写任一行号）

**Choice**：
- `:172`：`narrative `≈ 1.035` per L130` → `the `β_0 ≈ 1.035` narrative of this Requirement (`req-7`)`
- `:179`：`the L130 narrative` → `the `req-7` β_0 narrative`

**Rationale**：`governance` req-gov-6 要求交叉引用以 Requirement/anchor 而非原始行号为身份；两处指针都在 req-7 块内，
被指对象（`β_min = 0.1` 叙事）也在 req-7 块内，因此不需要跨块 anchor，`req-7` 就是稳定身份。

**Alternatives considered**：把 `L130` 改成 `L152` —— 只是把漂移点挪后，下一次编辑会再失效（这条指针正是这样漂了两次）。

### Decision 2: 守卫放 `tests/test_spec_citation_integrity.py`

**Choice**：新增 `test_no_bare_line_pointer_in_wayfinder_spec`，用裸 `L###` 词元正则
（`(?<![0-9A-Za-z_./-])L\d{3,}(?![0-9])`）扫 wayfinder spec 全文，跳过带 `historical` / `superseded` 标注的行
（`:299` 的 `A6b-1.md L100` 就是这类历史指针，且当前有效）。

**Rationale**：`lint_no_line_pointers` 的结构上漏掉裸 `L###`（`pointer_scan.scan_line` 需邻接 capability 词）；
该测试文件职责正是「prose 断言没有可执行守卫」的守卫（见其模块 docstring）。

**Alternatives considered**：直接改 `pointer_scan.py` 加裸 `L###` 规则 —— 见 D3。

### Decision 3: 检测器盲区本 change 不修（记入观察清单）

**Choice**：不在本 change 改 `scripts/pointer_scan.py` / `scripts/lint_no_line_pointers.py`。

**Rationale**：实测若对 nonspan 文本加裸 `L\d{3,}` 规则会新增 **7 处**命中（`grep -c` 复算）（本 change 的 2 处 + `tests/` 5 处），
若连 code span 也算则是 **24 处**（`grep -c` 复算；另含 `governance/spec.md:141` 的引文与若干历史译文）。检测器收紧会要求同时
改 `governance` spec 文本与多个 `tests/` 文件，属另一类 change（跨 capability delta）。
本轮按 AC-88 字面范围（wayfinder spec 内部行号引用）闭合，检测器盲区写进 `.pi/loop/task.md` 观察清单。

### Decision 2b: 指针引用用 anchor 形式 `#req-7`，不用 `req-7`

**Choice**：`req-7` 由 `wayfinder` 与 `decompmoe-skeleton` 共同拥有（ambiguous），`governance` req-gov-6 clause 1a 要求
whole-Requirement 绑定；只有 anchor token `` `#req-7` `` 能让 `binding_form` 返回 `anchor`。故两处改为 `` `#req-7` ``，
并在 `tests/test_spec_citation_integrity.py` 的 `tracked` 元组登记 req-7（它原不在其中，`test_delta_and_live_spec_carry_the_same_text` 因而没比对 req-7 的 delta↔live）。

### Decision 2c: req-7 内的 pre-existing 数量级笔误

**Choice**：`wayfinder/spec.md` req-7 的 `float64 resolution ... ≈6.3e-18, eleven orders of magnitude coarser than abs=1e-30`
改为 `≈6.3e-18`（`eps·|x|`；ULP `≈3.5e-18`）`about twelve orders of magnitude`（`log10(6.3e-18/1e-30) = 12.80`；ULP 口径 `12.54`）；
`tests/test_beta.py` 的同句 docstring 镜像同步。

**Rationale**：本 change 的 delta 会整段重发 req-7，把已知错数量级留在 delta 里会沿用旧错。

### Decision 4: delta spec 与 live 同步

**Choice**：从 live 切块生成 `specs/wayfinder/spec.md` delta（MODIFIED `Isotropic Squared-Chord Distance And Bounded Beta`），
`tests/test_spec_citation_integrity.py::test_delta_and_live_spec_carry_the_same_text` 要求 delta 与 live 逐字一致。

### Decision 5: 触碰文件里的 pre-existing `ty` 诊断加 `# ty: ignore[...]`

**Choice**：`tests/test_spec_citation_integrity.py` 原有三条 `ty` 诊断（`_parse_signed(claim["rounded_offset"])` 两处
`invalid-argument-type`、`assert figure in text` 一处 `unsupported-operator`，均由 `CLAIMS` 字典的 `int | str` 值类型推出），
本轮在该文件追加测试后一并暴露；按既有约定在三处加 `# ty: ignore[...]` 注释（`ty` 只认 `# ty: ignore`，不认 `# type: ignore`）。

**Rationale**：这些是 pre-existing 的诊断，不属本 change 的语义范围；加 ignore 使 `ty check` 全绿（`All checks passed!`），
不改变任何运行时行为。

**Alternatives considered**：修 `CLAIMS` 的类型标注 —— 会改动与本 change 无关的既有测试夹具，越界。

## Risks / Trade-offs

- [改的是 MUST 句里的指针，可能被读成语义变化] → 只替换引用短语，`β_0 ≈ 1.035`、`0.02845`、`1e-3` 等数值与断言守则一字未动。
- [裸 `L###` 守卫范围仅 wayfinder spec] → 其它文件的同型残留记入观察清单，留给后续 change。

## Open Questions

（无）
