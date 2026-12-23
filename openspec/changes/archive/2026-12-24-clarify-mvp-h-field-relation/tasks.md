## 1. Delta spec（decompmoe-skeleton）

- [x] 1.1 `req-21` 补澄清段：`H = 8` 不是独立 `MVPConfig` 字段（MVP 下 `H = H_kv = 8`，由 `H_kv` 承载；加字段会打破下方 11-field Scenario），引用 wayfinder `#req-11` / `#req-2`
- [x] 1.2 同一修改镜像进 live spec `openspec/specs/decompmoe-skeleton/spec.md`（`tests/test_spec_citation_integrity.py::test_delta_and_live_spec_carry_the_same_text` 的「delta == live」契约）
- [x] 1.3 不加 `H` 字段、不动 `src/decompmoe/config.py` / `tests/test_config.py` / wayfinder spec

## 2. 门禁与收尾

- [x] 2.1 `openspec validate clarify-mvp-h-field-relation` 通过
- [x] 2.2 `uv run python scripts/run_gates.py --change clarify-mvp-h-field-relation` exit 0
- [x] 2.3 anchor-ledger 协议（写账本 → 归档 → 比对 → 手术式补回 → 复测）；post-archive 复核 11 字段集合断言仍绿
- [x] 2.4 commit + `--ff-only` 合并 dev + `loopctl close`（A-4 桶两 change 收口）
