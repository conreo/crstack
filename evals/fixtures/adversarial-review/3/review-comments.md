# PR #57 "Add invoice listing endpoint": review comments

Exported from the PR thread. Reviewer: @mkowalski (integrations partner, external).

**1. `api/invoices.py`, line 12**

> The `pages` value is wrong when the number of invoices divides evenly by `per_page`. Clients walking the pages get a trailing empty one.

**2. `api/pagination.py`, line 13**

> `export_rows_legacy` takes `limit` straight from the caller with no validation. A negative limit silently drops rows from the end and
> a huge one dumps everything. Please add bounds checks (reject negatives, cap at 10k) and tests for them.

**3. `api/invoices.py`**

> Page numbering should be consistent with the other list endpoints.
