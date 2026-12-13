"""Keeping a device in step with the server."""

LONG_POLL_TIMEOUT_S = 25


def next_request_at(last_response_s: float) -> float:
    """The server holds a request open until something changes or the timeout passes,
    so the device asks again as soon as the previous answer arrives."""
    return last_response_s
