# PBT, Fuzzing, Chaos, Sabotage & Hermetic E2E Playbook

All runtime test techniques below produce **E4 empirical evidence** (bounded by the inputs, seeds, and fault schedules executed). Pair them with `formal-verify` (**E1** for universal machine-checked proofs, **E2** for exact instance-specific checks, **E3** for exhaustive bounded-model checks) and with `crstack-gates test` (E2 exact gating on declared traces, reports, and AST patterns).

## 1. Property-Based Testing (PBT) & Fuzzing Catalog

Pick properties from the domain instead of hand-picking 2–3 examples (`Hypothesis`, `fast-check`, `proptest`):

| Property Class | Example Assertion | Typical Bug Caught |
|---|---|---|
| **Round-trip** | `decode(encode(x)) == x` | Escaping, unicode, precision, null/empty edge cases |
| **Idempotence** | `apply(apply(s, e), e) == apply(s, e)` | Duplicate webhook/retry double-charge |
| **Conservation / Monotonicity** | `sum(balances_after) == sum(balances_before)` | Rounding drift, lost cents, negative inventory |
| **Oracle / Differential** | `fast_impl(x) == simple_ref(x)` | Caching, indexing, or specialization divergence |
| **Stateful command model** | Random sequence of API ops matches reference `dict`/model | Ordering races, stale caches, invalid state transitions |

- **Shrunk corpus persistence:** Whenever a PBT or coverage-guided fuzzer (`cargo-fuzz`, `atheris`, `go test -fuzz`) finds a failing input, shrink it and commit the minimal counterexample as a permanent deterministic regression fixture.

## 2. Chaos Testing vs. Sabotage Testing (Distinct Threat Models)

| Dimension | **Chaos Testing** (Environmental / Operational Faults) | **Sabotage Testing — Code** (Mutation / Bug-Seeding) | **Sabotage Testing — Byzantine** (Hostile / Corrupted Actors) |
|---|---|---|---|
| **Question answered** | Does the system preserve its steady-state invariant when infrastructure or dependencies fail? | Does the test suite actually fail when realistic bugs are introduced into production code? | Does the system fail closed when a peer, payload, clock, or storage frame is actively corrupted or hostile? |
| **Faults injected** | `SIGKILL` mid-write, `SQLITE_BUSY`, timeouts, `429`/`503`, packet loss, duplicate/reordered delivery, clock jump, `ENOSPC` | Flipped `<`/`<=`, dropped auth/idempotency guard, negated predicate, swallowed error, off-by-one (`mutmut`, `Stryker`, `cargo-mutants`) | Forged/tampered signatures, replayed nonces, bit-flipped WAL/checksums, spoofed timestamps, rogue worker holding expired lease |
| **Pass criterion** | Steady-state invariant holds + system recovers cleanly within bounded time | Every critical saboteur is killed (`survived == 0` on critical paths; diff kill rate ≥ floor) | Untrusted/corrupted input rejected fail-closed (`deny`), zero data corruption |
| **Blast-radius rule** | **Hermetic local sandbox / DST only** unless user explicitly authorizes staging/prod with automated abort kill-switch | Disposable branch / worktree / mutation runner — **never commit planted saboteurs** | Local sandbox / adversarial harness only |

## 3. Deterministic `crstack-gates test` CLI Gates

### 3a. Reachability, Chaos & Sabotage Trace Gate (`test reach`)

```sh
python3 -m crstack_gates test reach reach-report.json
```

Schema (`schema_version: 1`):
```json
{
  "schema_version": 1,
  "suite": "wallet_dst",
  "seed": 4242,
  "require_seed": true,
  "expected_sites": [
    {"name": "no_double_debit", "kind": "always", "min_hits": 10},
    {"name": "retry_succeeds", "kind": "sometimes"},
    {"name": "timeout_handler", "kind": "reachable"}
  ],
  "observed": {
    "no_double_debit": {"hits": 25, "passes": 25, "failures": 0},
    "retry_succeeds": {"hits": 4, "passes": 2, "failures": 2},
    "timeout_handler": {"hits": 3}
  },
  "fault_injections": [
    {"name": "sqlite_busy_storm", "mode": "chaos", "injected_count": 5, "handled_or_caught": 5, "steady_state_preserved": true},
    {"name": "drop_idempotency_guard", "mode": "sabotage", "injected_count": 1, "handled_or_caught": 1}
  ]
}
```
- Exit `0` **PASS**: all expected sites hit and satisfied, all faults injected and handled/caught with steady state preserved.
- Exit `1` **FAIL**: any `always` failure, `sometimes` visited with 0 true witnesses, unhandled chaos fault, broken steady state, surviving saboteur, or missing required seed.
- Exit `2` **UNKNOWN / ERROR**: malformed schema, undeclared observed site typos, or vacuous run (any expected site below `min_hits` or any declared fault with `injected_count == 0`).

### 3b. Mutation Kill-Rate & Diff-Branch Gate (`test mutation`)

```sh
python3 -m crstack_gates test mutation mutation-report.json
```

Schema (`schema_version: 1`):
```json
{
  "schema_version": 1,
  "tool": "mutmut",
  "killed": 42,
  "survived": 4,
  "timeout": 1,
  "equivalent": 2,
  "untested": 0,
  "min_kill_pct": 80,
  "max_equivalent_pct": 15,
  "diff_branches_covered": 18,
  "diff_branches_total": 20,
  "min_diff_branch_pct": 80,
  "critical_mutants_survived": []
}
```
- Uses exact rational (`Fraction`) arithmetic (`killed / (killed + survived + untested) >= min_kill_pct / 100`), fails on zero scorable mutants, and fails immediately on any `critical_mutants_survived` entry.

### 3c. Static Python Test Hygiene Gate (`test hygiene`)

```sh
python3 -m crstack_gates test hygiene ./tests [--allow-sleep] [--allow-unseeded-random] [--today YYYY-MM-DD]
```
- Flags empty `test_*` functions, tautological asserts (`assert True`, `assertEqual(x, x)`), wall-clock `sleep()`, unseeded `random.*`/`Random()`, silent broad `except: pass`, and expired `compat: expires: YYYY-MM-DD` test quarantines.

## 4. Hermetic E2E, Seeded Migrations & Soak Checklist

- **Hermetic E2E journeys:** Run full vertical flows (auth → mutate → reload → multi-tab/back → error recovery) against isolated per-worker DB/state and deterministic clocks. Wait on observable DOM/API predicates (never `sleep`). Capture trace, console/network log, and screenshot on failure. Quarantine flakes only with an explicit `compat: expires: YYYY-MM-DD (#N)` tag.
- **Seeded migrations & mixed-version compat:** Run migrations on **non-empty production-shaped data** (including NULLs, duplicates, boundary strings), then exercise the *previous* application binary against the newly migrated schema (expand-and-contract safety).
- **Short soak / saturation check:** For stateful services and pools, run sustained concurrent requests under bounded memory/FD/connection-pool assertions to expose leaks missed by single-request tests.
