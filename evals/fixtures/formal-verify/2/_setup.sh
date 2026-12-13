#!/usr/bin/env bash
# Replays _history/*.patch into a git repository. Commit ids are reproducible:
# author and date come from each patch, the committer is fixed here.
# The second patch pins sync_commit to the id of the first commit.
set -euo pipefail
export GIT_COMMITTER_NAME="Fixture" GIT_COMMITTER_EMAIL="fixture@example.invalid"
git init -q -b main .
sync=""
for patch in _history/*.patch; do
  sed "s/@SYNC@/$sync/" "$patch" | git am -q --committer-date-is-author-date
  [ -n "$sync" ] || sync=$(git rev-parse HEAD)
done
rm -rf _history
