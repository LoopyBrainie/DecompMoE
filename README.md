# DecompMoE Blueprint

## System Overview

DecompMoE（Decomposed Mixture of Experts，文档别名 GeoMoE）是一个 **formalize-only** 的仓库：
以 OpenSpec 三份 capability spec（`openspec/specs/wayfinder`、`decompmoe-skeleton`、`governance`）
为唯一真相源，在 `src/decompmoe/` 提供 Decoder-Only Llama + Post-FFN 几何路由的形式化 Python
骨架（类型 Protocol 存根、冻结的 4070 8 GB MVP 超参数、纯函数数学原语），在 `scripts/` 提供
门禁与审计脚本，在 `tests/` 提供原理级数值闭式守护。仓库不包含可执行的完整 forward/backward
训练或推理路径（`CLAUDE.md` §7、§9）。

根目录 `pyproject.toml` 声明 `pythonpath = ["src"]`、`testpaths = ["tests"]`，并在
`[dependency-groups].dev` 中固定 `pytest==9.1.1` 与 `mpmath==1.3.0`。

## Subdirectories & System Boundaries

- [src](./src/README.md)：Python 源码根，唯一子目录 `decompmoe/` 提供形式化骨架包（`__all__` 80 个公开符号：Protocol 契约、冻结 `MVPConfig` 与纯数学原语）。
- [scripts](./scripts/README.md)：门禁与审计脚本目录；`run_gates.py` 为唯一门禁入口，按 glob `scripts/lint_*.py` 自动发现 11 个 lint，另有共享检测器（`pointer_scan.py`、`ticket_drift.py`）与复测工具；不参与 `src/decompmoe` 运行时调用路径。
- [tests](./tests/README.md)：pytest 测试套件（43 个 `test_*.py`），覆盖数值/接口契约、历史 change 裁决契约守卫、spec 文本与数值守卫、lint 与门禁基础设施测试。
- [wayfinder](./wayfinder/README.md)：Wayfinder 决策记录（`map.md` + 23 份已关闭 ticket，`research/` 为空目录）；参考性、非约束性，不替代 OpenSpec spec。
- [docs](./docs/README.md)：仓库文档与流程模板（`templates/post-review-remediation.md`）。
- `openspec/`：OpenSpec 真相源（`specs/{wayfinder,decompmoe-skeleton,governance}/spec.md` 与 `changes/` 归档）；规范仓库行为的约束性契约，本次 EGM bootstrapping 范围排除该目录，不设 `README.md` 契约文件。

## Global Invariants

- **真相源层级**：OpenSpec spec 是唯一真相源；`wayfinder/` ticket 仅作历史决策记录，冲突时以 spec 为准（`CLAUDE.md` §2、§8）。
- **formalize-only**：不执行训练或 baseline；`contracts.py`/`viz.py` 的 Protocol 仅有签名无函数体；`extraction.territory_seeding` 恒抛 `NotImplementedError`。
- **解释器入口**：仓库命令一律经 `uv run` 执行（测试用 `uv run pytest`，门禁用 `uv run python scripts/run_gates.py`）；仅 `scripts/` 下纯标准库脚本可直接 `python scripts/<name>.py`（`CLAUDE.md` §3）。
- **门禁契约**：`run_gates.py` 通过 glob 自动发现全部 lint（不维护枚举清单），以无位置参数、`sys.executable` 在仓库根执行；运行期间工作树或门禁集合变化时报 `GATE RESULT INVALID` 并退出码 2。
- **数值闭式协议**：spec 中每个含具体数值的算式须按数值类型二分验证——浮点闭式用 `pytest.approx(..., abs=...)`，整数闭式用裸 `==`，随机性测试首行 `torch.manual_seed(0)`（`CLAUDE.md` §6）。
- **关键算法不变量**（跨 `src/` 与 spec）：`C_t ∈ S^{d_c−1}`（球面归一贯穿）；`logit ∈ [−2β_max, 0]` 且 `‖∂logit/∂C‖₂ ≤ β_max = 32`；`Σ_{i∈I_k} p_i ≡ 1`，非 Top-k 梯度严格 0；`C_t` 禁入 KV Cache；前向公式严格 `x_out = x + Σ p_i·Expert_i(x)`。

## Global Side Effects

- `src/decompmoe/`：无磁盘读写、无网络调用、无线程/进程、无日志输出；仅 `clip_global_grad_norm_` 原地修改 `.grad`、`resurrection_perturb_distribution` 消耗全局 RNG、`metrics._LOG_CACHE` 为进程级缓存。
- `tests/`：仅通过 pytest `tmp_path` 写临时文件、以只读方式访问仓库文件、部分用例经 `subprocess` 查询 git / 运行脚本 CLI；不执行 `git commit`/`git add`，无网络调用。
- `scripts/`：除 `run_gates.py`（写 anchor ledger JSON）与 `merge_spec_deltas.py`（原地覆盖 master spec）外不写磁盘；`pointer_scan.py` 只读 git 对象库；全部脚本不访问网络。

## System Verification

- Run: `uv run pytest`
- 完整门禁入口：`uv run python scripts/run_gates.py`
