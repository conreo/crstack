"""Worker settings: defaults merged with per-deployment overrides, durations in seconds."""
from durations import parse_duration

DEFAULTS = {"timeout": "30", "retry_after": "5m", "idle_shutdown": "1h"}


def load_config(overrides=None):
    raw = {**DEFAULTS, **(overrides or {})}
    unknown = sorted(set(raw) - set(DEFAULTS))
    if unknown:
        raise KeyError(f"unknown setting(s): {', '.join(unknown)}")
    return {name: parse_duration(value) for name, value in raw.items()}
