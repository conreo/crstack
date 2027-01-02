# System Architecture Blueprint, Functional Core & ADR Templates

## 1. Modular Monolith vs. Networked Service Split Checklist

Keep components in **one deployable modular monolith** unless at least one row below is **true and quantified**:

| Split Driver | Concrete Threshold / Evidence | If False → Stay In-Process |
|---|---|---|
| **Hardware / scaling mismatch** | Distinct CPU/GPU/memory profile or ≥10× traffic asymmetry | Separate module/worker in same repo |
| **Hard security / trust isolation** | Untrusted code/tenants require OS/network isolation (`infra graph-cut`) | Enforce authz + module boundary (`compose layers`) |
| **Fault / crash containment** | Native/FFI/OOM crash risk must not take down control plane | Keep behind narrow process/queue seam only for risky worker |
| **Independent release cadence** | Separate on-call teams with incompatible deploy schedules | Single CI pipeline with `compose impact` selective testing |

## 2. Functional Core / Imperative Shell Layout & Executable Gates

```text
src/
  domain/          # Functional Core: pure transitions, pricing, rules (0 ambient I/O/clock/env/RNG)
    orders.py
    pricing.py
  adapters/        # Imperative Shell: SQLite/Postgres, HTTP clients, clock, env, queues
    db_orders.py
    stripe_client.py
  app/             # Composition root / request handlers wiring Shell -> Core -> Shell
    api.py
layer-rules.json   # Enforced in CI on every commit
```

Companion `layer-rules.json`:
```json
{
  "forbid": [
    {"from": "domain.*", "to": "adapters.*", "transitive": true},
    {"from": "domain.*", "to": "app.*", "transitive": true}
  ],
  "allow_only": [
    {"target": "adapters.db_orders", "allowed_callers": ["app.api"]}
  ]
}
```

CI enforcement commands (both E2 static checks):
```sh
python3 -m crstack_gates compose layers ./src --rules layer-rules.json
python3 -m crstack_gates compose purity ./src --core domain.*
```

- **Pure value types allowed inside `domain.*`:** `datetime.datetime(y, m, d)` / `timedelta` (explicitly constructed or passed in — never `.now()`/`.today()`), `pathlib.PurePath`, `uuid.uuid5`, `random.Random(explicit_seed)`, `Decimal`, `Fraction`, `http.HTTPStatus`, `urllib.parse`, `if typing.TYPE_CHECKING:`, and JS/TS `new Date(explicitTs)` / `import type`.

## 3. Compact `docs/ARCHITECTURE.md` Template

Keep under ~120 lines; never copy-paste directory listings or function signatures that drift from code.

```markdown
# System Architecture

## 1. Component & Dataflow Diagram
```mermaid
flowchart LR
  Client --> API["app.api (Shell)"]
  API --> Core["domain.* (Pure Core)"]
  API --> DB["adapters.db_orders (Single Writer)"]
  DB --> Outbox["outbox_events"] --> Worker["adapters.worker"]
```

## 2. Single-Writer State Ownership
| State / Store | Single Writer | Allowed Readers | Consistency |
|---|---|---|---|
| `orders` table | `adapters.db_orders` via `app.api` | `app.api`, `adapters.reporting` | Strong (ACID tx) |
| `outbox_events` | `adapters.db_orders` (same tx) | `adapters.worker` | At-least-once + idempotent consumer |

## 3. Failure-Domain & Degradation Matrix
| Dependency | Failure Mode | Behavior | Bound / Bulkhead |
|---|---|---|---|
| Primary DB | Unavailable / lock timeout | **Fail-closed** (`503`) | Pool cap `20`, tx timeout `2s` |
| Payment gateway | Timeout / `5xx` | Persist pending + async outbox retry | Bounded queue `1000`, circuit breaker |
| Exchange-rate feed | Stale / unreachable | **Degraded-cache** (max age `15m`), then fail-closed | In-memory LRU `256` entries |

## 4. Enforced Architecture Gates
- Layer direction & single-writer: `python3 -m crstack_gates compose layers ./src --rules layer-rules.json`
- Functional Core purity: `python3 -m crstack_gates compose purity ./src --core domain.*`
```

## 4. Compact ADR Format (One-Way Doors Only)

Append one entry per irreversible architectural choice:

```markdown
### ADR-001: Modular Monolith with Transactional Outbox (YYYY-MM-DD)
- **Status:** Accepted
- **Context:** Checkout must update `orders` and notify billing without dual-write loss.
- **Decision:** Keep orders + billing in one modular monolith sharing one ACID DB; publish side effects via `outbox_events` in the same transaction.
- **Rejected Alternative:** Separate billing microservice over HTTP (rejected: dual-write inconsistency + distributed latency without scaling driver).
- **Reversal Cost:** Medium (requires extracting `billing.*` behind an async event contract; isolated today by `layer-rules.json`).
```
