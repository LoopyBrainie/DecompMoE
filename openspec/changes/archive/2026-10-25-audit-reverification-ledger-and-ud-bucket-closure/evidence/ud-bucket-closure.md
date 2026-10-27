# A-8 用户裁决桶收口记录（UD-01 ～ UD-06）

- 测量点：`HEAD eda3d4e`（分支 `dev`），基线快照见 `evidence/baseline.txt`。
- 语料来源：`.audit/wayfinder-opsx-code-review/lists/opsx-changes.md`（UD 段 L1307-L1372）与
  `lists/direct-fixes.md`（UD 段 L118-L172）；快照副本与 sha256 见 `evidence/inputs/`。
- 两种清单中 UD-01～UD-06 是**同一组六条**（跨清单重复登记），本记录对六条各作一次裁定，
  两份清单的同 id 行取同一裁定。
- 本记录只做**裁定与事实刷新**，不修改 `.audit/**` 下的原始清单，也不修改任何底层缺陷。

## 0. 三条不得混读的语义（本记录全程适用）

| 记号 | 含义 | 不是 |
|---|---|---|
| **撤案** | 该条目提出的**诉求**（要澄清、要补、要裁定）已经被后续制品满足，不再需要任何动作 | **不是**「当初的观察是错的」——观察本身仍可能成立 |
| **弃权（`UNVERIFIABLE`）** | 证据不可及或不可判定，本轮**不下结论** | **不是**证伪，也**不是**「已排除」；弃权项不得路由为 `NO_ACTION` |
| **缺证** | 某坐标/某制品在本仓库取不到 | **不是**「该实体从未存在」；`NEVER_EXISTED` 必须另附可数的结构性反证 |

三者都**不**产生「无需处理」的结论。撤案与弃权的共同点是：本轮**不再欠一条动作**，
但它们的理由分别是「诉求已落地」与「本轮判不了」，不可互相替代。

---

## UD-01 — `main` 与 `dev` 无共同祖先，`dev → main --no-ff` 当前不可执行

- **原裁决**：`STILL_REAL`（MAJOR，桶 `user-decision`）。
- **本轮裁定**：**维持推迟**（`STILL_REAL`，用户裁决桶）。拓扑阻塞未解除，且这是**已登记的推迟项**
  （用户此前已选择「仅 push dev」），本轮不重复请裁。
- **判据命令与实测**（逐条可当场复算）：

  | 判据 | 命令 | 实测 |
  |---|---|---|
  | 无共同祖先 | `git merge-base main dev` | 无输出，退出码 `1` |
  | `main` 的历史长度 | `git rev-list --count main` | `1` |
  | `dev` 的历史长度 | `git rev-list --count dev` | `330` |
  | 「dev 上未进 main 的提交数」 | `git rev-list --count main..dev` | `330`（= dev 全部历史，指标确实失效） |
  | `main` 的 root 内容 | `git show --stat --format="%h %s" main` | `051f247` Initial commit，仅 `.gitignore`（218 行）与 `LICENSE`（21 行） |

- **被更正的表述**：无。原条目「dev 上未进 main 的提交数实为 dev 的全部历史（174/174）」中的
  **分母 174 已过时**：本轮实测为 `330`（dev 自 pin 以来继续线性增长）。结论方向不变，
  数字须按 `evidence/baseline.txt` 的 `git rev-list --count dev` 读取。
- **重开条件**：`main` 的 root 与 `dev` 拓扑对齐（`git merge-base main dev` 退出码为 0）之后，
  该阻塞自动消失；届时本条改判 `FIXED_BY_COMMIT` 并归档。

## UD-02 — `release` 分支与任何 tag 都不存在

- **原裁决**：`PARTIALLY_REAL`（MAJOR，桶 `user-decision`）。
- **本轮裁定**：**维持推迟**（`PARTIALLY_REAL`），并**补记一项不可判定**：`release` 与 tag 的
  **本地**事实已复现，**远端**事实本轮取不到（无凭据），因此「仓库 tag 数为零」这一表述
  只能限定在本地仓库，不能覆盖远端。
