# Jones, Gomard, and Sestoft (1993): Partial Evaluation Reference

Primary source: Neil D. Jones, Carsten K. Gomard, and Peter Sestoft, *Partial Evaluation and Automatic Program Generation* (Prentice Hall, 1993; open-access PDF at `https://www.cs.utexas.edu/~novak/jonesgomardsestoft.pdf`).

## Contents

1. Core Equations & Terminology
2. Binding-Time Analysis (BTA), Divisions & Congruence
3. Online vs. Offline Partial Evaluation
4. Program Specialization Mechanics (Polyvariance, Memoization, Transition Compression)
5. Avoiding Duplication & Imperative Side Effects
6. Partially Static Structures
7. Binding-Time Improvements (BTIs)
8. Termination, Generalization & Widening
9. Speedup, Obliviousness & Jones Optimality

---

## 1. Core Equations & Terminology (Ch. 1, Ch. 4)

A partial evaluator (`mix`, from "mixed computation") takes a subject program $p$ and its static input $s$ and produces a residual program $p_s$:

$$p_s = \llbracket \text{mix} \rrbracket(p, s)$$

**Mix Equation (Correctness Criterion):**

$$\llbracket p_s \rrbracket(d) = \llbracket \llbracket \text{mix} \rrbracket(p, s) \rrbracket(d) = \llbracket p \rrbracket(s, d)$$

The equation is required **whenever both sides are defined**: `mix` may itself diverge on $(p, s)$ (§8), and a residual program may terminate or fail differently from $p$ where specialization discarded or reordered a diverging/raising static computation. It is a criterion to be established per specialization (proof, bounded check, or test — see `verification-playbook.md` §0), not a property any ad-hoc or LLM-performed specialization has by default.

- **Subject program ($p$):** The general-purpose program/interpreter being specialized.
- **Static input ($s$):** Known at specialization time (config, schema, grammar, source program, AST, feature flags, dependency API slice).
- **Dynamic input ($d$):** Unknown until runtime (request payload, database rows, sensor vector, user actions).
- **Residual program ($p_s$):** The specialized output program that depends only on $d$.
- **Generating extension ($p\text{-gen}$, Ch. 5.8):** A program dedicated to specializing $p$ — given any $s$, $\llbracket p\text{-gen} \rrbracket(s) = p_s$.

## 2. Binding-Time Analysis (BTA), Divisions & Congruence (Ch. 4.4, Ch. 5.2, Ch. 8)

A **division** classifies every program variable/expression as Static (`S`), Dynamic (`D`), or Partially Static (`PS`).

