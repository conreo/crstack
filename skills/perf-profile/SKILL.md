---
name: perf-profile
description: Use when diagnosing slow code, high latency, memory bloat, or scaling bottlenecks — measuring before optimizing via Amdahl's law, empirical complexity exponents, flamegraphs, allocation/SQL profiling, and tail-latency order statistics.
---

# Measure-First Performance Profiling

## Overview

Guessing bottlenecks wastes complexity and often makes code slower. Optimize **only** after proving where time, allocations, or contention actually go using quantitative laws and reproducible measurements.

## Mathematical Laws

1. **Amdahl's Law (Ceiling Before Editing):**
   If a candidate hotspot accounts for fraction $f \in [0, 1]$ of end-to-end runtime, even an infinite ($k \to \infty$) speedup yields at most:
   $$S_{\max} = \frac{1}{1 - f}$$
   **Gate:** Do not optimize any component with $f < 0.10$ unless it directly dominates tail latency (`p99`) or memory OOM.

2. **Empirical Complexity Exponent (Catch Hidden $O(n^2)$):**
   Measure runtime $T(N)$ across geometric sizes $N \in \{N_0, 2N_0, 4N_0, 8N_0\}$ and compute the scaling exponent:
   $$\hat{\alpha} = \log_2 \frac{T(2N)}{T(N)}$$
   - $\hat{\alpha} \approx 1.0 \implies O(N)$ / $O(N \log N)$ (healthy).
   - $\hat{\alpha} \ge 1.8 \implies$ algorithmic $O(N^2)$ trap (nested scan, quadratic string/array copy, or N+1 queries) — fix the algorithm/index before micro-optimizing constants!

3. **Queueing & Tail Latency (Little's Law):**
   Mean latency hides saturation. As utilization $\rho = \lambda / \mu \to 1$, wait time $W \propto \frac{1}{\mu(1 - \rho)}$ diverges. Always measure **`p50`, `p95`, `p99`, and `IQR`** across $n \ge 7$ warmed iterations — never report a single best run or mean alone.

## Profiling-First Loop

Load [references/amdahl-and-profiling-playbook.md](references/amdahl-and-profiling-playbook.md) for concrete CPU, memory, SQL, and browser profiling commands.

1. **Freeze a Reproducible Workload:** Build a realistic end-to-end benchmark (with correctness assertions *inside* the loop so dead-code elimination or fast-fail bugs cannot fake a speedup).
2. **Classify the Active Limiter:** Identify which single resource caps throughput/latency:
   - **CPU / Cache:** flamegraph / `cProfile` / `perf` / `--cpu-prof` (compute $f$ per call tree).
   - **Memory / GC:** peak RSS, allocation rate (`tracemalloc` / heap snapshot).
   - **Database / I/O:** query count per request (N+1), `EXPLAIN QUERY PLAN` (`SCAN` vs `SEARCH USING COVERING INDEX`), lock waits.
   - **Concurrency / Contention:** mutex hold times, threadpool saturation, event-loop blocking.
3. **Target the Dominant Limiter Once:** Prefer algorithmic/data-structure fixes ($\hat{\alpha}: 2 \to 1$), batching/indexing, or specialization (`partial-evaluation`) over unreadable micro-hacks.
4. **Verify Apples-to-Apples (`prove-behavior`):** Re-run the exact same workload on before vs. after with identical inputs, warmup, and output verification. Report **median, p95, p99, peak memory, and Amdahl share $f$**; revert any change whose gain is within measurement noise.

## Reference Files

- [references/amdahl-and-profiling-playbook.md](references/amdahl-and-profiling-playbook.md) — Ready-to-run CPU, memory, SQL `EXPLAIN`, geometric scaling, and order-statistic benchmark recipes.
