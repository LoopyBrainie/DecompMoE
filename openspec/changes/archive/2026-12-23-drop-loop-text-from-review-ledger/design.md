# Design — 2026-12-23-drop-loop-text-from-review-ledger

## D1 · 删除边界：只删 loop 字样，不改其它文本

- 依据：`git grep -in loop REVIEW-LEDGER.md` → 7 行（L3 / L80 / L308 / L309 / L310 / L311 / L312）；`grep -in loop` 同时覆盖 `LOOPS.md` / `loopy` / `continuous-agent-loop` 等大写与派生形式。
- L3 是 blockquote 单行 → 整行删。
- L80–L87 是「Lesson for the loop protocol」整段（**loop 协议教训**，非审查结论）→ 整段删，连其后空行（原 L88），使 `---` 前保留一个空行。
- L308 是 `- Apply-checklist …` bullet 的第二行；该 bullet 属审查内容，只删 ` by this loop` 四词，句子保持通顺：`(already-pinged, not yet\n    independently re-verified).`
- L309–L312 是整条 `- **No follow-up cron scheduled** — …` bullet（loop 再激活路径）→ 整条删（含其后空行）。
- **不**重写任何句子以保留 loop 语义：Q-A4-8 = a 是「删」，不是「改写」。

## D2 · 实测（改后）

- `grep -in loop REVIEW-LEDGER.md` → 0 命中（exit 1）
- `wc -l REVIEW-LEDGER.md` → 298（原 312；删 14 行、净 −14）
- `sha256sum REVIEW-LEDGER.md` → `b3b17f936649a881ac53eb17b67712f62ec08192a0e288c21a6cea743faa9c46`（原 `3784a403f7c3a24f3986ef0ffef5ee562fad4043f2a3ef00c50d80182ec2c61c`）
- `git diff --stat -- REVIEW-LEDGER.md` → `1 file changed, 1 insertion(+), 15 deletions(-)`
- 既有 23 处 `(historical, 2026-09-04 snapshot)` 标记与其它文本零改动（diff 仅上述 4 处 hunk）
- 其它文件对 `REVIEW-LEDGER.md` 的引用都是文件级 / `pin line=0`，无行号引用受本次行号移动影响

## D3 · 验证

- 提交前 `git status --porcelain` 白名单 = `REVIEW-LEDGER.md` + change 目录
- `uv run python scripts/run_gates.py --change 2026-12-23-drop-loop-text-from-review-ledger` → exit 0
- `openspec validate 2026-12-23-drop-loop-text-from-review-ledger --type change --strict` valid
- repo-wide gate（archive 后）exit 0（`pointer_scan` 对改后文件不报 actionable）