- **Uniform division:** One classification per variable across the whole program (simpler; sufficient when variables don't switch roles).
- **Pointwise / polyvariant division:** Different classifications per program point or call site (handles variables that start static and later hold dynamic values).
- **Congruence requirement:** A division is *congruent* iff every variable/expression whose value can depend on a `D` value is itself classified `D`. Violating congruence causes specialization-time crashes (trying to evaluate an unknown value) or unsound freezing of runtime data.

## 3. Online vs. Offline Partial Evaluation (Ch. 7)

| Mode | How Decisions Are Made | Strengths | Risks |
|---|---|---|---|
| **Offline PE** | Pre-phase BTA annotates every operation as `S` or `D`; specializer blindly obeys annotations | Predictable, fast, clean self-application (2nd/3rd Futamura projections) | Conservative if BTA lacks PS/BTIs |
| **Online PE** | Specializer inspects concrete values on the fly while symbolically executing | More precise on data-dependent branches | Harder to bound termination & code size; prone to infinite unfolding without history checks |

When an LLM acts as `mix`, it naturally behaves like an **online** partial evaluator — which makes explicit **offline-style BTA first** (Phase 1) essential to avoid sloppy congruence mistakes, silent semantic drift, and runaway unrolling.

## 4. Program Specialization Mechanics (Ch. 4.4–4.5)

Classic specialization (`mix` worklist algorithm):
1. Maintain a `pending` queue of specialized program points `(label, static_store)` and a `marked` set of already-generated points.
2. Pop `(pp, vs)` from `pending`, symbolically reduce its block using static values `vs`, and emit residual code for `D` statements.
3. **Polyvariant specialization:** The same source function `f` can generate multiple specialized variants `f_s1`, `f_s2` for distinct static contexts `s1`, `s2`.
4. **Memoization:** Before generating `(f, vs)`, check `marked`. If already generated, emit a call/jump to the existing specialized function instead of regenerating.
5. **Transition compression:** Compress chains of static-only basic blocks/calls into straight-line residual code.

## 5. Avoiding Duplication & Imperative Side Effects (Ch. 10.3, Ch. 11)

### Occurrence Counting & Residual `let_d` (Similix, Ch. 10.3)
Before unfolding a call `f(e)` where `e` is dynamic:
- Count how many times parameter `x` can appear in the specialized body of `f`.
- If `e` is `S`, or `e` is pure and `x` occurs at most once (`<= 1`) in non-loop residual code, you may unfold (`let_s`).
- If `x` occurs `> 1` times, or occurs inside a residual loop, or `e` may trigger side effects/exceptions/I/O, emit a residual binding (`let_d`): `tmp = e; ... tmp ... tmp ...`.
- **Zero-occurrence warning:** If `x` occurs `0` times in the body, dropping a *side-effecting* argument `e` changes program semantics! Keep `e` evaluated for its effect if impure.

### Imperative State Separation (C-mix, Ch. 11)
- Partition mutable state into static state (evaluated & eliminated at specialization time) vs. dynamic state (residualized).
- Beware **aliasing**: if a pointer/reference may alias a dynamic object, treat writes through it as dynamic.
- Preserve exact ordering of dynamic mutations, I/O, and exception raises.

## 6. Partially Static Structures (Ch. 10.6, Ch. 15.4)

Many real-world objects are neither wholly static nor wholly dynamic — e.g.:
- An interpreter environment `env = [("x", dyn_val1), ("y", dyn_val2)]`: static list of static variable names paired with dynamic runtime values.
- A config-driven record/schema: fixed keys and types (`S`), runtime field values (`D`).
- A component tree or query plan: fixed topology (`S`), runtime props/bind parameters (`D`).

Instead of pessimistically tainting the whole object as `D`, split it into static metadata (folded away at specialization time) and flat dynamic scalar variables or dense arrays (eliminating runtime hash-map lookups and allocations).

## 7. Binding-Time Improvements (BTIs, Ch. 12)

When BTA classifies too much computation as `D`, rewrite the subject program *equivalently* to expose static structure:

1. **Bounded Static Variation — "The Trick" (Ch. 12.2):**
   - Suppose `d` is dynamic, `d in F` where `F` is a small static finite set, and context `C[d]` could fold if `d` were static.
   - Rewrite `C[d]` to iterate/dispatch over each `s in F`: `if d == s1: C[s1] elif d == s2: C[s2] ...`.
   - Classic payoff: specializing a regex matcher to a fixed regex produces a **DFA** (each derivative state is static).
2. **Continuation-Passing Style / Context Pushing (Ch. 12.3):**
   - Rewrite `static_op(if dyn_cond then s1 else s2)` into `if dyn_cond then static_op(s1) else static_op(s2)`.
   - Eliminates runtime `static_op` and unlocks further downstream constant folding.
   - Caution: avoid indiscriminate CPS when `static_op` is huge (code duplication).
3. **KMP-Style Test Separation (Ch. 12.1):**
   - When matching a static pattern against a dynamic stream, compute static prefix/failure info from the static pattern alone instead of re-testing against the dynamic stream on mismatch.
4. **Eta Conversion & Algebraic Simplification (Ch. 12.4–12.5):**
   - Wrapping/unwrapping higher-order functions or rewriting via free theorems/associativity (only when algebraically sound — watch float non-associativity!) exposes static structure.

## 8. Termination, Generalization & Widening (Ch. 14)

Partial evaluation has **two** distinct non-termination hazards:

1. **Infinite unfolding:** Unfolding recursive calls whose stopping condition is `D` (e.g., traversing a runtime tree or stream). Never emit code without folding back into a residual recursive/looping function.
2. **Infinite specialization (unbounded static variation):** Memoizing `(f, vs)` when a static variable in `vs` grows without bound under a `D` conditional (e.g., `depth + 1` or an accumulating list/string built inside a dynamic loop). This generates infinitely many residual functions `f_0, f_1, f_2, ...`.

**Remedies:**
- Classify static parameters as **decreasing** (bounded recursion over a finite static AST/config → safe to unfold/specialize) vs. **increasing/unbounded** under `D` control (must be **generalized**).
- **Generalization (widening):** Demote the offending static variable to `D` (pass it at runtime) while keeping any fixed static cap (`max_depth = 50`) folded as a constant.
- **Code-size budget:** Even finite static variation (e.g., unrolling a 50-level loop or 500-way branch) can hurt instruction cache and readability; generalize when specialization bloat outweighs interpretive overhead.

## 9. Speedup, Obliviousness & Jones Optimality (Ch. 6, Ch. 13.2)

- **Oblivious programs (Ch. 13.2):** Control flow depends *only* on `S` inputs (never branches on `D`). Specialization mirrors a single straight-line execution, terminates iff `p` terminates on `s`, and produces linear, predictable residual code (e.g., fixed-size matrix kernels, fixed JSON validators, fixed template renderers).
- **Non-oblivious programs:** Control flow depends on `D` (interpreters, matchers, state machines). Requires memoization + generalization.
- **Jones Optimality (Ch. 6.4):** A partial evaluator `mix` is *optimal* if specializing a self-interpreter `sint` on a program `p` yields `p' = [[mix]](sint, p)` with $t_{p'}(d) \le t_p(d)$ for all $d$ — i.e., **100% of interpretive overhead is removed**. Use this as the benchmark for residual cleanliness: if residual code still contains AST nodes, op-code strings, or unused lookup tables from `p`, specialization is incomplete.
