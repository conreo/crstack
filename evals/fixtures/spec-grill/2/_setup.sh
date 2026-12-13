#!/usr/bin/env bash
set -euo pipefail
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
git init -q -b main .
git config user.name "Dmitri Volkov"
git config user.email "dmitri@example.com"
export GIT_AUTHOR_NAME="Dmitri Volkov" GIT_AUTHOR_EMAIL="dmitri@example.com"
export GIT_COMMITTER_NAME="Dmitri Volkov" GIT_COMMITTER_EMAIL="dmitri@example.com"
export GIT_AUTHOR_DATE="2024-09-02T08:30:00+00:00" GIT_COMMITTER_DATE="2024-09-02T08:30:00+00:00"
git add .gitignore billing tests
git commit -q -m "Invoice and receipt rendering"
