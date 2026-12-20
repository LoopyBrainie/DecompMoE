# Tasks

## 1. 定位与基线

- [x] 1.1 复核 `openspec/specs/wayfinder/spec.md` 残余裸行号指针：`:172` `per L130`、`:179` `the L130 narrative`（`:130` 现为空行，`:152` 为 `β_0 ≈ 1.035` 叙述）
- [x] 1.2 复核 pin 态实例已消解：`grep -nE 'L434-505|L450|L453|L454|L456|L416|L413|L831|L251|L211' openspec/specs/wayfinder/spec.md` → exit 1
- [x] 1.3 复核门禁假绿：`python3 scripts/lint_no_line_pointers.py` → OK, exit 0；`pointer_scan.scan_line` 对 `:172/:179` 返回 `[]`

## 2. 实现

- [x] 2.1 改 `openspec/specs/wayfinder/spec.md` req-7 `:172` 的 `per L130` 为 anchor 式引用
- [x] 2.2 改 `:179` 的 `the L130 narrative` 为 `req-7` 的 `β_0` 叙事引用
- [x] 2.3 生成 delta `specs/wayfinder/spec.md`（MODIFIED `Isotropic Squared-Chord Distance And Bounded Beta`，与 live 一致）
- [x] 2.4 `tests/test_spec_citation_integrity.py` 新增 `test_no_bare_line_pointer_in_wayfinder_spec`

## 3. 验证

- [x] 3.1 `uv run pytest tests/test_spec_citation_integrity.py -q` 全过
- [x] 3.2 `uv run pytest -q` 全量通过

## 4. 门禁与归档

- [x] 4.1 `uv run python scripts/run_gates.py --change 2026-12-20-fix-a4-wayfinder-raw-line-pointer-residual` → exit 0
- [x] 4.2 `openspec validate 2026-12-20-fix-a4-wayfinder-raw-line-pointer-residual --type change --strict` → valid

## 5. Step 6 · reviewer findings（Python-reviewer）

- [x] 5.1 F-1（MAJOR）：两处引用改 `` `#req-7` ``（anchor 形式，满足 req-gov-6 clause 1a whole-Requirement 绑定）
- [x] 5.2 F-2（MINOR）：`eleven orders of magnitude` → `about twelve orders of magnitude`，并写明 `≈6.3e-18` 是 `eps·|x|`（ULP `≈3.5e-18`）；同步 `tests/test_beta.py` 同句 docstring
- [x] 5.3 F-3（MAJOR）：`tracked` 元组加 `("wayfinder", WAYFINDER_REQ7)`（此前 req-7 的 delta↔live 不比对）
- [x] 5.4 F-4（MAJOR）：守卫改为读 `_effective_requirement("wayfinder", WAYFINDER_REQ7)`（delta 优先）、加正/负控制、docstring 明说它是 req-gov-6 指针契约守卫
- [x] 5.5 F-5（MINOR）：删整行 marker 豁免，改用 `pointer_scan._exempt` per-site 豁免；正则扩到 `L\d{2,}(?![\w-])` 覆盖 2 位数；`src/decompmoe/beta.py:59` 的 `per L42-45 above` 记观察清单
- [x] 5.6 F-6（LOW）：Decision 5 的 `ty check` 结论限定为该文件；全仓既有诊断另记（基线 `31d9eec`）

## Workflow follow-up

- 分支 `loop/2026-12-20-wayfinder-opsx-code-review-A-4` → commit → `--ff-only` 合并回 `dev` → `loopctl close`（bucket `wayfinder-opsx-code-review / A-4`，认领ID C3）
- 台账 §7 改判：AC-88 → `FIXED_BY_COMMIT` / `OPENSPEC_CHANGE`（残余指针两处已修 + 守卫）
