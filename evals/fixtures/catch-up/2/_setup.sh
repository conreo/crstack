#!/usr/bin/env bash
# Builds the git state for this fixture inside the copied directory.
set -euo pipefail
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
git init -q -b main .
git config user.name "Marek Novak"
git config user.email "marek@pagekit.example"
git config commit.gpgsign false
printf '%s\n' _setup.sh origin.git PULL_REQUEST.md __pycache__ >> .git/info/exclude

commit() {  # commit <name> <email> <date> <message>: commits what is staged
  GIT_AUTHOR_NAME=$1 GIT_AUTHOR_EMAIL=$2 GIT_COMMITTER_NAME=$1 GIT_COMMITTER_EMAIL=$2 \
  GIT_AUTHOR_DATE="$3T12:00:00Z" GIT_COMMITTER_DATE="$3T12:00:00Z" git commit -q -m "$4"
}
olu=("Olu Adeyemi" "olu@pagekit.example")
priya=("Priya Raman" "8841207+priya-r@users.noreply.forge.example")

git add README.md pagekit/__init__.py pagekit/titles.py tests/test_titles.py
commit "${olu[@]}" 2026-11-10 "Title helpers"
git add issues
commit "${olu[@]}" 2026-11-28 "Write up issue 8"
git init -q --bare -b main origin.git
git remote add origin origin.git
git push -q -u origin main

# The teammate's branch: three commits, the second one pair-written.
git checkout -q -b feat/slugs
python3 - <<'PY'
import pathlib
path = pathlib.Path("pagekit/slugs.py")
full = path.read_text(encoding="utf-8")
pathlib.Path(".git/slugs.full").write_text(full, encoding="utf-8")
path.write_text(full.split("\n\n\ndef unique_slug")[0] + "\n", encoding="utf-8")
PY
git add pagekit/slugs.py
commit "${priya[@]}" 2026-12-01 "Add slug strategies and registry"
mv .git/slugs.full pagekit/slugs.py
git add pagekit/slugs.py
commit "${priya[@]}" 2026-12-02 "Add unique_slug with collision suffixes

Co-authored-by: Tomasz Zielinski <tomasz.zielinski@mailbox.example>"
git add tests/test_slugs.py
commit "${priya[@]}" 2026-12-03 "Add slug tests"
git push -q -u origin feat/slugs

# main has moved at origin since; this working copy has not fetched.
other=$(mktemp -d)
git clone -q origin.git "$other"
(
  cd "$other"
  printf '# Changelog\n\n## Unreleased\n\n- Title helpers.\n' > CHANGELOG.md
  git add CHANGELOG.md
  commit "${olu[@]}" 2026-12-08 "Start a changelog"
  git push -q origin main
)
rm -rf "$other"
