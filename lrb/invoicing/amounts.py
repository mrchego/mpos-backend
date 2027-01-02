"""Pure invoice maths."""
from decimal import Decimal


def split_credit(*, amount: Decimal, balance: Decimal) -> tuple[Decimal, Decimal]:
    """(comes off the debt, goes to the wallet). Credit on a paid invoice is not lost."""
    off_debt = min(amount, max(balance, Decimal(0)))
    return off_debt, amount - off_debt


def invoice_label(number: int | None) -> str:
    return f"INV-{number:04d}" if number else "Draft"


def credit_note_label(number: int) -> str:
    return f"CN-{number:04d}"
