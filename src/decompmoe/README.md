# decompmoe（DecompMoE 形式化骨架包）

## Overview

`decompmoe` 是 DecompMoE（Decomposed Mixture of Experts，文档别名 GeoMoE）的 Python 形式化骨架包，对应 `openspec/specs/wayfinder/spec.md` 与 `openspec/specs/decompmoe-skeleton/spec.md` 的数学与算法契约。包内只提供类型契约（`typing.Protocol`）、冻结的 4070 8 GB MVP 超参数、以及纯函数/原语级的数学实现；它是 formalize-only 目的地，不包含可执行的完整 forward/backward 训练或推理路径（见 `__init__.py`、`contracts.py` 模块文档）。

包由 13 个子模块组成：`beta`、`config`、`contracts`、`distance`、`experts`、`extraction`、`gating`、`loss`、`metrics`、`safeguards`、`schedule`、`sphere`、`viz`。`__init__.py` 把 13 个子模块的 `__all__` 去重合并为 77 个公开名，再加 `__version__`、`__canonical_name__`、`__alias__` 3 个 dunder，共 80 个公开符号；其中 `flops_per_token` 同时在 `config` 与 `metrics` 中声明，`__init__.py` 显式把它重绑到 `config.flops_per_token`（canonical）。

本目录没有子目录合同；仅含 `__pycache__/` 与 `.ruff_cache/`（构建缓存，非源码）。

## Interface

### 包级公开面（`__init__.py`）

- 元信息：`__version__ = "0.1.0"`、`__canonical_name__ = "DecompMoE"`、`__alias__ = "GeoMoE"`。
- 公开符号集合：`__all__` 固定为 80 个名字（子模块 `__all__` 去重并集 77 + 3 dunder）。
- `flops_per_token(cfg, arch="MOE")`：显式重绑为 `config.flops_per_token`（`metrics.flops_per_token` 是 passthrough 镜像）。

### `beta.py` — 逆温度与梯度上界

- 常量：`BETA_MIN = 0.1`、`BETA_MAX = 32.0`、`MAX_GRAD_PER_C = 32.0`、`MAX_GRAD_PER_CI = 32.0`、`MAX_GRAD_PER_GAMMA = 15.95`（`0.25 · 2 · 31.9`）、`MAX_GRAD_PER_GAMMA_PHASE4 = 15.5`（`7.75 · 2`）。
- `inverse_temperature(gamma)`：返回 `β = BETA_MIN + (BETA_MAX - BETA_MIN) · σ(gamma)`，对 `gamma` 可微。
- `phase4_inverse_temperature(gamma_p)`：返回 `1 + 31 · σ(γ')`，Phase 4 操作域 `[1, 32]` 参数化。
- 私有常量 `SIGMA_PRIME_AT_ZERO = 0.25`、`ANTIPODAL_INNER_EXTREME = 2.0`、`_MAX_GRAD_BETA_PHASE4_INTERNAL = 7.75` 不在 `__all__` 中。

### `config.py` — 冻结 MVP 配置与参数量估算

- `MVPConfig`：`@dataclasses.dataclass(frozen=True)`，几何常量字段为 `d_model=1024`、`N_e=16`、`k=2`、`d_ffn=2048`、`L=4`、`d_ffn_dense=4096`、`d_c=16`、`H_kv=8`、`d_k=128`、`beta_initial=1.035`、`vocab_size=32000`。
- `compute_total_and_active(cfg) -> tuple[int, int]`：`total = vocab·d_model + L·(attn + N_e·expert + router)`，`active = vocab·d_model + L·(attn + k·expert + router)`；`MVPConfig()` 下为 `(452_329_984, 100_008_448)`。
- `flops_per_token(cfg, arch="MOE") -> int`：`ArchKind = Literal["MOE", "DENSE"]`；未知 `arch` 抛 `ValueError`；MoE 与 Dense 在 MVP 下每 token FLOPs 相等（`L × (4·2·d_model² + k·3·2·d_model·d_ffn)` vs `d_ffn_dense`）。

