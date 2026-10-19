# Design

## Context

动机见 `proposal.md - Why`。此处只记录塑造方案的技术约束与决策依据。

**基线**：`a7bd0ca`（2026-10-19），工作树有 2 个并发 session 留下的 `archive/.../evidence/` 修改（非本 change 文件）。全部实测在该基线上完成；HEAD 后续移动到 `8a62bc5` 时 `openspec/specs/`、`src/`、`tests/`、`scripts/` 的 `git diff` 为空，故基线仍然成立。

**已完成的实测**（`mpmath dps=120` + `torch` 逐种子注入，命令与原始输出见 tasks T2–T3）：

| 量 | N_e=16 | N_e=64 |
|---|---|---|
| 真根（dps=120） | `1.173547425919717470035061837345` | `1.020506824783713211959619991906` |
| 十进制字面量 − 真根 | `+2.99649e-17` rad | `−1.19596e-17` rad |
| `float64(字面量)` − 真根 | `−7.92941e-17` rad | `+2.80639e-17` rad |
| `G'(θ₀)` | `0.4884332582187279` | `0.16238262698937345` |
| true frame 残差 | `1.4635872379108090131680874e-17` | `1.9420345120803994000206689e-18` |
| impl frame 残差 | `9.71445146547012e-17` | `3.469446951953614e-17` |
| `G'·\|float64(θ)−θ\|` | `3.87299e-17` | `4.55709e-18` |
| 积分误差余项 | `5.84146e-17` | `3.01374e-17` |
| bisection 停机允许 `\|Δθ\|` | `2.04736e-13` rad | `6.15829e-13` rad |

两个 spec 常数经 `Decimal` 正确舍入校验，均为其精确值的**正确舍入 26 位有效数字形式**——数值本身无误。

**Monte-Carlo 实测**（crosspolytope(32)，`VORONOI_AREA_SAMPLES = 1_000_000`，种子 `0/1/7/42/123/999/20260929/31337`）：spread `3.6779e-05`、SD `1.5331e-05`。该种子集在 `governance` req-gov-1 的 Monte-Carlo 场景中**已明文声明**，故这两个数可证伪。

## Goals / Non-Goals

**Goals:**

- 让每个被标注为「某 reference frame」的数值都携带**该 frame 自己的实测值**与**求值点**，并使归因指向真实成因。
- 新增一条机械 lint，使「同一数值被两个 frame 标签共享」在 post-change 树上报绿、在 pre-change 树上报红。
- 使 Monte-Carlo 的 `σ`、容差与种子集合成为**单一真相源**，消除 `tests` 与 `specs` 之间的重复副本。

**Non-Goals:**

- 不改 `src/decompmoe/sphere.py` 的**任何行为**（数值路径、`_betainc_regularized`、`_cap_radius` 全部不动）。
- 不统一重编 `req-gov-5` / `req-gov-6` 既有的 C1–C5 编号冲突（既存问题，只在 D5 中规避而非修复）。
- 不清理 `openspec/changes/` 下两个空壳 change 目录。
- 不回改任何 `openspec/changes/archive/**` 文件。

## Decisions

### D1 — 撤回「两 frame 恰好重合」，改为各自实测 + 不可达性论证

**选择**：义务 4 中两个 frame 各自携带自己的值（impl `9.71445146547012e-17` / `3.469446951953614e-17`；true `1.4635872379108090131680874e-17` / `1.9420345120803994000206689e-18`），并把 `float64(θ) ≠ θ_exact` 写成重合不可达的**结构性**原因，附 `G'·|float64(θ)−θ|` + 积分余项的分解。`< 1e-9` 一致性界**原样保留**。

**理由**：两个 frame 在定义上就是不同的三元组（路径, 精度, 求值点）。true frame 消费精确十进制，impl frame 消费 `float64(θ)`，而 `float64(1.1735474259197175) = 1.1735474259197174` 低于真根 `7.92941e-17`。因此「恰好重合」对任何 16 位有效数字十进制 θ 都是**不可兑现的断言**，不是笔误。

