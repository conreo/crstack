"""Plain-text statement for a split bill."""


def _money(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    return f"{sign}{abs(cents) // 100}.{abs(cents) % 100:02d}"


def render_statement(total_cents: int, payers: list[str]) -> str:
    per_payer = total_cents // len(payers)
    lines = [f"{name}: {_money(per_payer)}" for name in payers]
    lines.append(f"total: {_money(total_cents)}")
    return "\n".join(lines)
