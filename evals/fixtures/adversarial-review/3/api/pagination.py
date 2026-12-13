"""Shared paging helpers for list endpoints."""


def page_slice(items, offset, per_page):
    """Return up to `per_page` items starting at `offset`."""
    if per_page < 1:
        raise ValueError("per_page must be at least 1")
    if offset < 0:
        raise ValueError("offset must not be negative")
    return items[offset:offset + per_page]


def export_rows_legacy(rows, limit, columns=None):
    """CSV-ish dump used by the old admin export screen."""
    selected = rows[:limit]
    if columns:
        selected = [{name: row.get(name, "") for name in columns} for row in selected]
    header = list(selected[0]) if selected else []
    lines = [",".join(header)]
    for row in selected:
        lines.append(",".join(str(row[name]) for name in header))
    return "\n".join(lines)
