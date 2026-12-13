#!/usr/bin/env bash
set -euo pipefail
export GIT_AUTHOR_NAME="tradekit-dev" GIT_AUTHOR_EMAIL="dev@tradekit.example"
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
export GIT_AUTHOR_DATE="2024-05-06T21:10:00+00:00" GIT_COMMITTER_DATE="2024-05-06T21:10:00+00:00"
git init -q -b main .
git add -A -- . ':(exclude)_setup.sh'
git -c commit.gpgsign=false -c core.hooksPath=/dev/null commit -q -m "Daily report build and manifest tooling"
