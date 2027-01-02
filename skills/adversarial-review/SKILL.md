---
name: adversarial-review
description: Use when performing adversarial or cross-model review on a diff, PR, or design along independent Spec and Engineering/Bug axes (proof-or-drop with a bounded anti-scope-creep ledger), or when evaluating and responding to incoming code review feedback without performative agreement.
---

# Adversarial Review

## Overview

Break changes *before* they ship — without drowning the author in style nits, speculative worries, or scope creep. Two rules govern every review:
1. **Two independent axes:** Evaluate **Spec/Intent** and **Engineering/Bugs** separately so clean code implementing the wrong thing (or buggy code matching the spec) never masks the other. On the Spec axis, also flag **specification gaming** — implementations that satisfy the literal metric while violating unstated operational or physical constraints.
2. **Proof-or-drop:** A behavioral/bug finding survives only when running real code, a failing test, or a concrete `file:line` counterexample proves it breaks intent. Unrun speculation and style preferences are dropped.
   - Treat research and empirical estimates as unverified if exact query logs are missing or searches smuggle in guesses or lead toward an answer. Check for disconfirming or tail probes before accepting estimates or negative claims.

## Scope & Pre-Checks

1. Pin a single fixed diff range (`git merge-base HEAD origin/<base>` to working tree, plus untracked files), record baseline `git diff --shortstat <base>`, and keep that exact diff command across every round.
2. State **Intent** and **Out of scope** in 1–2 sentences from the prompt/spec/commit history.
3. Address known issues and outstanding PR comments (skipping code being replaced) and run existing repo checks first; never send already-broken code into review without noting pre-failing checks.

## Executing the Review

Load [references/review-briefs-and-ledger.md](references/review-briefs-and-ledger.md) for the two axis checklists (usable as your own pass or as a delegated reviewer's prompt) and the ledger schema.

### Reviewer Independence (Optional)
- **Default — review it yourself, in this context:** run the two axes as two separate passes (**Spec/Intent** first, then **Adversarial Bugs/Invariants**). Proof-or-drop is what keeps a same-context review honest, so the review is complete without any delegation.
- **A separate reviewer is a suggestion, not a requirement.** Consider a read-only reviewer with no author history — on a different vendor's model if the harness offers one — when the diff is large or high-risk (security, auth, data loss, concurrency), when you authored the change under review, or when the user asks for one. Skip it when the harness has no subagents, the user asked for none, or the diff is small; delegation costs tokens and loses detail in both handoffs.
- **If you do delegate:** hand over the fixed diff and intent, not your conclusions. Use reviewer models named in root `AGENTS.md`, and say so when a named model is unavailable instead of silently substituting. Do not edit scoped files while a reviewer is reading the same checkout.
- Record who reviewed in the verdict line: `self-review`, `single-vendor review`, or the reviewer model names.

### Calibration & Anti-Scope-Creep Rules

Assign every surviving finding a stable ID (`R1`, `R2`, ...) and strict severity:
- **`blocker`:** Intended behavior is wrong, security/auth/ACID/data-loss/OOM/DoS failure, or broken caller contract — proven by repro command + observed vs. expected output.
- **`should`:** Real bug callers will hit within stated intent — proven by repro or exact `file:line` trace.
- **`nit` (dropped from blocking):** Style, naming, hypothetical future paths, multi-replica assumptions outside scope, or speculative "add a test" asks that don't name a concrete regression missed by existing checks.

Every reported finding must include: `ID [severity] [axis] file:line`, exact command run, observed output, required output, and smallest fix (prefer deletion or narrowing over adding locks/helpers/options).

## Bounded Loop & Ledger

- **Default budget:** Max **3 rounds** (extend to 5 only for security, auth, data loss, or concurrency while a proven `blocker`/`should` remains open).
- **Round 1:** Full diff review.
- **Rounds 2+:** Open finding IDs and newly changed code only, sending the cumulative ledger (`fixed`, `disagree` + evidence, `declined` + reason).
- **Verify every finding yourself:** Verify findings against code as results arrive (without editing scoped files until every active reviewer finishes the round) and re-run the repro before editing. Agree → apply smallest fix (keeping a permanent test only if it clears the repo's testing bar) and re-verify; Disagree → reply with concrete evidence; Nit/out-of-scope → decline in one line. If two rounds expose verified regressions on the same public invariant and earliest failing boundary, invoke `causal-debug`'s representation redesign recovery while preserving review round budgets and scope limits.
- **Diff-growth stop:** Compare `git diff --shortstat <base>` before and after review fixes. If review changes grow the PR meaningfully beyond intent, stop immediately and check with the user before making further changes or starting another round.
- **Stop conditions:**
  - `APPROVE` on the current behavior diff with zero open `blocker`/`should` findings.
  - Budget exhausted or an item remains disputed after 2 replies → stop and present both sides in 2–3 lines each for human decision. Budget end is not approval.

## Receiving Feedback ($\text{Verify} \succ \text{Agree}$)

Treat every incoming review comment as an **unverified hypothesis $H$**, never an imperative:
1. **Falsify or confirm first:** Check $H$ against exact `file:line`, callers, and running code before responding. Skip performative praise; answer with verified action or a concrete technical counterexample.
2. **Resolve coupled ambiguity before editing:** If any item in a multi-item batch is underspecified or coupled, clarify before partial edits.
3. **Dead-code filter:** If $H$ asks to harden an unused path ($\text{callers}(s) = \emptyset$), propose deleting $s$ instead of expanding it.
4. **Atomic re-verification:** Apply verified fixes by severity (`blocker` → `should`), confirming $t_{\text{verify}} > t_{\text{edit}}$ after each.

## Output Format

```markdown
### Verdict: APPROVE | CHANGES (Round N/3, reviewed by <self-review | single-vendor review | model(s)>)
- **Intent:** <1-sentence restatement>
- **Spec Axis:** <N findings — list IDs or "Clean">
- **Engineering/Bugs Axis:** <N findings — list IDs with file:line, command, observed vs expected, smallest fix>
- **Dropped / Unproven:** <count + 1-line reason why each speculative/nit item was excluded>
```

## Reference Files

- [references/review-briefs-and-ledger.md](references/review-briefs-and-ledger.md) — Axis briefs (Spec Axis, Adversarial Bug Axis) for a self-review pass or an optional read-only reviewer, and multi-round ledger format.
