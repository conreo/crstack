---
name: prove-behavior
description: Use when writing vertical-slice behavioral TDD tests at real module seams, proving a change's blast radius and core safety fact by running real code, eliminating tautological or mock-drifted tests, or vetting performance benchmarks before reporting numbers.
---

# Prove Behavior & Blast Radius

## Overview

Never declare work done because "it compiles," "looks right," or passes mocked-out tests. Prove every change against **real running code** using three focused disciplines: vertical-slice behavioral TDD, blast-radius safety proofs, and honest performance measurement.

## 1. Vertical-Slice Behavioral TDD (Autonomous)

Build features and bug fixes one **vertical slice** at a time (one failing test → minimal implementation → green → next slice):
- **Test at real module seams:** Assert observable inputs, outputs, state transitions, and error contracts through the public interface — never private helpers or internal call order. Tests must survive full internal refactors and fail loudly when real behavior breaks.
- **No horizontal slicing:** Do not dump 20 speculative tests up front before understanding the implementation. Let each green slice inform the next tracer-bullet test.
- **Autonomous seam selection:** Choose the cleanest public seam from the codebase architecture (`dependency-chop-shop` deep-module vocabulary) and state your seam choices in the report — do not block the human to ask permission on reversible internal seams.
- **Prevent vacuous passes:** Before randomized, property-based (PBT), fuzz or simulation runs, declare required branch and fault sites (`always`, `sometimes`, `reachable`). Count hits per site. Any missed site makes the run `UNKNOWN` or failed.
- **Kill three test anti-patterns** (see [references/tdd-and-blast-radius.md](references/tdd-and-blast-radius.md)):
  1. *Tautological tests:* recomputing expected values with the same formula as the code under test. Derive expected values from independent literals, specs, or reference oracles.
  2. *Mock drift:* mocking a collaborator with invented behavior the real dependency never produces. Use real local instances, recorded contracts, or contract-verified fakes.
  3. *Low-value test bloat:* keep permanent tests that guard real user-facing invariants or regressions types/lints miss; delete throwaway scratch repro scripts after citing their output.

## 2. Blast-Radius Safety Proof (Before Shipping Risky or Subtle Changes)

Listing callers via `grep` is not a blast-radius analysis. Find what breaks *beyond* the diff (wire formats, DB columns, async timing/teardown, third-party internals, downstream consumers) and climb the **Evidence Ladder** as far as is cheap:

| Level | Evidence | Trustworthiness |
|---|---|---|
| 1 | "I read it and think it's safe" | **Worthless alone** — never ship on Level 1 |
| 2 | Cited exact `file:line` (including dependency source) | Necessary context, still unproven |
| 3 | Step-by-step trace showing failure cannot reach | Good reasoning, still unexecuted |
| **4** | **Executed script/test importing real code that fails loud if wrong** | **Minimum bar for risky changes** |
| **5** | **Reproduced/verified in the running app / real environment** | **Gold standard for UI/runtime behavior** |

Identify **the one core fact the change is safe because of**, run a Level 4/5 check to prove it (or explicitly label it `UNPROVEN`), and separate **Confirmed Risks** from **Checked & Cleared**. For full-stack UI ↔ Backend slices, generate extremal payloads via `python3 -m crstack_gates contract fixtures <contract.json>` (`empty`, `max_bounds`, errors, role matrix) and run them against the real local server + live Chromium `audit-dom http://127.0.0.1:<port>` (Level 5 / **E4**). Levels 4–5 are *test* evidence (class **E4** in `formal-verify`'s evidence ladder): they show the fact held on the cases run, not for all inputs — report "verified on <cases>" and route to `formal-verify` when it must hold universally.

**Post-Edit Verification Law ($t_{\text{verify}} > t_{\text{edit}}$):** A claim of `FIXED` or `PASS` is valid only when the exact verification command ran *after* the final edit, exited `0` with no hidden skips, and its observed output satisfies the predicate.

## 3. Honest Benchmarks ("Explain the Number")

Before reporting or acting on any speedup, latency, memory, or throughput measurement:
1. **Verify the work actually happened:** Rule out dead-code elimination, cache hits, skipped validation, or error fast-paths.
2. **Identify the limiter:** State whether the run is CPU-, I/O-, lock-, allocation-, or network-bound.
3. **Ensure repeatability & apples-to-apples setup:** Warm up JITs/caches consistently, run multiple iterations, report median/spread (not a lucky single run), and confirm end-to-end relevance rather than an artificial micro-loop.

## Reference Files

- [references/tdd-and-blast-radius.md](references/tdd-and-blast-radius.md) — Concrete anti-pattern examples (tautologies, mock drift), blast-radius checklist, and benchmark vetting checklist.
