---
name: autopilot
description: Use when running a task autonomously end-to-end with minimal human steering, driving work from intent through proof, review, and PR/CI watching to merge-ready (stop mode) or merged (send mode), or keeping an auditable decision trail for unattended runs.
---

# Autopilot

## Overview

Own the task end-to-end from stated intent to verified delivery without blocking the human on reversible decisions. The human steers by exception, not micromanagement.

## Modes

Select the mode from the user's request or root `AGENTS.md` (default: **`stop`**):

| Mode | Trigger | Authority | End State |
|---|---|---|---|
| **`stop`** *(default)* | Normal autonomous run, "full stop", or unspecified | Edit, commit, run real proofs, push feature branch, `--force-with-lease` on own branch, open/update PR, watch CI & review bots | **Ready to merge** (open, non-draft, green checks, unmerged) |
| **`send`** | Explicit "full send", "merge when green", or explicit auto-merge opt-in | Everything in `stop` **plus** merge once the Merge Gate passes (never `--admin` bypass) | **Merged** to target branch |

**Always pause (both modes)** before irreversible actions: force-pushing shared/default branches, production deploys, destructive data deletion, external customer messages, closing someone else's PR, or true product ambiguity no cheap prototype/experiment can settle.

## Execution Loop

1. **Frame & Predicate:** Restate the goal and define a checkable exit predicate (e.g., failing repro passes, invariant holds, CI green, diff minimal). If irreversible one-way doors are ambiguous, run `spec-grill` first; if on the default branch, isolate work on a feature branch/worktree and verify baseline checks.
2. **Design & Implement:** Sequence into small verifiable units. Route specialized steps automatically:
   - Bugs, crashes, test failures, or regressions → `causal-debug`
   - Security audits, untrusted inputs, or auth boundaries → `security-audit`
   - Slow code, tail latency, memory bloat, or scaling bottlenecks → `perf-profile`
   - Adding/removing dependencies or shaping module interfaces → `dependency-chop-shop`
   - Specializing static configs/interpreters → `partial-evaluation`
   - Recurring specs/DSLs/prompts or neural weights → `futamura-projections`
   - Concurrency/state-machine/safety-critical invariants → `formal-verify`
   - Modular product-line SAT, import layering, or SHA-256 provenance manifests → `compose-verify`
   - Kubernetes/IaC/serverless isolation (on an extracted model), N-1 failover, or cost caps → `infra-verify`
   - ML/quant look-ahead checks, multiple-testing tests, CUSUM drift, or LLM fact grounding → `ml-eval-verify`
3. **Prove:** Run direct behavioral proofs and blast-radius checks (`prove-behavior`). Never hand back "it compiles" or mocked-only passes.
4. **Adversarial Review:** Run `adversarial-review` on the final diff (a separate or different-vendor reviewer is optional — that skill says when one is worth its cost); resolve all verified `blocker`/`should` findings without scope creep.
5. **Log Decisions (Long / Unattended Runs):** Append one row per meaningful decision, pivot, or gate to `decisions.tsv` using [scripts/log-decision.sh](scripts/log-decision.sh) — see [references/decision-log.md](references/decision-log.md).
6. **Ship & Watch (If PR Workflow Applies):** Rebase onto fresh base, push, open/update concise PR leading with the problem and proof, then monitor CI & review bots event-driven (zero polling/sleep loops — see [references/pr-and-ci-watching.md](references/pr-and-ci-watching.md)).
7. **Gate & Hand Off:**
   - **WIP on human pushback:** If the human questions or disagrees with an open PR, immediately convert it to draft (`WIP:` title prefix, disable auto-merge) before investigating or replying. Restore ready status only after pushback is resolved and re-verified.
   - Verify the **Merge Gate** on the latest head: proof covers final diff, required checks green, real review findings fixed or dismissed with evidence, branch up to date (not `BEHIND`/`DIRTY`), and no human requesting changes.
   - In **`stop`** mode: stop watches, leave PR open/unmerged, report readiness. In **`send`** mode: merge via repo's standard method and confirm merged state.

## Final Steering Report

Keep the handoff scannable in 30 seconds:
- **Outcome & Links:** PR/branch/commit SHA, mode (`stop` or `send`), final predicate state.
- **Proof:** Exact commands run and observed results (plus what remains unverified, if anything).
- **Decisions Made for the Human:** Bullet list of defaults chosen autonomously.
- **Attention:** Audit flags (if `decisions.tsv` was kept) or single concrete decision needed if blocked.

## Red Flags — Stop and Fix

- Ending a turn while CI/review bots are pending in an unattended PR run → attach the event-driven watcher (`references/pr-and-ci-watching.md`).
- Polling `gh pr checks` in a `sleep` loop → wastes rate limits; use harness PR watch or a single event-wait script.
- Relaxing the exit predicate or weakening tests to declare victory → surface a genuine dead end instead.
- Editing code after a human pushback while the PR remains mergeable → mark draft + `WIP:` first.

## Reference Files

- [references/decision-log.md](references/decision-log.md) — Append-only `decisions.tsv` format, transcript truth audit, and Attention review (optional second reader).
- [references/pr-and-ci-watching.md](references/pr-and-ci-watching.md) — Event-driven PR/CI watching across T3 Code, Claude Code, Antigravity, Pi, and `gh` CLI rate-limit hygiene.
- [scripts/log-decision.sh](scripts/log-decision.sh) — Safe helper to append sanitized TSV rows with ISO8601 timestamps.
