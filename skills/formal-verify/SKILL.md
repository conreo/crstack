---
name: formal-verify
description: Use when formally verifying concurrency, retries, state machines, parsers, ledgers or safety invariants (TLA+, Lean 4, SMT, BFS), syncing models after edits, drawing Mermaid proofs or counterexamples, or solving constrained optimization problems.
---

# Formal Verification

## Overview

Tests check the cases someone thought to write. Formal verification checks **every** interleaving, state, or input within an explicit scope — catching subtle races, retry/lease double-execution bugs, state-machine deadlocks, and invariant violations before autonomous code ships.

This skill covers both **creating** a verification check (`Mode A`) and **maintaining/syncing** existing formal checks after covered code changes (`Mode B`).

## Mode A: Create & Prove a Formal Check

### 1. Pick the Highest-Consequence Target & Cheapest Sound Tool
Target the invariant where a bug costs the most and ordinary unit tests reach the least (concurrency/leases/retries, financial/ledger idempotency, state transitions, auth gates, parsers, unsafe code).

Choose the lowest-cost tool that answers the exact question (see [references/tool-selection-and-sync.md](references/tool-selection-and-sync.md)):
- **Direct-code explicit-state BFS/DFS model checker** (e.g., pure Python/JS/Rust state explorer importing the *actual* class/module): best when the real state machine can be executed deterministically in-process with **zero model-code drift**.
- **History linearizability:** Use Wing–Gong to check concurrent calls against a sequential spec in real-time order. Treat indeterminate `:info` calls as pending, with or without an effect.
- **TLA+ / TLC:** best for distributed protocols, async multi-process designs, and temporal liveness/deadlock properties.
- **Code-level SMT / bounded verifiers (Kani, CBMC, Z3, Dafny, Verus):** best for memory safety, arithmetic overflow, and data-structure invariants directly on source code.
- **Lean 4:** best for unbounded inductive proofs (no finite bound suffices) — require a closed proof under the mechanical anti-cheat gate (every theorem enumerated, `#print axioms` ⊆ `propext`, `Classical.choice`, `Quot.sound`; zero `sorry`, custom axioms, or `native_decide`).
- **UI ↔ Backend Protocol Product Gate (`python3 -m crstack_gates contract`):** for full-stack Web/Mobile/k3s/Serverless contracts, run `python3 -m crstack_gates contract check <contract.json>` (E3 bounded product BFS per op — single active submission `active_seq ≤ 2`, inflight depth `≤ 2`, wire duplication on retryable/optimistic/offline/api-only mutations, ephemeral restarts on `k3s`/`serverless`/`offline_queueable` — plus E2 bounds/authz/exact-rational Doherty latency) and `python3 -m crstack_gates contract prove-lean` (E1 universal Lean 4 theorems in `proofs/ProtocolSafety.lean`).
- **Constrained optimization (when coupled decisions compete for resources/feasibility or optimality is claimed):** Formulate variables/domains, hard constraints & units, objective/direction/tie-breaks, and compute budget before coding a heuristic (see [references/tool-selection-and-sync.md](references/tool-selection-and-sync.md) §1b). Pick the cheapest sound method (exact algorithm, DP, bounded enumeration, branch-and-bound, SAT/SMT/MILP/CP-SAT; proven greedy is legitimate). Never accept an unproved greedy heuristic without an independent small-instance oracle or counterexample search, and always report `incumbent | valid bound | absolute gap (U-L) | evidence class` (`gap unknown` if no valid bound exists; feasibility alone never certifies optimality).
- **Property / differential fuzzing:** honest fallback when no formal verifier exists for the target language — run against the real code, never a hand-waved sketch, and report it as tested (class **E4**), never as proved.

