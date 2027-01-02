# Futamura Projections, Generating Extensions & LLM Prompt Compilation

## 1. Formal Equations (Jones, Gomard, Sestoft Ch. 1.5, 4.6–4.7, 5.8)

Let $\llbracket p \rrbracket(x)$ denote running program $p$ on input $x$, and let `mix` satisfy the Mix Equation $\llbracket \llbracket \text{mix} \rrbracket(p, s) \rrbracket(d) = \llbracket p \rrbracket(s, d)$.

### First Futamura Projection — Compilation
$$\text{target} = \llbracket \text{mix} \rrbracket(\text{interp}, \text{source})$$
$$\llbracket \text{target} \rrbracket(\text{input}) = \llbracket \llbracket \text{mix} \rrbracket(\text{interp}, \text{source}) \rrbracket(\text{input}) = \llbracket \text{interp} \rrbracket(\text{source}, \text{input})$$
Specializing an interpreter (`interp`) to a fixed static program/spec (`source`) compiles `source` directly into `mix`'s output language, stripping interpretation overhead (parsing, AST walking, dynamic dispatch, environment lookups).

### Second Futamura Projection — Compiler Generation
$$\text{compiler} = \llbracket \text{mix} \rrbracket(\text{mix}, \text{interp})$$
$$\llbracket \text{compiler} \rrbracket(\text{source}) = \llbracket \llbracket \text{mix} \rrbracket(\text{mix}, \text{interp}) \rrbracket(\text{source}) = \llbracket \text{mix} \rrbracket(\text{interp}, \text{source}) = \text{target}$$
In practice (JGS Ch. 5.8), you often construct the **generating extension** (`interp-gen`) directly: a compact, deterministic compiler tailored to `interp`'s DSL/schema language that compiles any new `source` spec into standalone target code without invoking a heavy general partial evaluator or LLM at compile time.

### Third Futamura Projection — Compiler-Generator (`cogen`)
$$\text{cogen} = \llbracket \text{mix} \rrbracket(\text{mix}, \text{mix})$$
$$\llbracket \text{cogen} \rrbracket(\text{interp}) = \llbracket \llbracket \text{mix} \rrbracket(\text{mix}, \text{mix}) \rrbracket(\text{interp}) = \llbracket \text{mix} \rrbracket(\text{mix}, \text{interp}) = \text{compiler}$$
A meta-generator that accepts an interpreter/language definition and produces a dedicated compiler for it. In AI engineering, an LLM agent can *play the role* of `cogen`: given a new DSL/config/agent spec format, it writes a 2nd-projection deterministic compiler + differential test suite for that format.

**Analogy, not theorem.** The equations above hold for a `mix` that satisfies the Mix Equation and is written in its own input language. An LLM satisfies neither: no published result shows LLM specialization preserves semantics (even production 1st-projection systems validate by differential testing, and mechanized staging proofs cover only restricted typed calculi), and an LLM is not applied to its own program text. So every LLM-produced target/compiler/cogen carries only the evidence its external oracle provides (class E4 unless a restricted fragment is proved — see `partial-evaluation` verification playbook §0), and "mix(mix, mix)" with an LLM is a design pattern, not self-application or a route to provably sound self-improvement.

---

## 2. LLM Prompts as Interpreters (Compiling Agents to Code)

An LLM agent running with a long static system prompt is literally an interpreter:
```math
\text{out} = \llbracket \text{LLM} \rrbracket(\text{system\_prompt} + \text{static\_rules},\ \text{dynamic\_request})
```

Every request pays:
- Full token cost of re-reading static rules/schemas/examples.
- High latency (seconds instead of microseconds).
- Non-deterministic hallucination risk on deterministic priorities, arithmetic, regexes, or output schemas.

### Hybrid Compilation Architecture (Staging Deterministic vs. Semantic Work)

When compiling an LLM agent/workflow via the 1st or 2nd Futamura projection, partition every rule/step into three binding-time stages:

1. **`STATIC` (Compile-time only):** Schema validation, priority sorting, constant folding, algebraic simplification, dead/unreachable rule pruning, regex syntax validation.
2. **`DETERMINISTIC` (Compiled native code — 0 LLM tokens):** Exact comparisons (`eq`, `ne`, `gt`, `gte`, `lt`, `lte`), set membership (`frozenset`), substring/tag checks, precompiled regexes (`re.compile`), deterministic routing/action payloads (`queue`, `sla_hours`, `auto_reply`).
3. **`SEMANTIC` (Minimal residual LLM boundary):** Predicates requiring genuine natural-language judgment (sentiment, intent, tone, ambiguous churn risk).

### Short-Circuit Staging Inside Composite Predicates
- In `all([...])`: evaluate cheap `DETERMINISTIC` checks first → `regex` checks → `SEMANTIC` checks last. If any deterministic guard fails, skip the LLM completely (`0` tokens!).
- In `any([...])`: evaluate cheap `DETERMINISTIC` checks first → if any succeeds, skip the LLM completely!
- Memoize identical `(predicate_text, relevant_ticket_fields)` calls within a single evaluation.

### Fail-Closed Residual Semantic Boundary Contract

**Critical soundness rule:** If control reaches a `SEMANTIC` predicate and no `semantic_oracle` / `llm_client` was provided, **never silently return `False` and fall through to lower-priority rules**.

Recommended signature pattern for compiled routers:
```python
class MissingSemanticOracleError(RuntimeError):
    """Raised when evaluation reaches a semantic_predicate without a configured oracle."""

def route_ticket(
    ticket: dict,
    *,
    llm_client=None,
    semantic_oracle=None,
    on_missing_oracle: str = "raise",  # "raise" (default, fail-closed) | "defer" | "skip"
) -> dict:
    ...
```
- `"raise"` (default): fail closed with `MissingSemanticOracleError(rule_id=...)` — prevents silent misrouting in production.
- `"defer"`: return an explicit review/escalation decision (`{"rule_id": ..., "queue": "manual_semantic_review", "deferred": True}`) for offline-safe queues.
- `"skip"`: explicit opt-in only when the caller intentionally accepts bypassing semantic rules offline.

---

## 3. Content-Hashed Hot-Reload Registry (2nd Projection Operations)

When product teams author new specs weekly (e.g., `rules.yaml`), combine 2nd-projection compilation with zero-downtime caching:
1. Hash `COMPILER_VERSION + canonical_bytes(spec_file)` with SHA-256.
2. Cache compiled Python/JS/Rust modules by hash; on unchanged specs, return the already-loaded module in nanoseconds.
3. On a new spec hash, run compile-time validation + codegen once, optionally run `--verify` (AST-guided differential test against the reference AST interpreter), and atomically swap the active compiled module.
4. Keep the reference AST interpreter in dev/CI only as the **equivalence oracle** — production executes only the compiled zero-dependency module.
