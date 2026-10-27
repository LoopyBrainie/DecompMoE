# 复验台账 · 两份审计清单在 HEAD 的逐条复核

测量点：`HEAD eda3d4e`（topic-1 坐标基准 pin `6593a06`，topic-2 坐标基准 pin `dde0e1d`）。
语料：**167 行 / 158 个唯一 id**。

## 语料口径对账

行身份为 `(清单, id, 出现序号)`：每个 `### <ID>` 标题即一行。

| 清单 | 行数 | id 前缀构成 |
|---|---|---|
| topic1-A | 111 | AC 105、UD 6 |
| topic1-B | 15 | DF 9、UD 6 |
| topic2-A | 9 | FIX 8、OPX 1 |
| topic2-B | 32 | ARC 1、FIX 31 |
| **合计** | **167** | **唯一 id 158** |

两种口径不是同一个量，差值全部来自记账方式，不是漏读：

- **台账口径（本表采用）**：167 行 = 158 个唯一 id + 6 行跨清单重复登记（`UD-01`～`UD-06` 在 topic-1 A 与 B 各登记一次） + 3 行同 id 改判（`AC-01` / `AC-11` / `AC-38` 的「裁决 →」条目）。
- **计划期口径（160）**：把跨清单重复的 6 行 UD 剔除，且把 topic-2 A 记为 8 行（漏计 `FIX-006`）。
- 160 与 167 相差 7 = 6（重复登记行）+ 1（漏计 `FIX-006`）；语料全集无遗漏，由「解析器 vs 独立标题扫描」的双向相等断言保证。

## 词汇与读法

- `verdict_after` 沿用仓内六类词汇：`STILL_REAL` / `PARTIALLY_REAL` / `UNVERIFIABLE` /
  `NEVER_EXISTED` / `MOVED` / `FIXED_BY_COMMIT`。
- **`UNVERIFIABLE` 是弃权票，不是证伪票**：它记录「本轮拿不到判据」，不得读成「已排除」。
- **`NEVER_EXISTED` 需要结构性反证**（pin 态即无该路径 / 条款本已写明 / 工作树无输出行）。
- **`MOVED` 判的是「实体位置未变、finding 记的行号失效」**，因此仍在修复范围内，故 `MOVED` 与 `STILL_REAL` / `PARTIALLY_REAL` 同属「仍真」，不得配 `NO_ACTION`。
- `disposition` 由「桶 × 裁决」推导，不由复核者自创；`NO_ACTION` 只允许配非仍真裁决。

## 已知局限

- **结构化判据字段稀疏**：`criterion_command` 只在「`证据` 字段含可执行命令」的条目上非空（实测 19/167 行，测量点 HEAD `eda3d4e`），且该命令本身可能无效——`git show` 不做通配符展开，`git show HEAD:tests/*.py` 恒为空输出；台账以 `criterion_note` 逐条标注该命令是「输出为空 / 失败 / 输出非空」，**空输出不是「无发现」的证据**。
- **可复算性实际由散文承载**：真正的判据在每条的 `review_basis` 与 `review_note` 里。读者须照 `review_basis` 复算，**不得只取结构化字段**。
- 独立抽查（`evidence/spotcheck_report.md`，24 条跨 4 清单、覆盖全部 6 类裁决）已由未参与复核的读者仅凭台账内容复算，裁决 24/24 一致。

## 汇总