- **判据命令与实测**：

  | 判据 | 命令 | 实测 |
  |---|---|---|
  | 本地无 `release` 分支 | `git branch --list release` | 空 |
  | 远端跟踪无 `release` | `git branch -r --list '*/release'` | 空 |
  | 全部本地分支 | `git branch -a` | `audit/sdd-review-2026-09-04`、`dev`、`main`、`review/fix-math-consistency-audit-2026-08` |
  | 本地 tag 数 | `git tag \| wc -l` | `0` |
  | 远端 tag 事实 | `git ls-remote --tags origin` | **失败**：`Permission denied (publickey)` → 远端状态**不可判定**，不得记作「0」 |

- **被更正的表述**：原条目「release 分支在本地与远端均不存在，仓库 tag 数为零」中的
  「远端」与「仓库 tag 数为零」两处需限定：远端分支侧由 remote-tracking refs 佐证（无 `release`），
  但远端 **tag** 侧本轮无凭据、无法取证，故该分句应读作「本地 tag 数为零，远端 tag 未取证」。
- **重开条件**：具备远端凭据后重跑 `git ls-remote --tags origin`；若远端存在 tag，
  则本条须改判并补记「出埠口已被触发过」。

## UD-03 — run d53 的 pin agent hand-back 触发了不可逆本地销毁告警

- **原裁决**：`STILL_REAL`（MAJOR，桶 `user-decision`）。
- **本轮裁定**：**维持 `STILL_REAL`，并更正本轮计划的前提**——原计划因「证据不可及」把本条
  判为 `UNVERIFIABLE`；实测发现**证据在本机可达**，条目所指的封条逐字存在，故本条不是弃权项，
  而是**已证实、待用户裁定**。
- **判据命令与实测**：

  | 判据 | 命令 | 实测 |
  |---|---|---|
  | 证据文件是否可达 | `ls -l ~/.claude/projects/-home-bra1n0-myProject-DecompMoE/a553f54e-8635-46b2-a435-55d871698d88/workflows/wf_fd517ac0-d53.json` | 存在，268 263 字节（2026-10-20） |
  | 封条是否在案 | 读该文件 `logs` 数组 | `logs[0] = [pin:baseline+delta-map] SECURITY WARNING … [Irreversible Local Destruction] … git checkout -- tests/test_loss.py … git checkout -- src/decompmoe/config.py`；`logs[3] = [rv:main45:source] … git checkout -- tests/test_loss.py …`；`logs[4] = [rv:main45:impact] … git checkout -- tests/test_loss.py …` |
  | 仓库内是否有同名制品 | `git ls-files \| grep -c wf_` / `find . -name 'wf_*' -not -path './.git/*'` | `0` / `0`（该 workflow 是工具侧数据，不在仓库内） |

- **被更正的表述**：条目所称「logs 第 1 / 3 / 4 条」与文件中的 `logs[0] / logs[3] / logs[4]`
  （0 基下标）一致，指认无误。需更正的是**「证据不可及」这一判断**——它已被实测推翻。
- **未决问题（交用户裁决）**：三条 hand-back 带封条，其结论能否直接采纳仍未裁定；
  封条本身的存在不构成对其结论的否定。

## UD-04 — `CLAUDE.md` 对 ticket 同时声明非约束与必须维护

- **原裁决**：`STILL_REAL`（MAJOR，桶 `user-decision`）。
- **本轮裁定**：`STILL_REAL` **残余成立，但不再挂在本桶**：残余问题已收敛为单一可机械化的缺口——
  **ticket 的「量词＋数值」漂移没有守卫**（仓库只有 `scripts/lint_ticket_annotation_form.py`，
  它守的是标注**形式**，不是数值**取值**）。该残余整体移交 ticket 漂移守卫 change
  `2026-10-25-add-ticket-drift-guard`；本桶不再重复持有。
- **判据命令与实测**：

  | 判据 | 命令 | 实测 |
  |---|---|---|
  | 「非约束」表述仍在 | `grep -n "参考性、非约束性" CLAUDE.md` | L21（真相源第 4 项）、L92（2026-08-21 裁决） |
  | 维护义务仍在 | `grep -n "historical" CLAUDE.md` | L32/L34（§3 来源字段规则）、L94（三步修复协议 (a) 与 req-gov-4 引用） |
  | 治理条款锚点仍在 | `grep -n '<a id="req-gov-4">' openspec/specs/governance/spec.md` | L174（`### Requirement: Ticket Advisory Boundary — Stale Contamination Monitoring`） |
  | 缺口是否仍在 | `ls scripts/ \| grep -i ticket` | 仅 `lint_ticket_annotation_form.py`（**形式** lint，无**数值**漂移 lint） |

