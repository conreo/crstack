---
name: compose-verify
description: Use when composing modular products, templates, or feature flags (feature-model SAT validity, pairwise covering arrays), enforcing cycle-free layered architecture, binding cross-gate domain ontologies, or emitting SHA-256 build/decision provenance manifests.
---

# Modular Composition, Layering & Provenance Verification

## Overview

As systems scale to dozens of optional modules (templates, plugins, feature flags) or hundreds of thousands of lines of code, ad-hoc testing misses exponential interaction bugs and silent architectural erosion. Check composition, module boundaries, and lineage **mechanically** before shipping.

Every verdict here is about the **declared model** (feature-model JSON, extracted import graph, manifest), never the running product. Name the class of each claim per `formal-verify`'s evidence ladder (E1–E5) and how the model was tied to the code.

## Five Checked Invariants

1. **Feature-Model Satisfiability ($\Phi$) — exhaustive on the model (E3):** Encode every module, feature flag, dependency (`requires`), mutual exclusion (`conflicts`), and numeric budget (bundle KB, cold-start ms, risk cap) as a Boolean/pseudo-Boolean formula $\Phi$:
   - Decide the product line is **non-void** ($\exists c: \Phi(c)$) and has **zero dead features** ($\forall f,\ \exists c: \Phi(c) \land c(f)=1$). A SAT answer is a checkable witness (E2); an UNSAT / dead-feature answer is a complete search with **no independent certificate**.
   - **Fail closed at config time:** Reject any client/deployment configuration $c$ unless $\Phi(c)$ holds and all budget inequalities hold. An unsatisfiable model is a failure, never a vacuous pass.
2. **Pairwise ($t=2$) Covering Arrays:** Rather than testing $2^k$ combinations or only defaults, generate a covering array and **check 100% coverage** of every satisfiable feature pair $(f_i=v_i, f_j=v_j)$ allowed by $\Phi$. Coverage is what is decided; the array is **greedy, not minimal** (minimum pairwise sampling is NP-hard), and "pairwise finds most interaction faults" is an empirical rule, not a theorem.
3. **Acyclic Layered Architecture (Tarjan SCC + Forbidden Imports) — certificate on the extracted graph (E2):** Model module imports as a directed graph $G=(V,E)$:
   - Zero import cycles, witnessed by a **topological-rank certificate** ($\text{rank}(u) > \text{rank}(v)$ on every edge) re-checked independently.
   - Boundary predicates — e.g., $`\text{callers}(\text{privileged\_sink}) \subseteq \text{AuthorizedGate}`$ (only the risk-gated executor imports the exchange adapter). Forbid rules are **direct-edge** unless marked transitive; a rule matching no module fails.
   - **Extraction is the weak link:** static imports only. Dynamic imports (`importlib`, `__import__`, reflection, plugin registries) are reported and fail unless explicitly allowed — the certificate says nothing about edges the extractor cannot see.
4. **Deterministic Provenance Manifest (SHA-256 Lineage) & Contract Compatibility (E2):** Every generated artifact or high-stakes decision records SHA-256 digests of all inputs `(code_sha, module_shas, config_hash, data_hash, proof_hash) → output_hash` plus bound metadata under an injective (length-prefixed) encoding. Re-verification fails closed on any bit mismatch or missing leaf. For evolving UI ↔ Backend or mobile API contracts, gate upgrades with `python3 -m crstack_gates contract compat <old.json> <new.json>` (E2 behavioral subtyping + E3 old-UI×new-backend BFS) and add a SHA-256 integrity pin (`contract: {path, sha256}`) in `*.axioms.json` (integrity pin only; does not attest the `contract check` verdict or bind server runtime — pair with CI `contract check` and `prove-behavior`).
   - **Unsigned = integrity only** (SLSA L1 equivalent): anyone who can replace the artifact can regenerate the manifest. A shared-key HMAC signature adds authenticity against parties without the key — not non-repudiation. Supply-chain authenticity needs an identity-bound signature plus a transparency log (Sigstore / in-toto), and nothing here shows the output was *derived* from the inputs.
5. **Cross-Gate Domain Ontology Binding (`ontology.json`) — E2 on declared models:** When a project spans multiple gates (`compose`, `infra`, `spend`, `ml`, API contracts) or multi-entity schemas, verify a single `ontology.json` (`schema_version: 1`) as the shared source of truth:
   - Check subtype, ownership/acyclic, role-inheritance, and metric-dependency DAGs (each with an independently re-checked topological-rank certificate), disjointness, join-key nominal type & unit equality, functional (`N:1`/`1:1`) tenant-scoping witness paths, lifecycle reachability, metric fanout guards, and `draft` vs `certified` status.
   - Run `ontology bind` to enforce fail-closed symbol alignment across downstream gate models and static Python AST symbol existence for `target: "code"` mappings (existence only — does not prove runtime equivalence), and `ontology answerable` before generation to verify certified coverage and deterministic join paths.

## Workflow

1. **Formalize $\Phi$ & Layer Rules:** Express module dependencies, exclusions, budgets, and allowed layer edges declaratively (JSON / code-graph config) — never in prose.
2. **Run Deterministic Gate:** Check $\Phi$ satisfiability, dead features, concrete config validity, pairwise coverage, cycles + forbidden edges (with rank certificate), and manifest integrity/signature. Treat exit `2` (invalid input, unknown key, search budget exhausted) as **no verdict**, never as a pass.
3. **Repair Before Merge:** Fix constraint conflicts, break dependency cycles by inverting interfaces, and re-run until zero violations remain.
4. **Report the class and the gap:** e.g. "pairwise coverage 100% of satisfiable pairs on `model.json` (E3); model↔build link `TRUSTED (unchecked)`".

See [composition-and-provenance-playbook.md](references/composition-and-provenance-playbook.md) for constraint encoding patterns, layering rules and extraction limits, manifest/signing levels, and executable gate commands.

## Red Flags — Stop

- Allowing an AI generator or operator to assemble modules/flags without a fail-closed SAT/budget check.
- Testing only "all off" and "all on" while claiming modular templates or flag combos work.
- Enforcing architectural boundaries ("strategies must not call broker directly") only in code review comments instead of an import-graph gate.
- Calling an unsigned hash manifest "cryptographic provenance", or a layering pass "proved" while unresolved dynamic imports are waved through.
