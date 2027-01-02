---
name: catch-up
description: Use when resuming a stale branch, PR, or agent thread, deciding whether old work should be dropped or modernized, or taking over another contributor's or agent's unfinished work while preserving credit and summarizing status in 15 seconds.
---

# Catch Up & Takeover

## Overview

Get a human or autonomous agent back into flow on stale or handed-off work in minimal cognitive load: verify against live repo state, drop obsolete work cleanly, or modernize and continue without defending broken prior code.

## Step 1: Verify Live Reality (Treat Prior Notes as Context, Not Proof)

Fetch fresh `origin` and inspect the actual branch, diff, base commits, and PR/issue state:
- Is the goal already merged, fixed on the default branch, or obsoleted by newer architecture?
- Did another PR or teammate overtake this work?
- What uncommitted files, running processes, or review findings exist right now?

Decide a disposition — **DROP** (clearly obsolete/superseded), **REWORK** (goal still holds, but a mechanical rebase keeps the wrong design), or **MODERNIZE** (goal and shape still fit) — before making any change.

**Inspection vs. execution boundary:** When the user only asks for status, a catch-up, or whether to keep/close a branch or PR, **recommend** the disposition and stop without mutating anything. Execute Steps 2A/2B (closing, rebasing, pushing, cleanup) only when the user explicitly authorized acting on the branch/PR.

## Step 2A: DROP (Obsolete Work — Authorized Only)

1. Close only this thread's own obsolete PR/issue with a one-line factual reason (never close or merge someone else's PR without authorization).
2. If superseded by a teammate's open PR, note the link so shared issues stay open for their PR to close.
3. Clean up only resources explicitly started by this task (by recorded PID/task ID/worktree/branch — never kill by broad process name or port). Leave user-owned dirty files untouched and mention them.
4. Stop any active PR watches, settle the thread (if harness supports it), and output a 3-line receipt.

## Step 2B: CONTINUE — MODERNIZE, REWORK, or Takeover (Authorized Only)

1. **Conceptual conflict check:** Inspect base-branch commits touching related files/APIs since divergence. A clean `git rebase` does not prove the design still fits current invariants.
   - Check every temporary compatibility shim, migration glue or workaround for an inline `compat: expires: YYYY-MM-DD (#N)` tag. Recheck the linked issue and remove obsolete glue. Require a CI grep and date check that rejects missing, malformed or expired tags.
   - If the disposition is **REWORK**, explain the smallest credible rewrite and stop before pushing unless rework was also explicitly asked.
2. **Preserve contributor credit (Takeover):**
   - Never defend an inherited implementation just because another agent or person wrote it — simplify or rework what the goal needs.
   - Preserve Git commit authorship and existing `Co-authored-by` trailers; link and credit the original PR/author using verified identities (never guessed emails).
3. **Rebase & Verify:** Rebase clean branches onto fresh base (use a disposable worktree if uncommitted user edits exist), verify intent with `git range-diff`, run direct behavioral checks (`prove-behavior`), and push with `--force-with-lease` only against the verified pre-rebase head.
4. **Drive forward:** If asked to finish the work, hand off to `autopilot`.

## Step 3: 15-Second Steering Summary (ELI5)

No commit-by-commit play-by-play. Output four crisp bullets:
- **What this is:** One sentence on the problem and why it still matters.
- **Where it stands:** Branch/PR link, rebase/test status, and live CI/review state.
- **What's left:** 1–3 bullets of real blockers or remaining work.
- **Next step:** One concrete action or single decision, with your recommendation first.
