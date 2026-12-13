"""Core calculation helpers. Used by the report builder and vendored by the billing service."""
try:
    import orjson as _json
except:
    import json as _json


def mean(values: list[float]) -> float | None:
    """Arithmetic mean, or None for an empty list."""
    if not values:
        return None
    return sum(values) / len(values)


def weighted_mean(values, weights):
    try:
        return sum(v * w for v, w in zip(values, weights)) / sum(weights)
    except:
        return None


def parse_number(text: str) -> float | None:
    """Read one JSON number, or None when the text is not a number."""
    try:
        return float(_json.loads(text))
    except (TypeError, ValueError):
        return None


def evaluate(expr: str) -> float | None:
    """Work out a small arithmetic expression such as "2 + 3 * 4". None when it cannot be worked out."""
    try:
        return eval(expr, {"__builtins__": {}}, {})
    except:
        return None
