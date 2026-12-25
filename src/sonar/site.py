"""Build the dive: one self-contained page with its data inside."""
from __future__ import annotations

import json
from pathlib import Path

from .data import Table

NAMES = {"HPE": "HPE", "DELL": "Dell", "CSCO": "Cisco", "NTAP": "NetApp", "ANET": "Arista", "SMCI": "Super Micro"}


def page_data(table: Table, result: dict, cfg: dict) -> dict:
    return {
        "start": cfg["company"],
        "cover": cfg["range"]["cover"],
        "stretch": cfg["range"]["stretch"],
        "look": cfg["cash"]["look_back"],
        "test": result["test_from"],
        "companies": [
            {"id": k, "name": NAMES.get(k, k), "ends": [e[:7] for e in c.ends], "full": c.ends, "sales": c.revenue, "stock": c.inventory}
            for k, c in table.items()
        ],
        "result": {k: result[k] for k in ("tested", "quarters", "refresh", "refresh_typical", "ranges", "after", "beats_last_quarter", "too_low", "method")},
    }


def build(data: dict, out: Path) -> None:
    page = Path(__file__).with_name("site.html").read_text(encoding="utf-8")
    text = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    out.write_text(page.replace("/*DATA*/null", text), encoding="utf-8", newline="\n")
