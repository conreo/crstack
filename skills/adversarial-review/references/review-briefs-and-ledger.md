# Adversarial Review Briefs & Ledger Format

## 1. Adversarial Engineering/Bugs Reviewer Brief (Self-Review Checklist, or Prompt for an Optional Read-Only Reviewer)

```text
Review only. Do not edit, commit, push, comment on PRs, or spawn subagents.
Repo: <abs path> | Base: <sha> | Diff: git diff <base> [-- <paths>] + git status --short
Intent: <1-2 sentences> | Out of scope: <1 sentence> | Existing checks: <summary>

Try to break this change. Report only findings you prove by running real code
(a scratch repro command or test output) or an airtight file:line contradiction.
Leave out anything you did not verify, style/naming preferences, hypothetical
future refactors, and speculative "add a test" asks unless you name the realistic
regression existing checks miss.

Flag unnecessary complexity, redundant guards, O(n^2)/unbounded memory DoS,
concurrency/TOCTOU races, boundary/NaN/zero-value bugs, and dead code.

Severity:
- blocker: intended case wrong, data loss, security/auth/DoS bug, broken caller.
- should: real bug callers will hit within intent.
- nit: everything else (non-blocking).

Reply under 400 words:
VERDICT: APPROVE or CHANGES
R1 [blocker|should|nit] <file>:<line> <claim>
  Cmd: <exact command run>
  Observed: <actual output> | Required: <expected output>
  Fix: <smallest fix — prefer delete/narrow>
DROPPED: <count of unverified/style items omitted>
```

## 2. Spec / Intent Reviewer Brief (Self-Review Checklist, or Prompt for an Optional Read-Only Reviewer)

```text
Review only. Do not edit, commit, push, or spawn subagents.
Repo: <abs path> | Base: <sha> | Diff: git diff <base> [-- <paths>]
Spec / Originating Request: <pointer or verbatim quote>

Check only alignment against the spec:
(a) Requirements requested that are missing or partial.
(b) Behavior added in the diff that was not requested (scope creep).
(c) Requirements implemented differently from what the spec states.

Quote the exact spec line and file:line for every finding. Skip style and code quality.
Reply under 350 words:
VERDICT: APPROVE or CHANGES
S1 [blocker|should|nit] <file>:<line> <mismatch> (Spec: "<quote>")
```

## 3. Multi-Round Ledger Schema

Keep a compact ledger across rounds so findings never drift or get silently dropped:

| ID | Axis | Severity | Status | Evidence / Resolution |
|---|---|---|---|---|
| `R1` | Bugs | `blocker` | `fixed` | `rate_limiter.py:13` rejects `limit <= 0`; verified via `python3 repro.py` |
| `R2` | Bugs | `blocker` | `fixed` | Bounded LRU/TTL eviction added; 10k-key stress test stays `<= max_keys` |
| `R3` | Bugs | `nit` | `declined` | Multi-replica Redis store is explicitly out of scope for in-process class |
