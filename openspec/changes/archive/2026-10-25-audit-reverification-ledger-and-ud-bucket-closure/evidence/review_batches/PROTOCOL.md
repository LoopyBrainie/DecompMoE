# 复验复核协议（review protocol）

本文件是 `evidence/review_batches/batch-*.json` 的复核规程。复核者（人或子代理）逐条
阅读批次里的**原始条目文本**与**机械事实**，给出 `verdict_after`。工具只产事实，
判定由本协议约束，逐条留痕。

## 1. 判定词汇（六类，穷尽且互斥）

| verdict | 含义 | 何时用 |
|---|---|---|
| `STILL_REAL` | 缺陷实体在 HEAD 仍然成立（缺陷本身尚欠修复） | 条目描述的问题在 HEAD 仍可成立 |
| `PARTIALLY_REAL` | 部分成立：实体仍在，但范围/严重性/表述需要收窄 | 条目主体成立但已部分消解或范围有误 |
| `UNVERIFIABLE` | **弃权**，不是证伪 | 证据不可及、坐标不可唯一定位、来源未复验且机械事实不足以判定 |
| `NEVER_EXISTED` | 被引实体从未以该坐标存在 | **必须**有结构性反证（pin 态文件不存在 / 条款本已写明 / 工作树无输出行） |
| `MOVED` | 实体位置未变，finding 记录的行号已失效 | 缺陷仍在，只是坐标漂移 |
| `FIXED_BY_COMMIT` | 缺陷已由某个 commit 消解 | 能指出消解它的 commit 或删除该实体的 commit |

**三条最易误读的边界**：

1. `UNVERIFIABLE` 是弃权。**不得**读成「已排除」，也不得为了给出「干净结论」而
   把弃权改写成 `NEVER_EXISTED`。
2. `NEVER_EXISTED` 需要**结构性反证**，不是「我没找到」。没有反证就用
   `UNVERIFIABLE`。
3. `MOVED` 判的是「实体缺陷位置未变、finding 记的行号失效」，因此**仍在修复
   范围内**；与 `STILL_REAL` 冲突时取「还欠着」的一侧。

## 2. 机械事实的读法

`facts` 字段由 `evidence/tools/reverify_corpus.py` 产出，已经过工具自检：

| `location_status_at_head` | 含义 | 对判定的约束 |
|---|---|---|
| `SAME_CONTENT` | 被引行在 pin 与 HEAD 逐字相同 | 实体基本未动，条目结论大体沿用 |
| `MOVED` | 内容仍在 HEAD，但行号变了（内容唯一命中） | 实体仍在 → 取「还欠着」的一侧 |
| `FILE_RENAMED` | 文件被改名而非删除 | 实体随改名移动 → 取「还欠着」的一侧 |
| `FILE_GONE` | 文件在 HEAD 不存在（且非改名） | 若 `pin_absent` 则结构性反证 → `NEVER_EXISTED`；否则删除即消解 → `FIXED_BY_COMMIT` |
| `UNVERIFIABLE` | 被引内容在 HEAD 命中 0 处或多处，无法唯一定位 | **不猜**；结合来源文本判断，实在不能判定就弃权 |
| `NO_COORDINATE` | 条目未给出可解析坐标 | 只能靠来源文本判定，否则弃权 |

`criterion_command` / `criterion_output_excerpt` / `criterion_note`：条目 `证据` 字段里可执行的判据
命令及其实际输出（若该命令确实被跑过）。**它不是自动正确**——复核者要判断这条
命令是否真的测了条目所声称的东西。`criterion_note` 会明写该命令是「输出为空」「失败」
还是「输出非空」：**空输出不是「无发现」的证据**（`git show` 不做通配符展开，
`git show HEAD:tests/*.py` 恒为空输出），它只说明这条判据没有测到东西。

`verdict_source` / `verdict_source_kind`：来源清单自己的裁决（topic-1 的 `**裁决**`
字段、topic-2 的 `**HEAD 复验**` 行、topic-1 改判条目的标题）。

## 3. 逐条程序

对每条 row：

1. **读来源文本**：条目声称了什么？（`source_entry_text`）
2. **核对机械事实**：被引实体在 HEAD 是什么状态？（`facts.location_status_at_head`，
   `facts.measured_at_head`，`facts.criterion_output_excerpt`）
3. **必要时直接查 HEAD**：可以在仓库根 `/home/brra1n0/myProject/DecompMoE` 用
   `git show HEAD:<path>`、`rg`、读文件等方式核实关键断言。**只读**，不要修改仓库
   里除本批次输出文件以外的任何东西。
4. **判定**：
   - 实体在 HEAD 仍成立 → `STILL_REAL`；主体成立但范围收窄 → `PARTIALLY_REAL`。
   - 实体已被消解且能指出消解方式 → `FIXED_BY_COMMIT`。
   - 实体从未以该坐标存在，且有结构性反证 → `NEVER_EXISTED`。
   - 实体仍在，只是坐标失效 → `MOVED`。
   - 证据不足以判定 → `UNVERIFIABLE`。
5. **严重性**：`severity_after` 取原严重性，除非 HEAD 的事实要求调整（并写明理由）。
6. **处置**：`disposition` **由工具按桶推导**，复核者不要自创；若你认为桶推导不适用，
   在 `note` 里写明，但 `disposition` 字段仍留空。

## 4. 输出格式

写入 `evidence/review_batches/overrides-<批次名>.json`，形如：

```json
{
  "topic1-A-part1|AC-01|0": {
    "verdict_after": "FIXED_BY_COMMIT",
    "severity_after": "MINOR",
    "note": "改判条目：审计已在 be4607f 关闭，HEAD 复验确认测试已补齐",
    "basis": "来源裁决=CLOSED→FIXED_BY_COMMIT（errata-headline）；被引行在 HEAD 逐字未变"
  }
}
```

- **必须**为批次里的**每一条** row 给出一条决策（key 与批次里的 `key` 完全一致）。
- `verdict_after` 只能是上表六个词之一。
- `disposition` 字段留空或省略（工具推导）。
- JSON 用 UTF-8、缩进 2、键按字典序、行尾 LF。

## 5. 禁止项

- 不得修改仓库中除本批次输出文件以外的任何文件。
- 不得修改 `evidence/inputs/` 下的快照（它们是审计输入，必须逐字节保持）。
- 不得为了让台账好看而把弃权改写成已排除。
- 不得在 `note` 里写「已修复」这类结论；结论由 `verdict_after` 承担，`note` 只写
  依据。
