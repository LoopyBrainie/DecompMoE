# Spec Delta — `decompmoe-skeleton`

## MODIFIED Requirements

### Requirement: Wire-Level Contracts

The package SHALL provide `Protocol` classes `GeometricRouter`, `TerritoryHolder`, and `BlockAdapter` that expose ONLY the methods/attributes required by `wayfinder` Req 3 (Post-FFN Geometric Mount Point), `wayfinder` Req 4 (Layer-Wise Head-Aggregated Routing), `wayfinder` Req 16 (Prefill And Decode Share The Same Algorithm), `wayfinder` Req 17 (Stateless Per-Frame C Recomputation), and `wayfinder` Req 18 (Hardware And Kernel Friendliness). `GeometricRouter` SHALL declare `extract_C(K, V) -> Tensor`, `gating_logits(C) -> Tensor`, `route(x, logits) -> Tensor`. `GeometricRouter` SHALL NOT declare any `kv_cache_c` attribute (`wayfinder` Req 16 (Prefill And Decode Share The Same Algorithm) / `wayfinder` Req 17 (Stateless Per-Frame C Recomputation) violation would be caught statically). `TerritoryHolder` SHALL declare `territory_volume() -> float`, `active_territories() -> set[int]`, `coverage_balance_loss() -> Tensor`. `BlockAdapter` SHALL declare `forward_residual(self, x: Tensor, K: Tensor, V: Tensor) -> Tensor` (the routing entry: it receives the residual stream `h = x`, the post-RoPE key `K` and the value `V`, computes `m = Norm(x)` with `Norm` the Pre-Norm of `wayfinder` `#req-3` (`ffn_norm` or independent `moe_norm`), and passes `K.detach(), V.detach()` into `extract_C`); `extract_C` itself SHALL NOT detach `K` or `V` (differentiability preserved; `wayfinder` `#req-5`, `#req-6`), and `GeometricRouter.route(x, logits)` SHALL skip experts with no assigned tokens rather than dispatching an empty shard (`grad is None`, `wayfinder` `#req-8`). `GeometricRouter.extract_C(K, V)` consumes the post-RoPE key `K` and value `V` (`wayfinder` `#req-5`) and is fully differentiable in both. **Hand-off note**: `BlockAdapter` and `GeometricRouter` are Protocol stubs only; no producer exists in `src/` (formalize-only, `CLAUDE.md` §7). None of these Protocols SHALL contain an executable body (signatures only).

#### Scenario: Router signatures present
- **WHEN** `GeometricRouter` is inspected via `typing.get_type_hints` or `inspect.signature`
- **THEN** `extract_C`, `gating_logits`, `route` are listed and `kv_cache_c` is absent from the annotation set

#### Scenario: Router-entry signature and sparse-dispatch boundary
- **WHEN** `BlockAdapter.forward_residual` and `GeometricRouter.route` are inspected
- **THEN** `forward_residual` declares the parameters `(self, x, K, V)` and returns `Tensor`, and `route` retains `(self, x, logits) -> Tensor`; the router-entry detach boundary and empty-expert skip contract of `wayfinder` `#req-6` / `#req-8` hold, while `GeometricRouter.extract_C(K, V)` keeps its `(K, V)` signature

## REMOVED Requirements

### Requirement: No decompmoe-skeleton spec changes required for cycle-12 finding 1 closure

**Reason**: This Requirement records a past audit's "no-op" conclusion for cycle-12 finding 1 rather than specifying observable system behavior. Its historical evidence remains in the archived change and audit materials, while the MCI mirror it discusses continues to live in `#req-22` (`Eight Metrics And Classification — CG Type Guard`).

**Migration**: Drop references to the removed audit-conclusion Requirement; any statement about the skeleton MCI mirror must cite `#req-22` and `wayfinder` `#req-20` (`#req-20-mci`) directly. Update live-tree guards that expected the `#req-23` anchor or the shared `req-1..req-23` range to use the actual skeleton range `req-1..req-22`.
