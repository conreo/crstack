# Partial Evaluation Verification Playbook

The Mix Equation $\llbracket p_s \rrbracket(d) = \llbracket p \rrbracket(s, d)$ is a **falsifiable claim**, not a stylistic preference. Verify every specialization with a persistent, runnable verification suite before declaring success.

## 1. Standalone Isolation Check

Prove the residual program has truly eliminated its static dependency:
- Load and run `p_s` in a fresh subprocess or isolated working directory without the original subject program `p` or static config file on disk/import path.
- Inspect loaded modules (`sys.modules`, Node module cache, binary `ldd`/imports) to verify zero transitive pull of `p` or config parsers (`yaml`, `json`, template engines, etc.) unless genuinely needed for dynamic runtime inputs.

## 2. Static Residual Hygiene Audit

Verify via AST inspection or grep/code checks that static artifacts are genuinely gone:
- No remaining dispatch strings/opcodes from eliminated interpreter loops.
- No dead branches or unreachable static table entries (e.g., unused region keys, disabled rules).
- Every side-effecting dynamic call appears at most once per execution path (confirm `let_d` binding).
- Residual code size is compact and proportional to live static structure (no accidental N-way unrolling blowup).

## 3. Differential Equivalence Oracle

Run `p(s, d)` (reference) and `p_s(d)` (residual) side-by-side on identical fresh inputs and fresh stateful dependencies, asserting exact parity across:

1. **Return values, structure, and types:** Check equality of values, key ordering (if observable), numeric types (`int` vs `float`, `-0.0` vs `+0.0`, `NaN`), and collection ordering.
2. **Side-effect parity:** Wrap/instrument stateful collaborators (API clients, counters, loggers, DB handles) and assert identical call counts, call arguments, and invocation order on BOTH success and error paths.
3. **Exception parity & precedence:** For invalid inputs that trigger multiple errors (e.g., malformed node AND depth overflow AND invalid region), assert identical exception type and message (or document intentional changes in the Residual Contract).
4. **Boundary matrix:** Systematically test every static threshold (`threshold - 1`, `threshold`, `threshold + 1`), empty collections, `0`, negative numbers, `max_depth`, `max_depth + 1`, all enum variants, unknown/unhashable keys, and `None`/`null`.
5. **Floating-point edge cases:** Test subnormal values, mixed int/float sums, fractional cents, very large magnitudes (`1e15+`), and tie-to-even `round()` boundaries (`0.5`, `1.5`, `2.5`).
   - *Python trap:* `sum(list_of_floats)` in CPython 3.12+ uses Neumaier compensated summation, which differs by 1 ULP from an explicit `total += x` loop! Test mixed int/float inputs explicitly.
   - *Associativity trap:* `(a + b) + c` can differ from `a + (b + c)` in IEEE-754 float64/float32.
6. **Randomized differential fuzzing:** Run `>= 1,000` seeded randomized inputs (random trees/depths, random payloads, random dynamic service responses) comparing `p(s, d)` vs `p_s(d)`. Always print the seed on failure for deterministic reproduction.

## 4. Residual Contract Checklist

Document four items explicitly at the top of the residual module or report:

```markdown
### Residual Contract
- **Specialized from:** `<subject>` with static input `<static artifact / SHA-256>`
- **Eliminated dependencies:** `<list>`
- **Exact parity domain:** `<types, ranges, mutability assumptions>`
- **Intentional semantic tightenings (if any):** `<explicitly listed deltas, or "None — bit-exact parity">`
```

Never hide a behavioral divergence (e.g., dropping HTML escaping, changing error types, weakening float precision, silently falling through when a dynamic oracle is absent) under a claim of "equivalent."

## 5. Speedup & Footprint Benchmark

Measure `p(s, d)` vs `p_s(d)` across multiple input regimes:
- Minimal / hot-path inputs (exposes pure interpretive/dispatch overhead elimination).
- Medium realistic inputs.
- Stress / boundary inputs (deep nesting, wide payloads — verifies no accidental $O(n^2)$ regression or stack overflow).
- Report wall-clock speedup factor, memory/allocation or parameter reduction, and code size.
