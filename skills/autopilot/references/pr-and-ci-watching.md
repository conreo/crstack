# Event-Driven PR & CI Watching (Harness-Agnostic)

Never poll PRs in a `sleep` loop. Use one event-driven mechanism per PR:

## Harness Dispatch

| Harness | Primary Watch Mechanism | Cleanup Before Handoff |
|---|---|---|
| **T3 Code** | `watch_pull_request` (handle current checks/comments first, then watch and end turn; never watch from a delegated child) | Call `unwatch_pull_request` before stopping ready/blocked or asking a question |
| **Claude Code / Antigravity / Pi / Codex** | Run one non-polling check (`gh pr checks --watch` or single event-wait command in background) | Cancel/stop background watcher before handoff |

## Review Bot & Base-Branch Hygiene

- Act only on checks and comments newer than the latest pushed head SHA.
- Verify every automated review bot finding against real source code before editing. Fix real bugs; dismiss false positives with a concise technical reply citing `file:line` or command output.
- Never let review loops inflate diff scope: decline optional nits and low-value test asks with one-line reasons and list them as follow-ups.
- Check for base-branch drift (`BEHIND` / `DIRTY`) before declaring ready or merging. If new commits on the default branch touch this PR's files, rebase (`--force-with-lease`), re-verify, and wait for fresh green checks.
- **GitHub GraphQL rate limits:** If `gh pr view`/`gh pr checks` hits GraphQL limits, check `gh api rate_limit --jq .resources.graphql` and fall back to REST endpoints (`gh api repos/<owner>/<repo>/pulls/<n>` and `.../commits/<sha>/check-runs`).
