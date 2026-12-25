"""Excel planning workbook and the one-page note."""
from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .data import Table
from .desk import cash, next_ends, outlook, review
from .methods import LABELS

HEAD, INPUT = PatternFill("solid", fgColor="07313F"), PatternFill("solid", fgColor="FFF2B8")
MONEY, SHARE, ONE = "#,##0", "0.0%", "0.0"


def _sheet(book: Workbook, name: str, widths: list[int]):
    ws = book.create_sheet(name)
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    return ws


def _head(ws, row: int, names: list[str]) -> None:
    for i, name in enumerate(names, start=1):
        cell = ws.cell(row, i, name)
        cell.font, cell.fill, cell.alignment = Font(bold=True, color="FFFFFF"), HEAD, Alignment(wrap_text=True, vertical="top")


def workbook(table: Table, result: dict, cfg: dict, out: Path) -> None:
    name = cfg["company"]
    c = table[name]
    book = Workbook()
    book.remove(book.active)
    data = f"'{name} quarters'"
    n = len(c.ends) + 1  # last data row

    ws = _sheet(book, "Outlook", [22, 16, 16, 16, 16, 16, 16])
    ws["A1"], ws["A1"].font = f"{name}: next four quarters, $ million", Font(bold=True, size=14)
    ws["A3"], ws["B3"] = "Latest yearly growth", f"={data}!B{n}/{data}!B{n - 4}-1"
    ws["A4"], ws["C4"] = "Growth to use", "Type your own growth here to test another view"
    ws["B4"] = "=B3"
    ws["B4"].fill = INPUT
    ws["B3"].number_format = ws["B4"].number_format = SHARE
    _head(ws, 6, ["Quarter ending", "Same quarter last year", "Forecast", "Low", "High", "Your plan", "Plan against forecast"])
    for h, row in enumerate(outlook(c, cfg), start=1):
        r = 6 + h
        ws.cell(r, 1, row["quarter"])
        ws.cell(r, 2, f"={data}!B{n - 4 + h}")
        ws.cell(r, 3, f"=B{r}*(1+$B$4)")
        ws.cell(r, 4, f"=C{r}*{row['low'] / row['point']:.6f}")
        ws.cell(r, 5, f"=C{r}*{row['high'] / row['point']:.6f}")
        ws.cell(r, 6).fill = INPUT
        ws.cell(r, 7, f'=IF(F{r}="","",F{r}/C{r}-1)').number_format = SHARE
        for k in range(2, 7):
            ws.cell(r, k).number_format = MONEY
    ws["A11"], ws["B11"], ws["C11"] = "Four quarters", "=SUM(B7:B10)", "=SUM(C7:C10)"
    ws["B11"].number_format = ws["C11"].number_format = MONEY
    near = result["ranges"]["1"]["stretched"]
    ws["A13"] = f"Ranges aim to hold {cfg['range']['cover']:.0%} of results. In the test years the next-quarter range held {near[0]:.0%}. Do not add the four lows or highs together."

    ws = _sheet(book, "Stock and cash", [22, 16, 16, 16, 16, 18])
    ws["A1"], ws["A1"].font = "Money held in stock, $ million", Font(bold=True, size=14)
    _head(ws, 3, ["Company", "Sales, last quarter", "Stock", "Days of sales in stock", "Days to aim for", "Money freed at that level"])
    for i, row in enumerate(cash(table, cfg), start=4):
        values = [row["company"], table[row["company"]].revenue[-1], row["stock"], f"=C{i}/B{i}*91", round(row["lean"], 1), f"=(D{i}-E{i})/91*B{i}"]
        for k, v in enumerate(values, start=1):
            ws.cell(i, k, v).number_format = ONE if k in (4, 5) else MONEY
        ws.cell(i, 5).fill = INPUT
    ws.cell(4 + len(table) + 1, 1, f"Days to aim for starts at the leanest of the last {cfg['cash']['look_back']} quarters. Stock may be high on purpose, for example before a large order.")

    ws = _sheet(book, "Last quarter", [16, 16, 14, 18, 18, 14, 14])
    _head(ws, 1, ["Company", "Quarter ended", "Actual", "Forecast a quarter before", "Forecast a year before", "Miss, quarter", "Miss, year"])
    for i, row in enumerate(review(table, cfg), start=2):
        for k, v in enumerate([row["company"], row["quarter"], row["actual"], row["near"], row["far"], f"=D{i}/C{i}-1", f"=E{i}/C{i}-1"], start=1):
            ws.cell(i, k, v).number_format = SHARE if k > 5 else MONEY

    ws = _sheet(book, "Method test", [30, 14, 14, 14, 14])
    _head(ws, 1, ["Typical miss since " + result["test_from"][:4], "1 quarter ahead", "2 ahead", "3 ahead", "4 ahead"])
    for i, (m, label) in enumerate(LABELS.items(), start=2):
        ws.cell(i, 1, label)
        for k, v in enumerate(result["after"][m], start=2):
            ws.cell(i, k, v).number_format = SHARE

    ws = _sheet(book, f"{name} quarters", [16, 14, 14, 14, 14])
    _head(ws, 1, ["Quarter ended", "Sales", "Stock", "Customers owe", "Owed to suppliers"])
    for i in range(len(c.ends)):
        ws.append([c.ends[i], c.revenue[i], c.inventory[i], c.receivables[i], c.payables[i]])
    for ws in book:
        ws.sheet_view.showGridLines = False
        ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True
    book[f"{name} quarters"].freeze_panes = book["Method test"].freeze_panes = "B2"
    book.save(out)


def note(table: Table, result: dict, cfg: dict) -> str:
    """The planning note a manager can read in a minute."""
    name = cfg["company"]
    c, bn = table[name], lambda v: f"${v / 1000:.1f}bn"
    rows = outlook(c, cfg)
    last = next(r for r in review(table, cfg) if r["company"] == name)
    held = next((r for r in cash(table, cfg) if r["company"] == name), None)
    growth = c.revenue[-1] / c.revenue[-5] - 1
    side = lambda m: f"{abs(m):.0%} too {'low' if m < 0 else 'high'}"  # noqa: E731
    lines = [
        f"# {name} planning note",
        "",
        f"Quarter ended {c.ends[-1]}. Sales were {bn(c.revenue[-1])}, {growth:+.0%} on a year ago.",
        "",
        "## Next four quarters",
        "",
        "| Quarter ending | Forecast | Range |",
        "|---|---|---|",
        *[f"| {r['quarter']} | {bn(r['point'])} | {bn(r['low'])} to {bn(r['high'])} |" for r in rows],
        "",
        f"The forecast assumes {growth:.0%} yearly growth continues. That is an assumption, not a promise.",
        "",
        "## Last quarter against the forecast",
        "",
        f"- Made one quarter before: {bn(last['near'])}, {side(last['near_miss'])}.",
        f"- Made one year before: {bn(last['far'])}, {side(last['far_miss'])}.",
    ]
    if held:
        lines += ["", "## Money in stock", "", f"- Stock is {bn(held['stock'])}, or {held['days']:.0f} days of sales. The leanest recent quarter was {held['lean']:.0f} days.", f"- The gap is worth {bn(held['held'])}. Check first whether it is held on purpose for large orders."]
    miss = result["refresh_typical"]
    lines += ["", "## Suggested next step", "", f"Refresh this plan every quarter. In {result['tested']} test quarters the typical miss was {miss[1]:.0%} when refreshed and {miss[0]:.0%} when a year old.", ""]
    return "\n".join(lines)


__all__ = ["next_ends", "note", "workbook"]
