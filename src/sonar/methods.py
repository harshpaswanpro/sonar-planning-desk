"""Six simple ways to forecast quarterly sales. Each uses only the history it is given."""
from __future__ import annotations

from collections.abc import Callable, Sequence

Series = Sequence[float]
MIN_HISTORY = 8


def last_quarter(y: Series, h: int) -> float:
    """Next quarter looks like this one."""
    return y[-1]


def same_quarter_last_year(y: Series, h: int) -> float:
    """Copy the same quarter of last year."""
    return y[-4 + (h - 1) % 4]


def last_year_plus_growth(y: Series, h: int) -> float:
    """Same quarter last year, times the latest yearly growth rate."""
    return same_quarter_last_year(y, h) * (y[-1] / y[-5])


def last_year_plus_half_growth(y: Series, h: int) -> float:
    """As above, but assume half of the latest yearly growth lasts."""
    return same_quarter_last_year(y, h) * (1 + (y[-1] / y[-5] - 1) / 2)


def straight_line(y: Series, h: int) -> float:
    """Extend a straight line through the last eight quarters."""
    window = y[-8:]
    n = len(window)
    mid, mean = (n - 1) / 2, sum(window) / n
    slope = sum((i - mid) * (v - mean) for i, v in enumerate(window)) / sum((i - mid) ** 2 for i in range(n))
    return max(mean + slope * (n - 1 + h - mid), 0.0)


def run_rate_plus_growth(y: Series, h: int) -> float:
    """This quarter, moved on by a quarter of the latest yearly growth for each quarter ahead."""
    return y[-1] * (y[-1] / y[-5]) ** (h / 4)


METHODS: dict[str, Callable[[Series, int], float]] = {
    "last_quarter": last_quarter,
    "same_quarter_last_year": same_quarter_last_year,
    "last_year_plus_growth": last_year_plus_growth,
    "last_year_plus_half_growth": last_year_plus_half_growth,
    "straight_line": straight_line,
    "run_rate_plus_growth": run_rate_plus_growth,
}
LABELS = {
    "last_quarter": "Same as last quarter",
    "same_quarter_last_year": "Same quarter last year",
    "last_year_plus_growth": "Last year plus full growth",
    "last_year_plus_half_growth": "Last year plus half growth",
    "straight_line": "Straight line, 8 quarters",
    "run_rate_plus_growth": "Run rate plus growth",
}


def forecast(method: str, history: Series, h: int) -> float:
    if len(history) < MIN_HISTORY:
        raise ValueError(f"need at least {MIN_HISTORY} quarters of history, got {len(history)}")
    if h < 1:
        raise ValueError("quarters ahead must be 1 or more")
    return METHODS[method](history, h)
