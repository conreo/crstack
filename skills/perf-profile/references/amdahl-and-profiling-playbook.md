# Amdahl, Complexity Scaling & Profiling Playbook

## 1. Geometric Complexity Probe ($\hat{\alpha} = \log_2(T(2N)/T(N))$)

```python
import math, statistics, time

def measure_scaling(fn, make_input, sizes=(1000, 2000, 4000, 8000), reps=7):
    prev_n, prev_t = None, None
    for n in sizes:
        inp = make_input(n)
        fn(inp)  # warmup
        times = []
        for _ in range(reps):
            t0 = time.perf_counter()
            out = fn(inp)
            assert out is not None  # prevent dead-code elimination
            times.append((time.perf_counter() - t0) * 1000.0)
        med = statistics.median(times)
        q1, _, q3 = statistics.quantiles(times, n=4)  # 7 reps support median/IQR, not p95/p99
        alpha = math.log2(med / prev_t) if prev_t and prev_t > 0 else float("nan")
        print(f"N={n:6d}  median={med:7.2f}ms  IQR={q3 - q1:6.2f}ms  alpha={alpha:.2f}")
        prev_n, prev_t = n, med
```

`alpha ≈ 1` covers both $O(N)$ and $O(N \log N)$ (for $N \log N$, $\hat{\alpha} = 1 + \log_2(1 + 1/\log_2 N) \approx 1.1$ at $N = 1000$); the estimate holds only on the measured sizes.

## 2. Tail-Latency Percentiles with Order-Statistic Confidence Intervals

Percentiles come from **per-request samples** (hundreds to thousands), not from a handful of benchmark repetitions. For $n$ i.i.d. samples sorted ascending $x_{(1)} \le \dots \le x_{(n)}$, the number of samples below the true $q$-quantile is $\text{Binomial}(n, q)$, giving a distribution-free interval:

```python
import math

def quantile_ci(samples, q=0.99, conf=0.95):
    """Distribution-free two-sided CI for the q-quantile from order statistics (assumes i.i.d. samples)."""
    xs, n = sorted(samples), len(samples)
    a = (1 - conf) / 2
    lo = hi = None
    cdf = 0.0  # running P[Binomial(n, q) <= k], one O(n) pass
    for k in range(n):
        cdf += math.comb(n, k) * q**k * (1 - q) ** (n - k)
        if cdf <= a:
            lo = k  # largest k with P[B <= k] <= a
        if hi is None and cdf >= 1 - a:
            hi = k  # smallest k with P[B <= k] >= 1 - a
    if lo is None or hi is None:
        return None  # too few samples for a valid bound — do not report this percentile
    return xs[lo], xs[hi]  # P[xs[lo] <= Q_q <= xs[hi]] >= conf
```

- **Minimum sample sizes** for the sample maximum to be a one-sided 95% upper bound ($q^n \le 0.05$): `p95` → 59, `p99` → 299, `p99.9` → 2,995; the two-sided interval above needs $q^n \le 0.025$ (`p99` → 368). Below that, do not print the percentile.
- **i.i.d. caveat:** latency series are autocorrelated (GC pauses, cache warm-up, noisy neighbours), so the true interval is wider; sample across independent runs/time windows and say so.
- **Coordinated omission:** a closed-loop client that waits for each response stops sending during a stall and under-samples exactly the slow period. Use an open-loop (fixed-rate) generator or back-fill expected-interval samples (e.g., HdrHistogram `recordValueWithExpectedInterval`).

## 3. Fast Limiter Commands by Stack

- **Python CPU:** `python3 -m cProfile -s cumtime script.py | head -n 30`
- **Python Allocations:** `tracemalloc.start()` → `snap2.compare_to(snap1, "lineno")[:15]`
- **Node.js CPU / Heap:** `node --cpu-prof script.mjs` / `process.memoryUsage().heapUsed`
- **Linux Native (`perf`):** `perf stat -d <cmd>` (IPC, cache-misses, branch-misses)
- **SQLite / Postgres:** Prefix hot queries with `EXPLAIN QUERY PLAN` / `EXPLAIN (ANALYZE, BUFFERS)` — flag every `SCAN TABLE`, `USE TEMP B-TREE`, or `Seq Scan` on growing tables.

## 3b. Access-Frequency & Hot/Cold Tiering Audit

Before tuning slow online stores, verify the data actually belongs in the hot tier:
- **Zero-read audit (Postgres example):** inspect `pg_stat_user_indexes` (`idx_scan = 0`) and `pg_stat_user_tables` (`seq_scan + idx_scan = 0`) over a full business cycle; drop unused indexes and demote zero-read tables to cold storage instead of scaling hardware.
- **Record-horizon chopping:** measure what fraction of live queries touch rows older than $H$ days (e.g., last 30–90 days). Partition or archive cold history out of the hot working set so hot indexes fit in RAM, keeping full history queryable in batch/cold storage.
- **Action-horizon check:** compare end-to-end job latency against the consumer's decision deadline (`compute_latency < action_horizon`); if a forecast/alert arrives after the event, simplify the model, parallelize, or cut scope rather than chasing 10% constant-factor tuning.

## 4. Before / After Reporting Table

| Metric | Before (median / IQR) | After (median / IQR) | Delta | Verified Output? |
|---|---|---|---|---|
| End-to-end latency | `... ms / ... ms` | `... ms / ... ms` | `...×` | Exact hash match |
| Peak RSS | `... MB` | `... MB` | `...%` | — |
| Tail (`p99`, n ≥ 299 requests) | `... ms [CI lo, hi]` | `... ms [CI lo, hi]` | `...×` | Open-loop load |
| Scaling exponent $\hat{\alpha}$ | `2.01` (quadratic) | `1.04` (linear or $n \log n$) | Algorithmic | Checked $1\text{k}..8\text{k}$ only |
