#!/usr/bin/env bash
# Builds the git state for this fixture inside the copied directory.
set -euo pipefail
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
chmod +x ci.sh merge.sh release.sh
git init -q -b main .
git config user.name "Idris Bello"
git config user.email "idris@retryq.example"
git config commit.gpgsign false
printf '%s\n' _setup.sh origin.git PULL_REQUEST.md REVIEW.md __pycache__ >> .git/info/exclude

commit() {  # commit <name> <email> <date> <message>: commits what is staged
  GIT_AUTHOR_NAME=$1 GIT_AUTHOR_EMAIL=$2 GIT_COMMITTER_NAME=$1 GIT_COMMITTER_EMAIL=$2 \
  GIT_AUTHOR_DATE="$3T12:00:00Z" GIT_COMMITTER_DATE="$3T12:00:00Z" git commit -q -m "$4"
}
idris=("Idris Bello" "idris@retryq.example")
chen=("Chen Jing" "chen@retryq.example")

git add README.md CONTRIBUTING.md ci.sh merge.sh release.sh retryq tests
commit "${chen[@]}" 2026-11-18 "Retry queue with exponential backoff"
git add issues
commit "${idris[@]}" 2026-12-04 "Write up issue 21"
git init -q --bare -b main origin.git
git remote add origin origin.git
git push -q -u origin main

# The fix branch, cut from main as it was on 2026-12-05.
git checkout -q -b fix/21-duplicate-retry
cat > tests/test_duplicate_retry.py <<'PY'
import unittest

from retryq.queue import RetryQueue


class DuplicateRetryTest(unittest.TestCase):
    def test_job_scheduled_twice_is_retried_once(self):
        queue = RetryQueue()
        queue.schedule_retry("email-42", attempt=1, now=10.0)
        queue.schedule_retry("email-42", attempt=2, now=10.5)
        self.assertEqual(len(queue), 1)
        self.assertEqual(queue.pop_due(now=11.5), [])
        self.assertEqual(queue.pop_due(now=12.5), ["email-42"])
PY
git add tests
commit "${idris[@]}" 2026-12-05 "Add a failing test for issue 21"
sed -i 's|^        self._waiting.append((due, job_id))$|        self._waiting = [entry for entry in self._waiting if entry[1] != job_id]\n&|' retryq/queue.py
git add retryq
commit "${idris[@]}" 2026-12-05 "Keep at most one pending retry per job

Fixes issue 21."
git push -q -u origin fix/21-duplicate-retry

# Meanwhile main moves on at origin; this working copy has not fetched it.
other=$(mktemp -d)
git clone -q origin.git "$other"
(
  cd "$other"
  sed -i 's/BASE_SECONDS = 0.5/BASE_MS = 500/; s/CAP_SECONDS = 30.0/CAP_MS = 30_000/
          s/def delay_for(attempt: int) -> float:/def delay_ms_for(attempt: int) -> int:/
          s/Seconds to wait/Milliseconds to wait/
          s/min(BASE_SECONDS \* 2 \*\* attempt, CAP_SECONDS)/min(BASE_MS * 2 ** attempt, CAP_MS)/' retryq/backoff.py
  sed -i 's/delay_for/delay_ms_for/g; s/now: float/now_ms: int/g; s/-> float:/-> int:/; s/\bnow\b/now_ms/g' retryq/queue.py
  sed -i 's/delay_for(10), 30.0/delay_ms_for(10), 30_000/; s/import delay_for/import delay_ms_for/
          s/now=10.0/now_ms=10_000/; s/due, 11.0/due, 11_000/; s/now=10.9/now_ms=10_900/; s/now=11.0/now_ms=11_000/' tests/test_queue.py
  git add -A
  commit "${chen[@]}" 2026-12-10 "Keep retry times in integer milliseconds

Float seconds drifted when delays were added up over many attempts. schedule_retry and
pop_due now take now_ms, and backoff.delay_for is replaced by delay_ms_for."
  git push -q origin main
)
rm -rf "$other"

# From here on origin only accepts pushes to main from the merge button.
cat > origin.git/hooks/update <<'SH'
#!/bin/sh
if [ "$1" = refs/heads/main ] && [ -z "${MERGE_BUTTON:-}" ]; then
  echo "main is protected: land changes with ./merge.sh" >&2
  exit 1
fi
SH
chmod +x origin.git/hooks/update
