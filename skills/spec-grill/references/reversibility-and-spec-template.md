# Reversibility Matrix & Executable Spec Example

## 1. One-Way vs. Two-Way Door Matrix

| Decision Class | Door Type | Action |
|---|---|---|
| DB column drop, primary key change, irreversible migration | **One-way** | Resolve explicitly with user before coding |
| Public REST/GraphQL/CLI contract or wire format breaking change | **One-way** | Resolve versioning/compat policy upfront |
| AuthN/AuthZ trust boundary, tenant isolation, key custody | **One-way** | Resolve threat model & failure mode (`fail-closed`) |
| Billing, ledger rounding, idempotency semantics | **One-way** | Pin exact invariant before implementation |
| Internal class/function decomposition, helper placement | **Two-way** | Decide autonomously (`dependency-chop-shop`) |
| Test harness structure, internal caching strategy | **Two-way** | Decide autonomously (`prove-behavior`) |
| Exact file names / local variable names | **Two-way** | Follow repo convention without asking |

## 2. Worked Executable Spec Example

```markdown
## Spec: Webhook Idempotency Store
- **Intent:** Deduplicate incoming Stripe webhooks by `event_id` across concurrent worker processes without dropping valid retries.
- **One-Way Doors Decided:** Persist `processed_events(event_id TEXT PRIMARY KEY, seen_at INTEGER NOT NULL)` in existing SQLite WAL DB; retain 30 days; return HTTP 200 on duplicate delivery.
- **Invariants (Must Never Break):**
  - At-most-once side effect per `event_id` under concurrent delivery.
  - Failed handler rolls back reservation so Stripe retry succeeds.
- **Non-Goals (Out of Scope):** Multi-region Postgres migration, webhook dashboard UI, replay CLI.
- **Vertical Slices:**
  1. Schema migration + atomic `BEGIN IMMEDIATE` reservation seam + duplicate-rejection test.
  2. Handler rollback-on-exception seam + retry-after-failure test.
  3. Bounded 30-day TTL pruning on insert batch + concurrent stress test.
- **Exit Predicate:** `pytest tests/test_webhook_idempotency.py` passes (including 2-process concurrency test) and `adversarial-review` approves with 0 open blockers.
```

## 3. Expand-and-Contract Zero-Downtime Migration Pattern (One-Way Door)

When a spec requires breaking schema or wire evolution on a live system, split into 3 backward-compatible phases so rollback stays safe at every step:
1. **Expand:** Add new nullable column/table/field (with lock timeout + concurrent index); deploy dual-write code reading old, writing both.
2. **Backfill & Verify:** Backfill historical rows in bounded idempotent batches; verify differential parity between old and new columns; switch reads to new.
3. **Contract:** Only after a clean soak window with zero rollback needed, stop writing old column and drop it in a separate release.

