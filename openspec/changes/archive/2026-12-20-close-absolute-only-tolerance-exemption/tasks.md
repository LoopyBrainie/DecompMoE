# Tasks

## 1. spec delta（governance）

- [x] 1.1 修改 live `openspec/specs/governance/spec.md` req-gov-13：末句重定向到 req-gov-18；Scenario「Relative term supplied and derived」的 THEN 拆出「绝对值为比较器不在此条判定」
- [x] 1.2 在 live spec 末尾新增 req-gov-18 块（anchor `<a id="req-gov-18"></a>` + 标题 + 正文 + 2 Scenario + `**Source:**`）
- [x] 1.3 生成 delta `specs/governance/spec.md`：`## MODIFIED Requirements`（req-gov-13，用 `tests/test_spec_citation_integrity.py::_cut` 切出）+ `## ADDED Requirements`（req-gov-18，**不含 anchor 行**，见 design D4）
- [x] 1.4 `openspec validate <change> --type change --strict` exit 0

## 2. tests（数学约束协议）

- [x] 2.1 新增 `tests/test_governance_absolute_tolerance.py`：eps(float32)=`2**-23` 与 `np.spacing(float32(1.0))` 相等（bit 身份）；比值 `eps32 / 1e-10 == 1192.0928955078125`（显示形式 `round(ratio, 4) == 1192.0929`）；eps(float64)=`2**-52` 与 `spacing(float64(1.0))` 相等；4dp 半单位 `0.5 * 10**-4 == 5e-5`
- [x] 2.2 `tests/test_spec_citation_integrity.py`：`tracked` 加 req-gov-13 与 req-gov-18 两个标题；新增契约守卫 `test_req_gov_13_no_longer_exempts_absolute_only_comparators`（用 `_effective_requirement`；断言旧豁免句不在 req-gov-13、重定向存在、req-gov-18 含 `eps·|x|` 与豁免关闭句）
- [x] 2.3 `uv run pytest -q` 全绿

## 3. Step 6 · reviewer findings（Python-reviewer，8 条）

- [x] 3.1 REV-OPX1-01 MAJOR：delta 的 MODIFIED 块末尾加 `<a id="req-gov-14"></a>`（archive 模拟会吞被 MODIFIED 之后的 anchor，不是 req-gov-18）；design D4 / tasks 4.2 改写为实际 anchor 口径
- [x] 3.2 REV-OPX1-02 MINOR：req-gov-18 正文 (a) 明确 `k·eps·|x|` 的 `k ≥ 1` 为整数、(b) 显示指数改 `m`；Scenario 1 补救句收敛到 `k·eps·|x|`-derived 或精确等式，并给出 float64 `eps`
- [x] 3.3 REV-OPX1-03 LOW：req-gov-13 的 Scenario 2 错位 AND 拆成独立 Scenario「Absolute-only comparator is judged under req-gov-18, not here」
- [x] 3.4 REV-OPX1-04 MAJOR：新数值守卫的浮点闭式断言改 `pytest.approx(expected, abs=math.ulp(expected))`（导出界）；bit 身份只用 `.hex()` 结构断言；删 `abs=0.0` 形式
- [x] 3.5 REV-OPX1-05 MAJOR：所有数值断言补 `f"actual={...}"` 失败消息
- [x] 3.6 REV-OPX1-06 MINOR：加 `round(ratio, 2) == 1192.09`（2dp 显示）；新增 `test_req_gov_18_names_the_four_reproduced_literals` 把 spec 字面量与复算值绑定
- [x] 3.7 REV-OPX1-07 MINOR：`test_req_gov_13_no_longer_exempts_absolute_only_comparators` 加真实正控（合成正例 / 负例先跑 detector）并改整句断言
- [x] 3.8 REV-OPX1-08 LOW：`**Source:**` 的 `Decision 1` → `Decision D1`（live + delta 同步）

## 4. Step 7 · 收尾

- [x] 4.1 `uv run python scripts/run_gates.py --change 2026-12-20-close-absolute-only-tolerance-exemption` exit 0
- [ ] 4.2 anchor-ledger before（dirty，represents 75 anchors）→ 归档 → 补回 `<a id="req-gov-18"></a>` → anchor-ledger after（76 anchors）→ `--verify` 通过
- [ ] 4.3 `git add` 显式路径 → commit → `merge-snapshot` / `merge-check` / `git -C ~/myProject/DecompMoE merge --ff-only` / `merge-verify`
- [ ] 4.4 `.audit/gradual-review-2026-10-07/LEDGER.md` §7 追加两行：FIX-020 改判 + FIX-041 改判；`loopctl close --audit gradual-review-2026-10-07 --bucket OPX-1 ...`
