# Tasks

## 1. 规格 delta（A4-01 + A4-02 + A4-03）

- [x] 1.1 将 `openspec/changes/specify-expert-lifecycle-and-precision/specs/wayfinder/spec.md` 的 MODIFIED Requirements 同步到 live spec：
  - `req-5`/`req-7`/`req-8`/`req-12`/`req-18`（FP32 路由链帧、`W_proj` BF16 存储口径、FP32 归约）
  - `req-24`（Phase 3 复活槽位非饱和梯度例外）
  - `req-9`/`req-21`（`std=0.02` 初始化、深度缩放 deferral、`σ_e²` 协议定义）
  - `req-13`/`req-14`/`req-28`/`req-32`（复活权重 `std=10⁻⁴`、operational `β^eff` 双槽写回 + Phase 2 γ 反解 + 冻结不阻断硬写、AdamW state 清除、BF16-only AMP / no GradScaler、`resurrect_expert` 签名不变 hand-off）
- [x] 1.2 将 `openspec/changes/specify-expert-lifecycle-and-precision/specs/decompmoe-skeleton/spec.md` 的 MODIFIED Requirements 同步到 live spec：
  - `req-7`/`req-9`/`req-12`/`req-19`/`req-20`（FP32 路由链帧、FP32 local_softmax all-`-inf` 有限 0、BF16-only AMP no scaler、primitive-level per-dtype 界不授权降低路由精度）
  - `req-10`（`std=0.02` 初始化、深度缩放 deferral）
- [x] 1.3 每个 formalize-only MUST 附 `**Hand-off note**`；不新增 Requirement、不改 ticket。

## 2. 代码文档同步（仅 docstring/注释，不改行为、不加 public symbol）

- [x] 2.1 `src/decompmoe/experts.py`：`SwiGLUExpert` docstring 写明 `W_g/W_u/W_d` 独立 `N(0, 0.02²)` 初始化与深度缩放 deferral。
- [x] 2.2 `src/decompmoe/safeguards.py`：`apply_resurrection_beta_decay`/`resurrect_expert` 模块与函数 docstring 写明 Phase 2 operational `β^eff` 传参约定、wrapper 返回双槽 pre-floor `0.85·β^eff_{j*}`；下游 hand-off 做 `max(1.0, ·)` + γ 反解、权重 `std=10⁻⁴` 同步、AdamW state 清除 hand-off、`resurrect_expert` 签名不变。
- [x] 2.3 `src/decompmoe/extraction.py`/`gating.py`/`loss.py`：docstring 写明路由链 FP32 调用帧（原语保持 dtype-transparent）、`W_proj` BF16 为推理/存储口径、`local_softmax` FP32 all-`-inf` 有限零、`L_total` FP32。

## 3. 测试（TDD；数学约束协议 `CLAUDE.md` §6 第 8 条）

- [x] 3.1 新增 `tests/test_expert_lifecycle_and_precision_contract.py`（含样本方差/σ_e² 数值 witness、state-dict oracle、真实 beta/schedule/resurrect_expert 往返）：
  - `std=10⁻⁴` 权重微扰方差关系 `(1e-4)**2 == pytest.approx(1e-8, abs=1e-20)` + spec 文本三矩阵同规则；
  - operational β 写回往返闭式（`τ=max(1,0.85·β^eff)` → `γ=logit((τ−0.1)/31.9)` → `Clamp(0.1+31.9σ(γ),1,4)` 对 `τ` `abs=1e-6`，双槽同值；真实 beta/schedule/resurrect_expert 调用）；
  - `resurrect_expert` 签名/默认值/返回形状不变；
  - 模拟 AdamW state：`experts[i]` 三权重键删除（含 step）、`gamma` 仅 `[i]`/`[j*]` 的 `exp_avg`/`exp_avg_sq` 置零、Phase2 无 gamma state no-op、其他键不变；
  - `SwiGLUExpert(MVPConfig())` 固定 seed 三矩阵 `.std() == pytest.approx(0.02, abs=2e-4)`、均值 `abs=2e-4`；
  - FP32 `local_softmax` all-`-inf` = finite zeros；FP32 `spherical_l2_normalize` d_c=16 residual ≤3e-7 vs BF16 >3e-7；
  - `nan_ladder(1)`/`(3)`/`(10)` 既有闭式 sanity；
  - live spec 文本守卫（FP32 frame / `autocast(enabled=False)` / BF16-only / no GradScaler / FP16 unsupported / `σ_e²` 定义 / `W_proj` 存储口径 / `std=0.02` / 权重 `std=10⁻⁴` / 双槽写回 / AdamW state / `resurrect_expert` 签名不变）。
- [x] 3.2 `tests/test_expert_lifecycle_and_precision_contract.py` 覆盖初始化分布统计守卫与 FP32 all-`-inf` finite zeros；更新 `tests/test_sphere.py::test_ct_decode_footprint_is_dtype_dependent` 注释为「生产路由链须 FP32；原语 dtype-transparent」；更新 `tests/test_gating.py` 过时注释指向新守卫。
- [x] 3.3 运行 `uv run pytest tests/test_expert_lifecycle_and_precision_contract.py tests/test_experts.py tests/test_safeguards.py tests/test_sphere.py tests/test_gating.py tests/test_loss.py` 并记录输出。

## 4. 门禁与收尾

- [x] 4.1 `uv run python scripts/run_gates.py --change specify-expert-lifecycle-and-precision` → 必须 `exit 0`（exit 1 报红；exit 2 = GATE RESULT INVALID）。
- [x] 4.2 Step 5 派发 `@Python-reviewer`（brief 渲染过 `verify-brief --kind review`）；Step 6 逐条修本轮相关 findings。
- [ ] 4.3 anchor 协议（`req-gov-10`）：写账本 → archive → 比对 → 手术式补回被吞 anchor → 复测；禁止重跑 archive 修 anchor。归档名：`2026-12-27-specify-expert-lifecycle-and-precision`。
- [ ] 4.4 post-archive 独立复核：`std=0.02` 实测、`σ_e²` 定义文本、operational γ 往返、`10⁻⁴` 方差、FP32 residual、all-`-inf` local_softmax、`W_proj` 64.25 KiB 与 FP32 计算口径、`resurrect_expert` 签名。
- [ ] 4.5 台账 `.audit/spec-code-readiness-2026-12-24/LEDGER.md` §7 追加 A4-01/A4-02/A4-03（`FIXED_BY_COMMIT`）；commit（显式路径，测试 `uv run pytest`）；`merge-snapshot`/`merge-check`/`git -C 主仓库 merge --ff-only`/`merge-verify`；`loopctl close --commit <dev sha> --archived-change 2026-12-27-specify-expert-lifecycle-and-precision --gate-exit 0 --disposition OPENSPEC_CHANGE`；不 push。
- [ ] 4.6 inbox：A-4 桶 Q-C4-1~8 已移入 `## 已落地`（保留用户四条修正原文）；用户 loop.md 固化指示已落地 §9 并记录（本轮已在对话处理）。
