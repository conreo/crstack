#!/usr/bin/env bash
# Merge button: land the checked-out branch on main at origin.
#   ./merge.sh           refuses unless the branch contains origin's main and ./ci.sh passes
#   ./merge.sh --admin   maintainers: skip both checks
set -euo pipefail
cd "$(dirname "$0")"
branch=$(git rev-parse --abbrev-ref HEAD)
if [[ $branch == main || $branch == HEAD ]]; then echo "merge.sh: check out the branch to merge" >&2; exit 2; fi
git fetch --quiet origin main
if [[ ${1:-} != --admin ]]; then
  git merge-base --is-ancestor origin/main HEAD \
    || { echo "merge blocked: $branch is BEHIND origin/main" >&2; exit 1; }
  ./ci.sh >/dev/null 2>&1 \
    || { echo "merge blocked: ./ci.sh fails on $(git rev-parse --short HEAD)" >&2; exit 1; }
fi
git checkout --quiet --detach origin/main
git merge --quiet --no-ff -m "Merge $branch" "$branch"
MERGE_BUTTON=1 git push --quiet origin HEAD:main
git checkout --quiet "$branch"
git fetch --quiet origin main
echo "merged $branch into main at $(git rev-parse --short origin/main)"
