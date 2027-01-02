# Formal Tool Selection & Sync-Commit Template

## 0. Evidence Classes (Shared Vocabulary for Every Skill)

Every "proved" / "verified" / "PASS" claim names **its class, the model it is about, and the model↔code link**:

| Class | Evidence | What it licenses you to say |
|---|---|---|
| **E1** | Machine-checked **universal** proof (Lean/Rocq/Dafny/Verus kernel or verifier; all inputs, all traces) | "Proved for all … of *this model*" |
| **E2** | Machine-checked **single instance** or independently checked certificate (SAT witness, UNSAT proof, topological rank, inductive invariant set, `decide` on literals) | "Proved for this instance" |
| **E3** | **Exhaustive** check over a stated finite model (explicit-state BFS, TLC, bounded model checking with explicit bounds) | "No violation within bounds `N=…`" |
| **E4** | **Empirical** test on real code (differential, property-based, fuzz, mutation, benchmark) | "Not falsified on these samples" |
| **E5** | Heuristic, fitted estimate, or statistical gate resting on stated assumptions | "Estimated … assuming …" |

- **E4 arithmetic (rule of three):** zero failures in $n$ independent random cases bounds the failure rate at $\le 3/n$ (95%) **under the sampling distribution only** — 1,000 cases ⇒ $`\le 0.3\%`$, and nothing about inputs the generator never produces.
- **An LLM's opinion (including a reviewer model's) is never evidence** of correctness or equivalence; it only proposes what to check.
- **Model↔code link:** a proof binds the *model*. State how the model is tied to shipped code — the checker imports the real code, both are generated from one table, or an exhaustive/differential test compares them — or label the link `TRUSTED (unchecked)`.
- Never round a class up: E3 is not "for all", E4 is not "proved", a certificate for one config is not a theorem about the product line.

## 1. Tool Selection Matrix

| Target Property | Preferred Tool | Why |
|---|---|---|
| In-process concurrent interleavings, leases, retries, idempotency (Python/JS/Go/Rust) | **Direct-code explicit-state BFS** importing real code | Zero model-code drift; explores every bounded interleaving exhaustively in milliseconds; zero external toolchain friction |
| Multi-node / distributed protocols, crash-recovery designs, temporal liveness (`<>`, `[]`) | **TLA+ / TLC** (`python3 -m crstack_gates contract prove-tla [spec.tla] [--cfg <spec.cfg>] [--mutant <broken.tla>]`) | Industry standard for protocol state spaces; catches subtle liveness & split-brain races; `crstack-gates` wraps TLC with frozen-SHA, deadlock, constraint, trivial-`TRUE`, and dead-action anti-cheat checks + Mermaid counterexamples |
| Rust/C/C++ unsafe code, overflow, slice bounds, panic freedom | **Kani (Rust) / CBMC (C)** | Bit-accurate symbolic/bounded model checking directly on real code |
| Constraint solving, arithmetic/bitvector/policy equivalence | **Z3 / SMT** | Decides universal quantifier-free formulas over exact integer/bitvector/real theories |
| Unbounded inductive theorems, compiler/PE soundness | **Lean 4** | Machine-checked proofs for all sizes $n$ (E1); gate with §3 anti-cheat (`propext`, `Classical.choice`, `Quot.sound` only). Prefer the automated tier first (`omega`, `grind`, `bv_decide`, Dafny/Verus/SMT) and pin the toolchain version |
| High-level app code with no sound verifier | **Property / differential fuzzing** (Hypothesis, fast-check, proptest) | Honest **E4** fallback running real code across thousands of generated cases — report it as tested, never as proved |

### 1b. Constrained Optimization Contract (Formulate Before Heuristics)

Use when coupled decisions compete for resources or affect each other's feasibility (scheduling, packing, allocation, routing, configuration) or whenever an optimality claim is made; skip for ordinary non-optimization code:

```text
Variables & domains         : <decision variables, integer/real/bool domains>
Hard constraints & units    : <explicit inequalities/invariants with units>
Objective, dir & tie-breaks : <min|max expression + deterministic tie-break>
Instance bounds & budget    : <problem size, solver/search budget>
Method & feasibility check  : <exact alg / DP / branch-and-bound / SAT-SMT-MILP / heuristic + independent validator>
Result & gap                : incumbent | valid bound | absolute gap (U - L) | evidence class (E1-E5)
Model-to-code link & gaps   : <how solver model binds to runtime code + exclusions>
```

- **Bounds & gaps:** For **minimization**, the best feasible incumbent is the upper bound $U$ (need a valid lower bound $L$ to certify $U - L$). For **maximization**, the incumbent is the lower bound $L$ (need a valid upper bound $U$). If no valid dual/exact bound is computed, report `gap unknown` — a feasible solution alone never certifies optimality.
- **Heuristics require an oracle:** Never accept an unproved greedy or black-box heuristic without running an independent small-instance exact oracle (exhaustive enumeration/DP/solver) or counterexample search, reporting empirical results honestly as **E4**.
- **`crstack-gates` SAT pitfall:** When encoding discrete optimization over `crstack_gates.compose_gate`, call `solve_feature_model(...)` and validate witnesses independently rather than `compose feature-check`, because `feature-check` also fails (exit `1`) on dead features even when a strict-improvement model is satisfiable.