| 清单 | id | 位置 | 坐标状态 | 原裁决 | 新裁决 | 严重性 | 处置 |
|---|---|---|---|---|---|---|---|
| topic1-A | AC-01 | src/decompmoe/distance.py:24 → :24 | SAME_CONTENT | STILL_REAL | FIXED_BY_COMMIT | CRITICAL | NO_ACTION |
| topic1-A | AC-01（改判） | — | NO_COORDINATE | — | FIXED_BY_COMMIT | — | NO_ACTION |
| topic1-A | AC-02 | src/decompmoe | SAME_CONTENT | STILL_REAL | PARTIALLY_REAL | MAJOR | OPENSPEC_CHANGE |
| topic1-A | AC-03 | tests/test_beta.py:184 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | CRITICAL | NO_ACTION |
| topic1-A | AC-04 | openspec/specs/decompmoe-skeleton/spec.md:98 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | CRITICAL | NO_ACTION |
| topic1-A | AC-05 | tests/test_sphere.py:523 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | CRITICAL | NO_ACTION |
| topic1-A | AC-06 | src/decompmoe/sphere.py:67 → :147 | MOVED | FIXED_BY_COMMIT | FIXED_BY_COMMIT | MEDIUM | NO_ACTION |
| topic1-A | AC-07 | src/decompmoe/sphere.py:49 → :52 | MOVED | STILL_REAL | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-08 | src/decompmoe/sphere.py:197 → :338 | MOVED | STILL_REAL | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-09 | src/decompmoe/sphere.py:67 → :147 | MOVED | STILL_REAL | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-10 | tests/test_metrics.py:65 → :68 | MOVED | STILL_REAL | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-100 | openspec/changes/fix-review-findings-voronoi-precision-and-lineage/proposal.md:1 | FILE_GONE | PARTIALLY_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-101 | openspec/changes/2026-09-26-followup-spec-wording-bugs-after-precision-disclosure/tasks.md:33 | FILE_GONE | PARTIALLY_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-102 | openspec/changes/2026-09-29-fix-b13-b16-src-docstring-and-line-ref-drift/tasks.md:1 | FILE_GONE | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-11 | tests/test_extraction.py:283 → :329 | MOVED | STILL_REAL | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-11（改判） | — | NO_COORDINATE | — | FIXED_BY_COMMIT | — | NO_ACTION |
| topic1-A | AC-12 | tests/test_sphere.py:61 → :143 | MOVED | STILL_REAL | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-13 | tests/test_config.py:24 → :24 | SAME_CONTENT | STILL_REAL | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-14 | src/decompmoe/safeguards.py | SAME_CONTENT | STILL_REAL | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-15 | src/decompmoe/sphere.py:260 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-16 | src/decompmoe/sphere.py:197 → :338 | MOVED | STILL_REAL | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-17 | src/decompmoe/extraction.py:127 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-18 | tests/test_sphere.py:553 → :1092 | MOVED | STILL_REAL | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-19 | openspec/changes/archive/2026-09-29-fix-voronoi-angle-measurement-layer-semantics/tasks.md:64 → :64 | SAME_CONTENT | STILL_REAL | PARTIALLY_REAL | MAJOR | OPENSPEC_CHANGE |
| topic1-A | AC-20 | CLAUDE.md:45 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-21 | scripts/ | SAME_CONTENT | STILL_REAL | STILL_REAL | MAJOR | OPENSPEC_CHANGE |
| topic1-A | AC-22 | openspec/changes/2026-09-29-fix-b13-b16-src-docstring-and-line-ref-drift/.openspec.yaml:1 | FILE_GONE | STILL_REAL | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-23 | openspec/changes/2026-09-29-fix-b10-b11-b12-test-guard-fidelity/tasks.md:1 | ABSENT_UNREACHABLE | STILL_REAL | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-24 | scripts/lint_no_source_field_drift.py:104 → :119 | MOVED | STILL_REAL | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-25 | tests/test_loss.py:1 → :1 | SAME_CONTENT | STILL_REAL | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-26 | tests/test_loss.py:178 → :173 | MOVED | FIXED_BY_COMMIT | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-27 | openspec/specs/decompmoe-skeleton/spec.md:122 → :139 | MOVED | MOVED | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-28 | openspec/specs/decompmoe-skeleton/spec.md:98 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-29 | _final_report_full.md:1336 | ABSENT_UNREACHABLE | PARTIALLY_REAL | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-30 | src/decompmoe/extraction.py:90 → :98 | MOVED | FIXED_BY_COMMIT | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-31 | openspec/specs/governance/spec.md:13 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-32 | openspec/specs/wayfinder/spec.md:24 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-33 | src/decompmoe/metrics.py:73 → :79 | MOVED | STILL_REAL | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-34 | openspec/specs/wayfinder/spec.md:847 → :847 | SAME_CONTENT | MOVED | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-35 | openspec/specs/wayfinder/spec.md:575 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-36 | openspec/changes/fix-review-findings-voronoi-precision-and-lineage/proposal.md:66 | FILE_GONE | STILL_REAL | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic1-A | AC-37 | src/decompmoe/safeguards.py:34 → :42 | MOVED | STILL_REAL | STILL_REAL | MEDIUM | OPENSPEC_CHANGE |
| topic1-A | AC-38 | src/decompmoe/gating.py:30 → :30 | SAME_CONTENT | STILL_REAL | FIXED_BY_COMMIT | MEDIUM | NO_ACTION |
| topic1-A | AC-38（改判） | — | NO_COORDINATE | — | FIXED_BY_COMMIT | — | NO_ACTION |
| topic1-A | AC-39 | tests/test_extraction.py:327 → :408 | MOVED | STILL_REAL | STILL_REAL | MEDIUM | OPENSPEC_CHANGE |
| topic1-A | AC-40 | openspec/specs/decompmoe-skeleton/spec.md:98 | UNVERIFIABLE | STILL_REAL | STILL_REAL | MEDIUM | OPENSPEC_CHANGE |
| topic1-A | AC-41 | src/decompmoe/metrics.py:73 → :79 | MOVED | STILL_REAL | FIXED_BY_COMMIT | MEDIUM | NO_ACTION |
| topic1-A | AC-42 | src/decompmoe/sphere.py:73 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MEDIUM | NO_ACTION |
| topic1-A | AC-43 | src/decompmoe/safeguards.py:166 → :179 | MOVED | STILL_REAL | FIXED_BY_COMMIT | MEDIUM | NO_ACTION |
| topic1-A | AC-44 | src/decompmoe/loss.py:31 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MEDIUM | NO_ACTION |
| topic1-A | AC-45 | src/decompmoe/contracts.py:77 → :77 | SAME_CONTENT | STILL_REAL | FIXED_BY_COMMIT | MEDIUM | NO_ACTION |
| topic1-A | AC-46 | openspec/specs/decompmoe-skeleton/spec.md:455 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MEDIUM | NO_ACTION |
| topic1-A | AC-47 | tests/test_sphere.py:419 → :869 | MOVED | STILL_REAL | FIXED_BY_COMMIT | MEDIUM | NO_ACTION |
| topic1-A | AC-48 | tests/test_sphere.py:490 → :943 | MOVED | STILL_REAL | PARTIALLY_REAL | MEDIUM | OPENSPEC_CHANGE |
| topic1-A | AC-49 | CLAUDE.md:45 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MEDIUM | NO_ACTION |
| topic1-A | AC-50 | openspec/specs/wayfinder/spec.md:383 | UNVERIFIABLE | PARTIALLY_REAL | FIXED_BY_COMMIT | MEDIUM | NO_ACTION |
| topic1-A | AC-51 | tests/test_config.py:69 → :102 | MOVED | PARTIALLY_REAL | FIXED_BY_COMMIT | MEDIUM | NO_ACTION |
| topic1-A | AC-52 | openspec/specs/wayfinder/spec.md:382 → :382 | SAME_CONTENT | STILL_REAL | FIXED_BY_COMMIT | MEDIUM | NO_ACTION |
| topic1-A | AC-53 | openspec/specs/wayfinder/spec.md:251 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MEDIUM | NO_ACTION |
| topic1-A | AC-54 | openspec/specs/wayfinder/spec.md:183 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MEDIUM | NO_ACTION |
| topic1-A | AC-55 | openspec/specs/wayfinder/spec.md:879 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MEDIUM | NO_ACTION |
| topic1-A | AC-56 | src/decompmoe/schedule.py:186 → :254 | MOVED | PARTIALLY_REAL | FIXED_BY_COMMIT | MEDIUM | NO_ACTION |
| topic1-A | AC-57 | openspec/changes/fix-review-findings-voronoi-precision-and-lineage/tasks.md:19 | FILE_GONE | STILL_REAL | FIXED_BY_COMMIT | MEDIUM | NO_ACTION |
| topic1-A | AC-58 | openspec/specs/decompmoe-skeleton/spec.md:496 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MEDIUM | NO_ACTION |
| topic1-A | AC-59 | openspec/specs/decompmoe-skeleton/spec.md:242 → :264 | MOVED | MOVED | FIXED_BY_COMMIT | MEDIUM | NO_ACTION |
| topic1-A | AC-60 | tests/test_sphere.py:703 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-61 | tests/test_schedule.py:176 → :184 | MOVED | STILL_REAL | STILL_REAL | MINOR | OPENSPEC_CHANGE |
| topic1-A | AC-62 | openspec/specs/governance/spec.md:20 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-63 | openspec/specs/decompmoe-skeleton/spec.md:367 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-64 | src/decompmoe/sphere.py:276 → :528 | MOVED | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-65 | src/decompmoe/config.py:95 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-66 | src/decompmoe/schedule.py:147 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-67 | tests/test_safeguards.py:772 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-68 | src/decompmoe/metrics.py:166 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-69 | tests/test_extraction.py:356 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-70 | openspec/specs/decompmoe-skeleton/spec.md:240 → :240 | SAME_CONTENT | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-71 | openspec/specs/decompmoe-skeleton/spec.md:458 → :503 | MOVED | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-72 | src/decompmoe/sphere.py:234 → :461 | MOVED | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-73 | src/decompmoe/safeguards.py:57 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-74 | src/decompmoe/sphere.py:117 | UNVERIFIABLE | PARTIALLY_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-75 | src/decompmoe/extraction.py:36 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-76 | src/decompmoe/safeguards.py:208 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-77 | src/decompmoe/schedule.py:139 → :182 | MOVED | STILL_REAL | PARTIALLY_REAL | MINOR | OPENSPEC_CHANGE |
| topic1-A | AC-78 | src/decompmoe/__init__.py:21 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-79 | src/decompmoe/sphere.py:288 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-80 | scripts/lint_no_dead_defensive.py:1 → :1 | SAME_CONTENT | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-81 | scripts/lint_no_source_field_drift.py:75 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-82 | openspec/specs/wayfinder/spec.md:248 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-83 | openspec/specs/wayfinder/spec.md:251 | UNVERIFIABLE | STILL_REAL | PARTIALLY_REAL | MINOR | OPENSPEC_CHANGE |
| topic1-A | AC-84 | openspec/specs/wayfinder/spec.md:233 | UNVERIFIABLE | PARTIALLY_REAL | PARTIALLY_REAL | MINOR | OPENSPEC_CHANGE |
| topic1-A | AC-85 | openspec/specs/wayfinder/spec.md:435 → :459 | MOVED | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-86 | openspec/specs/wayfinder/spec.md:398 | UNVERIFIABLE | PARTIALLY_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-87 | openspec/specs/wayfinder/spec.md:414 | UNVERIFIABLE | PARTIALLY_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-88 | openspec/specs/wayfinder/spec.md:847 → :847 | SAME_CONTENT | STILL_REAL | PARTIALLY_REAL | MINOR | OPENSPEC_CHANGE |
| topic1-A | AC-89 | openspec/specs/wayfinder/spec.md:831 → :963 | MOVED | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-90 | openspec/specs/wayfinder/spec.md:24 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-91 | openspec/specs/wayfinder/spec.md:609 → :711 | MOVED | STILL_REAL | STILL_REAL | MINOR | OPENSPEC_CHANGE |
| topic1-A | AC-92 | openspec/specs/wayfinder/spec.md:429 | UNVERIFIABLE | MOVED | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-93 | wayfinder/map.md:54 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-94 | wayfinder/map.md:49 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-95 | wayfinder/map.md:71 | UNVERIFIABLE | PARTIALLY_REAL | PARTIALLY_REAL | MINOR | OPENSPEC_CHANGE |
| topic1-A | AC-96 | wayfinder/tickets/A3-2.md:45 | UNVERIFIABLE | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-97 | wayfinder/tickets/A6a-2.md:67 → :67 | SAME_CONTENT | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-98 | wayfinder/tickets/A6a-2.md:70 → :70 | SAME_CONTENT | PARTIALLY_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | AC-99 | wayfinder/tickets/A5-3.md:42 | UNVERIFIABLE | PARTIALLY_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-A | UD-01 | CLAUDE.md:51 → :48 | MOVED | STILL_REAL | STILL_REAL | MAJOR | USER_DECISION |
| topic1-A | UD-02 | CLAUDE.md:52 | UNVERIFIABLE | PARTIALLY_REAL | PARTIALLY_REAL | MAJOR | USER_DECISION |
| topic1-A | UD-03 | workflows/wf_fd517ac0-d53.json | ABSENT_UNREACHABLE | STILL_REAL | STILL_REAL | MAJOR | USER_DECISION |
| topic1-A | UD-04 | CLAUDE.md:51 → :48 | MOVED | STILL_REAL | STILL_REAL | MAJOR | USER_DECISION |
| topic1-A | UD-05 | src/decompmoe/schedule.py:171 → :239 | MOVED | PARTIALLY_REAL | PARTIALLY_REAL | MINOR | USER_DECISION |
| topic1-A | UD-06 | REVIEW-LEDGER.md | WORKTREE_PRESENT | STILL_REAL | STILL_REAL | MINOR | USER_DECISION |
| topic1-B | DF-01 | audit/mut1/metrics.py | ABSENT_UNREACHABLE | STILL_REAL | UNVERIFIABLE | MAJOR | NO_ACTION |
| topic1-B | DF-02 | C:/Users/LamKo/.claude/projects/D--myProject-DecompMoE/a553f54e-8635-46b2-a435-55d871698d88/audit/mut1 | ABSENT_UNREACHABLE | STILL_REAL | UNVERIFIABLE | MEDIUM | NO_ACTION |
| topic1-B | DF-03 | .../audit/mut4 | ABSENT_UNREACHABLE | STILL_REAL | UNVERIFIABLE | MEDIUM | NO_ACTION |
| topic1-B | DF-04 | .../audit/mut7 | ABSENT_UNREACHABLE | STILL_REAL | UNVERIFIABLE | MEDIUM | NO_ACTION |
| topic1-B | DF-05 | _final_report_full.md:1652 | ABSENT_UNREACHABLE | STILL_REAL | UNVERIFIABLE | MEDIUM | NO_ACTION |
| topic1-B | DF-06 | .../audit/_mut4_scripts | ABSENT_UNREACHABLE | STILL_REAL | UNVERIFIABLE | MINOR | NO_ACTION |
| topic1-B | DF-07 | CLAUDE.md:52 | UNVERIFIABLE | STILL_REAL | PARTIALLY_REAL | MINOR | DIRECT_FIX |
| topic1-B | DF-08 | openspec/specs/wayfinder/spec.md:382 → :382 | SAME_CONTENT | STILL_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-B | DF-09 | .gitignore:37 → :37 | SAME_CONTENT | PARTIALLY_REAL | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic1-B | UD-01 | CLAUDE.md:51 → :48 | MOVED | STILL_REAL | STILL_REAL | MAJOR | USER_DECISION |
| topic1-B | UD-02 | CLAUDE.md:52 | UNVERIFIABLE | PARTIALLY_REAL | PARTIALLY_REAL | MAJOR | USER_DECISION |
| topic1-B | UD-03 | workflows/wf_fd517ac0-d53.json | ABSENT_UNREACHABLE | STILL_REAL | STILL_REAL | MAJOR | USER_DECISION |
| topic1-B | UD-04 | CLAUDE.md:51 → :48 | MOVED | STILL_REAL | STILL_REAL | MAJOR | USER_DECISION |
| topic1-B | UD-05 | src/decompmoe/schedule.py:171 → :239 | MOVED | PARTIALLY_REAL | PARTIALLY_REAL | MINOR | USER_DECISION |
| topic1-B | UD-06 | REVIEW-LEDGER.md | UNVERIFIABLE | STILL_REAL | STILL_REAL | MINOR | USER_DECISION |
| topic2-A | FIX-001 | tests/ | SAME_CONTENT | — | FIXED_BY_COMMIT | CRITICAL | NO_ACTION |
| topic2-A | FIX-006 | src/decompmoe/metrics.py:152 → :159 | MOVED | — | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic2-A | FIX-007 | openspec/specs/wayfinder/spec.md:778 | UNVERIFIABLE | — | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic2-A | FIX-020 | openspec/specs/governance/spec.md | SAME_CONTENT | — | PARTIALLY_REAL | MAJOR | OPENSPEC_CHANGE |
| topic2-A | FIX-029 | tests/test_metrics.py | SAME_CONTENT | — | STILL_REAL | MAJOR | AUDIT_LEDGER |
| topic2-A | FIX-034 | openspec/specs/wayfinder/spec.md:263 → :267 | MOVED | — | NEVER_EXISTED | MINOR | NO_ACTION |
| topic2-A | FIX-041 | openspec/specs/governance/spec.md | SAME_CONTENT | — | STILL_REAL | MINOR | OPENSPEC_CHANGE |
| topic2-A | FIX-042 | openspec/specs/wayfinder/spec.md | SAME_CONTENT | — | STILL_REAL | MINOR | OPENSPEC_CHANGE |
| topic2-A | OPX-4 | .audit/gradual-review-2026-10-07/lists/direct-fixes.md | WORKTREE_PRESENT | — | PARTIALLY_REAL | MAJOR | OPENSPEC_CHANGE |
| topic2-B | ARC-002 | src/decompmoe/ | SAME_CONTENT | — | MOVED | MINOR | DIRECT_FIX |
| topic2-B | FIX-002 | tests/test_distance.py:50 → :50 | SAME_CONTENT | — | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic2-B | FIX-003 | tests/test_extraction.py:496 → :622 | MOVED | — | PARTIALLY_REAL | MAJOR | DIRECT_FIX |
| topic2-B | FIX-004 | src/decompmoe/extraction.py:171 | UNVERIFIABLE | — | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic2-B | FIX-005 | tests/test_extraction.py:616 → :794 | MOVED | — | PARTIALLY_REAL | MINOR | DIRECT_FIX |
| topic2-B | FIX-008 | scripts/lint_pointer_detector.py:345 | UNVERIFIABLE | — | FIXED_BY_COMMIT | CRITICAL | NO_ACTION |
| topic2-B | FIX-009 | scripts/pointer_scan.py:832 → :832 | SAME_CONTENT | — | FIXED_BY_COMMIT | CRITICAL | NO_ACTION |
| topic2-B | FIX-010 | scripts/lint_pointer_detector.py:322 → :328 | MOVED | — | PARTIALLY_REAL | MAJOR | DIRECT_FIX |
| topic2-B | FIX-012 | scripts/lint_no_dead_defensive.py:37 → :74 | MOVED | — | FIXED_BY_COMMIT | MAJOR | NO_ACTION |
| topic2-B | FIX-013 | scripts/lint_no_line_pointers.py | SAME_CONTENT | — | PARTIALLY_REAL | MAJOR | DIRECT_FIX |
| topic2-B | FIX-014 | scripts/run_gates.py:815 → :816 | MOVED | — | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic2-B | FIX-015 | openspec/changes/archive/2026-09-23-07-fix-spec-territory-seeding-phase-0/tasks.md | SAME_CONTENT | — | STILL_REAL | MAJOR | DIRECT_FIX |
| topic2-B | FIX-016 | src/decompmoe/metrics.py:73 | UNVERIFIABLE | — | FIXED_BY_COMMIT | MINOR | NO_ACTION |
| topic2-B | FIX-017 | src/decompmoe/schedule.py:131 | UNVERIFIABLE | — | STILL_REAL | MAJOR | DIRECT_FIX |
| topic2-B | FIX-018 | openspec/specs/wayfinder/spec.md:602 → :630 | MOVED | — | STILL_REAL | MAJOR | DIRECT_FIX |
| topic2-B | FIX-019 | src/decompmoe/viz.py:1 → :1 | SAME_CONTENT | — | STILL_REAL | MINOR | DIRECT_FIX |
| topic2-B | FIX-021 | openspec/changes/** | SAME_CONTENT | — | STILL_REAL | MAJOR | DIRECT_FIX |
| topic2-B | FIX-023 | wayfinder/tickets/A6b-1.md:35 → :35 | SAME_CONTENT | — | STILL_REAL | MAJOR | DIRECT_FIX |
| topic2-B | FIX-025 | src/decompmoe/metrics.py | SAME_CONTENT | — | PARTIALLY_REAL | MINOR | DIRECT_FIX |
| topic2-B | FIX-026 | tests/test_beta.py:131 → :133 | MOVED | — | STILL_REAL | MINOR | DIRECT_FIX |
| topic2-B | FIX-027 | .audit/README.md:11 → :11 | WORKTREE_PRESENT | — | STILL_REAL | MAJOR | AUDIT_LEDGER |
| topic2-B | FIX-028 | .audit/wayfinder-opsx-code-review/README.md:37 → :37 | WORKTREE_PRESENT | — | STILL_REAL | MAJOR | AUDIT_LEDGER |
| topic2-B | FIX-030 | wayfinder/map.md:67 → :67 | SAME_CONTENT | — | STILL_REAL | MAJOR | DIRECT_FIX |
| topic2-B | FIX-031 | openspec/changes/** | SAME_CONTENT | — | STILL_REAL | MAJOR | DIRECT_FIX |
| topic2-B | FIX-032 | openspec/changes/archive/** | SAME_CONTENT | — | STILL_REAL | MAJOR | DIRECT_FIX |
| topic2-B | FIX-035 | openspec/changes/2026-09-26-followup-spec-wording-bugs-after-precision-disclosure | WORKTREE_PRESENT | — | STILL_REAL | MINOR | DIRECT_FIX |
| topic2-B | FIX-036 | .audit/wayfinder-opsx-code-review/context/06-known-false-positives.md:15 → :15 | WORKTREE_PRESENT | — | STILL_REAL | MAJOR | AUDIT_LEDGER |
| topic2-B | FIX-038 | .audit/reviews/ | WORKTREE_PRESENT | — | STILL_REAL | MAJOR | AUDIT_LEDGER |
| topic2-B | FIX-040 | audit-verification/README.md | ABSENT_UNREACHABLE | — | STILL_REAL | MINOR | AUDIT_LEDGER |
| topic2-B | FIX-043 | tests/test_a3_contract_alignment.py:600 → :600 | SAME_CONTENT | — | STILL_REAL | MINOR | DIRECT_FIX |
| topic2-B | FIX-044 | wayfinder/map.md:54 → :54 | SAME_CONTENT | — | STILL_REAL | MINOR | DIRECT_FIX |
| topic2-B | FIX-045 | openspec/specs/decompmoe-skeleton/spec.md:491 | UNVERIFIABLE | — | STILL_REAL | MINOR | DIRECT_FIX |

## 逐条明细

### topic1-A | AC-01 | distance.logit 零守卫：变异体死于 autograd 崩溃而非数学断言

- **id**：`AC-01`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`CRITICAL` → **severity_after**：`CRITICAL`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/distance.py`，pin 行号 `24`，HEAD 行号 `24`
- **location_status_at_head**：`SAME_CONTENT` —— 被引行在 pin 与 HEAD 逐字相同
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`def logit(C: Tensor, c_i: Tensor, beta: float | Tensor) -> Tensor:`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`grep -n "distance.logit" tests/test_beta.py` 命中 L199/L218/L221/L250/L327 等；`sed -n '177,225p' tests/test_beta.py` 逐字见新断言；`git log --oneline 6593a06..HEAD | grep be4607f` 命中 `be4607f fix(tests): 补齐三处「spec 已声明、测试未兑现」的数值守护`。来源裁决=STILL_REAL（ledger-verdict-field），但实体已消解。
- **review_note**：原述「test_logit_range 与三条梯度测试全部内联 beta*(inner-1.0)、从不 import 被测原语」在 HEAD 不成立：test_logit_range 现直接调用 distance.logit，并加逐元素 `logits <= 1e-5` 与对跖/重合两端点可达性断言；「logit 原语零守卫」的缺陷实体已由 be4607f 消解。
- **evidence_digest**：`b84acd5d799b6488b00ed8e35b834a2fc3868724dcc146c8ea1cc5c8cf041bd7`

### topic1-A | AC-01 | 裁决 `STILL_REAL` → `CLOSED`（残项须限定）

- **id**：`AC-01`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`（本条为同 id 的改判行）
- **severity_before**：`—` → **severity_after**：`—`
- **verdict_before**：`—` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`—`，pin 行号 `None`，HEAD 行号 `None`
- **location_status_at_head**：`NO_COORDINATE` —— 条目未给出可解析的坐标
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '206,223p' tests/test_beta.py` 见 `logits <= 1e-5` 与 `logit(e1,-e1) ≈ -2β` 断言；修复 commit `be4607f`（`git log --oneline 6593a06..HEAD | grep be4607f`）。来源裁决=errata-headline「裁决 STILL_REAL → CLOSED（残项须限定）」。
- **review_note**：改判行：来源裁决实测为 `STILL_REAL → CLOSED`（工具按 headline 首 token 误读为 STILL_REAL）。errata 明确本条闭合的是「前向值域无判别力」，动作为把 test_logit_range 改为调用 distance.logit；该动作在 HEAD 成立，故判 FIXED_BY_COMMIT。
- **evidence_digest**：`3d02242bc45459cd4055e1d3669219115dbc7f6eab9cf2ec26e349da8cf571cd`

### topic1-A | AC-02 | 变异守护覆盖率：8 个数学不变量仅 12.5%–37.5% 被数学断言约束

- **id**：`AC-02`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`CRITICAL` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`PARTIALLY_REAL`
- **location_file**：`src/decompmoe`，pin 行号 `None`，HEAD 行号 `None`
- **location_status_at_head**：`SAME_CONTENT` —— 目录级/模块级定位，无有效行号
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`OPENSPEC_CHANGE`
- **review_basis**：判据：`grep -rn "metrics.UR" tests/` 命中 test_a3_contract_alignment.py L534/537/552 等；`sed -n '39,72p' tests/test_config.py` 见字段集精确相等断言；`grep -rn "torch.autograd.gradcheck" src tests` → 2 处调用点。比例本身无法复测（审计方的变异 harness 不在本仓），故不宣称具体比率。
- **review_note**：该覆盖率口径是 pin 态测量，其三个独立佐证在 HEAD 全部失效：UR 已有测试调用（test_a3_contract_alignment.py）、MVPConfig 字段集已有精确集合断言（test_config.py:39）、d_c≠16 已被 d_c∈{2,4,6,8,32} 覆盖；logit 值域/gradcheck/快路径禁令/UR 窗口均已补上原理级断言。残留仍成立但范围显著收窄：MC 采样数与种子常量零断言（AC-40）、1/(2·N_e) 参数化维度只在两点被守（AC-37）、STE 禁令仍只扫一个文件（AC-39）。故由 CRITICAL 降为 MAJOR。
- **evidence_digest**：`601d83edb07e9d54eb44add7d72ff9937326df82bfaf9df1de60ae86c883f427`

### topic1-A | AC-03 | logit 闭式与值域无原理级守卫，恒返回 0 变异体全绿

- **id**：`AC-03`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`CRITICAL` → **severity_after**：`CRITICAL`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`tests/test_beta.py`，pin 行号 `184`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '199,223p' tests/test_beta.py`（含 `assert distance.logit(e1, -e1, beta_val).item() == pytest.approx(-2 * beta_val, abs=1e-6)`）；`grep -rn "def test_logit_no_w_i" tests/` → tests/test_distance.py:54。
- **review_note**：「logit 闭式与值域无原理级守卫、恒返回 0 变异体全绿」在 HEAD 不成立：test_logit_range 直接调用 distance.logit 并断言对跖点 logit(e1,−e1) ≈ −2β（β=4 时为 −8），恒返回 0 的变异体必在该断言处变红；test_logit_no_w_i 仍作为结构守卫存在。
- **evidence_digest**：`af28b5b9e418a758d2ab7fea2a39f5799cf74b99a7c5f8ec4462886165ac10eb`

### topic1-A | AC-04 | req-6 的凹性错误数值无测试钉住，紧邻测试反而把同类伪零点硬钉为真值

- **id**：`AC-04`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`CRITICAL` → **severity_after**：`CRITICAL`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/decompmoe-skeleton/spec.md`，pin 行号 `98`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`grep -nE "82\.8|98\.1|179\.1" openspec/specs/decompmoe-skeleton/spec.md` → exit 1（0 命中）；`sed -n '120,131p' openspec/specs/decompmoe-skeleton/spec.md` 逐字见严格凸推导与 d_c=2 退化段。
- **review_note**：spec 的凹性错误数值已被改正：HEAD skeleton req-6 写明 G 在整个 (0, π/2) 上严格凸、G'' 在 (0, π) 的唯一零点是 π/2（光滑拐点而非分支端），并专列 d_c=2 的仿射退化情形；82.8/98.1/179.1 在该 spec 内零命中。
- **evidence_digest**：`edf55c9fe7923516ebb20e57c92a7323464e6897b62d28c7a08c0b440ebbd4a5`

### topic1-A | AC-05 | test_voronoi_angle_convexity_boundary 钉死求积伪影

- **id**：`AC-05`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`CRITICAL` → **severity_after**：`CRITICAL`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`tests/test_sphere.py`，pin 行号 `523`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git log --oneline -S "test_voronoi_angle_convexity_boundary" 6593a06..HEAD -- tests/test_sphere.py` → e50cc02（删除）；`grep -n "^def test_" tests/test_sphere.py` 无该函数；`sed -n '983,1010p' tests/test_sphere.py` 见解析闭式护栏。
- **review_note**：test_voronoi_angle_convexity_boundary 已被删除，取代它的是用解析闭式 _cap_area_d2_closed_form 断言 G''>0 的 test_voronoi_angle_precondition_is_area_below_half；81.3148/82.6036/83.7313 三个伪零点已成为「retired artefact」反向护栏，测试层不再把伪影钉为真值。
- **evidence_digest**：`30f2cc35926a9c1e6b8a3e2c54565364c0b9c104f5827d3f57e7eb139a37e03f`

### topic1-A | AC-06 | 裁决时点漂移：e50cc02 已切断环4→环6，环1/环2 未修

- **id**：`AC-06`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`FIXED_BY_COMMIT` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/sphere.py`，pin 行号 `67`，HEAD 行号 `147`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[147]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`def _betainc_regularized(x: float, a: float, b: float) -> float:`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '147,200p' src/decompmoe/sphere.py`（自适应规则 + HISTORY 数值逐字）；`git log --oneline 6593a06..HEAD | grep f6461d7` → `f6461d7 fix(a2-errata): correct the A-2 spec defects, then repair the math that correction broke`。
- **review_note**：裁决 FIXED_BY_COMMIT 在 HEAD 复核成立：_betainc_regularized 已改为自适应 8/16 点 Gauss–Legendre（按 _QUAD_RTOL 双阶一致），docstring HISTORY 段逐字保留 pin 态的 8.29e-07（6.633 ppm）与 x→1⁻ 的 1.57e-01，pin 与冻结 commit 的 5.239884e-2/7.870852e-2/1.158112e-1 跳变已不存在。
- **evidence_digest**：`300e820ce627e9a44e822ac8f7f10df5d50dcd370d0ea79448300198bcbdd6cf`

### topic1-A | AC-07 | 球面归一化零数值守卫：分母加 detach 全绿

- **id**：`AC-07`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/sphere.py`，pin 行号 `49`，HEAD 行号 `52`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[52]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`def spherical_l2_normalize(z: Tensor, eps: float = 1e-6) -> Tensor:`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`grep -rn "torch.autograd.gradcheck" src tests openspec/specs` → tests/test_beta.py:287、tests/test_extraction.py:400 两处调用点；`sed -n '371,402p' tests/test_extraction.py`；`grep -rn "detach" src/decompmoe/sphere.py` → 0 命中（实现侧无 detach）。
- **review_note**：「球面归一化分母加 .detach() 后全套 passed」在 HEAD 不成立：tests/test_extraction.py 新增 test_extract_C_gradcheck（float64、atol=1e-5），extract_C 的第 (2)/(4) 步经 spherical_l2_normalize，分母 detach 必在该用例处变红；gradcheck 调用点由 0 增至 2，spec 点名的 Scenario 有了执行者。
- **evidence_digest**：`d43b6b7f4e37ec8f02e6cc894862bb3e6827a0d6676ab7ac606d918aa1051c1b`

### topic1-A | AC-08 | canonical_voronoi_angle 偶然守卫：纯名字 grep

- **id**：`AC-08`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/sphere.py`，pin 行号 `197`，HEAD 行号 `338`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[338]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`def canonical_voronoi_angle(num_experts: int, signature_dim: int) -> float:`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '104,146p'` 与 `sed -n '216,311p' tests/test_sphere.py`；`sed -n '352,372p' src/decompmoe/sphere.py`（六宽度角度域偏差表）。
- **review_note**：「守卫的唯一信号是 assert '_VORONOI_MVP_TABLE' not in src 这条字面量扫描」已不成立：test_no_hardcoded_table_values 按 Scenario 规定形式 grep 四个 MVP 字面量，另有 test_canonical_voronoi_angle_has_no_constant_return_path 以 AST 三规则（R1 禁 (N_e,d_c) 形状容器、R2 单一 return 且值即二分调用、R3 调用闭包内禁常量键字典）独立于表名与表值封禁快路径；d_c≠16 亦已被 canonical_voronoi_angle 的 d_c∈{2,4,6,8,16,32} 实测偏差表覆盖。
- **evidence_digest**：`7a2cbebf17fc7b3e59140a6a3102e8707cb6cbbeafcc9cfea4c15229b4300f7f`

### topic1-A | AC-09 | 不完全 Beta 积分真守卫但只覆盖 2/13 点且阻碍正确化

- **id**：`AC-09`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/sphere.py`，pin 行号 `67`，HEAD 行号 `147`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[147]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`def _betainc_regularized(x: float, a: float, b: float) -> float:`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '1717,1800p' tests/test_sphere.py`（mpmath 基准、8 点扫描、1e-12/1e-14 与比值断言）；`grep -n "def test_betainc_error_uniform_toward_one" tests/test_sphere.py` → L1717。
- **review_note**：「只覆盖 2/13 点且阻碍正确化」两半均已消解：改用自适应求积后，test_betainc_error_uniform_toward_one 以 mpmath dps=50 为独立 oracle 扫 8 个角度点 + x→1 点 + MVP 点，断言全域 |abs|<1e-12、最坏 <1e-14，且 x→1/MVP 相对误差比 <10（「跃变」不得返回）；钉死伪零点的 test_voronoi_angle_convexity_boundary 已删，实现变正确不再被禁。
- **evidence_digest**：`db6481be78d1ff657f8cd96abf26d49aee87137814b71525a873dfaef6ab4cce`

### topic1-A | AC-10 | UR 闭式 W=100 窗口在 tests/ 下零调用零断言

- **id**：`AC-10`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`tests/test_metrics.py`，pin 行号 `65`，HEAD 行号 `68`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[68]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`assert {"L_sep", "R_H", "S_load", "UR"} == metrics.REALTIME`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '74,140p' src/decompmoe/metrics.py`；`sed -n '516,560p' tests/test_a3_contract_alignment.py`（含 `metrics.UR(hist) == metrics.UR(hist[-100:])` 断言）；`grep -rn "metrics.UR" tests/` 多处命中。
- **review_note**：「UR 闭式在 tests/ 下零调用零断言」已不成立：metrics.UR 实现 _UR_WINDOW_STEPS=100 的时间轴末窗语义，tests/test_a3_contract_alignment.py 专门断言 200 步历史与其末 100 步同值、且 (1/N_e)·Σ I[f_i>0] 的并集闭式被兑现。
- **evidence_digest**：`515068f987d8f239159d7e1cb9112d5891bea1ab42d519a6ebd691e04933a72f`

### topic1-A | AC-100 | fix-review-findings change 目录名无日期前缀

- **id**：`AC-100`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`PARTIALLY_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/changes/fix-review-findings-voronoi-precision-and-lineage/proposal.md`，pin 行号 `1`，HEAD 行号 `None`
- **location_status_at_head**：`FILE_GONE` —— 该路径在 pin 6593a06 受控、在 HEAD eda3d4e 的树中不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`ls -la openspec/changes/fix-review-findings-voronoi-precision-and-lineage/` → 仅 `.`/`..`；`git ls-files openspec/changes/fix-review-findings-voronoi-precision-and-lineage` → 0 命中。
- **review_note**：被引 change 的制品在 HEAD 已不存在：openspec/changes/fix-review-findings-voronoi-precision-and-lineage/ 现为空目录、无 proposal.md，命名偏离 YYYY-MM-DD 前缀惯例的实体随之消失。
- **evidence_digest**：`7f4c9c3747307ac2ffcc02355339747cc90f48a034d14a76377dc3447b714f72`

### topic1-A | AC-101 | followup change 的 task 勾选框账目漂移

- **id**：`AC-101`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`PARTIALLY_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/changes/2026-09-26-followup-spec-wording-bugs-after-precision-disclosure/tasks.md`，pin 行号 `33`，HEAD 行号 `None`
- **location_status_at_head**：`FILE_GONE` —— 该路径在 pin 6593a06 受控、在 HEAD eda3d4e 的树中不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`ls -la openspec/changes/2026-09-26-followup-spec-wording-bugs-after-precision-disclosure/` → 仅 `specs/`；`git ls-files` 该路径 → 0 命中；HEAD commits `0b9d768 docs(changes): 把两个空目录壳记为 documented noise`。
- **review_note**：被引 change 的 tasks.md 已不在 HEAD：该目录现只剩 2 个空的 specs/<capability>/ 壳，「13 个未勾选 task」与「与自身 skip_specs 声明矛盾」的勾选账目漂移实体已消失（空壳本身已被登记为 documented noise）。
- **evidence_digest**：`d7aeb1942dc13ef3cefb0f0322ec3ceb13d5e27f7f382a3c6c6327c38a88b086`

### topic1-A | AC-102 | b13-b16 change 24/24 完成且已落库但仍未 archive

- **id**：`AC-102`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/changes/2026-09-29-fix-b13-b16-src-docstring-and-line-ref-drift/tasks.md`，pin 行号 `1`，HEAD 行号 `None`
- **location_status_at_head**：`FILE_GONE` —— 该路径在 pin 6593a06 受控、在 HEAD eda3d4e 的树中不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`ls -d openspec/changes/archive/2026-09-29-fix-b13-b16-src-docstring-and-line-ref-drift` 命中；`git log --oneline 6593a06..HEAD | grep 315065e` → `315065e chore(opsx): archive B13/B14/B15 changes; restore B15 reverted by e50cc02`。
- **review_note**：b13-b16 change 已归档（openspec/changes/archive/2026-09-29-fix-b13-b16-src-docstring-and-line-ref-drift/），「24/24 完成且已落库却仍未 archive」的流程积压实体已消解。
- **evidence_digest**：`72de6164aa1ba2d3b1110d4db25789d96cb149c29b6907fdf062682f14cf8c10`

### topic1-A | AC-11 | extract_C 可微性只做功能检查，gradcheck 零调用

- **id**：`AC-11`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`tests/test_extraction.py`，pin 行号 `283`，HEAD 行号 `329`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[329]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`def test_full_differentiability() -> None:`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`grep -rn "torch.autograd.gradcheck" src tests` → 2 处（tests/test_beta.py:287、tests/test_extraction.py:400）；`sed -n '371,402p' tests/test_extraction.py`；`grep -n "gradcheck" openspec/specs/decompmoe-skeleton/spec.md` → L108 与 L169 两条 Scenario。
- **review_note**：「spec 点名 torch.autograd.gradcheck，仓库内 0 次调用」在 HEAD 不成立：tests/test_extraction.py::test_extract_C_gradcheck 与 tests/test_beta.py::test_gradcheck_logit_wrt_C 两处兑现 skeleton req-7/req-8 的 gradcheck Scenario，代理梯度实现不再能通过全套件。
- **evidence_digest**：`8a3b3db7e7069373f691baa4f69ade685eca99784992bf7ada1a74cdf375e19d`

### topic1-A | AC-11 | 裁决 `STILL_REAL` → `CLOSED`

- **id**：`AC-11`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`（本条为同 id 的改判行）
- **severity_before**：`—` → **severity_after**：`—`
- **verdict_before**：`—` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`—`，pin 行号 `None`，HEAD 行号 `None`
- **location_status_at_head**：`NO_COORDINATE` —— 条目未给出可解析的坐标
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`grep -rn "torch.autograd.gradcheck" src tests` → 2 处调用点；修复 commit `be4607f`（`git log --oneline 6593a06..HEAD | grep be4607f`）。来源裁决=errata-headline「裁决 STILL_REAL → CLOSED」。
- **review_note**：改判行：来源裁决实测为 `STILL_REAL → CLOSED`（工具按 headline 首 token 误读为 STILL_REAL）。errata 记录动作为新增 test_extract_C_gradcheck 与 test_gradcheck_logit_wrt_C 并把 gradcheck 调用点由 0 增至 2，该状态在 HEAD 成立，故判 FIXED_BY_COMMIT。
- **evidence_digest**：`c2b29d07767f7d360275d0f70cdd123d53da4fa14967233367c9e1cc199313f2`

### topic1-A | AC-12 | 禁硬编码表 Scenario 只 grep 标识符名不 grep 数值

- **id**：`AC-12`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`tests/test_sphere.py`，pin 行号 `61`，HEAD 行号 `143`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[143]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`assert "_VORONOI_MVP_TABLE" not in src, (`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '97,146p' tests/test_sphere.py`（_MVP_TABLE_VALUES 四元组 + 逐字面量断言）；spec 侧对应 Scenario「no hard-coded table values」见 openspec/specs/decompmoe-skeleton/spec.md。
- **review_note**：「Scenario 规定四个字面量 grep、实际测试 grep 符号名」已不成立：test_no_hardcoded_table_values 现按 Scenario 规定形式对 0.9076/0.4494/0.380/0.0971 做原文子串 grep，并保留 _VORONOI_MVP_TABLE 作为历史 tripwire；检查形式与执行者已一致。
- **evidence_digest**：`ba9737efb6e4dab58bc3729555297bb1fc29ae29b903b274b8a16c564a45f51f`

### topic1-A | AC-13 | MVPConfig 字段集契约零断言，加 beta_max 字段全绿

- **id**：`AC-13`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`tests/test_config.py`，pin 行号 `24`，HEAD 行号 `24`
- **location_status_at_head**：`SAME_CONTENT` —— 被引行在 pin 与 HEAD 逐字相同
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`def test_mvp_locked_constants() -> None:`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '39,72p' tests/test_config.py`（`names = {f.name for f in dataclasses.fields(config.MVPConfig)}` + 精确集合断言）；`grep -rn "dataclasses.fields" tests/` 另有 test_a3_contract_alignment.py:324。
- **review_note**：「MVPConfig 字段集契约零断言、加 beta_max 字段全绿」已不成立：test_mvp_field_set_is_exactly_the_geometric_constants_plus_beta_initial 用 dataclasses.fields(MVPConfig) 取全字段名并与 11 名字集合做精确相等断言，spec 禁止的 beta_max（以及 centroids）一旦加入即红。
- **evidence_digest**：`ed911616e34754bafd693b0021af9f70d7044ac8e24bddf17e20f548a67523c1`

### topic1-A | AC-14 | 测试只跑 Phase 1–4，暴露不了 Phase 0 范数矛盾

- **id**：`AC-14`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/safeguards.py`，pin 行号 `None`，HEAD 行号 `None`
- **location_status_at_head**：`SAME_CONTENT` —— 目录级/模块级定位，无有效行号
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '662,664p' openspec/specs/wayfinder/spec.md`（Phase scope 段）；`sed -n '462p' openspec/specs/decompmoe-skeleton/spec.md`；commits `1afac58`（narrow Req 23 to Phase 1-4）与 `557a54e`（make Phase 0 and mask obligations normative）。
- **review_note**：Phase 0 球面范数矛盾已在两份 peer spec 间消解：wayfinder req-23 的范数 MUST 已收窄为 Phase 1–4 并写明「This narrowing resolves a peer-spec contradiction」，skeleton req-18 接任 Phase 0 归一化义务并明文「the two MUSTs are no longer in conflict」。
- **evidence_digest**：`309547a6e7b507d8926160ddce490c6a47d9709416ede000ccf329f3f4bea234`

### topic1-A | AC-15 | sphere.py 凹凸性分区图错误，被中心差分测试钉死

- **id**：`AC-15`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/sphere.py`，pin 行号 `260`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '186,196p' src/decompmoe/sphere.py`（HISTORY 段逐字记 82.6036° 处 stencil 2.4567876 vs 真值 2.4567878，无符号变化）；`sed -n '475,495p' src/decompmoe/sphere.py`。
- **review_note**：voronoi_angle/_cap_area 的凹凸性分区图已按真实数学改写：HEAD docstring 明确「G''(θ)=(d_c−2)·sin^{d_c−3}θ·cosθ/B，G 的唯一拐点是 π/2」，并把 81.3148/82.6036/83.7313 记为 RETIRED 伪影；src 文档与 spec 不再陈述与真相源矛盾的数学事实。
- **evidence_digest**：`d8ac2005c6903de59e0ef405f1f4a36f2d909b68b7aba1b5e54ee40e21a66237`

### topic1-A | AC-16 | canonical_voronoi_angle 的精度免责声明挂在错误的界上

- **id**：`AC-16`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/sphere.py`，pin 行号 `197`，HEAD 行号 `338`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[338]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`def canonical_voronoi_angle(num_experts: int, signature_dim: int) -> float:`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '352,378p' src/decompmoe/sphere.py`（六宽度偏差表 + 「That warning no longer applies」）。
- **review_note**：「免责声明挂在不被违约的一侧」已不成立：HEAD canonical_voronoi_angle docstring 给出 d_c=2/4/6/8/16/32 六个宽度的角度域偏差（3.54e-14…6.10e-16），并声明该旧警告「no longer applies and MUST NOT be reintroduced without re-measuring」——偏差量级与方向均被覆盖。
- **evidence_digest**：`86f921b4cf6cdd93b9fca576164326277b5283e5e4d7eab3b6a5226209b4878c`

### topic1-A | AC-17 | CentroidDriver.step 的 mask=None 分支广播同一均值

- **id**：`AC-17`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/extraction.py`，pin 行号 `127`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '104,120p' src/decompmoe/extraction.py`（签名 + 「mask is a **required positional parameter**」注释）；commit `a97e3a7 fix(a3): clone-then-perturb resurrection, require per-expert mask`。
- **review_note**：CentroidDriver.step 的 mask 已由 `mask: Tensor | None = None` 改为必填位置参数 `mask: Tensor`（无默认值），缺 mask 即抛错；broadcast 同一均值的 territory-collapse 分支不再可达，spec 签名与实现一致。
- **evidence_digest**：`3808ca70921b39ef46b7d2f455c5fbde8a7379c1972efdc32e3bae511a3cba61`

### topic1-A | AC-18 | 反射分支测试声称守护该分支却通过

- **id**：`AC-18`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`tests/test_sphere.py`，pin 行号 `553`，HEAD 行号 `1092`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[1092]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`def test_voronoi_angle_reflected_cap_branch_n_e_2() -> None:`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '1092,1155p' tests/test_sphere.py`（spy on _cap_radius + `over` 断言 + `r > math.pi/2`）。
- **review_note**：反射分支测试现已真正执行该分支并被其钉住：断言 `_cap_area(π, d_c) ≈ 1.0`，构造使某 cell 面积 > 0.5 的夹具，并对 `_cap_radius` 打桩记录每次求逆，断言确实出现过面积 >0.5 且其半径 > π/2（原「通过但对量级跳变不敏感」的形态已不存在）。
- **evidence_digest**：`f9d270ce923eec90459f479854058e1816308392a9bc7f471bab8b53b8465ed0`

### topic1-A | AC-19 | archive 工具静默吞掉后继 Requirement 的 anchor

- **id**：`AC-19`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`PARTIALLY_REAL`
- **location_file**：`openspec/changes/archive/2026-09-29-fix-voronoi-angle-measurement-layer-semantics/tasks.md`，pin 行号 `64`，HEAD 行号 `64`
- **location_status_at_head**：`SAME_CONTENT` —— 被引行在 pin 与 HEAD 逐字相同
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`## G. Archive 吞 anchor 事故记录（本仓第三次）`
- **disposition**：`OPENSPEC_CHANGE`
- **review_basis**：判据：`sed -n '348,360p' scripts/run_gates.py`（anchor 吞掉机制仍存）与 `sed -n '521,545p'`（ledger 写入）；`openspec --version` → 1.14.3；`grep -n 'req-gov-10' openspec/specs/governance/spec.md` → L534；实测 `uv run python -c 'import run_gates; print(run_gates.check_anchor_coverage())'` → `[]`（23/15/36 anchor 全覆盖）。
- **review_note**：上游 openspec archive 吞 anchor 的机制在 HEAD 仍在（CLI 已到 1.14.3，scripts/run_gates.py 仍逐字记录「openspec archive drops the anchor of the Requirement following the one it rewrote」）；但「静默」这一半已闭合——仓库已有可执行的 anchor 账本（run_gates.py anchor-ledger --write|--verify）、check_anchor_coverage() 门禁，以及 CLAUDE.md §3③ 强制的「写账本→归档→比对→手术式补回→复测」流程（req-gov-10），被吞的 anchor 不可能再无声通过。
- **evidence_digest**：`803b2eb4f8cd9521e2bd1e072a5ff86375b3816de23a8ffac7e5932988b47810`

### topic1-A | AC-20 | CLAUDE.md §3 门禁清单对 anchor 事故全部返回 exit 0

- **id**：`AC-20`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`CLAUDE.md`，pin 行号 `45`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '805,818p' scripts/run_gates.py`（anchor coverage 分支，PASS 时打印 anchor 总数）；实测 `uv run python -c 'import run_gates as g; print(g.check_anchor_coverage())'` → `[]`，`anchor_ledger()` → decompmoe-skeleton=23 / governance=15 / wayfinder=36；`openspec/specs/governance/spec.md` L495 req-gov-8 记「通过与不知道不可混读」。
- **review_note**：「门禁清单对 anchor 事故全部返回 exit 0」已不成立：HEAD 的门禁入口 scripts/run_gates.py 内含 check_anchor_coverage()（逐 Requirement 核对 anchor 覆盖并报重复声明），与 --specs 那条不带 --strict 的路径区分开，锚点 100% 覆盖这一硬约束已有可执行形式。
- **evidence_digest**：`7f2e59bf3f2363b991caab27234a302af975f3d6e393e1cac721e741a58e5c74`

### topic1-A | AC-21 | 仓库无 CI 配置，scripts/ 即全部门禁面

- **id**：`AC-21`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`STILL_REAL`
- **location_file**：`scripts/`，pin 行号 `None`，HEAD 行号 `None`
- **location_status_at_head**：`SAME_CONTENT` —— 目录级/模块级定位，无有效行号
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`OPENSPEC_CHANGE`
- **review_basis**：判据：`ls -a .github` → No such file or directory；`ls .gitlab-ci.yml` → No such file or directory；`ls -a | grep -iE 'pre-commit|makefile|jenkins|travis|buildkite|drone|circleci'` → 0 命中；`find . -maxdepth 2 -name '*.yml'`（排除 openspec/.git）→ 0 命中。
- **review_note**：仓库在 HEAD 仍无任何 CI 配置：.github/ 不存在、.gitlab-ci.yml 不存在，根目录与两层子目录下除 openspec/config.yaml 外无任何 yml，亦无 pre-commit/Makefile 等钩子；门禁仍只能人工触发，anchor 吞掉与制品非法这类事故没有强制拦截点。
- **evidence_digest**：`dec1b33575861a55e2d0f2ba479b9a5fae22fd635b9d0b05c59923fcae414ef0`

### topic1-A | AC-22 | range 内两个 100% 完成的 change 是非法 OpenSpec 制品

- **id**：`AC-22`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/changes/2026-09-29-fix-b13-b16-src-docstring-and-line-ref-drift/.openspec.yaml`，pin 行号 `1`，HEAD 行号 `None`
- **location_status_at_head**：`FILE_GONE` —— 该路径在 pin 6593a06 受控、在 HEAD eda3d4e 的树中不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`ls -d openspec/changes/archive/2026-09-29-fix-b13-b16-src-docstring-and-line-ref-drift openspec/changes/archive/2026-09-29-fix-b15-test-loss-actual-embedding` → 两处均命中；`ls openspec/changes/` 现存未归档 change 仅 4 个。
- **review_note**：被引的两个 100% 完成 change 均已归档（b13-b16 与 b15-test-loss 现各在 openspec/changes/archive/ 下），「既无 specs/ delta 也无 skip_specs 标记、永远无法走完归档」的非法制品实体已消失。
- **evidence_digest**：`44749d8ea791776c1c451467ff0decf7b6f4c8c01ce3e0e4641401fd4475dda7`

### topic1-A | AC-23 | b10-b11-b12 change 全部完成但目录未跟踪、delta 未 sync

- **id**：`AC-23`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/changes/2026-09-29-fix-b10-b11-b12-test-guard-fidelity/tasks.md`，pin 行号 `1`，HEAD 行号 `None`
- **location_status_at_head**：`ABSENT_UNREACHABLE` —— 该路径从未纳入版本控制，且当前工作树（含审计根目录）中不可达
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`ls -d openspec/changes/archive/2026-09-29-fix-b10-b11-b12-test-guard-fidelity` 命中；`git ls-files` 该路径非空；commit `c0ec330 chore(opsx): archive b10-b11-b12 and voronoi-angle review findings`；`grep -n '1.1735 rad' openspec/specs/decompmoe-skeleton/spec.md` 命中 req-6 正文。
- **review_note**：b10-b11-b12 change 已归档为 openspec/changes/archive/2026-09-29-fix-b10-b11-b12-test-guard-fidelity/，目录已进入版本控制、其 delta 也已 sync 进主 spec——HEAD skeleton req-6 用 `≈ 1.1735 rad (≈ 67.24°)` 的 4dp 展示并由 `round(θ,4)==1.1735` 钉住，旧 `abs=1e-4` 表述已不存在。
- **evidence_digest**：`53876fe7a80a0b0392c1068b80ce0e0500d573015f1900c920302e346f4931f8`

### topic1-A | AC-24 | Source 反链 lint 的必需要子串只硬编码到目录前缀

- **id**：`AC-24`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`scripts/lint_no_source_field_drift.py`，pin 行号 `104`，HEAD 行号 `119`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[119]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`DEFAULT_REQUIRED_SUBSTRING = "wayfinder/tickets/"`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '119,150p' scripts/lint_no_source_field_drift.py`；实测 `python3 scripts/lint_no_source_field_drift.py` → `OK (3 file(s) scanned, no violations, 20 grandfathered absence(s))`，exit=0。
- **review_note**：lint 现强制反链指向具体票文件：REQUIRED_FORM_PATTERNS 把 `wayfinder/tickets/` 映射为 `wayfinder/tickets/[A-Za-z0-9]+-[0-9A-Za-z]+\.md`，裸目录形式与无 .md 后缀形式不再能与规范形式区分（脚本注释即以 AC-24 命名该规则）；未映射 capability 回落到同一严格票形式而非宽松前缀。
- **evidence_digest**：`f76c30d3f6a2a57305ef4b658d598df2c7c819cf106ac1e0abd9d80a32b303ec`

### topic1-A | AC-25 | 门禁运行期间工作树被并发写入，快照不可复现

- **id**：`AC-25`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`tests/test_loss.py`，pin 行号 `1`，HEAD 行号 `1`
- **location_status_at_head**：`SAME_CONTENT` —— 被引行在 pin 与 HEAD 逐字相同
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`"""Tests for `decompmoe.loss`: L_CE + α·L_lb + λ(t)·L_sep.`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '828,848p' scripts/run_gates.py`（after = worktree_snapshot() / moved / return EXIT_INVALID）；`grep -n 'req-gov-8' openspec/specs/governance/spec.md` → L495（Gate Result Must Be Reproducible）。
- **review_note**：「门禁结论无法复现」已不成立：run_gates.py 在运行前后各取一次工作树快照，差异时报 `GATE RESULT INVALID: worktree changed during run` 并返回 EXIT_INVALID(2)，与报红的 exit 1 严格区分，明文拒绝把它读成 pass。
- **evidence_digest**：`cf566ed96c2a64614131dc7e7c9d919e73e41bafdcfaddbac3cf1a5f12969de0`

### topic1-A | AC-26 | main45：镜像分歧后合并为 STILL_REAL 的先例

- **id**：`AC-26`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`FIXED_BY_COMMIT` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`tests/test_loss.py`，pin 行号 `178`，HEAD 行号 `173`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[173]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`f"actual={lam_start}; λ(26_000) should be 0 at the phase-3 ramp start"`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show 6593a06:tests/test_loss.py | grep -c "actual="` → 10；`git rev-parse 6593a06:tests/test_loss.py b272787:tests/test_loss.py` → 同为 6ddbdefbdbf8ccdec3eef345407a532140f31325；`git merge-base --is-ancestor 315065e HEAD` → exit 0；`grep -c "actual=" tests/test_loss.py` → 16。
- **review_note**：本条是「镜像分歧误合」的先例记录，来源三镜 verdict 一致为 FIXED_BY_COMMIT（fixingCommit=315065e），审计自身 [2026-10-03 复验] 已纠正该误合；HEAD 复核确认 pin 态 `actual=` 计数为 10、pin blob 与 b272787 blob 逐字节相同，且 315065e 是 HEAD 祖先，FIXED_BY_COMMIT 成立。
- **evidence_digest**：`0da87439a701bd552a32dd073eee1d37e2696499ebf0157f7afa5b9e3ce219f2`

### topic1-A | AC-27 | MOVED 的漂移源单一：33f7cc9 造成 +1/+13/+8

- **id**：`AC-27`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`MOVED` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/decompmoe-skeleton/spec.md`，pin 行号 `122`，HEAD 行号 `139`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[139]`
- **criterion_command**：`git diff -U0 7bf77af 6593a06`
- **criterion_note**：命令退出码 0，输出非空（150770 字符，见摘要）
- **criterion_exit**：`0`  ·  **criterion_output_digest**：`129659480830f61932247c7da173b5a5e3e15f54f9a9fe820776f6ec452c24a6`
- **criterion_output_excerpt**：`diff --git a/openspec/changes/2026-09-29-fix-b13-b16-src-docstring-and-line-ref-drift/.openspec.yaml b/openspec/changes/2026-09-29-fix-b13-b16-src-docstring-and-line-ref-drift/.openspec.yaml / new file mode 100644 / index 0000000..29382a2 / --- /dev/null / +++ b/openspec/changes/2026-09-29-fix-b13-b`
- **measured_at_head**：`#### Scenario: Realized measurement layer reproduces the canonical angle on an exactly equal-area tessellation`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`grep -cE "spec\.md[ :]*L[0-9]+" openspec/specs/*/spec.md` → 三份均 0；实测 `python3 scripts/lint_no_line_pointers.py` → `OK (39 file(s) scanned, 3 capability spec(s), no violations)`，exit=0；`git log --oneline -S 'req-36' 6593a06..HEAD -- openspec/specs/wayfinder/spec.md` → a1f0caa。
- **review_note**：「行号漂移成族失效」已消解：req-36 整段被移除、其四条保证迁至 req-20（新增 req-20-mci / req-20-source 块锚）与 governance req-gov-6，三份 spec 正文的行号字面量清零，并新增 scripts/lint_no_line_pointers.py 四类门禁（C1 行号引用 / C2 anchor 唯一与覆盖 / C3 正文内联 anchor / C4 引用可解析）逐类封堵复发。
- **evidence_digest**：`f1ed2a066165bca7528925a1aca95646a164e915bff911614f8c5a75bd25c169`

### topic1-A | AC-28 | 被推翻的先例：主控 COMMON 事实 #4 的口径需精确化

- **id**：`AC-28`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/decompmoe-skeleton/spec.md`，pin 行号 `98`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '120,131p' openspec/specs/decompmoe-skeleton/spec.md`（含「Scenario: d_c = 2 affine degeneration」整段）。
- **review_note**：COMMON 事实 #4 的口径已在 spec 中精确化：HEAD skeleton req-6 写明 G 在 (0, π/2) 严格凸、G''(π/2)=0 且 π/2 是光滑拐点而非分支端，并专列 d_c=2 的仿射退化情形（G''≡0、严格凸退化为恒等、Jensen 取等号、前置条件仅余 ∀i: A_i<0.5）。
- **evidence_digest**：`ab843221d8f797df1a8e4407dfb1837ec9b5142209ce39f72928de656e0be93e`

### topic1-A | AC-29 | 诚实的边界：D3 未能证明 Jensen 单向界本身

- **id**：`AC-29`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`PARTIALLY_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`_final_report_full.md`，pin 行号 `1336`，HEAD 行号 `None`
- **location_status_at_head**：`ABSENT_UNREACHABLE` —— 该路径从未纳入版本控制，且当前工作树（含审计根目录）中不可达
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '120,124p' openspec/specs/decompmoe-skeleton/spec.md`；`grep -rn "theta_conv" src tests openspec/specs` → 0 命中。
- **review_note**：「诚实边界」的可执行部分已闭合：HEAD skeleton req-6 给出正确的 Jensen 推导与正确前置条件（面积条件 ∀i: A_i<0.5，而非不存在的 theta_conv 阈值），并明写「The one-sided bound MUST therefore NOT be asserted unconditionally — beyond a hemisphere it is OBSERVED BEHAVIOUR, NOT A THEOREM」，与 D3 的边界表述一致。
- **evidence_digest**：`fb08e4f8d282906e29f5cc84d685b9a4dd438dc234c16c48ff0ad2da0530a344`

### topic1-A | AC-30 | gap0：结论成立但 finding 自身证据不可复用

- **id**：`AC-30`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`FIXED_BY_COMMIT` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/extraction.py`，pin 行号 `90`，HEAD 行号 `98`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[98]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`class CentroidDriver:`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '98,120p' src/decompmoe/extraction.py`（class CentroidDriver 与 step 签名）；`git log --oneline 6593a06..HEAD | grep a97e3a7` → `a97e3a7 fix(a3): clone-then-perturb resurrection, require per-expert mask, window UR`。
- **review_note**：来源裁决 FIXED_BY_COMMIT（修复 commit a97e3a7）在 HEAD 复核成立：CentroidDriver 类定义位于 src/decompmoe/extraction.py:98，step 的 mask 为必填位置参数、缺 mask 抛错，territory-collapse 的退化闭式分支已被消解；该条「结论保留、证据废弃」的记录已闭合。
- **evidence_digest**：`48861370eb22ad8cf8ce1b822eea30a6a57bfc8b4c536555f98832c938727482`

### topic1-A | AC-31 | UNVERIFIABLE 与 severity 的自指缺陷：治理规则的零守卫

- **id**：`AC-31`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/governance/spec.md`，pin 行号 `13`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '13p' openspec/specs/governance/spec.md`（obligation 1 理由与 [measured on pytest 9.1.1] 出处）；`sed -n '221,225p'`（C3 实例：rel 默认 None、abs 分支先返回）；实测 `python3 scripts/lint_no_implicit_relative_tolerance.py` → `OK (46 file(s) scanned, every comparison declares its relative term)`，exit=0。
- **review_note**：req-gov-1 的自指缺陷已消解：obligation 1 的规范理由已从（被证伪的）容差公式改为版本无关性，并逐字更正容差语义（pytest 9.1.1 上 `rel` 默认 None、`abs` 分支先于 max 返回，故容差恰为 abs）；req-gov-5 §4 的 C1/C2/C3 实例现在为真；数值比较纪律另有 req-gov-13/14/15/16 与 lint 机器封堵，治理「所有数值守卫」的规则不再零守卫。
- **evidence_digest**：`6cd2b930016f1892c1632811248cf2e62e83824a4c8668c6e210db7f1f009689`

### topic1-A | AC-32 | req-2 的 MUST 级标识符 territory_collapse 悬空

- **id**：`AC-32`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/wayfinder/spec.md`，pin 行号 `24`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '24p;36p;42p' openspec/specs/wayfinder/spec.md`；`grep -rn "territory_collapse" src/ tests/ --include=*.py` → 0 命中（与「声明为 deferred」一致）；commit `1afac58`。
- **review_note**：territory_collapse 已不再是悬空 MUST：wayfinder req-2 把它标为「deferred、非 MVP 级 MUST 级代码标识符」，紧邻的 deferred-contract Requirement 明写「the codebase MUST NOT be required to expose a territory_collapse symbol」，并由 Scenario 列出 6 个必须解析的 MUST 级标识符，spec 侧不再留悬空。
- **evidence_digest**：`f4032c49edc5af5006714c71fe4c1aaaa5c9fb899efc607cac6aef0764320354`

### topic1-A | AC-33 | req-20/req-22 的 UR 闭式 src 有实现而 tests 零调用

- **id**：`AC-33`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/metrics.py`，pin 行号 `73`，HEAD 行号 `79`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[79]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`def UR(f_per_expert_history) -> Tensor:`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`grep -rn "metrics.UR" tests/` → test_a3_contract_alignment.py L534/537/538/552/554/574 等多处；`sed -n '516,560p' tests/test_a3_contract_alignment.py`。
- **review_note**：「UR 闭式 src 有实现而 tests 零调用」已不成立：tests/test_a3_contract_alignment.py 直接调用 metrics.UR 断言 W=100 窗口语义与 (1/N_e)·Σ I[f_i>0] 闭式，src/test 两侧的缺口已闭合。
- **evidence_digest**：`7e46d304730342b653c3c002b3c0aab8418a56f0358146fee4304c2bc47dfa90`

