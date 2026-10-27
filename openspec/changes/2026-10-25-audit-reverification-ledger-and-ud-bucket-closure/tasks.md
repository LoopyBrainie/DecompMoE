# Tasks

测量点：`HEAD `eda3d4e``（`git rev-parse HEAD`），分支 `dev`，工作树起始状态 `git status --porcelain` 0 行。语料清单与判据命令见 `design.md` — Context。

## 1. 基线锚定与输入快照

- [x] 1.1 把四份清单（topic-1 与 topic-2 各自的 `lists/opsx-changes.md` 与 `lists/direct-fixes.md`）与两份 `classified.json` 复制到 `evidence/inputs/`，并在 `evidence/inputs/SHA256SUMS.txt` 记录每个副本的 sha256；验证：`sha256sum -c evidence/inputs/SHA256SUMS.txt` 全部 OK，且副本与 `.audit/` 下的源逐字节相同
  - **入库后复验（实测）**：仓库根 `.gitattributes` 带 `*.md text eol=lf`，会把 `topic2-opsx-changes.md`（源文件行尾为 CRLF）在入库时规范化为 LF——**入库字节 ≠ 源字节**，`SHA256SUMS.txt` 的证明会在 checkout 后失效。故在 `evidence/inputs/.gitattributes` 写 `* -text`（只作用于该目录，不影响仓库其它路径），并逐个复验**索引 blob** 的 sha256 与记录值一致（6/6 OK）。复验命令：`git cat-file blob :<path> | sha256sum`。
- [x] 1.2 复制 `archive/2026-10-03-fix-a6-audit-ledger-accuracy-and-rebaseline/evidence/build_pin_drift.py` 到 `evidence/tools/build_pin_drift.py`，把默认 pin 改为 `6593a06`、head 改为 `eda3d4e`；验证：`python evidence/tools/build_pin_drift.py --pin 6593a06 --head eda3d4e --out evidence/pin_drift_eda3d4e.json` 退出码 0，且 `--self-check`（pin `6593a06` / head `188b9fb`）仍逐键相等
- [x] 1.3 落盘测量点基线到 `evidence/baseline.txt`：`git rev-parse HEAD`、`git rev-list --count dev`、`git status --porcelain` 的行数、`git tag` 的条目数；验证：文件内容与当场实测逐字相同

## 2. 重验工具

- [x] 2.1 实现清单条目解析器 `evidence/tools/reverify_corpus.py`：从 `evidence/inputs/` 的四份清单抽出每条的 `id`、桶归属、`位置`、`裁决`、`严重性`、`证据`、`基线` 字段；验证：`--self-test` 断言解析出的 id 集合与四份清单的标题集合**双向相等**（少一条即失败），且条目总数等于语料清单所载的 160
  - **口径订正（实测，测量点 HEAD `eda3d4e`）**：本条改用**统一规则**计数——每个 `### <ID>` 标题即一行，行身份为 `(清单, id, 出现序号)`——实测为 **167 行 / 158 个唯一 id**（topic-1 A 111、topic-1 B 15、topic-2 A 9、topic-2 B 32）。计划中的 160 属**另一种口径**（topic-1 B 的 6 条 UD 按「与 topic-1 A 重复」剔除、topic-2 A 的非台账条目 `OPX-4` 未计入），两者统计对象不同，不是同一个量；台账以 167/158 为准，并在 `evidence/reverify_ledger.md` 给出两个口径的对账。双向相等断言本身**已通过**（解析器与独立标题扫描两条代码路径互证）。复算命令：`python3 evidence/tools/reverify_corpus.py --emit-facts evidence/reverify_facts.json`。
