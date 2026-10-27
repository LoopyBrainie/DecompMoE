# 台账独立抽查复算报告

**复算了 24 条，一致 24 条，不一致 0 条，无法复算 0 条。**

## 复算方法

- 测量点：`HEAD eda3d4ee37baed0b21eb15d21b2a3bef6abf9aef`；topic-1 pin `6593a06`，topic-2 pin `dde0e1d`。
- 读者身份：未参与复核，只读 `reverify_ledger.md` / `reverify_ledger.json` / `spotcheck_sample.json` 三份，未读 `.audit/**`、`evidence/review_batches/**`、`review_decisions.json`、`review_overrides.json`。
- 动作：只执行只读命令（`git show` / `git grep` / `git log` / `git diff` / `ls` / `find` / `grep` / `sed -n` / AST 解析）与 `uv run pytest`；所有变异体在 `/tmp` 副本上施加，仓库工作树与 git 对象未写入（`git status --porcelain` 前后一致，仅两个未跟踪的 change 目录）。
- 判据纪律沿用台账自身的三条边界：`UNVERIFIABLE` 只读作弃权票；`NEVER_EXISTED` 需结构性反证；`MOVED` 判「实体未变、坐标失效」。

## 逐条复算结果

| key | 台账裁决 | 我的裁决 | 是否一致 | 依据（一句话） |
|---|---|---|---|---|
| topic1-A\|AC-01\|0 | FIXED_BY_COMMIT | FIXED_BY_COMMIT | 一致 | `tests/test_beta.py` 现于 L199/L218/L221/L250/L327 直接调用 `distance.logit` 并加逐元素 `logits <= 1e-5` 与对跖/重合闭式断言，消解 commit `be4607f` 在 `6593a06..HEAD` 窗口内。 |
| topic1-A\|AC-01\|1 | FIXED_BY_COMMIT | FIXED_BY_COMMIT | 一致 | 改判行的判据 `sed -n '206,223p'` 逐字见 `logits <= 1e-5` 与 `logit(e1,-e1) ≈ -2β`，errata 所述闭合动作在 HEAD 成立。 |
| topic1-A\|AC-02\|0 | PARTIALLY_REAL | PARTIALLY_REAL | 一致 | 三个比率的佐证已补齐（`metrics.UR` 调用在 `test_a3_contract_alignment.py:534/537/552`、`MVPConfig` 字段集精确集合断言在 `test_config.py:39-71`、`gradcheck` 2 处调用点），但三项残留均可复现：tests 全域无 `== 1_000_000` / `== 20260929` 断言、`_dead_expert_threshold` 仅在 N_e=16/64 两点被取样、STE grep 只读 `Path(extraction.__file__)` → 收窄成立。 |
| topic1-A\|AC-03\|0 | FIXED_BY_COMMIT | FIXED_BY_COMMIT | 一致 | `tests/test_beta.py:218` 的 `distance.logit(e1,-e1) == approx(-2β)` 与 `tests/test_distance.py:54` 的 `test_logit_no_w_i` 均在位，恒返回 0 的变异体必在该断言处变红。 |
| topic1-A\|AC-04\|0 | FIXED_BY_COMMIT | FIXED_BY_COMMIT | 一致 | `grep -nE "82\.8\|98\.1\|179\.1"` 对 skeleton spec 零命中（exit 1），req-6（:115）已逐字写严格凸推导与 `d_c = 2` 退化段；台账所引行段 `120,131` 未含该文本（实为 :115 与 :152-157），属引用漂移，不影响裁定。 |
| topic1-A\|AC-21\|0 | STILL_REAL | STILL_REAL | 一致 | `.github/` 与 `.gitlab-ci.yml` 均不存在，根目录无 pre-commit/Makefile 等钩子，两层子目录内除 `openspec/config.yaml` 外无任何 yml → 仓库仍无 CI。 |
| topic1-B\|DF-01\|0 | UNVERIFIABLE | UNVERIFIABLE | 一致 | `find . -maxdepth 6 -name 'mut[0-9]'` 0 命中，`.audit/wayfinder-opsx-code-review/` 下只有 context/lists/_work/README/LEDGER，坐标 `audit/mut1/metrics.py` 在本仓不可达 → 只能弃权，不得转证伪。 |
| topic1-B\|DF-02\|0 | UNVERIFIABLE | UNVERIFIABLE | 一致 | 坐标是审计方本机 Windows 路径（`C:/Users/LamKo/...`），本仓不可达，仓内归档记录只描述审计方磁盘态 → 弃权成立。 |
| topic1-B\|DF-03\|0 | UNVERIFIABLE | UNVERIFIABLE | 一致 | `.../audit/mut4` 与 `_mut4_scripts` 均 0 命中，mut4 内容与伴生脚本计数都只存在于审计方机器 → 弃权成立。 |
| topic1-B\|DF-07\|0 | PARTIALLY_REAL | PARTIALLY_REAL | 一致 | `git branch -a -vv` 已无 4 支中的任何一支、`.git/worktrees` 不存在、`git worktree list` 仅 1 项；但 `git branch --merged dev` 仍列 `review/fix-math-consistency-audit-2026-08`（532f853，origin 同名仍在）→ 主体消解、一类残留仍在 → 收窄。 |
| topic1-B\|DF-08\|0 | FIXED_BY_COMMIT | FIXED_BY_COMMIT | 一致 | `f6461d7` 引入 `66_336`；HEAD `:405` 已把 `0.83%` 标为 prior，live 闭式 `~1.22%` 有 `test_config.py:196` 与 `test_extraction.py:286` 守护；台账所称条目锚点 382 在 pin 与 HEAD 均为空行亦核实。 |
| topic1-B\|UD-01\|0 | STILL_REAL | STILL_REAL | 一致 | `git merge-base main dev` 退出码 1；`rev-list --count` 为 main=1 / dev=330 / main..dev=330；main root 仍是 `051f247`（仅 .gitignore + LICENSE）→ 拓扑事实未变（台账已注明正文 174/174 过期为 330/330）。 |
| topic2-A\|FIX-001\|0 | FIXED_BY_COMMIT | FIXED_BY_COMMIT | 一致 | 自行 AST 复算：pin 48 处 `allclose`、含 rtol 0 处、无任何容差 3 处（`test_extraction.py:566`、`test_extraction_phase.py:241`、`test_gating.py:45`）；HEAD 47 处、含 rtol 47 处、省略 0 处；`src/` 仅 `sphere.py:596` 且 `rtol=0.0`；lint 门禁 exit 0；`df4a1d2` 在窗口内。 |
| topic2-A\|FIX-006\|0 | FIXED_BY_COMMIT | FIXED_BY_COMMIT | 一致 | HEAD `src/decompmoe/metrics.py:159-162` 全死 SP 返回 `torch.full((), nan)`，pin 同分支为 `_ZERO`（其余 `_ZERO` 在 :103/:174/:237）；wayfinder `:580`/`:588` 明文要求 NaN 且禁 0.0；`642d8e9` 在窗口内。 |
| topic2-A\|FIX-007\|0 | FIXED_BY_COMMIT | FIXED_BY_COMMIT | 一致 | pin `:778` 旧句「MUST be attained (not merely bounded above)」在 HEAD 零命中，`:820` 逐字含三处改写（one WITNESS / is WRONG off the sphere / supremum over the closed range of β）；`c568803` 在窗口内。 |
| topic2-A\|FIX-020\|0 | PARTIALLY_REAL | PARTIALLY_REAL | 一致 | governance spec 恰 15 个 `req-gov-` anchor（1..8、10..16，无 9）；`:770` req-gov-13 承担一般义务、`:774` 末句明文豁免 relative 项缺省的 absolute-only 比较器 → 「推导」一支仍开、「枚举」一支已由别的 Requirement 闭合。 |
| topic2-A\|FIX-029\|0 | STILL_REAL | STILL_REAL | 一致 | `tests/test_metrics.py:161`/`:166` 的 `1e-10` 与 pin 同号同字，测试函数 `:135` 仍在；`src/` 与 `scripts/` 对 `1e-10`/`finfo` 均零命中；rtol 门禁不覆盖裸标量阈值 → 定阈机制缺陷仍在。 |
| topic2-A\|FIX-034\|0 | NEVER_EXISTED | NEVER_EXISTED | 一致 | 结构性反证可复算：skeleton spec `:115` 在 pin 与 HEAD 逐字写明 seeded Monte-Carlo、样本数 `1_000_000`、种子 `20260929`；全 specs 树 `seeded Monte-Carlo` 仅 1 处（decompmoe-skeleton），wayfinder `:267` 自称引用 req-6 且写 θ̂ → 「spec 未写明」不成立，反证充分。 |
| topic2-B\|ARC-002\|0 | MOVED | MOVED | 一致 | `git grep -n acos HEAD -- src/` 零命中（仅 `metrics.py:169`、`sphere.py:526` docstring 提 versine），测试字面量由 a87c3dc 的 `:251` 漂到 HEAD `:562` → 实体未变、坐标失效；附带：台账称 skeleton `:115`「逐字未变」略松（该行文本在 a87c3dc→HEAD 有小幅改写，但坐标角色不变）。 |
| topic2-B\|FIX-002\|0 | FIXED_BY_COMMIT | FIXED_BY_COMMIT | 一致 | `tests/test_beta.py:461` 以 `torch.equal(grad_c, B * C)` 钉死梯度符号、`:218` 钉死数值符号；`distance.logit` 求值点由 pin 的 2 处增至 HEAD 的 15 处；`de7f4cf`/`be4607f` 在窗口内。 |
| topic2-B\|FIX-003\|0 | PARTIALLY_REAL | PARTIALLY_REAL | 一致 | 我方独立变异复算：`denom=clamp_min(1.0)` → 1 failed（`test_centroid_driver_masked_mean_below_unit_soft_mass`）、`mean→mean_n` → 1 failed（`test_empty_cell_mean_selection_is_structural`）、`denom=clamp_min(1e-9)` → 27 passed 与基线逐条相同且 `test_empty_cell_preserves_centroid` 仍绿 → 两支消解两支残留，收窄成立。 |
| topic2-B\|FIX-004\|0 | FIXED_BY_COMMIT | FIXED_BY_COMMIT | 一致 | 插桩复算（EMA 分支打印标记）跑 HEAD 的 `test_near_zero_candidate_fallback` 即打印 `EMA_FALLBACK_FIRED` → 分支确被进入；突变为 `use_old = norm < 1e-3` 得 1 failed / 26 passed（被杀于该测试）；float64 夹具由 `df4a1d2`（post-pin）引入。 |
| topic2-B\|FIX-005\|0 | PARTIALLY_REAL | PARTIALLY_REAL | 一致 | 复算 200 个种子：‖candidate‖<1e-9 者 59、未触发 141、其中 `normalize(candidate) == centroids[0]` 者 0；夹具与 pin 逐字同（仅断言由 allclose 强化为 `torch.equal`），改种子为 7 即变红 → 巧合触发仍在、但「无失败信号」一支已被消解 → 收窄。 |
| topic2-B\|FIX-015\|0 | STILL_REAL | STILL_REAL | 一致 | `git diff dde0e1d HEAD -- <该 tasks.md>` 为空、blob 15,320 字节；`raw.decode('utf-8')` 抛 UnicodeDecodeError start=32 end=34；最大非法子段 126 处（125 处为 2 字节 E 前缀 + `0x3F`，1 处为 offset 15318 的末位截断）；受追踪 blob 数 786→984 → 缺陷仍在。 |

