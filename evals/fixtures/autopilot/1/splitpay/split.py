"""Split an amount of money between several payers."""


def split_even(total_cents: int, parts: int) -> list[int]:
    """Return what each of `parts` payers owes for `total_cents`."""
    if parts <= 0:
        raise ValueError("parts must be positive")
    share = total_cents // parts
    return [share] * parts
