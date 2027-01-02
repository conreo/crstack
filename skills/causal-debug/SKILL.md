---
name: causal-debug
description: Use when debugging any bug, crash, test failure, flaky async behavior, or regression — isolating the root cause via boundary bisection, delta debugging, or git bisect before proposing any fix.
---

# Causal Debugging & Fault Localization

## Overview

Symptom patching compounds bugs. Treat any failure on pipeline $P = f_k \circ \dots \circ f_1$ ($P(x) \neq y^*$) as a **causal search problem** — never mutate downstream code while an upstream invariant is already violated.

## Core Invariant

$$\text{No fix proposal before locating the earliest failing boundary } i^*$$

Find the **earliest index $i^*$** where precondition $\text{pre}_{i^*}(s_{i^*-1})$ holds but postcondition $\text{post}_{i^*}(s_{i^*})$ fails.

## Fault-Isolation Loop

1. **Deterministic Failing Predicate:** Read the full error/stack trace and recent changes (`git diff`). Construct a minimal reproducible command $T(x) \to \text{FAIL}$. If the failure is non-deterministic, **stabilize the trigger first** (pin seed/clock/ordering, or define $T$ as "fails at least once in $m$ runs" with $m$ chosen for a stated miss probability); only then shrink a large input via **delta debugging (`ddmin`)**, whose 1-minimality guarantee assumes a deterministic test.
2. **Boundary Bisection ($O(\log k)$ under a deterministic, monotone predicate):**
   - Enumerate all callers and downstream sinks before narrowing grep to the suspected cause. Check paths that could falsify it.
   - For multi-layer pipelines (CLI/API → service → DB/worker, CI → build → runtime), instrument inputs/outputs $(s_{i-1}, s_i)$ at each seam in **one** diagnostic run to locate $i^*$.
   - For regressions across history, run `git bisect run <predicate>` to localize the breaking commit in $O(\log n)$ steps. Bisection is correct only if the predicate is deterministic and history has a single good→bad transition; verify the answer by testing the culprit and its parent directly (and reverting it on `HEAD`). With a flaky predicate, repeat each step to a stated confidence or use Bayesian (flake-aware) bisection, and report that confidence.
   - For deep call stacks, trace the corrupt value backward to the first line that constructed or failed to reject it.
3. **Single-Hypothesis Falsification:** Form one falsifiable hypothesis about $f_{i^*}$, state the predicted observation, and verify it directly. Never bundle speculative edits.
4. **Origin Repair + Dual-Layer Guard:**
   - Write a failing regression test at the public seam (`prove-behavior`) capturing $T(x)$.
   - Fix at origin $i^*$ (never swallow downstream at $f_k$ with silent `try/except` or default fallbacks).
   - Guard both public ingress and the hazardous sink so alternate callers cannot reproduce the failure.
5. **Predicate Waits Over Sleeps:** For async/timing flakes, replace fixed `sleep(t)` calls with bounded predicate polling until condition $C(s)$ holds or timeout fails loudly.

## Convergence Bound & Representation Redesign (Stop Gate)

Trigger a **representation redesign** instead of local patching when either holds (excluding unrelated findings, nits, repeated runs of the same hypothesis, or unstabilized flakes):
- **3 consecutive falsified repair hypotheses** against stabilized $T(x)$ (do not attempt local patch #4), **or**
- **2 independently verified failed repairs or regressions** attributable to the same public invariant and earliest failing boundary $i^*$ (including across `adversarial-review` rounds).

**Clean-room recovery procedure:**
1. **Freeze the contract:** Keep only public behavior, causal constraints, failing inputs, and contract tests (preserve existing work on a branch/stash).
2. **Name the collapsed assumption:** Identify two distinct histories/inputs that the current state representation collapses together even though required outputs differ.
3. **Redesign from the frozen contract:** Propose one alternative representation without copying the broken implementation or attempted patches.
4. **Race both representations:** Run current vs. alternative on the exact same counterexamples and regression suite; adopt the alternative only if it clears $T(x)$ without weakening the contract (otherwise report the remaining contradiction and stop for human decision).

## Completion Law ($t_{\text{verify}} > t_{\text{edit}}$)

A bug is `FIXED` only when the original failing predicate $T(x)$ and full relevant suite execute *after* the final edit, exit `0`, and show zero hidden skips or swallowed errors.

## Live Production Outage Exception (Mitigate Before Root Cause)

On an active, non-reproducible production incident (elevated 5xx, OOM loop, saturation), **stop the bleeding first** (rollback, disable feature flag, shed load) after preserving minimal diagnostic telemetry (logs/metrics/heap/trace snapshot) — then run the fault-isolation loop offline on the captured evidence.

## Reference Files

- [references/fault-isolation-playbook.md](references/fault-isolation-playbook.md) — Boundary instrumentation, `ddmin` input shrinking, `git bisect run` patterns, and predicate-wait templates.
