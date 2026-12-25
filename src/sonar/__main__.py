"""Commands: outlook, review, cash, what-if, report, study, collect."""
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

import yaml

from . import charts, collect, data, desk, reports, site
from .methods import METHODS
from .study import study

log = logging.getLogger("sonar")


def settings(path: Path) -> dict:
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    cfg["data"] = path.parent / cfg["data"]
    if cfg["method"] not in METHODS:
        raise ValueError(f"config.yml: unknown method {cfg['method']}")
    if not 0 < cfg["range"]["cover"] < 1:
        raise ValueError("config.yml: range cover must be between 0 and 1")
    if len(cfg["range"]["stretch"]) != 4 or min(cfg["range"]["stretch"]) < 1:
        raise ValueError("config.yml: range stretch needs four numbers of 1 or more")
    return cfg


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="sonar", description="Planning desk: rolling sales forecast, misses and money held in stock")
    p.add_argument("--config", type=Path, default=Path("config.yml"))
    p.add_argument("--company", help="use another company from the data file")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("outlook", help="the next four quarters with a range")
    sub.add_parser("review", help="last quarter against what was forecast")
    sub.add_parser("cash", help="money held in stock above the leanest recent level")
    w = sub.add_parser("what-if", help="sales and stock for a growth rate you choose")
    w.add_argument("growth", type=float, help="yearly growth in percent, for example 30")
    w.add_argument("--stock-days", type=float, help="days of sales to hold, default is today's level")
    sub.add_parser("report", help="Excel workbook, planning note, chart and page")
    sub.add_parser("study", help="test the methods and ranges again")
    c = sub.add_parser("collect", help="rebuild the data file from SEC company facts")
    c.add_argument("file", type=Path)
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        cfg = settings(a.config)
        root = a.config.resolve().parent
        if a.command == "collect":
            log.info("%d quarters written", collect.build(a.file, cfg["data"]))
            return 0
        table = data.load(cfg["data"])
        cfg["company"] = a.company or cfg["company"]
        if cfg["company"] not in table:
            raise ValueError(f"no company {cfg['company']} in the data, choose from {', '.join(table)}")
        one = table[cfg["company"]]
        saved = root / "reports/results.json"
        if a.command == "outlook":
            for r in desk.outlook(one, cfg):
                span = f"{r['low']:>9,.0f} to {r['high']:,.0f}" if r["low"] is not None else "too little history for a range"
                print(f"{r['quarter']:9s}{r['point']:>9,.0f}  {span}")
        elif a.command == "review":
            for r in desk.review(table, cfg):
                print(f"{r['company']:6s}{r['actual']:>9,.0f} actual, {r['near_miss']:>+6.1%} forecast a quarter before, {r['far_miss']:>+6.1%} a year before")
        elif a.command == "cash":
            for r in desk.cash(table, cfg):
                print(f"{r['company']:6s}{r['days']:>4.0f} days in stock, leanest {r['lean']:>3.0f}, {r['held']:>7,.0f} $m between them")
        elif a.command == "what-if":
            for r in desk.what_if(one, a.growth / 100, a.stock_days):
                print(f"{r['quarter']:9s}{r['sales']:>9,.0f} sales {r['stock']:>9,.0f} stock")
        elif a.command == "study":
            result = study(table, cfg)
            saved.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
            log.info("best method %s, stretch %s", result["method"], [r["stretch"] for r in result["ranges"].values()])
        else:
            result = json.loads(saved.read_text(encoding="utf-8"))
            reports.workbook(table, result, cfg, root / "reports/planning_workbook.xlsx")
            (root / "reports/planning_note.md").write_text(reports.note(table, result, cfg), encoding="utf-8", newline="\n")
            charts.refresh(result, root / "assets/refresh.png")
            site.build(site.page_data(table, result, cfg), root / "docs/index.html")
            log.info("workbook, note, chart and page written")
    except (FileNotFoundError, ValueError, KeyError) as err:
        log.error("%s", err)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
