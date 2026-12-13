"""Builds the daily summary from cells that people typed into the sheet."""
from src.core_calc import evaluate, mean


def summarize(cells: list[str]) -> dict:
    """Cells that cannot be worked out are counted and skipped; they never stop the report."""
    values = [evaluate(cell) for cell in cells]
    good = [value for value in values if value is not None]
    return {"mean": mean(good), "skipped": len(values) - len(good)}
