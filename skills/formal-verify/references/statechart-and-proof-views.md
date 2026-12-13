# Plain-English Statechart & Proof Visualizations

A steering human should audit a formal result in 30 seconds without learning TLA+, SMT-LIB, or Lean tactics.

## 1. Counterexample Diagrams (BFS / TLA+)

- **Shortest bug path (`sequenceDiagram` or `flowchart LR`):**
  - Label every node/arrow in the operator's plain words (`w1 claims lease (exp=10)`, `clock ticks to 10 (lease expires)`, `w1 resumes and double-settles`), never raw internal PC numbers alone.
  - Highlight the violating step/state clearly (`style VIOLATION fill:#f8d7da,stroke:#b02a37`).
  - Keep state graphs compact (**≤20 arrows**). Coarsen uninteresting intermediate states while never merging a violating state with a safe state or hiding any step on a shortest bug path.
  - Always quote node labels containing parentheses, colons, or brackets: `s1["w1 pauses (lease exp=10)"]`.

## 2. Lean 4 Lemma & Proof-Tree Views

When reporting a Lean 4 proof audit:
- Show the **lemma dependency graph** first (plain-English theorem summaries, arrows = `uses`), with a clear **Trust Verdict**:
  - **Closed proof:** uses at most `propext`, `Classical.choice`, `Quot.sound` (zero `sorry`, zero custom axioms, zero unchecked `native_decide`).
  - **Incomplete / flagged:** highlight every `sorry`, failing tactic, open goal, custom axiom, or unchecked native reduction in red/amber — never hide or mark an unproven dependency green.
- State clearly that diagramming explains the proof and does not replace a clean standalone `lake build` + `#print axioms` check.

## 3. Mandatory Plain-English Hand-Off Block

Every formal verification report must close with six concise items:
1. **Verdict:** `PASS` / `FAIL` (`in sync` / `updated` / `bug` / `blocked` in maintenance mode)
2. **Invariant & Harm:** One sentence each
3. **Tool & Exact Command:** Reproducible one-liner
4. **Scope & Exclusions:** Verified bounds vs. what is not covered
5. **Counterexample or Able-to-Fail Evidence:** Shortest failing trace (if `FAIL`) or the deliberate mutation that made the check fail (if `PASS`)
6. **Sync Pointer:** Covered files + `sync_commit` SHA/hash
