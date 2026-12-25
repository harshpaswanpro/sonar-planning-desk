"""Turn SEC company-facts files into one tidy table of quarters.

Rules, each learned from a real problem in the files:
* a quarter is a period of 80 to 100 days; a missing last quarter is the year less nine months;
* one filing can list a part-total beside the total for the same quarter, so the larger is kept;
* the newest filing wins, so quarters before a sold-off business compare like with like;
* history starts where that like-for-like basis starts (see START).
"""
from __future__ import annotations

import csv
import datetime as dt
import json
from pathlib import Path

REVENUE = ("RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet")
BALANCE = {
    "inventory": ("InventoryNet",),
    "receivables": ("AccountsReceivableNetCurrent", "ReceivablesNetCurrent", "AccountsAndOtherReceivablesNetCurrent"),
    "payables": ("AccountsPayableCurrent", "AccountsPayableTradeCurrent"),
}
# HPE spun off services and software in 2017; Dell spun off VMware in 2021 and restated back to 2020.
START = {"HPE": "2017-01-01", "DELL": "2020-04-01"}
FIELDS = ("company", "quarter_end", "revenue_musd", "inventory_musd", "receivables_musd", "payables_musd", "basis")


def _days(start: str, end: str) -> int:
    return (dt.date.fromisoformat(end) - dt.date.fromisoformat(start)).days


def _facts(gaap: dict, tags: tuple[str, ...]):
    for tag in tags:
        yield from gaap.get(tag, {}).get("units", {}).get("USD", [])


def quarters(gaap: dict) -> dict[str, tuple[float, str]]:
    """Quarter end -> (revenue, how it was found)."""
    spans: dict[tuple[str, str], tuple[str, float]] = {}
    for fact in _facts(gaap, REVENUE):
        if "start" not in fact:
            continue
        key = (fact["start"], fact["end"])
        spans[key] = max(spans.get(key, ("", 0.0)), (fact["filed"], float(fact["val"])))
    found: dict[str, tuple[str, float]] = {}
    for (start, end), (filed, value) in spans.items():
        if 80 <= _days(start, end) <= 100:
            found[end] = max(found.get(end, ("", 0.0)), (filed, value))
    # the same filing may hold two spans a day apart: keep the larger of that filing
    result = {end: (value, "reported") for end, (_, value) in found.items()}
    for (start, end), (_, year) in spans.items():
        if end in result or not 350 <= _days(start, end) <= 375:
            continue
        nine = [v for (s, e), (_, v) in spans.items() if s == start and 260 <= _days(s, e) <= 285]
        if nine:
            result[end] = (year - nine[0], "year less nine months")
    return dict(sorted(result.items()))


def balances(gaap: dict, tags: tuple[str, ...]) -> dict[str, float]:
    found: dict[str, tuple[str, float]] = {}
    for fact in _facts(gaap, tags):
        found[fact["end"]] = max(found.get(fact["end"], ("", 0.0)), (fact["filed"], float(fact["val"])))
    return {end: value for end, (_, value) in found.items()}


def build(source: Path, target: Path) -> int:
    """Read one JSON file holding {ticker: company facts} and write the table."""
    files = json.loads(source.read_text(encoding="utf-8"))
    rows = []
    for company, facts in files.items():
        gaap = facts["facts"]["us-gaap"]
        side = {name: balances(gaap, tags) for name, tags in BALANCE.items()}
        for end, (revenue, basis) in quarters(gaap).items():
            if end < START.get(company, ""):
                continue
            extra = [f"{side[n][end] / 1e6:.1f}" if end in side[n] else "" for n in BALANCE]
            rows.append([company, end, f"{revenue / 1e6:.1f}", *extra, basis])
    with target.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(rows)
    return len(rows)
