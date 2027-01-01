---
name: prove-behavior
description: Use when writing vertical-slice behavioral TDD tests at real module seams, proving a change's blast radius and core safety fact by running real code, eliminating tautological or mock-drifted tests, or vetting performance benchmarks before reporting numbers.
---

# Prove Behavior & Blast Radius

## Overview

Never declare work done because "it compiles," "looks right," or passes mocked-out example tests. Prove every change against **real running code** across five disciplines: vertical-slice behavioral TDD, property/fuzz & sabotage/mutation testing, bounded chaos & deterministic simulation (DST), hermetic E2E & blast-radius proofs, and honest benchmarks.

## 1. Vertical-Slice Behavioral TDD (Autonomous)

Build features and bug fixes one **vertical slice** at a time (one failing test → minimal implementation → green → next slice):
- **Test at real module seams:** Assert observable inputs, outputs, state transitions, and error contracts through the public interface — never private helpers or internal call order. Tests must survive full internal refactors and fail loudly when real behavior breaks.
- **No horizontal slicing:** Do not dump 20 speculative tests up front before understanding the implementation. Let each green slice inform the next tracer-bullet test.
- **Autonomous seam selection:** Choose the cleanest public seam from the codebase architecture (`dependency-chop-shop` deep-module vocabulary) and state your seam choices in the report — do not block the human to ask permission on reversible internal seams.
- **Kill test anti-patterns & audit suite hygiene** (see [references/tdd-and-blast-radius.md](references/tdd-and-blast-radius.md)):
  1. *Tautological tests:* recomputing expected values with the same formula as the code under test. Derive expected values from independent literals, specs, or reference oracles.
  2. *Mock drift:* mocking a collaborator with invented behavior the real dependency never produces. Use real local instances, recorded contracts, or contract-verified fakes.
  3. *Low-value test bloat:* keep permanent tests that guard real user-facing invariants or regressions types/lints miss; delete throwaway scratch repro scripts after citing their output.
  4. *Static test hygiene:* run `python3 -m crstack_gates test hygiene <tests>` on Python test suites to catch empty tests, tautological asserts, wall-clock `sleep()`, unseeded `random`, silent `except: pass`, and expired `compat: expires: YYYY-MM-DD` quarantines.

## 2. Property-Based Testing (PBT), Fuzzing & Sabotage / Mutation Testing

Load [references/pbt-mutation-chaos-and-e2e.md](references/pbt-mutation-chaos-and-e2e.md) for property catalogs, fuzzing targets, sabotage matrices, and gate schemas:
- **Properties over hand-picked examples:** For parsers, codecs, state transitions, pricing/math, and schedulers, test algebraic properties (round-trip `decode(encode(x)) == x`, idempotence, monotonicity/conservation, stateful command-model equivalence via `Hypothesis` / `fast-check` / `proptest`). Persist every shrunk counterexample as a permanent deterministic regression fixture. Run coverage-guided fuzzers (`cargo-fuzz`, `atheris`, `go test -fuzz`) on untrusted input decoders.
- **Sabotage testing (two forms — both E4):**
  1. *Test-suite sabotage (mutation / bug-seeding):* Deliberately plant realistic defects (flipped predicates, off-by-one bounds, dropped auth/idempotency guards, swallowed errors) or run diff-scoped mutation testing (`mutmut`, `Stryker`, `cargo-mutants`) and gate kill rate + diff-branch coverage with `python3 -m crstack_gates test mutation <report.json>`. Zero surviving critical saboteurs.
  2. *Byzantine / malicious sabotage:* Unlike accidental crashes, assume hostile actors or corrupted peers — test tampered payloads, replay attacks, corrupted WAL/checksums, spoofed timestamps, and rogue stale-lease workers failing closed.

## 3. Chaos Testing & Deterministic Simulation Testing (DST)