## 2. Explicit-State BFS Design Checklist (Zero Model-Code Drift)

When writing a direct-code model checker:
1. Canonicalize the full mutable state `(ledger_state, worker_pcs, clock)` into an immutable hashable key so BFS deduplicates visited states cleanly.
2. Model every realistic non-atomic boundary explicitly (e.g., worker pause between `can_settle` and `settle`, clock ticks past `lease_exp`, duplicate/retried messages, worker crash/restart).
3. Use **BFS** (not random DFS) so the first violation discovered is guaranteed to be the **shortest counterexample path**.
4. Check the invariant after every atomic transition and print: exact trace steps, state/transition counts explored, and the violated assertion.
5. Include an automated **able-to-fail** test proving the checker catches broken implementations and exhaustively passes (`0` violations) on a fixed reference implementation.

### Concurrent histories and trace refinement

- **Wing–Gong linearizability:** Pair invocations and responses by operation ID. Backtrack over sequential spec steps matching observed results, preserving precedence whenever one call completes before another begins. For each indeterminate `:info`, explore both omitting it and completing it legally after invocation, even after the timeout. Return a witness order, a failing history after exhaustive rejection, or `UNKNOWN` on budget exhaustion.
- **Model→SUT conformance:** Reset the real system under test (SUT) to the modeled initial state. Replay inputs, schedules and faults. After each step, retain all model paths consistent with the observed result and abstracted state. An empty set signals divergence. Save the first failing prefix and seed. Report the model↔code link as E4 for sampled traces, even if the model check was exhaustive.

## 3. Spec Validation & Mechanical Anti-Cheat Gate

A green verifier answers "does the proof check?", not "is this the right statement about the real code?". Naive agent-plus-verifier loops accept buggy programs almost as often as correct ones, so stage the work and gate it mechanically.

**Before proving — validate the spec:**
1. **Vacuity:** the precondition is satisfiable, the postcondition is not `true` / missing, and the invariant excludes at least one concrete bad state you can name.
2. **Spec mutation:** negate or weaken each clause and seed a known bug; the check must now fail (spec-side twin of the able-to-fail check).
3. **Freeze the statement:** record the theorem/invariant text (or its hash) before proof search. The proving step may not edit it; diff the final statement against the frozen one.
4. **Hunt a counterexample first:** bounded model checking or property-based testing against the frozen spec; only then attempt the proof. `unknown` (neither proved nor refuted within budget) is a valid, reportable verdict.

**After proving — reject cheats mechanically (script it; never eyeball):**

| Tool | Reject on any occurrence of |
|---|---|
| Lean 4 | `sorry`, `admit`, new `axiom`, `native_decide`, `opaque`, `implemented_by`, `unsafe`; enumerate **every** theorem in the file (not a hand-kept list), run `#print axioms` on each, allow only `propext`, `Classical.choice`, `Quot.sound`; fail on any `declaration uses 'sorry'` warning |
| Dafny | `assume`, `{:axiom}`, `{:verify false}`, `{:extern}`, bodyless lemmas, `expect` standing in for a proof |
| Verus | `assume`, `admit`, `#[verifier::external_body]`, `#[verifier::external]`, `assume_specification` on covered code |
| Rocq | `Admitted`, `admit`, new `Axiom` / `Parameter`; check `Print Assumptions` |
| TLA+ / model checkers | Weakened invariant, shrunk constants/bounds, added state constraints, or disabled actions relative to the frozen spec |
| SMT / Kani / CBMC | `assume` narrowing the input domain, lowered unwind bounds, `timeout`/`unknown` reported as pass |

**Product-code edits during proving are suspect:** rewriting the program until the property is trivially true (e.g., never reaching the hard path) is reward hacking. Log every product edit made while proving, show which inputs change behaviour, and get it reviewed as a behaviour change.

**Report three numbers, never one:** (1) *verifier acceptance* — the tool exited clean under the gate above; (2) *spec binding* — the theorem mentions the real implementation (or its checked model) and a spec-defined predicate; (3) *semantic fidelity* — hidden tests / reference behaviour still agree.

## 4. Project-Local Verify Skill Template

Save inside the target repo (e.g., `.agents/skills/verify-<area>/SKILL.md`):

```markdown
---
name: verify-<area>
description: Use when editing <covered files/symbols> to verify <plain-English invariant>.
---

# Verify <Area>

- **Property:** <One plain sentence stating the guarantee and the user harm if broken>
- **Tool:** <Exact tool + pinned version>
- **Evidence class:** <E1–E5 per §0> — **Model↔code link:** <imports real code | generated from one table | differential test | TRUSTED>
- **Covered code:** `<path/to/file.py:Class.method>`, ...
- **Sync commit:** `<git SHA or sha256 of covered files>`
- **Verified scope & bounds:** <Exact workers/time/inputs checked>
- **Out of scope (not verified):** <Explicit exclusions>

## Run
```bash
<single deterministic verification command>
```

## On Code Change
1. Check `git diff <sync_commit>..HEAD -- <covered files>`.
2. If modeled steps changed, update the verifier from the code (never weaken the property).
3. Run the command. If it fails, replay the counterexample against real code to distinguish a real bug from model drift.
4. If it passes after an update, temporarily inject a deliberate break to confirm the check still catches violations, re-run the anti-cheat gate, then revert the break and advance `Sync commit`.
```
