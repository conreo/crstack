---
name: compose-verify
description: Use when composing modular products, templates, or feature flags (SAT/SMT validity, pairwise covering arrays), enforcing cycle-free layered architecture in large codebases, or emitting cryptographic build/decision provenance manifests.
---

# Modular Composition, Layering & Provenance Verification

## Overview

As systems scale to dozens of optional modules (templates, plugins, feature flags) or hundreds of thousands of lines of code, ad-hoc testing misses exponential interaction bugs and silent architectural erosion. Enforce composition, module boundaries, and lineage **mathematically** before shipping.

## Four Mathematical Invariants

1. **Feature-Model Satisfiability ($\Phi$):** Encode every module, feature flag, dependency (`requires`), mutual exclusion (`conflicts`), and numeric budget (bundle KB, cold-start ms, risk cap) as a Boolean/pseudo-Boolean formula $\Phi$:
   - Prove the product line is **non-void** ($\exists c: \Phi(c)$) and has **zero dead features** ($\forall f,\ \exists c: \Phi(c) \land c(f)=1$).
   - **Fail closed at config time:** Reject any client/deployment configuration $c$ unless $\Phi(c) = \text{SAT}$ and all budget inequalities hold.
2. **Pairwise ($t=2$) Covering Arrays:** Rather than testing $2^k$ combinations or only defaults, generate a minimal $t=2$ covering array and **prove 100% coverage** of every satisfiable feature pair $(f_i=v_i, f_j=v_j)$ allowed by $\Phi$.
3. **Acyclic Layered Architecture (Tarjan SCC + Forbidden Imports):** Model module imports as a directed graph $G=(V,E)$:
   - Prove zero multi-node strongly connected components (no circular dependencies).
   - Prove strict boundary predicates — e.g., $\text{callers}(\text{privileged\_sink}) \subseteq \text{AuthorizedGate}$ (such as proving only the risk-gated executor can import the exchange adapter).
4. **Deterministic Cryptographic Provenance (Merkle / SHA-256 Lineage):** Every generated artifact or high-stakes decision records canonical SHA-256 digests of all inputs `(code_sha, module_shas, config_hash, data_hash, proof_hash) → output_hash`. Re-running verification must fail closed on any bit mismatch or missing upstream hash.

## Workflow

1. **Formalize $\Phi$ & Layer Rules:** Express module dependencies, exclusions, budgets, and allowed layer edges declaratively (JSON/SMT/code-graph config) — never in prose.
2. **Run Deterministic Gate:** Check $\Phi$ satisfiability, dead features, concrete config validity, pairwise coverage, Tarjan SCCs + forbidden edges, and provenance hash integrity.
3. **Repair Before Merge:** Fix constraint conflicts, break dependency cycles by inverting interfaces, and re-run until zero violations remain.

See [composition-and-provenance-playbook.md](references/composition-and-provenance-playbook.md) for constraint encoding patterns, Tarjan layering rules, Merkle manifest format, and optional executable gate commands.

## Red Flags — STOP

- Allowing an AI generator or operator to assemble modules/flags without a fail-closed SAT/budget check.
- Testing only "all off" and "all on" while claiming modular templates or flag combos work.
- Enforcing architectural boundaries ("strategies must not call broker directly") only in code review comments instead of an import-graph gate.
