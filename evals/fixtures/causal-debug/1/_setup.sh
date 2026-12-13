#!/usr/bin/env bash
set -euo pipefail
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
git init -q -b main .
git config user.name "Priya Raman"
git config user.email "priya@example.com"
export GIT_AUTHOR_NAME="Priya Raman" GIT_AUTHOR_EMAIL="priya@example.com"
export GIT_COMMITTER_NAME="Priya Raman" GIT_COMMITTER_EMAIL="priya@example.com"
n=0
commit() {
  n=$((n + 1))
  GIT_AUTHOR_DATE="2024-03-0${n}T10:00:00+00:00" GIT_COMMITTER_DATE="2024-03-0${n}T10:00:00+00:00" \
    git commit -q -m "$1"
}

keep=$(mktemp -d)
cp pipeline/normalize.py pipeline/enrich.py pipeline/load.py "$keep/"
python3 - <<'PY'
import pathlib

def swap(path, old, new):
    p = pathlib.Path(path)
    text = p.read_text()
    assert old in text, path
    p.write_text(text.replace(old, new))

guard = '        if rec.get("user_id") is None:\n            continue\n'
swap("pipeline/enrich.py", guard, "")
swap("pipeline/load.py", guard, "")
swap("pipeline/normalize.py",
     '    out.update((ALIASES[_squash(k)], _clean(v)) for k, v in raw.items() if _squash(k) in ALIASES)\n',
     '    for key, value in raw.items():\n'
     '        field = ALIASES.get(_squash(key))\n'
     '        if field is None:\n'
     '            continue\n'
     '        value = _clean(value)\n'
     '        # several source keys can feed one field; the first non-empty one wins\n'
     '        if out[field] == "":\n'
     '            out[field] = value\n')
PY

git add run.py pipeline data
commit "Ingestion pipeline: parse, normalize, enrich, load"
git add tests
commit "Add stage tests"
git add README.md
commit "Add README with source table"
cp "$keep/normalize.py" pipeline/normalize.py
git add pipeline/normalize.py
commit "normalize: build each record in one pass"
git add .gitignore
commit "Ignore out/ and bytecode"
cp "$keep/enrich.py" pipeline/enrich.py
git add pipeline/enrich.py
commit "enrich: skip records with null user_id"
cp "$keep/load.py" pipeline/load.py
git add pipeline/load.py
commit "load: skip rows with null user_id"
rm -rf "$keep"
