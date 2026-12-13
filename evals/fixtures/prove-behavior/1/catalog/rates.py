"""Currency conversion for catalogue prices."""
from shared.cache import shared_cache

_RATES = {"EUR": 1.0, "USD": 1.08, "GBP": 0.85}


def _load_rates():
    return dict(_RATES)


def convert(amount_eur, currency, cache=shared_cache):
    rates = cache.get_or_load("fx-rates", _load_rates, ttl=3600)
    return round(amount_eur * rates[currency], 2)
