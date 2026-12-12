---
name: adversarial-review
description: Use when performing adversarial or cross-model review on a diff, PR, or design along independent Spec and Engineering/Bug axes (proof-or-drop with a bounded anti-scope-creep ledger), or when evaluating and responding to incoming code review feedback without performative agreement.
---

# Adversarial Review

## Overview

Break changes *before* they ship — without drowning the author in style nits, speculative worries, or scope creep. Two rules govern every review:
1. **Two independent axes:** Evaluate **Spec/Intent** and **Engineering/Bugs** separately so clean code implementing the wrong thing (or buggy code matching the spec) never masks the other.
2. **Proof-or-drop:** A behavioral/bug finding survives ONLY when running real code, a failing test, or a concrete `file:line` counterexample proves it breaks intent. Unrun speculation and style preferences are dropped.

## Scope & Pre-Checks

1. Pin a single fixed diff range (`git merge-base HEAD origin/<base>` to working tree, plus untracked files) and keep that exact diff command across every round.
2. State **Intent** and **Out of scope** in 1–2 sentences from the prompt/spec/commit history.
3. Run existing repo checks first; never send already-broken code into review without noting pre-failing checks.

## Executing the Review

Load [references/review-briefs-and-ledger.md](references/review-briefs-and-ledger.md) for the exact reviewer prompt templates and ledger schema.

### Model Diversity
- Spawn read-only reviewer subagents on **a different vendor's model than the author** whenever the harness exposes multiple providers (check root `AGENTS.md` for user-configured reviewer models; never silently substitute if a named model is unavailable).
- If only one provider is available, run fresh cold-context subagents with zero author history (one for **Spec/Intent**, one for **Adversarial Bugs/Invariants**) and note `single-vendor review` explicitly.
- Never edit scoped files while a reviewer is reading the same checkout.

### Calibration & Anti-Scope-Creep Rules

Assign every surviving finding a stable ID (`R1`, `R2`, ...) and strict severity:
- **`blocker`:** Intended behavior is wrong, security/auth/ACID/data-loss/OOM/DoS failure, or broken caller contract — proven by repro command + observed vs. expected output.
- **`should`:** Real bug callers will hit within stated intent — proven by repro or exact `file:line` trace.
- **`nit` (dropped from blocking):** Style, naming, hypothetical future paths, multi-replica assumptions outside scope, or speculative "add a test" asks that don't name a concrete regression missed by existing checks.

Every reported finding MUST include: `ID [severity] [axis] file:line`, exact command run, observed output, required output, and smallest fix (prefer deletion or narrowing over adding locks/helpers/options).

## Bounded Loop & Ledger

- **Default budget:** Max **3 rounds** (extend to 5 only for security, auth, data loss, or concurrency while a proven `blocker`/`should` remains open).
- **Round 1:** Full diff review.
- **Rounds 2+:** Open finding IDs and newly changed code ONLY, sending the cumulative ledger (`fixed`, `disagree` + evidence, `declined` + reason).
- **Verify every finding yourself:** Re-run the reviewer's repro command before editing. Agree → apply smallest fix and re-verify; Disagree → reply with concrete evidence; Nit/out-of-scope → decline in one line.
- **Stop conditions:**
  - `APPROVE` on the current behavior diff with zero open `blocker`/`should` findings.
  - Budget exhausted or an item remains disputed after 2 replies → stop and present both sides in 2–3 lines each for human decision. Budget end is NOT approval.

## Receiving Feedback ($\text{Verify} \succ \text{Agree}$)

Treat every incoming review comment as an **unverified hypothesis $H$**, never an imperative:
1. **Falsify or confirm first:** Check $H$ against exact `file:line`, callers, and running code before responding. Skip performative praise; answer with verified action or a concrete technical counterexample.
2. **Resolve coupled ambiguity before editing:** If any item in a multi-item batch is underspecified or coupled, clarify before partial edits.
3. **Dead-code filter:** If $H$ asks to harden an unused path ($\text{callers}(s) = \emptyset$), propose deleting $s$ instead of expanding it.
4. **Atomic re-verification:** Apply verified fixes by severity (`blocker` → `should`), confirming $t_{\text{verify}} > t_{\text{edit}}$ after each.

## Output Format

```markdown
### Verdict: APPROVE | CHANGES (Round N/3, reviewed by <model(s)>)
- **Intent:** <1-sentence restatement>
- **Spec Axis:** <N findings — list IDs or "Clean">
- **Engineering/Bugs Axis:** <N findings — list IDs with file:line, command, observed vs expected, smallest fix>
- **Dropped / Unproven:** <count + 1-line reason why each speculative/nit item was excluded>
```

## Reference Files

- [references/review-briefs-and-ledger.md](references/review-briefs-and-ledger.md) — Copy-ready read-only subagent prompts (Spec Axis, Adversarial Bug Axis) and multi-round ledger format.
