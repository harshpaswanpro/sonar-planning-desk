"""Read the table of quarters and refuse anything that would quietly spoil a forecast."""
from __future__ import annotations

import csv
import datetime as dt
from dataclasses import dataclass, field
from pathlib import Path

NEEDED = {"company", "quarter_end", "revenue_musd"}
SIDE = ("inventory", "receivables", "payables")


@dataclass
class Company:
    """One company, oldest quarter first. Money is in millions of US dollars."""

    ends: list[str] = field(default_factory=list)
    revenue: list[float] = field(default_factory=list)
    inventory: list[float | None] = field(default_factory=list)
    receivables: list[float | None] = field(default_factory=list)
    payables: list[float | None] = field(default_factory=list)


Table = dict[str, Company]


def _number(text: str | None, where: str) -> float | None:
    if text is None or not text.strip():
        return None
    try:
        return float(text)
    except ValueError:
        raise ValueError(f"{where}: '{text}' is not a number") from None


def load(path: Path) -> Table:
    table: Table = {}
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        lost = NEEDED - set(reader.fieldnames or [])
        if lost:
            raise ValueError(f"{path.name}: missing columns {', '.join(sorted(lost))}")
        for line, row in enumerate(reader, start=2):
            where = f"{path.name} line {line}"
            try:
                end = dt.date.fromisoformat(row["quarter_end"]).isoformat()
            except ValueError:
                raise ValueError(f"{where}: quarter_end must look like 2026-10-31") from None
            revenue = _number(row["revenue_musd"], where)
            if revenue is None or revenue <= 0:
                raise ValueError(f"{where}: revenue must be above zero")
            c = table.setdefault(row["company"].strip(), Company())
            if c.ends:
                gap = (dt.date.fromisoformat(end) - dt.date.fromisoformat(c.ends[-1])).days
                if gap <= 0:
                    raise ValueError(f"{where}: quarters are repeated or out of order")
                if not 80 <= gap <= 100:
                    raise ValueError(f"{where}: {gap} days since the last quarter, one is missing")
            c.ends.append(end)
            c.revenue.append(revenue)
            for name in SIDE:
                getattr(c, name).append(_number(row.get(f"{name}_musd"), where))
    if not table:
        raise ValueError(f"{path.name}: no rows")
    return table