### `contracts.py` — 路由链 Protocol 存根

- `GeometricRouter`（`@runtime_checkable` Protocol）：`extract_C(K, V)`、`gating_logits(C)`、`route(x, logits)`；仅签名，无函数体。
- `TerritoryHolder`：`territory_volume()`、`active_territories()`、`coverage_balance_loss()`。
- `BlockAdapter`：`forward_residual(x, K, V)`（Post-FFN 挂载点）。

### `distance.py` — 平方弦距离与 logit

- `squared_chord(C, c_i)`：`1 − Cᵀc_i`。
- `logit(C, c_i, beta)`：`beta · (Cᵀc_i − 1)`；`c_i` 可为 `(d_c,)` 或 `(N_e, d_c)`，后者返回 `(..., N_e)`。

### `experts.py` — SwiGLU 专家与专家池

- `SwiGLUExpert(cfg)`：`nn.Module`，参数 `W_g` `(d_ffn, d_model)`、`W_u` `(d_ffn, d_model)`、`W_d` `(d_model, d_ffn)`，`normal_(std=0.02)` 初始化；`forward(x) = (SiLU(x @ W_g.T) ⊙ (x @ W_u.T)) @ W_d.T`。
- `ExpertPool(cfg)`：`nn.Module`，`experts: nn.ModuleList[SwiGLUExpert]` 共 `N_e` 个，无 shared expert 槽位；实现 `__len__`。

### `extraction.py` — C 提取与质心生命周期

- `extract_C(K, V, proj_W_K, proj_W_V, proj_b, *, H_kv, d_c, eps=1e-6)`：4 步流水线（逐头投影 → 逐头球面归一 → 跨头均值 → 最终球面归一）。
- `Phase(IntEnum)`：`SEEDING=0`、`EMA_090=1`、`EMA_095=2`、`EMA_099=3`、`PROJECTED_SGD=4`。
- `CentroidDriver(phase).step(centroids, X, mask, *, grad=None, eta=1e-2)`：`mask` 为必填位置参数；按 `Phase` 执行 EMA 更新或 Phase 4 投影 SGD/L2 retraction。
- `territory_seeding(C_batch, N_e, *, d_c)`：Phase 0 球面 K-Means 占位契约，恒抛 `NotImplementedError`。

### `gating.py` — 稀疏掩码与局部 softmax

- `topk_mask_with_neg_inf(logits, k)`：保留每行 top-k，其余填 `-inf`。
- `local_softmax(masked_logits)`：在非 `-inf` 项上做 softmax，`Σ p_i = 1`，被掩码项为 0。

### `loss.py` — 总损失组合

- 常量：`ALPHA = 0.01`、`LAMBDA_MAX = 0.001`；私有 `_LAMBDA_RAMP_FRACTION = 0.20`。
- `LossParts`：dataclass，字段 `L_CE`、`L_lb_raw`、`L_sep_raw`、`L_lb`、`L_sep`、`L_total`。
- `compute_L_sep(c_centroids)`：`(‖CᵀC‖_F² − N_e) / (N_e·(N_e−1))`；要求 2-D 且 `N_e >= 2`，否则 `ValueError`。
- `L_total(task_logits, targets, f_per_expert, p_per_expert, c_centroids, phase, step, *, cfg=None, total_steps=100_000) -> LossParts`：`L_CE + α·L_lb + λ(t)·L_sep`；`L_lb = N_e · Σ_i f_i.detach() · P_i`，`P_i` 取 leading 轴均值；`λ(t)` 在 phase 0–3 为 0，phase 4 前 20% 余弦爬升至 `LAMBDA_MAX` 后保持。

### `metrics.py` — 8 项几何指标