### 2. Enforce Five Soundness Non-Negotiables
1. **True to the code:** Map each atomic action to `file:line`. For model→SUT trace conformance, replay model traces on the real system and check that its observations refine the model (E4 for sampled traces).
2. **Able to fail (mutation check):** A check never seen failing proves nothing. Show every passing invariant failing against a broken variant (removed guard, reordered step, or the current buggy code), then restore.
3. **Findings stay findings:** If real code violates the invariant, report the shortest counterexample in plain English — **never** weaken the invariant or shrink bounds to force a green run, and do not modify product code unless asked to fix it.
4. **Honest scope & trust boundary:** Explicitly declare what is verified, its **evidence class (E1–E5)**, the model↔code link, exact bounds (e.g., `N` workers, `max_time`, input domain), and what is **left out** (e.g., multi-process DB isolation, hardware faults, crash mid-syscall).
5. **Readable without learning the verifier:** Render every counterexample path or state/proof graph as a compact plain-English **Mermaid** diagram (≤20 arrows for statecharts, shortest bug path highlighted — see [references/statechart-and-proof-views.md](references/statechart-and-proof-views.md)).

### 3. Validate the Spec, Then Gate the Proof Mechanically
A green verifier proves the statement checks — not that it is the right statement about the real code. Load [references/tool-selection-and-sync.md](references/tool-selection-and-sync.md) §0 (evidence classes) and §3 (anti-cheat tokens per tool):
- **Spec first:** check vacuity (satisfiable precondition, non-trivial postcondition) and **unstated physical/operational constraints** (so an optimizer or proof cannot satisfy the declared objective via specification gaming), mutate the spec and seed a bug to see the check fail, then **freeze the statement** — the proving step may not edit it, and the final statement is diffed against the frozen one.
- **Refute before proving:** run bounded model checking / property-based testing against the frozen spec first; `unknown` is a valid verdict.
- **Reject cheats by script:** `sorry` / `axiom` / `assume` / `{:verify false}` / `Admitted` / `external_body`, shrunk bounds, or weakened invariants fail the gate. Product-code edits made while proving are logged and reviewed as behaviour changes (rewriting the program until the property is trivial is reward hacking).
- **Report three numbers:** verifier acceptance, spec binding (the theorem names the real implementation or its checked model), and semantic fidelity (hidden tests / reference behaviour still agree).

### 4. Emit a Project-Local Verify Skill Pinned to `sync_commit`
Leave behind a concise project-local skill (or verification doc with YAML frontmatter) that lets any future autonomous agent run cold:
- Exact covered files & symbols (`file:symbol`), one-command rerun (including the anti-cheat gate), pinned tool version, evidence class, bounds, and `sync_commit: <HEAD SHA or file hash>`.
- Instructions to distinguish a **real bug** from **model drift**, and to advance `sync_commit` only after verifying the check matches the new code and passes an able-to-fail check.
- Execute the generated skill once end-to-end before handing off.

## Mode B: Maintain & Sync After Code Changes

When commits touch formally covered code without rechecking, edit **only** verification artifacts (never product code unless asked) and assign each check exactly one verdict:

| Verdict | Meaning |
|---|---|
| **`in sync`** | No commit since `sync_commit` changes modeled semantics, and check passes |
| **`updated`** | Code changed intentionally; model/harness updated from the code, passes check and able-to-fail mutation check, `sync_commit` advanced |
| **`bug`** | Model accurately describes current code, and current code violates the invariant (cite introducing commit + shortest counterexample + plain-English harm) |
| **`blocked`** | Cannot sync or run; explain exact blocker and do not advance `sync_commit` |

Workflow: (1) Run existing check as-is (a pass on a stale model proves nothing!); (2) Diff covered files from `sync_commit` to `HEAD` (including moved/new writers to guarded state); (3) Update model/harness **from the code, never from what makes the check pass** (only update a property if commit/spec evidence proves the contract intentionally changed); (4) Rerun — if pass, run an able-to-fail break check; if fail, replay the counterexample step-by-step against real code to prove it's a real bug, not a modeling error; (5) Advance `sync_commit` only when verified.

## Reference Files

- [references/tool-selection-and-sync.md](references/tool-selection-and-sync.md) — Evidence classes E1–E5, tool selection matrix, explicit-state BFS patterns, spec validation & per-tool anti-cheat gate, project-local verify skill template, and sync-commit upkeep checklist.
- [references/statechart-and-proof-views.md](references/statechart-and-proof-views.md) — Plain-English Mermaid rendering rules for TLA+ counterexamples, explicit-state BFS graphs, and Lean 4 lemma/proof trees.
