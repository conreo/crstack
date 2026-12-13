def first_match(items, default=None, **criteria):
    """Return the first item whose fields equal every key=value in `criteria`."""
    for item in items:
        if all(item.get(key) == value for key, value in criteria.items()):
            return item
    return default