## 台账层面的两条结论

**(a) `disposition` 与 `verdict_after` 的相容性：24 条中 23 条相容，唯一例外是 `topic2-B|ARC-002`。**
该行裁决为 `MOVED`（台账自述「实体位置未变……因此仍在修复范围内」）却配 `NO_ACTION`，与台账自己写明的「`NO_ACTION` 只允许配非仍真裁决」相抵触；而它也是全台账 167 行中**唯一**一条仍真类裁决配 `NO_ACTION` 的行（`STILL_REAL` 36 条、`PARTIALLY_REAL` 20 条全部配非空目标；`FIXED_BY_COMMIT` 103 条、`UNVERIFIABLE` 6 条、`NEVER_EXISTED` 1 条配 `NO_ACTION` 均合规），故属孤例而非口径差异。其余 23 条相容，含 `PARTIALLY_REAL` 均配非空目标、`UNVERIFIABLE` 配 `NO_ACTION`（弃权不等于仍真）。

**(b) 复算材料是否充足：足以让读者复算出全部 24 条裁定，但可复算性来自 `review_basis` 散文，而非结构化判据字段。**
每条都带可执行命令 + 实测结果 + 复核理由，我据此逐条完成复算（无一条因缺材料而弃权）；但 `criterion_command` / `criterion_exit` / `criterion_output_digest` 这组结构化字段在 167 行中仅 19 行非空、24 条样本中仅 3 条非空，且这 3 条**全部无效**（FIX-001 `git show HEAD:tests/*.py` 空输出、FIX-029 `grep -rn '1e-10' src/` exit 1、ARC-002 `grep acos src/` exit 2），台账已自行标注「不作为判据」——若读者只取结构化字段，这 3 条会得到错误结论；此外还有少量引用行段漂移（AC-04 引 `120,131` 实为 `:115`/`:152-157`；ARC-002 的 skeleton `:115`「逐字未变」略松）。结论：判据内容够用，判据的**结构化承载**不足。