**备选与否决理由**：
- *只保留 `< 1e-9` 界、不给各自值* → 无法区分「按设计不同」与「某一方算错」，正是本次缺陷得以存活的形态。
- *改 true frame 去迁就 impl frame（在 `float64(θ)` 上求值）* → 使两个 frame 退化为同一个量，消灭了 frame 消歧本身的目的。
- *保留重合断言并说明「当 integrator 符合其声明意图时成立」* → 该条件**不可满足**，写进 spec 等于把一个死条件留作门禁依据。

### D2 — 归因改为十进制字面量，并作 N_e=16/64 双点验证

**选择**：四处同句替换为「由 16 位有效数字十进制字面量相对真根的偏离，经 `G'(θ₀)` 映出」，并同时给出 bisection 停机判据**不可能**是来源的四数量级论证。

**理由**：`G'·(字面量 − 真根)` 在两个独立 N_e 上都复现了 spec 引用的常数（N_e=16: `1.46359e-17` vs `1.4635872379108090131680874e-17`；N_e=64: `1.94203e-18` vs `1.9420345120803994000206689e-18`）。单点吻合可以是巧合，双点不同 `G'` 的吻合是机制。

**备选与否决理由**：
- *笼统写「由 float64 精度决定」* → 方向对但过粗：真正的 float64 误差是 `7.92941e-17`（θ 的表示），经 `G'` 映出 `3.87e-17`，与 true frame 的 `1.46e-17` **不是同一个量**。笼统写法会掩盖 D1 揭示的 frame 差异。
- *保留原句并加「（sic）」* → spec 不承载存疑标记。

### D3 — 6dp 舍入统一为截断

**选择**：`decompmoe-skeleton` req-6 的 `1.173548 rad` 改为 `1.173547 rad`，并在义务 3 中把「截断」规则显式扩展到 **Requirement 正文的 6dp 渲染**，不止于 test literal。

**理由**：`1.173548` 与义务 3 的 test literal `1.173547` 相差恰 `1.0000e-06`，等于 `abs=1e-6` 边界。两者都能被 canonical 满足，故非硬矛盾；但同一 capability 携带两套 6dp 舍入约定，会使「字面量与 canonical 的偏差」在正文与断言处得到不同的数。

**备选与否决理由**：
- *保留 `1.173548` 并增补「正文允许四舍五入、test literal 必须截断」的双轨说明* → 引入一层需要长期维护的约定，且两轨的差恰等于容差边界本身，是最坏情形的容差设计。

### D4 — Monte-Carlo：以实测值覆盖 spec，并令常量成为唯一真相源

**选择**：(a) 义务 7 与其场景的跨种子 spread/SD 改为实测 `3.6779e-05` / `1.5331e-05`，并把 `23.8×` 重算为 `27.2×`；(b) `tests/test_sphere.py:552` 的陈旧 gaps 改为 `6.4561e-5` / `2.4817e-5` / `2.2667e-5`；(c) `tests/test_sphere.py:550` 的散文副本改为引用 `_VORONOI_MC_5SIGMA_DEG`，四处容差由该常量按文档倍数导出。

**理由**：这不是「出处不完整」，而是**同组种子在两处给出两个答案**。`sphere.py:267` 与实测一致，`governance` 两个数都错。选错方向会把正确值改成错值。

**备选与否决理由**：
- *保留 `governance` 的 `1.353e-5` 并标注「量级一致」* → 该种子集已声明，数字可证伪；「量级一致」不是不证伪的理由。
- *让 `governance` 覆盖 `sphere.py`（改对的那一方）* → 会把唯一正确的实测值改成错值。

`_great_circle_centroids` 是确定性的（无 RNG），故 `torch.manual_seed(0)` 对该夹具无影响——这一点排除了「陈旧值可归因于夹具漂移」的辩解，是 (b) 得以成立的前提。

### D5 — 新缺陷类编号取 C6，而非 C4/C5

**选择**：`req-gov-5` 新增 `C6 — a single measured value presented under two reference frames`，lint 违规码同为 `C6`。

