# Fault-Isolation Playbook

## 1. One-Shot Boundary Instrumentation

For a failing chain $s_0 \xrightarrow{f_1} s_1 \dots \xrightarrow{f_k} s_k$, avoid guessing which layer failed:
1. Log exact shapes, types, and critical fields entering and leaving each boundary in one run.
2. Identify the unique seam $i^*$ where `input` satisfies $\text{pre}_{i^*}$ and `output` violates $\text{post}_{i^*}$.
3. Remove temporary diagnostic logs once the regression test pins the failure.

## 2. Delta Debugging (`ddmin`) for Large or Flaky Inputs

When a failing input $x$ is large (e.g., 500-line payload, 40-step UI sequence, or large fixture):
1. Split $x$ into $n = 2$ halves; if either half still fails $T$, recurse on that half.
2. Otherwise split into $n$ chunks and test complements $x \setminus c_j$; if a complement fails, shrink to it.
3. Double $n$ up to $|x|$ until no single element can be deleted without making $T$ pass (1-minimal repro).

## 3. Automated Regression Bisection ($O(\log n)$)

```bash
git bisect start HEAD <last_known_good_sha>
git bisect run <deterministic_test_cmd>
# Inspect the exact offending commit, then:
git bisect reset
```

Ensure `<deterministic_test_cmd>` exits `0` (good), `1` (bad), or `125` (unbuildable/skip).

## 4. Dual-Layer Invariant Guards (Origin + Sink)

After repairing origin $i^*$:
- **Ingress guard:** Reject malformed inputs at the public boundary with an explicit error naming the violated precondition.
- **Sink guard:** Assert the critical invariant right before irreversible operations (file deletion, SQL writes, process spawn, financial debit) so no other caller can bypass ingress.

## 5. Predicate Polling Over Arbitrary Sleeps

Replace flaky `time.sleep(0.5)` / `setTimeout(500)` with a bounded condition wait:

```python
deadline = time.monotonic() + timeout_sec
while not predicate():
    if time.monotonic() >= deadline:
        raise TimeoutError(f"Condition unmet after {timeout_sec}s: {context()}")
    time.sleep(0.01)
```
