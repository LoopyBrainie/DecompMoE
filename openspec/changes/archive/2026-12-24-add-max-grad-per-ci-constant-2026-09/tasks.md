## 1. Delta spec（decompmoe-skeleton）

- [x] 1.1 `req-1`：三个公开面计数 bump `76 → 77` / `77 → 78` / `79 → 80`（正文 + Scenario），去重规则与唯一碰撞叙述不动
- [x] 1.2 `req-5`：SHALL export 清单加入 `MAX_GRAD_PER_CI: Final[float] = 32.0`；新增 Scenario「Gradient bound on ∂logit/∂c_i」
- [x] 1.3 `req-20`：SHALL export 清单加入 `MAX_GRAD_PER_CI: Final[float] = 32.0`（centroid 侧孪生）

## 2. 实现（src）

- [x] 2.1 `src/decompmoe/beta.py`：新增 `MAX_GRAD_PER_CI: Final[float] = 32.0`（紧邻 `MAX_GRAD_PER_C`，注释写明 `∂logit/∂c_i = β·C`）；`__all__` 加入；模块 docstring 梯度界清单补 `‖∂logit/∂c_i‖₂ ≤ β_max = 32`
- [x] 2.2 `src/decompmoe/__init__.py`：import `MAX_GRAD_PER_CI`、包级 `__all__` 加入、docstring 计数 `76/79 → 77/80`
- [x] 2.3 `src/decompmoe/metrics.py`：`_UR_WINDOW_STEPS` 私有注释计数 `76/77 → 77/78`

## 3. 测试与脚本

- [x] 3.1 `tests/test_beta.py`：新增 `test_max_grad_per_ci_is_the_centroid_side_twin_of_max_grad_per_c`（常量 `== 32.0`、`== MAX_GRAD_PER_C`、`== BETA_MAX`、包级再导出、c_i 侧 autograd `‖∂logit/∂c_i‖₂ ≈ 32`）；`test_constants_exported` 补 `MAX_GRAD_PER_CI`
- [x] 3.2 `tests/test_a3_contract_alignment.py`：5 条计数断言与 docstring `76/77/79 → 77/78/80`
- [x] 3.3 `tests/test_metrics_docstring_union_count.py`：`_UNION_SIZE/_UNDEDUPLICATED_SUM/_PACKAGE_ALL_SIZE → 77/78/80`，测试名与 docstring 同步
- [x] 3.4 `scripts/recompute_docstring_numbers.py`：claim 8 三个字面量 `→ 77/78/80`
- [x] 3.5 `uv run pytest tests/test_beta.py tests/test_a3_contract_alignment.py tests/test_metrics_docstring_union_count.py tests/test_sphere_docstring_numeric_recompute.py -q` 全绿

## 4. 门禁与收尾

- [x] 4.1 `uv run python scripts/run_gates.py --change add-max-grad-per-ci-constant-2026-09` exit 0
- [x] 4.2 归档（anchor 账本 → 归档 → 比对）；post-archive 复算公开面三计数
- [x] 4.3 commit + `--ff-only` 合并 dev + `loopctl close`（A-4 桶本轮两 change，第二个 change 之后统一 `close`）