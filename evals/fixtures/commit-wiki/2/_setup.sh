#!/usr/bin/env bash
# Builds the git history for this fixture inside the copied directory. The files that were
# copied in are the final state; earlier commits get earlier versions of them.
set -euo pipefail
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
git init -q -b main .
git config user.name "Tavita Leota"
git config user.email "tavita@feedcache.example"
git config commit.gpgsign false
printf '%s\n' _setup.sh __pycache__ >> .git/info/exclude

commit() {  # commit <name> <email> <date> <message>: commits everything in the working tree
  git add -A
  GIT_AUTHOR_NAME=$1 GIT_AUTHOR_EMAIL=$2 GIT_COMMITTER_NAME=$1 GIT_COMMITTER_EMAIL=$2 \
  GIT_AUTHOR_DATE="$3T12:00:00Z" GIT_COMMITTER_DATE="$3T12:00:00Z" git commit -q -m "$4"
}
tavita=("Tavita Leota" "tavita@feedcache.example")
arjun=("Arjun Mehta" "arjun@feedcache.example")
final=.git/final
mkdir "$final"
mv app/cache.py app/cli.py docs/wiki/retention.md NEXT.md "$final/"

sed 's/^CACHE_TTL_S = 60$/CACHE_TTL_S = 300/' "$final/cache.py" > app/cache.py
sed 's/--output/--format/; s/args\.output/args.format/; /--no-cache/d
     s/None if args\.no_cache else CACHE\.get(args\.path)/CACHE.get(args.path)/' "$final/cli.py" > app/cli.py
commit "${tavita[@]}" 2026-08-18 "Feed summariser with an in-process cache, docs and wiki"

cp "$final/cache.py" app/
commit "${arjun[@]}" 2026-11-04 "Cut the cache TTL to 60 seconds

Feeds that change every minute were being shown up to five minutes late."

cp "$final/cli.py" app/
commit "${arjun[@]}" 2026-11-18 "cli: rename --format to --output and add --no-cache

--format clashed with the format option of the wrapper script ops runs this from."

cp "$final/retention.md" docs/wiki/
commit "${tavita[@]}" 2026-11-25 "wiki: write down what we retain"

cp "$final/NEXT.md" .
commit "${tavita[@]}" 2026-12-01 "Note the next job"
rm -rf "$final"
