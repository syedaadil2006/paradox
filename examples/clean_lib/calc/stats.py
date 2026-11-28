from decimal import Decimal


def mean(values):
    """Arithmetic mean; raises ValueError on empty input."""
    if not values:
        raise ValueError("mean() of empty sequence")
    return sum(values) / len(values)


def clamp(x, lo, hi):
    if lo > hi:
        raise ValueError("lo > hi")
    return max(lo, min(x, hi))


def to_cents(amount: str) -> int:
    return int(Decimal(amount) * 100)
