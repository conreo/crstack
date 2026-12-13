#!/usr/bin/env bash
# Builds the git history for this fixture inside the copied directory.
set -euo pipefail
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
chmod +x check.sh
git init -q -b main .
git config user.name "Halima Yusuf"
git config user.email "halima@pricing.example"
git config commit.gpgsign false
printf '%s\n' _setup.sh __pycache__ >> .git/info/exclude

commit() {  # commit <date> <message>: commits what is staged
  GIT_AUTHOR_NAME="Halima Yusuf" GIT_AUTHOR_EMAIL="halima@pricing.example" \
  GIT_COMMITTER_NAME="Halima Yusuf" GIT_COMMITTER_EMAIL="halima@pricing.example" \
  GIT_AUTHOR_DATE="$1T12:00:00Z" GIT_COMMITTER_DATE="$1T12:00:00Z" git commit -q -m "$2"
}
git add check.sh tools src tests
commit 2026-10-20 "pricing-svc skeleton with the import-layer check"
git add AGENTS.md docs
commit 2026-10-27 "Write down guidance for agents"
git add trials
commit 2026-12-09 "Keep the raw trial runs for the coupon task"
