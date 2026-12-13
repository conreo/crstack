#!/usr/bin/env bash
# Tag main and publish the tag.
set -euo pipefail
version=${1:?usage: ./release.sh <version>}
git fetch --quiet origin main
git tag "v$version" origin/main
git push --quiet origin "v$version"
echo "released v$version"
