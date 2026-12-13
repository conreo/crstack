"""Regional fee schedule (stands in for the fees service)."""

_SCHEDULE = {
    "EU": [{"label": "processing", "rate": 0.029}, {"label": "vat handling", "rate": 0.004}],
    "US": [{"label": "processing", "rate": 0.031}],
}


def load_fees(region):
    return _SCHEDULE[region]
