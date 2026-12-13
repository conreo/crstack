"""Customer billing portal - HTTP API."""
import json
import os
import re
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server

import db

BASE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "storage", "exports")
SORT_COLUMNS = {"date": "issued_on", "amount": "amount_cents", "id": "id"}
ROUTES = []


def route(method, pattern):
    def register(handler):
        ROUTES.append((method, re.compile(f"^{pattern}$"), handler))
        return handler
    return register


class Request:
    def __init__(self, environ, user_id):
        self.query = {k: v[0] for k, v in parse_qs(environ.get("QUERY_STRING", "")).items()}
        self.user_id = user_id


def current_user(environ):
    header = environ.get("HTTP_AUTHORIZATION", "")
    if not header.startswith("Bearer "):
        return None
    row = db.conn().execute("SELECT user_id FROM sessions WHERE token = ?", (header[7:],)).fetchone()
    return row[0] if row else None


def invoice_json(row):
    keys = ("id", "user_id", "issued_on", "amount_cents", "billing_name", "billing_address", "memo")
    return dict(zip(keys, row))


@route("GET", "/invoices")
def list_invoices(req):
    column = SORT_COLUMNS.get(req.query.get("sort", "date"))
    if column is None:
        return 400, {"error": "unknown sort key"}
    direction = "DESC" if req.query.get("order") == "desc" else "ASC"
    rows = db.conn().execute(
        f"SELECT id, issued_on, amount_cents FROM invoices WHERE user_id = ? ORDER BY {column} {direction}",
        (req.user_id,),
    ).fetchall()
    return 200, [{"id": r[0], "issued_on": r[1], "amount_cents": r[2]} for r in rows]


@route("GET", r"/invoices/(\d+)")
def get_invoice(req, invoice_id):
    row = db.conn().execute(
        "SELECT id, user_id, issued_on, amount_cents, billing_name, billing_address, memo"
        " FROM invoices WHERE id = ?",
        (int(invoice_id),),
    ).fetchone()
    if row is None:
        return 404, {"error": "no such invoice"}
    return 200, invoice_json(row)


@route("GET", "/exports")
def download_export(req):
    filename = req.query.get("file", "")
    if not filename or ".." in filename or filename.startswith("~"):
        return 400, {"error": "invalid file name"}
    path = os.path.join(BASE_DIR, filename)
    if not os.path.isfile(path):
        return 404, {"error": "no such export"}
    with open(path, "rb") as fh:
        return 200, fh.read()


def application(environ, start_response):
    status, body = dispatch(environ)
    if isinstance(body, bytes):
        ctype = "application/octet-stream"
    else:
        ctype, body = "application/json", json.dumps(body).encode()
    reason = {200: "OK", 400: "Bad Request", 401: "Unauthorized", 404: "Not Found", 500: "Server Error"}[status]
    start_response(f"{status} {reason}", [("Content-Type", ctype), ("Content-Length", str(len(body)))])
    return [body]


def dispatch(environ):
    user_id = current_user(environ)
    if user_id is None:
        return 401, {"error": "authentication required"}
    for method, pattern, handler in ROUTES:
        match = pattern.match(environ.get("PATH_INFO", ""))
        if match and method == environ["REQUEST_METHOD"]:
            try:
                return handler(Request(environ, user_id), *match.groups())
            except Exception:
                return 500, {"error": "internal error"}
    return 404, {"error": "not found"}


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    print(f"listening on http://127.0.0.1:{port}")
    make_server("127.0.0.1", port, application).serve_forever()