- 常量：`REALTIME = frozenset({"L_sep", "R_H", "S_load", "UR"})`、`OFFLINE = frozenset({"SP", "D_chord", "MCI", "CG"})`。
- `L_sep(c_centroids)`：转发 `loss.compute_L_sep`。
- `R_H(p)`：`−Σ p_i log p_i / log(N_e)`，`0·log 0 = 0`，`n < 2` 抛 `ValueError`。
- `S_load(f_per_expert)`：`N_e · max_i f_i`（沿最后一轴）。
- `UR(f_per_expert_history)`：最近 100 步（`_UR_WINDOW_STEPS`，私有）内有正频率的专家比例；接受 list 或 1-D `(N_e,)` / 2-D `(T, N_e)`，0-dim 或 `ndim >= 3` 抛 `ValueError`。
- `SP(centroids, assignments, signatures)`：逐专家纯度均值，跳过空专家，全体空时返回 `NaN`；形状/秩不合法抛 `ValueError`。
- `D_chord(c_centroids)`：不同质心对的平均球面弦距 `√(2·(1 − cᵢᵀcⱼ))`；`N_e < 2` 返回 `NaN`。
- `MCI(token_signatures)`：`1 / (d_c · Σ λ̃_j²)`，要求浮点 2-D 输入，否则 `TypeError`/`ValueError`。
- `CG(grad)`：`‖g‖₂`，要求浮点 `torch.Tensor`，否则 `TypeError`；空张量返回 0 标量。
- `flops_per_token(cfg, arch="MOE")`：镜像 `config.flops_per_token`；`ArchKind = Literal["MOE", "DENSE"]`。

### `safeguards.py` — 数值防护

- 常量：`STEP_ORDER = ("backward", "clip_grad_norm", "optimizer_step", "centroid_driver_step")`、`BETA_SATURATION_WARN = 30.4`、`BETA_SATURATION_HALVE = 28.8`、`DEAD_EXPERT_CONSEC_STEPS = 200`、`RESURRECTION_RATE_LIMIT_STEPS = 1000`、`LOSS_SPIKE_RATIO = 2.5`、`LOSS_SPIKE_LR_SCALE = 0.8`；私有 `RESURRECTION_BETA_DECAY = 0.85`。
- `clip_global_grad_norm_(params, max_norm=1.0) -> float`：原地裁剪全局梯度范数并返回裁剪前范数。
- `nan_ladder(consecutive_nan) -> tuple[NaNAction, float, bool]`：`>=1` skip、`>=3` div_lr_10、`>=10` halt。
- `should_resurrect(f_history, current_step, last_resurrection_step, *, N_e, consec=200, rate_limit_steps=1000, threshold=None) -> set[int]`：默认阈值 `1/(2·N_e)`；`Δ < rate_limit_steps` 返回空集，否则返回全部连续 `consec` 步低于阈值的专家。
- `resurrection_perturb_distribution(f_per_expert, target_idx, eps_std=0.05, *, dim=None)`：返回单专家 `(dim,)` 高斯扰动；`dim=None` 抛 `TypeError`，`ndim < 1` 抛 `ValueError`。
- `apply_resurrection_beta_decay(β_per_expert, j_star, i)`：返回新张量，`β_i` 与 `β_{j*}` 同置为 `0.85 · β_{j*}`（先读后写）。
- `resurrect_expert(i, j_star, β_per_expert, c_centroids, cfg, *, eps_std=0.05) -> tuple[Tensor, Tensor]`：单事件 API，返回 `(c_perturbed, β_per_expert_new)`；`i == j_star` 抛 `ValueError`，索引越界抛 `IndexError`，`cfg` 非 `MVPConfig` 抛 `TypeError`，`β` 尾轴不等于 `cfg.N_e` 或 `c_centroids.shape != (cfg.N_e, cfg.d_c)` 抛 `ValueError`。
- `beta_saturation_warning(β_per_expert) -> bool`：任一 `β_i > 30.4`。
- `beta_saturation_global_halve(β_per_expert) -> bool`：超过半数 `β_i > 28.8`。
- `loss_spike_defense(L_task, L_task_ema, phase, ratio=2.5) -> bool`：`phase >= 3` 且 `L_task > ratio · L_task_ema`。

