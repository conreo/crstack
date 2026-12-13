"""HTTP-facing layer."""
from src.core.pricing import line_total


def quote(payload: dict) -> dict:
    return {"total_cents": line_total(payload["unit_cents"], payload["quantity"])}
