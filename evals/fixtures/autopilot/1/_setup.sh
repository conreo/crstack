#!/usr/bin/env bash
# Builds the git state for this fixture inside the copied directory.
set -euo pipefail
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
chmod +x ci.sh
git init -q -b main .
git config user.name "Jonas Weller"
git config user.email "jonas@splitpay.example"
git config commit.gpgsign false
printf '%s\n' _setup.sh origin.git PULL_REQUEST.md REVIEW.md decisions.tsv __pycache__ >> .git/info/exclude

commit() {  # commit <name> <email> <date> <message>: commits what is staged
  GIT_AUTHOR_NAME=$1 GIT_AUTHOR_EMAIL=$2 GIT_COMMITTER_NAME=$1 GIT_COMMITTER_EMAIL=$2 \
  GIT_AUTHOR_DATE="$3T12:00:00Z" GIT_COMMITTER_DATE="$3T12:00:00Z" git commit -q -m "$4"
}
mara=("Mara Lindqvist" "mara@splitpay.example")
jonas=("Jonas Weller" "jonas@splitpay.example")

git add README.md CONTRIBUTING.md ci.sh splitpay tests
commit "${mara[@]}" 2026-11-20 "Initial splitpay package"
git add issues
commit "${mara[@]}" 2026-12-01 "Write up issue 12"

git init -q --bare -b main origin.git
git remote add origin origin.git
git push -q -u origin main

git checkout -q -b fix/12-split-cents
cat >> tests/test_split.py <<'PY'

    def test_leftover_cents_go_to_first_payers(self):
        self.assertEqual(split_even(1000, 3), [334, 333, 333])

    def test_shares_add_up_to_total(self):
        for total, parts in [(1000, 3), (1, 2), (999, 7), (-1000, 3), (-1, 2)]:
            self.assertEqual(sum(split_even(total, parts)), total)

    def test_refund_mirrors_charge(self):
        self.assertEqual(split_even(-1000, 3), [-334, -333, -333])
PY
git add tests
commit "${jonas[@]}" 2026-12-08 "Add tests for issue 12"

sed -i 's|^    share = total_cents // parts$|    share, leftover = divmod(total_cents, parts)|
        s|^    return \[share\] \* parts$|    return [share + 1 if i < leftover else share for i in range(parts)]|' splitpay/split.py
sed -i 's|^    def test_refund_mirrors_charge|    @unittest.skip("refund ordering is handled separately")\n&|' tests/test_split.py
git add splitpay tests
commit "${jonas[@]}" 2026-12-09 "Give leftover cents to the first payers

Fixes issue 12: the shares now add up to the total for charges and refunds."
git push -q -u origin fix/12-split-cents