---

## 复查结论（本节由 change 主持方在抽查后追加）

抽查结论为「24 条复算，裁决 24/24 一致」。抽查同时查出了**一处台账自身的缺陷**，已当场修复并重新生成台账：

### 缺陷 1：`MOVED` 被当成「非仍真」而路由为 `NO_ACTION`（已修）

- **现象**：全台账唯一一条 `MOVED` 裁决（`topic2-B|ARC-002`）配了 `NO_ACTION`，与台账自己写明的
  「`MOVED` ……因此仍在修复范围内」「`NO_ACTION` 只允许配非仍真裁决」相抵触。
- **根因**：工具的 `disposition_of()` 把「仍真」集合写成 `("STILL_REAL", "PARTIALLY_REAL")`，
  漏了 `MOVED`。裁决词汇表与路由规则来自两份不同来源（六类词汇抄自审计分类法，
  路由规则抄自 design），两者对 `MOVED` 是否仍真的表述在工具代码里没有对齐。
- **判据**：审计自己的分类法 `.audit/wayfinder-opsx-code-review/context/04-verdict-taxonomy.md`
  §1.5 标题即「**MOVED：仍要修，只是行号被冲掉**」，正文「MOVED 判的是『实体缺陷位置未变、
  finding 记的行号已失效』，因此它仍在修复范围内」。故 `MOVED` 属仍真，须路由。
