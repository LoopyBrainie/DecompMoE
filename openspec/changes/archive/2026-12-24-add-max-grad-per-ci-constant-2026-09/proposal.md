## Why

`spec-math-audit` A-4 桶条目 **A-S13**（`.audit/spec-math-audit/spec-math-audit.md:981`，cycle-8 `req-7` axis-b 扩展段 finding 1）：wayfinder `Req 7` 把两条梯度上界**并列**要求——`‖∂logit/∂C‖₂ ≤ β_max = 32` 与 `‖∂logit/∂c_i‖₂ ≤ β_max = 32`，但常量 `MAX_GRAD_PER_CI` 在 **spec / src / skeleton / test 四层全部缺位**：`decompmoe/beta.py` 只导出 `MAX_GRAD_PER_C`，`decompmoe-skeleton` 的 `req-5` / `req-20` 两条 SHALL export 清单只列 `MAX_GRAD_PER_C` 与 `MAX_GRAD_PER_GAMMA`，`tests/test_beta.py` 的常量守卫只守 C 侧。

数学上两条界对称（`∂logit/∂C = β·c_i`，`∂logit/∂c_i = β·C`，在单位球上范数同为 `β ≤ 32`），故无算法冲突——缺的只是把 c_i 侧同样形式化对账。审计建议的「4 文件」范围在当前 HEAD 已不够：加一个公开符号会牵动 `decompmoe-skeleton` `req-1` 的三个**规范性**公开面计数（去重 union `76 → 77`、未去重 per-module sum `77 → 78`、包级 `__all__` `79 → 80`）及三处引用该计数的测试 / 注释 / 脚本。

## What Changes

- `decompmoe-skeleton` `req-1`：三个公开面计数随新公开符号 bump（`76 → 77` / `77 → 78` / `79 → 80`）；去重规则与「唯一碰撞是 `flops_per_token`」不变。
- `decompmoe-skeleton` `req-5`：SHALL export 清单加入 `MAX_GRAD_PER_CI: Final[float] = 32.0`，并新增一条 c_i 侧梯度上界 Scenario。
- `decompmoe-skeleton` `req-20`：同类 export 清单加入 `MAX_GRAD_PER_CI: Final[float] = 32.0`（c_i 侧孪生常量）。
- `src/decompmoe/beta.py`：新增 `MAX_GRAD_PER_CI: Final[float] = 32.0`（`__all__` 加入）；docstring 的梯度界清单补 `‖∂logit/∂c_i‖₂ ≤ β_max = 32`。
- `src/decompmoe/__init__.py`：再导出 `MAX_GRAD_PER_CI`（import + 包级 `__all__`）；docstring 的公开面计数 `76/79 → 77/80`。
- `src/decompmoe/metrics.py`：`_UR_WINDOW_STEPS` 私有的依据注释计数 `76/77 → 77/78`。
- `scripts/recompute_docstring_numbers.py`：claim 8 三个计数字面量 `76/77/79 → 77/78/80`。
- 测试：`tests/test_beta.py` 新增常量与 c_i 侧梯度上界守卫（`test_max_grad_per_ci_is_the_centroid_side_twin_of_max_grad_per_c`，并在 `test_constants_exported` 补 `MAX_GRAD_PER_CI`）；`tests/test_a3_contract_alignment.py` 与 `tests/test_metrics_docstring_union_count.py` 的计数字面量 / 测试名 / 文案同步 bump。

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

- `decompmoe-skeleton`: req-1, req-5, req-20

## Impact

- **Affected**：`openspec/specs/decompmoe-skeleton/spec.md`；`src/decompmoe/{beta,__init__,metrics}.py`；`scripts/recompute_docstring_numbers.py`；`tests/test_beta.py`、`tests/test_a3_contract_alignment.py`、`tests/test_metrics_docstring_union_count.py`
- **Not affected**：`wayfinder` req-7 正文已同时写明两侧 bound（`openspec/specs/wayfinder/spec.md:145`），无需改动；无行为变化（新增一个 `Final[float]` 常量与再导出）
- **Evidence**：`.pi/loop/runs/2026-12-24-spec-math-audit-A-4.md`；`.audit/spec-math-audit/lists/opsx-changes.md` A-4 桶 A-S13
- **Risk**：公开面计数是硬契约（`req-1`），bump 必须同步测试与注释，否则 `test_a3_contract_alignment` / `test_metrics_docstring_union_count` 报红；先例见归档 change `2026-10-04-phase2-gamma-reset-ramp-closure`（`75→76 / 76→77 / 78→79`）