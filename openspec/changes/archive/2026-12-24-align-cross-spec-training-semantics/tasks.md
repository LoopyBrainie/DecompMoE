## 1. Delta spec（wayfinder）

- [x] 1.1 `Req 14` Phase 1 句：`L_lb` logged 但把 `α·L_lb` 计入 `L_total`（`Req 12`）+ 梯度路径只落在本相位冻结集 → 无可训练参数收到其梯度
- [x] 1.2 `Req 14` Phase 3 句：`(only β_i is unfrozen)` → 参数组成员资格 + `Req 24` 上钳位饱和 `∂β^eff/∂γ ≡ 0`
- [x] 1.3 同一修改镜像进 live spec（`tests/test_spec_citation_integrity.py::test_delta_and_live_spec_carry_the_same_text` 的 delta == live 契约）
- [x] 1.4 不改 `loss.py` / `tests/test_loss.py` / `skeleton` `Req 11` / `Req 13` / `wayfinder` `Req 12` / `Req 24`

## 2. 门禁与收尾

- [x] 2.1 `openspec validate align-cross-spec-training-semantics` 通过
- [x] 2.2 `uv run python scripts/run_gates.py --change align-cross-spec-training-semantics` exit 0
- [x] 2.3 anchor-ledger 协议 + 手术后 repo-wide gate exit 0
- [x] 2.4 commit + `--ff-only` 合并 dev + `loopctl close`