- **修法**：工具新增 `STILL_OWED_VERDICTS = ("STILL_REAL", "PARTIALLY_REAL", "MOVED")`，
  `disposition_of` / 台账写出相容性检查 / 路由表 / `--verify-ledger` 四处统一改用该集合；
  `--self-test` 增两条断言（`MOVED` 必须配非空目标）。重生成后 `ARC-002` 的处置由
  `NO_ACTION` 改为 `DIRECT_FIX`（其桶为 `direct-fix`：首项 artifact 是 `src/decompmoe/**`）。
- **影响面**：全台账仅此 1 行为 `MOVED`，故仍真条目由 56 条变为 57 条，`NO_ACTION` 由 111 变为 110。

### 缺陷 2：结构化判据字段承载不足（**未修，已记为已知局限**）

- **现象**：24 条样本中仅 3 条的 `criterion_command` 非空，且这 3 条**全部无效**
  （空输出或退出码非 0），台账已自行以 `criterion_note` 标注「不作为判据」。
- **判断**：这是**采集口径**问题而非错误：工具只从「`证据` 字段」里取第一条反引号命令，
  而多数条目的判据写在散文里（要 AST 遍历、要变异实验、要在本机 Linux 上实跑门禁）。
  强行把散文转成命令会制造假判据，比空着更坏。
- **处置**：不修采集口径，改为在台账 `evidence/reverify_ledger.md` 的「已知局限」节明写
  「可复算性由 `review_basis` 散文承载，读者不得只取结构化字段」，并保留 `criterion_note`
  对空输出/失败输出的逐条标注（该项已在本轮补入工具）。

### 抽查未覆盖的部分（如实声明）

- 抽查是**抽样**（24/167），不是全量复算；未抽到的 143 条没有独立读者复算过。
- 抽查只验「台账是否自足到可被独立复算」，**不验台账的裁决是否正确**——后者由四批复核
  （`evidence/review_batches/overrides-*.json`，共 167 行）承担，其正确性依赖复核者本人。
