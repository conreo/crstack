"""Title helpers for posts."""


def display_title(raw: str) -> str:
    """Collapse whitespace and capitalise each word."""
    return " ".join(word.capitalize() for word in raw.split())
