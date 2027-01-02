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

## 1b. Constraint Provenance & Expected-Loss Sizing

| Inherited Constraint Class | Evidence | Action |
|---|---|---|
| **Causal invariant** | External caller/wire contract, security/ACID boundary, physics, regression test | Lock into `Invariants` and enforce mechanically |
| **Inherited convention** | Internal habit only; zero external callers or failure modes | Treat as two-way door — free to simplify or invert |
| **Unknown rationale** | No commit, test, or caller explains *why* it exists | Inspect `git log -S` / callers or ask once before deleting or preserving |

**Expected-loss sizing (E5 budget heuristic):** Before investing in heavy formal proofs or strict data-cleaning pipelines, bound the stakes:
```math
\mathbb{E}[\text{Loss}] = N_{\text{records}} \times p_{\text{error}} \times p_{\text{adverse}\mid\text{error}} \times p_{\text{claim}\mid\text{adverse}} \times C_{\text{incident}}
```
Use the result to match verification tier (`formal-verify` E1–E3 vs. `prove-behavior` E4) to real downside instead of over-engineering low-stakes paths or under-verifying high-loss tables.

## 2. Worked Executable Spec Example

```markdown
## Spec: Webhook Idempotency Store
- **Intent:** Deduplicate incoming Stripe webhooks by `event_id` across concurrent worker processes without dropping valid retries.
- **Cost of Inaction:** Duplicate Stripe deliveries double-credit customer balances under worker restarts.
- **One-Way Doors Decided:** Persist `processed_events(event_id TEXT PRIMARY KEY, seen_at INTEGER NOT NULL)` in existing SQLite WAL DB; retain 30 days; return HTTP 200 on duplicate delivery.
- **Invariants (Must Never Break):**
  - At-most-once side effect per `event_id` under concurrent delivery (causal: billing integrity).
  - Failed handler rolls back reservation so Stripe retry succeeds (causal: Stripe retry contract).
- **Pre-Mortem (Adversary & Future Shift):** Replay of forged unsigned webhooks (must verify Stripe signature *before* DB write); unbounded table growth at 10× volume (mitigated by 30-day TTL pruning).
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

## 4. Domain Ontology Artifact (`ontology.json`, `schema_version: 1`)

When a system spans multiple entities, roles, units, or downstream verification gates (`compose`, `infra`, `ml`, API contracts), declare the shared vocabulary once in `ontology.json` instead of duplicating unlinked nouns across files:
- **Six pillars:** `entities` (with `parent`, `disjoint_with`, `tenant_scoped`, `key`, typed `attributes`, `lifecycle`), `value_types` (nominal types, `enum` values, `unit`), `relations` (`1:1 | 1:N | N:1 | N:M`, `ownership`, `acyclic`, `join_keys`, `default_join`), `roles` (`inherits`), `metrics` (canonical derived expressions with `depends_on_attrs`, `depends_on_metrics`, `join_path`, `allow_fanout`), and physical `mappings` (`code | sql | contract | infra | spend | compose | ml`).
- **`draft` vs. `certified` governance:** Auto-extracted additions enter as `status: "draft"` via non-destructive `ontology merge` (certified definitions stay immutable; structural conflicts are surfaced). Promotion to `"certified"` is explicit; `ontology check`, `ontology bind`, and `ontology answerable` fail closed on uncertified items unless `--allow-draft` is passed.
- **Pre-flight coverage:** Run `python3 -m crstack_gates ontology answerable ontology.json query.json` before generating SQL, contracts, or cross-entity code to confirm every referenced entity, attribute, metric (and its transitive dependencies), and role is certified and connected by a verified join path (E2 on the declared ontology).