**理由**：`req-gov-5` 已占 C1–C3，`req-gov-6` 已占 C3–C5，且 **C3 在两处含义不同**（`req-gov-5` 的 API default vs `req-gov-6` 的 quoted anchor literal）。再登记 C4 或 C5 会造成第三次重复登记。跳过两个已占用编号是唯一不加剧既有混乱的选择。

**备选与否决理由**：
- *沿用 C4* → 与 `req-gov-6` 的 C4（line reference）撞义。
- *统一重编 req-gov-5 / req-gov-6 全部编号* → 影响远超本 change 范围，且会使既有 spec delta 与 lint 的违规码全部失配。

### D6 — lint 只覆盖 live specs，且必须具判别力

**选择**：`scripts/lint_no_frame_value_collision.py` 作用域限 `openspec/specs/*/spec.md`，排除 `openspec/changes/archive/**`；标签集由语料普查导出而非手写常量；对 pre-change 快照必须报红、对 post-change 树必须报绿。

**理由**：`req-gov-5` 已有 "Archive copies are not retro-edited" 场景，lint 若扫 archive 会与该场景直接冲突。「一个永远绿的检查不是检查」（`run_gates.py` docstring AC-20）——判别力是 lint 存在的理由，不是可选项。

**备选与否决理由**：
- *通用「量级—机制」lint（检查某机制能否产生某量级）* → 需维护机制—量级知识表，误报面与维护成本都高得多；本 change 的判别只需「同值跨标签」这一个可机械判定的谓词。

## Risks / Trade-offs

- **[两个空壳 change 目录继续存在]** → `openspec/changes/fix-review-findings-voronoi-precision-and-lineage/` 与 `2026-09-26-followup-spec-wording-bugs-after-precision-disclosure/` 均为空目录。它们不阻塞本 change（零制品、零重叠），但会让 `openspec list` 的 in-flight 视图失真。本 change **不清理**（遵循保留空目录外壳的既有约定），仅在此登记。
- **[并发 session 使门禁不可判读]** → 工作树在基线处已有 2 个非本 change 的修改。若 `run_gates.py` 运行期间工作树被写入，按 `req-gov-8` 报 `GATE RESULT INVALID` exit 2，该结果**不可读作通过或失败**。缓解：apply 阶段先确认这两个文件已落定，再单跑一次门禁。
- **[C3 双义是既存问题，本 change 不修]** → 修它需同时改 `req-gov-5`、`req-gov-6` 与 `lint_req_gov_6_citation.py` 的违规码，属独立 change。本 change 仅确保不新增第四处双义。
- **[lint 的标签抽取是模式匹配，存在漏报]** → 只对「粗体项目符号 + `… reference` 形态」的标签生效，非该形态的 frame 标注不会被检出。接受此局限：本 change 的目标是封堵**已发生的**形态，而非成为通用的 frame 标注审计器。
- **[`13.7×` 的容差倍数现在有了实测依据，但 `5σ` 本身仍是结构推导]** → 义务 7(b) 要求 `σ` 由估计器结构导出，`7.31e-5` 满足该要求；实测 SD `1.5331e-05` 是**佐证**而非定义。两者关系（结构推导的 SE `1.461e-5°` 与种子 `0/1/7/42/123/999/20260929/31337` 实测的 SD `1.5331e-05°` 相差 `4.9%`，两数均由 `evidence/measure_mc_seeds.py` 在基线 `a7bd0ca` 上复算）不改变容差来源。

## Migration Plan

无迁移（非代码行为变更）。回滚策略：`git revert` 本 change 的单个 commit 即可恢复 spec 与 docstring 原状；lint 文件删除后 `run_gates.py` 的 glob 自动发现机制会自行将其移出门禁，无需改 `run_gates.py` 或 `CLAUDE.md`。

## Open Questions

无。唯一曾悬置的问题——`tests/test_sphere.py:552` 的 `Measured gaps` 是否陈旧——已由 T3 实测判定为陈旧并给出正确值，故不再是 open question。
