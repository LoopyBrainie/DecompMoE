# src

## Overview

`src/` 是 DecompMoE 的 Python 源码根目录（`pyproject.toml` 通过 `pythonpath = ["src"]` 使包可直接导入，无需 editable install）。该目录本身没有直接源码文件，只承载唯一的包目录 `decompmoe/`，后者提供 DecompMoE 的形式化骨架：Protocol 契约、冻结 MVP 超参数与纯函数数学原语（formalize-only，不含可执行训练/推理路径）。

`src/` 下除 `decompmoe/` 外仅有构建/工具缓存目录（`decompmoe/__pycache__/`、`decompmoe/.ruff_cache/`），不构成代码目录，不生成合同。

## Subdirectories & Boundaries

- [decompmoe](./decompmoe/README.md)：Python 包 `decompmoe` 的组件合同（Peanut）。含 13 个子模块：`beta`（逆温度与梯度上界）、`config`（冻结 `MVPConfig` 与参数量/FLOPs 估算）、`contracts`（`GeometricRouter` / `TerritoryHolder` / `BlockAdapter` Protocol 存根）、`distance`（`squared_chord` / `logit`）、`experts`（`SwiGLUExpert` / `ExpertPool`）、`extraction`（`extract_C` / `Phase` / `CentroidDriver` / `territory_seeding`）、`gating`（`topk_mask_with_neg_inf` / `local_softmax`）、`loss`（`LossParts` / `compute_L_sep` / `L_total`）、`metrics`（8 项几何指标）、`safeguards`（数值防护与复活）、`schedule`（5 阶段调度与 β 参数化）、`sphere`（球面归一与 Voronoi 角）、`viz`（6 模块可视化 Protocol 存根）；包级公开面为 `__all__` 中的 80 个符号。