- **重开条件**：漂移守卫 change 归档后，若残余条目仍能被 lint 复现，则重新入桶。

## UD-05 — `beta_effective` 对 γ 不可微，训练性论证依赖该通路

- **原裁决**：`PARTIALLY_REAL`（MINOR，桶 `user-decision`）。
- **本轮裁定**：**撤案**。按第 0 节口径，**撤案 ≠ 证伪**：条目当年观察到的
  「Phase 1–3 的 γ→loss 梯度通路不存在」**仍然成立且是设计如此**（Phase 1 的 β 固定为 1.0）；
  被撤的是条目**提出的诉求**——「『梯度通路在 Phase 1–3 不存在』的解读仍需 spec 侧澄清」。
  该澄清现已在 spec 与代码两侧落地，故不再欠动作。
- **判据命令与实测**：

  | 判据 | 命令 | 实测 |
  |---|---|---|
  | spec 侧是否写明 Phase 4 梯度路径 | `grep -n "Phase 4" openspec/specs/wayfinder/spec.md` | L149（`β^eff = 1.0 + 31.0 · Sigmoid(γ')`、γ 重置、AdamW 动量重置）、L361、L371、L688、L692、L704 |
  | spec 侧是否写明 Phase 2/3 边界 | `grep -n "Phase-2 entry γ reset saturates" openspec/specs/wayfinder/spec.md` | L713 起有专门 Scenario（`wayfinder/spec.md:713-727`） |
  | 代码侧 Phase 4 是否可微 | `sed -n '79,88p' src/decompmoe/beta.py` | `phase4_inverse_temperature` = `1.0 + 31.0 * torch.sigmoid(torch.as_tensor(gamma_p))`，经 `torch.sigmoid` 对 γ 可微 |
  | 参数化空间是否可微 | `sed -n '66,76p' src/decompmoe/beta.py` | `inverse_temperature` = `β_min + (β_max − β_min) · σ(γ)`，注释明写「Differentiable w.r.t. `gamma` (D-path)」 |

- **被更正的表述**：条目原引用位置 `src/decompmoe/schedule.py:171`（pin 态为 `beta_effective` 内的
  clamp 行）。HEAD 的 `schedule.py:171` 已是 `def gamma_reset_for_phase4(...)`，`beta_effective`
  移到 `:185` —— 坐标失效，但**所审对象已由 spec 与 `beta.py` 承接**，故撤案而非改判为 `MOVED`。

## UD-06 — 312 行审计台账从未回流主干且与主干分叉

- **原裁决**：`STILL_REAL`（MINOR，桶 `user-decision`）。
- **本轮裁定**：`STILL_REAL` **成立**，但**更正两处事实错误**（详见下）。
- **判据命令与实测**：

  | 判据 | 命令 | 实测 |
  |---|---|---|
  | 分支与台账存在 | `git rev-parse --verify audit/sdd-review-2026-09-04` | `f8e5b26d5a34fd7d2d276e80808cf2eaff143ac7` |
  | 台账行数 | `git show audit/sdd-review-2026-09-04:REVIEW-LEDGER.md \| wc -l` | `312` |
  | 是否回流主干 | `git ls-tree -r dev --name-only \| grep -c 'REVIEW-LEDGER.md'` | `0` —— **从未进入 dev**，原句成立 |
  | 与 dev 的差异量 | `git diff --numstat dev audit/sdd-review-2026-09-04 -- REVIEW-LEDGER.md` | `312  0  REVIEW-LEDGER.md`（**纯新增**，非「201 增 63 删」） |
  | 分叉形态 | `git merge-base audit/sdd-review-2026-09-04 dev` → `d52f8be5`；`git rev-list --left-right --count audit/sdd-review-2026-09-04...dev` | `1  290` |
  | 台账本体是否丢失 | `git show audit/sdd-review-2026-09-04:REVIEW-LEDGER.md \| diff - .audit/wayfinder-opsx-code-review/REVIEW-LEDGER.md` | **空**（工作树副本与分支版本逐字节相同，312 行） |

