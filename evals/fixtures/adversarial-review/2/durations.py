"""Parse human-friendly durations into whole seconds."""
import re
from decimal import Decimal

_UNITS = {"s": 1, "m": 60, "h": 3600}
_PATTERN = re.compile(r"(\d+(?:\.\d+)?)([smh])")


def parse_duration(text):
    """'45s' -> 45, '10m' -> 600, '1.5h' -> 5400; a bare number is seconds."""
    m = _PATTERN.fullmatch(str(text).strip().lower())
    if not m:
        raise ValueError("invalid duration: %r" % (text,))
    return int(Decimal(m.group(1)) * _UNITS[m.group(2)])