- [x] 2.2 实现坐标重定位：对每条被引坐标，比对 `git show 6593a06:<file>` 与 `git show eda3d4e:<file>` 的该行内容，内容相同记 `SAME_CONTENT`，不同则在 HEAD 文件内用 pin 行内容搜索得新行号记 `MOVED`，搜索不唯一记 `UNVERIFIABLE` 并保留候选行号集合；验证：`--self-test` 对已知实例给出预期状态（坐标已移的条目得 `MOVED`，内容未变的条目得 `SAME_CONTENT`）
  - **口径扩充（实测驱动）**：状态集在上述四类之外补了三类，每一类对应一种**不可由坐标本身判定**的事实，必须显式记录而不是猜：`WORKTREE_PRESENT`（制品未受版本控制但在工作树中仍可解析，`.audit/**` 即属此类）、`ABSENT_UNREACHABLE`（坐标指向本机之外，或制品从未受控且已不可达）、`FILE_RENAMED`（文件被改名，实体随之移动）。`NEVER_EXISTED` **不再**由「git 树里没有」推出——那只是缺证，缺证不作证伪；该裁决现在必须带结构性反证。
- [x] 2.3 实现复测执行器：对带可执行判据的条目重跑其 `证据` 引用的命令，捕获退出码与输出并计算 `evidence_digest`；验证：`--self-test` 对至少一条数值条目产出实测值，且 `evidence_digest` 随输出变化而变化、随输入不变而不变
  - **口径扩充**：判据命令以 `shell=False` + argv 执行（判据文本来自清单，不可信输入，不给 shell 展开的机会）；执行失败、无法分词或输出为空时分别如实记录，不以空输出冒充「已复测」。`evidence_digest` 取 `sha256(id | 坐标状态 | 实测文本 | 判据输出摘要)`，判据输出摘要为空时该位参与摘要但不产生输出值。
- [x] 2.4 实现 verdict 折叠器：六类词汇 + `MOVED`/`STILL_REAL` 冲突取「还欠着」的一侧 + `UNVERIFIABLE` 不得折叠为 `NO_ACTION` + `NEVER_EXISTED` 需结构性反证；验证：`--self-test` 覆盖每一类各一条，且三类边界各有断言
- [x] 2.5 实现台账写出（`reverify_ledger.json` + `reverify_ledger.md` + `reverify_corpus.txt` 原始输出）；验证：同一输入连续两次运行，三个文件的 sha256 逐字节相同
  - 实测：同一输入连续两次运行，`reverify_ledger.json` / `reverify_ledger.md` / `reverify_corpus.txt` / `routing.md` 四个文件的 sha256 逐字节相同（输出中已附两轮摘要）。台账写出另加一道 `--verify-ledger` 复核模式：它**重新读取写出的台账**并断言任务 3.1 的三条性质（id 集合双向相等、裁决落在六类词汇内、`disposition` 与裁决相容且无空目标），使这些性质可由读者在制品上直接复验，而不是只在写入过程内成立。
- [x] 2.6 工具的仓库根由 `__file__` **向上查找**同时含 `.git` 与 `openspec/specs` 的目录，不得写死 `parents[n]`；验证：在 `evidence/tools/` 之外另建一层临时目录放置同一脚本并运行，仍能定位仓库根（该目录不入库）
  - 实测：脚本分别置于 `evidence/tools/` 下 1 层与 3 层（模拟 `openspec archive` 后多一层）处运行，`--self-test` 均输出 `SELF-TEST PASSED: 167 entries, 158 unique ids`；探针目录已删除，未入库。另修：`evidence/` 目录本身也改为**向上查找**（标记为含 `evidence/inputs/` 的目录），否则脚本换深度后仍会读错输入目录。

## 3. 复验台账

- [x] 3.1 运行工具生成覆盖语料全集的台账（`evidence/reverify_ledger.json` + `evidence/reverify_ledger.md`）；验证：id 集合与 `evidence/inputs/` 的标题集合双向相等，每条 `verdict_after` 落在六类词汇内，且 `disposition` 与 `verdict_after` 相容（`NO_ACTION` 只允许配非 `STILL_REAL`/`PARTIALLY_REAL`）
  - 实测：`python3 evidence/tools/reverify_corpus.py --verify-ledger evidence/reverify_ledger.json` 输出 `LEDGER VERIFICATION PASSED: 167 rows, 158 unique ids`，三项断言全 PASS（id 集合双向相等、无重复键、裁决落在六类词汇内、`disposition` 与裁决相容且无空目标）。裁决分布：`FIXED_BY_COMMIT` 103、`STILL_REAL` 36、`PARTIALLY_REAL` 20、`UNVERIFIABLE` 6、`NEVER_EXISTED` 1、`MOVED` 1。确定性：连续两次运行，`reverify_ledger.json` / `reverify_ledger.md` / `reverify_corpus.txt` / `routing.md` 四个文件 sha256 逐字节相同。