### `schedule.py` — 5 阶段调度与混合触发

- `phase_boundaries(total_steps=100_000) -> tuple[int, ...]`：按占比 `(0.01, 0.05, 0.20, 0.30, 0.44)` 的累积切点；100K 下为 `(1K, 6K, 26K, 56K, 100K)`。
- `phase_id(step, total_steps=100_000) -> int`：返回阶段 id（0..4）。
- `phase_step_frozen_names(phase) -> set[str]`：梯度通道冻结名后缀；phase 1 为 `{"c_i", "gamma", "proj_W_K", "proj_W_V", "proj_b"}`，phase 2 为 `{"c_i", "gamma"}`，phase 3 为 `{"c_i"}`，其余为空集。
- `phase_beta_box(phase) -> tuple[float, float]`：phase 2 为 `(1.0, 4.0)`，phase 3 为 `(4.0, 16.0)`，其余 `(1.0, 32.0)`。
- `phase_beta_max(phase, step, total_steps=100_000) -> float`：phase 2/3 在各自窗口内线性爬升，其余返回静态 box hi。
- `gamma_reset_for_phase2() -> float`：恒返回 `0.0`。
- `gamma_reset_for_phase4(beta_p3=16.0) -> float`：返回 `ln(β−1) − ln(32−β)`；域为 `(1, 32)`，域外抛 `ValueError`。
- `beta_effective(gamma_p, phase, step, total_steps=100_000) -> Tensor`：非可微 schedule 层标量 oracle；phase 1 固定 1.0，phase 2–3 clamp 到 `[1.0, phase_beta_max]`，phase 4 为 `1 + 31·σ(γ')`，未知 phase 抛 `ValueError`。
- `should_reset_adam(prev_phase, next_phase) -> bool`：仅 `3 → 4` 为真。
- `advisory_signals(*, R_H, S_load, R_beta_sat, L_sep_WB) -> dict[str, float]`：只读透传字典。

### `sphere.py` — 球面归一与 Voronoi 自洽角

- 常量：`VORONOI_AREA_SAMPLES = 1_000_000`、`VORONOI_AREA_SEED = 20260929`。
- `spherical_l2_normalize(z, eps=1e-6)`：沿最后一维返回 `z / max(‖z‖₂, eps)`。
- `canonical_voronoi_angle(num_experts, signature_dim) -> float`：解 `½·I_{sin²θ}((d_c−1)/2, 1/2) = 1/N_e` 的闭式 Voronoi 半角（二分法，无硬编码表）；`num_experts < 2` 或 `signature_dim < 2` 抛 `ValueError`。
- `voronoi_angle(centroids) -> float`：已实现球面 Voronoi 的离线测量层，返回 `mean_i G⁻¹(A_i)`；要求 2-D、`N_e >= 2`、`d_c >= 2` 且每行单位范数（容差 `1e-6`），否则 `ValueError`。

### `viz.py` — 6 模块可视化 Protocol 存根

- `PCA3D`（`camera_angles = (25.0, 135.0)`、`render(centroids, *, camera_angles=(25.0, 135.0))`）、`DcHeatmap.render(d_c_matrix)`、`Voronoi2D.render(centroids_2d, betas)`、`TrajectoryAnimation.render(frames, W_PCA)`、`TensorBoardDashboard.write(scalars, step)`、`PlantUMLDiagram.render(components)`。
- 模块级常量 `IMPLEMENTATION_STACK`（`frozenset({"matplotlib", "scikit-learn", "scipy", "imageio", "tensorboard", "plantuml"})`）存在但不在 `__all__` 中。

## Invariants

