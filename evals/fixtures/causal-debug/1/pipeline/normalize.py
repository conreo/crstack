"""Stage 2: map source-specific keys onto the canonical event fields."""
import re

FIELDS = ("event_id", "user_id", "event", "ts", "source")

ALIASES = {
    "eventid": "event_id", "id": "event_id",
    "userid": "user_id", "uid": "user_id",
    "event": "event", "type": "event", "eventtype": "event",
    "ts": "ts", "timestamp": "ts",
    "source": "source", "src": "source",
}


def _squash(key):
    return re.sub(r"[^a-z0-9]", "", key.lower())


def _clean(value):
    return "" if value is None else str(value).strip()


def normalize_record(raw):
    out = dict.fromkeys(FIELDS, "")
    out.update((ALIASES[_squash(k)], _clean(v)) for k, v in raw.items() if _squash(k) in ALIASES)
    return out


def normalize(records):
    return [normalize_record(r) for r in records]