- [x] 3.2 逐条复核台账判定：对每条补齐「判据命令 + 实测输出」，语义条目补写复核理由；验证：抽查不少于 20 条，由独立读者仅凭台账内容复算并得出同一裁定（抽样量由 change `2026-10-25-audit-reverification-ledger-and-ud-bucket-closure` 的本任务定稿）
  - 抽样量定为 **24 条**（覆盖 4 份清单 × 全部 6 类裁决，分层抽样，测量点 HEAD `eda3d4e`，样本清单落盘于 `evidence/spotcheck_sample.json`）。
  - 全量复核：四批（`topic1-A` 60+51 行、`topic1-B` 15 行、`topic2-A` 9 行、`topic2-B` 32 行）共 **167 行**逐条复核，产物 `evidence/review_batches/overrides-*.json`，合并为 `evidence/review_overrides.json`。四批合计与初判不同的行：40 / 40 / 6 / 30 —— 工具初判是启发式（「被引行逐字未变 ⇒ STILL_REAL」），复核结论以缺陷实体在 HEAD 的状态为准。
  - 跨清单一致性：同 id 跨清单登记的 6 条 UD 有 4 条两批裁决不一致，已按收口记录口径对齐（`evidence/review_batches/overrides-topic1-B-ud-alignment.json`，基线 HEAD `eda3d4e`）。
  - 独立抽查：未参与复核的读者**仅凭台账内容**复算 24 条，裁决 **24/24 一致**（`evidence/spotcheck_report.md`，基线 HEAD `eda3d4e`）。
  - **抽查查出的台账缺陷（已修）**：`MOVED` 被工具当成「非仍真」而配 `NO_ACTION`，与台账自述的「`MOVED` ……仍在修复范围内」相抵触。根因是路由集合写成 `("STILL_REAL","PARTIALLY_REAL")` 漏了 `MOVED`；审计分类法 §1.5 标题即「MOVED：仍要修，只是行号被冲掉」。修法见 `evidence/spotcheck_report.md` 的「复查结论」节。修后仍真条目 56 → 57，`ARC-002` 处置由 `NO_ACTION` 改为 `DIRECT_FIX`（基线 HEAD `eda3d4e`）。
  - **未修的已知局限（已记入台账）**：结构化 `criterion_*` 字段仅 19/167 行非空且样本内 3 条全部无效（`git show` 不做通配符展开 → 空输出），可复算性实际由 `review_basis` 散文承载；工具已增 `criterion_note` 逐条标注「输出为空 / 失败 / 输出非空」，台账 `evidence/reverify_ledger.md` 的「已知局限」节明写「不得只取结构化字段」（基线 HEAD `eda3d4e`）。
- [x] 3.3 产出路由表 `evidence/routing.md`：`STILL_REAL` / `PARTIALLY_REAL` 条目各自指向新 OpenSpec change、直接修复或用户裁决三选一；验证：仍真条目无一是空目标，非仍真条目无一被路由
  - 路由表由工具从台账派生（`--emit-routing`），不手写，故与台账不会漂移。仍真 57 条的去向：`OPENSPEC_CHANGE` 18、`DIRECT_FIX` 21、`USER_DECISION` 12、`AUDIT_LEDGER` 6；非仍真 110 条全部 `NO_ACTION`，无一被路由（基线 HEAD `eda3d4e`）。路由表渲染时另有一道断言：仍真条目未落进任一目标即构建失败。

## 4. UD 桶收口