- **formalize-only**：包内不存在可执行的完整 forward/backward 调用链；`contracts.py` 与 `viz.py` 的 Protocol 仅有签名，无函数体（`contracts.py`、`viz.py`、`__init__.py` 模块文档）。
- **导入无副作用**：`config.py`、`extraction.py`、`sphere.py` 的模块级不调用 torch device、不注册 autograd 状态、不维护全局注册表；`extraction.py` 不导入 `torch.utils.cpp_extension` 或 `triton`。
- **公开面锁定**：`__init__.__all__` 恰为 80 个符号（77 个去重模块导出 + 3 dunder）；`config.flops_per_token` 是 canonical 绑定，不被 `metrics` 的镜像覆盖（`__init__.py`）。
- **冻结配置**：`MVPConfig` 为 `frozen=True` dataclass，构造后修改抛 `dataclasses.FrozenInstanceError`（`config.py`）。
- **路由契约边界**：`GeometricRouter` 不暴露 `kv_cache_c`；其任何方法都不接受名为 `w_i` 的参数；`distance.logit` 同样不含 `w_i`（`contracts.py`、`distance.py`）。
- **`C_t` 球面归一**：`extract_C` 的第 2、4 步以及 `CentroidDriver` 的 EMA/Phase 4 分支都做 L2 归一，使 `C_t ∈ S^{d_c−1}`（`extraction.py`、`sphere.py`）。
- **`extract_C` 无状态且完全可微**：不保留调用间状态，也不对 `K`/`V` 调用 `.detach()`；梯度隔离发生在 `BlockAdapter.forward_residual(x, K, V)` 入口（`extraction.py`、`contracts.py`）。
- **`extract_C` 帧约定**：`K` 在训练、Prefill、Decode 中都是 post-RoPE key（与 KV Cache 中存储的值相同）；生产调用方须把 `K`、`V`、投影参数提升到 float32 并关闭 autocast（`extraction.py`）。
- **稀疏门控语义**：`topk_mask_with_neg_inf` 用 `-inf` 而非大负有限值掩码；`local_softmax` 对全掩码行返回有限的零分布而非 `NaN`；gating 调用方须在 float32 帧运行，FP16 gating 不受支持（`gating.py`）。
- **唯一前向公式**：`m = Norm(h)`、`x_out = h + Σ_{i ∈ I_k} p_i · Expert_i(m)`；空分片（无 token 分配）不调度（`gating.py`、`contracts.py`）。
- **质心生命周期**：`Phase` 取值 0–4；`CentroidDriver.step` 的 `mask` 必填（缺省/`None` 抛 `TypeError`）；`n_i = 0` 的空单元必须逐元素保持上一质心（EMA 分支显式返回 `centroids` 行）；候选范数 `< 1e-9` 时保留旧质心以避免除零；Phase 4 有 `grad` 时执行 `c_i ← normalize(c_i − eta·grad_i)`（`extraction.py`）。
- **Phase 0 占位**：`territory_seeding` 恒抛 `NotImplementedError`，将球面 K-Means 推迟给训练期调用方（`extraction.py`）。
- **损失契约**：`α = 0.01`、`λ_max = 0.001`；`L_lb` 的梯度只经 `P_i` 流动，`f_i` 被 `detach()`；`λ(t)` 在 phase 0–3 恒为 0，phase 4 前 20% 窗口余弦爬升至 `LAMBDA_MAX`；跨层聚合必须是算术均值 `(1/L) Σ` 而非求和；`L_CE`/`L_lb`/`L_sep` 需 float32 帧（`loss.py`）。
- **指标契约**：`R_H ∈ [0, 1]`（`n >= 2`）；`SP` 全空专家时为 `NaN`（不得当作 0）；`D_chord` 在 `N_e < 2` 时为 `NaN`；`UR` 前导轴为时间轴且仅接受 1-D/2-D，`ndim >= 3` 拒绝；`MCI` 要求浮点 2-D；`CG` 要求浮点 Tensor（`metrics.py`）。
- **数值防护**：`STEP_ORDER` 固定四步顺序；梯度累积时 `backward` 覆盖全部微批，而 `clip_grad_norm`、`optimizer.step()`、`CentroidDriver.step()`、EMA 更新每个优化器步执行一次；复活是单事件原子接口，克隆源必须为供体 `j_star` 且扰动后归一；`i != j_star`；复活 β 衰减系数 0.85；仅支持 BF16 AMP（无 GradScaler），路由链张量为 FP32（`safeguards.py`）。
- **调度契约**：100K 步相位切点 `(1K, 6K, 26K, 56K, 100K)`；`phase_step_frozen_names` 只做精确叶名匹配（禁止子串匹配）；`gamma_reset_for_phase4` 定义域 `(1, 32)`；`beta_effective` 为非可微标量 oracle（返回 leaf，`requires_grad=False`）；`should_reset_adam` 仅在 `3 → 4` 为真且只重置 `gamma` 的 AdamW 状态（`schedule.py`）。
- **球面与 Voronoi**：`spherical_l2_normalize` 分母为 `max(‖z‖₂, eps)`（默认 `eps = 1e-6`），输出范数 `≤ 1`，`z = 0` 返回零向量；`canonical_voronoi_angle` 对任意输入二分求解、无硬编码表；`voronoi_angle` 要求每行质心单位范数（偏差超过 `1e-6` 则拒绝），并以固定种子 `VORONOI_AREA_SEED` 采样 `VORONOI_AREA_SAMPLES = 1_000_000` 个探针（`sphere.py`）。
- **梯度和上界**：`β ∈ (BETA_MIN, BETA_MAX)`，`MAX_GRAD_PER_C = MAX_GRAD_PER_CI = 32`，`MAX_GRAD_PER_GAMMA = 15.95`，`MAX_GRAD_PER_GAMMA_PHASE4 = 15.5`（`beta.py`）。

