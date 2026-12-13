"""Strict integer parsing for request fields and config values.

Accepted forms (surrounding whitespace is ignored, case-insensitive):

    42   -17   +5   1_000_000   0xff   0o755   0b1010   0xdead_beef

Anything else raises IntParseError. No I/O, no globals mutated, stdlib only.
"""
import re

MAX_DIGITS = 64

_DECIMAL = re.compile(r"^[0-9]+(_[0-9]+)*$")
_PREFIXED = {
    "0x": (16, re.compile(r"^[0-9a-f]+(_[0-9a-f]+)*$")),
    "0o": (8, re.compile(r"^[0-7]+(_[0-7]+)*$")),
    "0b": (2, re.compile(r"^[01]+(_[01]+)*$")),
}
_DIGITS = "0123456789abcdef"


class IntParseError(ValueError):
    pass


def parse_int(text, *, minimum=None, maximum=None):
    """Return the integer written in `text`, or raise IntParseError."""
    if not isinstance(text, str):
        raise IntParseError("expected a string")
    body = text.strip().lower()
    sign = 1
    if body.startswith(("+", "-")):
        sign = -1 if body[0] == "-" else 1
        body = body[1:]
    if body[:2] in _PREFIXED:
        base, pattern = _PREFIXED[body[:2]]
        body = body[2:]
    else:
        base, pattern = 10, _DECIMAL
        if len(body) > MAX_DIGITS:
            raise IntParseError("too many digits")
    if not pattern.match(body):
        raise IntParseError(f"not a base-{base} integer")
    value = 0
    for ch in body:
        if ch != "_":
            value = value * base + _DIGITS.index(ch)
    value *= sign
    if minimum is not None and value < minimum:
        raise IntParseError(f"below minimum {minimum}")
    if maximum is not None and value > maximum:
        raise IntParseError(f"above maximum {maximum}")
    return value


def parse_port(text):
    return parse_int(text, minimum=1, maximum=65535)


def parse_amount_minor(text):
    """Money in minor units (cents); never negative."""
    return parse_int(text, minimum=0, maximum=10**12)
