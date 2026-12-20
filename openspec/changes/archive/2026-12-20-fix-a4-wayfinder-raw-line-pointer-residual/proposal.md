## Why

`wayfinder-opsx-code-review` 审计 `A-4` 桶唯一未闭合条目 **AC-88**（wayfinder spec 内部行号交叉引用系统性失效的聚合记录）。
HEAD 实测（Step 2 explorer，base `31d9eec`）：

- 审计点名的 pin 态实例（req-36 的 `L434-505` / `L450` / `L453` / `L454` / `L456` / `L416` / `L413`、req-34 的 `L831→L251`、
  req-2 的 `L24`「req-11 L211」）在现行 spec 已**全部零命中**：由归档 change
  `2026-10-03-fix-a4-line-pointer-drift-and-anchor-contract`（commit `a1f0caa`）等 `pointer-drift` 族修掉，
  对应子项 AC-34 / AC-89 / AC-90 已在台账记 `FIXED_BY_COMMIT`。
- **仍成立的残余**：`openspec/specs/wayfinder/spec.md` req-7 的两处**裸行号指针**（`:172` 的 `per L130`、`:179` 的
  `the L130 narrative`）——`L130` 当前对应空行，真正的 `β_0 ≈ 1.035` 叙述在 `:152`（同一 req-7 块内）。
  这两次指针在 pin `6593a06` 时仍有效（当时 `:130` 正是该叙述），是 `1afac58` 之后的编辑使其漂移。
- 门禁假绿：`scripts/lint_no_line_pointers.py` exit 0（41 file(s) scanned），因为检测层
  `scripts/pointer_scan.py::scan_line` 的 `RE_BARE_L` 规则要求 locator 与 capability 词相邻（`RE_CAPABILITY` /
  `RE_REQ_REF`），裸 `per L130` 不产生任何 site。

## What Changes

- `openspec/specs/wayfinder/spec.md` req-7 (`Isotropic Squared-Chord Distance And Bounded Beta`)（MODIFIED，经 delta spec + 同步 live spec）：
  - `:172` 的 `narrative ≈ 1.035 per L130` 改为引用同一 Requirement 的叙事（不再写行号）；
  - `:179` 的 `the L130 narrative` 改为引用 `req-7` 的 `β_0` 叙事（不再写行号）。
  两处均为**指针改写**，数值闭式与断言语义一字不动。
- `tests/test_spec_citation_integrity.py`：新增 `test_no_bare_line_pointer_in_wayfinder_spec`，
  扫 wayfinder spec 的裸 `L###` 词元（排除带 `historical` / `superseded` 标注的行），
  为空则 pass —— 这是 `lint_no_line_pointers` 覆盖不到的那类指针的回归守卫。

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

- `wayfinder`: req-7 (`Isotropic Squared-Chord Distance And Bounded Beta`) 的两处行号指针改为 anchor 式引用。

## Impact

- **Affected code**：`openspec/specs/wayfinder/spec.md` req-7 两处指针；`tests/test_spec_citation_integrity.py` 新测试；`src/` 0 处
- **Evidence**：audit 条目 AC-88（`.audit/wayfinder-opsx-code-review/lists/opsx-changes.md` A-4 桶）；explorer 实测（run `.pi/loop/runs/2026-12-20-wayfinder-opsx-code-review-A-4.md`）
- **Risk**：只改指针写法，不改任何数值闭式；检测器盲区（见 design D3）本轮不修，另立 change
