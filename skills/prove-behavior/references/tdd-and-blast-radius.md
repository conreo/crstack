# TDD Anti-Patterns, Blast-Radius & Benchmark Checklists

## 1. Three Test Anti-Patterns to Eliminate

- **Implementation-coupled test:** Mocks internal helper methods or asserts call counts on private functions. Breaks on behavior-preserving refactors while missing real integration bugs. **Fix:** Call the public seam with real collaborators (or an in-memory contract-tested fake at the outer I/O boundary).
- **Tautological test:**
  - *Bad:* `assert calc_total(items) == sum(i.price * i.qty for i in items)` (copies implementation logic).
  - *Good:* `assert calc_total([Item(price=199, qty=3)]) == 597` (independent worked oracle) or differential check against a verified reference implementation.
- **Mock drift:** Stubbing an external API/DB/auth library in tests to return shapes or ignore errors (`SQLITE_BUSY`, `alg: "none"`, `429`) that differ from the real library. **Fix:** Run against real local binaries/engines (e.g., temp SQLite file) or validate stubs against recorded real responses.

### Reachability assertions

Before generating cases, register each required site with zero hits. Check `always` on every visit (e.g., a retry never double-charges), require a true witness for `sometimes` (a retry succeeds), and count entry for `reachable` (timeout handler runs). Fail on any violation. Report zero visits or a missing witness as `UNKNOWN` or failed, with the site and seed. Disable fault injection once to confirm the gate catches the missed path.

## 2. Blast-Radius Checklist ("Where Grep Stops")

When evaluating a subtle or cross-cutting change, check these five non-grep paths:
1. **Serialization & wire boundaries:** JSON keys, SQL column types/nullability, CLI stdout/exit codes, IPC/webhook schemas read by other services or languages.
2. **Lifecycle & ordering:** Async microtasks, cleanup/teardown hooks, cold-start lock races, retry idempotency, exception precedence.
3. **Pinned dependency internals:** Read the actual installed source code of called third-party functions rather than trusting memory or docs.
4. **Shared mutable state:** Global caches, module-level singletons, env vars, shared files/branches.
5. **The One Safety Fact:** State in one sentence the single assumption the whole diff relies on, write a tiny Level-4 script importing the real code to test it, and report the exact command + output.

## 3. Benchmark Vetting Checklist

Before trusting a number, confirm all six:
- [ ] **Real work executed:** Asserted correct output inside/after the timed region (no silent error or optimized-away loop).
- [ ] **Fair baseline:** Same input size, same correctness guarantees, same warmup, same runtime flags.
- [ ] **Repeatability:** Multiple runs with reported median/range (not cherry-picked best run).
- [ ] **No hidden limiter:** Checked whether benchmark harness overhead (`ctypes`, JSON parsing, setup allocation) dominates the measurement.
- [ ] **Scale sensitivity:** Tested small, realistic, and stress input sizes to expose hidden $O(n^2)$ curves.
- [ ] **End-to-end relevance:** Noted what fraction of real user/system latency this path actually represents.
