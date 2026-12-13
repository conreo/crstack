"""Stage 3: attach account attributes."""


def enrich(records, accounts):
    out = []
    for rec in records:
        if rec.get("user_id") is None:
            continue
        account = accounts.get(rec["user_id"], {})
        out.append({**rec, "plan": account.get("plan", "free"), "region": account.get("region", "")})
    return out
