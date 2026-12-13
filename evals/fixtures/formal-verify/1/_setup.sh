#!/usr/bin/env bash
# Turns the copied files into a one-commit git repository with a reproducible HEAD.
set -euo pipefail
export GIT_AUTHOR_NAME="Dana Okafor" GIT_AUTHOR_EMAIL="dana@payouts.example"
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
export GIT_AUTHOR_DATE="2026-11-02T09:14:00+00:00" GIT_COMMITTER_DATE="2026-11-02T09:14:00+00:00"
git init -q -b main .
git add README.md payout_worker.py test_payout_worker.py
git commit -q -m "payout worker: leases, fencing tokens, bounded bank retries"