### topic1-A | AC-34 | req-36 整段以行号指针钉真相源而多数已漂移

- **id**：`AC-34`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`MOVED` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/wayfinder/spec.md`，pin 行号 `847`，HEAD 行号 `847`
- **location_status_at_head**：`SAME_CONTENT` —— 被引行在 pin 与 HEAD 逐字相同
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`grep -n '<a id="req-' openspec/specs/wayfinder/spec.md` → 末位 req-34（L899），无 req-36；`git log --oneline -S 'req-36' 6593a06..HEAD -- openspec/specs/wayfinder/spec.md` → a1f0caa（commit message 逐字记「REMOVE req-36 (its Scenario titles carried line pointers…)」）；`python3 scripts/lint_no_line_pointers.py` exit=0。
- **review_note**：req-36 整段在 HEAD 已不存在（wayfinder spec 的 anchor 序列止于 req-34），其四条保证迁至 req-20（新增 req-20-mci / req-20-source 块锚）与 governance req-gov-6（Cross-Reference Anchor Contract），并新增 lint_no_line_pointers.py 门禁防止行号指针复发——「整段以行号指针钉真相源」的实体已消失。
- **evidence_digest**：`e25cb885daaf398802c4801a9d8b56b30ba83c50fb04c9556aa636c77fd33952`

### topic1-A | AC-35 | req-23 Phase 0 范数 MUST 与 req-18 冲突

- **id**：`AC-35`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/wayfinder/spec.md`，pin 行号 `575`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '662,664p' openspec/specs/wayfinder/spec.md`（Phase scope：Phase 0 explicitly excluded，并自陈该收窄正是为消解 peer-spec 矛盾）；`sed -n '462p' openspec/specs/decompmoe-skeleton/spec.md`。
- **review_note**：与 AC-14 同源：wayfinder req-23 的球面范数 MUST 已收窄为 Phase 1–4，skeleton req-18 接任 Phase 0 归一化义务并明文两条 MUST 不再冲突，因此「只在 Phase 0 被真正调用时才引爆」的雷已拆。
- **evidence_digest**：`4810623390c4c4e8e9be4f5f44718d93e751d05261f507ef95dca01a49b82931`

### topic1-A | AC-36 | fix-review-findings change 的悬空 delta 声明

- **id**：`AC-36`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/changes/fix-review-findings-voronoi-precision-and-lineage/proposal.md`，pin 行号 `66`，HEAD 行号 `None`
- **location_status_at_head**：`FILE_GONE` —— 该路径在 pin 6593a06 受控、在 HEAD eda3d4e 的树中不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`ls -la openspec/changes/fix-review-findings-voronoi-precision-and-lineage/` → 仅 `.`/`..`；`git ls-files openspec/changes/fix-review-findings-voronoi-precision-and-lineage` → 0 命中。
- **review_note**：被引 change 的 proposal.md 已不在 HEAD（目录为空），「声称 3 个 Modified Capability 却无 specs/ 目录」的悬空 delta 声明实体消失；wayfinder 层「主 spec 改动失去可追溯 delta 来源」的随之失效。
- **evidence_digest**：`b79e44034d6fb19fc65cc73a483c2b91765fa6383d9c2a19a7aa768575e82697`

### topic1-A | AC-37 | _dead_expert_threshold 部分真守卫：参数化维度无守护

- **id**：`AC-37`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`STILL_REAL`
- **location_file**：`src/decompmoe/safeguards.py`，pin 行号 `34`，HEAD 行号 `42`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[42]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`def _dead_expert_threshold(N_e: int) -> float:`
- **disposition**：`OPENSPEC_CHANGE`
- **review_basis**：判据：`grep -rn "_dead_expert_threshold(" tests/ --include=*.py` → 仅 N_e=16（tests/test_safeguards.py:823、:1037）与 N_e=64（:845）三处取值，无其它 N_e；`sed -n '42,45p' src/decompmoe/safeguards.py` → `return 1.0 / (2.0 * N_e)`；代入口径 `1/(2·round(sqrt(16))²)=1/32`、`1/(2·round(sqrt(64))²)=1/128`，与被守点同值。
- **review_note**：残留仍成立：_dead_expert_threshold 的 1/(2·N_e) 参数化依赖仍只被两个硬编码点断言（N_e=16、N_e=64），没有一般性守护——查表变异体 MUT3（按 N_e 查表）与 MUT4（1/(2·round(sqrt(N_e))²)）在 N_e=16 给 1/32、N_e=64 给 1/128，与真式同值，故仍能存活。实现本身正确，缺的是参数化维度的守护。
- **evidence_digest**：`4e72f1f2532f84164e1aa0189ef835bce390021590948fb021938a9a2914754a`

### topic1-A | AC-38 | local_softmax 真守卫但单线且归属错位

- **id**：`AC-38`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/gating.py`，pin 行号 `30`，HEAD 行号 `30`
- **location_status_at_head**：`SAME_CONTENT` —— 被引行在 pin 与 HEAD 逐字相同
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`def local_softmax(masked_logits: Tensor) -> Tensor:`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '53,88p' tests/test_gating.py`（`expected = torch.softmax(filled, dim=-1)` + `torch.allclose(p, expected, atol=1e-6)` 断言，并注明非活跃项须填 -inf 而非 0）。
- **review_note**：「守卫归属错位且为单线」已消解：test_partition_of_unity 现在把 local_softmax 与「仅在非 -inf 项上归一化的 softmax」闭式对账，常数 [0.5,0.5] 变异体在该用例内即红，不再依赖属于 Req 31 的 test_forward_formula_strictness。
- **evidence_digest**：`cf80eb90b3c589b8ef2b08f9865dae5cd4d7949c4b0c4004e2f20555fa301d7e`

### topic1-A | AC-38 | 裁决 `STILL_REAL` → `CLOSED`

- **id**：`AC-38`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`（本条为同 id 的改判行）
- **severity_before**：`—` → **severity_after**：`—`
- **verdict_before**：`—` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`—`，pin 行号 `None`，HEAD 行号 `None`
- **location_status_at_head**：`NO_COORDINATE` —— 条目未给出可解析的坐标
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '65,88p' tests/test_gating.py`（闭式交叉校验与 -inf 陷阱注释）；修复 commit `be4607f`（`git log --oneline 6593a06..HEAD | grep be4607f`）。来源裁决=errata-headline「裁决 STILL_REAL → CLOSED」。
- **review_note**：改判行：来源裁决实测为 `STILL_REAL → CLOSED`（工具按 headline 首 token 误读为 STILL_REAL）。errata 的动作即给 test_partition_of_unity 增加闭式交叉校验，修复 commit `be4607f`，HEAD 复验该交叉校验在位，故判 FIXED_BY_COMMIT。
- **evidence_digest**：`5fcea87ec71b9116028d86a11d960a84b0b810121eb72a5759517bc2bb3602fa`

### topic1-A | AC-39 | STE 禁令 grep 作用域只覆盖 extraction.py 一个文件

- **id**：`AC-39`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`STILL_REAL`
- **location_file**：`tests/test_extraction.py`，pin 行号 `327`，HEAD 行号 `408`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[408]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`src_path = Path(extraction.__file__)`
- **disposition**：`OPENSPEC_CHANGE`
- **review_basis**：判据：`grep -rn "StraightThroughEstimator\|straight_through" openspec/specs/*/spec.md tests/ --include=*.py --include=*.md` → spec 侧 1 处（skeleton req-15）、tests 侧仅 tests/test_extraction.py:410/413，无任何 src/decompmoe/ 全树 grep；`sed -n '406,416p' tests/test_extraction.py` 见 `src_path = Path(extraction.__file__)`。
- **review_note**：残留仍成立：spec req-15 仍写「NO occurrence of `StraightThroughEstimator` or `straight_through` in `src/decompmoe/`」，而执行者 tests/test_extraction.py::test_no_surrogate_in_codebase 仍只读 extraction.__file__ 一个文件，其余模块（gating.py 等）无覆盖，spec 措辞与执行范围仍不一致。（同处对 `.detach()` 的范围已按 req-18 收窄为 extract_C 本体，与本条所述 STE grep 作用域不是同一件事。）
- **evidence_digest**：`754865d0882816067839ada333e865647f533342c5d95a91a0f6f448e952d39f`

### topic1-A | AC-40 | MC 测量层的采样数与种子常量值零断言，只引用符号名

- **id**：`AC-40`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`STILL_REAL`
- **location_file**：`openspec/specs/decompmoe-skeleton/spec.md`，pin 行号 `98`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`OPENSPEC_CHANGE`
- **review_basis**：判据：`grep -rn "VORONOI_AREA_SAMPLES\|VORONOI_AREA_SEED" tests/ --include=*.py` → 6 处（tests/test_sphere.py L639/888/958 为 docstring，L1115/1117/1121 为符号引用），无值断言；变异命令（在 /tmp 副本上，不动仓库）`sed -i 's/^VORONOI_AREA_SEED = 20260929$/VORONOI_AREA_SEED = 12345/'` 与 `sed -i 's/^VORONOI_AREA_SAMPLES = 1_000_000$/VORONOI_AREA_SAMPLES = 100_000/'`，随后 `uv run pytest -o pythonpath=<副本>/src -q` → `713 passed, 1 skipped`（无失败）。
- **review_note**：残留仍成立且已用变异实测确认：tests/ 中 1_000_000 与 20260929 只出现在 docstring 与符号引用里，无任何 == 断言；把 VORONOI_AREA_SEED 改为 12345 且 VORONOI_AREA_SAMPLES 改为 100_000 后，全套件仍 713 passed / 1 skipped 全绿——「MC 容差断言静默换基准而无一失败」在 HEAD 逐字成立。
- **evidence_digest**：`bbcfd388fa30180c8b8c9835cb7303fa9d2befc28e4320ead962f0cfc89af1c3`

### topic1-A | AC-41 | UR 的 W=100 窗口与 R_H/S_load 滑窗语义未实现

- **id**：`AC-41`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/metrics.py`，pin 行号 `73`，HEAD 行号 `79`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[79]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`def UR(f_per_expert_history) -> Tensor:`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '76,140p' src/decompmoe/metrics.py`（_UR_WINDOW_STEPS=100、any_active 并集求值）；`sed -n '540,560p' openspec/specs/wayfinder/spec.md`（Scenario: UR window, axis semantics and closed form）；`sed -n '476,478p' openspec/specs/wayfinder/spec.md`（R_H/S_load 行）；`sed -n '516,560p' tests/test_a3_contract_alignment.py`。
- **review_note**：UR 窗口语义已实现并有 spec Scenario + 测试：metrics.UR 只取时间轴末 100 步，2-D 输入按 (T, N_e) 读、ndim≥3 显式拒绝，且按「窗口内并集」语义求值；R_H / S_load 的滑窗子项也已消解——HEAD req-20 指标表把 R_H 标为「Windowing deferred」、S_load 标为「Evaluated on a single step … never claimed one」，不再声明未实现的滑窗。
- **evidence_digest**：`9f253178606a5912d990c46ce574c2568ec015a852277c64eab11512b7ca87a9`

### topic1-A | AC-42 | 不完全 Beta 积分 docstring 未披露 x→1 的误差跃变

- **id**：`AC-42`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/sphere.py`，pin 行号 `73`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '147,186p' src/decompmoe/sphere.py`（ACCURACY 表 + ⚠️ HISTORY 段）；`sed -n '1717,1730p' tests/test_sphere.py`（test_betainc_error_uniform_toward_one 的 8 点扫描）。
- **review_note**：「docstring 只披露 MVP 点、未披露 x→1 误差跃变」已不成立：HEAD _betainc_regularized 给出全域误差表（θ=60°/82.6036°/89.999°/89.99999° 的绝对误差均在 1e-16 量级），并以 HISTORY 段逐字记录 pin 态的 8.29e-07 → 1.57e-01 跃变，同时声明调用方可依赖全域 1e-12 绝对界；跃变本身亦已不存在。
- **evidence_digest**：`eb7953477a15d791b6ca0595b10747e2f5d3c8b56451383c046dfba8e8c5ee1c`

### topic1-A | AC-43 | resurrect_expert 返回裸 ε 而非克隆后扰动，破坏球面归一不变量

- **id**：`AC-43`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/safeguards.py`，pin 行号 `166`，HEAD 行号 `179`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[179]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`return torch.randn(dim) * eps_std`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '201,245p' src/decompmoe/safeguards.py`（docstring 明写 `c_perturbed = spherical_l2_normalize(c_centroids[j_star] + ε)` 与 clone source = row j_star）；commit `a97e3a7 fix(a3): clone-then-perturb resurrection`。
- **review_note**：resurrect_expert 已改为克隆后扰动：返回 c_perturbed = spherical_l2_normalize(c_centroids[j_star] + ε)，克隆源是供体行 j_star，输出在单位球面上——「返回裸 ε、落在近似均匀随机方向、破坏球面归一不变量」的偏离已消解。
- **evidence_digest**：`0cecce00e0e923ae15f45a0922226ef7e31df238b2f2fc432a0db674a0500c30`

### topic1-A | AC-44 | loss.py 硬编码 100K 边界与 total_steps API 静默错位

- **id**：`AC-44`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/loss.py`，pin 行号 `31`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show 6593a06:src/decompmoe/loss.py | sed -n '31p'` → `_PHASE_BOUNDS: Final[tuple[int, ...]] = (1_000, 6_000, 26_000, 56_000, 100_000)`；HEAD `sed -n '58,70p;136p' src/decompmoe/loss.py` → `bounds = phase_boundaries(total_steps)` 与 `lam = _lambda_at(phase, step, total_steps)`；`grep -rn "total_steps" src/decompmoe/loss.py` → 4 处透传。
- **review_note**：loss.py 已不再硬编码 100K 边界：pin 的 _PHASE_BOUNDS 常量被 schedule.phase_boundaries(total_steps) 取代，_lambda_at 与 total_loss 把 total_steps 一路透传，phase_id/phase_beta_max 与 λ(t) 在非 100K 运行时不再静默错位。
- **evidence_digest**：`cec063539901651c13de80a4b766551d6d91a2a6280dc6c67499d68fc95e7c1e`

### topic1-A | AC-45 | req-2 映射表中 territory_collapse 在 src 零出现

- **id**：`AC-45`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/contracts.py`，pin 行号 `77`，HEAD 行号 `77`
- **location_status_at_head**：`SAME_CONTENT` —— 被引行在 pin 与 HEAD 逐字相同
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`class TerritoryHolder(Protocol):`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '24p;36p;42p' openspec/specs/wayfinder/spec.md`；`grep -rn "territory_collapse" src/ tests/ --include=*.py` → 0 命中（与声明的 deferred 状态一致）。
- **review_note**：与 AC-32 同源：territory_collapse 已获显式 deferral 标注（req-2 明写它不是 MVP 级 MUST 级标识符，专门 Requirement 声明 codebase MUST NOT be required to expose it 并把它列为 spec-only），不再是「既无实现也无 deferral 标注」的悬空标识符。
- **evidence_digest**：`96c4d4032cb5c5b9f839e58b44816493e700628879f4312450f2b7343820f13f`

### topic1-A | AC-46 | spec 声称球面归一化输出 exact 等于 1，59% 不满足

- **id**：`AC-46`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/decompmoe-skeleton/spec.md`，pin 行号 `455`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '492,501p' openspec/specs/decompmoe-skeleton/spec.md`（req-19 正文与 Scenario）；`grep -n "def test_spherical_l2_normalize_residual_dimension_dependent_bound" tests/test_sphere.py` → L1825。
- **review_note**：spec 声称球面归一化输出 pow(2).sum(-1) == 1.0 exactly 已改为维度相关界：HEAD skeleton req-19 写 `|pow(2).sum(-1) − 1.0| ≤ d_c·eps`，明写「the exact == 1.0 equality holds only in exact real arithmetic」「本 Scenario MUST NOT be restated as a bare ==」，并由测试在 dim∈{8,16,32,128,512,1024,4096,16384}、float64/float32 双向守护。
- **evidence_digest**：`a51e83c6308bd088dcef7af94ada96ea9bbee1b9e5b3af2d531acb3cf1f0e60c`

### topic1-A | AC-47 | equal_area_witness 测试用被测实现自身作为参考做校准

- **id**：`AC-47`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`tests/test_sphere.py`，pin 行号 `419`，HEAD 行号 `869`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[869]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`def test_voronoi_angle_equal_area_witness_equal_area_configurations() -> None:`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '1717,1800p' tests/test_sphere.py`（mpmath.betainc(...,0,x,regularized=True) 真值对比）；`sed -n '869,910p' tests/test_sphere.py`（容差 `_VORONOI_MC_WITNESS_TOL_DEG = 13.7 × _VORONOI_MC_5SIGMA_DEG`）。
- **review_note**：自指盲区已闭合：_betainc_regularized 现在有 mpmath dps=50 的独立 oracle（test_betainc_error_uniform_toward_one），对任何常数缩放按构造不可见的性质被 mpmath 真值直接杀掉；等面积 witness 也对 canonical_voronoi_angle 与 62.5444 字面量对账，且容差由估计器自身 5σ 派生，而非对自身输出标定。
- **evidence_digest**：`a5d505545731cf12c5b9d03386c24dce3a507be45a06618589ab2c244e968af6`

### topic1-A | AC-48 | test_voronoi_angle_one_sided_gap 把单向性降格为方向检查

- **id**：`AC-48`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`PARTIALLY_REAL`
- **location_file**：`tests/test_sphere.py`，pin 行号 `490`，HEAD 行号 `943`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[943]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`def test_voronoi_angle_one_sided_gap() -> None:`
- **disposition**：`OPENSPEC_CHANGE`
- **review_basis**：判据：`grep -rn "theta_conv" src tests openspec/specs` → 0 命中；`sed -n '943,982p' tests/test_sphere.py`（唯一断言为 `assert gap_deg >= 0.0`，docstring 自陈「guarded here as a direction check」）。
- **review_note**：「被不存在的 theta_conv(d_c) 阈值门控」这一半已不成立（HEAD 全仓 theta_conv 零命中，门控改为面积条件 ∀i: A_i<0.5，由 test_voronoi_angle_precondition_is_area_below_half 以解析闭式守护）；但「单向性在测试层只有方向约束、无幅度约束」这一半仍成立——test_voronoi_angle_one_sided_gap 至今只断言 gap_deg >= 0.0，未对幅度设任何界。
- **evidence_digest**：`f6880dcba74adb9077ed46d76ba01bdd21b78213d584e7418f347fae4ddae9b4`

### topic1-A | AC-49 | §3 门禁清单不含 openspec validate <change> --strict

- **id**：`AC-49`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`CLAUDE.md`，pin 行号 `45`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '793,806p' scripts/run_gates.py`（change 级 strict validate 分支）；`sed -n '10,26p' scripts/run_gates.py`（模块 docstring 逐字记 AC-49 与「+ strict-validate that change」）。
- **review_note**：门禁清单已含 change 级严格校验：HEAD 的 scripts/run_gates.py --change <name> 会执行 `openspec validate <name> --type change --strict`（与故意不带 --strict 的 --specs 那条路径明确区分，脚本 docstring 即以 AC-49 命名此缺口），无 delta 且无 skip_specs 的非法制品不再能走到 100% 完成。
- **evidence_digest**：`dbace20f0804030dad4ff03c64ef5dbb42146945f3097717a83ec445b76ede37`

### topic1-A | AC-50 | main42 的「结论反转」被驳回，定级由 MAJOR 降为 MEDIUM

- **id**：`AC-50`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`PARTIALLY_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/wayfinder/spec.md`，pin 行号 `383`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '454p' openspec/specs/wayfinder/spec.md`（Cross-req consistency note 全段，含 `288 / 66_048 ≈ 0.436%` 与 active-core 分母复算）。
- **review_note**：「结论反转被驳回」的准确理由已被写进 spec：HEAD wayfinder req-20 的跨 Req 一致性注记明写 `288 / 66_048 ≈ 0.436%` 是相对 FLOPs_Routing 的比值、不是 allowance 的度量，而 0.3% allowance 以 active-core 分母计（`66_336 / 33_554_432 ≈ 0.1977% ≤ 0.3%` 仍成立）——即「量纲错配」这一真理由已固化进真相源。
- **evidence_digest**：`f7666b171f76515141fa1e0c81e2e1a096ae86346f6e8354f657133dee8e52d8`

### topic1-A | AC-51 | main21/main22 的 violates 归因被三镜一致驳回

- **id**：`AC-51`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`PARTIALLY_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`tests/test_config.py`，pin 行号 `69`，HEAD 行号 `102`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[102]`
- **criterion_command**：`grep -rn 0.0476 src tests`
- **criterion_note**：命令退出码 0，输出非空（103 字符，见摘要）
- **criterion_exit**：`0`  ·  **criterion_output_digest**：`249202e641d12560e9d32e9f19d59d21ec792b3e44398998623a70de583fa83c`
- **criterion_output_excerpt**：`tests/test_schedule.py:135:    `WB = 0.0476` and a `> 2.0` severe-clustering threshold; neither appears`
- **measured_at_head**：`assert router_per_layer == 32_896, f"actual={router_per_layer}"`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '381p' openspec/specs/wayfinder/spec.md`（Deferral note (Layer 2) 全段）；判据命令 `grep -rn 0.0476 src tests` → 唯一命中 tests/test_schedule.py:135 的 docstring（该 docstring 正是在声明「neither appears」），src/ 0 命中；`sed -n '102p' tests/test_config.py` → `assert router_per_layer == 32_896`。
- **review_note**：「残留缺陷在 spec 措辞层」已消解：HEAD wayfinder req-17 的 Layer 2 有显式「Deferral note」，写明 WB = 0.0476 与 > 2.0 阈值仅为 advisory、MVP 未实现、且不以可执行字面量出现在 src/ 与 tests/；main22 的中心断言 router_per_layer == 32_896 仍是裸 ==。两条 finding 的 violates 归因错误与残留 spec 措辞问题都已落地。
- **evidence_digest**：`549a520b8fac4d750fc63401e980a913a6b5daadb3f10cb74d7bd2b7c0db94e4`

### topic1-A | AC-52 | req-17 闭式漏算第 (3) 步 128 MACs

- **id**：`AC-52`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/wayfinder/spec.md`，pin 行号 `382`，HEAD 行号 `382`
- **location_status_at_head**：`SAME_CONTENT` —— 被引行在 pin 与 HEAD 逐字相同
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '405p' openspec/specs/wayfinder/spec.md`；`sed -n '174p' openspec/specs/decompmoe-skeleton/spec.md`；`grep -n "33_040\|66_080" openspec/specs/*/spec.md` → 仅 wayfinder req-17 作为「已更正的旧值」出现。
- **review_note**：req-17 的 MAC 闭式已改正：HEAD wayfinder req-17 正文写 `33_168 MACs = 66_336 FLOPs`（~1.22%），并逐字记录旧值 33_040 MACs = 66_080 FLOPs / ~0.83% 漏算第 (3) 步 cross-head mean；skeleton req-7 的 Scenario 同步为四项闭式 32_896+128+128+16 = 33_168，spec 与自身正文不再互斥。
- **evidence_digest**：`a2cd54dac169970acf098bc8a9f04219087262f190a029fd495b318c5590f051`

### topic1-A | AC-53 | req-11 的 W^O 排除清单与同段 4·d_model² 闭式互斥

- **id**：`AC-53`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/wayfinder/spec.md`，pin 行号 `251`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`sed -n '273p' openspec/specs/wayfinder/spec.md`（assumption 4 全句与排除情形的数值反证）。
- **review_note**：req-11 的 W^O 排除句已消解：HEAD assumption 4 明写「W^O is NOT excluded: it is included in P_attn/layer = 4 · d_model² (Q/K/V/O)」，并给出反证（若排除则 448_135_680，与闭式 452_329_984 相差 4_194_304 参数 / 0.9273%）；同款句子在 skeleton spec 中亦已更正，三者不再可能同时为真。
- **evidence_digest**：`5034f89ed72671264381a2a57ea975e50e07c93b910c9c11b7b48b002665c75d`

### topic1-A | AC-54 | 三处「Req 10」反链指向已被改写的 Requirement

- **id**：`AC-54`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/wayfinder/spec.md`，pin 行号 `183`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`grep -rn "Req 10" openspec/specs/*/spec.md` → 0 命中；`git show 6593a06:openspec/specs/wayfinder/spec.md | grep -n "Req 10"` → 2 处（L183 Mixtral 记账、L719 前向公式），现均为 Req 21；`sed -n '205p;844p' openspec/specs/wayfinder/spec.md`。
- **review_note**：「三处『Req 10』反链指向已被改写的 Requirement」已消解：HEAD 三份 spec 中 `Req 10` 字面量零命中，pin 态 wayfinder 的两处（Mixtral 记账保证、前向公式）已改指 Req 21 No Shared Expert，skeleton 的第三处同步更正，不再存在「形式引用指向已改写 Requirement」的失效模式。
- **evidence_digest**：`622576c26dce05dd150a454f9e1d3ad159ecd7c3231aade7e9192530602a4686`

### topic1-A | AC-55 | req-36 逐字引用 ticket A8-2 与 ticket 实际不符

- **id**：`AC-55`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/wayfinder/spec.md`，pin 行号 `879`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:openspec/specs/wayfinder/spec.md | grep -n 'req-20 L'` → 0 命中；`git show HEAD:wayfinder/tickets/A8-2.md | grep -n 'req-20 L'` → 0 命中；`git log --oneline -S 'spec req-20 L413' 6593a06..HEAD -- openspec/specs/wayfinder/spec.md` → a1f0caa；`-S 'spec req-20 L453' -- wayfinder/tickets/A8-2.md` → 8de4124。来源裁决=STILL_REAL（ledger-verdict-field），但缺陷实体已被 commit 消解。
- **review_note**：spec 逐字误引 ticket A8-2 的「spec req-20 L413」与 ticket 侧的「spec req-20 L453」这组行号引用在 HEAD 双双清零：wayfinder spec 与 A8-2 ticket 中 `req-20 L` 均 0 命中，MCI 行改用 `<a id="req-20-mci"></a>` anchor。
- **evidence_digest**：`5ce4c2477993b679b146eec69384fe1cdd1753214871504713bff2e6109389c0`

### topic1-A | AC-56 | req-15/16 Layer 2 的 WB 与阈值零实现

