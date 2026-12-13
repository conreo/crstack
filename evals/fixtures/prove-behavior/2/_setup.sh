#!/usr/bin/env bash
set -euo pipefail
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
git init -q -b main .
git config user.name "Aiko Tanaka"
git config user.email "aiko@example.com"
export GIT_AUTHOR_NAME="Aiko Tanaka" GIT_AUTHOR_EMAIL="aiko@example.com"
export GIT_COMMITTER_NAME="Aiko Tanaka" GIT_COMMITTER_EMAIL="aiko@example.com"
export GIT_AUTHOR_DATE="2024-06-03T11:00:00+00:00" GIT_COMMITTER_DATE="2024-06-03T11:00:00+00:00"
git add .gitignore README.md subs/__init__.py subs/store.py tests/fakes.py
git commit -q -m "Subscription store"
export GIT_AUTHOR_DATE="2024-06-04T11:00:00+00:00" GIT_COMMITTER_DATE="2024-06-04T11:00:00+00:00"
git add SPEC.md subs/lifecycle.py tests/test_lifecycle.py
git commit -q -m "Lifecycle spec and module skeleton"
