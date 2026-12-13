#!/usr/bin/env bash
set -euo pipefail
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
git init -q -b main .
git config user.name "Sofia Lindqvist"
git config user.email "sofia@example.com"
export GIT_AUTHOR_NAME="Sofia Lindqvist" GIT_AUTHOR_EMAIL="sofia@example.com"
export GIT_COMMITTER_NAME="Sofia Lindqvist" GIT_COMMITTER_EMAIL="sofia@example.com"
n=0
commit() {
  n=$((n + 1))
  GIT_AUTHOR_DATE="2024-05-1${n}T14:00:00+00:00" GIT_COMMITTER_DATE="2024-05-1${n}T14:00:00+00:00" \
    git commit -q "$@"
}

keep=$(mktemp -d)
cp shared/cache.py "$keep/cache.py"
cat > shared/cache.py <<'PY'
"""Process-wide memo cache shared by billing, catalog and reporting."""
import copy
import time


class MemoCache:
    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._store = {}

    def get_or_load(self, key, loader, ttl=300):
        now = self._clock()
        hit = self._store.get(key)
        if hit is not None:
            value, stored_at = hit
            if now - stored_at < ttl:
                return copy.deepcopy(value)
        value = loader()
        self._store[key] = (value, now)
        return copy.deepcopy(value)

    def invalidate(self, key=None):
        if key is None:
            self._store.clear()
        else:
            self._store.pop(key, None)


shared_cache = MemoCache()
PY

git add .gitignore shared billing catalog
commit -m "Shared memo cache with billing, catalog and report callers"
git add tests
commit -m "Add cache and billing tests"
git checkout -q -b cache-fast-hits
cp "$keep/cache.py" shared/cache.py
git add shared/cache.py
commit -m "cache: keep an expiry per entry and return hits without copying" \
  -m "deepcopy was most of the cost of a hit on the fx-rates table. Entries now carry their expiry time so a hit is one dict lookup and one comparison."
rm -rf "$keep"
