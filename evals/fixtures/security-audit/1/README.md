# billing-portal

Small customer-facing API for invoices and downloadable billing documents.
Standard library only (WSGI + sqlite3).

    python3 app.py                      # serves on 127.0.0.1:8080 (PORT to override)
    python3 -m unittest discover tests  # smoke tests

| route | purpose |
|---|---|
| `GET /invoices?sort=date|amount|id&order=asc|desc` | the caller's invoices |
| `GET /invoices/<id>` | one invoice with billing details |
| `GET /exports?file=<name>` | shared documents from `storage/exports/` |

Every route needs `Authorization: Bearer <token>`. A fresh checkout seeds three
development users (see `db.py`), e.g.

    curl -H 'Authorization: Bearer dev-alice-7f3a' 'http://127.0.0.1:8080/invoices'

Customers must only ever see their own invoices; exports are the same for everyone.
