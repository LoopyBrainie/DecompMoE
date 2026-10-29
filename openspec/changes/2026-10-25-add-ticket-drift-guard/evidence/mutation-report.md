# 变异测试报告（change `2026-10-25-add-ticket-drift-guard`）

- 目的：证明比较器的测试套件能**杀死**「功能被削弱」的变异体（任务 3.5）。
- 方法：把 `scripts/` 与 `tests/` 复制到 `/tmp` 临时目录，在**副本**上施加一处变异，用仓库同一解释器跑 `pytest tests/test_ticket_drift.py tests/test_lint_ticket_drift.py`；**仓库零改动**（变异全程在 `/tmp` 内进行，副本用完即删）。
- 判据：变异后测试**仍然全绿** ⇒ survived（坏）；测试失败 ⇒ 被杀死（好）。基线必须全绿，否则结论无效。

| 变异体 | 施加的改动 | 结果 | 证据 |
|---|---|---|---|
| 基线（未变异） | — | 全绿 ✓（基线有效） | 基线全绿 |
| M1 去掉 4 位有效数字取整 | 削弱该处逻辑 | **被杀死** ✓ | 3 failed, 39 passed, 1 skipped in 0.13s |
| M2 忽略词表 | 削弱该处逻辑 | **被杀死** ✓ | 24 failed, 18 passed, 1 skipped in 0.20s |
| M3 忽略块级豁免 | 削弱该处逻辑 | **被杀死** ✓ | 5 failed, 37 passed, 1 skipped in 0.14s |
| M4 忽略 stale 标注检测 | 削弱该处逻辑 | **被杀死** ✓ | 1 failed, 41 passed, 1 skipped in 0.15s |
| M5 放宽等价判定 | 削弱该处逻辑 | **被杀死** ✓ | 15 failed, 27 passed, 1 skipped in 0.18s |
| M6 值集成员判定改成唯一值判定 | 削弱该处逻辑 | **被杀死** ✓ | 1 failed, 41 passed, 1 skipped in 0.14s |
| M7 去掉单位闸门 | 削弱该处逻辑 | **被杀死** ✓ | 1 failed, 41 passed, 1 skipped in 0.12s |
| M8 去掉 value_matches 的单位检查 | 削弱该处逻辑 | **被杀死** ✓ | 1 failed, 41 passed, 1 skipped in 0.13s |

**survived 总数 = 0**（任务 3.5 要求为 0）。

## 首轮遗留缺口与修复记录

首轮变异暴露了 **M7（忽略单位一致性）存活**。追查后确认这不只是「缺测试」，而是**实现与任务 2.3 相悖**：
`value_matches` 在单位不同时返回 False，而调用方把「值集里没有可匹配项」直接当成漂移，于是**异单位被误报成漂移**，
而任务 2.3 要求「异单位 ⇒ 记为不可比」。修复两步：

1. 在 `run_check` 的值集判定**之前**加单位闸门：Requirement 用过的单位集合不含站点单位 ⇒ 记不可比、退出判定面、不进违规集；
2. 补两条单测：`test_a_value_in_a_unit_the_requirement_never_uses_is_incomparable`（漂移路径）与
   `test_an_annotation_whose_subject_is_in_another_unit_covers_nothing`（stale 路径：异单位的主语不构成匹配依据）。

复验后 M7（改为去掉单位闸门）与 M8（去掉 `value_matches` 的单位检查）均被杀死，survived 归零。

