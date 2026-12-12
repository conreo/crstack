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
        p95 = sorted(times)[int(0.95 * (reps - 1))]
        alpha = math.log2(med / prev_t) if prev_t and prev_t > 0 else float("nan")
        print(f"N={n:6d}  median={med:7.2f}ms  p95={p95:7.2f}ms  alpha={alpha:.2f}")
        prev_n, prev_t = n, med
```

## 2. Fast Limiter Commands by Stack

- **Python CPU:** `python3 -m cProfile -s cumtime script.py | head -n 30`
- **Python Allocations:** `tracemalloc.start()` → `snap2.compare_to(snap1, "lineno")[:15]`
- **Node.js CPU / Heap:** `node --cpu-prof script.mjs` / `process.memoryUsage().heapUsed`
- **Linux Native (`perf`):** `perf stat -d <cmd>` (IPC, cache-misses, branch-misses)
- **SQLite / Postgres:** Prefix hot queries with `EXPLAIN QUERY PLAN` / `EXPLAIN (ANALYZE, BUFFERS)` — flag every `SCAN TABLE`, `USE TEMP B-TREE`, or `Seq Scan` on growing tables.

## 3. Before / After Reporting Table

| Metric | Before (median / p95) | After (median / p95) | Delta | Verified Output? |
|---|---|---|---|---|
| End-to-end latency | `... ms / ... ms` | `... ms / ... ms` | `...×` | Exact hash match |
| Peak RSS | `... MB` | `... MB` | `...%` | — |
| Scaling exponent $\hat{\alpha}$ | `2.01` ($O(n^2)$) | `1.04` ($O(n \log n)$) | Algorithmic | Checked $1\text{k}..8\text{k}$ |
