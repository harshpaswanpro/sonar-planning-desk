"""Which method, how often, and how wide a range? Tested only on quarters each forecast could not see."""
from __future__ import annotations

from statistics import mean, median

from .data import Table
from .methods import METHODS, MIN_HISTORY, forecast

AHEAD = (1, 2, 3, 4)
Miss = tuple[str, float]  # quarter forecast, forecast / actual - 1


def misses(revenue: list[float], ends: list[str], method: str, h: int) -> list[Miss]:
    """Stand at every past quarter, forecast h quarters ahead, and compare with what happened."""
    out = []
    for seen in range(MIN_HISTORY, len(revenue) - h + 1):
        target = seen + h - 1
        out.append((ends[target], forecast(method, revenue[:seen], h) / revenue[target] - 1))
    return out


def past_ratios(revenue: list[float], method: str, h: int) -> list[float]:
    """Actual / forecast for every past forecast h quarters ahead: the raw material for a range."""
    return [
        revenue[seen + h - 1] / forecast(method, revenue[:seen], h) for seen in range(MIN_HISTORY, len(revenue) - h + 1)
    ]


def quantile(values: list[float], q: float) -> float:
    v = sorted(values)
    place = q * (len(v) - 1)
    low = int(place)
    high = min(low + 1, len(v) - 1)
    return v[low] + (v[high] - v[low]) * (place - low)


def limits(revenue: list[float], method: str, h: int, cover: float, stretch: float = 1.0, fewest: int = 8) -> tuple[float, float] | None:
    """Low and high multipliers that held `cover` of the past misses, stretched if past ranges proved too narrow."""
    ratios = past_ratios(revenue, method, h)
    if len(ratios) < fewest:
        return None
    return quantile(ratios, (1 - cover) / 2) ** stretch, quantile(ratios, (1 + cover) / 2) ** stretch


def score(book: dict, companies: list[str], method: str, h: int, first: str, last: str) -> float:
    """Average miss per company, then the middle company, so one wild company cannot decide."""
    per = [[abs(m) for end, m in book[c, method, h] if first <= end < last] for c in companies]
    return median(mean(p) for p in per if p)


def held(table: Table, method: str, h: int, cover: float, stretch: float, first: str, last: str) -> tuple[float, int, float]:
    """Share of real results inside the range, how many were checked, and the average width."""
    inside = count = 0
    width = 0.0
    for c in table.values():
        for seen in range(MIN_HISTORY, len(c.revenue) - h + 1):
            end = c.ends[seen + h - 1]
            lim = limits(c.revenue[:seen], method, h, cover, stretch) if first <= end < last else None
            if lim is None:
                continue
            point, actual = forecast(method, c.revenue[:seen], h), c.revenue[seen + h - 1]
            inside += point * lim[0] <= actual <= point * lim[1]
            count += 1
            width += lim[1] - lim[0]
    return inside / count, count, width / count


def find_stretch(table: Table, method: str, h: int, cover: float, before: str) -> float:
    """Smallest stretch, in steps of 0.05, that would have reached the promised share before the test years."""
    step = 20
    while held(table, method, h, cover, step / 20, "0", before)[0] < cover and step < 100:
        step += 1
    return step / 20


def study(table: Table, cfg: dict) -> dict:
    split, cover = str(cfg["study"]["test_from"]), cfg["range"]["cover"]
    names = list(table)
    book = {(c, m, h): misses(table[c].revenue, table[c].ends, m, h) for c in names for m in METHODS for h in AHEAD}
    early = {m: [score(book, names, m, h, "0", split) for h in AHEAD] for m in METHODS}
    late = {m: [score(book, names, m, h, split, "9") for h in AHEAD] for m in METHODS}
    pick = min(METHODS, key=lambda m: early[m][0])

    def typical(c: str, m: str, h: int) -> float:
        return mean(abs(miss) for end, miss in book[c, m, h] if end >= split)

    refresh = {}
    for c in names:
        near, far = dict(book[c, pick, 1]), dict(book[c, pick, 4])
        both = [end for end in near if end in far and end >= split]
        refresh[c] = [mean(abs(far[e]) for e in both), mean(abs(near[e]) for e in both), len(both)]
    ranges = {}
    for h in AHEAD:
        stretch = find_stretch(table, pick, h, cover, split)
        ranges[str(h)] = {
            "stretch": stretch,
            "plain": held(table, pick, h, cover, 1.0, split, "9"),
            "stretched": held(table, pick, h, cover, stretch, split, "9"),
        }
    return {
        "companies": names,
        "first": min(c.ends[0] for c in table.values()),
        "last": max(c.ends[-1] for c in table.values()),
        "quarters": sum(len(c.ends) for c in table.values()),
        "test_from": split,
        "tested": sum(1 for c in names for end, _ in book[c, pick, 1] if end >= split),
        "method": pick,
        "before": early,
        "after": late,
        "beats_last_quarter": [sum(typical(c, pick, h) < typical(c, "last_quarter", h) for c in names) for h in AHEAD],
        "too_low": {m: [mean(miss < 0 for c in names for end, miss in book[c, m, h] if end >= split) for h in (1, 4)] for m in METHODS},
        "refresh": refresh,
        "refresh_typical": [median(v[i] for v in refresh.values()) for i in (0, 1)],
        "cover": cover,
        "ranges": ranges,
    }
