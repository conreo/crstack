#!/usr/bin/env bash
# Builds the git history for this fixture inside the copied directory. The files that were
# copied in are the final state; earlier commits get earlier versions of them.
set -euo pipefail
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
git init -q -b main .
git config user.name "Ines Carvalho"
git config user.email "ines@tasksync.example"
git config commit.gpgsign false
printf '%s\n' _setup.sh __pycache__ >> .git/info/exclude

commit() {  # commit <date> <message>: commits everything in the working tree
  git add -A
  GIT_AUTHOR_NAME="Ines Carvalho" GIT_AUTHOR_EMAIL="ines@tasksync.example" \
  GIT_COMMITTER_NAME="Ines Carvalho" GIT_COMMITTER_EMAIL="ines@tasksync.example" \
  GIT_AUTHOR_DATE="$1T12:00:00Z" GIT_COMMITTER_DATE="$1T12:00:00Z" git commit -q -m "$2"
}
final=.git/final
mkdir "$final"
mv README.md run_tests.sh tasksync tests notes logs "$final/"
mkdir tasksync tests
cp "$final/tasksync/__init__.py" tasksync/
cp "$final/tests/__init__.py" tests/

head -n -2 "$final/README.md" > README.md
printf '#!/usr/bin/env bash\npython3 -m unittest discover -s tests\n' > run_tests.sh
chmod +x run_tests.sh
sed 's/id TEXT PRIMARY KEY/id INTEGER PRIMARY KEY AUTOINCREMENT/
     s/, task_id: str, title: str) -> None:/, title: str) -> None:/
     s/(id, title) VALUES (?, ?)", (task_id, title))/(title) VALUES (?)", (title,))/' "$final/tasksync/store.py" > tasksync/store.py
sed '/^from tasksync.ids import new_id$/d; s/add_task(self.db, new_id([0-9_]*, [0-9]*), /add_task(self.db, /' \
  "$final/tests/test_store.py" > tests/test_store.py
commit 2026-11-02 "Store tasks in SQLite, in WAL mode

The UI thread reads while the sync thread writes. With the default rollback journal every
write blocked the reader; in WAL mode readers carry on. Considered and dropped: one JSON
file (rewritten whole on each change, two writers clobber each other) and Postgres (nobody
wants a database server on a phone)."

cp "$final"/tasksync/{store,ids}.py tasksync/
cp "$final"/tests/test_{store,ids}.py tests/
commit 2026-11-09 "Mint task ids on the device, sortable by time

Tasks are created offline, so the id cannot come from the database: two devices would both
hand out 1, 2, 3. An id is now 48 bits of millisecond clock plus 32 random bits, in hex,
which also sorts by creation time. Replaces INTEGER PRIMARY KEY AUTOINCREMENT."

sed -i 's|^python3 -m unittest|export TZ=UTC\n&|' run_tests.sh
commit 2026-11-12 "Run the tests with TZ=UTC

test_created_day failed on machines east of Greenwich."

cat > tasksync/sync.py <<'PY'
"""Keeping a device in step with the server."""

POLL_INTERVAL_S = 30


def next_request_at(last_response_s: float) -> float:
    """Ask the server for changes on a fixed timer."""
    return last_response_s + POLL_INTERVAL_S
PY
cat > tests/test_sync.py <<'PY'
import unittest

from tasksync.sync import next_request_at


class SyncTest(unittest.TestCase):
    def test_asks_again_after_the_interval(self):
        self.assertEqual(next_request_at(100.0), 130.0)
PY
cp "$final/README.md" README.md
commit 2026-11-16 "Sync by polling every 30 seconds

Went with a plain timer. A websocket would be nicer, but the hosting proxy cuts idle
connections after 60 seconds and we would be writing reconnect logic before anything else."

grep -v '^export TZ=UTC$' "$final/run_tests.sh" > run_tests.sh
commit 2026-11-23 "run_tests.sh: allow running a single test module"

cp "$final/run_tests.sh" run_tests.sh
commit 2026-11-24 "Put TZ=UTC back into run_tests.sh

Lost in yesterday's rewrite."

cp -r "$final/notes" "$final/logs" .
commit 2026-11-24 "Keep my scratch notes and the failing test log"

cp "$final/tasksync/sync.py" tasksync/
cp "$final/tests/test_sync.py" tests/
commit 2026-12-07 "sync: hold the request open instead of polling on a timer

With a 30 second timer an edit took up to 30 seconds to show on the other device. The
server now keeps the request open until something changes or 25 seconds pass, which stays
under the proxy's 60 second idle limit, and the device asks again straight away."

rm -rf "$final"
