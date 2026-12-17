# PR & CI Watching (Harness-Agnostic)

Never write a hand-rolled `sleep` polling loop. Use one watcher per PR:

## Harness Dispatch

| Harness | Primary Watch Mechanism | Cleanup Before Handoff |
|---|---|---|
| **T3 Code** | `watch_pull_request` (event-driven; handle current checks/comments first, then watch and end turn; never watch from a delegated child) | Call `unwatch_pull_request` before stopping ready/blocked or asking a question |
| **Claude Code / Antigravity / Pi / Codex** | CLI fallback: run one `gh pr checks --watch` (note: **polls** on `--interval`, default 10s, and watches **checks only** — not review threads, requested changes, or base-branch drift) | Cancel/stop background watcher before handoff |

## Review Bot & Base-Branch Hygiene

- After every wake or check completion, inspect the live PR head, required checks, unresolved human and bot review threads, requested changes, and mergeability — do not treat check completion or a wake as readiness.
- Carry unresolved **human** review comments and change requests across pushes; only skip stale check runs or already-resolved bot comments from superseded heads.
- Verify every automated review bot finding against real source code before editing. Fix real bugs; dismiss false positives with a concise technical reply citing `file:line` or command output.
- Never let review loops inflate diff scope: decline optional nits and low-value test asks with one-line reasons, keep a permanent test only if it clears the repo's testing bar, and stop to check with the user if review fixes start growing the PR meaningfully.
- Run `git fetch` and check for base-branch drift (`BEHIND` / `DIRTY`) before declaring ready or merging (`watch_pull_request` alerts on conflicts, not `BEHIND`). If new commits on the default branch touch this PR's files, rebase (`--force-with-lease`), re-verify, and wait for fresh green checks.
- **GitHub GraphQL rate limits:** If `gh pr view`/`gh pr checks` hits GraphQL limits, check `gh api rate_limit --jq .resources.graphql` and fall back to REST endpoints (`gh api repos/<owner>/<repo>/pulls/<n>` and `.../commits/<sha>/check-runs`).
