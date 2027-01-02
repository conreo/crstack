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
    __init__.py    # Package entry module (`domain`) — include in --core and layer-rules.json!
    orders.py
    pricing.py
  adapters/        # Imperative Shell: SQLite/Postgres, HTTP clients, clock, env, queues
    db_orders.py
    stripe_client.py
  app/             # Composition root / request handlers wiring Shell -> Core -> Shell
    api.py
layer-rules.json   # Enforced in CI on every commit
```

Companion `layer-rules.json` (covers both the package entry `domain` and submodules `domain.*`):
```json
{
  "forbid": [
    {"from": "domain", "to": "adapters.*", "transitive": true},
    {"from": "domain.*", "to": "adapters.*", "transitive": true},
    {"from": "domain", "to": "app.*", "transitive": true},
    {"from": "domain.*", "to": "app.*", "transitive": true}
  ],
  "allow_only": [
    {"target": "adapters.db_orders", "allowed_callers": ["app.api"]}
  ]
}
```

CI enforcement commands (both E2 static checks; always quote globs so `zsh`/`bash` do not expand them, and include `'domain'` alongside `'domain.*'` whenever `domain/__init__.py` or `domain/index.ts` exists):
```sh
python3 -m crstack_gates compose layers ./src --rules layer-rules.json
python3 -m crstack_gates compose purity ./src --core 'domain.*' --core 'domain'
```

- **Exact scope & limitations (E2 static):**
  - `compose layers` enforces **static module import boundaries** (`allow_only` restricts who may import `adapters.db_orders`). Enforcing single-writer **database ownership** at runtime additionally requires separate DB roles/table permissions or narrow write-capability injection so no other module holds a raw writable connection to the `orders` table.
  - `compose purity` checks Python Functional Core modules via stdlib AST + `compile(dont_inherit=True)` against the built-in reference-site catalogs (`fs`, `network`, `process`, `clock`, `random`, `dynamic_import`) and fails closed on vacuous `--core`, broken/escaping/cyclic symlinks, unreadable subtrees, unwaivable impure wildcard imports, and invalid Python syntax/encodings. It cannot detect impurity hidden behind injected callbacks, dynamic reflection/monkeypatching, or native/C extensions. For JS/TS Functional Cores, enforce purity via real AST linters (ESLint `no-restricted-imports` / `no-restricted-globals` or Biome via `harden-repo`).
- **Pure value types allowed inside Python `domain.*`:** `datetime.datetime(y, m, d)` / `timedelta` (explicitly constructed or passed in — never `.now()`/`.today()` or timezone-implicit `fromtimestamp(ts)`), `time.gmtime(explicit_ts)`, `time.strftime(fmt, explicit_t)`, `pathlib.PurePath`, `uuid.uuid5`, `random.Random(explicit_seed)`, `Decimal`, `Fraction`, `http.HTTPStatus`, `urllib.parse`, and `if typing.TYPE_CHECKING:`.

## 3. Compact `docs/ARCHITECTURE.md` Template

Keep under ~120 lines; never copy-paste directory listings or function signatures that drift from code.

````markdown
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
| `orders` table | `adapters.db_orders` via `app.api` | `app.api`, `adapters.reporting` (read-only role) | Strong (ACID tx) |
| `outbox_events` | `adapters.db_orders` (same tx) | `adapters.worker` | At-least-once + idempotent consumer |

## 3. Failure-Domain & Degradation Matrix
| Dependency | Failure Mode | Behavior | Bound / Bulkhead |
|---|---|---|---|
| Primary DB | Unavailable / lock timeout | **Fail-closed** (`503`) | Pool cap `20`, tx timeout `2s` |
| Payment gateway | Timeout / `5xx` | Persist pending + async outbox retry | Bounded queue `1000`, circuit breaker |
| Exchange-rate feed | Stale / unreachable | **Degraded-cache** (max age `15m`), then fail-closed | In-memory LRU `256` entries |

## 4. Enforced Architecture Gates
- Import-boundary direction & writer-adapter callers (pair with DB roles/capabilities for runtime write isolation): `python3 -m crstack_gates compose layers ./src --rules layer-rules.json`
- Functional Core static purity predicate: `python3 -m crstack_gates compose purity ./src --core 'domain.*' --core 'domain'`
````

## 4. Compact ADR Format (One-Way Doors Only)

Append one entry per irreversible architectural choice, comparing structurally distinct candidates (state owner / representation / failure model) before locking a decision:

```markdown
### ADR-001: Modular Monolith with Transactional Outbox (YYYY-MM-DD)
- **Status:** Accepted
- **Context:** Checkout must update `orders` and notify billing without dual-write loss.
- **Hard constraints | source | executable rejection predicate:**
  - Zero dual-write loss across crash/restart | ACID order-billing invariant | Post-recovery anti-join `SELECT id FROM orders EXCEPT SELECT order_id FROM outbox_events` is empty across injected crash points (E4 sampled replay / E3 bounded exhaustive model check with explicit bounds); wire idempotency checked separately via `contract check`
- **Candidate comparison (isolated brief; note if same-context):**
  | Candidate | State owner / representation / failure model | Constraint results | Objective values + evidence | Reversal cost |
  |---|---|---|---|---|
  | A: Modular monolith + outbox | `adapters.db_orders` single ACID tx + `outbox_events` | PASS (E4 crash-replay / E3 bounded) | Single tx latency, 1 deployable (E4) | Medium |
  | B: Split billing HTTP service | Two DBs + synchronous HTTP call from checkout | FAIL (dual-write window on crash) | Higher tail latency, 2 deploys (E4) | High |
- **Survivors & decision:** Only A passes hard constraints (for multi-survivor sets, drop strictly Pareto-dominated options only when uncertainty does not overlap, then select by stated priorities + reversal cost). Selected **A**; isolated by `layer-rules.json`.
```
