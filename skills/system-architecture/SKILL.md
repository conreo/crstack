---
name: system-architecture
description: Use when designing greenfield or evolving software/system/logic architecture — choosing modular-monolith vs. service boundaries, single-writer state ownership, Functional Core / Imperative Shell ports, sync/async dataflow & failure domains, living ARCHITECTURE.md/ADRs, and executable layer/purity gates.
---

# System & Logic Architecture

## Overview

Architecture docs rot on commit #2 unless boundaries are simple and mechanically enforced. Design around **total information flow, single-writer state ownership, and a pure Functional Core behind thin I/O shell adapters**, then compile those boundaries directly into executable `crstack-gates` checks (`compose layers`, `compose purity`, `ontology`, `contract`).

## 1. Modular Monolith First (Service-Split Bar)

Default to a **single deployable modular monolith** with hard internal module seams. Split a boundary across a network hop (separate service/worker) **only** when a concrete driver justifies the distributed-transaction, serialization, and failure-mode tax:
- Independent scaling or hardware profile (e.g., GPU worker vs. web API).
- Hard security / blast-radius / compliance trust boundary (`infra-verify`).
- Truly independent deployment lifecycle or fault isolation where in-process failure cannot be tolerated.

Document every rejected split (and why) in the ADR log so future agents do not prematurely fragment the system.

## 2. Single-Writer State Ownership Matrix

Before adding tables, caches, or queues, assign every mutable state store **one single owning module/service**:

| State / Table / Store | Single Writer (Owner) | Allowed Readers | Consistency Mode |
|---|---|---|---|
| `orders` | `orders.service` | `orders.*`, `billing.read_model` | Strong (single ACID tx) |

- **No cross-module table writes:** other modules mutate state only through the owner's public seam or command/event contract.
- **Enforce mechanically** via `allow_only` in `layer-rules.json` (`python3 -m crstack_gates compose layers <src> --rules layer-rules.json`).

## 3. Functional Core / Imperative Shell (Logic Architecture)

Split every non-trivial subsystem into two explicit zones:
- **Functional Core (`domain/` or `core/`):** Pure deterministic business logic (pricing, state transitions, validation, scheduling, invariants). Accepts explicit values (including timestamps, config, and explicit seeds) and returns new state, decisions, or effect descriptions — **zero ambient I/O, DB, HTTP, env, wall clock, or unseeded RNG**. This makes `prove-behavior` seam tests, PBT, DST, and `formal-verify` direct-code BFS trivial with zero mocks.
- **Imperative Shell (`adapters/` or `shell/`):** Thin edge adapters owning DB transactions, HTTP/RPC transport, filesystem, clock, env vars, and retries. Translates external inputs at the boundary, invokes the core, and executes returned effects.
- **Enforce mechanically on every commit:**
  - Purity: `python3 -m crstack_gates compose purity <root> --core <core-pattern> [--lang auto|python|js]` (fails closed on ambient `fs`, `network`, `process`, `clock`, `random`, `dynamic_import`, or vacuous `--core`).
  - Direction: `layer-rules.json` forbids `core.* -> adapters.*` and enforces `allow_only` on storage/external clients (`python3 -m crstack_gates compose layers <root> --rules layer-rules.json`).

## 4. Dataflow, Sync/Async, Backpressure & Failure Domains

Map the **total flow of information** before picking machinery:
- **Sync vs. Async:** Use synchronous calls only when the caller strictly needs the result within the request latency budget (`max_p95_ms`). Push slow, retryable, or fanout side effects behind a **transactional outbox** or durable queue with **idempotent consumers**.
- **Backpressure & Bounds:** Every queue, worker pool, retry loop, and cache needs an explicit capacity bound and overflow policy (`reject 429/503`, `drop-oldest`, or `spill-to-disk`) — never unbounded in-memory queues.
- **Failure-Domain Map:** For every external dependency (DB, auth, third-party API, LLM, cache, control plane), declare its failure behavior (`fail-closed` vs. `degraded-cache` vs. `local-first`), bulkhead isolation, and single points of failure (SPOFs).

## 5. Living Blueprint & Executable Gate Handoff

Load [references/architecture-blueprint-and-adrs.md](references/architecture-blueprint-and-adrs.md) for the exact `ARCHITECTURE.md` / ADR templates and `layer-rules.json` starter:
1. Emit a compact **`docs/ARCHITECTURE.md`** (Mermaid component/dataflow diagram, State Ownership Matrix, Failure-Domain table, and irreversible ADR log with reversal cost). Never copy volatile file trees or symbol inventories into it.
2. Emit and verify the machine-checked artifacts alongside code:
   - `layer-rules.json` → `python3 -m crstack_gates compose layers <root> --rules layer-rules.json`
   - Core purity check → `python3 -m crstack_gates compose purity <root> --core <pattern>`
   - Multi-entity data vocabulary → `ontology.json` (`spec-grill` / `compose-verify`)
   - Cross-boundary UI↔Backend or service RPCs → `contract.json` / `mesh.json` (`spec-grill` / `formal-verify` / `compose-verify`)

## Reference Files

- [references/architecture-blueprint-and-adrs.md](references/architecture-blueprint-and-adrs.md) — Modular-monolith vs. service split checklist, Functional Core / Imperative Shell layout, worked `layer-rules.json` + `compose purity` setup, `ARCHITECTURE.md` template, and compact ADR format.
