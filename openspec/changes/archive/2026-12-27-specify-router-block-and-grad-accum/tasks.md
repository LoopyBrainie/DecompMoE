## 1. Delta spec 与 live spec

- [x] 1.1 `wayfinder` `req-3` / `req-5` / `req-6` / `req-8` / `req-12` / `req-13` / `req-16` / `req-17` / `req-21` / `req-31` 写入 Pre-Norm 拓扑、post-RoPE K、路由入口 detach、空专家 skip、全局批加权累积、per-step EMA、层均值聚合
- [x] 1.2 `decompmoe-skeleton` `req-4` / `req-7` / `req-9` / `req-11` / `req-12` 同步签名与契约
- [x] 1.3 delta 与 live 条文本 blocks 逐字一致（`tests/test_spec_citation_integrity.py::test_delta_and_live_spec_carry_the_same_text` 跟踪 `wayfinder` `req-5`；本轮 15 个 MODIFIED 块逐块比对通过）

## 2. 代码契约（仅签名、docstring 与私有 helper）

- [x] 2.1 `src/decompmoe/contracts.py::BlockAdapter.forward_residual(self, x, K, V)` + docstring 写明 Pre-Norm 与路由入口 detach
- [x] 2.2 `gating.py` / `extraction.py` / `loss.py` / `safeguards.py` docstring 对齐 spec（无运行时行为变化；`loss.py` 新增私有 `_mean_over_layers`，并清理未用 `import torch` 与 EOF newline）
- [x] 2.3 不新增 public symbol（`__all__` 计数保持 `77/78/80`）

## 3. TDD 数值与结构守卫

- [x] 3.1 `tests/test_contracts.py` 断言 `BlockAdapter.forward_residual` 参数 `(self, x, K, V)` 与返回类型，并钉 `extract_C` / `route` 参数序列
- [x] 3.2 新增 `tests/test_router_block_and_grad_accum_contract.py`：`extract_C` AST 无 `.detach`；直接调用 `K`/`V` 梯度非零；detached inputs 隔离 `K`/`V`；`BlockAdapter.forward_residual` docstring 契约
- [x] 3.3 RMSNorm 闭式与 Pre-Norm 前向公式数值对账（手算 witness，`abs=1e-12` / `abs=1e-6`）
- [x] 3.4 梯度累积全局批恒等式（等长 + 不等长 `T_b = [1, 3]` 加权 witness，`abs=1e-12`），并验证 `Cov ≠ 0`
- [x] 3.5 `0.99^{32} ≈ 0.72498`（`abs=1e-5`）与多层均值手算 witness（`0.375` / `1.5`，`abs=1e-12`）
- [x] 3.6 空专家 AdamW 漂移：零梯度衰减闭式、`grad is None` 权重不变
- [x] 3.7 文本守卫：docstring 标注 text-drift guard（非 §6.8 数值义务），契约关键词在 live spec 中存在

## 4. 门禁与收尾

- [x] 4.1 `openspec validate specify-router-block-and-grad-accum --type change --strict` 通过
- [x] 4.2 `uv run python scripts/run_gates.py --change specify-router-block-and-grad-accum` 退出码 0（868 passed, 1 skipped）
- [x] 4.3 `@Python-reviewer` 独立 review（Step 5，findings REV-01..REV-12）并逐条修复（Step 6；见 design.md「Reviewer findings」）
- [x] 4.4 anchor-ledger 写账本 → 归档 → 比对 → 手术式补回 → 复测；repo-wide gate 退出码 0
- [x] 4.5 commit（显式路径）→ `merge-check` → `--ff-only` 合并 dev → `merge-verify` → `loopctl close`
