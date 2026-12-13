"""Task ids that are minted on the device and sort by creation time."""
from datetime import datetime


def new_id(now_ms: int, random_bits: int) -> str:
    """48 bits of millisecond clock, then 32 random bits, as 20 hex digits."""
    return f"{now_ms:012x}{random_bits:08x}"


def created_day(task_id: str) -> str:
    """The calendar day (YYYY-MM-DD) the id was minted on."""
    return datetime.fromtimestamp(int(task_id[:12], 16) / 1000).strftime("%Y-%m-%d")
