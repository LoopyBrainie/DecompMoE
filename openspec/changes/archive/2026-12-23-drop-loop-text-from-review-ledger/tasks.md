# Tasks

## 1. 定位与基线

- [x] 1.1 用户裁决：Q-A4-8 = a（`.pi/loop/inbox.md` 🟡 Q-A4-8 下方）→ 属 loop 相关内容，删这 7 行（改前 `git grep -in loop REVIEW-LEDGER.md` @ `228c79e` = 7 行命中）
- [x] 1.2 `git grep -in loop REVIEW-LEDGER.md` → 7 行（L3, L80, L308, L309, L310, L311, L312）；基线 sha256 `3784a40…` / 312 行

## 2. 实现

- [x] 2.1 删 L3（`> **Loop**: …` 整行）
- [x] 2.2 删 L80–L87（`**Lesson for the loop protocol** …` 整段 + 其后空行）
- [x] 2.3 L308 删 ` by this loop`
- [x] 2.4 删 L309–L312（`- **No follow-up cron scheduled** …` 整条 bullet + 其后空行）
- [x] 2.5 `.openspec.yaml`：`skip_specs: true`（不改 Requirement 文本）

## 3. 验证

- [x] 3.1 `grep -in loop REVIEW-LEDGER.md` → 0 命中（exit 1）；`wc -l` → 298；sha256 `b3b17f9…`
- [x] 3.2 `git diff --stat -- REVIEW-LEDGER.md` → 1 file changed, 1 insertion(+), 15 deletions(-)；无其它 hunk
- [x] 3.3 `openspec validate 2026-12-23-drop-loop-text-from-review-ledger --type change --strict` valid
- [x] 3.4 `uv run python scripts/run_gates.py --change 2026-12-23-drop-loop-text-from-review-ledger` → exit 0
- [x] 3.5 repo-wide `uv run python scripts/run_gates.py`（archive 后）→ exit 0

## 4. 门禁与归档

- [x] 4.1 anchor-ledger：`--write`（before）→ archive → `--verify`（after）→ 相等
- [x] 4.2 commit → merge `--ff-only` → 台账 §7 补记 + inbox 🟢
