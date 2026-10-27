# 路由表 · 复验台账的处置去向

测量点：`HEAD eda3d4e`。本表由 `evidence/tools/reverify_corpus.py` 从`evidence/reverify_ledger.json` 派生，**不手写**，因此与台账不会漂移。

## 规则

- 只有 `STILL_REAL` / `PARTIALLY_REAL` 产生动作；动作目标由该条**原有的桶归属**决定：
  `opsx-change` 桶 → 新 OpenSpec change；`direct-fix` 桶 → 直接修复；
  `user-decision` 桶 → §3 待裁决表。
- 其余一律 `NO_ACTION`，并在台账的 `review_note` / `review_basis` 里写明理由。
- 弃权（`UNVERIFIABLE`）不产生动作，但**不产生关闭**；重开条件记在台账与收口记录里。

## 概览

| 去向 | 条数 |
|---|---|
| 新 OpenSpec change | 18 |
| 直接修复（代码 + 测试） | 21 |
| 用户裁决待裁决表 | 12 |
| 审计台账（审计自身文档） | 6 |
| `NO_ACTION`（非仍真，不路由） | 110 |
| **仍真合计** | **57** |

## §1 新 OpenSpec change

| 清单 | id | 严重性 | 位置（HEAD） | 复核依据 |
|---|---|---|---|---|
| topic1-A | AC-02 | MAJOR | `src/decompmoe` | 该覆盖率口径是 pin 态测量，其三个独立佐证在 HEAD 全部失效：UR 已有测试调用（test_a3_contract_alignment.py）、MVPConfig 字段集已有精确集合断言（test_config.py:39）、d_c≠16 已被 d_c∈{2,4,6,8,32} 覆盖；logit 值域/grad |
| topic1-A | AC-19 | MAJOR | `openspec/changes/archive/2026-09-29-fix-voronoi-angle-measurement-layer-semantics/tasks.md:64` | 上游 openspec archive 吞 anchor 的机制在 HEAD 仍在（CLI 已到 1.14.3，scripts/run_gates.py 仍逐字记录「openspec archive drops the anchor of the Requirement following the one it rew |
| topic1-A | AC-21 | MAJOR | `scripts/` | 仓库在 HEAD 仍无任何 CI 配置：.github/ 不存在、.gitlab-ci.yml 不存在，根目录与两层子目录下除 openspec/config.yaml 外无任何 yml，亦无 pre-commit/Makefile 等钩子；门禁仍只能人工触发，anchor 吞掉与制品非法这类事故没有强制拦截点。 |
| topic1-A | AC-37 | MEDIUM | `src/decompmoe/safeguards.py:42` | 残留仍成立：_dead_expert_threshold 的 1/(2·N_e) 参数化依赖仍只被两个硬编码点断言（N_e=16、N_e=64），没有一般性守护——查表变异体 MUT3（按 N_e 查表）与 MUT4（1/(2·round(sqrt(N_e))²)）在 N_e=16 给 1/32、N_e=64 给 1/ |
| topic1-A | AC-39 | MEDIUM | `tests/test_extraction.py:408` | 残留仍成立：spec req-15 仍写「NO occurrence of `StraightThroughEstimator` or `straight_through` in `src/decompmoe/`」，而执行者 tests/test_extraction.py::test_no_surrogate_in_ |
| topic1-A | AC-40 | MEDIUM | `openspec/specs/decompmoe-skeleton/spec.md` | 残留仍成立且已用变异实测确认：tests/ 中 1_000_000 与 20260929 只出现在 docstring 与符号引用里，无任何 == 断言；把 VORONOI_AREA_SEED 改为 12345 且 VORONOI_AREA_SAMPLES 改为 100_000 后，全套件仍 713 passed /  |
| topic1-A | AC-48 | MEDIUM | `tests/test_sphere.py:943` | 「被不存在的 theta_conv(d_c) 阈值门控」这一半已不成立（HEAD 全仓 theta_conv 零命中，门控改为面积条件 ∀i: A_i<0.5，由 test_voronoi_angle_precondition_is_area_below_half 以解析闭式守护）；但「单向性在测试层只有方向约束、无幅 |
| topic1-A | AC-61 | MINOR | `tests/test_schedule.py:184` | 浮点闭式断言缺 actual= 内嵌值仍成立：tests/test_schedule.py 的 phase_beta_max 精确值断言仍写成裸 `== pytest.approx(...)`，失败消息不含实际值，违反 governance req-gov-1 obligation 5；同文件另有若干已带 actual |
| topic1-A | AC-77 | MINOR | `src/decompmoe/schedule.py:182` | 定义域守卫仍未加：HEAD 的 gamma_reset_for_phase4 仍是裸 `math.log(beta_p3 - 1.0) - math.log(BETA_MAX - beta_p3)`，spec 也仍未声明 β_p3 有效域；但条目点名的「β_p3 = 1.0 在 Phase 3 可达」这一可达性前提已消 |
| topic1-A | AC-83 | MINOR | `openspec/specs/wayfinder/spec.md` | 闭式分解层已部分有对账：HEAD tests/test_config.py 逐字钉住 P_attn/layer = 4_194_304（L301/L311）与 P_router/layer = 32_896（L102/L360）；但 P_emb = 32_768_000 仍无字面量断言，只由 tying 反事实测试经  |
| topic1-A | AC-84 | MINOR | `openspec/specs/wayfinder/spec.md` | 条目自陈的两半在 HEAD 均维持：finding「spec 完全没写条件」是误报（req-11 正文 L255 逐字写「The geometric self-consistency check MUST hold (θ_Voronoi > θ_{1/e} strictly under the MVP configur |
| topic1-A | AC-88 | MINOR | `openspec/specs/wayfinder/spec.md:847` | 聚合族内被点名的实例全部消解：req-36 的 L434-505/L450/L453/L454/L456/L416/L413 族、req-34 的 L831→L251、req-2 的「req-11 L211」在 HEAD 均改为 anchor 引用（`#req-20-mci`、`#req-13`、`#req-11`）。 |
| topic1-A | AC-91 | MINOR | `openspec/specs/wayfinder/spec.md:711` | γ/β 空间间隙的中间量仍无测试守护：HEAD 的三个数值 4.54e-5（γ-space 间隙）、1.5899599e-6（β-space 残差）、0.0350220952386（局部斜率）仍只出现在 wayfinder L711 正文与 tests/test_beta.py L162-163 的注释里，无任何断言； |
| topic1-A | AC-95 | MINOR | `wayfinder/map.md` | 三处计数已修正两处：map.md 由「全部 20 tickets 关闭」改为「全部 23 tickets 关闭」（实况 23），WF-2 条目补 (historical,) 标注并写出当前实况「23 ticket / 36 锚点 / 36 Requirements / 103 Scenarios」；但该 Scenari |
| topic2-A | FIX-020 | MAJOR | `openspec/specs/governance/spec.md` | 主体成立但范围已收窄：F-01 类默认值缺陷现由 HEAD 的 req-gov-13/14/15/16（:770 起）承担一般义务并有 lint 门禁，但 req-gov-13 末句（:774）明文豁免 relative 项缺省的 absolute-only 比较器——那正是 FIX-029 所属类别——且 req-g |
| topic2-A | FIX-041 | MINOR | `openspec/specs/governance/spec.md` | 缺陷实体在 HEAD 仍在：governance/spec.md 的 anchor 序列仍为 req-gov-1…8、10…16，req-gov-9 不存在，编号空档原样保留，悬空散文引用也仍在（md 散文剔除 evidence/ 口径 pin 20 处 → HEAD 25 处；全文件类型口径 40 处 → 69 处  |
| topic2-A | FIX-042 | MINOR | `openspec/specs/wayfinder/spec.md` | 豁免现状在 HEAD 未变：scripts/lint_no_source_field_drift.py:475 起的 SOURCE_EXEMPTIONS 仍为 20 条（skeleton 19 + wayfinder req-34），实跑该 lint exit 0 并报「20 grandfathered absence |
| topic2-A | OPX-4 | MAJOR | `.audit/gradual-review-2026-10-07/lists/direct-fixes.md` | 沿用前轮判定 PARTIALLY_REAL，独立复算未发现可证伪的事实错误：定量指控仍被推翻（HEAD C4 seen=851、judged 527 = 61.9%），定性根因仍在（req-gov-6 clause 3 仍把 id 唯一性限定在单一 spec 文件内、clause 3a 明文认可跨 capability |

## §2 直接修复（代码 + 测试）

| 清单 | id | 严重性 | 位置（HEAD） | 复核依据 |
|---|---|---|---|---|
| topic1-B | DF-07 | MINOR | `CLAUDE.md` | 四类残留中三个实例在 HEAD 已不存在：`git branch -a -vv` 无 `worktree-agent-aaca167863d597599` / `worktree-agent-ae19e963fe5074bcf` / `feat/auto-20260904-b6fca17d` / `worktree/q |
| topic2-B | ARC-002 | MINOR | `src/decompmoe/` | 审计文本的实质断言在 HEAD 仍成立（src/ 内既无 acos 也无 versine 实现，θ_{1/e} 只作为测试字面量存在），但 finding 记录的行号已失效：tests/test_sphere.py:251 → :562、wayfinder/spec.md:263 → :267、:251/:280-28 |
| topic2-B | FIX-003 | MAJOR | `tests/test_extraction.py:622` | 四个子缺陷两个消解、两个仍在：删守卫突变（mean → mean_n）现被 tests/test_extraction.py:519 的结构化 AST 断言杀掉，被禁的 clamp_min(1.0) 分母现被 tests/test_extraction_phase.py:170 杀掉；但「spec 明令禁止的 clam |
| topic2-B | FIX-005 | MINOR | `tests/test_extraction.py:794` | 「靠浮点巧合触发、非结构性保证」在 HEAD 仍成立：夹具一字未改，实测 200 个种子中仅 59 个把 ‖candidate‖ 压到 1e-9 阈值以下。但原文的后果「静默消失、无失败信号、分支未进入与分支行为正确在断言层面不可区分」被证伪：HEAD 的断言已强化为 torch.equal，种子一旦不触发，分支未进入 |
| topic2-B | FIX-010 | MAJOR | `scripts/lint_pointer_detector.py:328` | 后果段两半，一半已消解一半仍在：「POSIX 上退化为对空集合的判定」已被 867bf2f 消解（本机 scan() 实读到 5 个站点）；但「门禁的通过条件依赖 historical ≥ 1 这一树状态」仍成立——945dd8b 新增的人口下限是 baseline 相对比值，今日 floor = 224//200 = |
| topic2-B | FIX-013 | MAJOR | `scripts/lint_no_line_pointers.py` | 本条的定量指控在 HEAD 已被推翻：C4 实见 851 处引用、判定 527（61.9%），不是「不足六分之一」；逃逸路径也已补上分类（5 个成因）与剔除集披露。但残余未消解：312 条被跳过（36.7%），其中 A1「落在不拥有该 id 的 peer spec」17 条即跨 capability 错指，按 id 解 |
| topic2-B | FIX-015 | MAJOR | `openspec/changes/archive/2026-09-23-07-fix-spec-territory-seeding-phase-0/tasks.md` | 唯一无法 UTF-8 解码的受追踪 blob 在 HEAD 原样存在（15,320 字节，与 pin 逐字节相同），并被独立复算为 126 处最大非法子段——比原文「offset 32 单点」更严重：125 处是 0x3F 替换，另有 1 处是末位截断。 |
| topic2-B | FIX-017 | MAJOR | `src/decompmoe/schedule.py` | 四处引号型标题引用在 HEAD 仍全部无法解析：src/decompmoe/schedule.py:137-138 的「Phase-2 entry γ reset places β^param in the cap-saturated region」、tests/test_loss.py:22 的「L_lb close |
| topic2-B | FIX-018 | MAJOR | `openspec/specs/wayfinder/spec.md:630` | 唯一 deferral 记录仍在代码 docstring 且仍指向从未存在的 change：src/decompmoe/viz.py:1 仍写「Req 21」（可视化条款实为 wayfinder req-25，现 :628），:3-4 仍写「deferred to a §6/§7 waiver change」；open |
| topic2-B | FIX-019 | MINOR | `src/decompmoe/viz.py:1` | 裸 Req N 仍在且更普遍：HEAD 的 src/decompmoe/ 共 88 处裸写、14 个文件（pin 为 24 处 / 13 文件），而 req-1…req-23 仍同时存在于 wayfinder 与 decompmoe-skeleton 且语义不同，capability 限定信息在文本中依旧不存在。错指一 |
| topic2-B | FIX-021 | MAJOR | `openspec/changes/**` | 六个不存在的 anchor id 在 HEAD 的 openspec/changes/ 散文里仍被引用，共 74 处（req-36 ×39、req-gov-9 ×25、req-101 ×4、req-37 ×3、req-100 ×2、req-gov-33 ×1）；这 6 个 id 在三份 live spec 中一个都不存 |
| topic2-B | FIX-023 | MAJOR | `wayfinder/tickets/A6b-1.md:35` | A6b-1.md:35 的「竞争动力学辅助 β 更新」在 HEAD 仍是全仓该短语唯一的可执行语境命中，仍无 (historical 标注)，且仍位于 Question 段；同文件 Resolution 段记录的仍是 Projected SGD 方案（β_i (Projected SGD, β 自由学习)），二者未被登 |
| topic2-B | FIX-025 | MINOR | `src/decompmoe/metrics.py` | 五个退化分支里只有 SP 全死一支在 HEAD 被覆盖（哨兵已改为 NaN，插桩命中 4 次）；R_H 的 n<2、D_chord 的 N_e<2、MCI 的 T_n≤0 与 total≤0、CG 的 grad.numel()==0 五个分支体在 713 个测试下仍 0 次执行。 |
| topic2-B | FIX-026 | MINOR | `tests/test_beta.py:133` | 两个 β₀ 字面量在 HEAD 仍并存，且仍无任何制品记录哪一个属于哪个框架、差异来源未被溯源：tests/test_beta.py:133-134 的 1.0350582488933886469 与 spec 的 1.035060160968266571803。 |
| topic2-B | FIX-030 | MAJOR | `wayfinder/map.md:67` | map.md:67 的 Scenario 计数注记仍写 103，而 HEAD 的 wayfinder/spec.md 实为 116 个 Scenario（Requirements 36、anchor 38 两项仍相符）；这是 req-gov-4 三条传染通道中唯一仍开放的一条——为消除 stale 而加的计数注记自身已 |
| topic2-B | FIX-031 | MAJOR | `openspec/changes/**` | 裸 <cap>/spec.md 引用在 HEAD 增至 484 处（wayfinder/spec.md 215、governance/spec.md 190、decompmoe-skeleton/spec.md 79），而 git log --diff-filter=ADR 对 wayfinder/spec.md 仍为 |
| topic2-B | FIX-032 | MAJOR | `openspec/changes/archive/**` | 归档 tasks.md 的未勾选框数量与 pin 逐条相同：120 份归档 tasks.md 中仍有 32 个 change 含未勾选框、合计 167 个；归档制品不参与门禁，故该形态在门禁层面仍完全不可见。 |
| topic2-B | FIX-035 | MINOR | `openspec/changes/2026-09-26-followup-spec-wording-bugs-after-precision-disclosure` | 两个空壳目录在 HEAD 仍无任何受追踪文件（git 结构上不追踪空目录），而引用它们的散文仍存在：按裸 change 名计 153 + 65 = 218 处。原文「被 .gitignore 排除，故 git status 无 ?? 条目」这一成因仍不成立（git check-ignore 对该路径返回 NOT ign |
| topic2-B | FIX-043 | MINOR | `tests/test_a3_contract_alignment.py:600` | 裸 == 钉定浮点字面量的写法逐字仍在 HEAD：tests/test_a3_contract_alignment.py:600/:601 仍是 assert float(metrics.UR(torch.zeros(16))) == 0.0 与 …torch.zeros(4, 16))) == 0.0；req-gov |
| topic2-B | FIX-044 | MINOR | `wayfinder/map.md:54` | 四处 (historical, …) 标注的粒度仍不一致：map.md:54/:55 仍只覆盖同一行的某一个量而放过同行其余量（N_e=64 / Capacity Factor 32x / β schedule 1.0→16 / θ_Voronoi≈52°），map.md:45 的 A2-2 修订仍只有正文措辞而无 ( |
| topic2-B | FIX-045 | MINOR | `openspec/specs/decompmoe-skeleton/spec.md` | 单行承载两职的结构未变且更重：HEAD 的 decompmoe-skeleton/spec.md:501 仍是 req-19 Scenario 1 的一条 THEN 子句，头部是完整容差公式与「DISPLAY FORM, not a normative equality」限定，尾部是旧界 [1 − 2ε, 1] 的 o |

## §3 用户裁决待裁决表

| 清单 | id | 严重性 | 位置（HEAD） | 复核依据 |
|---|---|---|---|---|
| topic1-A | UD-01 | MAJOR | `CLAUDE.md:48` | 拓扑阻塞仍在 HEAD：`git merge-base main dev` 退出码 1（无共同祖先），main 历史长度 1、dev 330，故 `main..dev` = 330 等于 dev 全史，指标仍失效。CLAUDE.md §4 新增了「本节通道当前未启用」的说明，但那是状态披露而非拓扑对齐，通道仍不可执行。 |
| topic1-A | UD-02 | MAJOR | `CLAUDE.md` | 本地事实复现且未变：本地无 release 分支、remote-tracking 也无 `*/release`、本地 tag 数为 0；但「仓库 tag 数为零」覆盖远端的说法本轮取不到证——`git ls-remote --tags origin` 因 publickey 权限失败，远端 tag 不可判定，只能限定为 |
| topic1-A | UD-03 | MAJOR | `workflows/wf_fd517ac0-d53.json` | 封条在本机可达并逐字存在：workflow 文件在 ~/.claude/projects/…/workflows/wf_fd517ac0-d53.json（268 263 B），logs[0]/[3]/[4] 三条 hand-back 各带 SECURITY WARNING [Irreversible Local De |
| topic1-A | UD-04 | MAJOR | `CLAUDE.md:48` | 治理张力在 HEAD 仍逐字成立：CLAUDE.md L21 仍把 wayfinder/map.md + 23 tickets 定为「参考性、非约束性」，L92 的 2026-08-21 裁决同向；同时 L32/L34 与 L94 仍要求 ticket 端维护 (historical, …) 标注并引用 governa |
| topic1-A | UD-05 | MINOR | `src/decompmoe/schedule.py:239` | 可观察事实仍成立但 spec 侧诉求已闭合：schedule.py 的 beta_effective 仍返回 leaf tensor（`return torch.tensor(float(beta_raw.clamp(...).item()))`），Phase 1–3 的 γ→β^eff 梯度仍为 0；而 HEAD w |
| topic1-A | UD-06 | MINOR | `REVIEW-LEDGER.md` | 台账仍未回流主干：分支 audit/sdd-review-2026-09-04 @ f8e5b26 上 REVIEW-LEDGER.md 为 312 行，dev 树中该路径计数 0；与 dev 比差异量为 `312 增 0 删`（纯新增，非条目原述的 201 增 63 删），分叉形态为该分支比 dev 少 1 个独有  |
| topic1-B | UD-01 | MAJOR | `CLAUDE.md:48` | 拓扑事实未变：`git merge-base main dev` 退出码 1（无共同祖先），`git rev-list --count main` = 1、`git rev-list --count dev` = 330、`git rev-list --count main..dev` = 330，main 的 roo |
| topic1-B | UD-02 | MAJOR | `CLAUDE.md` | 同 id 行取同一裁定（收口记录 `evidence/ud-bucket-closure.md` 的口径）：本地事实复现且未变——`git branch --list release` 为空、`git branch -r --list '*/release'` 为空、`git tag ／ wc -l` 为 0；但远端  |
| topic1-B | UD-03 | MAJOR | `workflows/wf_fd517ac0-d53.json` | 同 id 行取同一裁定，并**更正本行的取证范围**：仓内 `ls -d workflows` 为空只说明该 workflow 不在仓库内，不能证明证据不可及。证据实际在本机可达——`~/.claude/projects/-home-bra1n0-myProject-DecompMoE/a553f54e-…/workf |
| topic1-B | UD-04 | MAJOR | `CLAUDE.md:48` | 张力的两端在 HEAD 都还在：`CLAUDE.md:21` 把 `wayfinder/map.md` + 23 tickets 列为真相源第 4 档「参考性、非约束性」；`CLAUDE.md:92`（§8 2026-08-21 裁决）同向；`CLAUDE.md:94`（§8「非约束性」的确切含义）仍要求 ticket |
| topic1-B | UD-05 | MINOR | `src/decompmoe/schedule.py:239` | 同 id 行取同一裁定，并**更正分类**：spec 侧诉求已闭合（wayfinder spec L722-726 具名 Scenario「The γ gradient path exists only from Phase 4 onward」，并写明 Phase 1–3 的 ∂β^eff/∂γ ≡ 0）；但条目所指的 |
| topic1-B | UD-06 | MINOR | `REVIEW-LEDGER.md` | 同 id 行取同一裁定：「从未回流主干」成立（分支 `audit/sdd-review-2026-09-04` @ `f8e5b26` 上 `REVIEW-LEDGER.md` 312 行，dev 树计数 0）；两处事实陈述已更正——差异量实为 **312 增 0 删**（非 201 增 63 删），分叉形态实为 de |

## §4 审计台账（审计自身文档）

| 清单 | id | 严重性 | 位置（HEAD） | 复核依据 |
|---|---|---|---|---|
| topic2-A | FIX-029 | MAJOR | `tests/test_metrics.py` | 定阈机制缺陷在 HEAD 仍未修：tests/test_metrics.py:135 的测试未删，:161 与 :166 两处 `1e-10` 裸标量阈值与 pin 逐字相同，既无 dtype eps 推导，也不被任何 lint 覆盖（scripts/ 下 `1e-10`/`finfo` 零命中；relative-to |
| topic2-B | FIX-027 | MAJOR | `.audit/README.md:11` | 索引仍只描述 2 个子目录，而 .audit/ 实际有 5 个（spec-math-audit、audit-verification、reviews、gradual-review-2026-10-07、wayfinder-opsx-code-review）；索引 mtime 仍是 2026-09-19 05:27；被索 |
| topic2-B | FIX-028 | MAJOR | `.audit/wayfinder-opsx-code-review/README.md:37` | README 的推进量与实测的差距比审计时更大：仍写「pin 后已 30 个 commit，累计改动 265 个文件」，实测为 153 个 commit / 628 个文件；漂移表仍停在 6593a06 → 188b9fb 的 D01–D10 十行，故该议题全部位置引用的现时有效性依旧不可从工件内部判定。 |
| topic2-B | FIX-036 | MAJOR | `.audit/wayfinder-opsx-code-review/context/06-known-false-positives.md:15` | 同一文件对「被证伪的 finding 数」仍给两个数：:15 写 10 条、:42 的 §1 标题写 17 条，7 条差额仍无解释；漏记的 archive-only 也仍存在——classified.json 主桶 76 条，文件只收录 40 条，未收录 41 条（其中若干条本身是 STILL_REAL 的实体缺陷）。 |
| topic2-B | FIX-038 | MAJOR | `.audit/reviews/` | harness 的落盘缺口未变且更重：.audit/reviews/ 现有 16 个 .py harness（审计时 12 个），其中 _verify_rtol.py（头号 F-9 rtol finding 的来源）、_dbg.py、_verify_findings.py、_validate_survivors{,2} |
| topic2-B | FIX-040 | MINOR | `audit-verification/README.md` | 三份 README 的自报行数与实测的 off-by-one 原样保留：audit-verification/README.md 声明 2353、实测 2354；spec-math-audit/README.md 声明 1018/592、实测 1019/593；其尺寸表声明目录合计 4399、实测 4761——同一目录 |

## §5 非仍真条目（不路由）

| 清单 | id | 新裁决 | 坐标状态 | 不路由的理由 |
|---|---|---|---|---|
| topic1-A | AC-01 | FIXED_BY_COMMIT | SAME_CONTENT | 原述「test_logit_range 与三条梯度测试全部内联 beta*(inner-1.0)、从不 import 被测原语」在 HEAD 不成立：test_logit_range 现直接调用 distance.logit，并加逐元素 `logits <= 1e-5` 与对跖/重合两端点可达性断言；「logit 原语零守卫」的缺陷实体已由 be4607f 消解。 |
| topic1-A | AC-01 | FIXED_BY_COMMIT | NO_COORDINATE | 改判行：来源裁决实测为 `STILL_REAL → CLOSED`（工具按 headline 首 token 误读为 STILL_REAL）。errata 明确本条闭合的是「前向值域无判别力」，动作为把 test_logit_range 改为调用 distance.logit；该动作在 HEAD 成立，故判 FIXED_BY_COMMIT。 |
| topic1-A | AC-03 | FIXED_BY_COMMIT | UNVERIFIABLE | 「logit 闭式与值域无原理级守卫、恒返回 0 变异体全绿」在 HEAD 不成立：test_logit_range 直接调用 distance.logit 并断言对跖点 logit(e1,−e1) ≈ −2β（β=4 时为 −8），恒返回 0 的变异体必在该断言处变红；test_logit_no_w_i 仍作为结构守卫存在。 |
| topic1-A | AC-04 | FIXED_BY_COMMIT | UNVERIFIABLE | spec 的凹性错误数值已被改正：HEAD skeleton req-6 写明 G 在整个 (0, π/2) 上严格凸、G'' 在 (0, π) 的唯一零点是 π/2（光滑拐点而非分支端），并专列 d_c=2 的仿射退化情形；82.8/98.1/179.1 在该 spec 内零命中。 |
| topic1-A | AC-05 | FIXED_BY_COMMIT | UNVERIFIABLE | test_voronoi_angle_convexity_boundary 已被删除，取代它的是用解析闭式 _cap_area_d2_closed_form 断言 G''>0 的 test_voronoi_angle_precondition_is_area_below_half；81.3148/82.6036/83.7313 三个伪零点已成为「retired artefact」反向护栏，测试层不 |
| topic1-A | AC-06 | FIXED_BY_COMMIT | MOVED | 裁决 FIXED_BY_COMMIT 在 HEAD 复核成立：_betainc_regularized 已改为自适应 8/16 点 Gauss–Legendre（按 _QUAD_RTOL 双阶一致），docstring HISTORY 段逐字保留 pin 态的 8.29e-07（6.633 ppm）与 x→1⁻ 的 1.57e-01，pin 与冻结 commit 的 5.239884e-2/7.8 |
| topic1-A | AC-07 | FIXED_BY_COMMIT | MOVED | 「球面归一化分母加 .detach() 后全套 passed」在 HEAD 不成立：tests/test_extraction.py 新增 test_extract_C_gradcheck（float64、atol=1e-5），extract_C 的第 (2)/(4) 步经 spherical_l2_normalize，分母 detach 必在该用例处变红；gradcheck 调用点由 0 增至  |
| topic1-A | AC-08 | FIXED_BY_COMMIT | MOVED | 「守卫的唯一信号是 assert '_VORONOI_MVP_TABLE' not in src 这条字面量扫描」已不成立：test_no_hardcoded_table_values 按 Scenario 规定形式 grep 四个 MVP 字面量，另有 test_canonical_voronoi_angle_has_no_constant_return_path 以 AST 三规则（R1 禁  |
| topic1-A | AC-09 | FIXED_BY_COMMIT | MOVED | 「只覆盖 2/13 点且阻碍正确化」两半均已消解：改用自适应求积后，test_betainc_error_uniform_toward_one 以 mpmath dps=50 为独立 oracle 扫 8 个角度点 + x→1 点 + MVP 点，断言全域 ／abs／<1e-12、最坏 <1e-14，且 x→1/MVP 相对误差比 <10（「跃变」不得返回）；钉死伪零点的 test_voronoi |
| topic1-A | AC-10 | FIXED_BY_COMMIT | MOVED | 「UR 闭式在 tests/ 下零调用零断言」已不成立：metrics.UR 实现 _UR_WINDOW_STEPS=100 的时间轴末窗语义，tests/test_a3_contract_alignment.py 专门断言 200 步历史与其末 100 步同值、且 (1/N_e)·Σ I[f_i>0] 的并集闭式被兑现。 |
| topic1-A | AC-100 | FIXED_BY_COMMIT | FILE_GONE | 被引 change 的制品在 HEAD 已不存在：openspec/changes/fix-review-findings-voronoi-precision-and-lineage/ 现为空目录、无 proposal.md，命名偏离 YYYY-MM-DD 前缀惯例的实体随之消失。 |
| topic1-A | AC-101 | FIXED_BY_COMMIT | FILE_GONE | 被引 change 的 tasks.md 已不在 HEAD：该目录现只剩 2 个空的 specs/<capability>/ 壳，「13 个未勾选 task」与「与自身 skip_specs 声明矛盾」的勾选账目漂移实体已消失（空壳本身已被登记为 documented noise）。 |
| topic1-A | AC-102 | FIXED_BY_COMMIT | FILE_GONE | b13-b16 change 已归档（openspec/changes/archive/2026-09-29-fix-b13-b16-src-docstring-and-line-ref-drift/），「24/24 完成且已落库却仍未 archive」的流程积压实体已消解。 |
| topic1-A | AC-11 | FIXED_BY_COMMIT | MOVED | 「spec 点名 torch.autograd.gradcheck，仓库内 0 次调用」在 HEAD 不成立：tests/test_extraction.py::test_extract_C_gradcheck 与 tests/test_beta.py::test_gradcheck_logit_wrt_C 两处兑现 skeleton req-7/req-8 的 gradcheck Scenari |
| topic1-A | AC-11 | FIXED_BY_COMMIT | NO_COORDINATE | 改判行：来源裁决实测为 `STILL_REAL → CLOSED`（工具按 headline 首 token 误读为 STILL_REAL）。errata 记录动作为新增 test_extract_C_gradcheck 与 test_gradcheck_logit_wrt_C 并把 gradcheck 调用点由 0 增至 2，该状态在 HEAD 成立，故判 FIXED_BY_COMMIT。 |
| topic1-A | AC-12 | FIXED_BY_COMMIT | MOVED | 「Scenario 规定四个字面量 grep、实际测试 grep 符号名」已不成立：test_no_hardcoded_table_values 现按 Scenario 规定形式对 0.9076/0.4494/0.380/0.0971 做原文子串 grep，并保留 _VORONOI_MVP_TABLE 作为历史 tripwire；检查形式与执行者已一致。 |
| topic1-A | AC-13 | FIXED_BY_COMMIT | SAME_CONTENT | 「MVPConfig 字段集契约零断言、加 beta_max 字段全绿」已不成立：test_mvp_field_set_is_exactly_the_geometric_constants_plus_beta_initial 用 dataclasses.fields(MVPConfig) 取全字段名并与 11 名字集合做精确相等断言，spec 禁止的 beta_max（以及 centroids）一 |
| topic1-A | AC-14 | FIXED_BY_COMMIT | SAME_CONTENT | Phase 0 球面范数矛盾已在两份 peer spec 间消解：wayfinder req-23 的范数 MUST 已收窄为 Phase 1–4 并写明「This narrowing resolves a peer-spec contradiction」，skeleton req-18 接任 Phase 0 归一化义务并明文「the two MUSTs are no longer in conf |
| topic1-A | AC-15 | FIXED_BY_COMMIT | UNVERIFIABLE | voronoi_angle/_cap_area 的凹凸性分区图已按真实数学改写：HEAD docstring 明确「G''(θ)=(d_c−2)·sin^{d_c−3}θ·cosθ/B，G 的唯一拐点是 π/2」，并把 81.3148/82.6036/83.7313 记为 RETIRED 伪影；src 文档与 spec 不再陈述与真相源矛盾的数学事实。 |
| topic1-A | AC-16 | FIXED_BY_COMMIT | MOVED | 「免责声明挂在不被违约的一侧」已不成立：HEAD canonical_voronoi_angle docstring 给出 d_c=2/4/6/8/16/32 六个宽度的角度域偏差（3.54e-14…6.10e-16），并声明该旧警告「no longer applies and MUST NOT be reintroduced without re-measuring」——偏差量级与方向均被覆盖。 |
| topic1-A | AC-17 | FIXED_BY_COMMIT | UNVERIFIABLE | CentroidDriver.step 的 mask 已由 `mask: Tensor ／ None = None` 改为必填位置参数 `mask: Tensor`（无默认值），缺 mask 即抛错；broadcast 同一均值的 territory-collapse 分支不再可达，spec 签名与实现一致。 |
| topic1-A | AC-18 | FIXED_BY_COMMIT | MOVED | 反射分支测试现已真正执行该分支并被其钉住：断言 `_cap_area(π, d_c) ≈ 1.0`，构造使某 cell 面积 > 0.5 的夹具，并对 `_cap_radius` 打桩记录每次求逆，断言确实出现过面积 >0.5 且其半径 > π/2（原「通过但对量级跳变不敏感」的形态已不存在）。 |
| topic1-A | AC-20 | FIXED_BY_COMMIT | UNVERIFIABLE | 「门禁清单对 anchor 事故全部返回 exit 0」已不成立：HEAD 的门禁入口 scripts/run_gates.py 内含 check_anchor_coverage()（逐 Requirement 核对 anchor 覆盖并报重复声明），与 --specs 那条不带 --strict 的路径区分开，锚点 100% 覆盖这一硬约束已有可执行形式。 |
| topic1-A | AC-22 | FIXED_BY_COMMIT | FILE_GONE | 被引的两个 100% 完成 change 均已归档（b13-b16 与 b15-test-loss 现各在 openspec/changes/archive/ 下），「既无 specs/ delta 也无 skip_specs 标记、永远无法走完归档」的非法制品实体已消失。 |
| topic1-A | AC-23 | FIXED_BY_COMMIT | ABSENT_UNREACHABLE | b10-b11-b12 change 已归档为 openspec/changes/archive/2026-09-29-fix-b10-b11-b12-test-guard-fidelity/，目录已进入版本控制、其 delta 也已 sync 进主 spec——HEAD skeleton req-6 用 `≈ 1.1735 rad (≈ 67.24°)` 的 4dp 展示并由 `round(θ, |
| topic1-A | AC-24 | FIXED_BY_COMMIT | MOVED | lint 现强制反链指向具体票文件：REQUIRED_FORM_PATTERNS 把 `wayfinder/tickets/` 映射为 `wayfinder/tickets/[A-Za-z0-9]+-[0-9A-Za-z]+\.md`，裸目录形式与无 .md 后缀形式不再能与规范形式区分（脚本注释即以 AC-24 命名该规则）；未映射 capability 回落到同一严格票形式而非宽松前缀。 |
| topic1-A | AC-25 | FIXED_BY_COMMIT | SAME_CONTENT | 「门禁结论无法复现」已不成立：run_gates.py 在运行前后各取一次工作树快照，差异时报 `GATE RESULT INVALID: worktree changed during run` 并返回 EXIT_INVALID(2)，与报红的 exit 1 严格区分，明文拒绝把它读成 pass。 |
| topic1-A | AC-26 | FIXED_BY_COMMIT | MOVED | 本条是「镜像分歧误合」的先例记录，来源三镜 verdict 一致为 FIXED_BY_COMMIT（fixingCommit=315065e），审计自身 [2026-10-03 复验] 已纠正该误合；HEAD 复核确认 pin 态 `actual=` 计数为 10、pin blob 与 b272787 blob 逐字节相同，且 315065e 是 HEAD 祖先，FIXED_BY_COMMIT 成 |
| topic1-A | AC-27 | FIXED_BY_COMMIT | MOVED | 「行号漂移成族失效」已消解：req-36 整段被移除、其四条保证迁至 req-20（新增 req-20-mci / req-20-source 块锚）与 governance req-gov-6，三份 spec 正文的行号字面量清零，并新增 scripts/lint_no_line_pointers.py 四类门禁（C1 行号引用 / C2 anchor 唯一与覆盖 / C3 正文内联 ancho |
| topic1-A | AC-28 | FIXED_BY_COMMIT | UNVERIFIABLE | COMMON 事实 #4 的口径已在 spec 中精确化：HEAD skeleton req-6 写明 G 在 (0, π/2) 严格凸、G''(π/2)=0 且 π/2 是光滑拐点而非分支端，并专列 d_c=2 的仿射退化情形（G''≡0、严格凸退化为恒等、Jensen 取等号、前置条件仅余 ∀i: A_i<0.5）。 |
| topic1-A | AC-29 | FIXED_BY_COMMIT | ABSENT_UNREACHABLE | 「诚实边界」的可执行部分已闭合：HEAD skeleton req-6 给出正确的 Jensen 推导与正确前置条件（面积条件 ∀i: A_i<0.5，而非不存在的 theta_conv 阈值），并明写「The one-sided bound MUST therefore NOT be asserted unconditionally — beyond a hemisphere it is OBS |
| topic1-A | AC-30 | FIXED_BY_COMMIT | MOVED | 来源裁决 FIXED_BY_COMMIT（修复 commit a97e3a7）在 HEAD 复核成立：CentroidDriver 类定义位于 src/decompmoe/extraction.py:98，step 的 mask 为必填位置参数、缺 mask 抛错，territory-collapse 的退化闭式分支已被消解；该条「结论保留、证据废弃」的记录已闭合。 |
| topic1-A | AC-31 | FIXED_BY_COMMIT | UNVERIFIABLE | req-gov-1 的自指缺陷已消解：obligation 1 的规范理由已从（被证伪的）容差公式改为版本无关性，并逐字更正容差语义（pytest 9.1.1 上 `rel` 默认 None、`abs` 分支先于 max 返回，故容差恰为 abs）；req-gov-5 §4 的 C1/C2/C3 实例现在为真；数值比较纪律另有 req-gov-13/14/15/16 与 lint 机器封堵，治理「 |
| topic1-A | AC-32 | FIXED_BY_COMMIT | UNVERIFIABLE | territory_collapse 已不再是悬空 MUST：wayfinder req-2 把它标为「deferred、非 MVP 级 MUST 级代码标识符」，紧邻的 deferred-contract Requirement 明写「the codebase MUST NOT be required to expose a territory_collapse symbol」，并由 Scena |
| topic1-A | AC-33 | FIXED_BY_COMMIT | MOVED | 「UR 闭式 src 有实现而 tests 零调用」已不成立：tests/test_a3_contract_alignment.py 直接调用 metrics.UR 断言 W=100 窗口语义与 (1/N_e)·Σ I[f_i>0] 闭式，src/test 两侧的缺口已闭合。 |
| topic1-A | AC-34 | FIXED_BY_COMMIT | SAME_CONTENT | req-36 整段在 HEAD 已不存在（wayfinder spec 的 anchor 序列止于 req-34），其四条保证迁至 req-20（新增 req-20-mci / req-20-source 块锚）与 governance req-gov-6（Cross-Reference Anchor Contract），并新增 lint_no_line_pointers.py 门禁防止行号指针复 |
| topic1-A | AC-35 | FIXED_BY_COMMIT | UNVERIFIABLE | 与 AC-14 同源：wayfinder req-23 的球面范数 MUST 已收窄为 Phase 1–4，skeleton req-18 接任 Phase 0 归一化义务并明文两条 MUST 不再冲突，因此「只在 Phase 0 被真正调用时才引爆」的雷已拆。 |
| topic1-A | AC-36 | FIXED_BY_COMMIT | FILE_GONE | 被引 change 的 proposal.md 已不在 HEAD（目录为空），「声称 3 个 Modified Capability 却无 specs/ 目录」的悬空 delta 声明实体消失；wayfinder 层「主 spec 改动失去可追溯 delta 来源」的随之失效。 |
| topic1-A | AC-38 | FIXED_BY_COMMIT | SAME_CONTENT | 「守卫归属错位且为单线」已消解：test_partition_of_unity 现在把 local_softmax 与「仅在非 -inf 项上归一化的 softmax」闭式对账，常数 [0.5,0.5] 变异体在该用例内即红，不再依赖属于 Req 31 的 test_forward_formula_strictness。 |
| topic1-A | AC-38 | FIXED_BY_COMMIT | NO_COORDINATE | 改判行：来源裁决实测为 `STILL_REAL → CLOSED`（工具按 headline 首 token 误读为 STILL_REAL）。errata 的动作即给 test_partition_of_unity 增加闭式交叉校验，修复 commit `be4607f`，HEAD 复验该交叉校验在位，故判 FIXED_BY_COMMIT。 |
| topic1-A | AC-41 | FIXED_BY_COMMIT | MOVED | UR 窗口语义已实现并有 spec Scenario + 测试：metrics.UR 只取时间轴末 100 步，2-D 输入按 (T, N_e) 读、ndim≥3 显式拒绝，且按「窗口内并集」语义求值；R_H / S_load 的滑窗子项也已消解——HEAD req-20 指标表把 R_H 标为「Windowing deferred」、S_load 标为「Evaluated on a single |
| topic1-A | AC-42 | FIXED_BY_COMMIT | UNVERIFIABLE | 「docstring 只披露 MVP 点、未披露 x→1 误差跃变」已不成立：HEAD _betainc_regularized 给出全域误差表（θ=60°/82.6036°/89.999°/89.99999° 的绝对误差均在 1e-16 量级），并以 HISTORY 段逐字记录 pin 态的 8.29e-07 → 1.57e-01 跃变，同时声明调用方可依赖全域 1e-12 绝对界；跃变本身亦已 |
| topic1-A | AC-43 | FIXED_BY_COMMIT | MOVED | resurrect_expert 已改为克隆后扰动：返回 c_perturbed = spherical_l2_normalize(c_centroids[j_star] + ε)，克隆源是供体行 j_star，输出在单位球面上——「返回裸 ε、落在近似均匀随机方向、破坏球面归一不变量」的偏离已消解。 |
| topic1-A | AC-44 | FIXED_BY_COMMIT | UNVERIFIABLE | loss.py 已不再硬编码 100K 边界：pin 的 _PHASE_BOUNDS 常量被 schedule.phase_boundaries(total_steps) 取代，_lambda_at 与 total_loss 把 total_steps 一路透传，phase_id/phase_beta_max 与 λ(t) 在非 100K 运行时不再静默错位。 |
| topic1-A | AC-45 | FIXED_BY_COMMIT | SAME_CONTENT | 与 AC-32 同源：territory_collapse 已获显式 deferral 标注（req-2 明写它不是 MVP 级 MUST 级标识符，专门 Requirement 声明 codebase MUST NOT be required to expose it 并把它列为 spec-only），不再是「既无实现也无 deferral 标注」的悬空标识符。 |
| topic1-A | AC-46 | FIXED_BY_COMMIT | UNVERIFIABLE | spec 声称球面归一化输出 pow(2).sum(-1) == 1.0 exactly 已改为维度相关界：HEAD skeleton req-19 写 `／pow(2).sum(-1) − 1.0／ ≤ d_c·eps`，明写「the exact == 1.0 equality holds only in exact real arithmetic」「本 Scenario MUST NOT be |
| topic1-A | AC-47 | FIXED_BY_COMMIT | MOVED | 自指盲区已闭合：_betainc_regularized 现在有 mpmath dps=50 的独立 oracle（test_betainc_error_uniform_toward_one），对任何常数缩放按构造不可见的性质被 mpmath 真值直接杀掉；等面积 witness 也对 canonical_voronoi_angle 与 62.5444 字面量对账，且容差由估计器自身 5σ 派生， |
| topic1-A | AC-49 | FIXED_BY_COMMIT | UNVERIFIABLE | 门禁清单已含 change 级严格校验：HEAD 的 scripts/run_gates.py --change <name> 会执行 `openspec validate <name> --type change --strict`（与故意不带 --strict 的 --specs 那条路径明确区分，脚本 docstring 即以 AC-49 命名此缺口），无 delta 且无 skip_spe |
| topic1-A | AC-50 | FIXED_BY_COMMIT | UNVERIFIABLE | 「结论反转被驳回」的准确理由已被写进 spec：HEAD wayfinder req-20 的跨 Req 一致性注记明写 `288 / 66_048 ≈ 0.436%` 是相对 FLOPs_Routing 的比值、不是 allowance 的度量，而 0.3% allowance 以 active-core 分母计（`66_336 / 33_554_432 ≈ 0.1977% ≤ 0.3%` 仍成 |
| topic1-A | AC-51 | FIXED_BY_COMMIT | MOVED | 「残留缺陷在 spec 措辞层」已消解：HEAD wayfinder req-17 的 Layer 2 有显式「Deferral note」，写明 WB = 0.0476 与 > 2.0 阈值仅为 advisory、MVP 未实现、且不以可执行字面量出现在 src/ 与 tests/；main22 的中心断言 router_per_layer == 32_896 仍是裸 ==。两条 finding |
| topic1-A | AC-52 | FIXED_BY_COMMIT | SAME_CONTENT | req-17 的 MAC 闭式已改正：HEAD wayfinder req-17 正文写 `33_168 MACs = 66_336 FLOPs`（~1.22%），并逐字记录旧值 33_040 MACs = 66_080 FLOPs / ~0.83% 漏算第 (3) 步 cross-head mean；skeleton req-7 的 Scenario 同步为四项闭式 32_896+128+128 |
| topic1-A | AC-53 | FIXED_BY_COMMIT | UNVERIFIABLE | req-11 的 W^O 排除句已消解：HEAD assumption 4 明写「W^O is NOT excluded: it is included in P_attn/layer = 4 · d_model² (Q/K/V/O)」，并给出反证（若排除则 448_135_680，与闭式 452_329_984 相差 4_194_304 参数 / 0.9273%）；同款句子在 skeleton  |
| topic1-A | AC-54 | FIXED_BY_COMMIT | UNVERIFIABLE | 「三处『Req 10』反链指向已被改写的 Requirement」已消解：HEAD 三份 spec 中 `Req 10` 字面量零命中，pin 态 wayfinder 的两处（Mixtral 记账保证、前向公式）已改指 Req 21 No Shared Expert，skeleton 的第三处同步更正，不再存在「形式引用指向已改写 Requirement」的失效模式。 |
| topic1-A | AC-55 | FIXED_BY_COMMIT | UNVERIFIABLE | spec 逐字误引 ticket A8-2 的「spec req-20 L413」与 ticket 侧的「spec req-20 L453」这组行号引用在 HEAD 双双清零：wayfinder spec 与 A8-2 ticket 中 `req-20 L` 均 0 命中，MCI 行改用 `<a id="req-20-mci"></a>` anchor。 |
| topic1-A | AC-56 | FIXED_BY_COMMIT | MOVED | WB = 0.0476 与 > 2.0 阈值在 HEAD 仍未实现（advisory_signals 仍是纯透传 dict），但条目自陈的残余缺口——spec 正文无任何 deferral 标注、读者无法区分「有意不做」与「漏做」——已闭合：req-15 正文写入 Deferral note (Layer 2) 并由 tests 登记该移交项。 |
| topic1-A | AC-57 | FIXED_BY_COMMIT | FILE_GONE | 「change claims completion it never performed」在 HEAD 不成立：change 目录 fix-review-findings-voronoi-precision-and-lineage 已被删除，且它声称的编辑确实落库——wayfinder/tickets/A4-1.md:59 现为 `superseded by spec req-7 ... (#re |
| topic1-A | AC-58 | FIXED_BY_COMMIT | UNVERIFIABLE | B14 的 spec 半边已落地：skeleton 逐字引用的「wayfinder req-7 L122 / L115」在 HEAD 清零，改为 `wayfinder Req 7 ... (#req-7)` anchor 与 `per wayfinder #req-7 Sigmoid 闭式`，src 半边与 spec 半边现已一致。 |
| topic1-A | AC-59 | FIXED_BY_COMMIT | MOVED | skeleton req-12 的 Source 行原先逐字引「wayfinder L249」，HEAD 已改为 `wayfinder Req 13 Numerical Safeguards (#req-13)`；skeleton 全文件的 wayfinder 行号指针在 HEAD 零命中。 |
| topic1-A | AC-60 | FIXED_BY_COMMIT | UNVERIFIABLE | 「spherical_l2_normalize 默认 eps 无守卫」在 HEAD 不成立：新增 tests/test_sphere.py::test_spherical_l2_normalize_default_eps_is_1e_6，用 inspect.signature 把默认值钉在 1e-6（abs=1e-12），与 extract_C 的同类断言齐平；实现侧默认亦为 1e-6。 |
| topic1-A | AC-62 | FIXED_BY_COMMIT | UNVERIFIABLE | 条目点名的 5 个数值（1.16e-14 / 4.15e-7 / 6.63 ppm / 0.72 ppm / 0.0086 ppm）在 HEAD 已被重写为另一组实测值（9.71445146547012e-17 / 1.4635872379108090131680874e-17 等），且现有数值已由 lint_no_frame_value_collision.py 与 test_spec_cita |
| topic1-A | AC-63 | FIXED_BY_COMMIT | UNVERIFIABLE | 悬空守护交接已闭合：HEAD skeleton 具名 Scenario「Voronoi closed form is not the arctan shortcut」逐字点名 tests/test_sphere.py::test_canonical_voronoi_angle_not_arctan_shortcut 为执行者，并给出反例值 0.665773750028 rad / 38.14602 |
| topic1-A | AC-64 | FIXED_BY_COMMIT | MOVED | voronoi_angle docstring 的峰值位置与幅度已改正：HEAD 为 `+31.5863380965°` 与 `θ* = 2·arcsin(1/3) = 38.9424412690°`，与复算值 31.586338 / 38.942441 一致；pin 态的 `+31.5868° / 38.9420°` 在 HEAD 零命中。 |
| topic1-A | AC-65 | FIXED_BY_COMMIT | UNVERIFIABLE | config.py 的参数闭式不再标「spec req-11 L245」，HEAD 改为 `wayfinder Req 11 4070 MVP Hyperparameter Set (#req-11)` anchor，指针不可解析的缺陷消除。 |
| topic1-A | AC-66 | FIXED_BY_COMMIT | UNVERIFIABLE | schedule.py 不再把 β^eff 三条公式的 spec 行号标为「wayfinder L491-507 / line 495/496/497」，HEAD 改为「wayfinder Req 24 Beta …」的 Requirement 名引用，不再指向承载无关条款的位置。 |
| topic1-A | AC-67 | FIXED_BY_COMMIT | UNVERIFIABLE | test_safeguards.py 的 10 处「per wayfinder L249」已改为「per wayfinder Req 13 wording」；HEAD 的 tests/ 与 src/ 中 `wayfinder L<数字>` 逐字零命中。 |
| topic1-A | AC-68 | FIXED_BY_COMMIT | UNVERIFIABLE | metrics.py 与 test_metrics.py 不再把 CG 指标的 spec 行号标为「Req 20 L394」，HEAD 改为 `wayfinder Req 20 Eight Geometric Quantification Metrics (#req-20)`，MCI 行另用 `#req-20-mci`。 |
| topic1-A | AC-69 | FIXED_BY_COMMIT | UNVERIFIABLE | test_extraction.py 不再把 eps 默认值规范行号标为「spec req-7 L100」，HEAD 改为 `decompmoe-skeleton Req 7 C Extraction Four-Step Pipeline (#req-7)`。 |
| topic1-A | AC-70 | FIXED_BY_COMMIT | SAME_CONTENT | req-12 对 safeguards.py 的两处漂移行号（:211 / :222）在 HEAD 清零，改为 `safeguards.py::beta_saturation_warning` / `::loss_spike_defense` 的符号引用；仅剩的 `src/decompmoe/safeguards.py:71-80` 明确绑定到 commit d3689a1，属 commit 锚定 |
| topic1-A | AC-71 | FIXED_BY_COMMIT | MOVED | req-20 不再逐字引用 `src/decompmoe/beta.py:50` 与 `MAX_GRAD_PER_GAMMA_PHASE4: Final[float] = 0.5 * 31.0`；HEAD 改为 `beta.py::MAX_GRAD_PER_GAMMA_PHASE4` 与源码真值 `ANTIPODAL_INNER_EXTREME * _MAX_GRAD_BETA_PHASE4_IN |
| topic1-A | AC-72 | FIXED_BY_COMMIT | MOVED | docstring 现指向真实存在的测试名 `test_voronoi_angle_equal_area_witness_equal_area_configurations`；pin 态的 `..._witness_crosspolytope` 在 HEAD 的 src/ 与 tests/ 中零命中。 |
| topic1-A | AC-73 | FIXED_BY_COMMIT | UNVERIFIABLE | 不可达且会抛错的 else 分支已删除：HEAD 为 `return float(pre_norm)`，并在注释里逐字写明 `clip_grad_norm_` 恒返回 0 维张量、旧守卫恒真且其 else 会因 float(多元素张量) 抛错；pin 态那行表达式零命中。 |
| topic1-A | AC-74 | FIXED_BY_COMMIT | UNVERIFIABLE | 求积循环内两处数学上不可达的守卫已随 _betainc_regularized 重写消失（改为自适应 8/16 点 Gauss–Legendre + t = sin²φ 代换）；HEAD 中 `if t <= 0.0:` 与 `math.log(t) if t > 0 else -math.inf` 逐字零命中。 |
| topic1-A | AC-75 | FIXED_BY_COMMIT | UNVERIFIABLE | extract_C 的前三个投影参数已改名为 proj_W_K / proj_W_V / proj_b，与 decompmoe-skeleton req-7 声明的签名一致；docstring 逐字写明改名理由（按 spec 写法以关键字调用曾会 TypeError）。 |
| topic1-A | AC-76 | FIXED_BY_COMMIT | UNVERIFIABLE | resurrect_expert docstring 已与实现对齐：ε 写作 `resurrection_perturb_distribution(f_per_expert, j_star, …)`，并逐字说明 primitive 首参就是 wrapper 自己的 `f_per_expert = β_per_expert.detach()`；pin 态的 `resurrection_perturb |
| topic1-A | AC-78 | FIXED_BY_COMMIT | UNVERIFIABLE | decompmoe.__all__ 已扩为 13 个子模块 __all__ 的去重并集 + 3 个 dunder，共 79 个名字，与 spec req-1「列出全部公开符号」对齐；pin 态「populated lazily by submodules」的失实注释也已改为说明并集来源。 |
| topic1-A | AC-79 | FIXED_BY_COMMIT | UNVERIFIABLE | probe 不再强制建在 CPU：HEAD 用 `torch.Generator(device=centroids.device)` 并给 `torch.randn(..., device=centroids.device)`；同时 d_c < 2 与非单位范数的 ValueError 已写进 skeleton req-6 正文，不再是 spec 外的未授权编辑。 |
| topic1-A | AC-80 | FIXED_BY_COMMIT | SAME_CONTENT | 仓库已有可执行的 anchor 覆盖门禁：scripts/run_gates.py 的 check_anchor_coverage() 按 capability 比对 Requirement 标题数与 anchor 数，缺 anchor 或重复 anchor 即 FAIL 并计入退出码；另有 anchor_ledger 做差分记账。 |
| topic1-A | AC-81 | FIXED_BY_COMMIT | UNVERIFIABLE | Source 行的行首锚定绕过已封：SOURCE_LINE_RE 由 `^\*\*Source:\*\*` 改为 `^[\s>]*(?:\d+\.\s*)?\*\*Source:\*\*`，缩进与 blockquote 前缀不再跳过整行；body 也改按匹配结束偏移切片。脚本注释逐字点名本条为修复动因。 |
| topic1-A | AC-82 | FIXED_BY_COMMIT | UNVERIFIABLE | req-11 的 tying 反事实 prose 已改正：HEAD 写「452_329_984 + 32_768_000 = 485_097_984 (≈ 485.1 M)」，与同段闭式一致；pin 态的「452 M to ≈ 484 M」零命中，并由 tests/test_config.py::test_param_estimate_weight_tying_counterfactual 钉住。 |
| topic1-A | AC-85 | FIXED_BY_COMMIT | MOVED | req-19 的 1:1 断言已收窄到可重参数化条目：HEAD Scenario 写「every MoE entry **admitting the parity reparameterization `d_ffn^Dense ≡ k · d_ffn^Expert`** … entries that do not admit it (the deferred external QLoRA / GM |
| topic1-A | AC-86 | FIXED_BY_COMMIT | UNVERIFIABLE | 两个 residency 数值已改为闭式并有守卫：spec 写 `65_792 B = 64.25 KiB`（BF16）与 per-head K/V workspace `H_kv·d_k·4 B = 4_096 B = 4.00 KiB`，并指明字面列举的 {z, ẑ, z̄, C} 合计仅 1_600 B；tests/test_config.py 逐字钉住 65_792 与 4_096 并带  |
| topic1-A | AC-87 | FIXED_BY_COMMIT | UNVERIFIABLE | req-19 已补显式 deferral：HEAD 正文新增「**Representation and deferral**」段，逐条点名只有 (Primary, E) 与 (Primary, M′) 可被 flops_per_token 的 MOE/DENSE 表达，其余四条在 src/tests 中零表示，读者不再需要区分「有意不做」与「漏做」。 |
| topic1-A | AC-89 | FIXED_BY_COMMIT | MOVED | req-34 的 live example 指针已改为 anchor 定位：HEAD 写「the canonical live example is `openspec/specs/wayfinder/spec.md` `req-13` 的 `**Source:**` 字段」，不再指向参数计数假设所在行。 |
| topic1-A | AC-90 | FIXED_BY_COMMIT | UNVERIFIABLE | req-2 的指针已改为 anchor：HEAD 写「GQA degenerates to MHA at MVP scale per `Req 11` "4070 MVP Hyperparameter Set" (`#req-11`)」，不再落进 req-10 Territory Seeding 块。 |
| topic1-A | AC-92 | FIXED_BY_COMMIT | UNVERIFIABLE | 重复 anchor 已消解：pin 态 wayfinder 的 `<a id="req-17">`、`<a id="req-20">` 各重复 2 次、skeleton 的 `<a id="req-22">` 重复 3 次；HEAD 三个 spec 的 `<a id=...>` 逐个去重后无任何 id 计数 >1，内联重复声明已改为 anchor 名引用。 |
| topic1-A | AC-93 | FIXED_BY_COMMIT | UNVERIFIABLE | map.md 两条 A5-3 narrative 已补 (historical,) 标注：HEAD L54 写「θ_Voronoi 25.75° *(historical, … superseded by spec req-11 … bisection 58.47° at N_e=64, d_c=16)*」，L55 写「θ_Voronoi≈52° *(historical, … bisection |
| topic1-A | AC-94 | FIXED_BY_COMMIT | UNVERIFIABLE | map.md 的生命周期措辞已与 ticket A3-2 对齐：HEAD L49 写「c_i 5 阶段生命周期」并把「δ_g 死专家保护」换为「Empty-Cell Invariant 保护：n_i = 0 时 m_i ≡ c_i^(t−1)」；wayfinder/map.md 中 δ_g 零命中。 |
| topic1-A | AC-96 | FIXED_BY_COMMIT | UNVERIFIABLE | A3-2 的公式形状漂移已按 §8 三步协议第 (a) 步标注：HEAD L45 的 m_i 行与 L50 的死专家保护条目均带 (historical, …; superseded by spec req-22 Empty-Cell Fallback Invariant (#req-22) — 零门控，改为 n_i = 0 时 m_i ≡ c_i^(t−1))，明确记录了「δ_g 门控被替换」这 |
| topic1-A | AC-97 | FIXED_BY_COMMIT | SAME_CONTENT | A6a-2 的供体克隆语义在 HEAD 已落到 openspec 与代码：wayfinder req-32 逐字写「the returned `c_perturbed` is `L2Normalize(c_centroids[j_star] + ε)`」，src/decompmoe/safeguards.py::resurrect_expert 同形实现，且 pin 态的「被 req-28/32  |
| topic1-A | AC-98 | FIXED_BY_COMMIT | SAME_CONTENT | A6a-2 的专家权重克隆步已按 §8 三步协议第 (a) 步标注：HEAD 新增「**历史步（已不在 canonical 契约内）**：上方代码块第 4 步 `W_i ← W_{j*} + N(0, 10^-4 I)`（继承主权重 + 微扰） *(historical, … superseded by spec req-32 Resurrection Perturbation …)*」，明确记录 |
| topic1-A | AC-99 | FIXED_BY_COMMIT | UNVERIFIABLE | A5-3 的 β_0 ≈ 1.0 标注已补齐：HEAD L42 与 L81 均带 (historical, β_0 ≈ 1.0; superseded by spec req-7 … closed-form β_0 = 1.035060)，与 A4-1 L59 同形；pin 态的第三处（L108 的 β 退火 Schedule 段）整段已删除，现存两处标注一致。 |
| topic1-B | DF-01 | UNVERIFIABLE | ABSENT_UNREACHABLE | 被引坐标 `audit/mut1/metrics.py`（变异副本目录 audit/mut1）在本仓不可达：`find . -maxdepth 6 -name 'mut[0-9]' -print` 0 命中，`.audit/wayfinder-opsx-code-review/` 下只有 context/、lists/、_work/、README.md、REVIEW-LEDGER.md，无任何 m |
| topic1-B | DF-02 | UNVERIFIABLE | ABSENT_UNREACHABLE | 被引坐标 `C:/Users/LamKo/.claude/projects/D--myProject-DecompMoE/a553f54e-8635-46b2-a435-55d871698d88/audit/mut1` 指向审计方本机（Windows 路径），在本仓不可达：`.audit/` 下无 mut1 目录。条目所称「完整副本含 .git / .codegraph / .pytest_cac |
| topic1-B | DF-03 | UNVERIFIABLE | ABSENT_UNREACHABLE | 被引坐标 `.../audit/mut4` 指向审计方本机，本仓不可达：`find . -maxdepth 6 -name 'mut[0-9]' -print` 0 命中。条目称 mut4 内 `mut4/src/decompmoe/sphere.py` 带变异且伴生目录 `_mut4_scripts` 有 3 个文件——两者均只存在于审计方机器。仓内归档记录还指出清点口径本身有误：`_mut4_ |
| topic1-B | DF-04 | UNVERIFIABLE | ABSENT_UNREACHABLE | 被引坐标 `.../audit/mut7` 指向审计方本机，本仓不可达：`find . -maxdepth 6 -name 'mut[0-9]' -print` 0 命中。条目称 mut7 内 `mut7/src/decompmoe/gating.py` 带变异、伴生探针 `_ur_probe_plugin.py` 在——两者均不可及。归档记录同样指出：清单所引 `audit/mut7/gatin |
| topic1-B | DF-05 | UNVERIFIABLE | ABSENT_UNREACHABLE | 被引坐标 `_final_report_full.md:1652`（审计报告 §11 第 9 条正文）在本仓不可达：`find . -maxdepth 6 -name '_final_report_full.md' -print` 0 命中；`.audit/` 是被 .gitignore 排除的审计树，报告本体不在其中。本条的残余实体是审计报告自己的文字（gitignored、本轮不改），按本批口 |
| topic1-B | DF-06 | UNVERIFIABLE | ABSENT_UNREACHABLE | 被引坐标 `.../audit/_mut4_scripts` 与 `audit/_ur_probe_plugin.py` 均指向审计方本机，本仓不可达：`find . -maxdepth 6 -name '_mut4_scripts' -print` 与 `find . -maxdepth 6 -name '_ur_probe_plugin.py' -print` 各 0 行。条目称前者 3 个文 |
| topic1-B | DF-08 | FIXED_BY_COMMIT | SAME_CONTENT | 缺陷已在源头根除。pin 态 req-17 正文写的是 live 值 `33_040 MACs = 66_080 FLOPs` / `~0.83%`（`git show 6593a06:openspec/specs/wayfinder/spec.md` 中该行在 383 行，条目锚点 382 落在一行空白上，pin 与 HEAD 的 382 行都是空行）。HEAD 的 `grep -n '0\.8 |
| topic1-B | DF-09 | FIXED_BY_COMMIT | SAME_CONTENT | 实体在 HEAD 不存在，且残留的结构风险已由 commit 关闭。`_staged/` 不存在：`ls -d _staged` → No such file or directory，且从未入库。未跟踪文件中唯一的 spec.md 是 `openspec/changes/2026-10-25-add-ticket-drift-guard/specs/governance/spec.md`（58  |
| topic2-A | FIX-001 | FIXED_BY_COMMIT | SAME_CONTENT | 缺陷实体在 HEAD 已被消解：tests/ 的 47 处 torch.allclose 调用点全部显式给出 rtol，省略 rtol 者 0 处、连 atol 都不给者 0 处，而 pin(dde0e1d) 时为 48 处调用点全部省略 rtol（其中 3 处无任何容差），修复由 commit df4a1d2 落地并配 scripts/lint_no_implicit_relative_tole |
| topic2-A | FIX-006 | FIXED_BY_COMMIT | MOVED | 全死 SP 的哨兵已由 0.0 换成 NaN：HEAD 的 src/decompmoe/metrics.py:159-162 在「if not per_expert_means:」分支返回 torch.full((), float("nan")), 不再与合法的活测量 0.0 在输出层相撞（wayfinder/spec.md:580/:588 亦明文要求如此）。修复 commit 642d8e9  |
| topic2-A | FIX-007 | FIXED_BY_COMMIT | UNVERIFIABLE | 三个子缺陷在 HEAD 同一 Requirement 内逐项落实：req-30（anchor :816）正文改为「c ⟂ C is one WITNESS, not a necessary condition」、「∂logit/∂C = β·c/‖C‖ is WRONG off the sphere（‖C‖=2 处返回一半的反例）」、「a supremum over the closed rang |
| topic2-A | FIX-034 | NEVER_EXISTED | MOVED | 沿用前轮判定 NEVER_EXISTED，独立复算未发现可证伪的事实错误：本条 location 自引的 openspec/specs/decompmoe-skeleton/spec.md:115（req-6）在 pin 与 HEAD 逐字写着 A_i 的 seeded Monte-Carlo 估计、样本数 1_000_000 与种子 20260929，与 problem 段所称「未在任何一份 s |
| topic2-B | FIX-002 | FIXED_BY_COMMIT | SAME_CONTENT | 「distance.logit 的符号取向在 src/ 中是自由变量」已被消解：HEAD 的 tests/test_beta.py:461 以 torch.equal(grad_c, B * C) 在梯度侧钉死 ∂logit/∂c = β·C，:218 以 distance.logit(e1, -e1, β) == approx(-2β) 在数值侧钉死符号；翻转 beta*(inner-1.0)  |
| topic2-B | FIX-004 | FIXED_BY_COMMIT | UNVERIFIABLE | 「EMA 近零回退零覆盖」在 HEAD 已被消解：tests/test_extraction.py:622 改用 float64 夹具后，分支在每个种子下都确被进入（插桩实测触发 1 次），且阈值本身可被证伪（1e-9 → 1e-3 突变被杀）。原文「近乎不可达」一支亦已被来源自身复验推翻（精确抵消只发生在 s = 1.0，直接扫描该点即有约 12.2% 命中率）。 |
| topic2-B | FIX-008 | FIXED_BY_COMMIT | UNVERIFIABLE | POSIX 致命路径拼接已被删除：HEAD 的 lint_pointer_detector.py 以 (REPO / rel) 原样拼接，并在本机 Linux 上跑完全部 84 项检查、exit 0，不再在第 5 节崩溃。原先「POSIX 上无法取得运行时后果」的保留已在本机解除。 |
| topic2-B | FIX-009 | FIXED_BY_COMMIT | SAME_CONTENT | scan() 不再静默返回空：HEAD 的 pointer_scan.scan() 实读文件并返回 5 个站点（3 个文件），不再是「送入 108 个受追踪文件、跳过全部、返回 []」。 |
| topic2-B | FIX-012 | FIXED_BY_COMMIT | MOVED | 三处设计差异全部消解：正则改为 arity 无关（任意个名字取自同一「不可达」集合）、作用域改为 rglob 递归且含 tests/、豁免表删除改用 inline noqa；全仓唯一真实实例（schedule.py 的 try/except）也已被删除。实跑 exit 0 现在是「真无反模式」的绿，而非「无匹配」的绿。 |
| topic2-B | FIX-014 | FIXED_BY_COMMIT | MOVED | 「结果的成立条件未被记录」已消解：CLAUDE.md §3 明文把 run_gates.py 排除在「可裸 python 执行」之外，并说明它以 sys.executable 转发 pytest、裸 python 会让门禁在与代码无关处报红，必须走 uv run；按该入口实跑为绿。代码仍以 sys.executable 转发（解释器同一性是有意设计），原文所指的文档缺口已闭。 |
| topic2-B | FIX-016 | FIXED_BY_COMMIT | UNVERIFIABLE | 全仓唯一残留的过期数字已改：HEAD 的 metrics.py 注释写「req-1 pins the public surface at the 76-name union, so exposing the window as a public symbol would push it to 77」，与 __init__.py 的 76/77/79 一致；「75-name union」在 HEAD |