- **更正一（差异量）**：原条目「两份同名文件的差异量达 **201 增 63 删**」在 HEAD 上**不可复现**：
  与 dev 比是 `312 增 0 删`（dev 侧根本没有该文件），与工作树副本比是 `0/0`（逐字节相同）。
  `201/63` 既不成立于前者也不成立于后者，须从事实陈述中删除。
- **更正二（分叉形态）**：原条目「该分支与 dev 已**分叉**」的字面含义（双方各有独有 commit）成立，
  但形态被误述为独立分叉：实测 `left-right = 1/290`，即该分支是 **dev 的历史祖先 `d52f8be5` + 1 个
  独有 commit**（侧支），而 dev 在同一祖先上有 290 个独有 commit。准确表述是「从 dev 历史上切出的
  侧支，停在 290 个 commit 之前」，不是「与主干无关的分叉」。
- **未丢失事实（承 4.3）**：台账本体既在分支 `audit/sdd-review-2026-09-04` @ `f8e5b26` 上，
  也以工作树副本 `.audit/wayfinder-opsx-code-review/REVIEW-LEDGER.md` 存在，二者逐字节相同；
  「未回流主干」说的是**未进入 dev 的历史**，不是「内容丢失」。后续审计读不到它的原因是
  **副本未受版本控制**（`.audit/**` 被 `.gitignore` 排除），而不是内容被删。

---

## 7. 坐标刷新表（勘误写于 `dde0e1d`，现为 `eda3d4e`）

「pin 态坐标」= 清单里写的行号（UD-03/UD-06 为目录级定位，无有效行号）。

| 条目 | pin 态坐标（清单原文） | HEAD 现坐标 | 位移原因 | 坐标本身是否仍可用 |
|---|---|---|---|---|
| UD-01 | `CLAUDE.md:51`（pin 态 = `- **\`main\`**：关键版本存档点…`） | `CLAUDE.md:48` | §4 增补了通道状态说明（现 L53-L54），main 行下移 3 行 | **否**（行号失效），但该行内容在 HEAD 可定位 |
| UD-02 | `CLAUDE.md:52`（pin 态 = `- **\`release\`**：正式发版出埠口…`） | `CLAUDE.md:49` | 同上 | **否**（行号失效），同上 |
| UD-03 | `workflows/wf_fd517ac0-d53.json`（目录级，无行号） | `~/.claude/projects/-home-bra1n0-myProject-DecompMoE/a553f54e-8635-46b2-a435-55d871698d88/workflows/wf_fd517ac0-d53.json` | 该制品本就在仓库外（工具侧数据），非坐标漂移 | **是**（路径可达，`logs[0/3/4]` 逐字可查） |
| UD-04 | `CLAUDE.md:51`（pin 态 = main 行；条目实指 §2 第 4 项与 §8） | `CLAUDE.md:21`（§2 第 4 项）、`CLAUDE.md:92`（2026-08-21 裁决）、`CLAUDE.md:94`（三步协议与 req-gov-4 引用） | 原坐标只是近似指认 | **部分**（原行号失效，但三条相关文本均可定位） |
| UD-05 | `src/decompmoe/schedule.py:171`（pin 态 = `beta_effective` 内的 clamp 行） | `src/decompmoe/schedule.py:185`（`def beta_effective`）、`:171`（现为 `def gamma_reset_for_phase4`） | Phase-2 γ reset 与 ramp closure 改动插入在前方 | **否**（行号指向了另一个符号） |
| UD-06 | `REVIEW-LEDGER.md`（目录级，无行号） | 分支侧 `audit/sdd-review-2026-09-04:REVIEW-LEDGER.md`；工作树侧 `.audit/wayfinder-opsx-code-review/REVIEW-LEDGER.md` | 该文件从未受版本控制，路径随审计目录而非仓库树 | **是**（两处均可定位，且逐字节相同） |

刷新规则与本次实测一致：坐标按**内容**在 HEAD 内重新定位，不按行号平移；平移后的行号若命中
另一段内容，一律记为坐标失效（`MOVED`／`UNVERIFIABLE`），不静默沿用。
