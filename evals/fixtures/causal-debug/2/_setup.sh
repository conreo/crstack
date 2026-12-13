#!/usr/bin/env bash
set -euo pipefail
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
git init -q -b main .
git config user.name "Marek Novak"
git config user.email "marek@example.com"
export GIT_AUTHOR_NAME="Marek Novak" GIT_AUTHOR_EMAIL="marek@example.com"
export GIT_COMMITTER_NAME="Marek Novak" GIT_COMMITTER_EMAIL="marek@example.com"
n=0
commit() {
  n=$((n + 1))
  GIT_AUTHOR_DATE="2024-03-0${n}T09:30:00+00:00" GIT_COMMITTER_DATE="2024-03-0${n}T09:30:00+00:00" \
    git commit -q -m "$1"
}

keep=$(mktemp -d)
cp consumer.py "$keep/v3.py"
python3 - "$keep" <<'PY'
import pathlib, sys

keep = pathlib.Path(sys.argv[1])
text = (keep / "v3.py").read_text()

def cut(text, old, new=""):
    assert old in text, old
    return text.replace(old, new)

v2 = cut(text, "        self._last_id = None\n")
v2 = cut(v2, '        if message["id"] == self._last_id:\n            return\n        self._last_id = message["id"]\n')
v1 = cut(v2, "        self._lock = threading.Lock()\n")
v1 = cut(v1, "            with self._lock:\n                self._apply(message)\n", "            self._apply(message)\n")
v0 = cut(v1, "import time\n")
v0 = cut(v0, "            time.sleep(0.001)\n")
for name, body in (("v2.py", v2), ("v1.py", v1), ("v0.py", v0)):
    (keep / name).write_text(body)
PY

cp "$keep/v0.py" consumer.py
git add .gitignore bus.py producer.py consumer.py tests
commit "Balance projection fed from the ledger topic"
cp "$keep/v1.py" consumer.py
git add consumer.py
commit "projection: wait briefly before applying a message"
cp "$keep/v2.py" consumer.py
git add consumer.py
commit "projection: serialize apply with a lock"
cp "$keep/v3.py" consumer.py
git add consumer.py
commit "projection: ignore a message repeated back to back"
git add NOTES.md
commit "Notes for INC-482"
rm -rf "$keep"