- **Hard safety boundary:** Never inject chaos or sabotage against shared, staging-with-real-data, or production environments without explicit user authorization and an automated abort/kill-switch. All autonomous runs stay inside **hermetic local sandboxes, ephemeral containers, or disposable test DBs**.
- **Chaos protocol:** Declare a **steady-state hypothesis** (e.g., zero lost commits, zero double-debits, bounded recovery time) → inject plausible runtime faults (`SIGKILL`/crash-mid-write, `SQLITE_BUSY`, timeouts, `429`/`503`, duplicate/reordered delivery, clock skew, disk full) → verify steady state recovers cleanly.
- **Prevent vacuous passes (seeded DST + predeclared reachability):** Before randomized, PBT, fuzz, or chaos runs, declare required branch/fault sites (`always`, `sometimes`, `reachable`) and injected faults under an explicit replayable seed, and fail closed with `python3 -m crstack_gates test reach <report.json>` (`UNKNOWN` exit `2` on zero visits or uninjected faults; `FAIL` exit `1` on invariant breaks or surviving saboteurs). Disable fault injection once to confirm the gate fails loudly.

## 4. Hermetic E2E Journeys, Migrations & Blast-Radius Proofs

Listing callers via `grep` is not a blast-radius analysis. Find what breaks *beyond* the diff (wire formats, DB columns, async timing/teardown, third-party internals, downstream consumers) and climb the **Evidence Ladder** as far as is cheap:

| Level | Evidence | Trustworthiness |
|---|---|---|
| 1 | "I read it and think it's safe" | **Worthless alone** — never ship on Level 1 |
| 2 | Cited exact `file:line` (including dependency source) | Necessary context, still unproven |
| 3 | Step-by-step trace showing failure cannot reach | Good reasoning, still unexecuted |
| **4** | **Executed script/test importing real code that fails loud if wrong** | **Minimum bar for risky changes** |
| **5** | **Reproduced/verified in the running app / real environment** | **Gold standard for UI/runtime behavior** |

Identify **the one core fact the change is safe because of**, run a Level 4/5 check to prove it (or explicitly label it `UNPROVEN`), and separate **Confirmed Risks** from **Checked & Cleared**. For full-stack UI ↔ Backend slices, run hermetic multi-step user journeys (isolated DB/state per worker, predicate waits — zero `sleep()`, failure trace/screenshot capture, quarantine expiry `compat: expires: YYYY-MM-DD`), generate extremal payloads via `python3 -m crstack_gates contract fixtures <contract.json>`, and run them against the real local server + live Chromium `audit-dom http://127.0.0.1:<port>` (Level 5 / **E4**). For schema/state upgrades, run real migration tests on **non-empty production-shaped seeded data**, mixed-version compatibility (old binary against migrated schema), and short soak runs for connection/FD/memory leaks. Levels 4–5 are *test* evidence (**E4**): report "verified on `<cases>`" and route to `formal-verify` when universal guarantees are needed.

**Post-Edit Verification Law ($t_{\text{verify}} > t_{\text{edit}}$):** A claim of `FIXED` or `PASS` is valid only when the exact verification command ran *after* the final edit, exited `0` with no hidden skips, and its observed output satisfies the predicate.

## 5. Honest Benchmarks ("Explain the Number")

Before reporting or acting on any speedup, latency, memory, or throughput measurement:
1. **Verify the work actually happened:** Rule out dead-code elimination, cache hits, skipped validation, or error fast-paths.
2. **Identify the limiter:** State whether the run is CPU-, I/O-, lock-, allocation-, or network-bound.
3. **Ensure repeatability & apples-to-apples setup:** Warm up JITs/caches consistently, run multiple iterations, report median/spread (not a lucky single run), and confirm end-to-end relevance rather than an artificial micro-loop.

## Reference Files

- [references/tdd-and-blast-radius.md](references/tdd-and-blast-radius.md) — Concrete anti-pattern examples (tautologies, mock drift), reachability assertions, blast-radius checklist, and benchmark vetting checklist.
- [references/pbt-mutation-chaos-and-e2e.md](references/pbt-mutation-chaos-and-e2e.md) — Property-based testing & fuzzing catalog, Chaos vs. Sabotage decision matrix, DST/reachability/mutation/hygiene `crstack-gates` schemas, hermetic E2E flake discipline, and seeded migration/soak checks.