- **id**：`AC-56`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`PARTIALLY_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/schedule.py`，pin 行号 `186`，HEAD 行号 `254`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[254]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`def advisory_signals(`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:openspec/specs/wayfinder/spec.md | sed -n '381p'` 见「**Deferral note (Layer 2):**」；`git grep -n 'test_advisory_signals_read_only' HEAD -- tests` → tests/test_schedule.py:123；`git show HEAD:src/decompmoe/schedule.py | sed -n '254,266p'` 见 advisory_signals 仍为纯透传；`git log --oneline -S 'Deferral note (Layer 2)' 6593a06..HEAD -- openspec/specs/wayfinder/spec.md` → 1afac58。来源裁决=PARTIALLY_REAL（ledger-verdict-field）。
- **review_note**：WB = 0.0476 与 > 2.0 阈值在 HEAD 仍未实现（advisory_signals 仍是纯透传 dict），但条目自陈的残余缺口——spec 正文无任何 deferral 标注、读者无法区分「有意不做」与「漏做」——已闭合：req-15 正文写入 Deferral note (Layer 2) 并由 tests 登记该移交项。
- **evidence_digest**：`08030e64534d38f17822b4b64e91303e036f822cf837165ac94992968f764317`

### topic1-A | AC-57 | change 的 task 勾选声称已完成但对应编辑从未落库

- **id**：`AC-57`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/changes/fix-review-findings-voronoi-precision-and-lineage/tasks.md`，pin 行号 `19`，HEAD 行号 `None`
- **location_status_at_head**：`FILE_GONE` —— 该路径在 pin 6593a06 受控、在 HEAD eda3d4e 的树中不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git ls-tree -r --name-only HEAD | grep -c fix-review-findings-voronoi-precision-and-lineage` → 0；`git show 6593a06:openspec/changes/fix-review-findings-voronoi-precision-and-lineage/tasks.md | sed -n '19p'` 见 pin 态的 `[x] 1.4.3`；`git show HEAD:wayfinder/tickets/A4-1.md | sed -n '59p'` 见已改写；`git log --oneline --diff-filter=D -- 'openspec/changes/fix-review-findings-voronoi-precision-and-lineage/*'` → 628d5c5；A4-1.md 的实际编辑 → 8de4124。来源裁决=STILL_REAL（ledger-verdict-field），但实体已随目录删除并被声称的编辑落库而消解。
- **review_note**：「change claims completion it never performed」在 HEAD 不成立：change 目录 fix-review-findings-voronoi-precision-and-lineage 已被删除，且它声称的编辑确实落库——wayfinder/tickets/A4-1.md:59 现为 `superseded by spec req-7 ... (#req-7)`（指针形式比原计划的「req-7 L130」更稳）。
- **evidence_digest**：`287254e896e9fee7e4945f7843d6ce67e58185f31a25fe791dd5e378ccbf1eb5`

### topic1-A | AC-58 | a036a15 只落了 B14 的 src 半边，spec 半边滞留

- **id**：`AC-58`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/decompmoe-skeleton/spec.md`，pin 行号 `496`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:openspec/specs/decompmoe-skeleton/spec.md | grep -n 'req-7 L'` → 0 命中；`sed -n '550p;575p'` 逐字见 `(#req-7)`；`git show 6593a06:openspec/specs/decompmoe-skeleton/spec.md | sed -n '496p;521p'` 见 pin 态旧指针；`git log --oneline -S 'req-7 L122' 6593a06..HEAD -- openspec/specs/decompmoe-skeleton/spec.md` → 315065e。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：B14 的 spec 半边已落地：skeleton 逐字引用的「wayfinder req-7 L122 / L115」在 HEAD 清零，改为 `wayfinder Req 7 ... (#req-7)` anchor 与 `per wayfinder #req-7 Sigmoid 闭式`，src 半边与 spec 半边现已一致。
- **evidence_digest**：`e939f7eb64c359d5d30af78819eef23e49b1d83b7266bd11858ccba3e61c2de6`

### topic1-A | AC-59 | skeleton L242 引 wayfinder L249 实为 L315

- **id**：`AC-59`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`MOVED` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/decompmoe-skeleton/spec.md`，pin 行号 `242`，HEAD 行号 `264`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[264]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`- **WHEN** `c_centroids ∈ R^{N_e × d_c}` is on the unit sphere AND forms an orthogonal basis (e.g. `c = I_d` truncated to `N_e` rows when `N_e = d_c`)`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:openspec/specs/decompmoe-skeleton/spec.md | grep -nE 'wayfinder.*L[0-9]+'` → 0 命中；`sed -n '277p'` 逐字见 `#req-13`；`git show 6593a06:openspec/specs/decompmoe-skeleton/spec.md | sed -n '255p'` 见 pin 态旧串；`git log --oneline -S 'wayfinder L249' 6593a06..HEAD -- openspec/specs/decompmoe-skeleton/spec.md` → a1f0caa。来源裁决=MOVED（ledger-verdict-field），但实体已消解。
- **review_note**：skeleton req-12 的 Source 行原先逐字引「wayfinder L249」，HEAD 已改为 `wayfinder Req 13 Numerical Safeguards (#req-13)`；skeleton 全文件的 wayfinder 行号指针在 HEAD 零命中。
- **evidence_digest**：`28bf2444e2c56aa1a0d7872787299175742aced0415b61c7cea44d3319e6acae`

### topic1-A | AC-60 | 球面归一化的 eps 默认值无守卫，同名原语却已钉住

- **id**：`AC-60`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`tests/test_sphere.py`，pin 行号 `703`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 命中 2 处，无法唯一定位
- **location_candidates**：`[1371, 1397]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git grep -n 'test_spherical_l2_normalize_default_eps_is_1e_6' HEAD -- tests` → tests/test_sphere.py:71；`git show HEAD:tests/test_sphere.py | sed -n '84,89p'` 逐字见签名断言；`git show HEAD:src/decompmoe/sphere.py | sed -n '52p'` → `def spherical_l2_normalize(z: Tensor, eps: float = 1e-6)`；`git log --oneline -S 'test_spherical_l2_normalize_default_eps_is_1e_6' 6593a06..HEAD -- tests` → b28b639。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：「spherical_l2_normalize 默认 eps 无守卫」在 HEAD 不成立：新增 tests/test_sphere.py::test_spherical_l2_normalize_default_eps_is_1e_6，用 inspect.signature 把默认值钉在 1e-6（abs=1e-12），与 extract_C 的同类断言齐平；实现侧默认亦为 1e-6。
- **evidence_digest**：`9a3299450b0cfd647fe3a7a7de1a98bd988513e438733eaab3cb0dce03b20655`

### topic1-A | AC-61 | 一批浮点闭式断言缺 actual= 内嵌值，含 5 个精确值

- **id**：`AC-61`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`STILL_REAL`
- **location_file**：`tests/test_schedule.py`，pin 行号 `176`，HEAD 行号 `184`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[184]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`assert schedule.phase_beta_max(2, 25_999) == pytest.approx(3.99985, abs=1e-9)`
- **disposition**：`OPENSPEC_CHANGE`
- **review_basis**：判据：`git show HEAD:tests/test_schedule.py | sed -n '178,184p'` 逐字见 6 条无 actual= 的 `pytest.approx` 断言（含 3.99985 / 15.9996 / 10.0 / 4.0 / 2.5 / 1.0）；同文件 L194 `g_reset == pytest.approx(math.log(15.0 / 16.0), abs=1e-4)` 同样缺 actual=；对照 L112/L166/L208/L262 已带 actual=。来源裁决=STILL_REAL（ledger-verdict-field），主体成立。
- **review_note**：浮点闭式断言缺 actual= 内嵌值仍成立：tests/test_schedule.py 的 phase_beta_max 精确值断言仍写成裸 `== pytest.approx(...)`，失败消息不含实际值，违反 governance req-gov-1 obligation 5；同文件另有若干已带 actual= 的断言，可见是「一批」缺口。
- **evidence_digest**：`0de3f7642659b4db242c5d183af0822f4fac27ba59c1dbc5d912724e702855cd`

### topic1-A | AC-62 | req-gov-1 obligation 4 的 5 个 ppm / 残差数值全仓零对账

- **id**：`AC-62`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/governance/spec.md`，pin 行号 `20`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:openspec/specs/governance/spec.md | sed -n '20p'` 逐字见新值；`git grep -n '1.4635872379108090131680874e-17' HEAD -- tests scripts` → tests/test_spec_citation_integrity.py:378、scripts/lint_no_frame_value_collision.py:8；`git show 6593a06:openspec/specs/governance/spec.md | sed -n '20p'` 见 pin 态旧值；`git log --oneline -S '1.16e-14' 6593a06..HEAD -- openspec/specs/governance/spec.md` → f6461d7。来源裁决=STILL_REAL（ledger-verdict-field），但被审数值已不存在且现值已有对账。
- **review_note**：条目点名的 5 个数值（1.16e-14 / 4.15e-7 / 6.63 ppm / 0.72 ppm / 0.0086 ppm）在 HEAD 已被重写为另一组实测值（9.71445146547012e-17 / 1.4635872379108090131680874e-17 等），且现有数值已由 lint_no_frame_value_collision.py 与 test_spec_citation_integrity.py 逐项对账。
- **evidence_digest**：`6d493b3c2fbee1daa9758ce5e11be4571e1a4f3f8cea01c5faf59dbdc6cb4838`

### topic1-A | AC-63 | arctan(pi/sqrt(d_c)) 不变式的守护交接指向空处

- **id**：`AC-63`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/decompmoe-skeleton/spec.md`，pin 行号 `367`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:openspec/specs/decompmoe-skeleton/spec.md | sed -n '392p;426,433p'` 逐字见具名 guard；`git grep -n 'test_canonical_voronoi_angle_not_arctan_shortcut' HEAD -- tests` 命中；`git show 6593a06:openspec/specs/decompmoe-skeleton/spec.md | sed -n '367p'` 见 pin 态悬空交接；`git log --oneline -S 'test_canonical_voronoi_angle_not_arctan_shortcut' 6593a06..HEAD -- openspec/specs/decompmoe-skeleton/spec.md` → 940b27c。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：悬空守护交接已闭合：HEAD skeleton 具名 Scenario「Voronoi closed form is not the arctan shortcut」逐字点名 tests/test_sphere.py::test_canonical_voronoi_angle_not_arctan_shortcut 为执行者，并给出反例值 0.665773750028 rad / 38.146026°。
- **evidence_digest**：`0c266f96e0d5ad036513e9019cadd85799156801ad74061bd5a3dd188530f5ec`

### topic1-A | AC-64 | voronoi_angle docstring 峰值位置与幅度均算错

- **id**：`AC-64`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/sphere.py`，pin 行号 `276`，HEAD 行号 `528`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[528]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：``+24.3416° / +31.4300° / +30.0000° / +17.0586° / +8.7253°`; those are the`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:src/decompmoe/sphere.py | sed -n '530p'` 逐字见新值；`git show 6593a06:src/decompmoe/sphere.py | sed -n '278p'` 见旧值 `+31.5868° / 38.9420°`；`git log --oneline -S '31.5863380965' 6593a06..HEAD -- src/decompmoe/sphere.py` → e50cc02。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：voronoi_angle docstring 的峰值位置与幅度已改正：HEAD 为 `+31.5863380965°` 与 `θ* = 2·arcsin(1/3) = 38.9424412690°`，与复算值 31.586338 / 38.942441 一致；pin 态的 `+31.5868° / 38.9420°` 在 HEAD 零命中。
- **evidence_digest**：`182bf4a4be2370566ac83fb7e6c99b247adb790dba2d0fe1936cc571b97b5bd5`

### topic1-A | AC-65 | config.py 把 spec 权威行标为 L245，实为 API 句

- **id**：`AC-65`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/config.py`，pin 行号 `95`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:src/decompmoe/config.py | sed -n '95,96p'` 逐字见 `(#req-11)`；`git show 6593a06:src/decompmoe/config.py | sed -n '95,96p'` 见旧串 `exact per spec req-11 L245`；`git log --oneline -S 'spec req-11 L245' 6593a06..HEAD -- src/decompmoe/config.py` → a1f0caa。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：config.py 的参数闭式不再标「spec req-11 L245」，HEAD 改为 `wayfinder Req 11 4070 MVP Hyperparameter Set (#req-11)` anchor，指针不可解析的缺陷消除。
- **evidence_digest**：`c25642893451730603a54161537b804af61d80f8408552171bb3abd475ecef83`

### topic1-A | AC-66 | schedule.py 把三条 β^eff 公式的 spec 行号指错

- **id**：`AC-66`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/schedule.py`，pin 行号 `147`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:src/decompmoe/schedule.py | sed -n '191,192p'` 逐字见新引用；`git show 6593a06:src/decompmoe/schedule.py | sed -n '147p'` 见旧串「wayfinder L491-507」；`git log --oneline -S 'wayfinder L491-507' 6593a06..HEAD -- src/decompmoe/schedule.py` → a1f0caa。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：schedule.py 不再把 β^eff 三条公式的 spec 行号标为「wayfinder L491-507 / line 495/496/497」，HEAD 改为「wayfinder Req 24 Beta …」的 Requirement 名引用，不再指向承载无关条款的位置。
- **evidence_digest**：`959f0a816963ac7050c94b05ad156427c792b682f63e68c897151a76682f9197`

### topic1-A | AC-67 | test_safeguards.py 10 处 per L249 全部指错

- **id**：`AC-67`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`tests/test_safeguards.py`，pin 行号 `772`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 命中 166 处，无法唯一定位
- **location_candidates**：`[2, 5, 7, 11, 14, 15, 23, 24, 27, 35, 47, 50, 59, 61, 68, 74, 86, 87, 90, 100, 101, 104, 108, 147, 148, 153, 160, 171, 178, 186, 193, 194, 197, 201, 235, 236, 239, 244, 276, 277, 280, 301, 302, 310, 311, 318, 319, 338, 339, 342, 367, 368, 377, 378, 382, 383, 386, 392, 412, 413, 416, 433, 434, 437, 451, 452, 455, 463, 473, 474, 477, 486, 487, 490, 502, 503, 508, 509, 512, 530, 543, 575, 576, 579, 592, 600, 605, 615, 616, 619, 622, 628, 643, 649, 668, 681, 682, 685, 689, 694, 711, 714, 726, 752, 753, 757, 764, 767, 811, 812, 815, 835, 836, 839, 855, 856, 860, 861, 864, 875, 876, 879, 886, 887, 890, 900, 901, 907, 908, 913, 914, 917, 935, 936, 939, 954, 955, 963, 964, 967, 975, 1006, 1007, 1010, 1021, 1029, 1035, 1042, 1058, 1078, 1092, 1093, 1096, 1105, 1111, 1114, 1121, 1131, 1141, 1151, 1161, 1183, 1212, 1241, 1275, 1305]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:tests/test_safeguards.py | sed -n '92p'` 逐字见新引用；`git grep -nE 'wayfinder L[0-9]+' HEAD -- tests src` → 0 命中；`git show 6593a06:tests/test_safeguards.py | grep -c 'wayfinder L249'` → 10；`git log --oneline -S 'wayfinder L249' 6593a06..HEAD -- tests/test_safeguards.py` → a1f0caa。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：test_safeguards.py 的 10 处「per wayfinder L249」已改为「per wayfinder Req 13 wording」；HEAD 的 tests/ 与 src/ 中 `wayfinder L<数字>` 逐字零命中。
- **evidence_digest**：`d9b7997b8e3ee0d03f92c50a88223d56526ef84d4ba23c889f05f6f41d77e6b1`

### topic1-A | AC-68 | metrics.py 把 CG 指标的 spec 行号标错

- **id**：`AC-68`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/metrics.py`，pin 行号 `166`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:src/decompmoe/metrics.py | sed -n '212p'` 逐字见新引用；`git grep -n 'L394' HEAD -- src tests` → 0 命中；`git show 6593a06:src/decompmoe/metrics.py | sed -n '166p'` 见旧串；`git log --oneline -S 'Req 20 L394' 6593a06..HEAD -- src/decompmoe/metrics.py tests/test_metrics.py` → a1f0caa。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：metrics.py 与 test_metrics.py 不再把 CG 指标的 spec 行号标为「Req 20 L394」，HEAD 改为 `wayfinder Req 20 Eight Geometric Quantification Metrics (#req-20)`，MCI 行另用 `#req-20-mci`。
- **evidence_digest**：`66a60fc8b37e9892ea94101a42a9115c66c9456c216ce89b93d49ca6b0ccbf4b`

### topic1-A | AC-69 | test_extraction.py 把 eps 默认值规范行号标错

- **id**：`AC-69`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`tests/test_extraction.py`，pin 行号 `356`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:tests/test_extraction.py | sed -n '442p;461,463p'` 逐字见新引用与签名断言；`git grep -n 'req-7 L100' HEAD -- tests` → 0 命中；`git show 6593a06:tests/test_extraction.py | sed -n '356p'` 见旧串；`git log --oneline -S 'req-7 L100' 6593a06..HEAD -- tests/test_extraction.py` → a1f0caa。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：test_extraction.py 不再把 eps 默认值规范行号标为「spec req-7 L100」，HEAD 改为 `decompmoe-skeleton Req 7 C Extraction Four-Step Pipeline (#req-7)`。
- **evidence_digest**：`da5574101d530d6e219f9e9bad5e3c3ed6c5d56760c084a734eaf2925f94d668`

### topic1-A | AC-70 | req-12 引用的 safeguards.py 行号漂移 52 行

- **id**：`AC-70`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/decompmoe-skeleton/spec.md`，pin 行号 `240`，HEAD 行号 `240`
- **location_status_at_head**：`SAME_CONTENT` —— 被引行在 pin 与 HEAD 逐字相同
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:openspec/specs/decompmoe-skeleton/spec.md | grep -n ':211\|:222'` → 0 命中；`grep -oE 'src/decompmoe/safeguards\.py[:0-9-]*'` → 仅 `safeguards.py`、`safeguards.py::` 与 `safeguards.py:71-80`；`git show 6593a06:openspec/specs/decompmoe-skeleton/spec.md | grep -noE 'safeguards\.py:2[0-9]+'` 见 :211/:222；`git log --oneline -S 'safeguards.py:211' 6593a06..HEAD -- openspec/specs/decompmoe-skeleton/spec.md` → d61190d。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：req-12 对 safeguards.py 的两处漂移行号（:211 / :222）在 HEAD 清零，改为 `safeguards.py::beta_saturation_warning` / `::loss_spike_defense` 的符号引用；仅剩的 `src/decompmoe/safeguards.py:71-80` 明确绑定到 commit d3689a1，属 commit 锚定而非活代码指针。
- **evidence_digest**：`f31f26ea9fe162e213f23ecb26910da1ca60be9dd4acdeb6710e23543cbb501d`

### topic1-A | AC-71 | req-20 引用 beta.py:50 的行号与逐字引文皆错

- **id**：`AC-71`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/decompmoe-skeleton/spec.md`，pin 行号 `458`，HEAD 行号 `503`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[503]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`#### Scenario: Idempotence`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:openspec/specs/decompmoe-skeleton/spec.md | sed -n '525p'` 逐字见新引文；`git show HEAD:src/decompmoe/beta.py | sed -n '62p'` 逐字见同一常量定义；`git grep -n 'beta.py:50' HEAD -- openspec src tests` → 0 命中；`git log --oneline -S 'beta.py:50' 6593a06..HEAD -- openspec/specs/decompmoe-skeleton/spec.md` → 5c49037。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：req-20 不再逐字引用 `src/decompmoe/beta.py:50` 与 `MAX_GRAD_PER_GAMMA_PHASE4: Final[float] = 0.5 * 31.0`；HEAD 改为 `beta.py::MAX_GRAD_PER_GAMMA_PHASE4` 与源码真值 `ANTIPODAL_INNER_EXTREME * _MAX_GRAD_BETA_PHASE4_INTERNAL`，逐字引文与源码一致（数值 15.5 未变）。
- **evidence_digest**：`be57fbf27bc340c5a72c6fb20819a8b253d26814c6a3049d982fd389ae1ec90c`

### topic1-A | AC-72 | voronoi_angle docstring 把读者指向一个不存在的测试名

- **id**：`AC-72`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/sphere.py`，pin 行号 `234`，HEAD 行号 `461`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[461]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`def voronoi_angle(centroids: Tensor) -> float:`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:src/decompmoe/sphere.py | sed -n '566p'` 逐字见新测试名；`git grep -n 'witness_crosspolytope' HEAD -- src tests` → 0 命中；`git grep -n 'test_voronoi_angle_equal_area_witness_equal_area_configurations' HEAD -- tests` 命中；`git show 6593a06:src/decompmoe/sphere.py | sed -n '234,240p'` 见 pin 态旧串。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：docstring 现指向真实存在的测试名 `test_voronoi_angle_equal_area_witness_equal_area_configurations`；pin 态的 `..._witness_crosspolytope` 在 HEAD 的 src/ 与 tests/ 中零命中。
- **evidence_digest**：`89ca9052866d558a55918d9d3c6802d96605c480fed2762ad23ce889de484fe0`

### topic1-A | AC-73 | clip_global_grad_norm_ 的 else 分支不可达且会抛错

- **id**：`AC-73`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/safeguards.py`，pin 行号 `57`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:src/decompmoe/safeguards.py | sed -n '62,70p'` 逐字见新实现；`git show 6593a06:src/decompmoe/safeguards.py | sed -n '57p'` 见旧表达式；`git log --oneline -S 'return float(pre_norm.item() if pre_norm.dim() == 0 else pre_norm)' 6593a06..HEAD -- src/decompmoe/safeguards.py` → ccc21ab。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：不可达且会抛错的 else 分支已删除：HEAD 为 `return float(pre_norm)`，并在注释里逐字写明 `clip_grad_norm_` 恒返回 0 维张量、旧守卫恒真且其 else 会因 float(多元素张量) 抛错；pin 态那行表达式零命中。
- **evidence_digest**：`6d0047ac906256e2465f97efa9dced0bf9149ac803f1d1eb3d5edfc88c13350c`

### topic1-A | AC-74 | _betainc_regularized 求积循环内两处守卫数学上不可达

- **id**：`AC-74`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`PARTIALLY_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/sphere.py`，pin 行号 `117`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:src/decompmoe/sphere.py | sed -n '147,190p'` 逐字见新实现；`git show 6593a06:src/decompmoe/sphere.py | sed -n '117p'` 见 pin 态旧守卫；`git log --oneline -S 'if t <= 0.0:' 6593a06..HEAD -- src/decompmoe/sphere.py` → f6461d7。来源裁决=PARTIALLY_REAL（ledger-verdict-field），本条所述的两处死守卫已被消解。
- **review_note**：求积循环内两处数学上不可达的守卫已随 _betainc_regularized 重写消失（改为自适应 8/16 点 Gauss–Legendre + t = sin²φ 代换）；HEAD 中 `if t <= 0.0:` 与 `math.log(t) if t > 0 else -math.inf` 逐字零命中。
- **evidence_digest**：`ff1a0bee055b8c9f822a408b3f996d6d43b5b2d30a657848912b3d23452e24be`

### topic1-A | AC-75 | extract_C 的投影参数名与 skeleton req-7 声明签名漂移

- **id**：`AC-75`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/extraction.py`，pin 行号 `36`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:src/decompmoe/extraction.py | sed -n '33,56p'` 逐字见新签名与说明；`git show 6593a06:src/decompmoe/extraction.py | sed -n '36p'` 见旧参数名 `W_V: Tensor,`；`git log --oneline -S 'proj_W_K' 6593a06..HEAD -- src/decompmoe/extraction.py` → ccc21ab。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：extract_C 的前三个投影参数已改名为 proj_W_K / proj_W_V / proj_b，与 decompmoe-skeleton req-7 声明的签名一致；docstring 逐字写明改名理由（按 spec 写法以关键字调用曾会 TypeError）。
- **evidence_digest**：`c758f26f28e5b9dacfbab8a25dfe53803cb2774a6a1c5a1c138aed225b00e318`

### topic1-A | AC-76 | resurrect_expert docstring 的实参描述与实现不符

- **id**：`AC-76`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/safeguards.py`，pin 行号 `208`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:src/decompmoe/safeguards.py | sed -n '220,230p'` 逐字见新表述；`git show 6593a06:src/decompmoe/safeguards.py | sed -n '208p'` 见旧串；`git grep -n 'torch.empty(0), j_star' HEAD -- src` → 0 命中。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：resurrect_expert docstring 已与实现对齐：ε 写作 `resurrection_perturb_distribution(f_per_expert, j_star, …)`，并逐字说明 primitive 首参就是 wrapper 自己的 `f_per_expert = β_per_expert.detach()`；pin 态的 `resurrection_perturb_distribution(torch.empty(0), j_star, ...)` 在 HEAD 零命中。
- **evidence_digest**：`11b14837d7dd97bd635fb9508869f7e5e4524a4d7daca815263fd38060814cbf`

### topic1-A | AC-77 | gamma_reset_for_phase4 定义域 (1,32) 无守卫

- **id**：`AC-77`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`PARTIALLY_REAL`
- **location_file**：`src/decompmoe/schedule.py`，pin 行号 `139`，HEAD 行号 `182`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[182]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`return math.log(beta_p3 - 1.0) - math.log(BETA_MAX - beta_p3)`
- **disposition**：`OPENSPEC_CHANGE`
- **review_basis**：判据：`git show HEAD:src/decompmoe/schedule.py | sed -n '171,182p'` 逐字见无守卫实现；`git show HEAD:src/decompmoe/schedule.py | sed -n '134,150p'` 见 gamma_reset_for_phase2() = 0.0；`git show HEAD:openspec/specs/wayfinder/spec.md | sed -n '713,717p'` 见 Phase-2 入口 γ reset 致 cap 饱和的 Scenario；`git grep -n 'gamma_reset_for_phase4' HEAD -- tests` → 仅 16.0 调用点，无定义域用例。来源裁决=PARTIALLY_REAL（ledger-verdict-field），主体成立但范围收窄。
- **review_note**：定义域守卫仍未加：HEAD 的 gamma_reset_for_phase4 仍是裸 `math.log(beta_p3 - 1.0) - math.log(BETA_MAX - beta_p3)`，spec 也仍未声明 β_p3 有效域；但条目点名的「β_p3 = 1.0 在 Phase 3 可达」这一可达性前提已消失（Phase-2 入口 γ reset 使 Phase-3 出口 β^eff 恒为 16.0，函数并已给默认 beta_p3=16.0），故范围显著收窄。
- **evidence_digest**：`3d4654a7a67b136f68f5b5c6b1f2ade6f5a5d33f25e3f6098d0ec666674519c2`

### topic1-A | AC-78 | __all__ 只列 3 个 dunder 名字，spec 要求列出全部公开符号

- **id**：`AC-78`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/__init__.py`，pin 行号 `21`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:src/decompmoe/__init__.py | sed -n '136p'` 起逐字见 __all__ 列表（脚本计数 79）；`git show 6593a06:src/decompmoe/__init__.py | sed -n '21p'` 见旧注释；`git log --oneline -S 'de-duplicated union of the 13 submodules' 6593a06..HEAD -- src/decompmoe/__init__.py` → ccc21ab。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：decompmoe.__all__ 已扩为 13 个子模块 __all__ 的去重并集 + 3 个 dunder，共 79 个名字，与 spec req-1「列出全部公开符号」对齐；pin 态「populated lazily by submodules」的失实注释也已改为说明并集来源。
- **evidence_digest**：`ec8e67aaa9c49b6359bb3f19bd61d4e7aa63c5383a7a418294a8bb970c47dfab`

### topic1-A | AC-79 | voronoi_angle 的 probe 强制建在 CPU 且多出 ValueError

- **id**：`AC-79`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/sphere.py`，pin 行号 `288`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:src/decompmoe/sphere.py | sed -n '604,620p'` 逐字见 device 绑定；`git show 6593a06:src/decompmoe/sphere.py | sed -n '304p'` 见旧 `torch.randn(..., generator=generator)` 无 device；`git show HEAD:openspec/specs/decompmoe-skeleton/spec.md | sed -n '115p'` 见「rejects only values < 2」「deviation beyond the tolerance MUST be rejected with ValueError」；`git log --oneline -S 'device=centroids.device' 6593a06..HEAD -- src/decompmoe/sphere.py` → ccc21ab / 8bd684d。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：probe 不再强制建在 CPU：HEAD 用 `torch.Generator(device=centroids.device)` 并给 `torch.randn(..., device=centroids.device)`；同时 d_c < 2 与非单位范数的 ValueError 已写进 skeleton req-6 正文，不再是 spec 外的未授权编辑。
- **evidence_digest**：`cd9f47f72f9b8b094dc522092865fc98584882280dee432e9822a25653c62b38`

### topic1-A | AC-80 | 仓库无任何 anchor 覆盖检查的门禁脚本

- **id**：`AC-80`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`scripts/lint_no_dead_defensive.py`，pin 行号 `1`，HEAD 行号 `1`
- **location_status_at_head**：`SAME_CONTENT` —— 被引行在 pin 与 HEAD 逐字相同
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`#!/usr/bin/env python3`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:scripts/run_gates.py | sed -n '368,400p'` 逐字见检查实现；`sed -n '805,815p'` 逐字见其被 gate 主流程调用并 FAIL 时追加 failures；`git log --oneline -S 'check_anchor_coverage' 6593a06..HEAD -- scripts/run_gates.py` → ea802c8。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：仓库已有可执行的 anchor 覆盖门禁：scripts/run_gates.py 的 check_anchor_coverage() 按 capability 比对 Requirement 标题数与 anchor 数，缺 anchor 或重复 anchor 即 FAIL 并计入退出码；另有 anchor_ledger 做差分记账。
- **evidence_digest**：`194a2e18417fa1683d7e7ecd5482c7423e81f8211bdbbc0b0ea38f3f4ac020ed`

### topic1-A | AC-81 | Source 行匹配的行首锚定可被缩进或引用前缀绕过

- **id**：`AC-81`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`scripts/lint_no_source_field_drift.py`，pin 行号 `75`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:scripts/lint_no_source_field_drift.py | sed -n '75,90p'` 逐字见新正则与 AC-81 注释；`git show 6593a06:scripts/lint_no_source_field_drift.py | sed -n '75p'` 见旧正则；`git log --oneline -S 'AC-81' 6593a06..HEAD -- scripts/lint_no_source_field_drift.py` → 27336a4。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：Source 行的行首锚定绕过已封：SOURCE_LINE_RE 由 `^\*\*Source:\*\*` 改为 `^[\s>]*(?:\d+\.\s*)?\*\*Source:\*\*`，缩进与 blockquote 前缀不再跳过整行；body 也改按匹配结束偏移切片。脚本注释逐字点名本条为修复动因。
- **evidence_digest**：`678f6d3e3eccce5a26da223e60fb678c78c74c62720edcf9f1e8d729195f06d1`

### topic1-A | AC-82 | req-11 权重 tying 反事实的 prose 数值与同段闭式不符

- **id**：`AC-82`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/wayfinder/spec.md`，pin 行号 `248`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:openspec/specs/wayfinder/spec.md | sed -n '270p'` 逐字见新值；`git show 6593a06:openspec/specs/wayfinder/spec.md | sed -n '248p'` 见旧串「≈ 484 M」；`git show HEAD:tests/test_config.py | sed -n '331,335p'` 逐字见 485_097_984 与 485.1 的断言；`git log --oneline -S '≈ 484 M' 6593a06..HEAD -- openspec/specs/wayfinder/spec.md` → f6461d7。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：req-11 的 tying 反事实 prose 已改正：HEAD 写「452_329_984 + 32_768_000 = 485_097_984 (≈ 485.1 M)」，与同段闭式一致；pin 态的「452 M to ≈ 484 M」零命中，并由 tests/test_config.py::test_param_estimate_weight_tying_counterfactual 钉住。
- **evidence_digest**：`22eaa7ed5ec565bc5de2d3438fb075c988a1d58c15746798cee19fbbec1ac4c7`

### topic1-A | AC-83 | req-11 参数量闭式的三个中间整数项无字面量守护

- **id**：`AC-83`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`PARTIALLY_REAL`
- **location_file**：`openspec/specs/wayfinder/spec.md`，pin 行号 `251`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`OPENSPEC_CHANGE`
- **review_basis**：判据：`git grep -n '4_194_304' HEAD -- tests` → tests/test_config.py:301,311；`git grep -n '32_896' HEAD -- tests` → tests/test_config.py:102,360；`git grep -n '32_768_000\|32768000' HEAD -- tests` → 0 命中（仅 test_config.py:330 的 `V * d_model` 派生式）；`git show HEAD:openspec/specs/wayfinder/spec.md | sed -n '275p'` 逐字见现行闭式三项。来源裁决=PARTIALLY_REAL（ledger-verdict-field），主体成立但范围收窄。
- **review_note**：闭式分解层已部分有对账：HEAD tests/test_config.py 逐字钉住 P_attn/layer = 4_194_304（L301/L311）与 P_router/layer = 32_896（L102/L360）；但 P_emb = 32_768_000 仍无字面量断言，只由 tying 反事实测试经 V·d_model 间接导出；条目点名的第三项 131_584 在 HEAD 的 spec 分解中已不是条款（改用 32_896）。故主体成立、范围收窄。
- **evidence_digest**：`0f97acc2b29f44b8b2fe42041bf0772b6ee316eea65cd8532b2874d2ba4f9866`

### topic1-A | AC-84 | θ_Voronoi > θ_{1/e} 成立条件只是散文非条款

- **id**：`AC-84`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`PARTIALLY_REAL` → **verdict_after**：`PARTIALLY_REAL`
- **location_file**：`openspec/specs/wayfinder/spec.md`，pin 行号 `233`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`OPENSPEC_CHANGE`
- **review_basis**：判据：`git show HEAD:openspec/specs/wayfinder/spec.md | sed -n '255p;284,285p'` 逐字见 MUST 句与 β=16 Scenario；`git show HEAD:openspec/specs/wayfinder/spec.md | grep -n '1.6310'` → 0 命中；`git show 6593a06:openspec/specs/wayfinder/spec.md | sed -n '233p'` 见 pin 态同一 MUST 句。来源裁决=PARTIALLY_REAL（ledger-verdict-field），主体成立但范围收窄。
- **review_note**：条目自陈的两半在 HEAD 均维持：finding「spec 完全没写条件」是误报（req-11 正文 L255 逐字写「The geometric self-consistency check MUST hold (θ_Voronoi > θ_{1/e} strictly under the MVP configuration…)」，Scenario L284-285 亦写明 β = 16）；残余真实成分仍在——可逆温度的成立条件 β > 1/(1−cos θ_V) ≈ 1.6310 在 HEAD 全 spec 零命中（`grep '1.6310'` → 0），故该条件仍不是可被 lint/测试对账的条款。
- **evidence_digest**：`6d6a94809ae41492f69e67a6b831e930b42fc78ac8571e5443285c8c61bea1be`

### topic1-A | AC-85 | req-19 把 1:1 FLOPs 断言从两个条目过度外推到每个 MoE 条目

- **id**：`AC-85`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/wayfinder/spec.md`，pin 行号 `435`，HEAD 行号 `459`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[459]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`- **WHEN** per-token active FLOPs are tabulated for each baseline`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:openspec/specs/wayfinder/spec.md | sed -n '459,461p'` 逐字见新措辞；`git show 6593a06:openspec/specs/wayfinder/spec.md | sed -n '435p'` 见 pin 态旧措辞「for each baseline」；`git log --oneline -S 'every MoE entry **admitting the parity reparameterization' 6593a06..HEAD -- openspec/specs/wayfinder/spec.md` → f6461d7。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：req-19 的 1:1 断言已收窄到可重参数化条目：HEAD Scenario 写「every MoE entry **admitting the parity reparameterization `d_ffn^Dense ≡ k · d_ffn^Expert`** … entries that do not admit it (the deferred external QLoRA / GMoE checkpoints) MUST report their own stated reparameterization and MUST NOT be claimed at parity」，不再外推到 Qwen/GMoE 条目。
- **evidence_digest**：`9497dbc6ab07beb939b22d6d242ba2cf79d7a62cb308b7b91a3785b877553e9f`

### topic1-A | AC-86 | req-19 两个 residency 数值无 pin 且算不出 4 KB

- **id**：`AC-86`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`PARTIALLY_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/wayfinder/spec.md`，pin 行号 `398`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 命中 316 处，无法唯一定位
- **location_candidates**：`[2, 5, 7, 9, 11, 13, 15, 19, 21, 23, 25, 27, 31, 33, 35, 37, 39, 44, 48, 50, 52, 54, 56, 60, 64, 66, 68, 70, 72, 76, 78, 80, 82, 84, 88, 92, 94, 96, 98, 105, 107, 109, 111, 113, 117, 121, 125, 129, 133, 139, 141, 143, 145, 150, 152, 154, 156, 160, 164, 168, 173, 180, 184, 186, 188, 190, 192, 196, 200, 202, 204, 206, 208, 212, 216, 218, 220, 222, 224, 228, 230, 232, 234, 236, 245, 250, 252, 254, 256, 260, 266, 268, 274, 276, 278, 282, 286, 290, 295, 300, 302, 306, 308, 310, 312, 314, 316, 318, 320, 324, 328, 332, 334, 336, 338, 340, 344, 348, 352, 356, 358, 360, 362, 364, 368, 372, 376, 378, 380, 382, 384, 388, 390, 392, 394, 396, 400, 402, 404, 406, 408, 412, 416, 418, 420, 422, 424, 428, 432, 434, 436, 438, 440, 444, 446, 450, 453, 455, 457, 461, 465, 467, 469, 471, 479, 488, 491, 495, 499, 503, 507, 511, 515, 519, 523, 527, 531, 535, 539, 561, 570, 572, 577, 581, 585, 589, 593, 597, 601, 603, 605, 607, 609, 613, 617, 621, 625, 627, 629, 631, 633, 637, 639, 641, 643, 645, 649, 653, 657, 659, 661, 663, 665, 669, 671, 675, 679, 683, 685, 687, 689, 693, 695, 697, 700, 702, 705, 707, 712, 714, 721, 723, 729, 731, 733, 735, 743, 745, 747, 751, 755, 757, 759, 761, 763, 765, 767, 770, 772, 774, 776, 778, 784, 788, 790, 792, 794, 796, 798, 803, 805, 807, 809, 813, 815, 817, 819, 821, 823, 827, 831, 835, 839, 841, 843, 845, 847, 851, 853, 855, 857, 859, 861, 863, 867, 871, 875, 879, 883, 893, 898, 900, 902, 904, 907, 909, 911, 913, 917, 919, 921, 923, 928, 930, 934, 936, 941, 943, 949, 951, 958, 960, 966, 968, 976, 982]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:openspec/specs/wayfinder/spec.md | sed -n '421p;423p'` 逐字见闭式；`git show HEAD:tests/test_config.py | sed -n '363p;378p;397p'` 逐字见断言与守卫；`git show 6593a06:openspec/specs/wayfinder/spec.md | sed -n '399p'` 见 pin 态「≈ 64 KB / ≈ 4 KB」；`git log --oneline -S '65_792 B = 64.25 KiB' 6593a06..HEAD -- openspec/specs/wayfinder/spec.md` → f6461d7。来源裁决=PARTIALLY_REAL（ledger-verdict-field），实体已消解。
- **review_note**：两个 residency 数值已改为闭式并有守卫：spec 写 `65_792 B = 64.25 KiB`（BF16）与 per-head K/V workspace `H_kv·d_k·4 B = 4_096 B = 4.00 KiB`，并指明字面列举的 {z, ẑ, z̄, C} 合计仅 1_600 B；tests/test_config.py 逐字钉住 65_792 与 4_096 并带 H_kv·d_k·d_c 漂移守卫。
- **evidence_digest**：`0a8a5ae79cbae5a49a720f8deeff7d073131b435659a5f5a24ed71d5c5899065`

### topic1-A | AC-87 | req-20 六个 baseline 有 5 个零表示且无 deferral

- **id**：`AC-87`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`PARTIALLY_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/wayfinder/spec.md`，pin 行号 `414`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 命中 316 处，无法唯一定位
- **location_candidates**：`[2, 5, 7, 9, 11, 13, 15, 19, 21, 23, 25, 27, 31, 33, 35, 37, 39, 44, 48, 50, 52, 54, 56, 60, 64, 66, 68, 70, 72, 76, 78, 80, 82, 84, 88, 92, 94, 96, 98, 105, 107, 109, 111, 113, 117, 121, 125, 129, 133, 139, 141, 143, 145, 150, 152, 154, 156, 160, 164, 168, 173, 180, 184, 186, 188, 190, 192, 196, 200, 202, 204, 206, 208, 212, 216, 218, 220, 222, 224, 228, 230, 232, 234, 236, 245, 250, 252, 254, 256, 260, 266, 268, 274, 276, 278, 282, 286, 290, 295, 300, 302, 306, 308, 310, 312, 314, 316, 318, 320, 324, 328, 332, 334, 336, 338, 340, 344, 348, 352, 356, 358, 360, 362, 364, 368, 372, 376, 378, 380, 382, 384, 388, 390, 392, 394, 396, 400, 402, 404, 406, 408, 412, 416, 418, 420, 422, 424, 428, 432, 434, 436, 438, 440, 444, 446, 450, 453, 455, 457, 461, 465, 467, 469, 471, 479, 488, 491, 495, 499, 503, 507, 511, 515, 519, 523, 527, 531, 535, 539, 561, 570, 572, 577, 581, 585, 589, 593, 597, 601, 603, 605, 607, 609, 613, 617, 621, 625, 627, 629, 631, 633, 637, 639, 641, 643, 645, 649, 653, 657, 659, 661, 663, 665, 669, 671, 675, 679, 683, 685, 687, 689, 693, 695, 697, 700, 702, 705, 707, 712, 714, 721, 723, 729, 731, 733, 735, 743, 745, 747, 751, 755, 757, 759, 761, 763, 765, 767, 770, 772, 774, 776, 778, 784, 788, 790, 792, 794, 796, 798, 803, 805, 807, 809, 813, 815, 817, 819, 821, 823, 827, 831, 835, 839, 841, 843, 845, 847, 851, 853, 855, 857, 859, 861, 863, 867, 871, 875, 879, 883, 893, 898, 900, 902, 904, 907, 909, 911, 913, 917, 919, 921, 923, 928, 930, 934, 936, 941, 943, 949, 951, 958, 960, 966, 968, 976, 982]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:openspec/specs/wayfinder/spec.md | sed -n '440p'` 逐字见 Representation and deferral 段；`git show 6593a06:openspec/specs/wayfinder/spec.md | sed -n '414p'` 见 pin 态无该标注的正文；`git log --oneline -S '**Representation and deferral**' 6593a06..HEAD -- openspec/specs/wayfinder/spec.md` → f6461d7。来源裁决=PARTIALLY_REAL（ledger-verdict-field），实体已消解。
- **review_note**：req-19 已补显式 deferral：HEAD 正文新增「**Representation and deferral**」段，逐条点名只有 (Primary, E) 与 (Primary, M′) 可被 flops_per_token 的 MOE/DENSE 表达，其余四条在 src/tests 中零表示，读者不再需要区分「有意不做」与「漏做」。
- **evidence_digest**：`cd8549fbfb5cb01ac8d807d13a64a8cd233a9ebc968e5330ff2366ca521984f9`

### topic1-A | AC-88 | wayfinder spec 内部行号交叉引用系统性失效（聚合记录）

- **id**：`AC-88`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`PARTIALLY_REAL`
- **location_file**：`openspec/specs/wayfinder/spec.md`，pin 行号 `847`，HEAD 行号 `847`
- **location_status_at_head**：`SAME_CONTENT` —— 被引行在 pin 与 HEAD 逐字相同
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`OPENSPEC_CHANGE`
- **review_basis**：判据：`git show HEAD:openspec/specs/wayfinder/spec.md | sed -n '130p;151p;171p;178p'` 逐字比对指针目标与实际位置；`git grep -nE 'req-20 L|req-11 L211|wayfinder/spec\.md.? L' HEAD -- openspec/specs/wayfinder/spec.md` → 0 命中；残留清单由 `grep -nE 'L[0-9]{3}' HEAD:wayfinder/spec.md` 得 L171/L178。来源裁决=STILL_REAL（ledger-verdict-field），主体部分消解。
- **review_note**：聚合族内被点名的实例全部消解：req-36 的 L434-505/L450/L453/L454/L456/L416/L413 族、req-34 的 L831→L251、req-2 的「req-11 L211」在 HEAD 均改为 anchor 引用（`#req-20-mci`、`#req-13`、`#req-11`）。但同类失败模式未根治：wayfinder L171 的「narrative ≈ 1.035 per L130」与 L178 的「L130 narrative」在 HEAD 指向 L130 的「Spherical re-projection」Scenario，而 β_0 narrative 已移至 L151——两处仍为失效内部行号指针。
- **evidence_digest**：`5a9a51399afde2d452d61fdbc9fe5127d739e3892f31c3323fdae3221ad3e9f2`

### topic1-A | AC-89 | req-34 的 live example 指针指向参数计数假设

- **id**：`AC-89`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/wayfinder/spec.md`，pin 行号 `831`，HEAD 行号 `963`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[963]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`- **AND** the reason is: a bare full-path reference inside a paren annotation would (under the strict reading of check ② "every occurrence of the per-capability required primary reverse-link substring`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:openspec/specs/wayfinder/spec.md | sed -n '964p'` 逐字见新指针；`git show 6593a06:openspec/specs/wayfinder/spec.md | sed -n '831,832p'` 见 pin 态 `wayfinder/spec.md` L251；`git log --oneline -S 'canonical live example is `openspec/specs/wayfinder/spec.md` `req-13`' 6593a06..HEAD -- openspec/specs/wayfinder/spec.md` → d61190d。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：req-34 的 live example 指针已改为 anchor 定位：HEAD 写「the canonical live example is `openspec/specs/wayfinder/spec.md` `req-13` 的 `**Source:**` 字段」，不再指向参数计数假设所在行。
- **evidence_digest**：`5affef3e5745190b2f57222cc6a1aeff53ef7b57980be98fc48aef25ef221452`

### topic1-A | AC-90 | req-2 引 req-11 L211 落在 req-10 块内

- **id**：`AC-90`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/wayfinder/spec.md`，pin 行号 `24`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:openspec/specs/wayfinder/spec.md | sed -n '24p'` 逐字见新引用；`git show 6593a06:openspec/specs/wayfinder/spec.md | sed -n '24p'` 见 pin 态「per req-11 L211」；`git log --oneline -S 'req-11 L211' 6593a06..HEAD -- openspec/specs/wayfinder/spec.md` → a1f0caa。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：req-2 的指针已改为 anchor：HEAD 写「GQA degenerates to MHA at MVP scale per `Req 11` "4070 MVP Hyperparameter Set" (`#req-11`)」，不再落进 req-10 Territory Seeding 块。
- **evidence_digest**：`2cfcf2a22d9b8894b2f7d8d7a3876da170eaabfae6299cd496f7ffd5208042ce`

### topic1-A | AC-91 | req-24 Scenario 的 γ/β 空间间隙中间量无测试守护

- **id**：`AC-91`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`STILL_REAL`
- **location_file**：`openspec/specs/wayfinder/spec.md`，pin 行号 `609`，HEAD 行号 `711`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[711]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`- **AND** the guard tolerance MUST accommodate the rounding error of the 5-sig literal `−6.7835`, stated with its reference frame explicit rather than as a single unlabelled number: in **γ-space** the`
- **disposition**：`OPENSPEC_CHANGE`
- **review_basis**：判据：`git grep -n '1.5899599e-6\|0.0350220952386\|4.5399795e-5' HEAD -- openspec tests src` → 仅 openspec/specs/wayfinder/spec.md:711 与 tests/test_beta.py:162-163（均为注释/正文）；`git show HEAD:tests/test_beta.py | sed -n '158,170p'` 逐字见断言只有 round() 与 approx(abs=1e-4)；`git show HEAD:openspec/specs/wayfinder/spec.md | sed -n '711p'` 逐字见 spec 仍列三值。来源裁决=STILL_REAL（ledger-verdict-field），主体成立。
- **review_note**：γ/β 空间间隙的中间量仍无测试守护：HEAD 的三个数值 4.54e-5（γ-space 间隙）、1.5899599e-6（β-space 残差）、0.0350220952386（局部斜率）仍只出现在 wayfinder L711 正文与 tests/test_beta.py L162-163 的注释里，无任何断言；测试实际断言的是 `round(gamma_full, 4) == -6.7835` 与 `pytest.approx(-6.7835, abs=1e-4)`，并未对账 β-space 残差与斜率——spec 论证「必须用 γ-space 断言而非 β-space 断言」的量化依据仍零守护。
- **evidence_digest**：`0c15e934d2abb35fc8c202ae17ce7b5238fc518ebb41e319ca78a690c1c350df`

### topic1-A | AC-92 | wayfinder 两个 anchor 被正文内联重复声明

- **id**：`AC-92`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`MOVED` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/wayfinder/spec.md`，pin 行号 `429`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 命中 316 处，无法唯一定位
- **location_candidates**：`[2, 5, 7, 9, 11, 13, 15, 19, 21, 23, 25, 27, 31, 33, 35, 37, 39, 44, 48, 50, 52, 54, 56, 60, 64, 66, 68, 70, 72, 76, 78, 80, 82, 84, 88, 92, 94, 96, 98, 105, 107, 109, 111, 113, 117, 121, 125, 129, 133, 139, 141, 143, 145, 150, 152, 154, 156, 160, 164, 168, 173, 180, 184, 186, 188, 190, 192, 196, 200, 202, 204, 206, 208, 212, 216, 218, 220, 222, 224, 228, 230, 232, 234, 236, 245, 250, 252, 254, 256, 260, 266, 268, 274, 276, 278, 282, 286, 290, 295, 300, 302, 306, 308, 310, 312, 314, 316, 318, 320, 324, 328, 332, 334, 336, 338, 340, 344, 348, 352, 356, 358, 360, 362, 364, 368, 372, 376, 378, 380, 382, 384, 388, 390, 392, 394, 396, 400, 402, 404, 406, 408, 412, 416, 418, 420, 422, 424, 428, 432, 434, 436, 438, 440, 444, 446, 450, 453, 455, 457, 461, 465, 467, 469, 471, 479, 488, 491, 495, 499, 503, 507, 511, 515, 519, 523, 527, 531, 535, 539, 561, 570, 572, 577, 581, 585, 589, 593, 597, 601, 603, 605, 607, 609, 613, 617, 621, 625, 627, 629, 631, 633, 637, 639, 641, 643, 645, 649, 653, 657, 659, 661, 663, 665, 669, 671, 675, 679, 683, 685, 687, 689, 693, 695, 697, 700, 702, 705, 707, 712, 714, 721, 723, 729, 731, 733, 735, 743, 745, 747, 751, 755, 757, 759, 761, 763, 765, 767, 770, 772, 774, 776, 778, 784, 788, 790, 792, 794, 796, 798, 803, 805, 807, 809, 813, 815, 817, 819, 821, 823, 827, 831, 835, 839, 841, 843, 845, 847, 851, 853, 855, 857, 859, 861, 863, 867, 871, 875, 879, 883, 893, 898, 900, 902, 904, 907, 909, 911, 913, 917, 919, 921, 923, 928, 930, 934, 936, 941, 943, 949, 951, 958, 960, 966, 968, 976, 982]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`for f in wayfinder decompmoe-skeleton governance; do git show HEAD:openspec/specs/$f/spec.md | grep -oE '<a id="[^"]+"' | sort | uniq -c | awk '$1>1'; done` → 三者均无输出；pin 态同法输出 wayfinder req-17×2、req-20×2 与 skeleton req-22×3；`git log --oneline -S 'Requirement `<a id="req-22">`' 6593a06..HEAD -- openspec/specs/decompmoe-skeleton/spec.md` → a1f0caa；`-S '<a id="req-17"></a>' -- openspec/specs/wayfinder/spec.md` → a1f0caa。来源裁决=MOVED（ledger-verdict-field），但实体已消解。
- **review_note**：重复 anchor 已消解：pin 态 wayfinder 的 `<a id="req-17">`、`<a id="req-20">` 各重复 2 次、skeleton 的 `<a id="req-22">` 重复 3 次；HEAD 三个 spec 的 `<a id=...>` 逐个去重后无任何 id 计数 >1，内联重复声明已改为 anchor 名引用。
- **evidence_digest**：`5affbf50bea488022e3778f1a6597a8b60bb50572990589d4636a746547c039e`

### topic1-A | AC-93 | map.md 两条 A5-3 narrative 仍写旧 θ_Voronoi 值

- **id**：`AC-93`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`wayfinder/map.md`，pin 行号 `54`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:wayfinder/map.md | sed -n '54p;55p'` 逐字见两处 (historical, …) 标注；`git show 6593a06:wayfinder/map.md | sed -n '54p;55p'` 见无标注的旧值 25.75° / ≈52°；`git log --oneline -S 'θ_Voronoi 25.75° *(historical' 6593a06..HEAD -- wayfinder/map.md` → fb79453。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：map.md 两条 A5-3 narrative 已补 (historical,) 标注：HEAD L54 写「θ_Voronoi 25.75° *(historical, … superseded by spec req-11 … bisection 58.47° at N_e=64, d_c=16)*」，L55 写「θ_Voronoi≈52° *(historical, … bisection 67.24° at N_e=16, d_c=16)*」，与 ticket A5-3/A1-1 的标注同步，同批漂移不再只修一半。
- **evidence_digest**：`47fa00f745769bae99a73c5bb72703571432ec39c25d5ab4a46c155f374918c5`

### topic1-A | AC-94 | map.md 的 4 阶段生命周期措辞漏改且仍带已删除的 δ_g

- **id**：`AC-94`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`wayfinder/map.md`，pin 行号 `49`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:wayfinder/map.md | sed -n '49p'` 逐字见「5 阶段生命周期」与 Empty-Cell Invariant；`git grep -n 'δ_g' HEAD -- wayfinder` → 0 命中；`git show 6593a06:wayfinder/map.md | sed -n '49p'` 见旧串「4 阶段生命周期…δ_g 死专家保护」；`git log --oneline -S 'c_i 5 阶段生命周期' 6593a06..HEAD -- wayfinder/map.md` → fb79453。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：map.md 的生命周期措辞已与 ticket A3-2 对齐：HEAD L49 写「c_i 5 阶段生命周期」并把「δ_g 死专家保护」换为「Empty-Cell Invariant 保护：n_i = 0 时 m_i ≡ c_i^(t−1)」；wayfinder/map.md 中 δ_g 零命中。
- **evidence_digest**：`9161e78d8dcbe733b07961b2babf4184b9635c827d1e6b68acc71b15c7a337b4`

### topic1-A | AC-95 | map.md 的三处计数全部落后于仓库实况

- **id**：`AC-95`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`PARTIALLY_REAL` → **verdict_after**：`PARTIALLY_REAL`
- **location_file**：`wayfinder/map.md`，pin 行号 `71`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`OPENSPEC_CHANGE`
- **review_basis**：判据：`git show HEAD:wayfinder/map.md | sed -n '71p'` 见「全部 23 tickets 关闭」；`git ls-tree -r --name-only HEAD wayfinder/tickets/ | wc -l` → 23；`git show HEAD:openspec/specs/wayfinder/spec.md | grep -cE '^<a id="req-[0-9]+"></a>$'` → 36，`grep -cE '^### Requirement: '` → 36；`git show HEAD:openspec/specs/wayfinder/spec.md | grep -cE '^#### Scenario: '` → 116，而 map.md L67 标注写 103；`git log --oneline -S '全部 23 tickets 关闭' 6593a06..HEAD -- wayfinder/map.md` → fb79453。来源裁决=PARTIALLY_REAL（ledger-verdict-field），主体部分消解。
- **review_note**：三处计数已修正两处：map.md 由「全部 20 tickets 关闭」改为「全部 23 tickets 关闭」（实况 23），WF-2 条目补 (historical,) 标注并写出当前实况「23 ticket / 36 锚点 / 36 Requirements / 103 Scenarios」；但该 Scenarios 数仍落后于 HEAD 实况——wayfinder spec 的 `#### Scenario:` 计数为 116（103 是 fb79453 当时的快照，spec 之后又增 13 条），故叙述性计数仍有残余失真。
- **evidence_digest**：`28101347ea6fc967ad71349b1f91ffeaad3ae3ed416a38a1d7f7990a756754d2`

### topic1-A | AC-96 | ticket A3-2 的 δ_g 门控被替换且无 Decision

- **id**：`AC-96`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`wayfinder/tickets/A3-2.md`，pin 行号 `45`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:wayfinder/tickets/A3-2.md | sed -n '45p;50p'` 逐字见两处 (historical, …) 标注；`git show 6593a06:wayfinder/tickets/A3-2.md | sed -n '45p'` 见 pin 态无标注的 δ_g 门控公式；`git grep -n 'δ_g' HEAD -- wayfinder` → 0 命中；`git log --oneline -S 'm_i 以 g_i(C_t) 加权并按' 6593a06..HEAD -- wayfinder/` → fb79453。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：A3-2 的公式形状漂移已按 §8 三步协议第 (a) 步标注：HEAD L45 的 m_i 行与 L50 的死专家保护条目均带 (historical, …; superseded by spec req-22 Empty-Cell Fallback Invariant (#req-22) — 零门控，改为 n_i = 0 时 m_i ≡ c_i^(t−1))，明确记录了「δ_g 门控被替换」这一替换及其权威出处。
- **evidence_digest**：`5d34cd7a3d4227bb05bb9dfefb7d6889c452bb070d2aba3e5df3a41ce767beb8`

### topic1-A | AC-97 | ticket A6a-2 供体克隆语义无落点且无 Decision

- **id**：`AC-97`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`wayfinder/tickets/A6a-2.md`，pin 行号 `67`，HEAD 行号 `67`
- **location_status_at_head**：`SAME_CONTENT` —— 被引行在 pin 与 HEAD 逐字相同
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`c_i ← Normalize(c_{j*} + ε),      ε ~ N(0, 0.05² I)`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:openspec/specs/wayfinder/spec.md | sed -n '886p'` 逐字见 L2Normalize(c_centroids[j_star] + ε) 契约；`git show HEAD:src/decompmoe/safeguards.py | sed -n '222,223p'` 见同形实现；`git show 6593a06:openspec/specs/wayfinder/spec.md | sed -n '761p'` 见 pin 态的旧表述（perturbation output 直返，无克隆归一化）；`git log --oneline -S 'L2Normalize(c_centroids[j_star] + ε)' 6593a06..HEAD -- openspec/specs/wayfinder/spec.md` → a97e3a7。来源裁决=STILL_REAL（ledger-verdict-field），实体已消解。
- **review_note**：A6a-2 的供体克隆语义在 HEAD 已落到 openspec 与代码：wayfinder req-32 逐字写「the returned `c_perturbed` is `L2Normalize(c_centroids[j_star] + ε)`」，src/decompmoe/safeguards.py::resurrect_expert 同形实现，且 pin 态的「被 req-28/32 证否」不再成立——条目断言「openspec 内无任何 API 落点」已不成立，故本条不再是需 Decision 的语义空洞。
- **evidence_digest**：`67efa6f2f1be0b2076d3a4a0d980898f627a9122a24e88a8e35ce87e4144e61c`

### topic1-A | AC-98 | ticket A6a-2 的专家权重克隆步在 openspec 内零落点

- **id**：`AC-98`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`PARTIALLY_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`wayfinder/tickets/A6a-2.md`，pin 行号 `70`，HEAD 行号 `70`
- **location_status_at_head**：`SAME_CONTENT` —— 被引行在 pin 与 HEAD 逐字相同
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`W_i ← W_{j*} + N(0, 10^-4 I)        (继承主权重 + 微扰)`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:wayfinder/tickets/A6a-2.md | sed -n '70p;72p'` 逐字见代码块行与新增的历史步标注段；`git show 6593a06:wayfinder/tickets/A6a-2.md | sed -n '70p'` 见无标注的旧行；`git log --oneline -S '专家权重克隆步 W_i' 6593a06..HEAD -- wayfinder/` → fb79453。来源裁决=PARTIALLY_REAL（ledger-verdict-field），实体已消解。
- **review_note**：A6a-2 的专家权重克隆步已按 §8 三步协议第 (a) 步标注：HEAD 新增「**历史步（已不在 canonical 契约内）**：上方代码块第 4 步 `W_i ← W_{j*} + N(0, 10^-4 I)`（继承主权重 + 微扰） *(historical, … superseded by spec req-32 Resurrection Perturbation …)*」，明确记录该步被有意移出 canonical 契约及其权威出处。
- **evidence_digest**：`75077c4cddc6c90dafa165cccd7e6ea4a4167f80ac3e1711ff192ea73cb06902`

### topic1-A | AC-99 | ticket A5-3 的 β_0 ≈ 1.0 标注只做了一半

- **id**：`AC-99`（清单 `topic1-A`，桶 `opsx-change`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`PARTIALLY_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`wayfinder/tickets/A5-3.md`，pin 行号 `42`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据：`git show HEAD:wayfinder/tickets/A5-3.md | sed -n '42p;81p'` 逐字见两处 (historical, …)；`git show 6593a06:wayfinder/tickets/A5-3.md | grep -n 'β_0 ≈ 1.0'` → 42/81/108 三处均无标注；`git show HEAD:wayfinder/tickets/A5-3.md | wc -l` → 104（L108 所在段已不在）；`git log --oneline -S 'β_0 ≈ 1.0; superseded by spec req-7' 6593a06..HEAD -- wayfinder/` → fb79453。来源裁决=PARTIALLY_REAL（ledger-verdict-field），实体已消解。
- **review_note**：A5-3 的 β_0 ≈ 1.0 标注已补齐：HEAD L42 与 L81 均带 (historical, β_0 ≈ 1.0; superseded by spec req-7 … closed-form β_0 = 1.035060)，与 A4-1 L59 同形；pin 态的第三处（L108 的 β 退火 Schedule 段）整段已删除，现存两处标注一致。
- **evidence_digest**：`743e20dcffba225baf27b037ee7573523190a2fcde7d8c62418ddf735e84c68b`

### topic1-A | UD-01 | main 与 dev 无共同祖先，dev → main --no-ff 当前不可执行

- **id**：`UD-01`（清单 `topic1-A`，桶 `user-decision`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`STILL_REAL`
- **location_file**：`CLAUDE.md`，pin 行号 `51`，HEAD 行号 `48`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[48]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`- **`main`**：关键版本存档点，仅 `dev → main` via `--no-ff``
- **disposition**：`USER_DECISION`
- **review_basis**：判据：`git merge-base main dev` → 无输出，exit=1；`git rev-list --count main` → 1；`git rev-list --count dev` → 330；`git rev-list --count main..dev` → 330；`git show --stat --format='%h %s' main` → 051f247 Initial commit（仅 .gitignore/LICENSE）；`git show HEAD:CLAUDE.md | sed -n '48p;53,54p'` 逐字见 main 行与通道状态说明。来源裁决=STILL_REAL（ledger-verdict-field）。重开条件：`git merge-base main dev` 退出码转为 0（main root 与 dev 拓扑对齐）后本条自动消解，届时改判 FIXED_BY_COMMIT。
- **review_note**：拓扑阻塞仍在 HEAD：`git merge-base main dev` 退出码 1（无共同祖先），main 历史长度 1、dev 330，故 `main..dev` = 330 等于 dev 全史，指标仍失效。CLAUDE.md §4 新增了「本节通道当前未启用」的说明，但那是状态披露而非拓扑对齐，通道仍不可执行。
- **evidence_digest**：`b4a4540b09e8ac7c69f877e8f1ab13fef5507019783ee6bfc9a5caa15df22d75`

### topic1-A | UD-02 | release 分支与任何 tag 都不存在

- **id**：`UD-02`（清单 `topic1-A`，桶 `user-decision`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`PARTIALLY_REAL` → **verdict_after**：`PARTIALLY_REAL`
- **location_file**：`CLAUDE.md`，pin 行号 `52`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`USER_DECISION`
- **review_basis**：判据：`git branch --list release` → 空；`git branch -r --list '*/release'` → 空；`git branch -a` → dev/main/audit/review 四支；`git tag | wc -l` → 0；`git ls-remote --tags origin` → `git@github.com: Permission denied (publickey)`，远端不可判定；`git show HEAD:CLAUDE.md | sed -n '49p;54p'` 逐字见 release 行与「release 分支不存在且 tag 为空」的说明。来源裁决=PARTIALLY_REAL（ledger-verdict-field）。重开条件：取得远端凭据后重跑 `git ls-remote --tags origin`；若远端存在 tag，本条须改判并补记出埠口已被触发过。
- **review_note**：本地事实复现且未变：本地无 release 分支、remote-tracking 也无 `*/release`、本地 tag 数为 0；但「仓库 tag 数为零」覆盖远端的说法本轮取不到证——`git ls-remote --tags origin` 因 publickey 权限失败，远端 tag 不可判定，只能限定为「本地 tag 数为零，远端 tag 未取证」，故维持部分成立。
- **evidence_digest**：`beef62539e2fb9f1345530af4a265356887c79ac53e572ea95c0737bb57ae772`

### topic1-A | UD-03 | run d53 的 pin agent hand-back 触发了不可逆本地销毁告警

- **id**：`UD-03`（清单 `topic1-A`，桶 `user-decision`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`STILL_REAL`
- **location_file**：`workflows/wf_fd517ac0-d53.json`，pin 行号 `None`，HEAD 行号 `None`
- **location_status_at_head**：`ABSENT_UNREACHABLE` —— 该路径从未纳入版本控制，且当前工作树（含审计根目录）中不可达
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`USER_DECISION`
- **review_basis**：判据：`ls -l ~/.claude/projects/-home-bra1n0-myProject-DecompMoE/a553f54e-8635-46b2-a435-55d871698d88/workflows/wf_fd517ac0-d53.json` → 存在，268 263 B；python 读该文件 logs → 6 条，其中 0/3/4 号含 'Irreversible Local Destruction' 与 `git checkout -- tests/test_loss.py`；`git ls-files | grep -c wf_` → 0（该制品不在仓库内，属仓库外坐标而非坐标漂移）。来源裁决=STILL_REAL（ledger-verdict-field）。重开条件：由用户明确裁定这三条带封条 hand-back 的结论能否直接采纳；本条在该裁定前不得路由为 NO_ACTION。
- **review_note**：封条在本机可达并逐字存在：workflow 文件在 ~/.claude/projects/…/workflows/wf_fd517ac0-d53.json（268 263 B），logs[0]/[3]/[4] 三条 hand-back 各带 SECURITY WARNING [Irreversible Local Destruction] 并点名 `git checkout -- tests/test_loss.py` 等会丢弃未提交改动的命令，故本条是已证实待裁决，而非证据不可及。
- **evidence_digest**：`adc138f2d8374b4a50817b0bfaa158d39479409dbd8a96ef2ba11c5080d44e39`

### topic1-A | UD-04 | CLAUDE.md 对 ticket 同时声明非约束与必须维护

- **id**：`UD-04`（清单 `topic1-A`，桶 `user-decision`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`STILL_REAL`
- **location_file**：`CLAUDE.md`，pin 行号 `51`，HEAD 行号 `48`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[48]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`- **`main`**：关键版本存档点，仅 `dev → main` via `--no-ff``
- **disposition**：`USER_DECISION`
- **review_basis**：判据：`grep -n '参考性、非约束性' CLAUDE.md` → L21、L92；`grep -n 'historical' CLAUDE.md` → L32、L34、L94；`grep -n '<a id="req-gov-4">' openspec/specs/governance/spec.md` → L174；`ls scripts/ | grep -i ticket` → 仅 lint_ticket_annotation_form.py（只守形式不守取值）。来源裁决=STILL_REAL（ledger-verdict-field）。重开条件：ticket 漂移守卫 change 归档后若残余仍可被 lint 复现，则重新入桶。
- **review_note**：治理张力在 HEAD 仍逐字成立：CLAUDE.md L21 仍把 wayfinder/map.md + 23 tickets 定为「参考性、非约束性」，L92 的 2026-08-21 裁决同向；同时 L32/L34 与 L94 仍要求 ticket 端维护 (historical, …) 标注并引用 governance req-gov-4，req-gov-4 条款仍在。残余已收敛为单一可机械化缺口（ticket 的量词＋数值漂移无守卫），但两条规则的并置未消解。
- **evidence_digest**：`3afa5621f1ba1b36af3c2bbfef3bdfb312b968d0a9d00ec332f91ed8f2e26d95`

### topic1-A | UD-05 | beta_effective 对 γ 不可微，训练性论证依赖该通路

- **id**：`UD-05`（清单 `topic1-A`，桶 `user-decision`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`PARTIALLY_REAL` → **verdict_after**：`PARTIALLY_REAL`
- **location_file**：`src/decompmoe/schedule.py`，pin 行号 `171`，HEAD 行号 `239`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[239]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`return torch.tensor(float(beta_raw.clamp(min=1.0, max=cap).item()))`
- **disposition**：`USER_DECISION`
- **review_basis**：判据：`git show HEAD:src/decompmoe/schedule.py | sed -n '239p'` 逐字见 leaf tensor 返回；`git show HEAD:openspec/specs/wayfinder/spec.md | sed -n '718,726p'` 逐字见该 Scenario；`git show HEAD:src/decompmoe/beta.py | sed -n '66,76p'` 见可微原语。来源裁决=PARTIALLY_REAL（ledger-verdict-field），主体成立、诉求已闭合，本轮不再欠动作。
- **review_note**：可观察事实仍成立但 spec 侧诉求已闭合：schedule.py 的 beta_effective 仍返回 leaf tensor（`return torch.tensor(float(beta_raw.clamp(...).item()))`），Phase 1–3 的 γ→β^eff 梯度仍为 0；而 HEAD wayfinder 已具名 Scenario「The γ gradient path exists only from Phase 4 onward」逐字写明 ∂β^eff/∂γ ≡ 0 for phases 1–3、Phase-4 重置点斜率 240/31，并要求 beta_effective 保持 gamma_p: float/leaf tensor——原条目要求的「spec 侧澄清」已落地，余下成分是设计如此。 本条进入待裁决表仅为请用户确认「撤案」这一裁定本身；技术诉求已闭合。
- **evidence_digest**：`1c3d3dcee6c421c1a30352739f535e5d9fa19a847ed7197b9d94db148c78b27e`

### topic1-A | UD-06 | 312 行审计台账从未回流主干且与主干分叉

- **id**：`UD-06`（清单 `topic1-A`，桶 `user-decision`）
- **topic / list**：`topic-1` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`STILL_REAL`
- **location_file**：`REVIEW-LEDGER.md`，pin 行号 `None`，HEAD 行号 `None`
- **location_status_at_head**：`WORKTREE_PRESENT` —— 目录级/模块级定位；该制品位于 .audit/wayfinder-opsx-code-review/REVIEW-LEDGER.md（未纳入版本控制，无 pin 版本可比对）
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`USER_DECISION`
- **review_basis**：判据：`git rev-parse --verify audit/sdd-review-2026-09-04` → f8e5b26；`git show audit/sdd-review-2026-09-04:REVIEW-LEDGER.md | wc -l` → 312；`git ls-tree -r dev --name-only | grep -c 'REVIEW-LEDGER.md'` → 0；`git diff --numstat dev audit/sdd-review-2026-09-04 -- REVIEW-LEDGER.md` → `312 0`；`git rev-list --left-right --count audit/sdd-review-2026-09-04...dev` → `1 290`。来源裁决=STILL_REAL（ledger-verdict-field）。
- **review_note**：台账仍未回流主干：分支 audit/sdd-review-2026-09-04 @ f8e5b26 上 REVIEW-LEDGER.md 为 312 行，dev 树中该路径计数 0；与 dev 比差异量为 `312 增 0 删`（纯新增，非条目原述的 201 增 63 删），分叉形态为该分支比 dev 少 1 个独有 commit、dev 领先 290（left-right = 1/290），即 dev 历史上的侧支而非无关分叉。
- **evidence_digest**：`3db246edd6ff36ac12c3b30d52ee81c07bf65299e5d40a57fd28703289180b6d`

### topic1-B | DF-01 | 三个变异源码副本因 hook 阻塞未清理，至今仍在磁盘上

- **id**：`DF-01`（清单 `topic1-B`，桶 `direct-fix`）
- **topic / list**：`topic-1` / `B`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`UNVERIFIABLE`
- **location_file**：`audit/mut1/metrics.py`，pin 行号 `0`，HEAD 行号 `None`
- **location_status_at_head**：`ABSENT_UNREACHABLE` —— 该路径从未纳入版本控制，且当前工作树（含审计根目录）中不可达
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：来源裁决=STILL_REAL（ledger-verdict-field）；本批 special facts：坐标 ABSENT_UNREACHABLE ⇒ 判 UNVERIFIABLE（弃权），不得转 NEVER_EXISTED。实测命令：`find . -maxdepth 6 -name 'mut[0-9]' -print`（0 行）、`find . -maxdepth 6 -name '_mut4_scripts' -print`（0 行）、`find . -maxdepth 6 -name '_ur_probe_plugin.py' -print`（0 行）、`find . -maxdepth 6 -name '_final_report_full.md' -print`（0 行）。仓内可核的后续记录：`openspec/changes/archive/2026-10-05-audit-df-list-fact-corrections/design.md` D2（实测 13 棵副本树、每棵 476 文件，且清单所引 `audit/mut1/metrics.py` 路径本身不存在）与 `tasks.md` 2.2（13/13 已删除，rm exit 0）——该记录描述的是审计方机器的磁盘态，本仓无法复核。
- **review_note**：被引坐标 `audit/mut1/metrics.py`（变异副本目录 audit/mut1）在本仓不可达：`find . -maxdepth 6 -name 'mut[0-9]' -print` 0 命中，`.audit/wayfinder-opsx-code-review/` 下只有 context/、lists/、_work/、README.md、REVIEW-LEDGER.md，无任何 mut1/mut4/mut7 副本树。缺的是「这些 harness 当时显示了什么」，不是「副本不在」，故不作证伪。条目称副本带变异、在副本目录里跑 pytest 会得到相反结论，这两点只能由审计方在自己机器上重跑 mutation harness 定案。 重开条件：拿到该坐标在本机/审计树的可复算判据（审计方重跑原命令或提供可核的 commit 证据）后即可定案。
- **evidence_digest**：`04efb5be0469e2e6b777748e7f80efb25a1a2f91f475e91a31e666b15bed62c0`

### topic1-B | DF-02 | 报告 §11.2 的变异副本目录 mut1 仍存在于磁盘，含 476 个文件

- **id**：`DF-02`（清单 `topic1-B`，桶 `direct-fix`）
- **topic / list**：`topic-1` / `B`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`UNVERIFIABLE`
- **location_file**：`C:/Users/LamKo/.claude/projects/D--myProject-DecompMoE/a553f54e-8635-46b2-a435-55d871698d88/audit/mut1`，pin 行号 `0`，HEAD 行号 `None`
- **location_status_at_head**：`ABSENT_UNREACHABLE` —— 坐标指向本机之外或以省略号缩写，无法在此取证
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：来源裁决=STILL_REAL（ledger-verdict-field）；本批 special facts：ABSENT_UNREACHABLE ⇒ UNVERIFIABLE（弃权，不作证伪）。实测命令：`find . -maxdepth 6 -name 'mut[0-9]' -print`（0 行）、`ls .audit/wayfinder-opsx-code-review/`（无 mut1）。事实更正来源：`openspec/changes/archive/2026-10-05-audit-df-list-fact-corrections/design.md` D2「纠正四：DF-02 的『.git 子树』不成立」与「纠正二：范围低报（实有 13 棵）」。
- **review_note**：被引坐标 `C:/Users/LamKo/.claude/projects/D--myProject-DecompMoE/a553f54e-8635-46b2-a435-55d871698d88/audit/mut1` 指向审计方本机（Windows 路径），在本仓不可达：`.audit/` 下无 mut1 目录。条目所称「完整副本含 .git / .codegraph / .pytest_cache / .claude 子树」在本仓无从核对；仓内归档记录 `openspec/changes/archive/2026-10-05-audit-df-list-fact-corrections/design.md` D2 更正了这条：.git 是 57 字节的 gitdir 指针文件而非子树，且实际副本树为 13 棵而非 1 棵。 重开条件：拿到该坐标在本机/审计树的可复算判据（审计方重跑原命令或提供可核的 commit 证据）后即可定案。
- **evidence_digest**：`39e96a346a2ea25ac3f98faf13464b903271d596c2a86ec6bb74a325ce3fe38f`

### topic1-B | DF-03 | 变异副本目录 mut4 仍存在，含 476 个文件与 3 个伴生脚本

- **id**：`DF-03`（清单 `topic1-B`，桶 `direct-fix`）
- **topic / list**：`topic-1` / `B`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`UNVERIFIABLE`
- **location_file**：`.../audit/mut4`，pin 行号 `0`，HEAD 行号 `None`
- **location_status_at_head**：`ABSENT_UNREACHABLE` —— 坐标指向本机之外或以省略号缩写，无法在此取证
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：来源裁决=STILL_REAL（ledger-verdict-field）；本批 special facts：ABSENT_UNREACHABLE ⇒ UNVERIFIABLE（弃权）。实测命令：`find . -maxdepth 6 -name 'mut[0-9]' -print`（0 行）、`find . -maxdepth 6 -name '_mut4_scripts' -print`（0 行）。事实更正来源：`openspec/changes/archive/2026-10-05-audit-df-list-fact-corrections/design.md` D2「纠正五：DF-03 的『3 个伴生脚本』含一个 .pyc」。
- **review_note**：被引坐标 `.../audit/mut4` 指向审计方本机，本仓不可达：`find . -maxdepth 6 -name 'mut[0-9]' -print` 0 命中。条目称 mut4 内 `mut4/src/decompmoe/sphere.py` 带变异且伴生目录 `_mut4_scripts` 有 3 个文件——两者均只存在于审计方机器。仓内归档记录还指出清点口径本身有误：`_mut4_scripts` 的 3 个文件里 `__pycache__/probe_plugin.cpython-313-pytest-9.1.1.pyc` 是编译产物，手写脚本为 2 个。 重开条件：拿到该坐标在本机/审计树的可复算判据（审计方重跑原命令或提供可核的 commit 证据）后即可定案。
- **evidence_digest**：`176ab1cd875532ba1893baef1bb22a21275ae480fe634c86aa36020058af2be4`

### topic1-B | DF-04 | 变异副本目录 mut7 仍存在，含 476 个文件与伴生探针脚本

- **id**：`DF-04`（清单 `topic1-B`，桶 `direct-fix`）
- **topic / list**：`topic-1` / `B`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`UNVERIFIABLE`
- **location_file**：`.../audit/mut7`，pin 行号 `0`，HEAD 行号 `None`
- **location_status_at_head**：`ABSENT_UNREACHABLE` —— 坐标指向本机之外或以省略号缩写，无法在此取证
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：来源裁决=STILL_REAL（ledger-verdict-field）；本批 special facts：ABSENT_UNREACHABLE ⇒ UNVERIFIABLE（弃权）。实测命令：`find . -maxdepth 6 -name 'mut[0-9]' -print`（0 行）、`find . -maxdepth 6 -name '_ur_probe_plugin.py' -print`（0 行）。事实更正来源：`openspec/changes/archive/2026-10-05-audit-df-list-fact-corrections/design.md` D2「纠正一：清单引用的路径全部不存在」。
- **review_note**：被引坐标 `.../audit/mut7` 指向审计方本机，本仓不可达：`find . -maxdepth 6 -name 'mut[0-9]' -print` 0 命中。条目称 mut7 内 `mut7/src/decompmoe/gating.py` 带变异、伴生探针 `_ur_probe_plugin.py` 在——两者均不可及。归档记录同样指出：清单所引 `audit/mut7/gating.py` 路径本身不存在，真实路径多一层 `src/decompmoe/`。 重开条件：拿到该坐标在本机/审计树的可复算判据（审计方重跑原命令或提供可核的 commit 证据）后即可定案。
- **evidence_digest**：`fcf73e3ab0567cdfb426b0fa47bb0c8f78ffb532c89ad67f8cbbf17ece668d40`

### topic1-B | DF-05 | 4 个 agent 的变异源码副本未能清理，仍在磁盘上

- **id**：`DF-05`（清单 `topic1-B`，桶 `direct-fix`）
- **topic / list**：`topic-1` / `B`
- **severity_before**：`MEDIUM` → **severity_after**：`MEDIUM`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`UNVERIFIABLE`
- **location_file**：`_final_report_full.md`，pin 行号 `1652`，HEAD 行号 `None`
- **location_status_at_head**：`ABSENT_UNREACHABLE` —— 该路径从未纳入版本控制，且当前工作树（含审计根目录）中不可达
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：来源裁决=STILL_REAL（ledger-verdict-field）；本批 special facts：ABSENT_UNREACHABLE ⇒ UNVERIFIABLE（弃权）。实测命令：`find . -maxdepth 6 -name '_final_report_full.md' -print`（0 行）、`ls .audit/wayfinder-opsx-code-review/`。行号更正来源：`openspec/changes/archive/2026-10-05-audit-df-list-fact-corrections/design.md` D3「纠正一：行号错（实际 1662 行）」；处置按本批 special facts 取 USER_DECISION，实体性质记为「审计报告自身文本，位于 gitignored 的 .audit 树内，本轮不可编辑」。
- **review_note**：被引坐标 `_final_report_full.md:1652`（审计报告 §11 第 9 条正文）在本仓不可达：`find . -maxdepth 6 -name '_final_report_full.md' -print` 0 命中；`.audit/` 是被 .gitignore 排除的审计树，报告本体不在其中。本条的残余实体是审计报告自己的文字（gitignored、本轮不改），按本批口径转人工：审计需自行确认清理是否已落地并修正报告行号——归档记录 D3 已更正该行为 1662 行（1652 行是无关的另一条）。 重开条件：拿到该坐标在本机/审计树的可复算判据（审计方重跑原命令或提供可核的 commit 证据）后即可定案。
- **evidence_digest**：`857e5e48b2f0cc450f5751dae02bc30b13faa5c2c2452e25dac4aea5148316e3`

### topic1-B | DF-06 | 三个变异副本的伴生脚本目录 _mut4_scripts 与探针脚本 _ur_probe_plugin.py 均在磁盘上

- **id**：`DF-06`（清单 `topic1-B`，桶 `direct-fix`）
- **topic / list**：`topic-1` / `B`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`UNVERIFIABLE`
- **location_file**：`.../audit/_mut4_scripts`，pin 行号 `0`，HEAD 行号 `None`
- **location_status_at_head**：`ABSENT_UNREACHABLE` —— 坐标指向本机之外或以省略号缩写，无法在此取证
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：来源裁决=STILL_REAL（ledger-verdict-field）；本批 special facts：ABSENT_UNREACHABLE ⇒ UNVERIFIABLE（弃权）。实测命令：`find . -maxdepth 6 -name '_mut4_scripts' -print`（0 行）、`find . -maxdepth 6 -name '_ur_probe_plugin.py' -print`（0 行）。对照记录：`openspec/changes/archive/2026-10-05-audit-df-list-fact-corrections/design.md` D4（两条伴生路径在审计方机器上大小与时间戳逐字相符，但未读取执行以确认其可重建对应变异）。
- **review_note**：被引坐标 `.../audit/_mut4_scripts` 与 `audit/_ur_probe_plugin.py` 均指向审计方本机，本仓不可达：`find . -maxdepth 6 -name '_mut4_scripts' -print` 与 `find . -maxdepth 6 -name '_ur_probe_plugin.py' -print` 各 0 行。条目称前者 3 个文件、后者 807 字节、时间戳 Oct 1 00:18——字节数与时间戳都无法在本仓复核。 重开条件：拿到该坐标在本机/审计树的可复算判据（审计方重跑原命令或提供可核的 commit 证据）后即可定案。
- **evidence_digest**：`05378403e5fe24efb8474803d687956e218ee0961908a13db394ef3d0f29402b`

### topic1-B | DF-07 | 4 个陈旧分支与一个未清理的 worktree 注册

- **id**：`DF-07`（清单 `topic1-B`，桶 `direct-fix`）
- **topic / list**：`topic-1` / `B`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`PARTIALLY_REAL`
- **location_file**：`CLAUDE.md`，pin 行号 `52`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`DIRECT_FIX`
- **review_basis**：来源裁决=STILL_REAL（ledger-verdict-field）；HEAD 实测命令：`git branch -a -vv`、`git worktree list`、`git branch --merged dev`、`ls .git/worktrees`。修复过程记录见 `openspec/changes/archive/2026-10-05-audit-df-list-fact-corrections/design.md` D7 与 `tasks.md` 3.1–3.5（勾选，worktree remove 与分支删除均已执行）。分支/工作树删除不经由本仓 commit，故不记 FIXED_BY_COMMIT；残留一项属仓库卫生，可直接修（`git branch -d review/fix-math-consistency-audit-2026-08`，不动远端）。
- **review_note**：四类残留中三个实例在 HEAD 已不存在：`git branch -a -vv` 无 `worktree-agent-aaca167863d597599` / `worktree-agent-ae19e963fe5074bcf` / `feat/auto-20260904-b6fca17d` / `worktree/quiet-forest-039d`；`git worktree list` 仅 1 项（主工作树），`ls .git/worktrees` 报 No such file or directory，即「未 prune 的 worktree 注册」亦已清除。仓内记录 `openspec/changes/archive/2026-10-05-audit-df-list-fact-corrections/tasks.md` 3.1–3.5 已勾选（先 remove worktree 再删分支，两个孤儿分支用 -D 删除）。仍存一类同型残留：`git branch --merged dev` 列出 `review/fix-math-consistency-audit-2026-08`（532f853，已合入 dev 未删除；origin 同名分支仍在，故归档 change 明确把删除划出本轮范围）。故条目主体已消解，但「已合未删」这一类仍有活实例，范围需收窄。
- **evidence_digest**：`bb68dd68bcb853b6a075db36606af0192d5b95c1796456480131d818f5d6c689`

### topic1-B | DF-08 | req-17 的 0.83% 浮点比率 claim 在 tests 全目录无对账

- **id**：`DF-08`（清单 `topic1-B`，桶 `direct-fix`）
- **topic / list**：`topic-1` / `B`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/wayfinder/spec.md`，pin 行号 `382`，HEAD 行号 `382`
- **location_status_at_head**：`SAME_CONTENT` —— 被引行在 pin 与 HEAD 逐字相同
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：修复 commit f6461d7（2026-10-02，'fix(a2-errata): correct the A-2 spec defects, then repair the math that correction broke'），为 HEAD 祖先且在 pin 6593a06 之后；实测命令：`git log --oneline -S'66_336' -- openspec/specs/wayfinder/spec.md`（仅 f6461d7）、`git show 6593a06:openspec/specs/wayfinder/spec.md | grep -n '0\.83'`（383 行）、`grep -n '0\.83' openspec/specs/wayfinder/spec.md`（405 行，prior 标注）、`grep -n '66_336' tests/test_config.py`、`grep -n '0.001977' tests/test_extraction.py`。另见 `openspec/changes/archive/2026-10-05-audit-df-list-fact-corrections/design.md` D5（判定该条为 FALSE：行号错 19 行、实体已在源头根除、前提 0.05% 守护不存在）。
- **review_note**：缺陷已在源头根除。pin 态 req-17 正文写的是 live 值 `33_040 MACs = 66_080 FLOPs` / `~0.83%`（`git show 6593a06:openspec/specs/wayfinder/spec.md` 中该行在 383 行，条目锚点 382 落在一行空白上，pin 与 HEAD 的 382 行都是空行）。HEAD 的 `grep -n '0\.83' openspec/specs/wayfinder/spec.md` 只命中 405 行，且该行已把 0.83% 显式标为 prior（「the prior 33_040 MACs = 66_080 FLOPs / ~0.83% omitted the step-(3) cross-head mean」），live 闭式改为 `33_168 MACs = 66_336 FLOPs` / `~1.22%`（req-17 anchor 在 401 行）。守护已存在：tests/test_config.py:196 `assert extract_c_flops == 66_336`、tests/test_config.py:172 `assert net_delta == 288`、tests/test_extraction.py:286 `pytest.approx(0.001977, abs=1e-6)`。条目前提「同组 0.05% 也有守护」不成立：该值与其测试被 2026-10-02-audit-a2-errata 故意替换为 0.436%，由 test_flops_routing_cross_req_net_delta_288 守护。 重开条件：拿到该坐标在本机/审计树的可复算判据（审计方重跑原命令或提供可核的 commit 证据）后即可定案。
- **evidence_digest**：`0553280cb0724c01e43e5285d8e728276a05e5db583ab36301d0590aa234ef11`

### topic1-B | DF-09 | 未跟踪的 _staged/ 含 wayfinder spec.md 重复副本

- **id**：`DF-09`（清单 `topic1-B`，桶 `direct-fix`）
- **topic / list**：`topic-1` / `B`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`PARTIALLY_REAL` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`.gitignore`，pin 行号 `37`，HEAD 行号 `37`
- **location_status_at_head**：`SAME_CONTENT` —— 被引行在 pin 与 HEAD 逐字相同
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`.audit`
- **disposition**：`NO_ACTION`
- **review_basis**：修复 commit 92a937a（2026-10-05，'chore(gitignore): ignore root-level audit scratch so "git add ." cannot sweep it in'），为 HEAD 祖先且在 pin 6593a06 之后；实测命令：`ls -d _staged`（不存在）、`git ls-files --others --exclude-standard`（36 项，全在本轮两个待落地 change 目录内）、`git ls-files --others --exclude-standard | grep -v '^openspec/changes/2026-10-25-'`（0）、`git log -1 --format='%h %ad %s' --date=short 92a937a`、`git show --stat 92a937a`（.gitignore +14 行）。另见 `openspec/changes/archive/2026-10-05-audit-df-list-fact-corrections/design.md` D8（`_staged/` 不存在、从未入库、未跟踪 spec.md 副本 0 命中）与 `tasks.md` 4.1–4.3（.gitignore 补模式已落地）。
- **review_note**：实体在 HEAD 不存在，且残留的结构风险已由 commit 关闭。`_staged/` 不存在：`ls -d _staged` → No such file or directory，且从未入库。未跟踪文件中唯一的 spec.md 是 `openspec/changes/2026-10-25-add-ticket-drift-guard/specs/governance/spec.md`（58 行的 spec delta，首行为 '# Spec Delta' + '## ADDED Requirements'），不是 live spec 的重复副本；`git ls-files --others --exclude-standard | grep -v '^openspec/changes/2026-10-25-'` → 0，即「未跟踪垃圾 + `git add .` 会把 spec 副本扫进版本控制」这一组合已不成立——`.gitignore` 现有 root-anchored 模式（46–54 行）覆盖根级 scratch。 重开条件：拿到该坐标在本机/审计树的可复算判据（审计方重跑原命令或提供可核的 commit 证据）后即可定案。
- **evidence_digest**：`2d489e67a6b0dfd41fa6cdf589c803106b4f2b8bb342d7b7e347d63485232ba8`

### topic1-B | UD-01 | main 与 dev 无共同祖先，dev → main --no-ff 当前不可执行

- **id**：`UD-01`（清单 `topic1-B`，桶 `user-decision`）
- **topic / list**：`topic-1` / `B`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`STILL_REAL`
- **location_file**：`CLAUDE.md`，pin 行号 `51`，HEAD 行号 `48`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[48]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`- **`main`**：关键版本存档点，仅 `dev → main` via `--no-ff``
- **disposition**：`USER_DECISION`
- **review_basis**：来源裁决=STILL_REAL（ledger-verdict-field）；HEAD 实测命令：`git merge-base main dev; echo exit=$?`（1）、`git rev-list --count main`、`git rev-list --count dev`、`git rev-list --count main..dev`、`git show 051f247 --stat`（2 files）。A-8 桶另由 `openspec/changes/2026-10-25-audit-reverification-ledger-and-ud-bucket-closure/evidence/ud-bucket-closure.md` §1 UD-01 单独收口（维持推迟），本行只按本条目证据设定；重开条件：main 与 dev 出现共同祖先，或用户改判「仅维护 dev」并据此修订 CLAUDE.md §4。
- **review_note**：拓扑事实未变：`git merge-base main dev` 退出码 1（无共同祖先），`git rev-list --count main` = 1、`git rev-list --count dev` = 330、`git rev-list --count main..dev` = 330，main 的 root 仍是 `051f247 Initial commit`（只含 .gitignore 与 LICENSE）。条目正文记的「174/174」已过期——该计数随 dev 前进变为 330/330，结论（分母退化为全量）未变。审计已登记用户此前选择「仅 push dev」，本轮维持推迟，不擅自建立 main 通道。
- **evidence_digest**：`b4a4540b09e8ac7c69f877e8f1ab13fef5507019783ee6bfc9a5caa15df22d75`

### topic1-B | UD-02 | release 分支与任何 tag 都不存在

- **id**：`UD-02`（清单 `topic1-B`，桶 `user-decision`）
- **topic / list**：`topic-1` / `B`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`PARTIALLY_REAL` → **verdict_after**：`PARTIALLY_REAL`
- **location_file**：`CLAUDE.md`，pin 行号 `52`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`USER_DECISION`
- **review_basis**：来源裁决=PARTIALLY_REAL（ledger-verdict-field）→ 依 HEAD 事实改判 STILL_REAL；HEAD 实测命令：`git branch -a`（无 release）、`git tag | wc -l`（0）。A-8 桶另由 evidence/ud-bucket-closure.md §1 UD-02 单独收口（维持推迟）；重开条件：出现第一次正式发版（release 分支存在且带 tag），或用户改判「不保留出埠通道」。 ｜ 跨清单同 id 行对齐：对照 topic1-A 同 id 行的复核与 `evidence/ud-bucket-closure.md` 的收口裁定。
- **review_note**：同 id 行取同一裁定（收口记录 `evidence/ud-bucket-closure.md` 的口径）：本地事实复现且未变——`git branch --list release` 为空、`git branch -r --list '*/release'` 为空、`git tag | wc -l` 为 0；但远端 tag 因 `git ls-remote --tags origin` 缺凭据（publickey 失败）**不可判定**，故「仓库 tag 数为零」只能限定在本地，维持 PARTIALLY_REAL。
- **evidence_digest**：`beef62539e2fb9f1345530af4a265356887c79ac53e572ea95c0737bb57ae772`

### topic1-B | UD-03 | run d53 的 pin agent hand-back 触发了不可逆本地销毁告警

- **id**：`UD-03`（清单 `topic1-B`，桶 `user-decision`）
- **topic / list**：`topic-1` / `B`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`STILL_REAL`
- **location_file**：`workflows/wf_fd517ac0-d53.json`，pin 行号 `0`，HEAD 行号 `None`
- **location_status_at_head**：`ABSENT_UNREACHABLE` —— 该路径从未纳入版本控制，且当前工作树（含审计根目录）中不可达
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`USER_DECISION`
- **review_basis**：来源裁决=STILL_REAL（ledger-verdict-field），但存在更晚的显式复验：`.audit/wayfinder-opsx-code-review/lists/errata-ud-bucket-2026-10-10.md`「UD-03 — 证据不可及（pending-evidence，非撤案）」，与 evidence/ud-bucket-closure.md §1 UD-03（判 UNVERIFIABLE）。后者所记 NO_ACTION 是「本轮无可执行动作 + 登记重开条件」，不是证伪。实测命令：`ls -d workflows`、`git ls-files | grep -c 'wf_'`、`git log --oneline --all -- 'workflows/wf_fd517ac0-d53.json'`。A-8 桶由该 closure 单独收口，本行只按本条目证据设定。 ｜ 跨清单同 id 行对齐：对照 topic1-A 同 id 行的复核与 `evidence/ud-bucket-closure.md` 的收口裁定。
- **review_note**：同 id 行取同一裁定，并**更正本行的取证范围**：仓内 `ls -d workflows` 为空只说明该 workflow 不在仓库内，不能证明证据不可及。证据实际在本机可达——`~/.claude/projects/-home-bra1n0-myProject-DecompMoE/a553f54e-…/workflows/wf_fd517ac0-d53.json`（268 263 B）的 `logs[0]/[3]/[4]` 三条 hand-back 逐字带 `SECURITY WARNING [Irreversible Local Destruction]`，故本条是**已证实、待用户裁定**，不是弃权。
- **evidence_digest**：`adc138f2d8374b4a50817b0bfaa158d39479409dbd8a96ef2ba11c5080d44e39`

### topic1-B | UD-04 | CLAUDE.md 对 ticket 同时声明非约束与必须维护

- **id**：`UD-04`（清单 `topic1-B`，桶 `user-decision`）
- **topic / list**：`topic-1` / `B`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`STILL_REAL`
- **location_file**：`CLAUDE.md`，pin 行号 `51`，HEAD 行号 `48`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[48]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`- **`main`**：关键版本存档点，仅 `dev → main` via `--no-ff``
- **disposition**：`USER_DECISION`
- **review_basis**：来源裁决=STILL_REAL（ledger-verdict-field）；HEAD 实测命令：`grep -n 'wayfinder/map.md' CLAUDE.md`（21）、`grep -n '非约束' CLAUDE.md`（92、94）、`grep -n 'req-gov-4' openspec/specs/governance/spec.md`（174 为 anchor 行）。坐标更正依据 `.audit/wayfinder-opsx-code-review/lists/errata-ud-bucket-2026-10-10.md` UDE-6「:51 只是 §4 的 dev 行，不是这三个落点」。A-8 桶另由 evidence/ud-bucket-closure.md §1 UD-04 单独收口（残余交漂移守卫 change，语义选择属用户裁决）。
- **review_note**：张力的两端在 HEAD 都还在：`CLAUDE.md:21` 把 `wayfinder/map.md` + 23 tickets 列为真相源第 4 档「参考性、非约束性」；`CLAUDE.md:92`（§8 2026-08-21 裁决）同向；`CLAUDE.md:94`（§8「非约束性」的确切含义）仍要求 ticket 端维护 `(historical, …)` 标注；`openspec/specs/governance/spec.md:174` 的 `req-gov-4` 仍把该维护义务形式化为硬义务。条目坐标 `CLAUDE.md:51` 指错落点（那是 §4 的 dev 行，不是三个落点），本批机械坐标（CLAUDE.md:48 → §4 表 main 行）也落在 UD-01 的条款上。残余（维护义务无责任人/检查点）由待落地的 `2026-10-25-add-ticket-drift-guard` 承接；「是否继续要求维护 ticket」仍是语义选择，本轮不代为决定。
- **evidence_digest**：`3afa5621f1ba1b36af3c2bbfef3bdfb312b968d0a9d00ec332f91ed8f2e26d95`

### topic1-B | UD-05 | beta_effective 对 γ 不可微，训练性论证依赖该通路

- **id**：`UD-05`（清单 `topic1-B`，桶 `user-decision`）
- **topic / list**：`topic-1` / `B`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`PARTIALLY_REAL` → **verdict_after**：`PARTIALLY_REAL`
- **location_file**：`src/decompmoe/schedule.py`，pin 行号 `171`，HEAD 行号 `239`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[239]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`return torch.tensor(float(beta_raw.clamp(min=1.0, max=cap).item()))`
- **disposition**：`USER_DECISION`
- **review_basis**：PROTOCOL §1 NEVER_EXISTED（条款本已写明，属结构性反证），structural_disproof=true；来源裁决=PARTIALLY_REAL，但更晚的显式复验 `.audit/wayfinder-opsx-code-review/lists/errata-ud-bucket-2026-10-10.md`「UD-05 — 撤案（已记录的设计选择被重复上报）」与 evidence/ud-bucket-closure.md §1 UD-05（判 NEVER_EXISTED、处置 NO_ACTION）覆盖之。实测命令：`grep -n 'The γ gradient path exists only from Phase 4 onward' openspec/specs/wayfinder/spec.md`（722）、`sed -n '725,726p' openspec/specs/wayfinder/spec.md`、`grep -n 'def beta_effective' src/decompmoe/schedule.py`（185）。缺陷主体不存在，severity 置空（同 topic-2 先例 decisions-topic2-A.json 的 FIX-034）。A-8 桶由该 closure 单独收口。 ｜ 跨清单同 id 行对齐：对照 topic1-A 同 id 行的复核与 `evidence/ud-bucket-closure.md` 的收口裁定。
- **review_note**：同 id 行取同一裁定，并**更正分类**：spec 侧诉求已闭合（wayfinder spec L722-726 具名 Scenario「The γ gradient path exists only from Phase 4 onward」，并写明 Phase 1–3 的 ∂β^eff/∂γ ≡ 0）；但条目所指的观察事实（Phase 1–3 无 γ→β^eff 梯度通路）**仍然成立且是设计如此**——按「撤案 ≠ 证伪」，不得记 `NEVER_EXISTED`，故为 `PARTIALLY_REAL`：被撤的是诉求，不是观察。
- **evidence_digest**：`1c3d3dcee6c421c1a30352739f535e5d9fa19a847ed7197b9d94db148c78b27e`

### topic1-B | UD-06 | 312 行审计台账从未回流主干且与主干分叉

- **id**：`UD-06`（清单 `topic1-B`，桶 `user-decision`）
- **topic / list**：`topic-1` / `B`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`STILL_REAL` → **verdict_after**：`STILL_REAL`
- **location_file**：`REVIEW-LEDGER.md`，pin 行号 `0`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 行号 0 超出 .audit/wayfinder-opsx-code-review/REVIEW-LEDGER.md 的行数范围
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`USER_DECISION`
- **review_basis**：来源裁决=STILL_REAL（ledger-verdict-field）→ 依 HEAD 实测改判 PARTIALLY_REAL；更晚的显式复验 `.audit/wayfinder-opsx-code-review/lists/errata-ud-bucket-2026-10-10.md` UDE-3（差异量 201/63 为假）与 UDE-4（「已分叉」为假），以及 evidence/ud-bucket-closure.md §1 UD-06（判 PARTIALLY_REAL，处置用户裁决：台账本体是否以何种形态回流版本控制）。实测命令如 note 所列（git merge-base / git rev-list --left-right --count / git diff --numstat / git ls-tree -r dev / diff 逐字节比对）。A-8 桶由该 closure 单独收口。 ｜ 跨清单同 id 行对齐：对照 topic1-A 同 id 行的复核与 `evidence/ud-bucket-closure.md` 的收口裁定。
- **review_note**：同 id 行取同一裁定：「从未回流主干」成立（分支 `audit/sdd-review-2026-09-04` @ `f8e5b26` 上 `REVIEW-LEDGER.md` 312 行，dev 树计数 0）；两处事实陈述已更正——差异量实为 **312 增 0 删**（非 201 增 63 删），分叉形态实为 dev 的**严格祖先 + 1 commit**（`left-right 1/290`）而非无关分叉；实体仍在，故为 `STILL_REAL`。
- **evidence_digest**：`54b32e9440b4c9dd770f11bd6018a688d01912f765382b66043f8cd74f21758c`

### topic2-A | FIX-001 | CRITICAL

- **id**：`FIX-001`（清单 `topic2-A`，桶 `opsx-change`）
- **topic / list**：`topic-2` / `A`
- **severity_before**：`CRITICAL` → **severity_after**：`CRITICAL`
- **verdict_before**：`—` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`tests/`，pin 行号 `None`，HEAD 行号 `None`
- **location_status_at_head**：`SAME_CONTENT` —— 目录级/模块级定位，无有效行号
- **criterion_command**：`git show HEAD:tests/*.py`
- **criterion_note**：命令退出码 0 但输出为空：不能据此断言「无发现」（命令本身可能无效，例如 `git show` 不做通配符展开）
- **criterion_exit**：`0`  ·  **criterion_output_digest**：`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：判据命令（AST 口径，ast.Call 且 func 渲染为 allclose）：遍历 git ls-tree dde0e1d/HEAD 的 tests/**/*.py → pin 48 处调用点、含 rtol 0 处、完全不给容差 3 处（test_extraction.py / test_extraction_phase.py / test_gating.py 各 1），HEAD 47 处调用点、含 rtol 47 处、完全不给容差 0 处；git grep -n 'allclose(' HEAD -- src/ → 仅 src/decompmoe/sphere.py:596 一处，带 rtol=0.0；python3 scripts/lint_no_implicit_relative_tolerance.py → exit 0「OK (46 file(s) scanned, every comparison declares its relative term)」；git merge-base --is-ancestor dde0e1d df4a1d2 成立、git merge-base --is-ancestor df4a1d2 HEAD 成立、git log --oneline dde0e1d..HEAD | grep -c '^df4a1d2' = 1（落在观测窗口内）。来源 HEAD 复验=CLOSED_BY_COMMIT。
- **review_note**：缺陷实体在 HEAD 已被消解：tests/ 的 47 处 torch.allclose 调用点全部显式给出 rtol，省略 rtol 者 0 处、连 atol 都不给者 0 处，而 pin(dde0e1d) 时为 48 处调用点全部省略 rtol（其中 3 处无任何容差），修复由 commit df4a1d2 落地并配 scripts/lint_no_implicit_relative_tolerance.py 门禁（实跑 exit 0）。批次给的判据命令 `git show HEAD:tests/*.py` 不展开通配符、输出为空（摘要 e3b0c442… 为空串），该空摘要不构成证据，故以自行 AST 复算为准。
- **evidence_digest**：`46c450eb54e942d663bfa0ba62e884c576ad2a4328cde11fe821aca490f0af50`

### topic2-A | FIX-006 | MAJOR

- **id**：`FIX-006`（清单 `topic2-A`，桶 `opsx-change`）
- **topic / list**：`topic-2` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`—` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/metrics.py`，pin 行号 `152`，HEAD 行号 `159`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[159]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`if not per_expert_means:`
- **disposition**：`NO_ACTION`
- **review_basis**：git show HEAD:src/decompmoe/metrics.py | sed -n '159,162p' → 「if not per_expert_means:」/「return torch.full((), float("nan"), dtype=out_dtype)」；pin 态同分支（:152-153）为「return _ZERO」；同文件其余 _ZERO 返回位于 UR(:103)、D_chord(:174)、CG(:237) 三个不同函数，非 SP 聚合分支；git show HEAD:openspec/specs/wayfinder/spec.md | grep -n NaN → :580 与 :588 明文要求 aggregated SP 报为 NaN 且 MUST NOT 报为 0.0；git merge-base --is-ancestor dde0e1d 642d8e9 成立、git log --oneline dde0e1d..HEAD | grep -c '^642d8e9' = 1。来源 HEAD 复验=CLOSED_BY_COMMIT。
- **review_note**：全死 SP 的哨兵已由 0.0 换成 NaN：HEAD 的 src/decompmoe/metrics.py:159-162 在「if not per_expert_means:」分支返回 torch.full((), float("nan")), 不再与合法的活测量 0.0 在输出层相撞（wayfinder/spec.md:580/:588 亦明文要求如此）。修复 commit 642d8e9 落在 dde0e1d..HEAD 窗口内，故判 FIXED_BY_COMMIT；finding 记的 :152-153 已漂至 :159-162，那是坐标漂移而非缺陷残留。
- **evidence_digest**：`bcbee4d7be848f30c441d2c709234f75f3a7b18989d4ef8817c326637c0df747`

### topic2-A | FIX-007 | MAJOR

- **id**：`FIX-007`（清单 `topic2-A`，桶 `opsx-change`）
- **topic / list**：`topic-2` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`—` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`openspec/specs/wayfinder/spec.md`，pin 行号 `778`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：git show HEAD:openspec/specs/wayfinder/spec.md | sed -n '816,830p' → req-30 三处改写逐字在位（c ⟂ C is one WITNESS / is WRONG off the sphere / supremum over the closed range of β, not a value attained by any finite γ），并配专有 Scenario；git grep -n 'MUST be attained (not merely bounded above)' HEAD -- openspec/specs/wayfinder/spec.md → 0 命中（pin 态的旧句已不存在）；git merge-base --is-ancestor dde0e1d c568803 成立、git log --oneline dde0e1d..HEAD | grep -c '^c568803' = 1。来源 HEAD 复验=CLOSED_BY_COMMIT。
- **review_note**：三个子缺陷在 HEAD 同一 Requirement 内逐项落实：req-30（anchor :816）正文改为「c ⟂ C is one WITNESS, not a necessary condition」、「∂logit/∂C = β·c/‖C‖ is WRONG off the sphere（‖C‖=2 处返回一半的反例）」、「a supremum over the closed range of β, not a value attained by any finite γ」。pin 态旧句在 HEAD 命中 0 处，属被改写而非单纯漂移，故取 FIXED_BY_COMMIT 而非 MOVED。
- **evidence_digest**：`3d7dc21cb0fb366c4d02077bc7805c17975fe661e7501e96f1c1663dc46700bf`

### topic2-A | FIX-020 | MAJOR

- **id**：`FIX-020`（清单 `topic2-A`，桶 `opsx-change`）
- **topic / list**：`topic-2` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`—` → **verdict_after**：`PARTIALLY_REAL`
- **location_file**：`openspec/specs/governance/spec.md`，pin 行号 `None`，HEAD 行号 `None`
- **location_status_at_head**：`SAME_CONTENT` —— 目录级/模块级定位，无有效行号
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`OPENSPEC_CHANGE`
- **review_basis**：git show HEAD:openspec/specs/governance/spec.md | grep -n '<a id="req-gov-' → 15 个 anchor（req-gov-1..8、10..16；req-gov-13 在 :770、14 在 :786、15 在 :802、16 在 :818），无 req-gov-9；:774 逐字含「A comparator whose relative term defaults to absent (an absolute-only form) is not constrained by this Requirement」；:770 req-gov-13 正文为一般义务「MUST supply that parameter explicitly, and the supplied value MUST be derivable from the magnitude of the protected quantity and the precision the spec declares for it」；diff <(git show dde0e1d:... | sed -n '7,65p') <(git show HEAD:... | sed -n '7,66p') → 仅义务 3/4/7 三段文字订正，枚举结构未变；python3 scripts/lint_no_implicit_relative_tolerance.py → exit 0。来源 HEAD 复验=NARROWED（工具映射为 PARTIALLY_REAL）。
- **review_note**：主体成立但范围已收窄：F-01 类默认值缺陷现由 HEAD 的 req-gov-13/14/15/16（:770 起）承担一般义务并有 lint 门禁，但 req-gov-13 末句（:774）明文豁免 relative 项缺省的 absolute-only 比较器——那正是 FIX-029 所属类别——且 req-gov-1 仍是义务 1–7 的逐案枚举，故「推导」一支仍开、「枚举」一支已由别的 Requirement 闭合。
- **evidence_digest**：`427a387e5579b770f148bb751b4ff9c153bf6e3706a21b5aa743087a747b47bb`

### topic2-A | FIX-029 | MAJOR

- **id**：`FIX-029`（清单 `topic2-A`，桶 `audit-ledger`）
- **topic / list**：`topic-2` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`—` → **verdict_after**：`STILL_REAL`
- **location_file**：`tests/test_metrics.py`，pin 行号 `None`，HEAD 行号 `None`
- **location_status_at_head**：`SAME_CONTENT` —— 目录级/模块级定位，无有效行号
- **criterion_command**：`grep -rn '1e-10' src/`
- **criterion_note**：命令退出码 1（失败），输出不作为判据
- **criterion_exit**：`1`  ·  **criterion_output_digest**：`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- **measured_at_head**：`—`
- **disposition**：`AUDIT_LEDGER`
- **review_basis**：git show HEAD:tests/test_metrics.py | grep -n '1e-10' → :161「nonzero_count = int((eigvals > 1e-10).sum().item())」与 :166「assert eigvals[0].item() < 1e-10」，与 pin 同号同字；AST 解析该文件得两处均为 ast.Compare（裸标量比较），非 ast.Call，故不在 allclose/isclose/assert_close 一族内；git grep -n '1e-10' HEAD -- src/ → exit 1（零命中）；git grep -n '1e-10\|finfo' HEAD -- scripts/ → 零命中；python3 scripts/lint_no_implicit_relative_tolerance.py → exit 0（只覆盖带 rtol 参数的比较器族）；git show HEAD:tests/test_metrics.py | grep -n 'mci_centered_covariance_upper_endpoint_unreachable' → :135，测试函数仍在。来源 HEAD 复验=STILL_REPRODUCES。
- **review_note**：定阈机制缺陷在 HEAD 仍未修：tests/test_metrics.py:135 的测试未删，:161 与 :166 两处 `1e-10` 裸标量阈值与 pin 逐字相同，既无 dtype eps 推导，也不被任何 lint 覆盖（scripts/ 下 `1e-10`/`finfo` 零命中；relative-tolerance 门禁只管带 rtol 参数的比较器族），src/ 中亦零出现该字面量。
- **evidence_digest**：`211659c68d70ab915d1ab8740aa098235275dd0a388283d68f3fcc5bcdac92fd`

### topic2-A | FIX-034 | MINOR

- **id**：`FIX-034`（清单 `topic2-A`，桶 `opsx-change`）
- **topic / list**：`topic-2` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`—` → **verdict_after**：`NEVER_EXISTED`
- **location_file**：`openspec/specs/wayfinder/spec.md`，pin 行号 `263`，HEAD 行号 `267`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[267]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`The canonical configuration-layer API `canonical_voronoi_angle(num_experts: int, signature_dim: int) -> float` MUST return this closed-form value (computed via bisection on the equation, NOT via a har`
- **disposition**：`NO_ACTION`
- **review_basis**：结构性反证（条款本已写明 → NEVER_EXISTED）：git show dde0e1d:openspec/specs/decompmoe-skeleton/spec.md | sed -n '115p' 与 git show HEAD:openspec/specs/decompmoe-skeleton/spec.md | sed -n '115p' → 两处均逐字含「`A_i` MUST be estimated by seeded Monte-Carlo over `VORONOI_AREA_SAMPLES` uniform probes on `S^{d_c − 1}`, each assigned to its `argmax` site, with the sample count and the seed fixed as module constants (`1_000_000` and `20260929`) so the returned value is deterministic」；git grep -c 'seeded Monte-Carlo' HEAD -- openspec/specs/ → decompmoe-skeleton 1、wayfinder 0、governance 0（全树恰 1 处）；git show HEAD:openspec/specs/wayfinder/spec.md | sed -n '267p' → 该行含「the Monte-Carlo estimator of the cell areas `A_i`」与 req-6 交叉引用；git grep -c 'Â' HEAD -- openspec/specs/ → 零命中（spec 写的是 θ̂）。来源 HEAD 复验=ENTRY_MISSTATED，其自身 2026-10-12 复核已登记该相反。
- **review_note**：沿用前轮判定 NEVER_EXISTED，独立复算未发现可证伪的事实错误：本条 location 自引的 openspec/specs/decompmoe-skeleton/spec.md:115（req-6）在 pin 与 HEAD 逐字写着 A_i 的 seeded Monte-Carlo 估计、样本数 1_000_000 与种子 20260929，与 problem 段所称「未在任何一份 spec 中说明」相反；另一坐标 wayfinder/spec.md:267（req-11）自称「the Monte-Carlo estimator of the cell areas A_i … all specified in openspec/specs/decompmoe-skeleton/spec.md req-6」，故「该不等式仅对真面积精确、对估计量只是关于偏差的陈述」这一推论亦不成立（spec 写的是 θ̂，problem 段的 Â 在 openspec/specs/ 下 0 次出现）。缺陷主体不存在，severity 置空。
- **evidence_digest**：`9907321aab006a2dfc57abeede5eca49c5887eb46fce63215b9e444252ddcef2`

### topic2-A | FIX-041 | MINOR

- **id**：`FIX-041`（清单 `topic2-A`，桶 `opsx-change`）
- **topic / list**：`topic-2` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`—` → **verdict_after**：`STILL_REAL`
- **location_file**：`openspec/specs/governance/spec.md`，pin 行号 `None`，HEAD 行号 `None`
- **location_status_at_head**：`SAME_CONTENT` —— 目录级/模块级定位，无有效行号
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`OPENSPEC_CHANGE`
- **review_basis**：git show HEAD:openspec/specs/governance/spec.md | grep -n '<a id="req-gov-' → 15 个 anchor（req-gov-1..8、10..16），无 req-gov-9，空档在 req-gov-8(:495) 与 req-gov-10(:534) 之间；git grep -n 'req-gov-9' HEAD -- openspec/specs/ → 0 命中；git grep -n 'req-gov-9' HEAD -- openspec/changes/ → 69 处 / 30 个文件，pin dde0e1d 同命令 → 40 处 / 20 个文件；按 ledger 的 md 散文剔除 evidence/ 口径 → pin 20 处（11 文件）→ HEAD 25 处（16 文件），故 ledger 所记「20 处」在 pin 时可复现，并非误记。来源 HEAD 复验=STILL_REPRODUCES。
- **review_note**：缺陷实体在 HEAD 仍在：governance/spec.md 的 anchor 序列仍为 req-gov-1…8、10…16，req-gov-9 不存在，编号空档原样保留，悬空散文引用也仍在（md 散文剔除 evidence/ 口径 pin 20 处 → HEAD 25 处；全文件类型口径 40 处 → 69 处 / 30 文件）。爆炸半径仍限于 openspec/changes/**（openspec/specs/ 下 0 处），不触及真相源，故维持 STILL_REAL / MINOR。
- **evidence_digest**：`f59d6d072fd45cdd8ebe460f63163cc61a4766937fe76ce285735b6eb2ff4168`

### topic2-A | FIX-042 | MINOR

- **id**：`FIX-042`（清单 `topic2-A`，桶 `opsx-change`）
- **topic / list**：`topic-2` / `A`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`—` → **verdict_after**：`STILL_REAL`
- **location_file**：`openspec/specs/wayfinder/spec.md`，pin 行号 `None`，HEAD 行号 `None`
- **location_status_at_head**：`SAME_CONTENT` —— 目录级/模块级定位，无有效行号
- **criterion_command**：`git show HEAD:scripts/lint_no_source_field_drift.py`
- **criterion_note**：命令退出码 0，输出非空（32851 字符，见摘要）
- **criterion_exit**：`0`  ·  **criterion_output_digest**：`60c960a6229319d51ff4282cffea6fd4d978dda94ed937ed3278bf72b151cd5a`
- **criterion_output_excerpt**：`#!/usr/bin/env python3 / """Lint gate: detect OpenSpec Source fields that lack a per-capability reverse-link. /  / Background (per review of `openspec/changes/fix-wayfinder-spec-source-field-drift` / and `openspec/changes/migrate-l678-source`, extended by / `openspec/changes/tighten-source-field-for`
- **measured_at_head**：`—`
- **disposition**：`OPENSPEC_CHANGE`
- **review_basis**：git show HEAD:scripts/lint_no_source_field_drift.py | sed -n '/^SOURCE_EXEMPTIONS/,/^)/p' → 20 条元组（decompmoe-skeleton req-1..11,13..17,19,20,22 共 19 条 + wayfinder req-34 1 条）；python3 scripts/lint_no_source_field_drift.py → exit 0「OK (3 file(s) scanned, no violations, 20 grandfathered absence(s)」；逐 spec 以 `grep -cE '^### Requirement:'` 与 `grep -cE '^\*\*Source:\*\*'` 计数 → wayfinder 36/35、decompmoe-skeleton 23/4、governance 15/15，分母 74（pin 时 governance 为 11，故 pin 分母 70）。来源 HEAD 复验=STILL_REPRODUCES。
- **review_note**：豁免现状在 HEAD 未变：scripts/lint_no_source_field_drift.py:475 起的 SOURCE_EXEMPTIONS 仍为 20 条（skeleton 19 + wayfinder req-34），实跑该 lint exit 0 并报「20 grandfathered absence(s)」；三份 spec 的 Source 字段覆盖为 wayfinder 35/36（req-34 缺）、decompmoe-skeleton 4/23、governance 15/15，分母 74。该 20 条属登记在册的 grandfathered 豁免而非漏检，故本条只是谱系完整性的状态登记，维持 STILL_REAL / MINOR。
- **evidence_digest**：`dff25041dacafa6eae77b0f1306a9e05f83d444e088617a951e77cbb69e6e1c0`

### topic2-A | OPX-4 | spec 级复测更正：`FIX-013` 的**定量**指控以错误分母成立，其**定性**指控仍成立且被加强

- **id**：`OPX-4`（清单 `topic2-A`，桶 `opsx-change`）
- **topic / list**：`topic-2` / `A`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`—` → **verdict_after**：`PARTIALLY_REAL`
- **location_file**：`.audit/gradual-review-2026-10-07/lists/direct-fixes.md`，pin 行号 `None`，HEAD 行号 `None`
- **location_status_at_head**：`WORKTREE_PRESENT` —— 目录级/模块级定位；该制品位于 .audit/gradual-review-2026-10-07/lists/direct-fixes.md（未纳入版本控制，无 pin 版本可比对）
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`OPENSPEC_CHANGE`
- **review_basis**：python3 scripts/lint_no_line_pointers.py → exit 0「39 file(s) scanned, 3 capability spec(s), no violations」「C4 references judged: 527; ambiguous skipped: 312; placeholders skipped: 12」（seen=851，judged 占比 61.9%，非「不足六分之一」）、成因 A5 233 / A3 33 / A3b 26 / A1 17 / A4 3、摘要逐字披露「10 excluded as this lint's own fixtures」；python3 scripts/lint_req_gov_6_citation.py → exit 0「judged 71 / bound 69 / unbound 0 / ambiguous 34」；git show HEAD:scripts/lint_req_gov_6_citation.py | sed -n '146,182p' → binding_form() 第 20 行在「len(owners) > 1 且 qualifier 命中」时直接 return "qualifier"，不比对 headings 标题，故多 owner id 的错指不可检出；python3 求 openspec/specs/{wayfinder,decompmoe-skeleton}/spec.md 的 <a id=...> 交集 → 23（req-1..req-23），governance 与二者交集 0；git log --oneline -S 'Cross-capability id ambiguity' -- openspec/specs/governance/spec.md → 2fb0e42；git show HEAD:openspec/specs/governance/spec.md | sed -n '327,342p' → clause 3（Within a single spec file）与 clause 3a（跨 capability 歧义 MUST 计数并按成因报告）逐字在位；git grep -n IGNORECASE HEAD -- scripts/lint_no_line_pointers.py → :127/:143（大小写逃逸已闭）。批次事实的 WORKTREE_PRESENT 仅为 .audit/ 坐标 fate（.gitignore 忽略该目录），按坐标/实体分离不改变实体判定。
- **review_note**：沿用前轮判定 PARTIALLY_REAL，独立复算未发现可证伪的事实错误：定量指控仍被推翻（HEAD C4 seen=851、judged 527 = 61.9%），定性根因仍在（req-gov-6 clause 3 仍把 id 唯一性限定在单一 spec 文件内、clause 3a 明文认可跨 capability 碰撞；wayfinder 与 skeleton 仍共有 req-1…req-23 共 23 个 id；binding_form() 对多 owner id 走 qualifier 分支即返回 bound，不比对目标标题，故错指 peer 仍不可检出），但本条列出的缺口已闭合——推荐的 spec 条款由 commit 2fb0e42 落地为 clause 3a、大写 Req-22 逃逸已闭、自测试排除不再静默、C5/C6 门禁实装且全过。
- **evidence_digest**：`028b7a20e848266e5f778adc33e2a4bb5c4900540c031f4b5f4c2e04fc7a31d7`

### topic2-B | ARC-002 | MINOR

- **id**：`ARC-002`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`—` → **verdict_after**：`MOVED`
- **location_file**：`src/decompmoe/`，pin 行号 `None`，HEAD 行号 `None`
- **location_status_at_head**：`SAME_CONTENT` —— 目录级/模块级定位，无有效行号
- **criterion_command**：`grep acos src/`
- **criterion_note**：命令退出码 2（失败），输出不作为判据
- **criterion_exit**：`2`  ·  **criterion_output_digest**：`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- **measured_at_head**：`—`
- **disposition**：`DIRECT_FIX`
- **review_basis**：git grep -n "acos" HEAD -- src/ → 零命中（仅 metrics.py:169 / sphere.py:526 的 docstring 提及 versine）；git show HEAD:tests/test_sphere.py | sed -n '562p' → "theta_1_over_e = math.acos(15.0 / 16.0)  # arccos(1 − 1/β) at β=16"；git show a87c3dc:tests/test_sphere.py | sed -n '251p' 同句 → 漂移区间为 a87c3dc..HEAD；git show HEAD:openspec/specs/decompmoe-skeleton/spec.md | sed -n '115p' → 逐字为 SHALL provide canonical_voronoi_angle(...) 行（未变）。
- **review_note**：审计文本的实质断言在 HEAD 仍成立（src/ 内既无 acos 也无 versine 实现，θ_{1/e} 只作为测试字面量存在），但 finding 记录的行号已失效：tests/test_sphere.py:251 → :562、wayfinder/spec.md:263 → :267、:251/:280-281 → :255/:284-285；skeleton/spec.md:115 逐字未变。坐标在 a87c3dc 时仍正确，漂移发生在 a87c3dc..HEAD 之间，故判坐标失效而非缺陷消解。
- **evidence_digest**：`140456cac08bc507ed329f7780b5edacbd39bd2adc9727dac32b1ab263ff2ffa`

### topic2-B | FIX-002 | MAJOR

- **id**：`FIX-002`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`—` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`tests/test_distance.py`，pin 行号 `50`，HEAD 行号 `50`
- **location_status_at_head**：`SAME_CONTENT` —— 被引行在 pin 与 HEAD 逐字相同
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`out = distance.logit(c, c, beta=4.0)`
- **disposition**：`NO_ACTION`
- **review_basis**：uv run python 复算：对 c_leaf 求梯度，pin 写法得 [32.0,0.0,0.0] 且 torch.equal(g,B*C)=True，翻转写法得 [-32.0,-0.0,-0.0] 且 =False；数值探针 logit(e1,-e1,β=4) = -8.0 vs +8.0。git show HEAD:tests/test_beta.py → :461 "assert torch.equal(grad_c, B * C)"、:218 "assert distance.logit(e1, -e1, beta_val).item() == pytest.approx(-2 * beta_val, abs=1e-6)"；git grep -c "distance.logit(" HEAD -- tests/ src/ → test_beta.py 13 处 + test_distance.py 2 处。消解 commit：de7f4cf（梯度侧）、be4607f（数值侧），均属 dde0e1d..HEAD 窗口。
- **review_note**：「distance.logit 的符号取向在 src/ 中是自由变量」已被消解：HEAD 的 tests/test_beta.py:461 以 torch.equal(grad_c, B * C) 在梯度侧钉死 ∂logit/∂c = β·C，:218 以 distance.logit(e1, -e1, β) == approx(-2β) 在数值侧钉死符号；翻转 beta*(inner-1.0) → beta*(1.0-inner) 会同时使二者变红。distance.logit 的数值求值点亦由 pin 的 2 处增至 15 处。
- **evidence_digest**：`2ff462a48ebb0e652f08e7b4c115d63a5eeecbcd76f5878a136d8d225c69504f`

### topic2-B | FIX-003 | MAJOR

- **id**：`FIX-003`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`—` → **verdict_after**：`PARTIALLY_REAL`
- **location_file**：`tests/test_extraction.py`，pin 行号 `496`，HEAD 行号 `622`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[622]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`def test_near_zero_candidate_fallback() -> None:`
- **disposition**：`DIRECT_FIX`
- **review_basis**：全量套件变异（/tmp/dm_full 副本，基线 6 failed / 707 passed / 1 skipped）：M1 → 1 failed（test_empty_cell_mean_selection_is_structural）；denom=clamp_min(1.0) → 1 failed（test_centroid_driver_masked_mean_below_unit_soft_mass）；denom=clamp_min(1e-6)、denom=clamp_min(1e-9)、denom=n_i → 与基线逐条相同（存活）；仅跑 test_empty_cell_preserves_centroid + test_empty_cell_falls_back_to_the_previous_centroid 时三者全绿。git show HEAD:src/decompmoe/extraction.py → 分母为 torch.where(n_i > 0, n_i, torch.ones_like(n_i))。归档 change 2026-10-16-centroid-driver-soft-mass-ni-and-float32-invariant-frame 的 design.md:101/105/109 自述把 F1（denom=n_i）与 F3（clamp_min(1e-9)）登记为 MAJOR 并 Deferred。
- **review_note**：四个子缺陷两个消解、两个仍在：删守卫突变（mean → mean_n）现被 tests/test_extraction.py:519 的结构化 AST 断言杀掉，被禁的 clamp_min(1.0) 分母现被 tests/test_extraction_phase.py:170 杀掉；但「spec 明令禁止的 clamp_min(eps) 分母」这一形态仍不可检出（clamp_min(1e-6) 与 clamp_min(1e-9) 两个变体都能通过全量套件），且两个空胞守卫测试自身对该突变仍零判别力。「零张量夹具使被守护分支永不进入」一支已被 float64 夹具证伪。
- **evidence_digest**：`7100f6c1ee01b88e736d1bbc65ff67f99f5d2d4a7f6fb799a2245ad6d863330c`

### topic2-B | FIX-004 | MAJOR

- **id**：`FIX-004`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`—` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/extraction.py`，pin 行号 `171`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 命中 2 处，无法唯一定位
- **location_candidates**：`[185, 210]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：/tmp/dm_full 副本插桩（EMA 分支 use_old.any() 命中时打印）→ 全量 tests/test_extraction.py 实测「EMA_FALLBACK_FIRED 1」；同副本突变 use_old = norm < 1e-3 → 1 failed / 26 passed（test_near_zero_candidate_fallback）。git show HEAD:tests/test_extraction.py → :622 def test_near_zero_candidate_fallback（含 dtype = torch.double 与 Gram-Schmidt 阈值钉行）；引入 commit df4a1d2（post-pin）。
- **review_note**：「EMA 近零回退零覆盖」在 HEAD 已被消解：tests/test_extraction.py:622 改用 float64 夹具后，分支在每个种子下都确被进入（插桩实测触发 1 次），且阈值本身可被证伪（1e-9 → 1e-3 突变被杀）。原文「近乎不可达」一支亦已被来源自身复验推翻（精确抵消只发生在 s = 1.0，直接扫描该点即有约 12.2% 命中率）。
- **evidence_digest**：`0665830f65cdcaaac261ad40fd09fbdb7d7248de733eddd58545f1ed6a3d02c8`

### topic2-B | FIX-005 | MINOR

- **id**：`FIX-005`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`—` → **verdict_after**：`PARTIALLY_REAL`
- **location_file**：`tests/test_extraction.py`，pin 行号 `616`，HEAD 行号 `794`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[794]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`def test_phase_4_sgd_near_zero_candidate_fallback() -> None:`
- **disposition**：`DIRECT_FIX`
- **review_basis**：uv run python 复算 HEAD 夹具（d_c=8，seed 0..199）：‖candidate‖ < 1e-9 者 59/200；141 个未触发种子中 normalize(candidate) == centroids[0] 者 0 个。在 /tmp/dm_full 副本把该测试的 torch.manual_seed(0) 改成 (7) 后，tests/test_extraction.py::test_phase_4_sgd_near_zero_candidate_fallback 变红（AssertionError: Invariant #4 fallback…）。git show HEAD:tests/test_extraction.py → :794 def test_phase_4_sgd_near_zero_candidate_fallback，夹具 grad[0] = centroids[0] / 1e-2 与 pin 逐字相同。
- **review_note**：「靠浮点巧合触发、非结构性保证」在 HEAD 仍成立：夹具一字未改，实测 200 个种子中仅 59 个把 ‖candidate‖ 压到 1e-9 阈值以下。但原文的后果「静默消失、无失败信号、分支未进入与分支行为正确在断言层面不可区分」被证伪：HEAD 的断言已强化为 torch.equal，种子一旦不触发，分支未进入会直接变红。
- **evidence_digest**：`5e62d6f7aab48a6425bf678291a16224d6e1d83f7d1183e85de9233130bcb3a2`

### topic2-B | FIX-008 | CRITICAL

- **id**：`FIX-008`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`CRITICAL` → **severity_after**：`CRITICAL`
- **verdict_before**：`—` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`scripts/lint_pointer_detector.py`，pin 行号 `345`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`git log 34b445a..HEAD -- scripts/lint_pointer_detector.py`
- **criterion_note**：命令退出码 0，输出非空（5537 字符，见摘要）
- **criterion_exit**：`0`  ·  **criterion_output_digest**：`a558468e330e6f0b986bb44a33fe8efdbaba0686e3c2c3ae59bc462edff29375`
- **criterion_output_excerpt**：`commit a87c3dc2d6efdee83e76141a6d2dd6762cbe5fec / Author: Brra1n0 <LamKokMan@outlook.com> / Date:   Fri Oct 16 09:52:40 2026 +0800 /  /     style(gates): make the check-count tripwire exact; use contextlib.suppress /      /     Two loose ends from the preceding series. /      /     MIN_CHECKS 80 -> `
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：git show HEAD:scripts/lint_pointer_detector.py → 第 345 行附近逐字为 txt = (REPO / rel).read_text(encoding="utf-8")，rel.replace("/", "\\") 全仓只剩注释里的历史说明；uv run python scripts/lint_pointer_detector.py → exit 0，「checks executed: 84」「DETECTOR FIT: all checks passed」，第 5 节实跑 sites=5 actionable=0 historical=5 files=3。消解 commit 867bf2f（提交信息记录了真实 Linux 上的 FileNotFoundError）。批次判据 `git log 34b445a..HEAD -- scripts/lint_pointer_detector.py` 只证明文件被改过，不测缺陷本体。
- **review_note**：POSIX 致命路径拼接已被删除：HEAD 的 lint_pointer_detector.py 以 (REPO / rel) 原样拼接，并在本机 Linux 上跑完全部 84 项检查、exit 0，不再在第 5 节崩溃。原先「POSIX 上无法取得运行时后果」的保留已在本机解除。
- **evidence_digest**：`fc01fd1d3879ec29734f20d20383496891ea5de681da9198fefb82942f6b5ff1`

### topic2-B | FIX-009 | CRITICAL

- **id**：`FIX-009`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`CRITICAL` → **severity_after**：`CRITICAL`
- **verdict_before**：`—` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`scripts/pointer_scan.py`，pin 行号 `832`，HEAD 行号 `832`
- **location_status_at_head**：`SAME_CONTENT` —— 被引行在 pin 与 HEAD 逐字相同
- **criterion_command**：`git show HEAD:scripts/pointer_scan.py`
- **criterion_note**：命令退出码 0，输出非空（38957 字符，见摘要）
- **criterion_exit**：`0`  ·  **criterion_output_digest**：`f92dd7a74edbff46db8429ae01a76a2b4853d53c34db870307eaf980416f6aa2`
- **criterion_output_excerpt**：`"""A-4 remediation: authoritative line-pointer detector. /  / This replaces the semantics in ``scripts/lint_no_line_pointers.py`` and / ``evidence/pointer_census.py``, both of which shared one regex whose blind / spot caused the previous change to certify a false green: /  /     \\b(wayfinder|skelet`
- **measured_at_head**：`def scan(root: Path, files=None):`
- **disposition**：`NO_ACTION`
- **review_basis**：git show HEAD:scripts/pointer_scan.py → scan() 内逐字为 p = root / rel（无反斜杠改写），其后 if not p.exists(): continue 仍在；uv run python 实测 tracked_files=108、scan() sites=5 / files=3 / actionable=0。消解 commit 867bf2f。
- **review_note**：scan() 不再静默返回空：HEAD 的 pointer_scan.scan() 实读文件并返回 5 个站点（3 个文件），不再是「送入 108 个受追踪文件、跳过全部、返回 []」。
- **evidence_digest**：`184c5730b3405b76e56396b28fc444e0c6701992a665632a619e251e5641b18e`

### topic2-B | FIX-010 | MAJOR

- **id**：`FIX-010`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`—` → **verdict_after**：`PARTIALLY_REAL`
- **location_file**：`scripts/lint_pointer_detector.py`，pin 行号 `322`，HEAD 行号 `328`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[328]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`check("product tree has zero actionable pointers",`
- **disposition**：`DIRECT_FIX`
- **review_basis**：git show HEAD:scripts/lint_pointer_detector.py → 第 5 节四条检查：len(live_actionable)==0、合成探针 len(ps.scan_line(...))>0、len(live)>0、live_floor = max(1, len(found)//LIVE_MIN_RATIO)（LIVE_MIN_RATIO=200）；实跑 84 checks 全过，第 4 节 sites=224 actionable=209 historical=15，第 5 节 sites=5 actionable=0 historical=5（全部为 historical，故全树只剩 historical 注解时门禁仍绿，而 live=[] 时第 3、4 条会红）。git show 945dd8b 提交信息自陈该比值今日为 floor 1。
- **review_note**：后果段两半，一半已消解一半仍在：「POSIX 上退化为对空集合的判定」已被 867bf2f 消解（本机 scan() 实读到 5 个站点）；但「门禁的通过条件依赖 historical ≥ 1 这一树状态」仍成立——945dd8b 新增的人口下限是 baseline 相对比值，今日 floor = 224//200 = 1，与 len(live) > 0 等价，其提交信息自陈「at today's numbers … adds little discriminating power over :336」。合成探针（不依赖树状态）在 pin 时即已存在，不是本轮新增。
- **evidence_digest**：`3c294f509db8cec233cdca8b8ac7bf00e31b7bdd7f6aec3cbb7c2de6d1ca85b2`

### topic2-B | FIX-012 | MAJOR

- **id**：`FIX-012`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`—` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`scripts/lint_no_dead_defensive.py`，pin 行号 `37`，HEAD 行号 `74`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[74]`
- **criterion_command**：`git show HEAD:scripts/lint_no_dead_defensive.py`
- **criterion_note**：命令退出码 0，输出非空（5834 字符，见摘要）
- **criterion_exit**：`0`  ·  **criterion_output_digest**：`eb81dac1523a346050fa319be444fae0e168cfb6d09a1323bcdd0ee66d03b3cc`
- **criterion_output_excerpt**：`#!/usr/bin/env python3 / """Lint gate: detect dead defensive try/except around PyTorch tensor ops. /  / Background (per review of commit 9978c11, see opsx:fix-math-consistency-audit-2026-08-apply): /     "fix-commit-induced-dead-defensive-code" anti-pattern. /  / The review identified 3 try/except b`
- **measured_at_head**：`PATTERNS: list[tuple[str, str]] = [`
- **disposition**：`NO_ACTION`
- **review_basis**：git show HEAD:scripts/lint_no_dead_defensive.py → PATTERNS 为单条 arity-agnostic 正则（TypeError|ValueError|OverflowError|ZeroDivisionError|RuntimeError，可重复逗号分隔）、SCAN_ROOTS=("src/decompmoe", "tests")、_iter_sources 用 rglob 且跳过缓存目录、文件内无 JUSTIFIED_EXEMPTIONS 表。正对照（/tmp/dm_dd 副本注入 except (TypeError, ValueError, OverflowError) 与 except (ValueError, ZeroDivisionError)）→ 报 2 violations、exit 1；git show HEAD:src/decompmoe/schedule.py 第 44-53 行 → 该 try/except 已被替换为「No handler」注释。消解 commit 9be83c8。
- **review_note**：三处设计差异全部消解：正则改为 arity 无关（任意个名字取自同一「不可达」集合）、作用域改为 rglob 递归且含 tests/、豁免表删除改用 inline noqa；全仓唯一真实实例（schedule.py 的 try/except）也已被删除。实跑 exit 0 现在是「真无反模式」的绿，而非「无匹配」的绿。
- **evidence_digest**：`4d5fce7ce3fb67cb01ca1ba11760a331707ac6b6ed97086dcb123e0468a5b5d3`

### topic2-B | FIX-013 | MAJOR

- **id**：`FIX-013`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`—` → **verdict_after**：`PARTIALLY_REAL`
- **location_file**：`scripts/lint_no_line_pointers.py`，pin 行号 `None`，HEAD 行号 `None`
- **location_status_at_head**：`SAME_CONTENT` —— 目录级/模块级定位，无有效行号
- **criterion_command**：`git show HEAD:scripts/lint_no_line_pointers.py`
- **criterion_note**：命令退出码 0，输出非空（37824 字符，见摘要）
- **criterion_exit**：`0`  ·  **criterion_output_digest**：`f37e1a009a64b2e3c0037305de7468c06da62647fc93e3419fcddc56dc5fe20a`
- **criterion_output_excerpt**：`#!/usr/bin/env python3 / """Lint gate: reject cross-references whose identity is a raw line number. /  / Background (`openspec/changes/2026-10-03-fix-a4-line-pointer-drift-and-anchor-contract`): /     The same defect family was "fixed" by hand five times in this repository, each /     pass leaving s`
- **measured_at_head**：`—`
- **disposition**：`DIRECT_FIX`
- **review_basis**：uv run python scripts/lint_no_line_pointers.py → exit 0，「C4 references judged: 527; ambiguous skipped: 312; placeholders skipped: 12」「39 of 49 file(s) matching SCAN_ROOTS x SCAN_SUFFIX were scanned; 10 excluded as this lint's own fixtures」，成因分解 A5 233 / A3 33 / A3b 26 / A1 17 / A4 3。
- **review_note**：本条的定量指控在 HEAD 已被推翻：C4 实见 851 处引用、判定 527（61.9%），不是「不足六分之一」；逃逸路径也已补上分类（5 个成因）与剔除集披露。但残余未消解：312 条被跳过（36.7%），其中 A1「落在不拥有该 id 的 peer spec」17 条即跨 capability 错指，按 id 解析无法检出——该根因仍由 OPX-4 承载。
- **evidence_digest**：`0c47eaaf9f0f6c760671efbaabe62f0a22c39778fab92d674e29f5d12ac22821`

### topic2-B | FIX-014 | MINOR

- **id**：`FIX-014`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`—` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`scripts/run_gates.py`，pin 行号 `815`，HEAD 行号 `816`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[816]`
- **criterion_command**：`python scripts/run_gates.py`
- **criterion_note**：命令无法执行：[Errno 2] No such file or directory: 'python'
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **criterion_output_excerpt**：`not executable: [Errno 2] No such file or directory: 'python'`
- **measured_at_head**：`rc, out = _run([sys.executable, "-m", "pytest", "-q"])`
- **disposition**：`NO_ACTION`
- **review_basis**：git show HEAD:CLAUDE.md 第 43 行逐字含「**`run_gates.py` 不在此例外内**——它以 `sys.executable -m pytest` 转发 pytest，裸 `python` 启动会让门禁在一个与代码无关的地方报红…必须 `uv run python scripts/run_gates.py`」；uv run python scripts/run_gates.py → 「GATE OK: all gates passed on a stable worktree」exit 0，末行「PASS  pytest — 713 passed, 1 skipped」；git show HEAD:scripts/run_gates.py → :816 rc, out = _run([sys.executable, "-m", "pytest", "-q"])。文档化 commit 69308f4（post-pin）。
- **review_note**：「结果的成立条件未被记录」已消解：CLAUDE.md §3 明文把 run_gates.py 排除在「可裸 python 执行」之外，并说明它以 sys.executable 转发 pytest、裸 python 会让门禁在与代码无关处报红，必须走 uv run；按该入口实跑为绿。代码仍以 sys.executable 转发（解释器同一性是有意设计），原文所指的文档缺口已闭。
- **evidence_digest**：`6a4683addb7f2fedcaa1a6be4c6ebd102d569d11859b86a2b34f3f9339fa2db5`

### topic2-B | FIX-015 | MAJOR

- **id**：`FIX-015`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`—` → **verdict_after**：`STILL_REAL`
- **location_file**：`openspec/changes/archive/2026-09-23-07-fix-spec-territory-seeding-phase-0/tasks.md`，pin 行号 `None`，HEAD 行号 `None`
- **location_status_at_head**：`SAME_CONTENT` —— 目录级/模块级定位，无有效行号
- **criterion_command**：`git cat-file blob HEAD:openspec/changes/archive/2026-09-23-07-fix-spec-territory-seeding-phase-0/tasks.md`
- **criterion_note**：命令退出码 0，输出非空（13971 字符，见摘要）
- **criterion_exit**：`0`  ·  **criterion_output_digest**：`31d4380c858ca42ea250705185fbe9e3e41dd3fc8b2870d781306c18a10b151a`
- **criterion_output_excerpt**：`# Tasks /  / ## §A. wayfinder spec �?(2 MODIFIED + 1 ADDED, �?anchor 顺手修复) /  / ### A-1 · spec req-2 L24 标识符映射注�?(MODIFIED) /  / - [x] A-1.1 spec delta: 编辑 `openspec/specs/wayfinder/spec.md` Requirement "Formal Symbols And Code Naming" (L20-26, anchor `<a id="req-2"></a>` L20): 在标识符映射�?`territory_se`
- **measured_at_head**：`—`
- **disposition**：`DIRECT_FIX`
- **review_basis**：git diff dde0e1d HEAD -- openspec/changes/archive/2026-09-23-07-fix-spec-territory-seeding-phase-0/tasks.md → 空（逐字节未变）；git cat-file blob HEAD:<该路径> → 15,320 字节，raw.decode('utf-8') 抛 UnicodeDecodeError start=32 end=34；按编码规则扫描最大非法子段 → 126 处（125 处含 0x3F，首处 offset 32 的 b'\xe6\xae?'，另 1 处为 offset 15318 的 b'\xef\xbc' 末位截断）。受追踪 blob 数由 pin 的 786 增至 HEAD 的 984。
- **review_note**：唯一无法 UTF-8 解码的受追踪 blob 在 HEAD 原样存在（15,320 字节，与 pin 逐字节相同），并被独立复算为 126 处最大非法子段——比原文「offset 32 单点」更严重：125 处是 0x3F 替换，另有 1 处是末位截断。
- **evidence_digest**：`d8d2314b0bf99a58f9103ff2b9be9d5e5eaf9dca99b5a2a8989d5bf7e7b611f4`

### topic2-B | FIX-016 | MINOR

- **id**：`FIX-016`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`—` → **verdict_after**：`FIXED_BY_COMMIT`
- **location_file**：`src/decompmoe/metrics.py`，pin 行号 `73`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`git show HEAD:src/decompmoe/metrics.py`
- **criterion_note**：命令退出码 0，输出非空（10657 字符，见摘要）
- **criterion_exit**：`0`  ·  **criterion_output_digest**：`62be99e2784269ad1082a18e9c9c4ec4329172b6c80a47bacc53bc886cc45173`
- **criterion_output_excerpt**：`"""8 geometric metrics + REALTIME/OFFLINE classification (Req 20). /  / Realtime (every step): L_sep, R_H, S_load, UR. / Offline:               SP, D_c, MCI, CG. / """ /  / from __future__ import annotations /  / from typing import Final, Literal /  / import torch / from torch import Tensor /  / fro`
- **measured_at_head**：`—`
- **disposition**：`NO_ACTION`
- **review_basis**：git show HEAD:src/decompmoe/metrics.py 第 73-74 行逐字为「# Private, NOT exported: req-1 pins the public surface at the 76-name union, so」/「# exposing the window as a public symbol would push it to 77 …」；git grep -n "75-name|push it to 76" HEAD -- src/ → 零命中；git show HEAD:src/decompmoe/__init__.py 第 13 行逐字为「entries: 76 names, plus the 3 dunders below for 79 in total (req-1)」。消解 commit bf0e123（post-pin）。
- **review_note**：全仓唯一残留的过期数字已改：HEAD 的 metrics.py 注释写「req-1 pins the public surface at the 76-name union, so exposing the window as a public symbol would push it to 77」，与 __init__.py 的 76/77/79 一致；「75-name union」在 HEAD 的 src/ 中 0 次命中。
- **evidence_digest**：`41e7b2f8352d14f712e52d98c78e437147e30ea4fe7ab87bd7758f060dd92a81`

### topic2-B | FIX-017 | MAJOR

- **id**：`FIX-017`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`—` → **verdict_after**：`STILL_REAL`
- **location_file**：`src/decompmoe/schedule.py`，pin 行号 `131`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 命中 47 处，无法唯一定位
- **location_candidates**：`[2, 9, 16, 22, 24, 27, 30, 32, 35, 36, 58, 59, 69, 70, 73, 89, 90, 93, 107, 108, 111, 114, 118, 132, 133, 136, 140, 144, 151, 163, 169, 170, 173, 183, 184, 193, 200, 205, 218, 231, 247, 248, 252, 253, 268, 269, 282]`
- **criterion_command**：`git show HEAD:src/decompmoe/schedule.py:132-133`
- **criterion_note**：命令退出码 128（失败），输出不作为判据
- **criterion_exit**：`128`  ·  **criterion_output_digest**：`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- **measured_at_head**：`—`
- **disposition**：`DIRECT_FIX`
- **review_basis**：git grep -n -F <各被引标题> HEAD -- openspec/specs/ src/ tests/ → 仅测试/源码侧的引用命中，openspec/specs/ 侧 0 命中；git show HEAD:openspec/specs/wayfinder/spec.md → :713「#### Scenario: Phase-2 entry γ reset saturates the operational clamp (float32 frame)」；git show HEAD:openspec/specs/decompmoe-skeleton/spec.md → :498 现行标题、:501 尾部含「The prior `[1 − 2ε, 1]` interval bound from the OLD `+ ε` formula is obsolete」。
- **review_note**：四处引号型标题引用在 HEAD 仍全部无法解析：src/decompmoe/schedule.py:137-138 的「Phase-2 entry γ reset places β^param in the cap-saturated region」、tests/test_loss.py:22 的「L_lb closed form on uniform routing」、:297 的「L_sep closed form degenerate boundary」、tests/test_sphere.py:1349/1356 的「Output norm bounded by [1 − 2ε, 1]」，在 openspec/specs/ 下均 0 命中；现行标题分别是 wayfinder/spec.md:713 与 skeleton/spec.md:498，而被引的旧界仍被 skeleton/spec.md:501 明文标作 obsolete。
- **evidence_digest**：`90d642fd979975922f301f894948563b559edd2adfb69b8b9904bdc4d431f532`

### topic2-B | FIX-018 | MAJOR

- **id**：`FIX-018`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`—` → **verdict_after**：`STILL_REAL`
- **location_file**：`openspec/specs/wayfinder/spec.md`，pin 行号 `602`，HEAD 行号 `630`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[630]`
- **criterion_command**：`git show HEAD:src/decompmoe/viz.py`
- **criterion_note**：命令退出码 0，输出非空（1670 字符，见摘要）
- **criterion_exit**：`0`  ·  **criterion_output_digest**：`05216b2d5264b5f8676d1aa1f16ef9e22c1c8a4f557e2c5d8e54e8ebb1910678`
- **criterion_output_excerpt**：`"""6-module visualization toolchain Protocol stubs (Req 21). /  / This module provides ONLY Protocol-level stubs. Real implementations are / deferred to a §6/§7 waiver change (per CLAUDE.md §7 Out-of-Scope). / """ / from __future__ import annotations /  / from typing import Final, Protocol /  / from`
- **measured_at_head**：`The system MUST provide a production-ready visualization toolchain with six modules: 3D PCA scatter (fixed camera angles 25°/135°);` `D_c` heatmap with Optimal Leaf Ordering;` 2D Voronoi tessellation `
- **disposition**：`DIRECT_FIX`
- **review_basis**：git show HEAD:src/decompmoe/viz.py 前 5 行逐字为「"""6-module visualization toolchain Protocol stubs (Req 21).」「deferred to a §6/§7 waiver change (per CLAUDE.md §7 Out-of-Scope).」；git grep -c "waiver" HEAD -- openspec/changes/ → 仅 archive/2026-08-19-add-decompoe-skeleton-with-tdd-tests/design.md 与 2026-10-15 审计台账命中；git show HEAD:openspec/specs/wayfinder/spec.md 第 628-660 行 grep defer|waiver|stub|out-of-scope → 0 命中。
- **review_note**：唯一 deferral 记录仍在代码 docstring 且仍指向从未存在的 change：src/decompmoe/viz.py:1 仍写「Req 21」（可视化条款实为 wayfinder req-25，现 :628），:3-4 仍写「deferred to a §6/§7 waiver change」；openspec/changes/ 下的 waiver 仍只命中 2026-08-19 那次 change 自身与审计台账；req-25 的正文与其唯一 Scenario 仍无任何 deferral/waiver/stub 措辞。
- **evidence_digest**：`00dbdba03a021ea172952deba28dccbde392f18678c8659b633b92a4c662c2bb`

### topic2-B | FIX-019 | MINOR

- **id**：`FIX-019`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`—` → **verdict_after**：`STILL_REAL`
- **location_file**：`src/decompmoe/viz.py`，pin 行号 `1`，HEAD 行号 `1`
- **location_status_at_head**：`SAME_CONTENT` —— 被引行在 pin 与 HEAD 逐字相同
- **criterion_command**：`git show HEAD:src/decompmoe/viz.py:1`
- **criterion_note**：命令退出码 128（失败），输出不作为判据
- **criterion_exit**：`128`  ·  **criterion_output_digest**：`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- **measured_at_head**：`"""6-module visualization toolchain Protocol stubs (Req 21).`
- **disposition**：`DIRECT_FIX`
- **review_basis**：git grep -o -E "Req [0-9]+" HEAD -- src/decompmoe/ → 88 处 / 14 文件；git show HEAD:openspec/specs/wayfinder/spec.md → :217「<a id=\"req-21\"></a>」+ :219「### Requirement: No Shared Expert (Pure Geometric Routing)」，可视化条款在 :626 的 req-25；git show HEAD:openspec/specs/decompmoe-skeleton/spec.md → :521 req-20 =「Beta Parameterization Operational Domain — D1 Module-Level Constants」、:579 req-22 =「Eight Metrics And Classification — CG Type Guard」。
- **review_note**：裸 Req N 仍在且更普遍：HEAD 的 src/decompmoe/ 共 88 处裸写、14 个文件（pin 为 24 处 / 13 文件），而 req-1…req-23 仍同时存在于 wayfinder 与 decompmoe-skeleton 且语义不同，capability 限定信息在文本中依旧不存在。错指一支原样成立：viz.py:1 的「Req 21」在 HEAD 仍指向 wayfinder req-21（No Shared Expert），而非可视化条款 req-25；tests/test_beta.py:536 的「Req 22 Operational Domain」仍把编号指向 skeleton req-22（Eight Metrics And Classification），而标题实际属 skeleton req-20。
- **evidence_digest**：`13df5d139e2e619acaa118f8595e6a8de0b78990f2b39167b5e9ecf02123dd29`

### topic2-B | FIX-021 | MAJOR

- **id**：`FIX-021`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`—` → **verdict_after**：`STILL_REAL`
- **location_file**：`openspec/changes/**`，pin 行号 `None`，HEAD 行号 `None`
- **location_status_at_head**：`SAME_CONTENT` —— 目录级/模块级定位，无有效行号
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`DIRECT_FIX`
- **review_basis**：python 遍历 git ls-tree -r --name-only HEAD -- openspec/changes 的 md 散文（剔除 evidence/，共 493 份），按三份 live spec 的 <a id> 集合判定悬空 → 74 处（分项同上）；git show HEAD:openspec/specs/governance/spec.md 的 anchor 序列为 req-gov-1…8、10…16（无 req-gov-9）；wayfinder 有 req-35 / req-38 但无 req-36。
- **review_note**：六个不存在的 anchor id 在 HEAD 的 openspec/changes/ 散文里仍被引用，共 74 处（req-36 ×39、req-gov-9 ×25、req-101 ×4、req-37 ×3、req-100 ×2、req-gov-33 ×1）；这 6 个 id 在三份 live spec 中一个都不存在，governance 的 req-gov-9 编号空档原样保留。
- **evidence_digest**：`8252988c776e313d6fa0e23779b0e40b569665f3f2a128fd151b75022c29b2e6`

### topic2-B | FIX-023 | MAJOR

- **id**：`FIX-023`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`—` → **verdict_after**：`STILL_REAL`
- **location_file**：`wayfinder/tickets/A6b-1.md`，pin 行号 `35`，HEAD 行号 `35`
- **location_status_at_head**：`SAME_CONTENT` —— 被引行在 pin 与 HEAD 逐字相同
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`- 竞争动力学辅助 β 更新`
- **disposition**：`DIRECT_FIX`
- **review_basis**：git grep -n "竞争" HEAD -- wayfinder/ src/ tests/ openspec/specs/ → 唯一命中 wayfinder/tickets/A6b-1.md:35；git show HEAD:wayfinder/tickets/A6b-1.md → :35「  - 竞争动力学辅助 β 更新」、:120「- 训练：c_i (EMA 0.99) + β_i (Projected SGD, β 自由学习)」。
- **review_note**：A6b-1.md:35 的「竞争动力学辅助 β 更新」在 HEAD 仍是全仓该短语唯一的可执行语境命中，仍无 (historical 标注)，且仍位于 Question 段；同文件 Resolution 段记录的仍是 Projected SGD 方案（β_i (Projected SGD, β 自由学习)），二者未被登记为取代关系。
- **evidence_digest**：`7ab6883dbd33240c44bb27b53d28b26892957a38c800fec17cd773b4e8771977`

### topic2-B | FIX-025 | MINOR

- **id**：`FIX-025`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`—` → **verdict_after**：`PARTIALLY_REAL`
- **location_file**：`src/decompmoe/metrics.py`，pin 行号 `None`，HEAD 行号 `None`
- **location_status_at_head**：`SAME_CONTENT` —— 目录级/模块级定位，无有效行号
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`DIRECT_FIX`
- **review_basis**：自写行级插桩（sys.settrace + pytest 插件，/tmp/linetrace.py）在全量套件（713 passed, 1 skipped）上记录 src/decompmoe/metrics.py 的行命中：:162（SP return NaN）4 次；:56（R_H raise）、:174（D_chord return _ZERO）、:200 与 :206（MCI raise）、:237（CG return _ZERO）各 0 次。
- **review_note**：五个退化分支里只有 SP 全死一支在 HEAD 被覆盖（哨兵已改为 NaN，插桩命中 4 次）；R_H 的 n<2、D_chord 的 N_e<2、MCI 的 T_n≤0 与 total≤0、CG 的 grad.numel()==0 五个分支体在 713 个测试下仍 0 次执行。
- **evidence_digest**：`5d4e7e9fc83a7c92d40448c7c2fc37e11826585181e48a8f67083c3a59ad55a9`

### topic2-B | FIX-026 | MINOR

- **id**：`FIX-026`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`—` → **verdict_after**：`STILL_REAL`
- **location_file**：`tests/test_beta.py`，pin 行号 `131`，HEAD 行号 `133`
- **location_status_at_head**：`MOVED` —— 被引行内容在 HEAD 唯一可定位，行号已移
- **location_candidates**：`[133]`
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`instead yields `β_0 = 1.0350582488933886469` rather than the spec's`
- **disposition**：`DIRECT_FIX`
- **review_basis**：git show HEAD:tests/test_beta.py → :133 逐字为「yields `β_0 = 1.0350582488933886469` rather than the spec's」、:134 为「`β_0 = 1.035060160968266571803`。」；git show HEAD:src/decompmoe/config.py → beta_initial: float = 1.035（注释另记 1.0350601609682665718）。
- **review_note**：两个 β₀ 字面量在 HEAD 仍并存，且仍无任何制品记录哪一个属于哪个框架、差异来源未被溯源：tests/test_beta.py:133-134 的 1.0350582488933886469 与 spec 的 1.035060160968266571803。
- **evidence_digest**：`eb398c4d6ce7d3979f512a9e8ac495d0dc265bde5bc3a28782f30950a3847cef`

### topic2-B | FIX-027 | MAJOR

- **id**：`FIX-027`（清单 `topic2-B`，桶 `audit-ledger`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`—` → **verdict_after**：`STILL_REAL`
- **location_file**：`.audit/README.md`，pin 行号 `11`，HEAD 行号 `11`
- **location_status_at_head**：`WORKTREE_PRESENT` —— 该制品位于 .audit/README.md（未纳入版本控制，无 pin 版本可比对）；坐标在当前工作树中仍可解析
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`.audit/`
- **disposition**：`AUDIT_LEDGER`
- **review_basis**：ls -d .audit/*/ → 5 个子目录；stat .audit/README.md → mtime Sep 19 05:27（未更新）；ls -la .audit/audit-verification/ → 仅 audit-verification.md（208,803 B）与 README.md（4,728 B）。
- **review_note**：索引仍只描述 2 个子目录，而 .audit/ 实际有 5 个（spec-math-audit、audit-verification、reviews、gradual-review-2026-10-07、wayfinder-opsx-code-review）；索引 mtime 仍是 2026-09-19 05:27；被索引描述的 audit-verification 目录今日仍只有 2 个文件，所列 7 个 verify_*.py 与 4 份 log 确已不存在。
- **evidence_digest**：`6664843f1aae6195154fc289419d293af863cdb1f0ef4552d9fa9cb2d5c4b3dd`

### topic2-B | FIX-028 | MAJOR

- **id**：`FIX-028`（清单 `topic2-B`，桶 `audit-ledger`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`—` → **verdict_after**：`STILL_REAL`
- **location_file**：`.audit/wayfinder-opsx-code-review/README.md`，pin 行号 `37`，HEAD 行号 `37`
- **location_status_at_head**：`WORKTREE_PRESENT` —— 该制品位于 .audit/wayfinder-opsx-code-review/README.md（未纳入版本控制，无 pin 版本可比对）；坐标在当前工作树中仍可解析
- **criterion_command**：`git rev-list --count 6593a06..HEAD`
- **criterion_note**：命令退出码 0，输出非空（3 字符，见摘要）
- **criterion_exit**：`0`  ·  **criterion_output_digest**：`af489f7170eaf213b960628333c4752e3907304303ed0b052b43d864d2653c2e`
- **criterion_output_excerpt**：`153`
- **measured_at_head**：`审计快照 HEAD 是 `188b9fb`（pin 后 9 个 commit）；此后仓库又前移，**pin 后已 30 个 commit**，累计改动 265 个文件（`src/` 9、`tests/` 13、`openspec/specs/` 3、`openspec/changes/` 235）。`
- **disposition**：`AUDIT_LEDGER`
- **review_basis**：git rev-list --count 6593a06..HEAD → 153；git diff --name-only 6593a06..HEAD | wc -l → 628；sed -n '37p' .audit/wayfinder-opsx-code-review/README.md 逐字为「审计快照 HEAD 是 `188b9fb`（pin 后 9 个 commit）；此后仓库又前移，**pin 后已 30 个 commit**，累计改动 265 个文件…」；sed -n '13p' .audit/wayfinder-opsx-code-review/context/07-baseline-drift.md 仍写「审计基线是 pinned commit **6593a06**，而仓库 HEAD 已经是 **188b9fb**」。
- **review_note**：README 的推进量与实测的差距比审计时更大：仍写「pin 后已 30 个 commit，累计改动 265 个文件」，实测为 153 个 commit / 628 个文件；漂移表仍停在 6593a06 → 188b9fb 的 D01–D10 十行，故该议题全部位置引用的现时有效性依旧不可从工件内部判定。
- **evidence_digest**：`9c969a6cc9917fc95b531758deab50519324901af01fa3ff03a320632e637882`

### topic2-B | FIX-030 | MAJOR

- **id**：`FIX-030`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`—` → **verdict_after**：`STILL_REAL`
- **location_file**：`wayfinder/map.md`，pin 行号 `67`，HEAD 行号 `67`
- **location_status_at_head**：`SAME_CONTENT` —— 被引行在 pin 与 HEAD 逐字相同
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`- [WF-2 Polish OpenSpec Spec](tickets/WF-2.md) — PASS：3 项 WF-1 warning 全部收敛（proposal R/S 数 / spec 锚点 + design 相对链接 / tasks 2.4 判定路径拆分）+ 21 ticket deep-check 发现的 A4-1 γ 梯度上界精度修正（15.95 ⊂ 32 子集，行为契约未扩张），`
- **disposition**：`DIRECT_FIX`
- **review_basis**：git show HEAD:wayfinder/map.md 第 67 行逐字含「当前实况 23 ticket / 36 锚点 / 36 Requirements / 103 Scenarios，anchor 覆盖 100% 合规」；实测 openspec/specs/wayfinder/spec.md：### Requirement: 36、#### Scenario: 116、<a id="req-: 38。
- **review_note**：map.md:67 的 Scenario 计数注记仍写 103，而 HEAD 的 wayfinder/spec.md 实为 116 个 Scenario（Requirements 36、anchor 38 两项仍相符）；这是 req-gov-4 三条传染通道中唯一仍开放的一条——为消除 stale 而加的计数注记自身已 stale。
- **evidence_digest**：`9b9ff68d56e72e1465c3783d48282ebbe20b2fce221ae785733c6224ab761bb1`

### topic2-B | FIX-031 | MAJOR

- **id**：`FIX-031`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`—` → **verdict_after**：`STILL_REAL`
- **location_file**：`openspec/changes/**`，pin 行号 `None`，HEAD 行号 `None`
- **location_status_at_head**：`SAME_CONTENT` —— 目录级/模块级定位，无有效行号
- **criterion_command**：`git log --diff-filter=ADR -- wayfinder/spec.md`
- **criterion_note**：命令退出码 0 但输出为空：不能据此断言「无发现」（命令本身可能无效，例如 `git show` 不做通配符展开）
- **criterion_exit**：`0`  ·  **criterion_output_digest**：`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- **measured_at_head**：`—`
- **disposition**：`DIRECT_FIX`
- **review_basis**：python 正则（要求 capability 名之前不是路径字符）扫描 git ls-tree -r --name-only HEAD -- openspec/changes openspec/specs 的 md 散文（剔除 evidence/）→ 484 处裸引用；git log --diff-filter=ADR --oneline -- wayfinder/spec.md → 空输出。
- **review_note**：裸 <cap>/spec.md 引用在 HEAD 增至 484 处（wayfinder/spec.md 215、governance/spec.md 190、decompmoe-skeleton/spec.md 79），而 git log --diff-filter=ADR 对 wayfinder/spec.md 仍为空——这些路径在仓库历史中从未存在，故任何按 id/路径枚举的检查依旧看不到它们。
- **evidence_digest**：`8c8973ce1d501c42f06a1a45111ce394f53d981131ad13579b4452ac9eded22f`

### topic2-B | FIX-032 | MAJOR

- **id**：`FIX-032`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`—` → **verdict_after**：`STILL_REAL`
- **location_file**：`openspec/changes/archive/**`，pin 行号 `None`，HEAD 行号 `None`
- **location_status_at_head**：`SAME_CONTENT` —— 目录级/模块级定位，无有效行号
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`DIRECT_FIX`
- **review_basis**：python 扫描 git ls-tree -r --name-only HEAD -- openspec/changes/archive 的 120 份 tasks.md，正则 ^[ \t]*-[ \t]+\[[ \t]\][ \t]（MULTILINE）→ 32 个 change / 167 个框，贡献前三为 24 / 22 / 14，与来源自述一致；run_gates.py 实跑输出显示门禁只跑 lint_*.py 与 pytest，归档目录被排除。
- **review_note**：归档 tasks.md 的未勾选框数量与 pin 逐条相同：120 份归档 tasks.md 中仍有 32 个 change 含未勾选框、合计 167 个；归档制品不参与门禁，故该形态在门禁层面仍完全不可见。
- **evidence_digest**：`9f4eb77c964df7f73d36f12ecb5a74fc089163234b92b0dff7f9309e7081b519`

### topic2-B | FIX-035 | MINOR

- **id**：`FIX-035`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`—` → **verdict_after**：`STILL_REAL`
- **location_file**：`openspec/changes/2026-09-26-followup-spec-wording-bugs-after-precision-disclosure`，pin 行号 `None`，HEAD 行号 `None`
- **location_status_at_head**：`WORKTREE_PRESENT` —— 该制品是目录（openspec/changes/2026-09-26-followup-spec-wording-bugs-after-precision-disclosure），目录级定位，无行号可比对
- **criterion_command**：`git ls-files`
- **criterion_note**：命令退出码 0，输出非空（86813 字符，见摘要）
- **criterion_exit**：`0`  ·  **criterion_output_digest**：`fe74ad63334562964d1a6187e12666438e8e769b8f272a60b0ec2b33537b1b50`
- **criterion_output_excerpt**：`.agents/skills/.openspec-target / .agents/skills/openspec-apply-change/SKILL.md / .agents/skills/openspec-archive-change/SKILL.md / .agents/skills/openspec-bulk-archive-change/SKILL.md / .agents/skills/openspec-explore/SKILL.md / .agents/skills/openspec-new-change/SKILL.md / .agents/skills/openspec-`
- **measured_at_head**：`—`
- **disposition**：`DIRECT_FIX`
- **review_basis**：git ls-tree -r --name-only HEAD -- <两个目录> → 各 0 个受追踪文件；git check-ignore -v openspec/changes/2026-09-26-followup-spec-wording-bugs-after-precision-disclosure → (NOT ignored)；git grep -o -F <裸名> HEAD -- openspec/ → 153 与 65（按全路径 openspec/changes/<name> 读数为 60 与 37）。
- **review_note**：两个空壳目录在 HEAD 仍无任何受追踪文件（git 结构上不追踪空目录），而引用它们的散文仍存在：按裸 change 名计 153 + 65 = 218 处。原文「被 .gitignore 排除，故 git status 无 ?? 条目」这一成因仍不成立（git check-ignore 对该路径返回 NOT ignored），真因是 git 不追踪空目录。
- **evidence_digest**：`f03b52a5322464347c44a862b20e8935e1d8718b337f813c0f33280e6c83f23c`

### topic2-B | FIX-036 | MAJOR

- **id**：`FIX-036`（清单 `topic2-B`，桶 `audit-ledger`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`—` → **verdict_after**：`STILL_REAL`
- **location_file**：`.audit/wayfinder-opsx-code-review/context/06-known-false-positives.md`，pin 行号 `15`，HEAD 行号 `15`
- **location_status_at_head**：`WORKTREE_PRESENT` —— 该制品位于 .audit/wayfinder-opsx-code-review/context/06-known-false-positives.md（未纳入版本控制，无 pin 版本可比对）；坐标在当前工作树中仍可解析
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`审计跑到第三级复验时，最贵的成本不是找到缺陷，而是**对同一处缺陷重复报三次、以及把已经被驳回的东西又当成待办派一次工**。108 条原始 finding 里有 10 条被结构性反证推翻，另有 19 条被明确标注为「弃权不是证伪」——这两类加上「结论保留但证据废弃」「曾经成立但已修」「行号失效但缺陷还在」「阴性确认」几族，构成了本文件的内容。`
- **disposition**：`AUDIT_LEDGER`
- **review_basis**：sed -n '15p;42p' .audit/wayfinder-opsx-code-review/context/06-known-false-positives.md → 「108 条原始 finding 里有 10 条被结构性反证推翻」与「## 1. A 组：被结构性反证推翻的结论（`NEVER_EXISTED`，17 条）」；python 读 .audit/wayfinder-opsx-code-review/_work/classified.json → archive-only 76 / opsx-change 102 / direct-fix 9 / user-decision 6 / conflicts 29 / dropped 41；同文件 :30/:32/:34/:35 自述 76 条主桶、收录 40 条、未收录 41 条。
- **review_note**：同一文件对「被证伪的 finding 数」仍给两个数：:15 写 10 条、:42 的 §1 标题写 17 条，7 条差额仍无解释；漏记的 archive-only 也仍存在——classified.json 主桶 76 条，文件只收录 40 条，未收录 41 条（其中若干条本身是 STILL_REAL 的实体缺陷）。
- **evidence_digest**：`e1eebe2e7d91f849851c230806e23992e7197631df29cddf71223b2b64450ed9`

### topic2-B | FIX-038 | MAJOR

- **id**：`FIX-038`（清单 `topic2-B`，桶 `audit-ledger`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MAJOR` → **severity_after**：`MAJOR`
- **verdict_before**：`—` → **verdict_after**：`STILL_REAL`
- **location_file**：`.audit/reviews/`，pin 行号 `None`，HEAD 行号 `None`
- **location_status_at_head**：`WORKTREE_PRESENT` —— 该制品是目录（.audit/reviews/），目录级定位，无行号可比对
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`AUDIT_LEDGER`
- **review_basis**：ls -la .audit/reviews/ → 24 个文件、其中 16 个 .py；对每个 .py 提取写入路径字符串得 7 个写回 .audit/reviews/ 的 harness；grep -nE "open\(|write_text|\.write\(|json\.dump" .audit/reviews/_verify_rtol.py 与 _dbg.py → 无命中（无落盘输出）；_count_entries.py 写 .audit/reviews/_states_{name}.txt，_count_baseline{,2}.py 与 _count_declarations.py 写 .audit/wayfinder-opsx-code-review/lists/*.md。
- **review_note**：harness 的落盘缺口未变且更重：.audit/reviews/ 现有 16 个 .py harness（审计时 12 个），其中 _verify_rtol.py（头号 F-9 rtol finding 的来源）、_dbg.py、_verify_findings.py、_validate_survivors{,2}.py、_check_lint_regression.py 仍无任何落盘输出；同时现有 7 个 harness 把输出写回 .audit/reviews/（_axisC_inventory.json、_mutation_results{,2,3}.json、_states_*.txt、_verify_numbers.json），重跑仍会覆盖先前的证据文件，另有两个 harness 直接回写审计台账 md。
- **evidence_digest**：`c62023003ed9b33d03c9f465d484f13a35de06dc0aba98e9a82bc62d86969332`

### topic2-B | FIX-040 | MINOR

- **id**：`FIX-040`（清单 `topic2-B`，桶 `audit-ledger`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`—` → **verdict_after**：`STILL_REAL`
- **location_file**：`audit-verification/README.md`，pin 行号 `None`，HEAD 行号 `None`
- **location_status_at_head**：`ABSENT_UNREACHABLE` —— 该路径从未纳入版本控制，且当前工作树（含审计根目录）中不可达
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`AUDIT_LEDGER`
- **review_basis**：python 按 splitlines 口径计数 → .audit/audit-verification/audit-verification.md 2354、.audit/spec-math-audit/spec-math-audit.md 1019、.audit/spec-math-audit/audit-report.md 593、.audit/spec-math-audit 目录合计 4761；grep 声明值 → audit-verification/README.md:11「| `audit-verification.md` | 2353 |」、spec-math-audit/README.md:14「(1018 行 / 106 KB)」、:33「| `spec-math-audit.md` | 1018 | 106,573 |」、:34「| `audit-report.md` | 592 | 43,209 |」。
- **review_note**：三份 README 的自报行数与实测的 off-by-one 原样保留：audit-verification/README.md 声明 2353、实测 2354；spec-math-audit/README.md 声明 1018/592、实测 1019/593；其尺寸表声明目录合计 4399、实测 4761——同一目录的尺寸在同树内仍无单一权威。
- **evidence_digest**：`6463ba408f7560c86da4157a329fec8faadcc632aa7e58d3bd6efd7375860a04`

### topic2-B | FIX-043 | MINOR

- **id**：`FIX-043`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`—` → **verdict_after**：`STILL_REAL`
- **location_file**：`tests/test_a3_contract_alignment.py`，pin 行号 `600`，HEAD 行号 `600`
- **location_status_at_head**：`SAME_CONTENT` —— 被引行在 pin 与 HEAD 逐字相同
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`assert float(metrics.UR(torch.zeros(16))) == 0.0`
- **disposition**：`DIRECT_FIX`
- **review_basis**：git show HEAD:tests/test_a3_contract_alignment.py → :600 与 :601 两行原文逐字为 assert float(metrics.UR(torch.zeros(16))) == 0.0 与 assert float(metrics.UR(torch.zeros(4, 16))) == 0.0；git show HEAD:openspec/specs/governance/spec.md 的 req-gov-1 义务 1（整数闭式用裸 ==）与义务 2（闭式浮点用 pytest.approx(value, abs=...)）文本中无「定义为精确的浮点」条款；scripts/lint_no_implicit_relative_tolerance.py 只覆盖带 rtol 参数的比较器族，对裸 == 无约束。
- **review_note**：裸 == 钉定浮点字面量的写法逐字仍在 HEAD：tests/test_a3_contract_alignment.py:600/:601 仍是 assert float(metrics.UR(torch.zeros(16))) == 0.0 与 …torch.zeros(4, 16))) == 0.0；req-gov-1 的义务 1/2 仍只覆盖「整数闭式」与「闭式浮点」两类，未声明「定义为精确但以浮点书写」这一形态，故本项仍落在该二分未覆盖的区间内。
- **evidence_digest**：`6bcf9dcd15f0df16259424da56b50224df7b63825da16ccae2dcdc68d3fcfa46`

### topic2-B | FIX-044 | MINOR

- **id**：`FIX-044`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`—` → **verdict_after**：`STILL_REAL`
- **location_file**：`wayfinder/map.md`，pin 行号 `54`，HEAD 行号 `54`
- **location_status_at_head**：`SAME_CONTENT` —— 被引行在 pin 与 HEAD 逐字相同
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`- [A5-3 超参 Scaling](tickets/A5-3.md) — **(S) Standard MoE Scaling**（Mixtral 风格）；d_c=16, N_e=64, k=2, d_ffn=Align_16(4/3·d_model)；β schedule **1.0 → 16**（Phase 1 → Phase 3）；Capacity Factor 32x；**球面几何自洽`
- **disposition**：`DIRECT_FIX`
- **review_basis**：git show HEAD:wayfinder/map.md 第 54/55 行逐字含「**球面几何自洽**：θ_Voronoi 25.75° *(historical, θ_Voronoi 25.75°; superseded by spec req-11 …」与「球面几何仍自洽（θ_Voronoi≈52° *(historical, θ_Voronoi≈52°; superseded by spec …」，第 45 行以「**A2-2 修订**：去掉 head 索引 h，符号退化为 per-layer `C_t^l / c_i^l / Σ_i^l / P_i^l`」收尾、全行无 (historical；git show HEAD:wayfinder/tickets/A5-3.md → :30「**锁定：(S) Standard MoE Scaling（Mixtral 风格）+ 以下 MVP 默认值**」、:32「### 1. Dimension Scaling（4070 MVP 终态）」。
- **review_note**：四处 (historical, …) 标注的粒度仍不一致：map.md:54/:55 仍只覆盖同一行的某一个量而放过同行其余量（N_e=64 / Capacity Factor 32x / β schedule 1.0→16 / θ_Voronoi≈52°），map.md:45 的 A2-2 修订仍只有正文措辞而无 (historical 标记，最弱的一处仍只记「修正」事件而无旧值。原文所引 A5-3.md:28/:33 与 A1-1.md:44 坐标已漂（实为 :30/:32 与 :45），原文自注亦已承认。
- **evidence_digest**：`c75c2f2bf5b80f299d5fd1521212ec53bb6f611e427888e3a0177880bee55703`

### topic2-B | FIX-045 | MINOR

- **id**：`FIX-045`（清单 `topic2-B`，桶 `direct-fix`）
- **topic / list**：`topic-2` / `B`
- **severity_before**：`MINOR` → **severity_after**：`MINOR`
- **verdict_before**：`—` → **verdict_after**：`STILL_REAL`
- **location_file**：`openspec/specs/decompmoe-skeleton/spec.md`，pin 行号 `491`，HEAD 行号 `None`
- **location_status_at_head**：`UNVERIFIABLE` —— 被引行内容在 HEAD 已不存在
- **criterion_command**：`—`
- **criterion_note**：条目未给出可执行的判据命令
- **criterion_exit**：``  ·  **criterion_output_digest**：`—`
- **measured_at_head**：`—`
- **disposition**：`DIRECT_FIX`
- **review_basis**：git show HEAD:openspec/specs/decompmoe-skeleton/spec.md → :492「<a id=\"req-19\"></a>」、:494「### Requirement: Spherical L2 Normalization — max(…z…, ε) Formula」、:498 现行 Scenario 标题「Output norm equals 1.0 for `‖z‖₂ ≥ ε` (and 0 for `z = 0`)」、:501 单行 THEN（头部含 γ_{d_c} := (d_c − 1)·u / (1 − (d_c − 1)·u) 与 eps = 2.220446049250313e-16，尾部含「The prior `[1 − 2ε, 1]` interval bound from the OLD `+ ε` formula is obsolete」）；wc -m 该行 = 1987 字符。tests/test_sphere.py:1349/1356 仍引该已作废标题。
- **review_note**：单行承载两职的结构未变且更重：HEAD 的 decompmoe-skeleton/spec.md:501 仍是 req-19 Scenario 1 的一条 THEN 子句，头部是完整容差公式与「DISPLAY FORM, not a normative equality」限定，尾部是旧界 [1 − 2ε, 1] 的 obsolete 标记；该行实测 1,987 字符（pin 时 1,658），作废标记与被作废标题仍压在同一行，「旧界仍可达」仍比「旧界已作废」更易被检索命中。
- **evidence_digest**：`a46c6ba25f12c095eac2dec790fd0b91919f81c6ed483ea1f44283c7a1544541`
