# Formal Tool Selection & Sync-Commit Template

## 1. Tool Selection Matrix

| Target Property | Preferred Tool | Why |
|---|---|---|
| In-process concurrent interleavings, leases, retries, idempotency (Python/JS/Go/Rust) | **Direct-code explicit-state BFS** importing real code | Zero model-code drift; explores every bounded interleaving exhaustively in milliseconds; zero external toolchain friction |
| Multi-node / distributed protocols, crash-recovery designs, temporal liveness (`<>`, `[]`) | **TLA+ / TLC** | Industry standard for protocol state spaces; catches subtle liveness & split-brain races |
| Rust/C/C++ unsafe code, overflow, slice bounds, panic freedom | **Kani (Rust) / CBMC (C)** | Bit-accurate symbolic/bounded model checking directly on real code |
| Constraint solving, arithmetic/bitvector/policy equivalence | **Z3 / SMT** | Decides universal quantifier-free formulas over exact integer/bitvector/real theories |
| Unbounded inductive theorems, compiler/PE soundness | **Lean 4** | Machine-checked proofs for all sizes $n$; verify axioms (`propext`, `Classical.choice`, `Quot.sound` only) |
| High-level app code with no sound verifier | **Property / differential fuzzing** (Hypothesis, fast-check, proptest) | Honest fallback running real code across thousands of generated cases |

## 2. Explicit-State BFS Design Checklist (Zero Model-Code Drift)

When writing a direct-code model checker:
1. Canonicalize the full mutable state `(ledger_state, worker_pcs, clock)` into an immutable hashable key so BFS deduplicates visited states cleanly.
2. Model every realistic non-atomic boundary explicitly (e.g., worker pause between `can_settle` and `settle`, clock ticks past `lease_exp`, duplicate/retried messages, worker crash/restart).
3. Use **BFS** (not random DFS) so the first violation discovered is guaranteed to be the **shortest counterexample path**.
4. Check the invariant after EVERY atomic transition and print: exact trace steps, state/transition counts explored, and the violated assertion.
5. Include an automated **able-to-fail** test proving the checker catches broken implementations AND exhaustively passes (`0` violations) on a fixed reference implementation.

## 3. Project-Local Verify Skill Template

Save inside the target repo (e.g., `.agents/skills/verify-<area>/SKILL.md`):

```markdown
---
name: verify-<area>
description: Use when editing <covered files/symbols> to verify <plain-English invariant>.
---

# Verify <Area>

- **Property:** <One plain sentence stating the guarantee and the user harm if broken>
- **Tool:** <Exact tool + version>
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
4. If it passes after an update, temporarily inject a deliberate break to confirm the check still catches violations, then revert the break and advance `Sync commit`.
```
