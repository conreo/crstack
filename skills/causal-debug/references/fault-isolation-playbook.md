# Fault-Isolation Playbook

## 1. One-Shot Boundary Instrumentation

For a failing chain $s_0 \xrightarrow{f_1} s_1 \dots \xrightarrow{f_k} s_k$, avoid guessing which layer failed:
1. Log exact shapes, types, and critical fields entering and leaving each boundary in one run.
2. Identify the unique seam $i^*$ where `input` satisfies $\text{pre}_{i^*}$ and `output` violates $\text{post}_{i^*}$.
3. Remove temporary diagnostic logs once the regression test pins the failure.

## 2. Delta Debugging (`ddmin`) for Large Inputs

`ddmin` assumes a **deterministic** test $T$: with a flaky $T$ a "pass" on a chunk may be a missed failure, and the result is neither minimal nor reproducible. Stabilize first (fixed seed, frozen clock, forced scheduling/ordering), or wrap $T$ as $T_m$ = "fails in at least one of $m$ runs": if the bug fires with probability $p$ per run, a missed failure has probability $(1-p)^m$, so pick $m \ge \ln(\alpha)/\ln(1-p)$ for miss rate $\alpha$ (e.g., $p = 0.2$, $\alpha = 0.01$ ⇒ $m = 21$) and state it.

When a failing input $x$ is large (e.g., 500-line payload, 40-step UI sequence, or large fixture):
1. Split $x$ into $n = 2$ halves; if either half still fails $T$, recurse on that half.
2. Otherwise split into $n$ chunks and test complements $x \setminus c_j$; if a complement fails, shrink to it.
3. Double $n$ up to $|x|$ until no single element can be deleted without making $T$ pass (1-minimal repro: locally minimal, not the globally smallest input; $O(|x|^2)$ tests worst case, $O(\log |x|)$ best).

## 3. Automated Regression Bisection ($O(\log n)$)

```bash
git bisect start HEAD <last_known_good_sha>
git bisect run <deterministic_test_cmd>
# Inspect the exact offending commit, then:
git bisect reset
```

Ensure `<deterministic_test_cmd>` exits `0` (good), `1` (bad), or `125` (unbuildable/skip).

**Preconditions for the $O(\log n)$ answer to be right:**
- **Deterministic predicate.** One wrong verdict sends plain bisection down the wrong half with no recovery. For a flaky test, wrap it as $T_m$ (§2) so a "good" verdict has a stated miss probability, or use Bayesian / flake-aware bisection (keep a posterior over culprit commits, stop at a stated threshold such as 0.95) and report that confidence.
- **Monotone history.** A single good→bad transition between the endpoints. Fix-then-rebreak histories or multiple independent culprits make the result *a* transition, not necessarily *the* cause.
- **Confirm the culprit:** test `<culprit>^` (good) and `<culprit>` (bad) directly, then revert the culprit on `HEAD` and re-run $T$ — an intervention, not just a correlation.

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
