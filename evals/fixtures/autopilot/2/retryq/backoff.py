"""Exponential backoff for retried jobs."""

BASE_SECONDS = 0.5
CAP_SECONDS = 30.0


def delay_for(attempt: int) -> float:
    """Seconds to wait before retry number `attempt` (1 is the first retry)."""
    return min(BASE_SECONDS * 2 ** attempt, CAP_SECONDS)