## Side Effects

- 绝大多数 API 是纯函数或返回新张量：`logit`、`squared_chord`、`extract_C`、`topk_mask_with_neg_inf`、`local_softmax`、`L_total`、全部指标函数、`schedule` 与 `sphere` 的公开函数都不修改输入。
- `clip_global_grad_norm_(params, max_norm=1.0)` 会通过 `torch.nn.utils.clip_grad_norm_` **原地**修改 `params` 上的 `.grad`，并返回裁剪前全局范数（`safeguards.py`）。
- `resurrection_perturb_distribution` 调用无显式 generator 的 `torch.randn`，会消耗对应 device 的全局 RNG 状态；输出继承 `f_per_expert` 的 device 与 dtype（`safeguards.py`）。
- `voronoi_angle` 构造绑定在 `centroids.device` 上的独立 `torch.Generator`（种子 `VORONOI_AREA_SEED`），不消耗全局 RNG；它会分配 `1,000,000 × d_c` 的探针张量并在 `centroids.device` 上计算，属于离线测量（`sphere.py`）。
- `metrics.py` 的私有 `_LOG_CACHE` 是模块级可变 dict，首次调用 `R_H` 时按 `n` 缓存 `log(n)`（进程内全局缓存状态）。
- `resurrect_expert` 在函数内局部导入 `MVPConfig`（避免循环依赖），返回新的 `(c_perturbed, β_per_expert_new)` 张量，不修改输入（`safeguards.py`）。
- `apply_resurrection_beta_decay` 对输入 `clone()` 后写入并返回，不修改原张量（`safeguards.py`）。
- 包内无磁盘读写、无网络调用、无线程/进程、无锁、无 `print` 或日志输出；`viz.py` 的 Protocol 仅是接口存根，不触发渲染或 TensorBoard/PlantUML 写出。

## Verification

- Run: `uv run pytest`
- 单文件/单函数示例：`uv run pytest tests/test_sphere.py::test_betainc_error_uniform_toward_one`。
