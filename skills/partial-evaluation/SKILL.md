---
name: partial-evaluation
description: Use when specializing an internal interpreter, rule engine, parser, or parameterized function for fixed static inputs (config, schema, AST, flags) into lean standalone residual code without breaking equivalence, duplicating side effects, or causing code blowup.
---

# Partial Evaluation

## Overview

Partial evaluation (`mix`) specializes a two-argument program $p(s, d)$ with respect to its known **static** input $s$ to produce a lean **residual program** $p_s(d)$ with zero runtime dependency on $s$:

$$\llbracket \text{mix} \rrbracket(p, s) = p_s \quad \text{such that} \quad \forall d \in \text{Domain},\ \llbracket p_s \rrbracket(d) = \llbracket p \rrbracket(s, d)$$

Grounded in Jones, Gomard, and Sestoft (*Partial Evaluation and Automatic Program Generation*, 1993), this skill replaces ad-hoc manual inlining with a disciplined 5-phase specialization workflow that preserves semantics, prevents side-effect duplication and code explosion, and **tests** equivalence with a persistent differential oracle.

The equation is the correctness *criterion*, not something the workflow proves: it holds wherever both sides are defined (JGS: `mix` itself may fail to terminate, and unfolding can change termination/error behaviour), and program equivalence is undecidable in general. A differential oracle is empirical evidence (class **E4** in `formal-verify`'s evidence ladder) — report it as "not falsified on N cases", never as "proved equivalent".

## When to Use

**Use when:**
- Specializing an interpreter, rule engine, query evaluator, validator, parser, template renderer, or heavily configured function for fixed config/schema/rules/flags.
- Eliminating abstraction and dispatch overhead ("aggressive semantic inlining") to reach Jones Optimality (zero residual interpretive overhead).
- Refactoring generic code whose static structure (schema, finite enums, DAG, static config) is mixed with dynamic runtime values.

**Use a companion skill instead when:**
- Auditing and ripping out third-party libraries, frameworks, or DB layers from an application (security/ACID/anti-DoS guardrails) → use `dependency-chop-shop`.
- Deciding whether to compile a DSL/prompt once (1st projection), build a reusable compiler/generating extension (2nd projection), build a compiler-generator (3rd projection), or specialize ML weights (1st-projection style) → use `futamura-projections`.

**Do not use when:**
- Almost all inputs vary dynamically on every call and static configuration adds negligible overhead.
- Runtime dynamic flexibility (hot-reloading arbitrary unseen specs per request) is required without a recompilation step (consider 2nd projection caching in `futamura-projections`).

## The Five-Phase Workflow

Execute all five phases in order. Do not skip directly to hand-rewriting residual code.

### Phase 1: Binding-Time Analysis (BTA) & Congruence

Classify every input, config field, variable, and data structure before editing code:

| Binding Time | Symbol | Meaning | Specialization Action |
|---|---|---|---|
| **Static** | `S` | Known and fixed at specialization time | Evaluate now; fold away completely |
| **Dynamic** | `D` | Unknown until runtime | Residualize; emit code that runs at runtime |
| **Partially Static** | `PS` | Composite structure with static skeleton/keys and dynamic values | Split structure: fold static skeleton, residualize only dynamic leaves |

**Congruence invariant (JGS Ch. 4.4):** Any expression that depends on a `D` value must be classified `D`. Never silently freeze dynamic state, timestamps, random values, or external I/O results as `S`.

Record a concise **Binding-Time Division Table** (variable → `S`/`D`/`PS` → justification) plus any **domain preconditions** required for specialization (e.g., input types, numeric ranges, immutability of static tables).

### Phase 2: Binding-Time Improvements (BTIs)

If naive BTA leaves too much code classified `D`, apply JGS Ch. 12 Binding-Time Improvements *before* specializing:

1. **Split Partially Static Data (Ch. 10.6):** Separate static keys, column names, AST nodes, or environment slots from dynamic values so lookups resolve to direct variables or offsets at specialization time.
2. **Bounded Static Variation — "The Trick" (Ch. 12.2):** When a dynamic variable $d$ is guaranteed to belong to a small finite static set $F$ (e.g., allowed regions, opcodes, states, enum variants), emit an explicit dispatch over $s \in F$ so every branch treats the value as static $s$ and folds downstream tables/logic.
3. **Context Pushing / CPS (Ch. 12.3):** When a static computation wraps a dynamic conditional — e.g., `base_factor * (1.25 if tier == "vip" else 1.0)` — push the static context inside the branches (`250.0 if tier == "vip" else 200.0`).
4. **Test Reordering / KMP-DFA Staging (Ch. 12.1):** Separate static pattern/rule checks from dynamic input checks so static structure compiles into a state machine or direct branch tree rather than re-interpreting the pattern per element.

Load [references/jones-gomard-sestoft.md](references/jones-gomard-sestoft.md) when working with recursive interpreters, higher-order functions, imperative mutable state, or tricky BTIs.

### Phase 3: Controlled Specialization

Transform `p(s, d)` into `p_s(d)` under four strict safety rules:

1. **Eliminate all `S` overhead:** Unroll loops over static collections, evaluate static conditionals, prune unreachable branches and unused static tables (dead-code elimination), and strip all runtime dependencies on the static artifact (e.g., `config.json`, original interpreter).
2. **Prevent Duplication & Preserve Side Effects (`let_d`, Ch. 10.3 & Ch. 11):**
   - Count occurrences of every `D` expression in the residual output.
   - If a `D` expression appears **more than once** or can have **side effects** (I/O, network/DB calls, mutable counters, exceptions, non-determinism), bind it once in a residual local variable (`let_d`) before referencing it.
   - Never reorder dynamic side effects or dynamic exceptions relative to each other.
3. **Guarantee Termination & Bound Code Size (Ch. 14):**
   - **Never** unfold recursion whose termination depends on `D` input (infinite unfolding).
   - **Memoize** polyvariant specializations by `(function, static_args)` so identical static contexts share one residual function.
   - **Generalize (widen)** any `S` parameter that grows unboundedly under `D` control (e.g., tree depth `depth + 1`, running accumulator) by demoting it to `D` while keeping static bounds (`depth > 50`) folded as constants.
4. **Preserve Low-Level Semantics:**
   - **Floating point:** IEEE-754 addition/multiplication is not associative — `(a + b) + c` can differ from `a + (b + c)`, and compensated sums (e.g., Python's `sum([...])`) differ from naive `+=` loops. Preserve evaluation grouping unless explicitly relaxing precision.
   - **Error/type semantics:** Replacing a hash-table lookup `table.get(x)` with `if x == "a": ...` changes behavior on unhashable `x` (silently returns fallback instead of raising `TypeError`). Either guard/preserve the exact error behavior or document the domain precondition explicitly.
   - **Exception precedence:** Preserve the order in which validation/depth/key checks can fail.

### Phase 4: Document the Residual Contract

Include a concise header comment or section stating:
- **Eliminated static inputs:** Exact config/schema/interpreter dependencies removed.
- **Preserved invariants:** Exact return values, side-effect call counts, exception ordering, IEEE-754 parity.
- **Specialization domain preconditions:** Assumptions under which $\llbracket p_s \rrbracket(d) = \llbracket p \rrbracket(s, d)$ holds (e.g., `tier` is hashable or `x >= 0`).
- **Intentional semantic tightenings (if any):** Explicitly separated from exact parity (never silently alter behavior and claim "identical").

### Phase 5: Equivalence Evidence & Speedup Verification

Persist a runnable verification script alongside the residual code (do not rely on ephemeral inline checks). Load [references/verification-playbook.md](references/verification-playbook.md) for the complete checklist and the **equivalence evidence ladder** — climb as high as is cheap: (1) machine-checked refinement proof for a restricted fragment, (2) bounded/exhaustive checking with explicit bounds (the whole domain when static dispatch makes it finite), (3) differential/property testing in lockstep, (never) an LLM's judgement that two programs "look equivalent". Minimum bar:
1. **Standalone isolation test:** Import/execute `p_s` in a clean environment confirming zero dependency on `p` or static input files.
2. **Static artifact check:** Confirm no dead static branches, interpreter dispatch tokens, or duplicated side-effect call sites remain.
3. **Differential oracle ($\llbracket p_s \rrbracket(d) = \llbracket p \rrbracket(s, d)$):** Compare `p_s(d)` directly against `p(s, d)` on exhaustive boundaries, error/exception precedence, side-effect counts, float edge cases, and randomized fuzz inputs (`>= 1,000` cases). Show the generator actually reaches every residual branch (coverage of `p_s`), and state the bound it buys: 0 failures in $n$ random cases ⇒ failure rate $\le 3/n$ at 95% *under that generator's distribution only*.
4. **Benchmark:** Measure `p(s, d)` vs `p_s(d)` across realistic input shapes to confirm genuine speedup (no accidental slowdown or code-bloat regression).

## Worked Example (BTI + `let_d` + Generalization)

**Before — generic interpreter `p(cfg, req, svc)`:**
```python
def price(cfg, req, svc):
    scale = cfg["base_scale"] * 2                           # S
    bonus = scale * (1.25 if req["tier"] == "vip" else 1.0) # S wrapping D (CPS BTI!)
    surcharge = cfg["surcharges"][req["region"]]            # D in finite static set (The Trick!)
    def add_tax(amt, rate):                                 # uses rate twice!
        return round(amt * rate), round(rate * 100, 2)
    tax, pct = add_tax(req["net"] + surcharge + cfg["fee"], svc.fetch_rate(req["region"]))
    return {"tax": tax, "pct": pct, "bonus": bonus}
```

**After — residual `p_cfg(req, svc)` for `base_scale=100, fee=250, allowed=("US","EU")`:**
```python
def price_specialized(req, svc):
    bonus = 250.0 if req["tier"] == "vip" else 200.0        # CPS context pushed into branch
    region = req["region"]
    if region == "US":                                      # The Trick: finite static dispatch
        surcharge = 100
    elif region == "EU":
        surcharge = 350
    else:
        raise KeyError(region)
    taxable = req["net"] + surcharge + 250                  # Left-to-right float order preserved
    rate = svc.fetch_rate(region)                           # let_d: side-effecting D bound once
    return {"tax": round(taxable * rate), "pct": round(rate * 100, 2), "bonus": bonus}
```

## Red Flags & Common Mistakes

| Rationalization / Mistake | Why It Breaks | Fix |
|---|---|---|
| "Just inline `fetch_rate(region)` into both uses" | Duplicates billable/stateful side effects & doubles work | Insert `let_d` residual binding (`rate = ...`) whenever occurrence count > 1 or side-effecting |
| "Unroll the recursive function up to `max_depth=50`" | Causes 50x code blowup and breaks instruction cache | Generalize `depth` to `D`; keep `50` as a static constant bound |
| "`(a + b) + c` equals `a + (b + c)`" | False in IEEE-754 floats; fuzzing will catch rounding drift | Keep original grouping and compensated summation unless precision relaxation is declared |
| "Replace dict lookup with `if/elif`, same thing" | Unhashable keys raise `TypeError` in dict, fall through in `if/elif` | Guard hashability or explicitly state domain precondition in the Residual Contract |
| "It's obviously equivalent; I ran a quick one-liner" | Ephemeral checks miss corner cases, exception order, and regressions | Always persist a differential test suite checking $\llbracket p_s \rrbracket(d) = \llbracket p \rrbracket(s, d)$ |
| "1,000 fuzz cases passed, so equivalence is proved" | Testing is E4 evidence; unsampled inputs and unreached residual branches are unconstrained | Report the evidence class + generator coverage; exhaust the domain or prove a restricted fragment when the stakes need more |
| "Specialization stalls because `d` is dynamic" | Missed a Binding-Time Improvement | Apply JGS Ch. 12 BTIs: split PS data, The Trick, CPS context pushing, or test reordering |

## Reference Files

- [references/jones-gomard-sestoft.md](references/jones-gomard-sestoft.md) — Formal JGS foundations: mix equation, online vs offline PE, BTIs, partially static grammars, termination/generalization rules, and Jones Optimality.
- [references/verification-playbook.md](references/verification-playbook.md) — Equivalence evidence ladder, differential oracle & lockstep patterns, fuzzing strategies, float/exception/side-effect traps, and standalone isolation checks.