- [x] 4.1 写 `evidence/ud-bucket-closure.md`：A-8 六条逐条裁定（UD-01/UD-02 维持推迟、UD-03 改判 `UNVERIFIABLE`、UD-04 残余交由漂移守卫 change、UD-05 撤案、UD-06 更正两处事实错误）；验证：每条裁定附 HEAD 上的判据命令，可当场复算
  - **实测订正**：UD-03 **不是** `UNVERIFIABLE` —— 证据文件在本机可达（`~/.claude/projects/.../a553f54e-.../workflows/wf_fd517ac0-d53.json`），`logs[0]/logs[3]/logs[4]` 逐字含条目所指的 `[Irreversible Local Destruction]` 封条，故改判为「已证实的 `STILL_REAL`，待用户裁定是否采纳被封条的结论」。UD-02 另补记：本地 tag 为 0 已复现，**远端** tag 因无凭据（`git ls-remote --tags origin` → `Permission denied (publickey)`）**不可判定**，不得记作 0。
- [x] 4.2 在同一文档内写坐标刷新表（勘误写于 `dde0e1d`，现为 `eda3d4e`）与「撤案 ≠ 证伪 / 弃权 ≠ 证伪」的区分说明；验证：文中明写 `UNVERIFIABLE` 为弃权票，且 UD-03 附重开条件
- [x] 4.3 记录 UD-06 台账本体未被丢失的事实（分支 `audit/sdd-review-2026-09-04` @ `f8e5b26`，工作树副本与分支版本逐字节相同）；验证：`git show audit/sdd-review-2026-09-04:REVIEW-LEDGER.md` 与 `.audit/wayfinder-opsx-code-review/REVIEW-LEDGER.md` 的 diff 为空

## 5. 门禁与提交

- [x] 5.1 `uv run python scripts/run_gates.py` 退出码 0（工作树静止；退出码 2 视为不可判定，不得读作通过）；验证：命令输出 `GATE OK`
- [x] 5.2 `uv run python scripts/run_gates.py --change 2026-10-25-audit-reverification-ledger-and-ud-bucket-closure` 退出码 0（归档前置，含 `openspec validate --strict`）；验证：命令退出码为 0
- [x] 5.3 `openspec validate 2026-10-25-audit-reverification-ledger-and-ud-bucket-closure --type change --strict` 退出码 0；验证：命令输出无错误项
- [x] 5.4 以**显式路径**提交（`git add <path>`，不用 `git add -A`），提交信息 `docs(audit): 重验两份清单并收口 A-8 用户裁决桶`；验证：`git show --stat` 的文件清单只含本 change 目录下的文件，且 `git status --porcelain` 不再出现本 change 目录
  - **验收条件的精确化（如实记录）**：原条件写的是「`git status --porcelain` 为 0 行」。实测提交后仍有 1 行：`?? openspec/changes/2026-10-25-add-ticket-drift-guard/`——那是**按串行执行约定保留待实施的下一个 change**（漂移守卫），不属本 change，且此时尚未实施、其制品不应随 A 入库。故本条的实际后置条件是：**本 change 目录不再出现在 `git status --porcelain` 中**，且 `git show --stat` 的文件清单只含本 change 目录下的文件。

## Workflow follow-up

- 按 `req-gov-10` 走归档流程：`uv run python scripts/run_gates.py anchor-ledger --write <file> --change 2026-10-25-audit-reverification-ledger-and-ud-bucket-closure` → 归档 → `--verify` 比对 → 若 anchor 有差异则从 `git cat-file blob` 手术式补回并复测；**严禁重跑 archive 来修 anchor**。
- 归档后复跑 `uv run python scripts/run_gates.py` 与 `uv run pytest tests/`，确认三份 spec 的内容未被本 change 改动。
- 本 change 归档后，再为漂移守卫另起 `2026-10-25-add-ticket-drift-guard` change（带 `governance` spec delta）；**串行执行**——漂移守卫会给 ticket 加标注，而这些标注会改变本台账里 ticket 类条目的实测输入。
