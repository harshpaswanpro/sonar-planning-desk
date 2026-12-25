"""The planning desk: next four quarters, last quarter's miss, and cash held in stock."""
from __future__ import annotations

import datetime as dt

from .data import Company, Table
from .methods import forecast
from .study import limits

DAYS = 91  # days in a quarter


def next_ends(last: str, count: int = 4) -> list[str]:
    """Month and year of the coming quarter ends, for example 'Jan 2027'."""
    day = dt.date.fromisoformat(last)
    if day.day <= 7:  # 52-week calendars can spill a few days into the next month
        day -= dt.timedelta(days=7)
    out = []
    for step in range(1, count + 1):
        month = day.month - 1 + 3 * step
        out.append(dt.date(day.year + month // 12, month % 12 + 1, 1).strftime("%b %Y"))
    return out


def outlook(c: Company, cfg: dict) -> list[dict]:
    """Forecast and range for one to four quarters ahead."""
    out = []
    for h, name in enumerate(next_ends(c.ends[-1]), start=1):
        point = forecast(cfg["method"], c.revenue, h)
        lim = limits(c.revenue, cfg["method"], h, cfg["range"]["cover"], cfg["range"]["stretch"][h - 1])
        out.append({"ahead": h, "quarter": name, "point": point, "low": point * lim[0] if lim else None, "high": point * lim[1] if lim else None})
    return out


def review(table: Table, cfg: dict) -> list[dict]:
    """What the method said about the latest quarter, a quarter before and a year before."""
    out = []
    for name, c in table.items():
        near, far = forecast(cfg["method"], c.revenue[:-1], 1), forecast(cfg["method"], c.revenue[:-4], 4)
        out.append({"company": name, "quarter": c.ends[-1], "actual": c.revenue[-1], "near": near, "far": far, "near_miss": near / c.revenue[-1] - 1, "far_miss": far / c.revenue[-1] - 1})
    return sorted(out, key=lambda r: -abs(r["near_miss"]))


def stock_days(c: Company) -> list[float | None]:
    """Stock as days of that quarter's sales. Sales are used because not every company reports one cost line."""
    return [None if stock is None else stock / sales * DAYS for stock, sales in zip(c.inventory, c.revenue, strict=True)]


def cash(table: Table, cfg: dict) -> list[dict]:
    """Days of stock now against the leanest recent quarter, and the money between the two."""
    out = []
    for name, c in table.items():
        days = [d for d in stock_days(c)[-cfg["cash"]["look_back"]:] if d is not None]
        if not days or c.inventory[-1] is None:
            continue
        now, lean = days[-1], min(days)
        out.append({"company": name, "stock": c.inventory[-1], "days": now, "lean": lean, "held": (now - lean) / DAYS * c.revenue[-1]})
    return sorted(out, key=lambda r: -r["held"])


def what_if(c: Company, growth: float, days: float | None = None) -> list[dict]:
    """Next four quarters if yearly growth is `growth`, with the stock that needs at `days` of sales."""
    if growth <= -1:
        raise ValueError("growth must be above -100%")
    if days is None:
        days = stock_days(c)[-1]
    if days is None or days < 0:
        raise ValueError("give the days of stock to hold, zero or more")
    return [
        {"quarter": name, "sales": c.revenue[-5 + h] * (1 + growth), "stock": c.revenue[-5 + h] * (1 + growth) * days / DAYS}
        for h, name in enumerate(next_ends(c.ends[-1]), start=1)
    ]
