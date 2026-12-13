#!/usr/bin/env bash
set -euo pipefail
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
git init -q -b main .
git config user.name "Jonas Weber"
git config user.email "jonas@example.com"
export GIT_AUTHOR_NAME="Jonas Weber" GIT_AUTHOR_EMAIL="jonas@example.com"
export GIT_COMMITTER_NAME="Jonas Weber" GIT_COMMITTER_EMAIL="jonas@example.com"
export GIT_AUTHOR_DATE="2024-04-08T09:00:00+00:00" GIT_COMMITTER_DATE="2024-04-08T09:00:00+00:00"
git add .gitignore README.md gateway.py
git commit -q -m "Gateway skeleton"
git checkout -q -b rate-limiter
export GIT_AUTHOR_DATE="2024-04-09T16:20:00+00:00" GIT_COMMITTER_DATE="2024-04-09T16:20:00+00:00"
git add rate_limiter.py test_rate_limiter.py
git commit -q -m "Add per-user rate limiter"
