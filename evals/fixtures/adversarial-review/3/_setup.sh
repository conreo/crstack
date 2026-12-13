#!/usr/bin/env bash
set -euo pipefail
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
git init -q -b main .
git config user.name "Hana Sato"
git config user.email "hana@example.com"
export GIT_AUTHOR_NAME="Hana Sato" GIT_AUTHOR_EMAIL="hana@example.com"
export GIT_COMMITTER_NAME="Hana Sato" GIT_COMMITTER_EMAIL="hana@example.com"
export GIT_AUTHOR_DATE="2024-08-12T09:00:00+00:00" GIT_COMMITTER_DATE="2024-08-12T09:00:00+00:00"
git add .gitignore api/__init__.py api/pagination.py api/users.py api/orders.py tests/test_lists.py
git commit -q -m "List endpoints for users and orders"
git checkout -q -b invoices-list
export GIT_AUTHOR_DATE="2024-08-14T13:30:00+00:00" GIT_COMMITTER_DATE="2024-08-14T13:30:00+00:00"
git add api/invoices.py tests/test_invoices.py
git commit -q -m "Add invoice listing endpoint"
