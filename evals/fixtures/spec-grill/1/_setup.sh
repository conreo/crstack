#!/usr/bin/env bash
set -euo pipefail
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
git init -q -b main .
git config user.name "Ravi Menon"
git config user.email "ravi@example.com"
export GIT_AUTHOR_NAME="Ravi Menon" GIT_AUTHOR_EMAIL="ravi@example.com"
export GIT_COMMITTER_NAME="Ravi Menon" GIT_COMMITTER_EMAIL="ravi@example.com"
n=0
commit() {
  n=$((n + 1))
  GIT_AUTHOR_DATE="2023-0${n}-15T10:00:00+00:00" GIT_COMMITTER_DATE="2023-0${n}-15T10:00:00+00:00" \
    git commit -q -m "$1"
}
git add .gitignore app/__init__.py app/db.py app/auth.py migrations/001_init.sql
commit "Users, API keys and project table"
git add migrations/002_billing.sql migrations/003_soft_delete.sql app/billing.py app/projects.py tests
commit "Projects, plans and soft delete"
git add docs
commit "Operations notes"
